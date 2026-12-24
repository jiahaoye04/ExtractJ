"""Actualizar carpeta y Devolver al origen: localizar originales, estados, orden, pestañas y copias de seguridad."""

import filecmp
import hashlib
import os
import re
import time
import unicodedata

from extractj.extraccion import CARPETA_SUSTITUIDOS
from extractj.git import hay_workspace, raiz_git, rama_git
from extractj.registro import (
    borrar_carpeta_guardada, es_preexistente, ficheros_de_carpeta, firma_fichero, huella_fichero,
    leer_con_formato, leer_contenido_guardado, leer_registro_completo, registro_vacio,
    solo_cambia_el_formato,
)
from extractj.rutas import acortar, nombre_carpeta, normalizar_ruta
from extractj.tareas import comprobar_cancelado
from extractj.textos import plural, tx
from extractj.workspaces import Traslado

PREFIJO_CONSTANTE = "Constante"

# Devolver al origen. Los originales que se sobrescriben se guardan en esta
# subcarpeta del almacen y se limpian con lo primero que se cumpla: una
# antiguedad en dias o un numero maximo de devoluciones.
CARPETA_DEVOLUCIONES = "_devoluciones"
SUBCARPETA_ANTES_DESHACER = "_antes_de_deshacer"
SUBCARPETA_COPIAS = "_copias"          # las copias que cambian de formato al devolver
SUBCARPETA_BASES = "_bases"            # el texto base que tenia cada una

# Carpetas que no se recorren al buscar por nombre: control de versiones,
# configuracion del IDE y salidas de compilacion. En build/classes de Eclipse
# hay copias de .properties y .xml que darian falsos "varios candidatos".
# A los Java no les afecta: se localizan por package, sin recorrer nada.
DIRS_IGNORADOS = {".git", ".svn", ".hg", ".idea", ".settings", ".metadata",
                  "node_modules", "bin", "build", "target", "out", "classes"}

# Estados de cada fichero y el tono con que se pinta. Su nombre esta en los
# textos ('estado.cambiado') y, al devolver, tambien lo que significa.
ESTADOS = {
    "cambiado": "cambiado", "igual": "normal", "actualizado": "hecho",
    "varios": "aviso", "no_encontrado": "error", "error": "error", "ignorado": "normal",
}

# Estados al devolver al origen. Los MARCABLES son los que se pueden enviar;
# solo 'cambiado' sale marcado de serie. 'crear' es un fichero que no esta en el
# origen pero se sabe donde iria: la devolucion forzada lo crea (y las carpetas
# que falten). 'ignorado', un problema que el usuario ha decidido no ver mas.
# 'solo_formato', mismo texto con otra codificacion u otros saltos de linea.
# 'sin_workspace', su worktree se ha borrado: alli no se puede crear nada. 'creado' es lo
# devuelto que no estaba en el origen. 'no_elegida', una copia que se descarto al devolver
# otra al mismo original: no avisa de nada, pero nunca se borra.
ESTADOS_DEVOLVER = {
    "cambiado": "cambiado", "igual": "normal", "devuelto": "hecho", "creado": "hecho",
    "conflicto": "aviso", "sin_referencia": "aviso", "origen_nuevo": "normal",
    "crear": "aviso", "no_registrado": "aviso", "varios": "aviso",
    "no_encontrado": "error", "error": "error", "ignorado": "normal",
    "solo_formato": "normal", "sin_workspace": "error", "no_elegida": "normal",
}
MARCABLES_DEVOLVER = {"cambiado", "conflicto", "sin_referencia", "crear"}

# Orden de los estados en las tablas: por importancia, no alfabetico. Arriba, lo
# que pide una decision; abajo, lo que no tiene nada que hacer.
ORDEN_ESTADOS = ["conflicto", "cambiado", "sin_referencia", "sin_workspace", "crear", "varios",
                 "no_registrado", "no_encontrado", "error", "devuelto", "creado",
                 "actualizado", "no_elegida", "origen_nuevo", "solo_formato", "ignorado", "igual"]

