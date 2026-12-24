"""Extraer: planificar, copiar, extraer encima de una carpeta que ya existía y deshacer si se cancela."""

import contextlib
import filecmp
import json
import os
import shutil
import stat
import time
from datetime import datetime

from extractj.filtros import (
    aplicar_muestra, coincide_filtro, normalizar_filtros, pasa_filtros_carpeta, recorrer_ficheros,
)
from extractj.git import raiz_git, rama_git
from extractj.grupos import copiar_entrada, resumen_extensiones
from extractj.registro import (
    FICHEROS_PROPIOS, FIRMA_PROGRAMA, MARCADOR_GUARDADO, SUFIJO_TEMPORAL, actualizar_base,
    borrar_carpeta, borrar_carpeta_guardada, copiar_con_huella, escribir_registro_origenes,
    huella_fichero, leer_registro_completo, raices_de_registro, registro_vacio,
)
from extractj.rutas import (
    acortar, directorio_programa, esta_dentro, nombre_carpeta, normalizar_ruta,
)
from extractj.tareas import AnalisisCancelado, comprobar_cancelado
from extractj.textos import plural, tx

# Lo que se sustituye al extraer encima de una carpeta que ya existia va a esta
# otra, con el mismo limite de dias y de numero.
CARPETA_SUSTITUIDOS = "_sustituidos"


def buscar_ficheros(rutas, inclusion, modo, exclusion, cancelar=None):
    """Recorre cada origen con SUS extensiones y SUS filtros.

    Orden por fichero: extension, filtro global de nombre, filtros de la carpeta
    (texto y tamano). La muestra aleatoria se aplica al final, por carpeta, sobre
    lo que haya sobrevivido. Devuelve (ficheros, muestras), donde muestras lista
    (ruta, elegidos, candidatos) de las carpetas en las que se ha sacado muestra.
    """
    encontrados = []
    vistos = set()
    muestras = []

    for entrada in rutas:
        extensiones = set(entrada["extensiones"])   # vacio = todos los tipos
        filtros = normalizar_filtros(entrada.get("filtros"))
        candidatos = []

        for carpeta, nombre in recorrer_ficheros(entrada["ruta"],
                                                 entrada.get("subcarpetas", True)):
            comprobar_cancelado(cancelar)
            # Si el origen es a su vez una carpeta de copias, su registro y su
            # base no son ficheros del usuario.
            if nombre.lower() in FICHEROS_PROPIOS:
                continue
            if extensiones and os.path.splitext(nombre)[1].lower() not in extensiones:
                continue
            if not coincide_filtro(nombre, inclusion, modo, exclusion):
                continue
            completa = os.path.join(carpeta, nombre)
            if pasa_filtros_carpeta(completa, nombre, filtros):
                candidatos.append(completa)

        elegidos = aplicar_muestra(candidatos, filtros)
        if filtros["azar_modo"] and candidatos:
            muestras.append((entrada["ruta"], len(elegidos), len(candidatos)))

        for completa in elegidos:
            clave = normalizar_ruta(completa)
            if clave not in vistos:
                vistos.add(clave)
                encontrados.append(completa)

    return encontrados, muestras


def nombres_de_extraccion(ficheros):
    """[(ruta original, nombre en la carpeta plana)]. Si dos originales se
    llaman igual, el segundo pasa a ser Foo_1.java."""
    usados = set()
    pares = []
    for ruta in ficheros:
        nombre = os.path.basename(ruta)
        base, ext = os.path.splitext(nombre)
        candidato, contador = nombre, 1
        while candidato.lower() in usados:
            candidato = "%s_%d%s" % (base, contador, ext)
            contador += 1
        usados.add(candidato.lower())
        pares.append((ruta, candidato))
    return pares


