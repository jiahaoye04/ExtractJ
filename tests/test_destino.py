"""La carpeta de destino: crear una dentro o usar la elegida."""

import os
from unittest import mock

from extractj import extraccion
from extractj.formulario import carpeta_final
from extractj.registro import FICHERO_BASE, REGISTRO_ORIGENES, es_preexistente
from tests import comun
from tests.comun import CasoPuente, escribir, leer


class CasoDestino(CasoPuente):

    def setUp(self):
        super().setUp()
        escribir(self.ruta("src", "A.java"), "clase A")
        escribir(self.ruta("src", "B.java"), "clase B")
        os.makedirs(self.ruta("copias"))

    def form(self, destino, modo="dentro", nombre=""):
        return self.formulario((self.ruta("src"), ".java"), destino=destino, modo_destino=modo,
                               nombre_carpeta=nombre)

    def ver(self, *datos):
        return self.puente.revisar_formulario(self.form(*datos))["destino"]

    def extraer(self, formulario, *respuestas):
        self.respuestas = [*respuestas]
        return self.hacer("extraer", formulario)

    def ficheros(self, *carpeta):
        return set(os.listdir(self.ruta(*carpeta))) - {REGISTRO_ORIGENES, FICHERO_BASE}


class CarpetaFinal(CasoDestino):

    def final(self, *datos):
        formulario = self.form(*datos)
        return carpeta_final(formulario, [{"ruta": self.ruta("src"), "extensiones": [".java"]}])[0]

    def test_nunca_sale_dos_veces_el_mismo_nombre(self):
        self.assertEqual(self.final(self.tmp), self.ruta("CopiaJAVA"))
        for datos in ((self.ruta("CopiaJAVA"),), (self.ruta("CopiaJAVA") + os.sep,),
                      (self.ruta("CopiaJAVA"), "dentro", "copia{EXT}")):
            self.assertEqual(self.final(*datos), self.ruta("CopiaJAVA"))
        self.assertEqual(self.final(self.ruta("copiajava")), self.ruta("copiajava"))
        self.assertEqual(self.final(self.ruta("abc"), "dentro", "ABC"), self.ruta("abc"))
        # Parecido no es igual
        self.assertEqual(self.final(self.ruta("abcd"), "dentro", "abc"), self.ruta("abcd", "abc"))

    def test_usar_esta_carpeta_no_mira_el_nombre(self):
        self.assertEqual(self.final(self.ruta("copias"), "aqui", "a:b"), self.ruta("copias"))

    def test_lo_que_dice_la_linea_es_lo_que_se_hace(self):
        for destino, modo, nombre, aviso, final in (
                ("copias", "dentro", "", "Se creará:", ("copias", "CopiaJAVA")),
                ("copias", "aqui", "", "copiará encima", ("copias",)),
                ("CopiaJAVA", "dentro", "", "No existe: se creará", ("CopiaJAVA",)),
                ("nueva", "aqui", "", "No existe: se creará", ("nueva",)),
                ("nueva", "dentro", "", "No existe: se creará", ("nueva", "CopiaJAVA"))):
            ver = self.ver(self.ruta(destino), modo, nombre)
            self.assertIn(aviso, ver["aviso"])
            self.assertEqual(ver["carpeta"], self.ruta(*final))
        for destino in (("no", "esta"), ("src", "A.java"), ("con",)):
            self.assertTrue(self.ver(self.ruta(*destino), "aqui")["mal"], destino)


