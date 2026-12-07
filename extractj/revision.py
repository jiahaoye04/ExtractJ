"""Actualizar carpeta y Devolver al origen: localizar originales, estados, orden, pestañas y copias de seguridad."""

import filecmp
import os
import re
import time
import unicodedata

from extractj.extraccion import CARPETA_SUSTITUIDOS
from extractj.git import rama_git
from extractj.registro import (
    borrar_carpeta_guardada, es_preexistente, ficheros_de_carpeta, huella_fichero,
    leer_contenido_guardado, leer_registro, leer_registro_completo, leer_registro_origenes,
)
from extractj.rutas import acortar, nombre_carpeta, normalizar_ruta
from extractj.tareas import comprobar_cancelado

PREFIJO_CONSTANTE = "Constante"

# Devolver al origen. Los originales que se sobrescriben se guardan en esta
# subcarpeta del almacen y se limpian con lo primero que se cumpla: una
# antiguedad en dias o un numero maximo de devoluciones.
CARPETA_DEVOLUCIONES = "_devoluciones"
SUBCARPETA_ANTES_DESHACER = "_antes_de_deshacer"

# Carpetas que no se recorren al buscar por nombre: control de versiones,
# configuracion del IDE y salidas de compilacion. En build/classes de Eclipse
# hay copias de .properties y .xml que darian falsos "varios candidatos".
# A los Java no les afecta: se localizan por package, sin recorrer nada.
DIRS_IGNORADOS = {".git", ".svn", ".hg", ".idea", ".settings", ".metadata",
                  "node_modules", "bin", "build", "target", "out", "classes"}

# Estados de cada fichero en la vista previa: (etiqueta, etiqueta de color).
ESTADOS = {
    "cambiado": ("Cambiado", "cambiado"),
    "igual": ("Igual", "igual"),
    "actualizado": ("Actualizado", "igual"),
    "varios": ("Varios candidatos", "aviso"),
    "no_encontrado": ("No encontrado", "error"),
    "error": ("Error al leer", "error"),
}

# Estados al devolver al origen. Los MARCABLES son los que se pueden enviar;
# solo 'cambiado' sale marcado de serie.
ESTADOS_DEVOLVER = {
    "cambiado": ("Cambiado", "cambiado"),
    "igual": ("Igual", "igual"),
    "devuelto": ("Devuelto", "igual"),
    "conflicto": ("Conflicto", "aviso"),
    "sin_referencia": ("Sin referencia", "aviso"),
    "origen_nuevo": ("Cambio el original", "igual"),
    "no_registrado": ("No registrado", "igual"),
    "varios": ("Varios candidatos", "aviso"),
    "no_encontrado": ("No encontrado", "error"),
    "error": ("Error al leer", "error"),
}
MARCABLES_DEVOLVER = {"cambiado", "conflicto", "sin_referencia"}
EXPLICACION_DEVOLVER = {
    "cambiado": "Solo ha cambiado la copia: se puede devolver sin riesgo.",
    "conflicto": "Han cambiado la copia Y el original. Si lo devuelves, se pierde "
                 "lo del original (queda en la copia de seguridad).",
    "sin_referencia": "No hay registro de como era al extraerlo: no se sabe si el "
                      "original ha cambiado por su lado.",
    "origen_nuevo": "Solo ha cambiado el original: no hay nada que devolver.",
    "no_registrado": "No viene de la extraccion (nuevo o renombrado): se ignora.",
    "igual": "La copia y el original son iguales: no hay nada que devolver.",
    "devuelto": "Devuelto en esta sesion. Se puede deshacer desde el historial.",
    "varios": "Hay varios originales posibles: doble clic para elegir el bueno.",
    "no_encontrado": "No se encuentra el original: doble clic para indicarlo a mano.",
    "error": "No se ha podido leer la copia o el original.",
}
VIAS = {
    "registro": "Registro",
    "package": "Package",
    "nombre": "Nombre",
    "elegido": "Elegido a mano",
    "": "",
}

# Orden de los estados en las tablas: por importancia, no alfabetico. Arriba, lo
# que pide una decision; abajo, lo que no tiene nada que hacer.
ORDEN_ESTADOS = ["conflicto", "cambiado", "sin_referencia", "varios", "no_encontrado",
                 "error", "devuelto", "actualizado", "origen_nuevo", "no_registrado",
                 "igual"]