def planificar_encima(ficheros, destino):
    """Que hacer con cada fichero al extraer en una carpeta que no se vacia.

    Devuelve dicts {origen, nombre, accion}, con accion:
      copiar     no hay nada con ese nombre
      identico   ya esta, con el mismo contenido (lleva su 'huella')
      colision   ya hay otro distinto: lo decide el usuario, que lo cambia por
                 'sustituir' o 'mantener'
      imposible  hay una carpeta con ese nombre
    Si el nombre solo cambia en mayusculas, para Windows es el mismo fichero:
    se usa el que ya tiene.
    """
    existentes = {n.lower(): n for n in os.listdir(destino)}
    plan = []
    for origen, nombre in nombres_de_extraccion(ficheros):
        item = {"origen": origen, "nombre": existentes.get(nombre.lower(), nombre),
                "accion": "copiar"}
        local = os.path.join(destino, item["nombre"])
        if os.path.isdir(local):
            item["accion"] = "imposible"
        elif os.path.lexists(local):
            item["accion"] = "colision"
            try:
                if filecmp.cmp(origen, local, shallow=False):
                    item["huella"] = huella_fichero(local)
                    if item["huella"]:
                        item["accion"] = "identico"
            except OSError:
                pass
        plan.append(item)
    return plan


def quitar_fichero(ruta):
    """os.remove que tambien puede con los de solo lectura."""
    try:
        os.remove(ruta)
    except PermissionError:
        os.chmod(ruta, stat.S_IWRITE)
        os.remove(ruta)


def carpeta_nueva(base, nombre):
    """Crea base/nombre (o nombre_2, nombre_3...) y devuelve su ruta."""
    carpeta = os.path.join(base, nombre)
    sufijo = 2
    while os.path.exists(carpeta):
        carpeta = os.path.join(base, "%s_%d" % (nombre, sufijo))
        sufijo += 1
    os.makedirs(carpeta)
    return carpeta


def carpeta_libre(carpeta, vale):
    """La primera de carpeta, carpeta_2, carpeta_3... que no exista o en la que ExtractJ
    haya extraido antes y 'vale(ruta)'."""
    candidata, sufijo = carpeta, 2
    while os.path.lexists(candidata) and not (
            leer_registro_completo(candidata) and vale(candidata)):
        candidata, sufijo = "%s_%d" % (carpeta, sufijo), sufijo + 1
    return candidata


def guardar_sustituidos(items, destino, almacen, cancelar=None):
    """Copia al almacen lo que se va a sustituir en 'destino' y apunta en cada
    item la huella de lo guardado ('previa'). Devuelve la carpeta. Si falla (o
    se cancela) no deja nada a medias."""
    ahora = datetime.now()
    carpeta = carpeta_nueva(
        os.path.join(almacen, CARPETA_SUSTITUIDOS),
        "%s_%s" % (ahora.strftime("%Y-%m-%d_%H-%M-%S"), nombre_carpeta(destino)))
    try:
        ficheros = []
        for item in items:
            comprobar_cancelado(cancelar)
            guardado = os.path.join(carpeta, item["nombre"])
            item["previa"] = copiar_con_huella(os.path.join(destino, item["nombre"]),
                                               guardado)
            ficheros.append({"nombre": item["nombre"], "origen": item["origen"],
                             "copia": os.path.join(destino, item["nombre"]),
                             "bytes": os.path.getsize(guardado)})
        with open(os.path.join(carpeta, MARCADOR_GUARDADO), "w", encoding="utf-8") as f:
            json.dump({
                "programa": FIRMA_PROGRAMA,
                "version": 1,
                "tipo": "sustitucion",
                "fecha": ahora.strftime("%d/%m/%Y %H:%M:%S"),
                "marca_tiempo": time.mktime(ahora.timetuple()),
                "carpeta_actualizada": destino,
                "rutas": [],
                "ficheros": ficheros,
            }, f, indent=2, ensure_ascii=False)
    except BaseException:
        borrar_carpeta(carpeta, ignore_errors=True)
        raise
    return carpeta


