"""Aislamiento de las pruebas.

ExtractJ guarda su config y sus copias junto al programa. Para no tocar NUNCA los
datos reales, aquí la carpeta de los datos pasa a ser una temporal.
"""

import atexit
import json
import os
import shutil
import tempfile
import unittest

from extractj import rutas

PROGRAMA = os.path.realpath(tempfile.mkdtemp(prefix="extractj_pruebas_"))
atexit.register(shutil.rmtree, PROGRAMA, True)
rutas.usar_carpeta(PROGRAMA)


def escribir(ruta, contenido=""):
    """Crea un fichero (y sus carpetas). 'contenido' puede ser str o bytes."""
    os.makedirs(os.path.dirname(ruta), exist_ok=True)
    if isinstance(contenido, str):
        contenido = contenido.encode("utf-8")
    with open(ruta, "wb") as fichero:
        fichero.write(contenido)
    return ruta


def leer(ruta):
    with open(ruta, "rb") as fichero:
        return fichero.read()


class CasoTemporal(unittest.TestCase):
    """Cada prueba, con su carpeta temporal y el programa recién estrenado."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="extractj_caso_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        shutil.rmtree(PROGRAMA, ignore_errors=True)
        os.makedirs(PROGRAMA, exist_ok=True)

    def ruta(self, *partes):
        return os.path.join(self.tmp, *partes)

    def poner_config(self, datos):
        with open(os.path.join(PROGRAMA, "config.json"), "w", encoding="utf-8") as f:
            json.dump(datos, f)

    def leer_config(self):
        with open(os.path.join(PROGRAMA, "config.json"), "r", encoding="utf-8") as f:
            return json.load(f)
