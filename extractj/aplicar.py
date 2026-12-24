"""Lo que escribe en las carpetas: Actualizar, Devolver al origen y deshacer. Sin ventana."""

import hashlib
import json
import os
import shutil
import stat
import time
from datetime import datetime

from extractj.extraccion import carpeta_nueva, ficha
from extractj.filtros import filtros_vacios
from extractj.git import hay_workspace, raiz_git, rama_git
from extractj.registro import (
    FIRMA_PROGRAMA, MARCADOR_GUARDADO, abrir_bases, actualizar_base, apuntar_no_elegidas,
    borrar_carpeta, escribir_registro_origenes, escritura_atomica, huella_fichero, leer_base,
    leer_con_formato, leer_registro, leer_registro_completo, raices_de_registro,
    registro_para_cambiar, registro_vacio,
)
from extractj.revision import (
    CARPETA_DEVOLUCIONES, SUBCARPETA_ANTES_DESHACER, SUBCARPETA_BASES, SUBCARPETA_COPIAS,
    cambia_de_workspace, carpetas_que_faltan, nombre_unico,
)
from extractj.rutas import nombre_carpeta, normalizar_ruta
from extractj.textos import tx


def entrada_actualizacion(carpeta):
    """Una carpeta actualizada, como la guardan Recientes y el marcador."""
    return [{"ruta": carpeta, "extensiones": [], "filtros": filtros_vacios()}]


def _escribir_marcador(carpeta, datos):
    with open(os.path.join(carpeta, MARCADOR_GUARDADO), "w", encoding="utf-8") as f:
        json.dump({"programa": FIRMA_PROGRAMA, "version": 1, **datos}, f, indent=2,
                  ensure_ascii=False)


# -- actualizar ----------------------------------------------------------------

def guardar_versiones(carpeta, filas, almacen):
    """Copia al almacen las versiones que se van a sobrescribir. Devuelve
    (info, None) o (None, error)."""
    ahora = datetime.now()
    destino = ""
    try:
        destino = carpeta_nueva(almacen, "%s_Actualizacion_%s" % (
            ahora.strftime("%Y-%m-%d_%H-%M-%S"), nombre_carpeta(carpeta)))
        contenido = []
        for fila in filas:
            shutil.copy2(fila["local"], os.path.join(destino, fila["nombre"]))
            contenido.append({**ficha(fila["nombre"], fila["local"]), "origen": fila["origen"]})
        _escribir_marcador(destino, {
            "tipo": "actualizacion",
            "fecha": ahora.strftime("%d/%m/%Y %H:%M:%S"),
            "carpeta_actualizada": carpeta,
            "rutas": entrada_actualizacion(carpeta),
            "ficheros": contenido,
        })
    except OSError as error:
        if destino:
            borrar_carpeta(destino, ignore_errors=True)
        return None, str(error)
    return {"carpeta": destino, "fecha": ahora.strftime("%d/%m/%Y %H:%M"),
            "total": len(contenido)}, None


def copias_editadas(filas):
    """Las que ya no son como la ultima vez que coincidieron con su original: llevan
    cambios sin devolver, y al actualizarlas se perderian. Una copia no elegida tambien: ese
    trabajo no esta en el origen. Se mira ahora, no al analizar. Una copia que ya no esta no
    tiene nada que perder."""
    registros = {}

    def editada(fila):
        carpeta, nombre = fila["carpeta"], fila["nombre"]
        if carpeta not in registros:
            registros[carpeta] = leer_registro_completo(carpeta) or registro_vacio()
        base = registros[carpeta]["huellas"].get(nombre)
        return os.path.lexists(fila["local"]) and (
            nombre in registros[carpeta]["no_elegidas"]
            or bool(base) and huella_fichero(fila["local"]) != base)
    return [f for f in filas if editada(f)]


