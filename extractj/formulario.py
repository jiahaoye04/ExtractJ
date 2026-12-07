"""
El formulario de Extraer: de lo que hay escrito en la página a datos con los que
trabajar, y al revés al cargar un favorito. Sin ventana.

La página manda y recibe siempre lo mismo:

    {"extension": str, "filtro_modo": str, "incluir": str, "excluir": str,
     "destino": str, "nombre_carpeta": str,
     "lineas": [{"ruta": str, "extensiones": str, "filtros": {}, "subcarpetas": bool}]}

Las extensiones de cada línea van como están escritas, también las que no valen.
"""

import os

from extractj.filtros import MODOS_FILTRO, clave_filtros, normalizar_filtros, resumen_filtros
from extractj.grupos import copiar_entrada
from extractj.nombres import formatear_extensiones, parsear_extensiones
from extractj.rutas import directorio_programa, normalizar_ruta
from extractj.textos import tx


def linea_vacia():
    return {"ruta": "", "extensiones": "", "filtros": normalizar_filtros(None), "subcarpetas": True}


def limpiar_ruta(texto):
    """Lo pegado desde el explorador viene entre comillas."""
    return (texto or "").strip().strip('"').strip()


def rutas_escritas(formulario):
    """Las líneas con carpeta, como rutas de un grupo. Las extensiones que no valen
    se ignoran: esto solo alimenta la estrella y el nombre del destino."""
    rutas = []
    for linea in formulario["lineas"]:
        ruta = limpiar_ruta(linea["ruta"])
        if ruta:
            rutas.append({"ruta": os.path.normpath(ruta),
                          "extensiones": parsear_extensiones(linea["extensiones"])[0],
                          "filtros": normalizar_filtros(linea.get("filtros")),
                          "subcarpetas": bool(linea.get("subcarpetas", True))})
    return rutas


def carpeta_escrita(formulario):
    """El nombre de carpeta tal como se guarda: '' si es el automático."""
    return (formulario.get("nombre_carpeta") or "").lstrip()


def base_destino(formulario):
    return os.path.normpath(limpiar_ruta(formulario.get("destino")) or directorio_programa())


def filtro_global(formulario):
    """(incluir, modo, excluir), listos para comparar."""
    modo = formulario.get("filtro_modo")
    return ((formulario.get("incluir") or "").strip().lower(),
            modo if modo in MODOS_FILTRO else MODOS_FILTRO[0],
            (formulario.get("excluir") or "").strip().lower())


def recoger_lineas(formulario):
    """Valida las líneas y devuelve (rutas, error).

    Con error no se toca nada: se deja la extracción entera sin copiar un solo
    fichero, diciendo qué línea y qué texto falla.
    """
    _, malas = parsear_extensiones(formulario.get("extension"))
    if malas:
        return None, tx("extraer.error_global", piezas=" ".join(malas))

    recogidas = []
    for numero, linea in enumerate(formulario["lineas"], start=1):
        ruta = limpiar_ruta(linea["ruta"])
        escritas = linea["extensiones"].strip()
        if not ruta and not escritas:
            continue                     # línea vacía: se ignora
        if not ruta:
            return None, tx("extraer.error_sin_carpeta", n=numero)
        if not os.path.isdir(ruta):
            return None, tx("extraer.error_no_existe", n=numero, ruta=ruta)
        validas, invalidas = parsear_extensiones(escritas)
        if invalidas:
            return None, tx("extraer.error_extension", n=numero, piezas=" ".join(invalidas))
        # Sin extensiones = todos los tipos. No es un error.
        recogidas.append({"ruta": os.path.normpath(ruta), "extensiones": validas,
                          "filtros": normalizar_filtros(linea.get("filtros")),
                          "subcarpetas": bool(linea.get("subcarpetas", True))})
    if not recogidas:
        return None, tx("extraer.error_sin_lineas")

    # Misma carpeta en dos líneas CON LOS MISMOS FILTROS (y la misma casilla de
    # subcarpetas): se fusionan sumando extensiones; si una de las dos es de todos
    # los tipos, gana esa. Si los filtros difieren se dejan como dos pasadas (por
    # ejemplo, 10 al azar de una y todo lo pequeño de otra) y los ficheros
    # repetidos se descartan al buscar.
    fusionadas = []
    indice = {}
    for entrada in recogidas:
        clave = (normalizar_ruta(entrada["ruta"]), clave_filtros(entrada["filtros"]),
                 entrada["subcarpetas"])
        if clave not in indice:
            indice[clave] = entrada
            fusionadas.append(entrada)
            continue
        destino = indice[clave]
        if not destino["extensiones"] or not entrada["extensiones"]:
            destino["extensiones"] = []
            continue
        destino["extensiones"].extend(
            e for e in entrada["extensiones"] if e not in destino["extensiones"])
    return fusionadas, ""


def cargar_grupo(formulario, grupo, sustituir):
    """El formulario con un favorito o reciente volcado en sus líneas.

    Con 'sustituir' se borra lo que haya. Si no (de fábrica), se agregan las rutas
    que falten; a una que ya esté se le cambian extensiones y filtros en vez de
    duplicarla.

    Un grupo puede traer la MISMA carpeta varias veces con filtros distintos. Por
    eso la gemela solo se busca entre las líneas que ya estaban, y cada una se usa
    una sola vez: si se buscara también entre las recién creadas, la segunda
    entrada de esa carpeta pisaría a la primera.
    """
    carpeta = grupo.get("nombre_carpeta") or ""
    lineas = [dict(l) for l in formulario["lineas"]]
    nombre = formulario.get("nombre_carpeta") or ""
    if sustituir or all(not limpiar_ruta(l["ruta"]) for l in lineas):
        lineas, nombre = [], carpeta
    elif carpeta:                        # sin nombre propio, no borra el que esté escrito
        nombre = carpeta

    previas = list(lineas)
    for entrada in map(copiar_entrada, grupo.get("rutas", [])):
        nueva = {**entrada, "extensiones": formatear_extensiones(entrada["extensiones"])}
        gemela = next((l for l in previas if limpiar_ruta(l["ruta"])
                       and normalizar_ruta(limpiar_ruta(l["ruta"]))
                       == normalizar_ruta(entrada["ruta"])), None)
        if gemela is None:
            lineas.append(nueva)
        else:
            # Por identidad y no por igualdad: puede haber dos líneas iguales
            previas = [l for l in previas if l is not gemela]
            gemela.update(nueva, ruta=gemela["ruta"])
    return {**formulario, "nombre_carpeta": nombre, "lineas": lineas or [linea_vacia()]}


def resumen_linea(linea):
    """Lo que se lee bajo la ruta. Decir «Todos los tipos» evita que un campo vacío
    parezca un olvido: es una opción, no un error."""
    filtros = resumen_filtros(linea.get("filtros"))
    piezas = [] if linea["extensiones"].strip(" ,;") else [tx("extraer.todos_los_tipos")]
    piezas.append(tx("extraer.con_filtros", filtros=filtros) if filtros
                  else tx("extraer.sin_filtros"))
    return {"texto": "  ·  ".join(piezas), "con_filtros": bool(filtros)}
