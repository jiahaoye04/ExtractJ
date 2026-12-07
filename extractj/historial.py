"""Historial de operaciones."""

from datetime import datetime

# Tipos de entrada del historial, para filtrar y exportar.
TIPOS_HISTORIAL = [
    ("", "Todos"),
    ("extraccion", "Extracciones"),
    ("actualizacion", "Actualizaciones"),
    ("devolucion", "Devoluciones"),
    ("deshacer", "Deshacer"),
]


def tipo_historial(entrada):
    """'extraccion', 'actualizacion', 'devolucion' o 'deshacer'."""
    tipo = entrada.get("tipo")
    if tipo in ("devolucion", "deshacer", "actualizacion"):
        return tipo
    if entrada.get("extension") == "actualizacion":
        return "actualizacion"
    return "extraccion"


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
