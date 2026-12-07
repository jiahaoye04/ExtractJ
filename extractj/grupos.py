"""Grupos de carpetas: lo que guardan un favorito y un reciente."""

import os

from extractj.filtros import clave_filtros, filtros_activos, normalizar_filtros, resumen_filtros
from extractj.nombres import formatear_extensiones, nombre_carpeta_destino
from extractj.rutas import acortar, nombre_carpeta, normalizar_ruta
from extractj.textos import plural, tx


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
        return tx("grupo.sin_rutas")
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
        todos = tx("nombre.todos")
        texto = (texto + " + " + todos) if texto else todos
    return texto


def detalle_grupo(rutas, carpeta=""):
    """Texto largo con TODAS las rutas, para la ayuda emergente."""
    lineas = []
    for numero, entrada in enumerate(rutas, start=1):
        lineas.append("%d. %s" % (numero, entrada.get("ruta", "")))
        texto = "     " + (formatear_extensiones(entrada.get("extensiones", []))
                           or tx("nombre.todos"))
        filtros = resumen_filtros(entrada.get("filtros"))
        if filtros:
            texto += "  ·  " + filtros
        if not entrada.get("subcarpetas", True):
            texto += "  ·  " + tx("grupo.solo_nivel")
        lineas.append(texto)
    if carpeta:
        lineas.append(tx("grupo.carpeta", carpeta=nombre_carpeta_destino(rutas, carpeta)))
    return "\n".join(lineas)


def titulo_grupo(rutas):
    """Nombre de la primera carpeta, con (+N) si hay mas."""
    texto = nombre_carpeta(rutas[0]["ruta"])
    return texto + " (+%d)" % (len(rutas) - 1) if len(rutas) > 1 else texto


def info_grupo(rutas, carpeta=""):
    """'.java .jsp  ·  3 carpetas  ·  con filtros', bajo el nombre de un grupo."""
    piezas = [resumen_extensiones(rutas),
              rutas[0]["ruta"] if len(rutas) == 1 else plural("carpetas", len(rutas))]
    if any(filtros_activos(r.get("filtros")) for r in rutas):
        piezas.append(tx("grupo.con_filtros"))
    if any(not r.get("subcarpetas", True) for r in rutas):
        piezas.append(tx("grupo.sin_subcarpetas"))
    if carpeta:
        piezas.append(tx("grupo.en", carpeta=nombre_carpeta_destino(rutas, carpeta)))
    return "  ·  ".join(piezas)
