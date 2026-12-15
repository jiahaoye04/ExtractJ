"""Lo que escribe en las carpetas: Actualizar, Devolver al origen y deshacer. Sin ventana."""

import json
import os
import shutil
import stat
import time
from datetime import datetime

from extractj.extraccion import carpeta_nueva, ficha
from extractj.filtros import filtros_vacios
from extractj.git import rama_git
from extractj.registro import (
    FIRMA_PROGRAMA, MARCADOR_GUARDADO, actualizar_base, borrar_carpeta,
    escribir_registro_origenes, huella_fichero, leer_registro, leer_registro_completo,
)
from extractj.revision import (
    CARPETA_DEVOLUCIONES, SUBCARPETA_ANTES_DESHACER, carpetas_que_faltan, nombre_unico,
)
from extractj.rutas import nombre_carpeta, normalizar_ruta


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


def actualizar_ficheros(carpeta, filas, marcadas, avisar=None):
    """Sustituye las copias marcadas por su original y pone al dia el registro.
    Devuelve (cuantas, fallidos, error del registro)."""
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
    # es la referencia con la que Devolver al origen detecta conflictos.
    hechas = []
    for fila in filas:
        if fila["origen"] and fila["estado"] in ("igual", "actualizado"):
            huella = huella_fichero(fila["local"])
            if huella:
                hechas.append((fila, huella))
    return actualizadas, fallidos, _poner_al_dia(
        carpeta, [f for f in filas if f["origen"]], hechas)


def _poner_al_dia(carpeta, filas, hechas):
    """Registro y texto base de una carpeta. 'filas', las que tienen original;
    'hechas', [(fila, huella)] de las que ahora son iguales que el suyo.
    Devuelve '' o el error."""
    registro = leer_registro_completo(carpeta) or {"origenes": {}, "huellas": {}, "ramas": {}}
    origenes, huellas, ramas = registro["origenes"], registro["huellas"], registro["ramas"]
    bases, cache = {}, {}
    for fila in filas:
        origenes[fila["nombre"]] = fila["origen"]
    for fila, huella in hechas:
        huellas[fila["nombre"]] = huella
        bases[fila["nombre"]] = fila["local"]
        fila["rama"] = fila["rama_actual"] = ramas[fila["nombre"]] = \
            rama_git(os.path.dirname(fila["origen"]), cache)
    try:
        escribir_registro_origenes(carpeta, origenes, huellas, ramas)
        actualizar_base(carpeta, bases)
    except OSError as error:
        return str(error)
    return ""


# -- devolver --------------------------------------------------------------------

def separar_movidas(filas):
    """(validas, movidas): las movidas han cambiado desde el analisis, por un lado
    o por el otro, y no se tocan. Un fichero que se iba a crear se ha movido si
    ahora ya existe."""
    validas, movidas = [], []
    for fila in filas:
        if fila["estado"] == "crear":
            igual = (huella_fichero(fila["local"]) == fila["h_local"]
                     and not os.path.lexists(fila["destino"]))
        else:
            igual = (huella_fichero(fila["local"]) == fila["h_local"]
                     and huella_fichero(fila["origen"]) == fila["h_origen"])
        (validas if igual else movidas).append(fila)
    return validas, movidas


def copia_seguridad(filas, almacen):
    """Copia los originales que se van a sobrescribir. Devuelve (copia, None) o
    (None, error). El marcador se escribe ya aqui, con todo pendiente: si algo se
    corta a medias, la carpeta queda firmada y la limpieza la puede borrar."""
    ahora = datetime.now()
    carpeta, usados = "", set()
    try:
        carpeta = carpeta_nueva(os.path.join(almacen, CARPETA_DEVOLUCIONES),
                                ahora.strftime("%Y-%m-%d_%H-%M-%S") + "_Devolucion")
        for fila in filas:
            fila["aplicado"] = False
            # Lo que se crea no tiene original que guardar: deshacer es borrarlo
            fila["creado"] = fila["estado"] == "crear"
            fila["creadas"] = []
            if fila["creado"]:
                fila["guardado_como"] = ""
                continue
            fila["guardado_como"] = nombre_unico(carpeta, fila["nombre"], usados)
            shutil.copy2(fila["origen"], os.path.join(carpeta, fila["guardado_como"]))
        copia = {"carpeta": carpeta, "fecha": ahora, "filas": filas}
        _marcar_copia(copia)
    except OSError as error:
        if carpeta:
            borrar_carpeta(carpeta, ignore_errors=True)
        return None, str(error)
    return copia, None