def actualizar_ficheros(carpeta, filas, marcadas, avisar=None, borradas=()):
    """Sustituye las copias marcadas por su original y pone al dia el registro.
    'borradas', como en raices_de_registro. Devuelve (cuantas, fallidos, error del registro)."""
    actualizadas, fallidos = 0, []
    for n, fila in enumerate(marcadas):
        if avisar:
            avisar(n, fila["nombre"])
        try:
            shutil.copy2(fila["origen"], fila["local"])
            fila["estado"], fila["marcado"] = "actualizado", False
            actualizadas += 1
        except OSError as error:
            fallidos.append("%s: %s" % (fila["nombre"], error))

    # Lo que haya en el registro mas lo resuelto ahora. Se conserva lo de ficheros
    # que ya no se pudieron localizar, por si es algo temporal (otra rama, una raiz
    # desconectada...). Donde copia y original quedan iguales se apunta la huella:
    # es la referencia con la que Devolver al origen detecta conflictos. Se compara ahora:
    # si se ha editado una copia despues de analizar, darla por igual perderia esa edicion.
    hechas = []
    for fila in filas:
        if fila["origen"] and fila["estado"] in ("igual", "actualizado"):
            huella = huella_fichero(fila["local"])
            if huella and huella == huella_fichero(fila["origen"]):
                hechas.append((fila, huella))
    return actualizadas, fallidos, _poner_al_dia(
        carpeta, _que_se_apuntan(filas, {id(f) for f, _ in hechas}), hechas, borradas)


def _que_se_apuntan(filas, hechas):
    """Las que llevan su original al registro. Al pasar de un workspace a otro, solo lo
    hecho (los id de 'hechas') o elegido a mano: lo demas sigue siendo del de antes."""
    return [f for f in filas if f["origen"] and (
        id(f) in hechas or f["via"] == "elegido" or not cambia_de_workspace(f))]


def _poner_al_dia(carpeta, filas, hechas, borradas=()):
    """Registro y texto base de una carpeta. 'filas', las que tienen original;
    'hechas', [(fila, huella)] de las que ahora son iguales que el suyo. El texto
    base sale del original, que es donde seguro que estan esos bytes.
    Devuelve '' o el error."""
    registro = leer_registro_completo(carpeta) or registro_vacio()
    origenes, huellas, ramas = registro["origenes"], registro["huellas"], registro["ramas"]
    raices = raices_de_registro(registro, borradas)
    bases, cache, cache_raices, no_elegidas = {}, {}, {}, registro["no_elegidas"]
    for fila in filas:
        origenes[fila["nombre"]] = fila["origen"]
        fila["raiz"] = fila["de_raiz"] = raices[fila["nombre"]] = \
            raiz_git(os.path.dirname(fila["origen"]), cache_raices)
    for fila, huella in hechas:
        huellas[fila["nombre"]] = huella
        bases[fila["nombre"]] = fila["origen"]
        no_elegidas.pop(fila["nombre"], None)
        fila["rama"] = fila["rama_actual"] = ramas[fila["nombre"]] = \
            rama_git(os.path.dirname(fila["origen"]), cache)
    try:
        escribir_registro_origenes(carpeta, origenes, huellas, ramas, raices=raices,
                                   no_elegidas=no_elegidas)
        actualizar_base(carpeta, bases)
    except OSError as error:
        return str(error)
    return ""


# -- devolver --------------------------------------------------------------------

def separar_movidas(filas):
    """(validas, movidas): las movidas han cambiado desde el analisis, por un lado
    o por el otro, y no se tocan. Un fichero que se iba a crear se ha movido si
    ahora ya existe, o si se ha borrado su workspace."""
    validas, movidas = [], []
    for fila in filas:
        if fila["estado"] == "crear":
            igual = (huella_fichero(fila["local"]) == fila["h_local"]
                     and not os.path.lexists(fila["destino"])
                     and (not fila.get("raiz") or hay_workspace(fila["raiz"])))
        else:
            igual = (huella_fichero(fila["local"]) == fila["h_local"]
                     and huella_fichero(fila["origen"]) == fila["h_origen"])
        (validas if igual else movidas).append(fila)
    return validas, movidas


def preparar_escritura(filas, respetar):
    """Lo que se va a escribir en cada original: 'escribir' son sus bytes, o None si es
    la copia tal cual, y 'h_nueva', su huella. Con 'respetar', el texto va con el formato
    del original, salvo lo que se ha aceptado en UTF-8 ('en_utf8').

    Devuelve (validas, movidas), como separar_movidas: si ahora hay caracteres que no
    caben y nadie ha dicho que si, ese fichero no se toca."""
    validas, movidas = [], []
    for fila in filas:
        fila["escribir"], fila["h_nueva"] = None, fila["h_local"]
        if respetar and fila["estado"] != "crear":
            datos, no_caben = leer_con_formato(fila["local"], fila["origen"])
            if no_caben and not fila.get("en_utf8"):
                movidas.append(fila)
                continue
            huella = hashlib.sha1(datos).hexdigest() if datos is not None else fila["h_local"]
            if huella != fila["h_local"]:
                fila["escribir"], fila["h_nueva"] = datos, huella
        validas.append(fila)
    return validas, movidas