def extraer_encima(plan, destino, almacen, cancelar=None, avisar=None, borradas=()):
    """Ejecuta un plan ya decidido, sin vaciar la carpeta.

    Primero se guarda todo lo que se va a sustituir; si no se puede, no se toca
    nada. Cada fichero se copia a un temporal y se renombra, asi nunca hay uno a
    medio escribir. Si se cancela, o salta algo inesperado, se borra lo creado y
    se restaura lo sustituido. El registro y la base se escriben al final, asi
    que hasta entonces siguen como estaban. 'borradas', como en raices_de_registro.

    Devuelve un dict con las listas de items 'nuevos', 'sustituidos',
    'identicos', 'mantenidos' y 'fallidos', la 'copia' de lo sustituido ('' si no
    hay), 'cancelado', 'sin_restaurar' (nombres) y 'error_registro'.
    """
    por_accion = {}
    for item in plan:
        por_accion.setdefault(item["accion"], []).append(item)
    resultado = {"nuevos": [], "sustituidos": [], "copia": "", "cancelado": False,
                 "identicos": por_accion.get("identico", []),
                 "mantenidos": por_accion.get("mantener", []),
                 "fallidos": list(por_accion.get("imposible", [])),
                 "sin_restaurar": [], "error_registro": None}
    sustituir = por_accion.get("sustituir", [])
    cache, cache_raices = {}, {}
    for item in plan:
        carpeta = os.path.dirname(item["origen"])
        item["rama"], item["raiz"] = rama_git(carpeta, cache), raiz_git(carpeta, cache_raices)
    try:
        if sustituir:
            if avisar:
                avisar(0, "")
            resultado["copia"] = guardar_sustituidos(sustituir, destino, almacen, cancelar)
        for indice, item in enumerate(plan, start=1):
            comprobar_cancelado(cancelar)
            if item["accion"] in ("copiar", "sustituir"):
                _extraer_item(item, destino, resultado)
            if avisar:
                avisar(indice, item["nombre"])
        comprobar_cancelado(cancelar)
    except BaseException as error:
        _deshacer_encima(destino, resultado)
        if isinstance(error, AnalisisCancelado):
            resultado["cancelado"] = True
            return resultado
        if resultado["sin_restaurar"]:
            raise OSError(tx("extraer.sin_restaurar", error=error,
                             ficheros=", ".join(resultado["sin_restaurar"][:10]),
                             carpeta=resultado["copia"] or tx("extraer.nada_sustituido")))
        raise

    if resultado["copia"] and not resultado["sustituidos"]:
        borrar_carpeta_guardada(resultado["copia"])
        resultado["copia"] = ""

    # Registro y base: se suman a lo que hubiera.
    registro = leer_registro_completo(destino) or registro_vacio()
    raices = raices_de_registro(registro, borradas)
    origenes, huellas, ramas = (registro["origenes"], registro["huellas"],
                                registro["ramas"])
    bases = {}
    for item in resultado["nuevos"] + resultado["sustituidos"] + resultado["identicos"]:
        nombre = item["nombre"]
        origenes[nombre], huellas[nombre] = item["origen"], item["huella"]
        ramas[nombre], raices[nombre] = item["rama"], item["raiz"]
        registro["no_elegidas"].pop(nombre, None)        # esta copia ya es otra
        bases[nombre] = os.path.join(destino, nombre)
    for item in resultado["mantenidos"]:
        # No se ha tocado, asi que lo que hubiera apuntado sigue valiendo. Si no
        # habia nada, al menos ya se sabe de donde viene.
        if item["nombre"] not in origenes:
            origenes[item["nombre"]], raices[item["nombre"]] = item["origen"], item["raiz"]
    try:
        escribir_registro_origenes(destino, origenes, huellas, ramas, preexistente=True,
                                   raices=raices, no_elegidas=registro["no_elegidas"])
        actualizar_base(destino, bases)
    except OSError as error:
        resultado["error_registro"] = str(error)
    return resultado