# Pestanas de las tablas: (clave, etiqueta, estados). None = no depende del
# estado: 'todos' son todos y 'marcados', los que tienen la casilla puesta.
_PROBLEMAS = ("varios", "no_encontrado", "error")
GRUPOS_DEVOLVER = [
    ("todos", "Todos", None),
    ("marcados", "Marcados", None),
    ("pendientes", "Para devolver", ("cambiado", "conflicto", "sin_referencia")),
    ("hechos", "Devueltos", ("devuelto",)),
    ("sin_cambios", "Sin cambios", ("igual", "origen_nuevo", "no_registrado")),
    ("problemas", "Problemas", _PROBLEMAS),
]
GRUPOS_ACTUALIZAR = [
    ("todos", "Todos", None),
    ("marcados", "Marcados", None),
    ("pendientes", "Para actualizar", ("cambiado",)),
    ("hechos", "Actualizados", ("actualizado",)),
    ("sin_cambios", "Sin cambios", ("igual",)),
    ("problemas", "Problemas", _PROBLEMAS),
]
_PATRON_PACKAGE = re.compile(
    rb"^\s*package\s+([A-Za-z_$][\w$]*(?:\s*\.\s*[A-Za-z_$][\w$]*)*)\s*;", re.M)


def leer_package(ruta):
    """Devuelve el package de un .java ('com.ejemplo.app'), '' si no declara
    ninguno (paquete por defecto) o None si no se puede leer.

    Se trabaja en bytes y solo con los primeros 64 KB: el package siempre va
    arriba, y asi da igual que el fichero este en UTF-8 o en Windows-1252.
    Antes se quitan los comentarios: es muy habitual que la cabecera de
    copyright vaya en un bloque /** ... */ justo encima de la linea del package.
    """
    try:
        with open(ruta, "rb") as fichero:
            datos = fichero.read(64 * 1024)
    except OSError:
        return None
    datos = re.sub(rb"/\*.*?\*/", b" ", datos, flags=re.S)
    datos = re.sub(rb"//[^\n]*", b"", datos)
    encontrado = _PATRON_PACKAGE.search(datos)
    if not encontrado:
        return ""
    return re.sub(rb"\s", b"", encontrado.group(1)).decode("ascii", "replace")


def _sin_repetidos(rutas):
    vistas = set()
    limpias = []
    for ruta in rutas:
        clave = normalizar_ruta(ruta)
        if clave not in vistas:
            vistas.add(clave)
            limpias.append(os.path.normpath(ruta))
    return limpias


def indexar_por_nombre(raices, nombres, excluir, avisar=None, cancelar=None):
    """Recorre las raices UNA vez y apunta donde esta cada nombre buscado.

    Solo se guardan los nombres que interesan (en minusculas), asi el indice
    ocupa poco aunque las raices tengan miles de ficheros. 'excluir' son
    carpetas que no hay que mirar: la propia carpeta que se actualiza y el
    almacen de copias, por si cuelgan de una raiz.
    """
    buscados = {n.lower() for n in nombres}
    excluidas = {normalizar_ruta(e) for e in excluir if e}
    indice = {}
    for raiz in raices:
        if avisar:
            avisar("Buscando por nombre en " + acortar(raiz, 60) + "...")
        for carpeta, subcarpetas, ficheros in os.walk(raiz):
            comprobar_cancelado(cancelar)
            subcarpetas[:] = [
                d for d in subcarpetas
                if d.lower() not in DIRS_IGNORADOS
                and normalizar_ruta(os.path.join(carpeta, d)) not in excluidas]
            for nombre in ficheros:
                clave = nombre.lower()
                if clave in buscados:
                    indice.setdefault(clave, []).append(os.path.join(carpeta, nombre))
    return indice


def anotar_ramas(filas, carpeta):
    """Pone en cada fila la rama apuntada al extraer ('rama') y la que tiene
    ahora el repositorio de su original ('rama_actual')."""
    registro = leer_registro_completo(carpeta)
    ramas = registro["ramas"] if registro else {}
    cache = {}
    for fila in filas:
        original = fila["origen"] or fila.get("perdido")
        fila["rama"] = ramas.get(fila["nombre"], "")
        fila["rama_actual"] = rama_git(os.path.dirname(original), cache) if original else ""
    return filas


def en_otra_rama(fila):
    """True si se sabe la rama de las dos veces y no es la misma."""
    return bool(fila.get("rama") and fila.get("rama_actual")
                and fila["rama"] != fila["rama_actual"])


