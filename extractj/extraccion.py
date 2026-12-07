"""Extraer: planificar, copiar, extraer encima de una carpeta que ya existía y deshacer si se cancela."""

import filecmp
import json
import os
import shutil
import stat
import time
from datetime import datetime

from extractj.git import rama_git
from extractj.registro import (
    FIRMA_PROGRAMA, MARCADOR_GUARDADO, SUFIJO_TEMPORAL, actualizar_base, borrar_carpeta_guardada,
    copiar_con_huella, escribir_registro_origenes, huella_fichero, leer_registro_completo,
)
from extractj.rutas import nombre_carpeta
from extractj.tareas import AnalisisCancelado, comprobar_cancelado

# Lo que se sustituye al extraer encima de una carpeta que ya existia va a esta
# otra, con el mismo limite de dias y de numero.
CARPETA_SUSTITUIDOS = "_sustituidos"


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
        shutil.rmtree(carpeta, ignore_errors=True)
        raise
    return carpeta


def extraer_encima(plan, destino, almacen, cancelar=None, avisar=None):
    """Ejecuta un plan ya decidido, sin vaciar la carpeta.

    Primero se guarda todo lo que se va a sustituir; si no se puede, no se toca
    nada. Cada fichero se copia a un temporal y se renombra, asi nunca hay uno a
    medio escribir. Si se cancela, o salta algo inesperado, se borra lo creado y
    se restaura lo sustituido. El registro y la base se escriben al final, asi
    que hasta entonces siguen como estaban.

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
    cache = {}
    for item in plan:
        item["rama"] = rama_git(os.path.dirname(item["origen"]), cache)
    try:
        if sustituir:
            if avisar:
                avisar(0, "lo que se va a sustituir")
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
            raise OSError("%s\n\nAdemas, no se ha podido dejar como estaba: %s.\nLa version "
                          "anterior de lo sustituido esta en:\n%s" % (
                              error, ", ".join(resultado["sin_restaurar"][:10]),
                              resultado["copia"] or "(no se habia sustituido nada)"))
        raise

    if resultado["copia"] and not resultado["sustituidos"]:
        borrar_carpeta_guardada(resultado["copia"])
        resultado["copia"] = ""

    # Registro y base: se suman a lo que hubiera.
    registro = leer_registro_completo(destino) or {"origenes": {}, "huellas": {}, "ramas": {}}
    origenes, huellas, ramas = (registro["origenes"], registro["huellas"],
                                registro["ramas"])
    bases = {}
    for item in resultado["nuevos"] + resultado["sustituidos"] + resultado["identicos"]:
        nombre = item["nombre"]
        origenes[nombre], huellas[nombre] = item["origen"], item["huella"]
        ramas[nombre] = item["rama"]
        bases[nombre] = os.path.join(destino, nombre)
    for item in resultado["mantenidos"]:
        # No se ha tocado, asi que lo que hubiera apuntado sigue valiendo. Si no
        # habia nada, al menos ya se sabe de donde viene.
        origenes.setdefault(item["nombre"], item["origen"])
    try:
        escribir_registro_origenes(destino, origenes, huellas, ramas, preexistente=True)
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