def _extraer_item(item, destino, resultado):
    final = os.path.join(destino, item["nombre"])
    temporal = final + SUFIJO_TEMPORAL
    try:
        item["huella"] = copiar_con_huella(item["origen"], temporal)
        if item["accion"] == "copiar":
            if os.path.lexists(final):
                raise OSError("ha aparecido mientras se copiaba")
            os.rename(temporal, final)
            resultado["nuevos"].append(item)
        else:
            if huella_fichero(final) != item["previa"]:
                raise OSError("ha cambiado mientras se copiaba")
            os.replace(temporal, final)
            resultado["sustituidos"].append(item)
    except OSError:
        resultado["fallidos"].append(item)
    finally:
        if os.path.lexists(temporal):
            try:
                quitar_fichero(temporal)
            except OSError:
                pass


def _deshacer_encima(destino, resultado):
    """Deja la carpeta como estaba antes de extraer encima."""
    for item in resultado["nuevos"]:
        try:
            quitar_fichero(os.path.join(destino, item["nombre"]))
        except FileNotFoundError:
            pass
        except OSError:
            resultado["sin_restaurar"].append(item["nombre"])
    perdidos = False
    for item in resultado["sustituidos"]:
        final = os.path.join(destino, item["nombre"])
        temporal = final + SUFIJO_TEMPORAL
        try:
            shutil.copy2(os.path.join(resultado["copia"], item["nombre"]), temporal)
            os.replace(temporal, final)
        except OSError:
            perdidos = True
            resultado["sin_restaurar"].append(item["nombre"])
    if resultado["copia"] and not perdidos:
        borrar_carpeta_guardada(resultado["copia"])
        resultado["copia"] = ""


# -- de principio a fin ------------------------------------------------------
#
# Corren en un hilo. 'avisar(hechos, nombre)' cuenta cada fichero y 'decir(texto)',
# en que anda. Devuelven un dict con copiados, total, destino y, si no se cancela,
# fallidos, guardado, error_guardado, error_registro, ramas y encima.

def extraer_en_limpio(ficheros, destino, rutas, almacen, vaciar, cancelar, avisar, decir,
                      del_usuario=False):
    """Extraccion en una carpeta de ExtractJ, nueva o vaciada antes. Lanza OSError
    si no se puede preparar la carpeta. 'almacen' es None si no se guardan copias. Con
    'del_usuario' la carpeta cuenta como suya, aunque se cree ahora: no se vaciara nunca."""
    if vaciar:
        borrar_carpeta(destino)
    superior = os.path.dirname(destino)
    crear_superior = not os.path.isdir(superior)
    os.makedirs(destino)                 # si ha aparecido entretanto, no es nuestra

    fallidos = []
    contenido = []                       # para el marcador de la copia guardada
    origenes, huellas, ramas, raices = {}, {}, {}, {}
    cache_ramas, cache_raices = {}, {}
    try:
        for indice, (ruta, nombre) in enumerate(nombres_de_extraccion(ficheros), start=1):
            comprobar_cancelado(cancelar)
            try:
                huellas[nombre] = copiar_con_huella(ruta, os.path.join(destino, nombre))
                origenes[nombre] = ruta
                ramas[nombre] = rama_git(os.path.dirname(ruta), cache_ramas)
                raices[nombre] = raiz_git(os.path.dirname(ruta), cache_raices)
                contenido.append(ficha(nombre, ruta))
            except OSError:
                fallidos.append(nombre)
            avisar(indice, nombre)
        comprobar_cancelado(cancelar)
    except AnalisisCancelado:
        # Lo copiado a medias no sirve. Se borra la carpeta, que la acaba de
        # crear esta misma funcion.
        borrar_carpeta(destino, ignore_errors=True)
        if crear_superior:
            with contextlib.suppress(OSError):
                os.rmdir(superior)
        return {"copiados": len(origenes), "total": len(ficheros), "destino": destino,
                "cancelado": tx("extraer.cancelada_borrada", destino=destino)}

    # El registro va ANTES de la copia guardada, para que esta lo lleve tambien y
    # se pueda devolver al origen desde ella.
    error_registro = None
    decir(tx("extraer.guardando_registro"))
    try:
        escribir_registro_origenes(destino, origenes, huellas, ramas,
                                   preexistente=del_usuario, raices=raices)
        actualizar_base(destino, {n: os.path.join(destino, n) for n in origenes},
                        conservar=False)
    except OSError as error:
        error_registro = str(error)

    guardado, error_guardado = None, None
    if almacen and origenes:
        decir(tx("extraer.guardando_copia"))
        guardado, error_guardado = guardar_copia(destino, almacen, rutas, contenido)
    return {"copiados": len(origenes), "total": len(ficheros), "destino": destino,
            "cancelado": "", "fallidos": fallidos, "guardado": guardado,
            "error_guardado": error_guardado, "error_registro": error_registro,
            "encima": None, "ramas": sorted({r for r in ramas.values() if r})}