def aviso_ramas(filas):
    """Texto de la franja de aviso, o '' si todo sigue en su rama."""
    cambios = {}
    for fila in filas:
        if en_otra_rama(fila):
            clave = (fila["rama"], fila["rama_actual"])
            cambios[clave] = cambios.get(clave, 0) + 1
    if not cambios:
        return ""
    varios = len(cambios) > 1 or sum(cambios.values()) < len(filas)
    lineas = []
    for (antes, ahora), cuantos in sorted(cambios.items(), key=lambda c: -c[1]):
        linea = "Extrajiste en '%s' y ahora el repo esta en '%s'" % (antes, ahora)
        lineas.append(linea + "  (%d de %d ficheros)" % (cuantos, len(filas))
                      if varios else linea)
    if len(lineas) > 3:
        lineas = lineas[:3] + ["... y %d cambios de rama mas" % (len(lineas) - 3)]
    return "\n".join(lineas)


def estado_frente_a(local, origen):
    """'igual', 'cambiado' o 'error' comparando el CONTENIDO, no la fecha."""
    try:
        return "igual" if filecmp.cmp(local, origen, shallow=False) else "cambiado"
    except OSError:
        return "error"


def analizar_carpeta(carpeta, raices, excluir=(), avisar=None, cancelar=None,
                     nombres=None):
    """Localiza el original de cada fichero de la carpeta y lo compara.

    Orden de busqueda por fichero:
      1. El registro que dejo una actualizacion anterior, si el original
         sigue existiendo.
      2. Si es .java: raiz + package + nombre, probado en cada raiz.
      3. Por nombre en todas las raices (indice construido una sola vez).
    Devuelve una lista de dicts, uno por fichero. Con 'nombres', solo esos.
    """
    registro = leer_registro_origenes(carpeta)
    nombres = ficheros_de_carpeta(carpeta) if nombres is None else nombres
    propia = normalizar_ruta(carpeta)

    filas = []
    pendientes = []
    for nombre in nombres:
        comprobar_cancelado(cancelar)
        local = os.path.join(carpeta, nombre)
        fila = {"nombre": nombre, "local": local, "candidatos": [], "origen": None,
                "via": "", "estado": "no_encontrado", "marcado": False}

        registrado = registro.get(nombre)
        if registrado and os.path.isfile(registrado):
            fila["candidatos"], fila["via"] = [os.path.normpath(registrado)], "registro"
        elif nombre.lower().endswith(".java"):
            paquete = leer_package(local)
            if paquete is not None:
                relativa = paquete.replace(".", os.sep)
                encontrados = [os.path.join(r, relativa, nombre) for r in raices]
                encontrados = [c for c in encontrados if os.path.isfile(c)]
                if encontrados:
                    fila["candidatos"], fila["via"] = _sin_repetidos(encontrados), "package"

        if not fila["candidatos"]:
            pendientes.append(fila)
        filas.append(fila)

    # Lo que no ha salido por registro ni por package, por nombre.
    if pendientes:
        indice = indexar_por_nombre(raices, [f["nombre"] for f in pendientes],
                                    list(excluir) + [carpeta], avisar, cancelar)
        for fila in pendientes:
            encontrados = [c for c in indice.get(fila["nombre"].lower(), [])
                           if normalizar_ruta(os.path.dirname(c)) != propia]
            if encontrados:
                fila["candidatos"], fila["via"] = _sin_repetidos(encontrados), "nombre"

    if avisar:
        avisar("Comparando contenidos...")
    for fila in filas:
        comprobar_cancelado(cancelar)
        resolver_fila(fila)
    return anotar_ramas(filas, carpeta)


def resolver_fila(fila, origen=None):
    """Fija el estado de una fila segun sus candidatos (o el origen elegido)."""
    if origen:
        fila["origen"] = os.path.normpath(origen)
    elif len(fila["candidatos"]) == 1:
        fila["origen"] = fila["candidatos"][0]
    else:
        fila["origen"] = None

    if fila["origen"]:
        fila["estado"] = estado_frente_a(fila["local"], fila["origen"])
    elif fila["candidatos"]:
        fila["estado"] = "varios"
    else:
        fila["estado"] = "no_encontrado"
    fila["marcado"] = fila["estado"] == "cambiado"
    return fila