class Extraer(CasoDestino):

    def test_en_la_elegida_que_ya_tenia_cosas(self):
        escribir(self.ruta("copias", "notas.txt"), "mías")
        self.extraer(self.form(self.ruta("copias"), "aqui"), "aceptar")
        self.assertEqual(self.ficheros("copias"), {"A.java", "B.java", "notas.txt"})
        # Otra vez: sigue siendo suya, así que se copia encima y no se vacía
        escribir(self.ruta("src", "A.java"), "otra")
        self.extraer(self.form(self.ruta("copias"), "aqui"), ["sustituir"], "aceptar")
        self.assertEqual(self.dialogos[-2]["clase"], "colisiones")
        self.assertEqual(self.ficheros("copias"), {"A.java", "B.java", "notas.txt"})

    def test_una_vacia_o_recien_creada_cuenta_como_del_usuario(self):
        self.extraer(self.form(self.ruta("copias"), "aqui"), "aceptar")
        self.extraer(self.form(self.ruta("nueva"), "aqui"), "si", "aceptar")
        for carpeta in ("copias", "nueva"):
            self.assertEqual(self.ficheros(carpeta), {"A.java", "B.java"})
            self.assertTrue(es_preexistente(self.ruta(carpeta)), carpeta)
            self.assertIn("encima", self.ver(self.ruta(carpeta), "aqui")["aviso"])

    def test_la_que_crea_extractj_dentro_de_una_nueva_es_suya(self):
        self.extraer(self.form(self.ruta("nueva")), "si", "aceptar")
        self.assertFalse(es_preexistente(self.ruta("nueva", "CopiaJAVA")))
        # y al elegirla después, se vacía en vez de crear otra dentro
        elegida = self.ruta("nueva", "CopiaJAVA")
        self.assertIn("vaciará", self.ver(elegida)["aviso"])
        os.remove(self.ruta("src", "B.java"))
        self.extraer(self.form(elegida), "si", "aceptar")
        self.assertEqual(self.ficheros("nueva", "CopiaJAVA"), {"A.java"})

    def test_decir_que_no_o_cancelar_no_deja_carpetas(self):
        self.assertEqual(self.extraer(self.form(self.ruta("nueva")), "no")["estado"], "Cancelado.")
        self.assertFalse(os.path.exists(self.ruta("nueva")))
        copiar = extraccion.copiar_con_huella

        def y_cancelar(*args):
            self.puente.cancelar("t")
            return copiar(*args)
        for modo in ("dentro", "aqui"):
            with mock.patch.object(extraccion, "copiar_con_huella", y_cancelar):
                self.extraer(self.form(self.ruta("nueva"), modo), "si", "aceptar")
            self.assertFalse(os.path.exists(self.ruta("nueva")), modo)

    def test_si_no_hay_nada_que_extraer_no_se_crea(self):
        formulario = {**self.form(self.ruta("nueva")), "incluir": "zzz"}
        self.extraer(formulario, "aceptar")
        self.assertFalse(os.path.exists(self.ruta("nueva")))

    def test_las_reglas_de_seguridad_siguen(self):
        for destino in (self.ruta("src"), self.tmp, comun.PROGRAMA):
            self.assertEqual(self.extraer(self.form(destino, "aqui"), "aceptar")["estado"],
                             "Revisa los datos.")
        self.assertEqual(self.ficheros("src"), {"A.java", "B.java"})
        self.assertNotIn("A.java", os.listdir(comun.PROGRAMA))

    def test_vaciar_avisa_de_las_subcarpetas(self):
        """Hasta la 4.1, elegir CopiaJAVA creaba otra dentro: ahora se vacía la de fuera."""
        self.extraer(self.form(self.tmp), "aceptar")
        dentro = escribir(self.ruta("CopiaJAVA", "CopiaJAVA", "A.java"), "sin devolver")
        os.makedirs(self.ruta("CopiaJAVA", "vacia"))
        self.extraer(self.form(self.ruta("CopiaJAVA")), None)
        self.assertIn("1 subcarpeta con ficheros", self.dialogos[-1]["texto"])
        self.assertEqual(self.dialogos[-1]["defecto"], "cancelar")
        self.assertEqual(leer(dentro), b"sin devolver")


