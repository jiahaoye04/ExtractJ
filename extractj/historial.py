"""Historial de operaciones: filtrarlo, contarlo y exportarlo."""

import csv
import os
import unicodedata
from datetime import datetime

from extractj.textos import plural, tx

# Tipos de entrada del historial, para filtrar y exportar.
TIPOS_HISTORIAL = ("", "extraccion", "actualizacion", "devolucion", "deshacer")


def tipo_historial(entrada):
    """'extraccion', 'actualizacion', 'devolucion' o 'deshacer'."""
    tipo = entrada.get("tipo")
    if tipo in ("devolucion", "deshacer", "actualizacion"):
        return tipo
    if entrada.get("extension") == "actualizacion":
        return "actualizacion"
    return "extraccion"


def texto_tipo(entrada):
    """Lo que se ve en la columna Tipo: en una extraccion, sus extensiones; en una
    devolucion, tambien cuantos se crearon. Las de antes de la 4.4 no lo dicen."""
    tipo = tipo_historial(entrada)
    if tipo == "extraccion":
        return entrada.get("extension") or tx("extraer.todos_los_tipos")
    if tipo == "devolucion" and entrada.get("deshecha"):
        tipo = "deshecha"
    creados = entrada.get("creados") if tipo == "devolucion" else 0
    return tx("historial_entrada." + tipo) + (
        " · " + plural("historial.creados", creados) if isinstance(creados, int) and creados > 0 else "")


def origenes_de(entrada):
    """Las carpetas de origen. Las entradas antiguas solo llevan una."""
    return [str(o) for o in entrada.get("origenes") or [entrada.get("origen")] if o]


def se_puede_deshacer(entrada):
    return tipo_historial(entrada) == "devolucion" and not entrada.get("deshecha")


def leer_fecha(texto):
    """'3/12/2026' -> datetime. Vacio -> None. ValueError si no es fecha."""
    texto = (texto or "").strip()
    if not texto:
        return None
    for formato in ("%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(texto, formato)
        except ValueError:
            pass
    raise ValueError(texto)


def _llano(texto):
    """En minusculas y sin tildes, para buscar."""
    return "".join(c for c in unicodedata.normalize("NFD", texto.lower())
                   if not unicodedata.combining(c))


def filtrar_historial(historial, texto="", tipo="", desde=None, hasta=None):
    """Las entradas que pasan el filtro. 'desde' y 'hasta' son datetime o None."""
    texto = _llano(texto.strip())
    visibles = []
    for entrada in historial:
        if tipo and tipo_historial(entrada) != tipo:
            continue
        if desde or hasta:
            try:
                fecha = datetime.strptime(entrada.get("fecha", ""), "%d/%m/%Y")
            except (TypeError, ValueError):
                continue
            if (desde and fecha < desde) or (hasta and fecha > hasta):
                continue
        if texto:
            pajar = [texto_tipo(entrada), entrada.get("destino", ""), *origenes_de(entrada),
                     *(entrada.get("ramas") or []), *(entrada.get("originales") or [])]
            if texto not in _llano(" ".join(map(str, pajar))):
                continue
        visibles.append(entrada)
    return visibles


def rutas_entrada(entrada):
    """(copia, original) de una operacion. Suelen ser carpetas; en una devolucion
    de un solo fichero, el original es ese fichero."""
    origen = next(iter(origenes_de(entrada)), "")
    tipo = tipo_historial(entrada)
    if tipo == "extraccion":
        return entrada.get("destino", ""), origen
    if tipo == "actualizacion":
        return entrada.get("destino", ""), ""
    originales = [str(o) for o in entrada.get("originales") or []]
    if len(originales) < 2:
        return origen, originales[0] if originales else ""
    try:
        return origen, os.path.commonpath([os.path.dirname(o) for o in originales])
    except ValueError:                   # en unidades distintas no hay carpeta comun
        return origen, ""


def exportar_csv(ruta, entradas):
    """Separador ';' y BOM UTF-8: es lo que Excel en espanol abre bien con doble
    clic, con acentos y sin mezclar columnas. Lanza OSError."""
    with open(ruta, "w", encoding="utf-8-sig", newline="") as fichero:
        escritor = csv.writer(fichero, delimiter=";")
        escritor.writerow([tx("historial_csv." + c) for c in (
            "fecha", "hora", "tipo", "ficheros", "origen", "destino", "originales", "rama")])
        for e in entradas:
            escritor.writerow([
                e.get("fecha", ""), e.get("hora", ""), texto_tipo(e), e.get("total", 0),
                " | ".join(origenes_de(e)), e.get("destino", ""),
                " | ".join(e.get("originales") or []), " | ".join(e.get("ramas") or [])])
