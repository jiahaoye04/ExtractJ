# -*- coding: utf-8 -*-
import os
import threading
from unittest import mock

from tests.comun import CasoInterfaz, ej, escribir


class Marcas(CasoInterfaz):

    def marcas(self):
        return [b.cget("text") for _, b, _ in self.app._marcas if b.winfo_manager()]

    def revisar(self):
        self.app._revisar_cambios()
        self.esperar(lambda: self.app._revision is None)
        return self.marcas()

    def preparar(self):
        app = self.abrir_app()
        for nombre in "ABC":
            escribir(self.ruta("src", nombre + ".java"), nombre)
        self.extraer(self.ruta("src"))
        self.copia = self.ruta("destino", "CopiaJAVA")
        return app

    def test_marca_clic_y_devolver(self):
        app = self.preparar()
        self.assertEqual(self.revisar(), [])
        escribir(os.path.join(self.copia, "A.java"), "retocado")
        escribir(os.path.join(self.copia, "Nuevo.java"), "no cuenta")
        self.assertEqual(self.revisar(), ["\u270e 1"])
        escribir(os.path.join(self.copia, "B.java"), "retocado")
        self.assertEqual(self.revisar(), ["\u270e 2"])
        self.assertEqual(app._marcas[0][2].texto,
                         "2 ficheros cambiados sin devolver en CopiaJAVA")

        app._marcas[0][1].invoke()
        pantalla = app.pantalla_actual()
        self.assertIsInstance(pantalla, ej.PantallaDevolver)
        self.esperar(lambda: pantalla.filas)
        pantalla._aplicar()
        app.volver()                     # se vuelve a contar sola
        self.esperar(lambda: not self.marcas())

    def test_se_revisa_sola_y_sin_repetir_lectura(self):
        self.preparar()
        escribir(os.path.join(self.copia, "A.java"), "retocado")
        real, veces = ej.cambios_sin_devolver, []

        def contada(*args):
            veces.append(args)
            return real(*args)
        with mock.patch.object(ej, "cambios_sin_devolver", contada):
            # Lo que pasa al volver a la ventana desde el editor.
            self.app._programar_revision()
            self.esperar(lambda: self.marcas() == ["\u270e 1"])
            antes = len(veces)
            self.revisar()
            self.assertEqual(len(veces), antes)

    def test_al_arrancar(self):
        self.preparar()
        escribir(os.path.join(self.copia, "A.java"), "retocado")
        config = self.leer_config()
        self._cerrar_app()
        self.abrir_app(config)
        self.esperar(lambda: self.marcas() == ["\u270e 1"])

    def test_reciente_sin_destino_y_carpeta_compartida(self):
        app = self.preparar()
        grupo = app.config_app.recientes[0]
        del grupo["destino"]             # como los de la 2.x
        self.assertEqual(app._carpeta_de_reciente(grupo), self.copia)
        escribir(self.ruta("src2", "Z.java"), "z")
        self.extraer(self.ruta("src2"))
        self.assertEqual(len(app.config_app.recientes), 2)
        self.assertEqual(len(app._marcas), 1)

    def test_sin_registro_o_sin_carpeta(self):
        self.preparar()
        escribir(os.path.join(self.copia, "A.java"), "retocado")
        os.remove(os.path.join(self.copia, ej.REGISTRO_ORIGENES))
        self.assertEqual(self.revisar(), [])
        ej.shutil.rmtree(self.copia)
        self.assertEqual(self.revisar(), [])

    def test_extraer_espera_a_que_suelte_los_ficheros(self):
        app = self.preparar()
        self.revisar()
        escribir(os.path.join(self.copia, "A.java"), "retocado")
        dentro = threading.Event()

        def lenta(_carpeta, cancelar):
            with open(os.path.join(self.copia, "A.java"), "rb"):
                dentro.set()
                while not cancelar():
                    pass
            return 0, 0
        with mock.patch.object(ej, "cambios_sin_devolver", lenta):
            app._revisar_cambios()
            self.assertTrue(dentro.wait(5))
        with mock.patch.object(ej, "preguntar_opciones", return_value="extraer"):
            self.extraer(self.ruta("src"))
        self.assertIn("Se han copiado 3", self.avisos[-1][1])
