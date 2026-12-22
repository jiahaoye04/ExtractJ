"""Grupos de carpetas: lo que guardan un favorito y un reciente."""

import os

from extractj.filtros import clave_filtros, filtros_activos, normalizar_filtros, resumen_filtros
from extractj.nombres import formatear_extensiones, nombre_carpeta_destino
from extractj.rutas import acortar, nombre_carpeta, normalizar_ruta
from extractj.textos import plural, tx


# Donde extrae un grupo: en una carpeta que se crea dentro del destino, o en el propio
# destino. Un grupo sin 'modo_destino' es de los primeros.
DENTRO, AQUI = "dentro", "aqui"


def modo_destino(grupo):
    return AQUI if grupo.get("modo_destino") == AQUI else DENTRO


def donde_de(grupo):
    """Lo que dice un favorito de la carpeta de extraccion: su nombre o, con «Usar esta
    carpeta», su ruta. Es lo que se guarda, ademas de las rutas de origen."""
    if modo_destino(grupo) == AQUI:
        return {"nombre_carpeta": "", "modo_destino": AQUI, "destino": grupo.get("destino") or ""}
    return {"nombre_carpeta": grupo.get("nombre_carpeta") or ""}


def clave_reciente(grupo):
    """Identidad de una fila de Recientes: el tipo y el conjunto de carpetas.

    Una extraccion y una actualizacion de la misma carpeta son filas distintas. Y la
    misma carpeta en dos workspaces, tambien: cada una tiene sus copias guardadas.
    """
    return (grupo.get("tipo") or "extraccion", clave_absoluta(grupo["rutas"]))


def copiar_entrada(entrada):
    """Copia profunda de una ruta de un grupo, para no compartir listas."""
    copia = {"ruta": entrada["ruta"],
             "extensiones": list(entrada.get("extensiones", [])),
             "filtros": normalizar_filtros(entrada.get("filtros")),
             "subcarpetas": bool(entrada.get("subcarpetas", True))}
    copia.update(sitio_de(entrada))
    return copia


def sitio_de(entrada):
    """{"proyecto", "relativa"} de una ruta que esta en un workspace, o {}."""
    proyecto, relativa = entrada.get("proyecto"), entrada.get("relativa")
    if isinstance(proyecto, str) and proyecto and isinstance(relativa, str):
        return {"proyecto": proyecto, "relativa": relativa}
    return {}


def _clave_entrada(entrada):
    """La misma carpeta en cualquier workspace de su proyecto es la misma."""
    sitio = sitio_de(entrada)
    if sitio:
        return sitio["proyecto"] + ":" + os.path.normcase(sitio["relativa"].replace("/", os.sep))
    return normalizar_ruta(entrada["ruta"])


def clave_rutas(rutas):
    """Identidad de un grupo: el CONJUNTO de rutas, sin mirar nada mas. Decide si
    guardar un favorito es una alta o una sobrescritura."""
    return frozenset(_clave_entrada(r) for r in rutas if r.get("ruta"))


def clave_absoluta(rutas):
    """Como clave_rutas, pero con las rutas completas: distingue los workspaces."""
    return frozenset(normalizar_ruta(r["ruta"]) for r in rutas if r.get("ruta"))


def clave_completa(grupo):
    """Identidad estricta: rutas, extensiones, filtros, subcarpetas Y donde se
    extrae. Enciende la estrella. None sin rutas."""
    piezas = []
    for entrada in grupo["rutas"]:
        if not entrada.get("ruta"):
            continue
        piezas.append((_clave_entrada(entrada),
                       tuple(sorted(entrada.get("extensiones", []))),
                       clave_filtros(entrada.get("filtros")),
                       bool(entrada.get("subcarpetas", True))))
    if not piezas:
        return None
    donde = donde_de(grupo)
    if modo_destino(grupo) == AQUI:
        return frozenset(piezas), AQUI, normalizar_ruta(donde["destino"])
    return frozenset(piezas), DENTRO, donde["nombre_carpeta"].lstrip().lower()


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


def carpeta_grupo(grupo, workspace=""):
    """La carpeta de extraccion, para leerla: el nombre propio o la ruta entera. '' si es
    la automatica. 'workspace' es lo que vale {WS}."""
    donde = donde_de(grupo)
    if modo_destino(grupo) == AQUI:
        return donde["destino"]
    return donde["nombre_carpeta"] and nombre_carpeta_destino(
        grupo["rutas"], donde["nombre_carpeta"], workspace)


def detalle_grupo(grupo, workspace=""):
    """Texto largo con TODAS las rutas, para la ayuda emergente."""
    rutas, lineas = grupo["rutas"], []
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
    carpeta = carpeta_grupo(grupo, workspace)
    if carpeta:
        lineas.append(tx("grupo.carpeta", carpeta=carpeta))
    return "\n".join(lineas)


def titulo_grupo(rutas):
    """Nombre de la primera carpeta, con (+N) si hay mas."""
    texto = nombre_carpeta(rutas[0]["ruta"])
    return texto + " (+%d)" % (len(rutas) - 1) if len(rutas) > 1 else texto


def info_grupo(grupo, workspace=""):
    """'.java .jsp  ·  3 carpetas  ·  con filtros', bajo el nombre de un grupo."""
    rutas = grupo["rutas"]
    piezas = [resumen_extensiones(rutas),
              rutas[0]["ruta"] if len(rutas) == 1 else plural("carpetas", len(rutas))]
    if any(filtros_activos(r.get("filtros")) for r in rutas):
        piezas.append(tx("grupo.con_filtros"))
    if any(not r.get("subcarpetas", True) for r in rutas):
        piezas.append(tx("grupo.sin_subcarpetas"))
    carpeta = carpeta_grupo(grupo, workspace)
    if carpeta:
        piezas.append(tx("grupo.en", carpeta=nombre_carpeta(carpeta)))
    return "  ·  ".join(piezas)