def copia_seguridad(filas, almacen, borradas=()):
    """Copia los originales que se van a sobrescribir, y las copias que van a cambiar de
    formato. Las filas vienen de preparar_escritura. Devuelve (copia, None) o (None, error).
    El marcador se escribe ya aqui, con todo pendiente: si algo se corta a medias, la
    carpeta queda firmada y la limpieza la puede borrar."""
    ahora = datetime.now()
    carpeta, usados, usados_copias, usados_bases, previos = "", set(), set(), set(), {}
    try:
        carpeta = carpeta_nueva(os.path.join(almacen, CARPETA_DEVOLUCIONES),
                                ahora.strftime("%Y-%m-%d_%H-%M-%S") + "_Devolucion")
        for fila in filas:
            fila["aplicado"] = False
            # Lo que se crea no tiene original que guardar: deshacer es borrarlo
            fila["creado"] = fila["estado"] == "crear"
            fila["creadas"], fila["copia_previa"] = [], ""
            if fila["carpeta"] not in previos:
                registro = leer_registro_completo(fila["carpeta"]) or registro_vacio()
                registro["raices"] = raices_de_registro(registro, borradas)
                previos[fila["carpeta"]] = registro, abrir_bases(fila["carpeta"])
            fila["previo"] = _guardar_previo(carpeta, fila, *previos[fila["carpeta"]], usados_bases)
            if fila["creado"]:
                fila["guardado_como"] = ""
                continue
            fila["guardado_como"] = nombre_unico(carpeta, fila["nombre"], usados)
            shutil.copy2(fila["origen"], os.path.join(carpeta, fila["guardado_como"]))
            if fila["escribir"] is not None:
                aparte = os.path.join(carpeta, SUBCARPETA_COPIAS)
                os.makedirs(aparte, exist_ok=True)
                fila["copia_previa"] = nombre_unico(aparte, fila["nombre"], usados_copias)
                shutil.copy2(fila["local"], os.path.join(aparte, fila["copia_previa"]))
        copia = {"carpeta": carpeta, "fecha": ahora, "filas": filas}
        _marcar_copia(copia)
    except OSError as error:
        if carpeta:
            borrar_carpeta(carpeta, ignore_errors=True)
        return None, str(error)
    finally:
        for _, bases in previos.values():
            if bases:
                bases.close()
    return copia, None


def _guardar_previo(carpeta, fila, registro, bases, usados):
    """Lo que dice el registro de la copia antes de devolverla, para dejarlo igual al
    deshacer, o None si no esta en el. El texto base, si lo hay, va a _bases."""
    nombre = fila["nombre"]
    if nombre not in registro["origenes"]:
        return None
    previo = {"original": registro["origenes"][nombre], "base": "",
              **{clave: registro[grupo].get(nombre, "") for clave, grupo in (
                  ("huella", "huellas"), ("rama", "ramas"), ("raiz", "raices"))}}
    texto = leer_base(fila["carpeta"], nombre, previo["huella"], bases) if bases else None
    if texto is not None:
        aparte = os.path.join(carpeta, SUBCARPETA_BASES)
        os.makedirs(aparte, exist_ok=True)
        previo["base"] = nombre_unico(aparte, nombre, usados)
        with open(os.path.join(aparte, previo["base"]), "wb") as f:
            f.write(texto)
    return previo


