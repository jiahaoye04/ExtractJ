# -*- coding: utf-8 -*-
import os
import unittest
from unittest import mock

from tests.comun import CasoInterfaz, CasoTemporal, ej, escribir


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
        with mock.patch.object(ej.os, "startfile", startfile), \
                mock.patch.object(ej.subprocess, "Popen",
                                  lambda orden: hecho.append(("popen", orden))):
            self.assertTrue(ej.abrir_ruta(ruta))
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
        self.assertFalse(ej.abrir_ruta(self.ruta("nada.txt")))


class Menu(CasoInterfaz):

    def setUp(self):
        super().setUp()
        # El portapapeles es el de verdad: aqui solo se apunta lo que iria.
        self.copiado = []
        for nombre, falso in (("clipboard_clear", lambda *_: None),
                              ("clipboard_append", lambda _w, t: self.copiado.append(t))):
            parche = mock.patch.object(ej.tk.Misc, nombre, falso)
            parche.start()
            self.addCleanup(parche.stop)

    def opciones(self, menu):
        """{texto: activa} del menu, sin ensenarlo."""
        construido = menu.construir()
        return {construido.entrycget(i, "label"): construido.entrycget(i, "state") == "normal"
                for i in range(construido.index("end") + 1)
                if construido.type(i) == "command"}

    def pulsar(self, menu, texto):
        construido = menu.construir()
        for i in range(construido.index("end") + 1):
            if construido.type(i) == "command" and construido.entrycget(i, "label") == texto:
                construido.invoke(i)

    def test_revision(self):
        app = self.abrir_app()
        original = escribir(self.ruta("src", "A.java"), "a")
        escribir(self.ruta("src", "B.java"), "b")
        self.extraer(self.ruta("src"))
        copia = self.ruta("destino", "CopiaJAVA")
        os.remove(self.ruta("src", "B.java"))
        app._abrir_devolver([copia])
        pantalla = app.pantalla_actual()
        self.esperar(lambda: pantalla.filas)
        tabla = pantalla.tabla
        indices = {f["nombre"]: str(i) for i, f in enumerate(tabla.filas)}

        # El clic derecho selecciona la fila antes de abrir el menu.
        caja = tabla.arbol.bbox(indices["A.java"], "fichero")
        with mock.patch.object(ej.tk.Menu, "tk_popup") as popup:
            tabla.arbol.event_generate("<Button-3>", x=caja[0] + 5, y=caja[1] + 5)
            app.update()
            self.assertTrue(popup.called)
        self.assertEqual(tabla.seleccionada()["nombre"], "A.java")
        self.assertEqual(len(self.opciones(tabla.menu)), 6)
        self.assertTrue(all(self.opciones(tabla.menu).values()))
        self.pulsar(tabla.menu, "Copiar ruta del original")
        self.assertEqual(self.copiado.pop(), original)
        with mock.patch.object(ej, "abrir_ruta", return_value=False) as abrir:
            self.pulsar(tabla.menu, "Abrir copia")
        abrir.assert_called_once_with(os.path.join(copia, "A.java"))
        self.assertEqual(self.avisos[-1][0], "showerror")

        tabla.arbol.selection_set(indices["B.java"])          # ya no tiene original
        self.assertEqual([t for t, activa in self.opciones(tabla.menu).items() if not activa],
                         ["Abrir original", "Mostrar original en la carpeta",
                          "Copiar ruta del original"])
        app.config_app.tema = "oscuro"
        app._aplicar_tema()
        self.assertEqual(str(tabla.menu.construir().cget("bg")),
                         ej.PALETAS["oscuro"]["tarjeta"])

    def test_ver_ficheros_e_historial(self):
        app = self.abrir_app()
        original = escribir(self.ruta("src", "A.java"), "a")
        self.extraer(self.ruta("src"))
        app._ver_guardado(app.config_app.recientes[0])
        pantalla = app.pantalla_actual()
        pantalla.tabla.selection_set("0")
        self.pulsar(pantalla.menu, "Copiar ruta del original")
        self.assertEqual(self.copiado.pop(), original)
        app.volver()

        app._abrir_historial()
        pantalla = app.pantalla_actual()
        pantalla.tabla.selection_set("0")
        opciones = self.opciones(pantalla.menu)
        self.assertEqual(len(opciones), 8)
        self.assertTrue(opciones["Abrir copia"] and opciones["Abrir original"])
        self.assertFalse(opciones["Deshacer devolucion"]
                         or opciones["Ver versiones sustituidas"])

    def test_rutas_del_historial(self):
        rutas = ej.PantallaHistorial._rutas_entrada
        base = {"tipo": "devolucion", "origen": "copia"}
        uno, dos = os.path.join(self.tmp, "a", "A"), os.path.join(self.tmp, "b", "B")
        self.assertEqual(rutas(dict(base, originales=[uno])), ("copia", uno))
        self.assertEqual(rutas(dict(base, originales=[uno, dos])), ("copia", self.tmp))
        self.assertEqual(rutas({"extension": "actualizacion", "destino": "x"}), ("x", ""))