def extraer_sin_vaciar(plan, destino, rutas, almacen, guardar, cancelar, avisar, decir,
                       borradas=()):
    """Extraccion encima de una carpeta que ya existia, con el plan ya decidido.
    Lo sustituido va siempre a 'almacen'; la copia de la extraccion, si 'guardar'."""
    hecho = extraer_encima(plan, destino, almacen, cancelar, avisar, borradas)
    copiados = len(hecho["nuevos"]) + len(hecho["sustituidos"])
    resultado = {"copiados": copiados, "total": len(plan), "destino": destino, "cancelado": ""}
    if hecho["cancelado"]:
        if hecho["sin_restaurar"]:
            texto = tx("extraer.cancelada_mal", destino=destino,
                       ficheros="\n".join(hecho["sin_restaurar"][:10]))
            if hecho["copia"]:
                texto += "\n\n" + tx("extraer.sustituido_en", carpeta=hecho["copia"])
        else:
            texto = tx("extraer.cancelada_como_estaba", destino=destino)
        return {**resultado, "cancelado": texto}

    # La copia guardada lleva solo lo de esta extraccion, no toda la carpeta.
    guardado, error_guardado = None, None
    presentes = hecho["nuevos"] + hecho["sustituidos"] + hecho["identicos"]
    if guardar and presentes:
        decir(tx("extraer.guardando_copia"))
        guardado, error_guardado = guardar_copia(
            destino, almacen, rutas, [ficha(i["nombre"], i["origen"]) for i in presentes],
            presentes)
    return {**resultado, "fallidos": [i["nombre"] for i in hecho["fallidos"]],
            "guardado": guardado, "error_guardado": error_guardado,
            "error_registro": hecho["error_registro"], "encima": hecho,
            "ramas": sorted({i["rama"] for i in presentes if i["rama"]})}


def ficha(nombre, origen):
    """Un fichero en el marcador de una copia guardada."""
    try:
        octetos = os.path.getsize(origen)
    except OSError:
        octetos = 0
    return {"nombre": nombre, "origen": origen, "bytes": octetos}


def guardar_copia(destino, almacen, rutas, contenido, items=None):
    """Copia el resultado al almacen con su marcador. Devuelve (info, error).
    Con 'items' (al extraer encima) solo van esos ficheros, con su registro.

    Se copia desde la carpeta destino recien llenada, no otra vez desde los
    origenes: asi la copia es exactamente lo que se extrajo, con los nombres _1,
    _2 ya resueltos y la misma muestra aleatoria.
    """
    ahora = datetime.now()
    carpeta = ""
    try:
        carpeta = carpeta_nueva(
            almacen, ahora.strftime("%Y-%m-%d_%H-%M-%S") + "_" + os.path.basename(destino))
        if items is None:
            shutil.copytree(destino, carpeta, dirs_exist_ok=True)
        else:
            for item in items:
                shutil.copy2(os.path.join(destino, item["nombre"]),
                             os.path.join(carpeta, item["nombre"]))
            escribir_registro_origenes(
                carpeta, {i["nombre"]: i["origen"] for i in items},
                {i["nombre"]: i["huella"] for i in items},
                {i["nombre"]: i["rama"] for i in items}, preexistente=False,
                raices={i["nombre"]: i["raiz"] for i in items})
            actualizar_base(carpeta, {i["nombre"]: os.path.join(carpeta, i["nombre"])
                                      for i in items}, conservar=False)
        with open(os.path.join(carpeta, MARCADOR_GUARDADO), "w", encoding="utf-8") as f:
            json.dump({
                "programa": FIRMA_PROGRAMA,
                "version": 1,
                "fecha": ahora.strftime("%d/%m/%Y %H:%M:%S"),
                "destino": destino,
                "rutas": [copiar_entrada(r) for r in rutas],
                "ficheros": contenido,
            }, f, indent=2, ensure_ascii=False)
    except OSError as error:
        # A medio copiar no sirve: se limpia. Aqui si se puede borrar sin marcador
        # porque la carpeta la acaba de crear esta misma funcion.
        if carpeta:
            borrar_carpeta(carpeta, ignore_errors=True)
        return None, str(error)
    return {"carpeta": carpeta, "fecha": ahora.strftime("%d/%m/%Y %H:%M"),
            "total": len(contenido)}, None


