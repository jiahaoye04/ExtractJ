"""La sección Extraer, desde lo que pide la página."""

import os
import threading
from unittest import mock

from extractj import extraccion, puente_extraer
from extractj.registro import FICHERO_BASE, REGISTRO_ORIGENES
from tests.comun import CasoPuente, escribir, leer


class Extraer(CasoPuente):

    def setUp(self):
        super().setUp()
        escribir(self.ruta("src", "A.java"), "clase A")
        escribir(self.ruta("src", "sub", "B.java"), "clase B")
        escribir(self.ruta("src", "c.txt"), "c")
        self.uno = self.formulario((self.ruta("src"), ".java"))
        self.destino = self.ruta("srcJAVA")

    def test_en_limpio(self):
        resultado = self.hacer("extraer", self.uno)
        destino = self.puente._cfg.historial[0]["destino"]
        self.assertEqual(set(os.listdir(destino)) - {REGISTRO_ORIGENES, FICHERO_BASE},
                         {"A.java", "B.java"})
        self.assertEqual(resultado["estado"], "Hecho. 2 ficheros copiados.")
        self.assertEqual(self.dialogos[-1]["tono"], "hecho")
        self.assertEqual(len(resultado["grupos"]["recientes"]), 1)
        self.assertTrue(resultado["grupos"]["recientes"][0]["guardado"])
        self.abrir_carpeta.assert_called_once_with(destino)
        self.assertEqual(self.leer_config()["destino"], self.tmp)

    def test_sin_abrir_al_terminar(self):
        self.hacer("cambiar_ajuste", "abrir_al_terminar", False)
        self.hacer("extraer", self.uno)
        self.abrir_carpeta.assert_not_called()

    def test_vaciar_pregunta_y_respeta_el_no(self):
        self.hacer("extraer", self.uno)
        destino = self.puente._cfg.historial[0]["destino"]
        escribir(self.ruta("src", "A.java"), "otra A")
        self.respuestas = ["no"]
        self.assertEqual(self.hacer("extraer", self.uno)["estado"], "Cancelado.")
        self.assertEqual(leer(os.path.join(destino, "A.java")), b"clase A")
        self.respuestas = ["si", "aceptar"]
        self.hacer("extraer", self.uno)
        self.assertEqual(leer(os.path.join(destino, "A.java")), b"otra A")

    def test_vaciar_con_cambios_ofrece_devolver(self):
        self.hacer("extraer", self.uno)
        destino = self.puente._cfg.historial[0]["destino"]
        escribir(os.path.join(destino, "A.java"), "retocada")
        self.respuestas = ["devolver"]
        self.assertEqual(self.hacer("extraer", self.uno)["devolver"], [destino])
        self.assertEqual(self.dialogos[-1]["defecto"], "devolver")
        self.assertEqual(leer(os.path.join(destino, "A.java")), b"retocada")
        # Solo un fichero nuevo: no hay nada que devolver y lo seguro es no seguir
        escribir(os.path.join(destino, "A.java"), "clase A")
        escribir(os.path.join(destino, "mio.txt"), "mio")
        self.respuestas = [None]
        self.hacer("extraer", self.uno)
        self.assertEqual(self.dialogos[-1]["defecto"], "cancelar")
        self.assertTrue(os.path.exists(os.path.join(destino, "mio.txt")))

    def test_encima_con_colisiones(self):
        destino = self.ruta("mia")
        escribir(os.path.join(destino, "A.java"), "la mia, mas larga")
        escribir(os.path.join(destino, "B.java"), "otra mia")
        escribir(os.path.join(destino, "notas.txt"), "notas")
        formulario = {**self.uno, "nombre_carpeta": "mia"}
        self.assertIn("se copiará encima", self.puente.revisar_formulario(formulario)["destino"]["aviso"])

        self.respuestas = [None]
        self.assertEqual(self.hacer("extraer", formulario)["estado"], "Cancelado.")
        self.assertEqual(leer(os.path.join(destino, "A.java")), b"la mia, mas larga")

        def decidir(dialogo):
            self.assertEqual(dialogo["clase"], "colisiones")
            self.assertEqual(dialogo["colisiones"][0]["existente"]["tamano"], "17 B")
            return ["sustituir" if c["nombre"] == "A.java" else "mantener"
                    for c in dialogo["colisiones"]]
        self.respuestas = [decidir, "aceptar"]
        self.hacer("extraer", formulario)
        self.assertEqual(leer(os.path.join(destino, "A.java")), b"clase A")
        self.assertEqual(leer(os.path.join(destino, "B.java")), b"otra mia")
        self.assertEqual(leer(os.path.join(destino, "notas.txt")), b"notas")
        self.assertEqual(leer(os.path.join(self.puente._cfg.historial[0]["sustituidos"], "A.java")),
                         b"la mia, mas larga")

    def cancelar_al_copiar(self):
        """Pulsa Cancelar en cuanto se ha copiado el primer fichero."""
        original = extraccion.copiar_con_huella

        def copiar(*args, **kw):
            salida = original(*args, **kw)
            self.puente.cancelar("t")
            return salida
        return mock.patch.object(extraccion, "copiar_con_huella", copiar)

    def test_cancelar_no_deja_nada(self):
        with self.cancelar_al_copiar():
            resultado = self.hacer("extraer", self.uno)
        self.assertIn("Extracción cancelada", resultado["estado"])
        self.assertEqual(sorted(os.listdir(self.tmp)), ["src"])
        self.assertEqual(self.puente._cfg.recientes, [])
        self.assertEqual(self.puente._cfg.historial, [])

    def test_salir_a_media_extraccion(self):
        """Cerrar pregunta; al confirmar, se cancela, se recoge y entonces se cierra."""
        pausa, seguir = threading.Event(), threading.Event()
        original = extraccion.copiar_con_huella

        def copiar(*args, **kw):
            pausa.set()
            seguir.wait(10)
            return original(*args, **kw)
        with mock.patch.object(extraccion, "copiar_con_huella", copiar):
            self.puente.extraer("t", self.uno)
            self.assertTrue(pausa.wait(10))
            self.assertFalse(self.puente._cerrar())
            self.assertFalse(self.ventana.cerrada.is_set())
            self.puente.salir()
            seguir.set()
            self.assertTrue(self.ventana.cerrada.wait(10))
        self.assertTrue(self.acabada.wait(10))
        self.assertTrue(any(e["tipo"] == "salir" for e in self.eventos))
        self.assertEqual(sorted(os.listdir(self.tmp)), ["src"])
        self.assertEqual(self.dialogos, [])
        self.assertTrue(self.puente._cerrar())

    def test_datos_mal_puestos(self):
        for formulario, campo in (
                (self.formulario(), None),
                (self.formulario((self.ruta("nada"), "")), None),
                ({**self.uno, "nombre_carpeta": "a:b"}, "nombre"),
                ({**self.uno, "destino": self.ruta("nada", "de", "nada")}, None),
                ({**self.uno, "destino": self.ruta("src")}, None)):
            resultado = self.hacer("extraer", formulario)
            self.assertEqual(resultado["estado"], "Revisa los datos.")
            self.assertEqual(resultado.get("campo"), campo)
            self.assertEqual(self.dialogos[-1]["tono"], "error")
        self.assertEqual(sorted(os.listdir(self.tmp)), ["src"])

    def test_sin_ficheros(self):
        self.hacer("extraer", self.formulario((self.ruta("src"), ".css")))
        self.assertEqual(self.dialogos[-1]["titulo"], "No se ha encontrado ningún fichero")

    def test_un_fallo_inesperado_llega_a_la_pagina(self):
        with mock.patch.object(puente_extraer, "buscar_ficheros", side_effect=KeyError("raro")), \
                mock.patch("traceback.print_exc"):
            self.hacer("extraer", self.uno, tipo="error")
        self.assertIn("raro", self.ultimo["texto"])