def _ficha_devuelta(carpeta, f):
    """Lo que apunta el marcador de cada fichero. 'previo' es lo que decia el registro, y
    'raiz', el workspace en el que se escribe. Uno creado no tiene copia: se apuntan las
    carpetas que se crearon. 'copia_previa' es como era la copia, en _copias, si al
    devolver ha tomado el formato del original. 'otras_copias', las que se descartan al
    elegir esta: al deshacer, vuelven a contar. 'huella_previa' y 'registrado' solo los
    lee ya una version anterior a la 4.2."""
    ficha = {
        "nombre": f["guardado_como"],
        "original": f["origen"] or f["destino"],
        "copia": f["local"],
        "carpeta_copia": f["carpeta"],
        "nombre_copia": f["nombre"],
        "huella_previa": f.get("base") if f["creado"] else f["h_origen"],
        "huella_nueva": f["h_nueva"],
        "bytes": 0 if f["creado"] else os.path.getsize(os.path.join(carpeta, f["guardado_como"])),
        "aplicado": f["aplicado"],
        "raiz": f.get("raiz") or "",
        "previo": f["previo"],
    }
    if f["creado"]:
        ficha.update(creado=True, carpetas_creadas=list(f["creadas"]),
                     registrado=bool(f.get("perdido")))
    if f["copia_previa"]:
        ficha["copia_previa"] = f["copia_previa"]
    if f.get("otras"):
        ficha["otras_copias"] = [{"carpeta": o["carpeta"], "nombre": o["nombre"]} for o in f["otras"]]
    return ficha


def _marcar_copia(copia):
    carpeta, ahora = copia["carpeta"], copia["fecha"]
    _escribir_marcador(carpeta, {
        "tipo": "devolucion",
        "fecha": ahora.strftime("%d/%m/%Y %H:%M:%S"),
        "marca_tiempo": time.mktime(ahora.timetuple()),
        "ficheros": [_ficha_devuelta(carpeta, f) for f in copia["filas"]],
    })


def _crear_en_origen(fila):
    """Crea las carpetas que falten y escribe el fichero. Si falla, quita las
    carpetas que acaba de crear. Lanza OSError."""
    destino = fila["destino"]
    if fila.get("raiz") and not hay_workspace(fila["raiz"]):
        raise OSError(tx("workspace.ya_no_existe", raiz=fila["raiz"]))
    try:
        for carpeta in carpetas_que_faltan(destino):
            os.mkdir(carpeta)
            fila["creadas"].append(carpeta)
        shutil.copy2(fila["local"], destino)
    except OSError:
        if not os.path.lexists(destino):
            for carpeta in reversed(fila["creadas"]):
                try:
                    os.rmdir(carpeta)
                except OSError:
                    break
            fila["creadas"] = []
        raise
    finally:
        if os.path.lexists(destino):
            fila["origen"] = destino     # a medio escribir tambien hay que poder deshacerlo


def _escribir_original(fila):
    """La copia, en su original. Se queda con la fecha y los permisos de la copia, tambien
    cuando el texto va con otro formato. Lanza OSError."""
    if fila["escribir"] is None:
        shutil.copy2(fila["local"], fila["origen"])
        return
    with open(fila["origen"], "wb") as f:
        f.write(fila["escribir"])
    shutil.copystat(fila["local"], fila["origen"])


def _igualar_copia(fila):
    """La copia, con los mismos bytes que se han escrito en el original. False si no se
    puede (abierta en otro programa...) o si se ha guardado algo en ella mientras tanto:
    sigue como estaba, y al analizar saldra lo que toque."""
    if fila["escribir"] is None:
        return True
    if huella_fichero(fila["local"]) != fila["h_local"]:
        return False
    try:
        with escritura_atomica(fila["local"]) as f:
            f.write(fila["escribir"])
    except OSError:
        return False
    fila["h_local"] = fila["h_nueva"]
    try:
        shutil.copymode(fila["origen"], fila["local"])
    except OSError:
        pass
    return True


def devolver_ficheros(copia, avisar=None):
    """Escribe cada copia en su original, o lo crea. La copia que se ha escrito con el
    formato del original queda igual que el; si no se puede, lleva 'sin_igualar'.
    Devuelve (devueltas, fallidos)."""
    devueltas, fallidos = [], []
    for n, fila in enumerate(copia["filas"]):
        if avisar:
            avisar(n, fila["nombre"])
        if fila["creado"]:
            try:
                _crear_en_origen(fila)
                devueltas.append(fila)
            except OSError as error:
                fallidos.append("%s: %s" % (fila["nombre"], error))
            fila["aplicado"] = bool(fila["origen"])
            continue
        try:
            _escribir_original(fila)
            fila["aplicado"] = True
            devueltas.append(fila)
            fila["sin_igualar"] = not _igualar_copia(fila)
        except OSError as error:
            # A medio escribir tambien hay que poder deshacerlo
            fila["aplicado"] = huella_fichero(fila["origen"]) != fila["h_origen"]
            fallidos.append("%s: %s" % (fila["nombre"], error))
    try:
        _marcar_copia(copia)
    except OSError:
        pass
    return devueltas, fallidos