def _ficha_devuelta(carpeta, f):
    """Lo que apunta el marcador de cada fichero. Uno creado no tiene copia: en
    'huella_previa' va la referencia que tenia el registro (para dejarlo como
    estaba al deshacer) y se apuntan las carpetas que se crearon."""
    ficha = {
        "nombre": f["guardado_como"],
        "original": f["origen"] or f["destino"],
        "copia": f["local"],
        "carpeta_copia": f["carpeta"],
        "nombre_copia": f["nombre"],
        "huella_previa": f.get("base") if f["creado"] else f["h_origen"],
        "huella_nueva": f["h_local"],
        "bytes": 0 if f["creado"] else os.path.getsize(os.path.join(carpeta, f["guardado_como"])),
        "aplicado": f["aplicado"],
    }
    if f["creado"]:
        ficha.update(creado=True, carpetas_creadas=list(f["creadas"]),
                     registrado=bool(f.get("perdido")))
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


def devolver_ficheros(copia, avisar=None):
    """Escribe cada copia en su original, o lo crea. Devuelve (devueltas, fallidos)."""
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
            shutil.copy2(fila["local"], fila["origen"])
            fila["aplicado"] = True
            devueltas.append(fila)
        except OSError as error:
            # A medio escribir tambien hay que poder deshacerlo
            fila["aplicado"] = huella_fichero(fila["origen"]) != fila["h_origen"]
            fallidos.append("%s: %s" % (fila["nombre"], error))
    try:
        _marcar_copia(copia)
    except OSError:
        pass
    return devueltas, fallidos


def registrar_devolucion(filas, devueltas):
    """El registro de cada carpeta: el original de cada fichero y, donde copia y
    original son ahora iguales, la nueva referencia. Devuelve los errores."""
    hechas = {id(f) for f in devueltas}
    por_carpeta = {}
    for fila in filas:
        por_carpeta.setdefault(fila["carpeta"], []).append(fila)
    errores = []
    for carpeta, suyas in por_carpeta.items():
        if not any(id(f) in hechas for f in suyas) and leer_registro(carpeta) is None:
            continue                     # sin registro y sin cambios: no se crea nada
        con_origen = [f for f in suyas if f["origen"] and f["estado"] != "no_registrado"]
        error = _poner_al_dia(carpeta, con_origen, [
            (f, f["h_local"]) for f in con_origen
            if f["h_local"] and (id(f) in hechas or f["estado"] == "igual")])
        if error:
            errores.append("%s (%s)" % (carpeta, error))
    return errores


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


def restaurar_originales(carpeta, ficheros):
    """Vuelve a poner los originales guardados en 'carpeta'; lo que creo la
    devolucion, se borra (y sus carpetas, si quedan vacias). Lo que hay ahora se
    guarda antes en _antes_de_deshacer. Devuelve (restaurados, fallidos)."""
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
                os.makedirs(os.path.dirname(original), exist_ok=True)
                shutil.copy2(os.path.join(carpeta, fichero["nombre"]), original)
            restaurados.append(fichero)
        except OSError as error:
            fallidos.append("%s: %s" % (os.path.basename(original), error))

    # La referencia de la copia vuelve a ser el original restaurado: asi esos
    # ficheros salen otra vez como 'Cambiado' y se pueden volver a devolver.
    por_carpeta = {}
    for fichero in restaurados:
        por_carpeta.setdefault(fichero.get("carpeta_copia", ""), []).append(fichero)
    for carpeta_copia, suyos in por_carpeta.items():
        registro = leer_registro(carpeta_copia) if carpeta_copia else None
        if not registro:
            continue
        origenes, huellas = registro
        bases = {}
        for fichero in suyos:
            nombre = fichero.get("nombre_copia")
            if nombre not in origenes or normalizar_ruta(
                    origenes[nombre]) != normalizar_ruta(fichero["original"]):
                continue
            if fichero.get("creado"):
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
            escribir_registro_origenes(carpeta_copia, origenes, huellas)
            actualizar_base(carpeta_copia, bases)
        except OSError:
            pass
    return restaurados, fallidos