# Pestanas de las tablas: (clave, estados). None = no depende del estado: 'todos'
# son todos y 'marcados', los que tienen la casilla puesta.
_PROBLEMAS = ("varios", "no_encontrado", "error")
# Al devolver, tambien lo que no esta en el origen. Son los que se pueden ignorar.
PROBLEMAS_DEVOLVER = ("crear", "no_registrado", "sin_workspace") + _PROBLEMAS
PROBLEMAS = {"devolver": PROBLEMAS_DEVOLVER, "actualizar": _PROBLEMAS}
GRUPOS_DEVOLVER = [
    ("todos", None),
    ("marcados", None),
    ("pendientes", ("cambiado", "conflicto", "sin_referencia")),
    ("hechos", ("devuelto", "creado")),
    ("sin_cambios", ("igual", "origen_nuevo", "solo_formato", "ignorado", "no_elegida")),
    ("problemas", PROBLEMAS_DEVOLVER),
]
GRUPOS_ACTUALIZAR = [
    ("todos", None),
    ("marcados", None),
    ("pendientes", ("cambiado",)),
    ("hechos", ("actualizado",)),
    ("sin_cambios", ("igual", "ignorado")),
    ("problemas", _PROBLEMAS),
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
            avisar(tx("analisis.buscando", ruta=acortar(raiz, 60)))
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
    """Pone en cada fila la rama apuntada al extraer ('rama') y la que tiene ahora el
    repositorio de su original ('rama_actual'), que es el de 'raiz'."""
    registro = leer_registro_completo(carpeta)
    ramas = registro["ramas"] if registro else {}
    cache, cache_raices = {}, {}
    for fila in filas:
        original = fila["origen"] or fila.get("perdido") or fila.get("destino")
        fila["rama"], fila["rama_actual"] = ramas.get(fila["nombre"], ""), ""
        if original and fila["estado"] != "sin_workspace":
            fila["rama_actual"] = rama_git(os.path.dirname(original), cache)
            fila["raiz"] = raiz_git(os.path.dirname(original), cache_raices)
    return filas


def cambia_de_workspace(fila):
    """True si la copia salio de un workspace ('de_raiz') y su original es ahora el de
    otro ('raiz')."""
    antes, ahora = fila.get("de_raiz"), fila.get("raiz")
    return bool(antes and ahora) and normalizar_ruta(antes) != normalizar_ruta(ahora)


def en_otra_rama(fila):
    """True si se sabe la rama de las dos veces y no es la misma. Al pasar de un workspace
    a otro lo es siempre, y se avisa de otra manera; si se ha elegido a mano, no se sabe
    si el usuario se ha dado cuenta."""
    return bool(fila.get("rama") and fila.get("rama_actual")
                and fila["rama"] != fila["rama_actual"]
                and (fila.get("via") == "elegido" or not cambia_de_workspace(fila)))


def aviso_workspaces(filas, nombre):
    """Texto de la franja de Actualizar si los originales son de otro workspace que las
    copias. 'nombre(raiz)', como se llama cada uno."""
    cambios = [f for f in filas if f["origen"] and cambia_de_workspace(f)]
    pares = {(nombre(f["de_raiz"]), nombre(f["raiz"])): None for f in cambios}
    return "\n".join(tx("workspace.aviso_actualizar", antes=antes, ahora=ahora)
                     for antes, ahora in pares)


def aviso_borrados(filas, nombre):
    """Texto de la franja de Devolver con los workspaces que ya no existen, o ''."""
    borrados = {nombre(f["raiz"]): None for f in filas if f["estado"] == "sin_workspace"}
    return "\n".join(tx("workspace.aviso_borrado", workspace=w) for w in borrados)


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
        linea = tx("rama.aviso", antes=antes, ahora=ahora)
        lineas.append(tx("rama.aviso_parte", aviso=linea, n=cuantos, total=len(filas))
                      if varios else linea)
    if len(lineas) > 3:
        lineas = lineas[:3] + [tx("rama.aviso_mas", n=len(lineas) - 3)]
    return "\n".join(lineas)


def estado_frente_a(local, origen):
    """'igual', 'cambiado' o 'error' comparando el CONTENIDO, no la fecha."""
    try:
        return "igual" if filecmp.cmp(local, origen, shallow=False) else "cambiado"
    except OSError:
        return "error"


def analizar_carpeta(carpeta, raices, excluir=(), avisar=None, cancelar=None,
                     nombres=None, traslado=None):
    """Localiza el original de cada fichero de la carpeta y lo compara.

    Orden de busqueda por fichero:
      1. El registro que dejo una actualizacion anterior, si el original
         sigue existiendo.
      2. Si es .java: raiz + package + nombre, probado en cada raiz.
      3. Por nombre en todas las raices (indice construido una sola vez).
    Devuelve una lista de dicts, uno por fichero. Con 'nombres', solo esos. Con
    'traslado' (workspaces.Traslado), los originales del registro son los de otro
    workspace: si uno no esta alli, se busca, pero no se vuelve al de antes.
    """
    registro = leer_registro_completo(carpeta) or registro_vacio()
    traslado = traslado or Traslado()
    de_raices = traslado.raices(registro)
    nombres = ficheros_de_carpeta(carpeta) if nombres is None else nombres
    propia = normalizar_ruta(carpeta)

    filas = []
    pendientes = []
    for nombre in nombres:
        comprobar_cancelado(cancelar)
        local = os.path.join(carpeta, nombre)
        fila = {"nombre": nombre, "local": local, "candidatos": [], "origen": None,
                "via": "", "estado": "no_encontrado", "marcado": False,
                "de_raiz": de_raices.get(nombre, "")}

        registrado = traslado.llevar(registro["origenes"].get(nombre), fila["de_raiz"])[0]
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
        avisar(tx("analisis.comparando"))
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
            return texto_orden(fila.get("via") and tx("via.%s" % fila["via"]))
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
    estados = next(e for c, e in grupos if c == clave)
    return fila["estado"] in estados


def contar_grupos(filas, grupos):
    """{clave de pestana: cuantas filas tiene}."""
    return {clave: sum(1 for f in filas if fila_en_grupo(f, clave, grupos))
            for clave, _ in grupos}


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


def carpetas_que_faltan(ruta):
    """Las carpetas que hay que crear para poder escribir el fichero 'ruta', de
    fuera hacia dentro. [] si su carpeta ya existe."""
    faltan = []
    carpeta = os.path.dirname(os.path.abspath(ruta))
    while carpeta and not os.path.isdir(carpeta):
        faltan.append(os.path.normpath(carpeta))
        superior = os.path.dirname(carpeta)
        if superior == carpeta:
            break
        carpeta = superior
    return faltan[::-1]


def destinos_por_package(nombre, paquete, raices):
    """Donde iria un .java que no existe: raiz + package + nombre.

    Se queda con las raices que ya tienen mas carpetas de esa ruta. Si empatan
    varias, son varios destinos posibles y el usuario elige."""
    partes = [p for p in paquete.split(".") if p]
    mejores, fondo = [], -1
    for raiz in raices:
        hondo, carpeta = 0, raiz
        for parte in partes:
            carpeta = os.path.join(carpeta, parte)
            if not os.path.isdir(carpeta):
                break
            hondo += 1
        if hondo > fondo:
            mejores, fondo = [raiz], hondo
        elif hondo == fondo:
            mejores.append(raiz)
    return _sin_repetidos([os.path.join(r, *partes, nombre) for r in mejores])


def evaluar_devolucion(fila):
    """Rellena huellas y estado de una fila.

    Con 'origen' se compara. Si ese origen ya no existe, o no hay origen pero si
    un unico destino posible ('destinos'), la fila pasa a 'crear': la devolucion
    forzada lo crea alli, salvo que su workspace se haya borrado ('sin_workspace').
    Sin nada, 'varios', 'no_registrado' (lo que no viene de la extraccion) o
    'no_encontrado'."""
    sin_workspace = False
    if fila["origen"] and not os.path.exists(fila["origen"]):
        sin_workspace = bool(fila.get("raiz")) and not hay_workspace(fila["raiz"])
        fila["destinos"] = [] if sin_workspace else [os.path.normpath(fila["origen"])]
        fila["origen"], fila["candidatos"] = None, []
    fila["h_local"] = huella_fichero(fila["local"])
    fila["h_origen"] = huella_fichero(fila["origen"]) if fila["origen"] else None
    destinos = fila.get("destinos") or []
    fila["destino"], fila["faltan"] = None, []
    if sin_workspace:
        fila["estado"] = "sin_workspace"
    elif fila["origen"]:
        fila["estado"] = estado_devolucion(fila["h_local"], fila["h_origen"],
                                           fila.get("base"))
    elif fila["candidatos"] or len(destinos) > 1:
        fila["estado"] = "varios"
    elif destinos:
        fila["estado"] = "crear" if fila["h_local"] else "error"
        fila["destino"] = destinos[0]
        fila["faltan"] = carpetas_que_faltan(destinos[0])
    else:
        fila["estado"] = "no_registrado" if fila.get("suelto") else "no_encontrado"
    fila["marcado"] = fila["estado"] == "cambiado"
    return fila


def sitio_de_devolucion(fila):
    """Con que se compara si dos copias van al mismo sitio del origen. Por la ruta real:
    se puede llegar por un enlace o por una unidad de subst."""
    return _sitio(fila["origen"] or fila["destino"])


def _sitio(ruta):
    return normalizar_ruta(os.path.realpath(ruta))


def copias_que_chocan(filas, respetar):
    """[[fila, fila...]]: las copias distintas que van al mismo sitio. Al devolverlas,
    cada una machacaria a la anterior y ese trabajo se perderia. Si dejarian el original
    igual, no chocan. Las filas son de las que se pueden devolver."""
    sitios = {}
    for fila in filas:
        sitios.setdefault(sitio_de_devolucion(fila), []).append(fila)

    def quedaria(fila):
        if respetar and fila["origen"]:
            datos = leer_con_formato(fila["local"], fila["origen"])[0]
            if datos is not None:
                return hashlib.sha1(datos).hexdigest()
        return fila["h_local"]
    return [suyas for suyas in sitios.values() if len({f["h_local"] for f in suyas}) > 1
            and len(set(map(quedaria, suyas))) > 1]


def poner_choques(filas, respetar):
    """Apunta en 'choca' las copias distintas que van al mismo original, y las desmarca:
    solo vale una, y cual lo dice el usuario. Es el sitio al que van, y las del mismo forman
    un grupo; '' si no choca con ninguna. Lo que ya estaba apuntado conserva su marca,
    y lo que deja de chocar sin que el usuario la haya tocado, la recupera."""
    chocan = {id(f): sitio_de_devolucion(f) for suyas in copias_que_chocan(
        [f for f in filas if f["estado"] in MARCABLES_DEVOLVER], respetar) for f in suyas}
    for fila in filas:
        choca = chocan.get(id(fila), "")
        if choca and not fila.get("choca"):
            fila["desmarcada"], fila["marcado"] = fila["marcado"], False
        elif not choca and fila.pop("desmarcada", False):
            fila["marcado"] = fila["estado"] == "cambiado"
        fila["choca"] = choca
    return filas


def grupos_que_chocan(filas):
    """{sitio: [fila, fila...]} de las copias entre las que hay que elegir."""
    grupos = {}
    for fila in filas:
        if fila.get("choca"):
            grupos.setdefault(fila["choca"], []).append(fila)
    return grupos


def sin_elegir(filas):
    """Los grupos de copias al mismo original en los que no hay ninguna marcada."""
    return [suyas for suyas in grupos_que_chocan(filas).values()
            if not any(f["marcado"] for f in suyas)]


def nombre_de_grupo(filas):
    """El fichero al que van: el nombre de las copias puede no ser el mismo."""
    return os.path.basename(filas[0]["origen"] or filas[0]["destino"])


def nombres_de_copias(filas):
    """Como se llama a cada copia de un grupo: por su carpeta o, si no basta, por su ruta."""
    for nombres in ([nombre_carpeta(f["carpeta"]) for f in filas], [f["carpeta"] for f in filas]):
        if len({n.lower() for n in nombres}) == len(filas):
            return nombres
    return [f["local"] for f in filas]


def juntar_grupos(filas):
    """Las filas, ya ordenadas, con las de cada grupo seguidas: donde cae la primera."""
    grupos, juntas = grupos_que_chocan(filas), []
    for fila in filas:
        juntas += grupos.pop(fila["choca"], []) if fila.get("choca") else [fila]
    return juntas


def aviso_choques(filas):
    """Texto de la franja de Devolver con los grupos en los que falta elegir, o ''."""
    grupos = sin_elegir(filas)
    return plural("devolver.chocan_aviso", len(grupos), fichero=nombre_de_grupo(grupos[0])) \
        if grupos else ""


def poner_no_elegidas(filas):
    """Las copias que se descartaron al devolver otra al mismo original no tienen nada que
    pedir, mientras no se vuelvan a editar. Si ese original ya no existe, si: puede que sea
    lo unico que queda."""
    registros = {}
    for fila in filas:
        if fila["estado"] not in ("cambiado", "conflicto", "sin_referencia"):
            continue
        carpeta = fila["carpeta"]
        if carpeta not in registros:
            registros[carpeta] = (leer_registro_completo(carpeta) or registro_vacio())["no_elegidas"]
        if _sigue_sin_elegir(registros[carpeta].get(fila["nombre"]), fila["h_local"], fila["origen"]):
            fila["estado"], fila["marcado"] = "no_elegida", False
    return filas


def _sigue_sin_elegir(apuntada, huella, original):
    return bool(apuntada) and apuntada["huella"] == huella \
        and _sitio(apuntada["original"]) == _sitio(original)


def poner_solo_formato(filas, respetar, cancelar=None):
    """Lo que solo cambia de formato no tiene nada que devolver si se respeta el del
    original. Con el ajuste apagado, vuelve a su estado."""
    for fila in filas:
        comprobar_cancelado(cancelar)
        if respetar and fila["estado"] in ("cambiado", "conflicto", "sin_referencia",
                                           "origen_nuevo", "no_elegida"):
            if solo_cambia_el_formato(fila["local"], fila["origen"]):
                fila["estado"], fila["marcado"] = "solo_formato", False
        elif not respetar and fila["estado"] == "solo_formato":
            fila["estado"] = estado_devolucion(fila["h_local"], fila["h_origen"],
                                               fila.get("base"))
            fila["marcado"] = fila["estado"] == "cambiado"
    return filas


def ubicar_por_package(fila, raices):
    """Un .java sin original: si existe raiz + package + nombre, ese es; si no,
    alli iria. Sin raices, o si no es .java, no cambia nada."""
    if not raices or not fila["nombre"].lower().endswith(".java"):
        return fila
    paquete = leer_package(fila["local"])
    if paquete is None:
        return fila
    relativa = paquete.replace(".", os.sep)
    existentes = [c for c in (os.path.join(r, relativa, fila["nombre"]) for r in raices)
                  if os.path.isfile(c)]
    if existentes:
        fila["candidatos"] = _sin_repetidos(existentes)
        if len(fila["candidatos"]) == 1:
            fila["origen"] = fila["candidatos"][0]
    else:
        fila["destinos"] = destinos_por_package(fila["nombre"], paquete, raices)
    fila["via"] = "package"
    return fila


# -- ignorados ---------------------------------------------------------------------

def ruta_ignorado(fila, en):
    """La ruta con que se recuerda un fichero ignorado. En Devolver, donde iria, o '' si
    no se sabe: sin ruta, se reconoce solo por el nombre. En Actualizar, la de la propia
    copia: su carpeta es siempre la misma, y en otra puede haber uno que se llame igual."""
    if en == "actualizar":
        return fila["local"]
    return fila.get("destino") or fila.get("perdido") or ""


def coincide_ignorado(entrada, fila, en):
    """Si 'fila', de la pantalla 'en', es el fichero ignorado de 'entrada'."""
    if entrada["en"] != en or entrada.get("nombre", "").lower() != fila["nombre"].lower():
        return False
    ruta = entrada.get("ruta") or ""
    return not ruta or normalizar_ruta(ruta) == normalizar_ruta(ruta_ignorado(fila, en))


def poner_ignorados(filas, ignorados, en):
    """Los problemas que estan en la lista pasan a 'ignorado'; los ignorados que
    ya no estan en ella vuelven a su estado. Solo cuentan los de la pantalla 'en'.
    Devuelve las filas que cambian."""
    cambiadas = []
    for fila in filas:
        if fila["estado"] in PROBLEMAS[en]:
            if any(coincide_ignorado(e, fila, en) for e in ignorados):
                fila["antes"], fila["estado"], fila["marcado"] = fila["estado"], "ignorado", False
                cambiadas.append(fila)
        elif fila["estado"] == "ignorado":
            if not any(coincide_ignorado(e, fila, en) for e in ignorados):
                fila["estado"], fila["marcado"] = fila.pop("antes", "no_registrado"), False
                cambiadas.append(fila)
    return cambiadas


def analizar_devolucion(carpeta, raices, excluir=(), avisar=None, cancelar=None,
                        traslado=None):
    """Filas de 'Devolver al origen' para UNA carpeta de copias.

    Si la carpeta trae registro (toda extraccion de la 2.2 lo deja, y las
    actualizaciones tambien), manda el registro: lo que no este en el es un
    fichero nuevo o renombrado y se ignora. Si no trae, se busca igual que en
    Actualizar carpeta y, como no hay referencia, nada sale marcado.

    En una carpeta que ya existia (la Constante), lo que no esta en el registro
    no es nuevo: ya estaba antes de extraer encima. Esos tambien se buscan.

    Cada copia va al workspace del que salio, o al que diga 'traslado'.
    """
    registro = leer_registro_completo(carpeta)
    if registro and registro["origenes"]:
        origenes, huellas = registro["origenes"], registro["huellas"]
        traslado = traslado or Traslado()
        de_raices = traslado.raices(registro)
        filas = []
        for nombre in ficheros_de_carpeta(carpeta):
            comprobar_cancelado(cancelar)
            fila = {"nombre": nombre, "local": os.path.join(carpeta, nombre),
                    "carpeta": carpeta, "candidatos": [], "origen": None,
                    "via": "registro", "base": huellas.get(nombre),
                    "estado": "no_registrado", "marcado": False,
                    "de_raiz": de_raices.get(nombre, "")}
            origen, fila["raiz"] = traslado.llevar(origenes.get(nombre), fila["de_raiz"])
            if origen:
                fila["origen"] = os.path.normpath(origen)
                if os.path.isfile(origen):
                    fila["candidatos"] = [fila["origen"]]
                else:
                    fila["perdido"] = fila["origen"]    # se puede volver a crear
                evaluar_devolucion(fila)
            else:
                fila.update(suelto=True, via="")
            filas.append(fila)
        sueltos = [f["nombre"] for f in filas if f.get("suelto")]
        if sueltos and raices and es_preexistente(carpeta):
            hallados = {}
            for fila in analizar_carpeta(carpeta, raices, excluir, avisar, cancelar,
                                         sueltos, traslado):
                if fila["candidatos"]:
                    fila.update(carpeta=carpeta, base=None, suelto=True)
                    hallados[fila["nombre"]] = evaluar_devolucion(fila)
            filas = [hallados.get(f["nombre"], f) for f in filas]
        # Lo que no viene de la extraccion y sigue sin original: si es un .java, su
        # package dice donde esta o donde iria.
        for fila in filas:
            comprobar_cancelado(cancelar)
            if fila.get("suelto") and not fila["candidatos"]:
                evaluar_devolucion(ubicar_por_package(fila, raices))
        if avisar:
            avisar(tx("analisis.comparando"))
        return anotar_ramas(filas, carpeta)

    filas = analizar_carpeta(carpeta, raices, excluir, avisar, cancelar, None, traslado)
    for fila in filas:
        comprobar_cancelado(cancelar)
        fila["carpeta"] = carpeta
        fila["base"] = None
        if not fila["candidatos"]:
            ubicar_por_package(fila, raices)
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


def subcarpetas_con_algo(carpeta):
    """Las subcarpetas con algun fichero dentro. Una extraccion es plana: si hay
    alguna, es del usuario, y al vaciar la carpeta se perderia."""
    try:
        with os.scandir(carpeta) as entradas:
            hijas = [e.path for e in entradas if e.is_dir()]
    except OSError:
        return []
    return [h for h in hijas if any(ficheros for _, _, ficheros in os.walk(h))]


def originales_cambiados(carpeta, traslado=None, sabidas=None, cancelar=None):
    """Los originales de una carpeta de copias que ya no son como dice su registro, y que
    por eso habria que actualizar: [(original, huella del registro, huella de ahora)]. Con
    'traslado', los de otro workspace.

    Al copiar se conserva la fecha, asi que casi todos se descartan sin abrirlos: tienen la
    fecha y el tamano de su copia. 'sabidas' es un dict {original: (firma, huella)} que
    recuerda los demas de una vez para otra. Sin registro, sin original o sin copia no hay
    nada que decir."""
    registro = leer_registro_completo(carpeta)
    if not registro or not registro["huellas"]:
        return []
    traslado, sabidas = traslado or Traslado(), {} if sabidas is None else sabidas
    de_raices, cambiados = traslado.raices(registro), []
    for nombre, base in registro["huellas"].items():
        comprobar_cancelado(cancelar)
        if nombre not in registro["origenes"]:
            continue
        original = traslado.llevar(registro["origenes"][nombre], de_raices.get(nombre, ""))[0]
        local = os.path.join(carpeta, nombre)
        firma, suya = firma_fichero(original), firma_fichero(local)
        if firma is None or suya is None or firma == suya:
            continue
        if sabidas.get(original, (None,))[0] != firma:
            sabidas[original] = firma, huella_fichero(original)
        huella = sabidas[original][1]
        # Si la copia ya es igual (se ha cambiado a mano), no hay nada que actualizar
        if huella and huella != base and huella != huella_fichero(local):
            cambiados.append((original, base, huella))
    return cambiados


def cambios_sin_devolver(carpeta, cancelar=None, respetar_formato=True, no_elegidas=True):
    """Lo que se perderia al borrar una carpeta de copias.

    Devuelve (cambiados, nuevos): ficheros del registro cuya copia ya no es
    como se extrajo (y tampoco igual al original, o igual salvo el formato si se
    respeta), y ficheros que no vienen de la extraccion. Sin registro con huellas no se
    puede saber: (0, 0).

    Una copia no elegida es trabajo que no esta en el origen, asi que cuenta entre los
    cambiados, salvo con 'no_elegidas' a False: para lo que solo avisa de lo pendiente.
    """
    registro = leer_registro_completo(carpeta) or registro_vacio()
    origenes, huellas, apartadas = registro["origenes"], registro["huellas"], registro["no_elegidas"]
    if not huellas and not apartadas:
        return 0, 0
    # En una carpeta que creo ExtractJ, lo que esta en el registro sin huella lo ha puesto el
    # usuario: se le eligio el original a mano y sigue sin devolverse.
    sin_huella_es_suyo = no_elegidas and bool(huellas) and not es_preexistente(carpeta)
    cambiados, nuevos = 0, 0
    try:
        nombres = ficheros_de_carpeta(carpeta)
    except OSError:
        return 0, 0
    for nombre in nombres:
        comprobar_cancelado(cancelar)
        apartada = apartadas.get(nombre)
        origen = origenes.get(nombre) or (apartada and apartada["original"])
        if not origen:
            nuevos += bool(huellas)
            continue
        base, local = huellas.get(nombre), os.path.join(carpeta, nombre)
        if not base and not (no_elegidas and apartada or sin_huella_es_suyo):
            continue
        huella = huella_fichero(local)           # None si no se puede leer: ante la duda, cuenta
        if huella and huella == base or not no_elegidas and _sigue_sin_elegir(apartada, huella, origen):
            continue
        try:
            if os.path.isfile(origen) and (
                    filecmp.cmp(local, origen, shallow=False)
                    or respetar_formato and solo_cambia_el_formato(local, origen)):
                continue
        except OSError:
            pass
        cambiados += 1
    return cambiados, nuevos