class Recordar(CasoDestino):

    def test_favorito_con_su_carpeta(self):
        aqui = self.form(self.ruta("copias"), "aqui")
        self.respuestas = ["Mío"]
        ficha = self.hacer("alternar_favorito", aqui)["favoritos"][0]
        self.assertIn("en copias", ficha["info"])
        self.assertIn(self.ruta("copias"), ficha["detalle"])
        guardado = self.leer_config()["favoritos"][0]
        self.assertEqual((guardado["modo_destino"], guardado["destino"]), ("aqui", self.ruta("copias")))

        def estrella(*datos):
            return self.puente.revisar_formulario(self.form(*datos))["favorito"]
        self.assertTrue(estrella(self.ruta("copias"), "aqui"))
        self.assertTrue(estrella(self.ruta("copias"), "aqui", "no cuenta"))
        self.assertFalse(estrella(self.ruta("src"), "aqui"))
        self.assertFalse(estrella(self.ruta("copias")))

        self.abrir_puente()                  # y sigue tras volver a abrir
        ficha = self.puente._grupos()["favoritos"][0]
        cargado = self.puente.cargar_grupo("favoritos", ficha["id"], self.formulario(("", "")))
        self.assertEqual((cargado["modo_destino"], cargado["destino"]), ("aqui", self.ruta("copias")))
        self.assertTrue(self.puente.revisar_formulario(cargado)["favorito"])

    def test_los_de_antes_crean_carpeta_dentro(self):
        self.poner_config({"version": 7, "destino": self.tmp, "favoritos": [
            {"nombre": "Viejo", "nombre_carpeta": "Mia", "rutas": [
                {"ruta": self.ruta("src"), "extensiones": [".java"]}]}]})
        self.abrir_puente()
        self.assertTrue(self.puente.revisar_formulario(self.form(self.tmp, "dentro", "Mia"))["favorito"])
        ficha = self.puente._grupos()["favoritos"][0]
        # Con la carpeta de otro favorito puesta, vuelve al Destino de antes: no se crea
        # nada dentro de la carpeta del otro
        cargado = self.puente.cargar_grupo("favoritos", ficha["id"], self.formulario(
            ("", ""), destino=self.ruta("copias"), modo_destino="aqui"))
        self.assertEqual((cargado["modo_destino"], cargado["destino"], cargado["nombre_carpeta"]),
                         ("dentro", self.tmp, "Mia"))

    def test_anadir_uno_sin_carpeta_propia_no_cambia_la_escrita(self):
        self.poner_config({"destino": self.tmp, "favoritos": [
            {"nombre": "Viejo", "rutas": [{"ruta": self.ruta("copias"), "extensiones": []}]}]})
        self.abrir_puente()
        quien = self.puente._grupos()["favoritos"][0]["id"]
        cargado = self.puente.cargar_grupo("favoritos", quien, self.form(self.ruta("copias"), "aqui"))
        self.assertEqual(len(cargado["lineas"]), 2)
        self.assertEqual((cargado["modo_destino"], cargado["destino"]), ("aqui", self.ruta("copias")))

    def test_reciente(self):
        self.extraer(self.form(self.ruta("copias"), "aqui"), "aceptar")
        self.abrir_puente()
        reciente = self.puente._grupos()["recientes"][0]
        self.assertEqual(reciente["carpeta"], self.ruta("copias"))
        cargado = self.puente.cargar_grupo("recientes", reciente["id"], self.formulario(("", "")))
        self.assertEqual((cargado["modo_destino"], cargado["destino"]), ("aqui", self.ruta("copias")))

    def test_la_carpeta_suelta_se_recuerda_y_no_mueve_la_constante(self):
        self.puente.revisar_formulario(self.form(self.tmp))
        constante = self.puente._cfg.carpeta_constante()
        self.puente.revisar_formulario(self.form(self.ruta("copias"), "aqui"))
        self.assertEqual(self.puente._cfg.carpeta_constante(), constante)
        self.puente._cerrar()
        self.abrir_puente()
        self.assertEqual((self.puente._formulario["modo_destino"], self.puente._formulario["destino"]),
                         ("aqui", self.ruta("copias")))
        self.assertEqual(self.puente._cfg.destino, self.tmp)
