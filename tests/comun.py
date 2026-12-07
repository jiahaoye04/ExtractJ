# -*- coding: utf-8 -*-
"""Aislamiento de las pruebas.

ExtractJ guarda su config y sus copias junto al .py. Para no tocar NUNCA los
datos reales, aqui se copia el .py a una carpeta temporal y se importa desde
alli: directorio_programa() pasa a ser esa carpeta.
"""

import atexit
import gc
import importlib.util
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
from unittest import mock

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PROGRAMA = tempfile.mkdtemp(prefix="extractj_pruebas_")
atexit.register(shutil.rmtree, PROGRAMA, True)


def _importar():
    destino = os.path.join(PROGRAMA, "ExtraerFicheros.py")
    shutil.copy2(os.path.join(RAIZ, "ExtraerFicheros.py"), destino)
    spec = importlib.util.spec_from_file_location("extractj_en_pruebas", destino)
    modulo = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = modulo
    spec.loader.exec_module(modulo)
    assert os.path.normcase(modulo.directorio_programa()) == os.path.normcase(PROGRAMA)
    return modulo


ej = _importar()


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
    """Cada prueba, con su carpeta temporal y el programa recien estrenado."""

    def setUp(self):
        self.tmp = os.path.realpath(tempfile.mkdtemp(prefix="extractj_caso_"))
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self._limpiar_programa()

    @staticmethod
    def _limpiar_programa():
        for nombre in os.listdir(PROGRAMA):
            ruta = os.path.join(PROGRAMA, nombre)
            if os.path.isdir(ruta):
                shutil.rmtree(ruta, ignore_errors=True)
            elif nombre != "ExtraerFicheros.py":
                os.remove(ruta)

    def ruta(self, *partes):
        return os.path.join(self.tmp, *partes)

    def poner_config(self, datos):
        with open(os.path.join(PROGRAMA, "config.json"), "w", encoding="utf-8") as f:
            json.dump(datos, f)

    def leer_config(self):
        with open(os.path.join(PROGRAMA, "config.json"), "r", encoding="utf-8") as f:
            return json.load(f)


class CasoInterfaz(CasoTemporal):
    """Aplicacion de verdad, sin mainloop. Los avisos no se ensenan: quedan
    apuntados en self.avisos y los askyesno responden self.respuesta."""

    def setUp(self):
        super().setUp()
        self.avisos = []
        self.respuesta = True
        for nombre in ("showinfo", "showwarning", "showerror", "askyesno"):
            parche = mock.patch.object(ej.messagebox, nombre, self._aviso(nombre))
            parche.start()
            self.addCleanup(parche.stop)
        for nombre in ("abrir_carpeta",):
            parche = mock.patch.object(ej, nombre, lambda *_: True)
            parche.start()
            self.addCleanup(parche.stop)
        self.errores = []
        # Sin mainloop, si el recolector salta en un hilo de trabajo y se topa
        # con variables de Tk, protesta. Se recoge al acabar, en el principal.
        gc.disable()
        self.addCleanup(gc.collect)
        self.addCleanup(gc.enable)

    def _aviso(self, nombre):
        def falso(_titulo=None, texto="", **_kw):
            self.avisos.append((nombre, texto))
            return self.respuesta
        return falso

    def abrir_app(self, config=None):
        datos = {"version": 5, "destino": self.ruta("destino"), "tema": "claro",
                 "abrir_al_terminar": False}
        os.makedirs(self.ruta("destino"), exist_ok=True)
        datos.update(config or {})
        self.poner_config(datos)
        try:
            app = ej.Aplicacion()
        except ej.tk.TclError as error:
            self.skipTest("Sin pantalla: %s" % error)
        app.report_callback_exception = lambda *e: self.errores.append(e)
        self.app = app
        self.addCleanup(self._cerrar_app)
        app.update()
        return app

    def _cerrar_app(self):
        try:
            # Las tareas periodicas de la aplicacion no deben sobrevivirla: Tk
            # llenaria la salida de avisos.
            for tarea in self.app.tk.splitlist(self.app.tk.call("after", "info")):
                self.app.tk.call("after", "cancel", tarea)
            self.app.destroy()
        except ej.tk.TclError:
            pass
        # Una excepcion dentro de un evento de Tk no llega sola a la prueba.
        if self.errores:
            raise self.errores[0][1]

    def esperar(self, condicion, segundos=10):
        limite = time.time() + segundos
        while not condicion():
            if self.errores:
                raise self.errores[0][1]
            if time.time() > limite:
                self.fail("Se ha agotado la espera")
            self.app.update()
            time.sleep(0.01)
        self.app.update()

    def ventanas(self):
        """Ventanas de nivel superior con marco (las ayudas no cuentan)."""
        todas = [self.app]

        def bajar(widget):
            for hijo in widget.winfo_children():
                if isinstance(hijo, ej.tk.Toplevel) and not hijo.overrideredirect():
                    todas.append(hijo)
                bajar(hijo)
        bajar(self.app)
        return todas

    def extraer(self, origen, extensiones=(".java",)):
        """Extraccion completa de una carpeta desde la pantalla principal."""
        self.app._limpiar_lineas()
        linea = self.app.lineas[0]
        linea["ruta"].set(origen)
        linea["extensiones"].set(" ".join(extensiones))
        self.app._iniciar_extraccion()
        self.esperar(lambda: not self.app._extrayendo)
