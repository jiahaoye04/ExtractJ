import os
import subprocess
import unittest
from unittest import mock

from extractj.winapi import abrir_ruta
from tests.comun import CasoTemporal, escribir


@unittest.skipUnless(os.name == "nt", "Solo Windows")
class Abrir(CasoTemporal):

    def lanzado(self, nombre, error=None):
        """Lo que se ejecutaria al abrir un fichero con ese nombre."""
        ruta = escribir(self.ruta(nombre), "x")
        hecho = []

        def startfile(*args):
            hecho.append(("startfile",) + args[1:])
            if error:
                raise error
        with mock.patch.object(os, "startfile", startfile), \
                mock.patch.object(subprocess, "Popen",
                                  lambda orden: hecho.append(("popen", orden))):
            self.assertTrue(abrir_ruta(ruta))
        return hecho

    def test_documentos(self):
        self.assertEqual(self.lanzado("A.java"), [("startfile",)])
        self.assertIn("OpenAs_RunDLL", self.lanzado("A.jsp", OSError("sin programa"))[1][1])

    def test_los_scripts_no_se_ejecutan(self):
        for nombre in ("a.js", "a.BAT", "a.vbs", "a.ps1"):
            self.assertEqual(self.lanzado(nombre), [("startfile", "edit")], nombre)
        self.assertEqual(self.lanzado("a.js", OSError("sin verbo"))[1][1][0], "notepad.exe")

    def test_los_programas_solo_se_ensenan(self):
        for nombre in ("a.exe", "a.jar"):
            orden = self.lanzado(nombre)
            self.assertEqual(orden, [("popen", 'explorer /select,"%s"' % self.ruta(nombre))])

    def test_lo_que_no_existe(self):
        self.assertFalse(abrir_ruta(self.ruta("nada.txt")))