class Formulario(CasoPuente):

    def test_revisar(self):
        escribir(self.ruta("src", "A.java"), "a")
        visto = self.puente.revisar_formulario(self.formulario((f'"{self.ruta("src")}"', ".java")))
        self.assertIn("JAVA", visto["automatico"])
        self.assertEqual(visto["destino"]["aviso"], "Se creará:")
        self.assertFalse(visto["favorito"])
        self.assertEqual(self.puente.revisar_formulario(
            self.formulario(("", "")))["destino"], {})
        self.assertIn("error", self.puente.revisar_formulario(
            self.formulario((self.tmp, ""), nombre_carpeta="con"))["destino"])

    def test_extension_global(self):
        self.assertEqual(self.puente.aplicar_global(".java", ["", ".css"]), [".java", ".css .java"])
        self.assertEqual(self.puente.aplicar_global(".jsp", [".java", ".css .java"]),
                         [".jsp", ".css .jsp"])

    def test_filtros(self):
        escrito = self.puente.filtros_para_editar({"min_kb": 1.5, "azar_modo": "numero",
                                                   "azar_valor": 3})
        self.assertEqual((escrito["min_kb"], escrito["azar_valor"]), ("1.5", "3"))
        self.assertEqual(self.puente.leer_filtros(escrito)["filtros"]["min_kb"], 1.5)
        self.assertIn("error", self.puente.leer_filtros({**escrito, "min_kb": "x"}))


