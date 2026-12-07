# -*- coding: utf-8 -*-
import threading
from unittest import mock

from tests.comun import CasoInterfaz, ej, escribir


class Pantallas(CasoInterfaz):

    def test_apilar_y_volver(self):
        app = self.abrir_app()
        app._abrir_devolver()
        app.update()
        self.assertIsInstance(app.pantalla_actual(), ej.PantallaDevolver)
        self.assertEqual(app.title(), "Extraer Ficheros - Devolver al origen")
        self.assertFalse(app.marco_raiz.winfo_ismapped())
        app._abrir_historial()
        app.update()
        self.assertEqual(len(app.pila), 2)
        self.assertEqual(len(self.ventanas()), 1)
        app.volver()
        app.update()
        self.assertIsInstance(app.pantalla_actual(), ej.PantallaDevolver)
        app.volver()
        app.update()
        self.assertIsNone(app.pantalla_actual())
        self.assertTrue(app.marco_raiz.winfo_ismapped())
        self.assertEqual(app.title(), "Extraer Ficheros")
        app.volver()                      # en la principal no hace nada
        self.assertTrue(app.winfo_exists())

    def test_no_duplica_y_pasa_los_parametros(self):
        app = self.abrir_app()
        escribir(self.ruta("copia", "A.java"), "class A {}")
        app._abrir_devolver()
        primera = app.pantalla_actual()
        app._abrir_historial()
        app._abrir_actualizar()
        app._abrir_devolver([self.ruta("copia")])
        self.assertIs(app.pantalla_actual(), primera)
        self.assertEqual(len(app.pila), 1)
        self.assertIn(self.ruta("copia"), primera.carpetas)
        self.esperar(lambda: not primera.analizando())
        self.assertEqual(len(primera.filas), 1)

    def test_la_principal_conserva_su_estado_y_ancho(self):
        app = self.abrir_app()
        app.lineas[0]["ruta"].set("C:\\algo")
        app._anadir_linea("C:\\otra", [".java"])
        app.update()
        app.geometry("1010x%d" % app.winfo_height())
        app.update()
        alto = app.winfo_height()
        app._abrir_historial()
        app.update()
        self.assertGreaterEqual(app.winfo_width(), ej.PantallaHistorial.MINIMO[0])
        app.volver()
        app.update()
        self.assertEqual([l["ruta"].get() for l in app.lineas], ["C:\\algo", "C:\\otra"])
        self.assertEqual((app.winfo_width(), app.winfo_height()), (1010, alto))

    def test_cada_pantalla_recuerda_su_tamano(self):
        app = self.abrir_app()
        app._abrir_historial()
        app.geometry("900x430")
        app.update()
        app.volver()
        app._abrir_actualizar()
        app.update()
        app.volver()
        app._abrir_historial()
        app.update()
        self.assertEqual((app.winfo_width(), app.winfo_height()), (900, 430))
        self.assertEqual(self.leer_config()["interfaz"]["tamanos"]["historial"], [900, 430])

    def test_salir_a_medio_analisis_lo_cancela(self):
        app = self.abrir_app()
        escribir(self.ruta("copia", "A.java"), "class A {}")
        empezado, seguir, resultado = threading.Event(), threading.Event(), []

        def lento(_carpeta, _raices, _excluir, _avisar, cancelar):
            empezado.set()
            seguir.wait(5)
            resultado.append(cancelar())
            return []

        with mock.patch.object(ej, "analizar_devolucion", lento):
            app._abrir_devolver([self.ruta("copia")])
            self.esperar(empezado.is_set)
            app.volver()
            seguir.set()
            self.esperar(lambda: resultado)
            for _ in range(20):
                app.update()
        self.assertEqual(resultado, [True])
        self.assertEqual(self.avisos, [(a, b) for a, b in self.avisos if "registro" in b])

    def test_extrayendo_no_se_navega(self):
        app = self.abrir_app()
        app._extrayendo = True
        app._abrir_historial()
        app._abrir_devolver()
        self.assertEqual(app.pila, [])
        app._extrayendo = False

    def test_con_un_modal_no_se_navega(self):
        app = self.abrir_app()
        dialogo = ej.DialogoOpciones(app, "x", "texto", [("a", "A")])
        app.update()
        app._abrir_historial()
        self.assertEqual(app.pila, [])
        dialogo.destroy()
        app._abrir_historial()
        self.assertEqual(len(app.pila), 1)

    def test_escape_y_alt_izquierda(self):
        app = self.abrir_app()
        for secuencia in ("<Escape>", "<Alt-Left>"):
            app._abrir_historial()
            app.update()
            app.focus_force()
            app.pantalla_actual().boton_volver.event_generate(secuencia)
            app.update()
            self.assertEqual(app.pila, [], secuencia)

    def test_extraccion_completa_y_ver_ficheros(self):
        app = self.abrir_app()
        escribir(self.ruta("src", "a", "A.java"), "class A {}")
        self.extraer(self.ruta("src"))
        self.assertTrue(ej.os.path.isfile(self.ruta("destino", "CopiaJAVA", "A.java")))
        app._ver_guardado(app.config_app.recientes[0])
        app.update()
        self.assertIsInstance(app.pantalla_actual(), ej.PantallaContenido)
        self.assertEqual(len(self.ventanas()), 1)
