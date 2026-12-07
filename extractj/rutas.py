"""Carpeta del programa, comparación de rutas y cómo se escriben. Sin ventana ni Windows."""

import os
import re
import sys

FICHERO_CONFIG = "config.json"

# Copias de los ficheros de las ultimas extracciones.
NOMBRE_ALMACEN = "Extracciones guardadas"


_carpeta = None


def usar_carpeta(carpeta):
    """Cambia la carpeta de los datos. Solo para las pruebas: así nunca tocan los reales."""
    global _carpeta
    _carpeta = carpeta


def directorio_programa():
    """La carpeta de config.json y de las copias guardadas: la del lanzador al
    ejecutarlo desde el código, o la de ExtractJ.exe."""
    if _carpeta:
        return _carpeta
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def acortar(ruta, maximo=58):
    """Recorta una ruta larga por el centro para que quepa en la interfaz."""
    if len(ruta) <= maximo:
        return ruta
    mitad = (maximo - 3) // 2
    return ruta[:mitad] + "..." + ruta[-mitad:]


def normalizar_ruta(ruta):
    return os.path.normcase(os.path.normpath(ruta))


def esta_dentro(ruta, carpeta):
    """True si 'ruta' es 'carpeta' o cuelga de ella."""
    ruta, carpeta = normalizar_ruta(ruta), normalizar_ruta(carpeta)
    return ruta == carpeta or ruta.startswith(carpeta.rstrip(os.sep) + os.sep)


def almacen_por_defecto():
    return os.path.join(directorio_programa(), NOMBRE_ALMACEN)


def formatear_tamano(octetos):
    try:
        octetos = int(octetos)
    except (TypeError, ValueError):
        return ""
    if octetos < 1024:
        return "%d B" % octetos
    if octetos < 1024 * 1024:
        return "%.1f KB" % (octetos / 1024.0)
    return "%.1f MB" % (octetos / (1024.0 * 1024.0))


def nombre_carpeta(ruta):
    """Ultimo tramo de una ruta, cortando por / y por \\ en cualquier sistema."""
    limpia = (ruta or "").rstrip("\\/")
    return re.split(r"[\\/]", limpia)[-1] or ruta