class FavoritosYRecientes(CasoPuente):

    def setUp(self):
        super().setUp()
        escribir(self.ruta("src", "A.java"), "a")
        self.uno = self.formulario((self.ruta("src"), ".java"), nombre_carpeta="Mia{EXT}")

    def test_favorito_completo(self):
        self.respuestas = ["Lo mío"]
        grupos = self.hacer("alternar_favorito", self.uno)
        ficha = grupos["favoritos"][0]
        self.assertEqual(ficha["nombre"], "Lo mío")
        self.assertTrue(self.puente.revisar_formulario(self.uno)["favorito"])

        self.respuestas = ["Otro"]
        self.assertEqual(self.hacer("renombrar_favorito", ficha["id"])["favoritos"][0]["nombre"],
                         "Otro")
        cargado = self.puente.cargar_grupo("favoritos", ficha["id"], self.formulario(("", "")))
        self.assertEqual(cargado["nombre_carpeta"], "Mia{EXT}")
        self.assertEqual(cargado["lineas"][0]["extensiones"], ".java")
        self.assertIsNone(self.puente.cargar_grupo("favoritos", "nadie", self.uno))

        self.assertEqual(self.hacer("alternar_favorito", self.uno)["favoritos"], [])

    def test_cerrar_el_dialogo_no_guarda(self):
        self.respuestas = [None]
        self.assertEqual(self.hacer("alternar_favorito", self.uno)["favoritos"], [])
        self.hacer("alternar_favorito", self.formulario(("", "")))
        self.assertEqual(self.dialogos[-1]["tono"], "error")

    def test_quitar(self):
        self.respuestas = ["x"]
        quien = self.hacer("alternar_favorito", self.uno)["favoritos"][0]["id"]
        self.assertEqual(self.puente.quitar_favorito(quien)["favoritos"], [])
        self.assertEqual(self.leer_config()["favoritos"], [])

    def test_marca_de_cambios(self):
        self.hacer("extraer", self.uno)
        reciente = self.puente._grupos()["recientes"][0]
        self.hacer("revisar_recientes", [reciente["carpeta"]])
        self.assertIsNone(self.puente._grupos()["recientes"][0]["marca"])
        escribir(os.path.join(reciente["carpeta"], "A.java"), "retocada")
        self.hacer("revisar_recientes", [reciente["carpeta"]])
        self.assertEqual(self.puente._grupos()["recientes"][0]["marca"]["n"], 1)
        # Sin cambios en la carpeta no se vuelve a comparar
        with mock.patch.object(puente_extraer, "cambios_sin_devolver") as comparar:
            self.hacer("revisar_recientes", [reciente["carpeta"]])
        comparar.assert_not_called()

    def test_favorito_desde_un_reciente(self):
        self.hacer("extraer", self.uno)
        self.respuestas = ["De antes"]
        quien = self.puente._grupos()["recientes"][0]["id"]
        grupos = self.hacer("alternar_favorito_reciente", quien)
        self.assertEqual(grupos["favoritos"][0]["nombre"], "De antes")
        self.assertTrue(grupos["recientes"][0]["favorito"])
