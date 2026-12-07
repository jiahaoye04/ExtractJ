"""Grupos de carpetas: lo que guardan un favorito y un reciente."""

import os

from extractj.filtros import clave_filtros, normalizar_filtros, resumen_filtros
from extractj.nombres import TEXTO_TODOS, formatear_extensiones, nombre_carpeta_destino
from extractj.rutas import acortar, normalizar_ruta


def clave_reciente(grupo):
    """Identidad de una fila de Recientes: el tipo y el conjunto de carpetas.

    Una extraccion y una actualizacion de la misma carpeta son filas distintas.
    """
    return (grupo.get("tipo") or "extraccion", clave_rutas(grupo["rutas"]))


def copiar_entrada(entrada):
    """Copia profunda de una ruta de un grupo, para no compartir listas."""
    return {"ruta": entrada["ruta"],
            "extensiones": list(entrada.get("extensiones", [])),
            "filtros": normalizar_filtros(entrada.get("filtros")),
            "subcarpetas": bool(entrada.get("subcarpetas", True))}


def clave_rutas(rutas):
    """Identidad de un grupo: el CONJUNTO de rutas, sin mirar nada mas.

    Decide si guardar un favorito es una alta o una sobrescritura, y si un
    reciente nuevo sustituye a uno viejo.
    """
    return frozenset(normalizar_ruta(r["ruta"]) for r in rutas if r.get("ruta"))


def clave_completa(rutas, carpeta=""):
    """Identidad estricta: rutas, extensiones, filtros, subcarpetas Y nombre de
    la carpeta de extraccion. Enciende la estrella. None sin rutas."""
    piezas = []
    for entrada in rutas:
        if not entrada.get("ruta"):
            continue
        piezas.append((normalizar_ruta(entrada["ruta"]),
                       tuple(sorted(entrada.get("extensiones", []))),
                       clave_filtros(entrada.get("filtros")),
                       bool(entrada.get("subcarpetas", True))))
    if not piezas:
        return None
    return frozenset(piezas), (carpeta or "").lstrip().lower()


def resumen_originales(originales):
    """Carpeta del primer original, con (+N) si hay mas carpetas distintas."""
    carpetas = []
    for ruta in originales:
        carpeta = os.path.dirname(ruta)
        if carpeta not in carpetas:
            carpetas.append(carpeta)
    if not carpetas:
        return ""
    texto = carpetas[0]
    if len(carpetas) > 1:
        texto += "  (+%d)" % (len(carpetas) - 1)
    return texto


def resumen_rutas(rutas, maximo=52):
    """'C:\\...\\proyecto  (+2)' para mostrar un grupo en una sola linea."""
    if not rutas:
        return "(sin rutas)"
    texto = acortar(rutas[0].get("ruta", ""), maximo)
    if len(rutas) > 1:
        texto += "  (+%d)" % (len(rutas) - 1)
    return texto


def resumen_extensiones(rutas):
    """Todas las extensiones de un grupo, sin repetir. Si alguna linea va sin
    extensiones (todos los tipos) se dice al final."""
    todas = []
    alguna_todas = False
    for entrada in rutas:
        exts = entrada.get("extensiones", [])
        if not exts:
            alguna_todas = True
        for ext in exts:
            if ext not in todas:
                todas.append(ext)
    texto = formatear_extensiones(sorted(todas))
    if alguna_todas:
        texto = (texto + " + " + TEXTO_TODOS) if texto else TEXTO_TODOS
    return texto


def detalle_grupo(rutas, carpeta=""):
    """Texto largo con TODAS las rutas, para la ayuda emergente."""
    lineas = []
    for numero, entrada in enumerate(rutas, start=1):
        lineas.append("%d. %s" % (numero, entrada.get("ruta", "")))
        texto = "     " + (formatear_extensiones(entrada.get("extensiones", []))
                           or TEXTO_TODOS)
        filtros = resumen_filtros(entrada.get("filtros"))
        if filtros:
            texto += "  \u00b7  " + filtros
        if not entrada.get("subcarpetas", True):
            texto += "  \u00b7  solo este nivel"
        lineas.append(texto)
    if carpeta:
        lineas.append("Carpeta de extraccion: " + nombre_carpeta_destino(rutas, carpeta))
    return "\n".join(lineas)
