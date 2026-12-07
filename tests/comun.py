"""Aislamiento de las pruebas.

ExtractJ guarda su config y sus copias junto al programa. Para no tocar NUNCA los
datos reales, aquí la carpeta de los datos pasa a ser una temporal.
"""

import atexit
import json
import os
import shutil
import tempfile
import threading
import unittest
from unittest import mock

from extractj import rutas, winapi
from extractj.formulario import linea_vacia
from extractj.puente import Puente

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


class VentanaFalsa:
    """Lo que el Puente le pide a la ventana."""

    def __init__(self):
        self.cerrada = threading.Event()
        self.elegida = None

    def ensenar(self):
        pass

    def barra_titulo(self, oscura):
        self.oscura = oscura

    def elegir_carpeta(self, inicial):
        return self.elegida

    def elegir_fichero(self, inicial):
        self.inicial = inicial
        return self.elegida

    def guardar_fichero(self, nombre, tipos):
        self.propuesto = nombre
        return self.elegida

    def geometria(self):
        return (10, 20, 900, 700, False)

    def cerrar(self):
        self.cerrada.set()


class CasoPuente(CasoTemporal):
    """El Puente sin ventana. `respuestas` contesta a las preguntas por orden: un
    valor, o una función que recibe el diálogo. Si faltan, la prueba falla."""

    def setUp(self):
        super().setUp()
        self.eventos, self.dialogos, self.respuestas = [], [], []
        self.acabada = threading.Event()
        self.ultimo = None
        self.abrir_puente()
        for nombre in ("abrir_ruta", "mostrar_en_carpeta", "abrir_carpeta"):
            doble = mock.patch.object(winapi, nombre, return_value=True)
            setattr(self, nombre, doble.start())
            self.addCleanup(doble.stop)

    def abrir_puente(self):
        self.ventana = VentanaFalsa()
        self.puente = Puente(self.recibir, self.ventana)

    def recibir(self, evento):
        json.dumps(evento)                   # todo lo que sale tiene que caber en JSON
        self.eventos.append(evento)
        if evento["tipo"] == "pregunta":
            self.dialogos.append(evento["dialogo"])
            respuesta = self.respuestas.pop(0) if self.respuestas else None
            if callable(respuesta):
                respuesta = respuesta(evento["dialogo"])
            self.puente.responder(evento["tarea"], respuesta)
        elif evento["tipo"] in ("fin", "cancelada", "error"):
            self.ultimo = evento
            self.acabada.set()

    def hacer(self, metodo, *argumentos, tipo="fin"):
        """Lanza una tarea, espera a que acabe y devuelve su resultado."""
        self.acabada.clear()
        getattr(self.puente, metodo)("t", *argumentos)
        self.assertTrue(self.acabada.wait(20), "la tarea no acaba")
        self.assertEqual(self.ultimo["tipo"], tipo, self.ultimo)
        self.assertEqual(self.respuestas, [], "quedan respuestas sin usar")
        return self.ultimo.get("resultado")

    def formulario(self, *rutas, **cambios):
        return {"extension": "", "filtro_modo": "contiene", "incluir": "", "excluir": "",
                "destino": self.tmp, "nombre_carpeta": "",
                "lineas": [{**linea_vacia(), "ruta": r, "extensiones": e} for r, e in rutas],
                **cambios}