def registrar_devolucion(filas, devueltas, borradas=()):
    """El registro de cada carpeta: el original de cada fichero y, donde copia y
    original son ahora iguales, la nueva referencia. Devuelve los errores."""
    hechas = {id(f) for f in devueltas}
    por_carpeta = {}
    for fila in filas:
        por_carpeta.setdefault(fila["carpeta"], []).append(fila)
    errores = []
    for carpeta, suyas in por_carpeta.items():
        if not any(id(f) in hechas for f in suyas) and not (leer_registro(carpeta) or ({},))[0]:
            continue                     # sin registro y sin cambios: no se crea nada
        con_origen = [f for f in _que_se_apuntan(suyas, hechas) if f["estado"] != "no_registrado"]
        error = _poner_al_dia(carpeta, con_origen, [
            (f, f["h_nueva"] if id(f) in hechas else f["h_local"]) for f in con_origen
            if f["h_local"] and (id(f) in hechas or f["estado"] == "igual")], borradas)
        if error:
            errores.append("%s (%s)" % (carpeta, error))
    return errores


def apartar_no_elegidas(devueltas):
    """Apunta en su registro las copias que se han descartado al elegir la que se acaba de
    devolver ('otras', como estaban al analizar). Las que se han editado despues, no: esos
    cambios no los ha visto nadie. Las que han quedado igual que el original, tampoco.
    Devuelve los errores."""
    por_carpeta = {}
    for fila in devueltas:
        for otra in fila.get("otras") or []:
            huella = huella_fichero(otra["local"])
            if huella and huella == otra["huella"] and huella != fila["h_nueva"]:
                por_carpeta.setdefault(otra["carpeta"], {})[otra["nombre"]] = {
                    "huella": huella, "original": fila["origen"]}
    errores = []
    for carpeta, suyas in por_carpeta.items():
        try:
            apuntar_no_elegidas(carpeta, suyas)
        except OSError as error:
            errores.append("%s (%s)" % (carpeta, error))
    return errores


def _recuperar_no_elegidas(restaurados):
    """Lo que descarto una devolucion deshecha vuelve a contar. Si despues se descarto por
    otro original, eso no se toca. Devuelve las que no se han podido recuperar."""
    por_carpeta, fallidas = {}, []

    def falla(carpeta, nombre):
        fallidas.append("· %s (%s)" % (nombre, nombre_carpeta(carpeta)))
    for fichero in restaurados:
        for otra in fichero.get("otras_copias") or []:
            try:
                registro = registro_para_cambiar(otra["carpeta"])
            except OSError:
                falla(otra["carpeta"], otra["nombre"])
                continue
            apuntada = registro["no_elegidas"].get(otra["nombre"])
            if apuntada and normalizar_ruta(apuntada["original"]) == normalizar_ruta(fichero["original"]):
                por_carpeta.setdefault(otra["carpeta"], {})[otra["nombre"]] = None
    for carpeta, suyas in por_carpeta.items():
        try:
            apuntar_no_elegidas(carpeta, suyas)
        except OSError:
            for nombre in suyas:         # siguen en Sin cambios, y se pueden recuperar a mano
                falla(carpeta, nombre)
    return fallidas


# -- deshacer --------------------------------------------------------------------

def separar_tocados(ficheros):
    """(seguros, tocados): los tocados se han vuelto a modificar despues de la
    devolucion."""
    seguros, tocados = [], []
    for fichero in ficheros:
        actual = huella_fichero(fichero.get("original", ""))
        (seguros if actual is None or actual == fichero.get("huella_nueva")
         else tocados).append(fichero)
    return seguros, tocados


def _borrar_fichero(ruta):
    """os.remove que tambien puede con los de solo lectura."""
    if not os.access(ruta, os.W_OK):
        try:
            os.chmod(ruta, stat.S_IWRITE)
        except OSError:
            pass
    os.remove(ruta)


def _quitar_carpetas_creadas(carpetas):
    """De dentro hacia fuera, y solo si estan vacias."""
    for carpeta in reversed(carpetas or []):
        try:
            os.rmdir(carpeta)
        except OSError:
            break