def texto_orden(texto):
    """Clave para ordenar texto sin distinguir mayusculas ni tildes."""
    plano = unicodedata.normalize("NFD", str(texto or ""))
    return "".join(c for c in plano if not unicodedata.combining(c)).casefold()


def ordenar_filas(filas, columna, inverso=False):
    """Copia ordenada de las filas. El desempate es siempre el nombre del
    fichero, de la A a la Z, tambien con el orden invertido."""
    def clave(fila):
        if columna == "estado":
            estado = fila["estado"]
            return ORDEN_ESTADOS.index(estado) if estado in ORDEN_ESTADOS \
                else len(ORDEN_ESTADOS)
        if columna == "carpeta":
            return texto_orden(nombre_carpeta(fila.get("carpeta", "")))
        if columna == "via":
            return texto_orden(VIAS.get(fila.get("via", ""), ""))
        if columna == "origen":
            # Sin original van juntas al final: su texto es un aviso, no una ruta.
            return (0 if fila.get("origen") else 1, texto_orden(fila.get("origen")))
        return texto_orden(fila["nombre"])

    ordenadas = sorted(filas, key=lambda f: texto_orden(f["nombre"]))
    ordenadas.sort(key=clave, reverse=bool(inverso))      # sort es estable
    return ordenadas


def fila_en_grupo(fila, clave, grupos):
    if clave == "todos":
        return True
    if clave == "marcados":
        return bool(fila.get("marcado"))
    estados = next(e for c, _, e in grupos if c == clave)
    return fila["estado"] in estados


def contar_grupos(filas, grupos):
    """{clave de pestana: cuantas filas tiene}."""
    return {clave: sum(1 for f in filas if fila_en_grupo(f, clave, grupos))
            for clave, _, _ in grupos}


def estado_devolucion(local_h, origen_h, base_h):
    """Decide el estado de un fichero a partir de tres huellas.

    local_h  = la copia ahora;  origen_h = el original ahora;
    base_h   = como eran los dos la ultima vez que coincidieron (None si la
               carpeta no trae registro de la extraccion).
    """
    if local_h is None or origen_h is None:
        return "error"
    if local_h == origen_h:
        return "igual"
    if not base_h:
        return "sin_referencia"
    if origen_h == base_h:
        return "cambiado"          # solo se ha tocado la copia
    if local_h == base_h:
        return "origen_nuevo"      # solo se ha tocado el original
    return "conflicto"             # los dos


def evaluar_devolucion(fila):
    """Rellena huellas y estado de una fila que ya tiene 'origen'."""
    fila["h_local"] = huella_fichero(fila["local"])
    fila["h_origen"] = huella_fichero(fila["origen"]) if fila["origen"] else None
    if not fila["origen"]:
        fila["estado"] = "varios" if fila["candidatos"] else "no_encontrado"
    else:
        fila["estado"] = estado_devolucion(fila["h_local"], fila["h_origen"],
                                           fila.get("base"))
    fila["marcado"] = fila["estado"] == "cambiado"
    return fila


def analizar_devolucion(carpeta, raices, excluir=(), avisar=None, cancelar=None):
    """Filas de 'Devolver al origen' para UNA carpeta de copias.

    Si la carpeta trae registro (toda extraccion de la 2.2 lo deja, y las
    actualizaciones tambien), manda el registro: lo que no este en el es un
    fichero nuevo o renombrado y se ignora. Si no trae, se busca igual que en
    Actualizar carpeta y, como no hay referencia, nada sale marcado.

    En una carpeta que ya existia (la Constante), lo que no esta en el registro
    no es nuevo: ya estaba antes de extraer encima. Esos tambien se buscan.
    """
    registro = leer_registro(carpeta)
    if registro and registro[0]:
        origenes, huellas = registro
        filas = []
        for nombre in ficheros_de_carpeta(carpeta):
            comprobar_cancelado(cancelar)
            fila = {"nombre": nombre, "local": os.path.join(carpeta, nombre),
                    "carpeta": carpeta, "candidatos": [], "origen": None,
                    "via": "registro", "base": huellas.get(nombre),
                    "estado": "no_registrado", "marcado": False}
            origen = origenes.get(nombre)
            if origen:
                if os.path.isfile(origen):
                    fila["origen"] = os.path.normpath(origen)
                    fila["candidatos"] = [fila["origen"]]
                else:
                    fila["perdido"] = origen
                evaluar_devolucion(fila)
            filas.append(fila)
        sueltos = [f["nombre"] for f in filas if f["estado"] == "no_registrado"]
        if sueltos and raices and es_preexistente(carpeta):
            hallados = {}
            for fila in analizar_carpeta(carpeta, raices, excluir, avisar, cancelar,
                                         sueltos):
                if fila["candidatos"]:
                    fila["carpeta"], fila["base"] = carpeta, None
                    hallados[fila["nombre"]] = evaluar_devolucion(fila)
            filas = [hallados.get(f["nombre"], f) for f in filas]
        if avisar:
            avisar("Comparando contenidos...")
        return anotar_ramas(filas, carpeta)

    filas = analizar_carpeta(carpeta, raices, excluir, avisar, cancelar)
    for fila in filas:
        comprobar_cancelado(cancelar)
        fila["carpeta"] = carpeta
        fila["base"] = None
        evaluar_devolucion(fila)
    return filas


