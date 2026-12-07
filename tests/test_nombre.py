# -*- coding: utf-8 -*-
import os
import unittest
from unittest import mock

from tests.comun import CasoInterfaz, ej, escribir


def rutas(*listas):
    return [{"ruta": "C:\\r%d" % i, "extensiones": list(l)} for i, l in enumerate(listas)]


class Nombres(unittest.TestCase):

    def test_automatico_como_siempre(self):
        self.assertEqual(ej.nombre_carpeta_destino(rutas([".java"])), "CopiaJAVA")
        self.assertEqual(ej.nombre_carpeta_destino(rutas([".java"], [".jsp"])), "CopiaMIXTO")
        self.assertEqual(ej.nombre_carpeta_destino(rutas([".java"], [])), "CopiaMIXTO")
        self.assertEqual(ej.nombre_carpeta_destino(rutas([], [])), "CopiaTODO")

    def test_personalizado_y_ext(self):
        java = rutas([".java"])
        self.assertEqual(ej.nombre_carpeta_destino(java, "ConstanteJAVA"), "ConstanteJAVA")
        self.assertEqual(ej.nombre_carpeta_destino(java, "Constante{EXT}"), "ConstanteJAVA")
        self.assertEqual(ej.nombre_carpeta_destino(rutas([]), "{ext}_x"), "TODO_x")
        self.assertEqual(ej.nombre_carpeta_destino(java, "   "), "CopiaJAVA")

    def test_validos(self):
        for nombre in ("", "ConstanteJAVA", "con espacios", "v1.2", "CONSTANTE", "COM10",
                       ".oculta", "Ñandú (2)"):
            self.assertEqual(ej.error_nombre_carpeta(nombre), "", nombre)

    def test_no_validos(self):
        for nombre in ("a\\b", "a/b", "C:", "a*", "a?", 'a"', "a<", "a>", "a|", ".", "..",
                       "acaba ", "acaba.", "CON", "nul", "Com1", "lpt9.txt", "a\tb", "x" * 300):
            self.assertNotEqual(ej.error_nombre_carpeta(nombre), "", nombre)


class NombreEnPantalla(CasoInterfaz):

    def test_relleno_aviso_y_error_en_linea(self):
        app = self.abrir_app()
        app.lineas[0]["ruta"].set(self.ruta("src"))
        app.lineas[0]["extensiones"].set(".java")
        app.update()
        self.assertEqual(app.fantasma_nombre.cget("text"), "CopiaJAVA (automatico)")
        self.assertTrue(app.fantasma_nombre.winfo_ismapped())
        app.var_nombre_carpeta.set("Constante{EXT}")
        app.update()
        self.assertFalse(app.fantasma_nombre.winfo_ismapped())
        self.assertIn("ConstanteJAVA", app.etiqueta_destino_final.cget("text"))
        app.var_nombre_carpeta.set("a:b")
        self.assertEqual(app.etiqueta_destino_final.cget("style"), "Error.TLabel")
        self.assertEqual(self.avisos, [])
        escribir(self.ruta("src", "A.java"), "a")
        app._iniciar_extraccion()
        self.assertFalse(app._extrayendo)
        self.assertEqual(self.avisos[0][0], "showerror")

    def test_extraer_guarda_el_nombre_real(self):
        app = self.abrir_app()
        escribir(self.ruta("src", "A.java"), "a")
        app._limpiar_lineas()
        app.lineas[0]["ruta"].set(self.ruta("src"))
        app.lineas[0]["extensiones"].set(".java")
        app.var_nombre_carpeta.set("Mia{EXT}")
        app._iniciar_extraccion()
        self.esperar(lambda: not app._extrayendo)
        destino = self.ruta("destino", "MiaJAVA")
        self.assertTrue(os.path.isfile(os.path.join(destino, "A.java")))
        self.assertEqual(app.ultima_extraccion(), destino)
        reciente = app.config_app.recientes[0]
        self.assertEqual((reciente["nombre_carpeta"], reciente["destino"]),
                         ("Mia{EXT}", destino))
        otra = ej.Configuracion().recientes[0]
        self.assertEqual((otra["nombre_carpeta"], otra["destino"]), ("Mia{EXT}", destino))

    def test_cuenta_para_la_estrella_y_se_carga(self):
        app = self.abrir_app()
        os.makedirs(self.ruta("src"))
        app.lineas[0]["ruta"].set(self.ruta("src"))
        app.var_nombre_carpeta.set("Constante{EXT}")
        with mock.patch.object(ej.simpledialog, "askstring", return_value="Fav"):
            app._alternar_favorito_actual()
        self.assertIn("En favoritos", app.boton_favorito.cget("text"))
        app.var_nombre_carpeta.set("")
        self.assertIn("Guardar", app.boton_favorito.cget("text"))
        app._limpiar_lineas()
        app._cargar_grupo(app.config_app.favoritos[0])
        self.assertEqual(app.var_nombre_carpeta.get(), "Constante{EXT}")
        self.assertIn("En favoritos", app.boton_favorito.cget("text"))