def _restaurar_copia(carpeta, fichero):
    """La copia que tomo el formato del original vuelve a ser como era. Solo si nadie la
    ha tocado desde la devolucion: lo que haya escrito despues el usuario no se pisa."""
    previa, copia = fichero.get("copia_previa"), fichero.get("copia") or ""
    if previa and huella_fichero(copia) == fichero.get("huella_nueva"):
        try:
            shutil.copy2(os.path.join(carpeta, SUBCARPETA_COPIAS, previa), copia)
        except OSError:
            pass                         # tiene el mismo texto: no se pierde nada


def restaurar_originales(carpeta, ficheros):
    """Vuelve a poner los originales guardados en 'carpeta'; lo que creo la
    devolucion, se borra (y sus carpetas, si quedan vacias). Lo que hay ahora se
    guarda antes en _antes_de_deshacer. Devuelve (restaurados, fallidos, copias que no
    se han podido recuperar)."""
    aparte, usados = os.path.join(carpeta, SUBCARPETA_ANTES_DESHACER), set()
    restaurados, fallidos = [], []
    for fichero in ficheros:
        original = fichero["original"]
        try:
            if os.path.isfile(original):
                os.makedirs(aparte, exist_ok=True)
                shutil.copy2(original, os.path.join(
                    aparte, nombre_unico(aparte, os.path.basename(original), usados)))
            if fichero.get("creado"):
                if os.path.lexists(original):
                    _borrar_fichero(original)
                _quitar_carpetas_creadas(fichero.get("carpetas_creadas"))
            else:
                if fichero.get("raiz") and not hay_workspace(fichero["raiz"]):
                    raise OSError(tx("workspace.ya_no_existe", raiz=fichero["raiz"]))
                os.makedirs(os.path.dirname(original), exist_ok=True)
                shutil.copy2(os.path.join(carpeta, fichero["nombre"]), original)
                _restaurar_copia(carpeta, fichero)
            restaurados.append(fichero)
        except OSError as error:
            fallidos.append("%s: %s" % (os.path.basename(original), error))

    # El registro de la copia, como estaba antes de devolver: asi esos ficheros vuelven a
    # salir igual que entonces y se pueden volver a devolver.
    por_carpeta = {}
    for fichero in restaurados:
        por_carpeta.setdefault(fichero.get("carpeta_copia", ""), []).append(fichero)
    for carpeta_copia, suyos in por_carpeta.items():
        registro = leer_registro_completo(carpeta_copia) if carpeta_copia else None
        if not registro:
            continue
        origenes, huellas = registro["origenes"], registro["huellas"]
        bases = {}
        for fichero in suyos:
            nombre = fichero.get("nombre_copia")
            if nombre not in origenes or normalizar_ruta(
                    origenes[nombre]) != normalizar_ruta(fichero["original"]):
                continue
            if "previo" in fichero:
                previo = fichero["previo"] or {}
                for clave, valores in (("original", origenes), ("huella", huellas),
                                       ("rama", registro["ramas"]), ("raiz", registro["raices"])):
                    if previo.get(clave):
                        valores[nombre] = previo[clave]
                    else:
                        valores.pop(nombre, None)
                # Si no se guardo ninguno se queda sin el: nunca con uno equivocado
                bases[nombre] = os.path.join(carpeta, SUBCARPETA_BASES, previo["base"]) \
                    if previo.get("base") else ""
            # Lo que sigue, para las devoluciones de antes de la 4.2
            elif fichero.get("creado"):
                # El registro, como estaba: sin el fichero si no venia de la extraccion
                if not fichero.get("registrado"):
                    origenes.pop(nombre)
                if fichero.get("huella_previa"):
                    huellas[nombre] = fichero["huella_previa"]
                else:
                    huellas.pop(nombre, None)
            elif fichero.get("huella_previa"):
                huellas[nombre] = fichero["huella_previa"]
                bases[nombre] = os.path.join(carpeta, fichero["nombre"])
        try:
            escribir_registro_origenes(carpeta_copia, origenes, huellas, registro["ramas"],
                                       raices=registro["raices"])
            actualizar_base(carpeta_copia, bases)
        except OSError:
            pass
    return restaurados, fallidos, _recuperar_no_elegidas(restaurados)
