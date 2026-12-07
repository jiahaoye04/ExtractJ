"""Ajustes y lo que el Puente hace con la ventana."""

import json
import os
from unittest import mock

from extractj import winapi
from tests.comun import CasoPuente, escribir


class Ajustes(CasoPuente):

    def poner(self, clave, valor):
        return self.hacer("cambiar_ajuste", clave, valor)

    def extraer(self, *nombres):
        for nombre in nombres:
            escribir(self.ruta(nombre, "A.java"), nombre)
            self.hacer("extraer", self.formulario((self.ruta(nombre), ".java"),
                                                  nombre_carpeta="de_" + nombre))

    def test_arranque(self):
        datos = self.puente._datos()
        json.dumps(datos)
        self.assertEqual(datos["formulario"]["lineas"][0]["ruta"], "")

    def test_bajar_el_limite_pregunta_si_borra_copias(self):
        self.extraer("uno", "dos", "tres")
        copias = [g["guardado"]["carpeta"] for g in self.puente._cfg.recientes]
        self.respuestas = ["no"]
        self.assertNotEqual(self.poner("max_guardados", 1)["ajustes"]["max_guardados"], 1)
        self.assertTrue(all(map(os.path.isdir, copias)))
        self.respuestas = ["si"]
        self.assertEqual(self.poner("max_guardados", 1)["ajustes"]["max_guardados"], 1)
        self.assertEqual([os.path.isdir(c) for c in copias], [True, False, False])
        # Recordar menos también recorta la lista, y ya no hay copias que perder
        self.assertEqual(len(self.poner("max_recientes", 2)["grupos"]["recientes"]), 2)

    def test_valores_fuera_de_sitio(self):
        antes = self.puente._ajustes()
        self.assertEqual(self.poner("max_recientes", "x")["ajustes"], antes)
        self.assertEqual(self.poner("devoluciones_dias", 10 ** 9)["ajustes"]["devoluciones_dias"],
                         antes["tope_dias"])
        self.assertEqual(self.poner("max_guardados", 10 ** 9)["ajustes"]["max_guardados"],
                         antes["max_recientes"])

    def test_raices_y_constante(self):
        self.assertEqual(self.poner("raiz_nueva", self.tmp)["error"], "")
        self.assertTrue(self.poner("raiz_nueva", self.tmp.upper())["error"])
        self.assertEqual(self.poner("raiz_quitada", self.tmp)["ajustes"]["raices_busqueda"], [])
        self.assertTrue(self.poner("constante_nombre", "a/b")["error"])
        self.assertTrue(self.poner("constante_nombre", " ")["error"])
        self.poner("constante_nombre", "Referencia")
        ajustes = self.poner("constante_base", self.tmp)["ajustes"]
        self.assertEqual(ajustes["constante"], self.ruta("Referencia"))

    def test_temas(self):
        self.assertEqual(self.puente.cambiar_tema("sakura")["tema"], "sakura")
        self.assertEqual(self.puente.cambiar_tema("inventado")["tema"], "sakura")
        propio = self.puente.crear_tema("color", "#336699")
        self.assertEqual((propio["tema"], propio["semillas"]["acento"]), ("propio", "#336699"))
        self.puente.crear_tema("azar")
        with mock.patch.object(winapi, "color_acento", return_value=None):
            self.assertIsNone(self.puente.crear_tema("windows"))
        self.assertEqual(self.leer_config()["tema"], "propio")

    def test_cerrar_recuerda_el_formulario_y_la_ventana(self):
        self.puente.revisar_formulario(self.formulario((self.tmp, ""), extension="java"))
        self.assertTrue(self.puente._cerrar())
        guardado = self.leer_config()
        self.assertEqual(guardado["destino"], self.tmp)
        self.assertEqual(guardado["interfaz"]["ventana"], [10, 20, 900, 700])

    def test_abrir(self):
        self.assertEqual(self.puente.abrir(self.tmp), "")
        self.assertIn("Ya no está", self.puente.abrir(self.ruta("nada")))
        self.assertEqual(self.puente.abrir(self.tmp, "mostrar"), "")
        self.mostrar_en_carpeta.assert_called_once_with(self.tmp)

    def test_elegir_carpeta(self):
        self.assertIsNone(self.puente.elegir_carpeta(self.tmp))
        self.ventana.elegida = self.tmp + "/"
        self.assertEqual(self.puente.elegir_carpeta("no existe"), self.tmp)
