"""
El formulario de Extraer: de lo que hay escrito en la página a datos con los que
trabajar, y al revés al cargar un favorito. Sin ventana.

La página manda y recibe siempre lo mismo:

    {"extension": str, "filtro_modo": str, "incluir": str, "excluir": str,
     "destino": str, "modo_destino": "dentro" | "aqui", "nombre_carpeta": str,
     "lineas": [{"ruta": str, "extensiones": str, "filtros": {}, "subcarpetas": bool}],
     "favorito": str (el último cargado; puede no estar)}

Las extensiones de cada línea van como están escritas, también las que no valen.
"""

import os

from extractj.filtros import MODOS_FILTRO, clave_filtros, normalizar_filtros, resumen_filtros
from extractj.grupos import AQUI, DENTRO, copiar_entrada, donde_de, modo_destino
from extractj.nombres import (
    error_nombre_carpeta, formatear_extensiones, nombre_carpeta_destino, parsear_extensiones,
)
from extractj.rutas import directorio_programa, nombre_carpeta, normalizar_ruta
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


def grupo_escrito(formulario):
    """Lo escrito, como lo guardaría un favorito."""
    return {"rutas": rutas_escritas(formulario), **donde_de({
        "modo_destino": modo_destino(formulario), "nombre_carpeta": carpeta_escrita(formulario),
        "destino": base_destino(formulario)})}


def carpeta_final(formulario, rutas, workspace="", otros=()):
    """(carpeta, error): dónde se extrae. La única función que lo decide.

    Con «Crear carpeta dentro», si la elegida ya se llama como la que se iba a crear, se
    usa la elegida: nunca sale abc\\abc. El error es del nombre de carpeta; entonces no
    hay carpeta.

    'workspace' es lo que se añade al nombre, y 'otros', lo que añadirían los demás del
    proyecto: si la elegida es la de otro workspace, la de este va a su lado, no dentro.
    """
    base = base_destino(formulario)
    if modo_destino(formulario) == AQUI:
        return base, ""
    escrito = carpeta_escrita(formulario)
    nombre = nombre_carpeta_destino(rutas, escrito, workspace)
    error = error_nombre_carpeta(nombre)
    if error:
        return "", error
    if nombre_carpeta(base).lower() == nombre.lower():
        return base, ""
    if any(nombre_carpeta(base).lower() == nombre_carpeta_destino(rutas, escrito, otro).lower()
           for otro in otros):
        base = os.path.dirname(base)
    return os.path.join(base, nombre), ""


def falta_destino(formulario):
    """(falta, error): si la carpeta escrita en Destino no existe pero se puede crear, y
    por qué no se puede. Solo se crea una: si tampoco está la de encima, es que la ruta
    está mal escrita."""
    base = base_destino(formulario)
    if os.path.isdir(base):
        return False, ""
    if os.path.lexists(base):
        return False, tx("extraer.error_destino_fichero", ruta=base)
    if not os.path.isdir(os.path.dirname(base)):
        return False, tx("extraer.error_destino", ruta=base)
    error = error_nombre_carpeta(nombre_carpeta(base))
    return not error, error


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


def cargar_grupo(formulario, grupo, sustituir, destino_dentro=""):
    """El formulario con un favorito o reciente volcado en sus líneas.

    Con 'sustituir' se borra lo que haya. Si no (de fábrica), se agregan las rutas
    que falten; a una que ya esté se le cambian extensiones y filtros en vez de
    duplicarla.

    Un grupo puede traer la MISMA carpeta varias veces con filtros distintos. Por
    eso la gemela solo se busca entre las líneas que ya estaban, y cada una se usa
    una sola vez: si se buscara también entre las recién creadas, la segunda
    entrada de esa carpeta pisaría a la primera.

    'destino_dentro' es el último Destino con «Crear carpeta dentro»: vuelve si lo que hay
    puesto es la carpeta final de otro favorito, para no crear nada dentro de ella.
    """
    donde = donde_de(grupo)
    lineas = [dict(l) for l in formulario["lineas"]]
    cambia = {}
    if sustituir or all(not limpiar_ruta(l["ruta"]) for l in lineas):
        lineas, cambia = [], donde
    elif donde["nombre_carpeta"] or modo_destino(donde) == AQUI:
        cambia = donde                   # sin carpeta propia, no quita la que esté escrita
    if cambia:
        cambia = {"modo_destino": DENTRO, **cambia}
        if cambia["modo_destino"] == DENTRO and modo_destino(formulario) == AQUI:
            cambia["destino"] = destino_dentro or formulario.get("destino")

    previas = list(lineas)
    for entrada in map(copiar_entrada, grupo.get("rutas", [])):
        nueva = {**linea_vacia(), "ruta": entrada["ruta"], "filtros": entrada["filtros"],
                 "extensiones": formatear_extensiones(entrada["extensiones"]),
                 "subcarpetas": entrada["subcarpetas"]}
        gemela = next((l for l in previas if limpiar_ruta(l["ruta"])
                       and normalizar_ruta(limpiar_ruta(l["ruta"]))
                       == normalizar_ruta(entrada["ruta"])), None)
        if gemela is None:
            lineas.append(nueva)
        else:
            # Por identidad y no por igualdad: puede haber dos líneas iguales
            previas = [l for l in previas if l is not gemela]
            gemela.update(nueva, ruta=gemela["ruta"])
    return {**formulario, **cambia, "lineas": lineas or [linea_vacia()]}


def resumen_linea(linea):
    """Lo que se lee bajo la ruta. Decir «Todos los tipos» evita que un campo vacío
    parezca un olvido: es una opción, no un error."""
    filtros = resumen_filtros(linea.get("filtros"))
    piezas = [] if linea["extensiones"].strip(" ,;") else [tx("extraer.todos_los_tipos")]
    piezas.append(tx("extraer.con_filtros", filtros=filtros) if filtros
                  else tx("extraer.sin_filtros"))
    return {"texto": "  ·  ".join(piezas), "con_filtros": bool(filtros)}