# -- comprobaciones y textos -------------------------------------------------

def error_destino(destino, rutas, almacen):
    """Por que no se puede extraer en 'destino', o '' si se puede."""
    if os.path.lexists(destino) and not os.path.isdir(destino):
        return tx("extraer.error_destino_fichero", ruta=destino)
    if normalizar_ruta(destino) == normalizar_ruta(directorio_programa()):
        return tx("extraer.error_destino_programa", ruta=destino)
    for entrada in rutas:
        if esta_dentro(destino, entrada["ruta"]):
            return tx("extraer.error_destino_dentro", ruta=entrada["ruta"])
        if esta_dentro(entrada["ruta"], destino):
            return tx("extraer.error_origen_dentro", ruta=entrada["ruta"])
    if esta_dentro(almacen, destino):
        return tx("extraer.error_contiene_almacen", ruta=almacen)
    return ""


def error_almacen(almacen, rutas):
    """Si el almacen de copias estuviera dentro de un origen, la siguiente
    extraccion de ese origen se llevaria tambien las copias."""
    for entrada in rutas:
        if esta_dentro(almacen, entrada["ruta"]):
            return tx("extraer.error_almacen_dentro", ruta=entrada["ruta"])
    return ""


def resumen_extraccion(resultado, rutas, muestras):
    """(texto, hay algo que avisar) del mensaje del final."""
    partes = [tx("resumen.desde", tipos=resumen_extensiones(rutas),
                 carpetas=plural("carpetas", len(rutas)), destino=resultado["destino"])]
    encima = resultado["encima"]
    if encima:
        lineas = ["· " + plural("resumen." + clave, len(encima[clave]))
                  for clave in ("nuevos", "sustituidos", "identicos", "mantenidos")
                  if encima[clave]]
        if lineas:
            partes.append("\n".join([tx("resumen.encima")] + lineas))
        if encima["copia"]:
            partes.append(tx("resumen.sustituidas_en", carpeta=encima["copia"]))
    if muestras:
        partes.append("\n".join([tx("resumen.muestra")] + [
            "· " + tx("resumen.muestra_linea", ruta=acortar(ruta, 60), n=n, total=total)
            for ruta, n, total in muestras]))
    if resultado["guardado"]:
        partes.append(tx("resumen.copia", carpeta=resultado["guardado"]["carpeta"]))
    elif resultado["error_guardado"]:
        partes.append(tx("resumen.error_copia", error=resultado["error_guardado"]))
    fallidos = resultado["fallidos"]
    if fallidos:
        partes.append(plural("resumen.fallidos", len(fallidos), ficheros="\n".join(fallidos[:10])))
    if resultado["error_registro"]:
        partes.append(tx("resumen.error_registro", error=resultado["error_registro"]))
    return "\n\n".join(partes), bool(
        fallidos or resultado["error_guardado"] or resultado["error_registro"])