def copias_de_seguridad(almacen, subcarpeta, tipo):
    """[(marca de tiempo, carpeta)] de las copias de un tipo, mas nuevas
    primero. Solo cuentan las que llevan el marcador de ExtractJ."""
    base = os.path.join(almacen, subcarpeta)
    try:
        nombres = os.listdir(base)
    except OSError:
        return []
    lista = []
    for nombre in nombres:
        carpeta = os.path.join(base, nombre)
        datos = leer_contenido_guardado(carpeta) if os.path.isdir(carpeta) else None
        if not datos or datos.get("tipo") != tipo:
            continue
        try:
            marca = float(datos.get("marca_tiempo") or 0)
        except (TypeError, ValueError):
            marca = 0.0
        lista.append((marca, carpeta))
    lista.sort(reverse=True)
    return lista


def devoluciones_sobrantes(almacen, dias, maximo, ahora=None):
    """Las copias de seguridad que ya no caben: mas viejas que 'dias' o mas alla
    de las 'maximo' mas recientes de su tipo. Lo primero que se cumpla. Cuentan
    por separado las devoluciones y lo sustituido al extraer encima."""
    ahora = time.time() if ahora is None else ahora
    limite = ahora - dias * 86400
    sobrantes = []
    for subcarpeta, tipo in ((CARPETA_DEVOLUCIONES, "devolucion"),
                             (CARPETA_SUSTITUIDOS, "sustitucion")):
        for indice, (marca, carpeta) in enumerate(
                copias_de_seguridad(almacen, subcarpeta, tipo)):
            if indice >= maximo or marca < limite:
                sobrantes.append(carpeta)
    return sobrantes


def limpiar_devoluciones(almacen, dias, maximo):
    """Borra las copias sobrantes. Solo toca carpetas con marcador."""
    borradas = 0
    for carpeta in devoluciones_sobrantes(almacen, dias, maximo):
        if borrar_carpeta_guardada(carpeta):
            borradas += 1
    return borradas


def nombre_unico(carpeta, nombre, usados):
    """'Foo.java', 'Foo_2.java'... sin repetir dentro de 'usados' (minusculas)."""
    base, ext = os.path.splitext(nombre)
    candidato, contador = nombre, 2
    while candidato.lower() in usados or os.path.exists(os.path.join(carpeta, candidato)):
        candidato = "%s_%d%s" % (base, contador, ext)
        contador += 1
    usados.add(candidato.lower())
    return candidato


def cambios_sin_devolver(carpeta, cancelar=None):
    """Lo que se perderia al borrar una carpeta de copias.

    Devuelve (cambiados, nuevos): ficheros del registro cuya copia ya no es
    como se extrajo (y tampoco igual al original), y ficheros que no vienen
    de la extraccion. Sin registro con huellas no se puede saber: (0, 0).
    """
    registro = leer_registro(carpeta)
    if not registro or not registro[1]:
        return 0, 0
    origenes, huellas = registro
    cambiados, nuevos = 0, 0
    try:
        nombres = ficheros_de_carpeta(carpeta)
    except OSError:
        return 0, 0
    for nombre in nombres:
        comprobar_cancelado(cancelar)
        if nombre not in origenes:
            nuevos += 1
            continue
        base = huellas.get(nombre)
        if not base:
            continue
        local = os.path.join(carpeta, nombre)
        if huella_fichero(local) == base:
            continue
        origen = origenes[nombre]
        try:
            if os.path.isfile(origen) and filecmp.cmp(local, origen, shallow=False):
                continue
        except OSError:
            pass
        cambiados += 1
    return cambiados, nuevos
