"""El aviso de que la Constante se ha quedado vieja, por el Puente y sin ventana."""

import os
import shutil
import threading
from unittest import mock

from extractj import puente_extraer, revision
from extractj.config import MAX_AVISOS_VISTOS, Configuracion
from extractj.registro import REGISTRO_ORIGENES, huella_fichero
from tests.comun import CasoPuente, escribir, leer
from tests.test_workspaces import SRC, CasoWorkspaces


class Constante(CasoPuente):

    def setUp(self):
        super().setUp()
        for nombre in "ABC":
            self.original(nombre, "la primera")
        self.puente._cfg.abrir_al_terminar = False
        self.respuestas = ["aceptar"]
        self.hacer("extraer", self.formulario((self.ruta("src"), ".java"), nombre_carpeta="ConstanteJAVA"))
        self.constante = self.puente._cfg.carpeta_constante()
        self.assertEqual(self.constante, self.ruta("ConstanteJAVA"))

    def original(self, nombre, texto):
        return escribir(self.ruta("src", "p", nombre + ".java"), "package p;\n// %s\n" % texto)

    def copia(self, nombre):
        return os.path.join(self.constante, nombre + ".java")

    def aviso(self):
        return self.hacer("revisar_constante")["aviso"]

    def test_dice_cuantos_han_cambiado(self):
        self.assertIsNone(self.aviso())
        self.original("A", "otra")
        self.assertEqual(self.aviso(), {"carpeta": self.constante, "texto":
                                        "1 fichero de ConstanteJAVA ha cambiado en el origen"})
        self.original("B", "otra")
        self.assertIn("2 ficheros", self.aviso()["texto"])
        self.original("A", "la primera")     # vuelve a ser como era, aunque con otra fecha
        self.assertIn("1 fichero ", self.aviso()["texto"])

    def test_lo_que_no_cuenta(self):
        os.remove(self.original("A", "da igual"))                    # ya no existe
        escribir(self.copia("B"), "retocada")                        # ha cambiado la copia
        shutil.copy(self.original("C", "otra"), self.copia("C"))     # ya se ha puesto al día a mano
        self.assertIsNone(self.aviso())
        self.original("B", "otra")
        self.assertIn("1 fichero ", self.aviso()["texto"])
        os.remove(self.copia("B"))                                   # esa copia ya no está
        self.assertIsNone(self.aviso())

    def test_sin_registro_o_sin_carpeta_no_dice_nada(self):
        self.original("A", "otra")
        os.remove(os.path.join(self.constante, REGISTRO_ORIGENES))
        self.assertIsNone(self.aviso())
        escribir(os.path.join(self.constante, REGISTRO_ORIGENES), "{estropeado")
        self.assertIsNone(self.aviso())
        shutil.rmtree(self.constante)
        self.assertIsNone(self.aviso())

    def test_solo_se_abre_lo_que_tiene_otra_fecha(self):
        abiertos = []

        def contar(ruta):
            abiertos.append(ruta)
            return huella_fichero(ruta)
        with mock.patch.object(revision, "huella_fichero", contar):
            self.aviso()
            self.assertEqual(abiertos, [])
            a = self.original("A", "la primera")                     # solo cambia la fecha
            os.utime(a, (1, 1))
            self.aviso()
            self.assertEqual(abiertos, [a])
            self.aviso()                                             # la segunda vez ya se sabe
            self.assertEqual(abiertos, [a])

    def test_cerrado_no_vuelve_hasta_que_cambie_algo_mas(self):
        self.original("A", "otra")
        self.original("B", "otra")
        self.aviso()
        self.puente.cerrar_aviso_constante()
        self.assertIsNone(self.aviso())
        self.abrir_puente()                  # tampoco al volver a abrir
        self.assertIsNone(self.aviso())
        self.original("B", "la primera")     # queda menos, no más
        self.assertIsNone(self.aviso())
        self.original("C", "otra")
        self.assertIn("2 ficheros", self.aviso()["texto"])
        self.puente.cerrar_aviso_constante()
        self.original("A", "y otra")         # el mismo fichero, cambiado otra vez
        self.assertIsNotNone(self.aviso())

    def test_actualizar_lo_pone_al_dia(self):
        self.original("A", "otra")
        aviso = self.aviso()
        self.puente.cerrar_aviso_constante()
        # Sin carpetas donde buscar: con el registro basta
        self.assertEqual(self.puente._cfg.raices_busqueda, [])
        self.puente.entrar_carpetas("actualizar", [aviso["carpeta"]])
        self.assertEqual(self.hacer("analizar_actualizar"), 3)
        self.assertEqual([f["fichero"] for f in self.puente.ver_revision(
            "actualizar", "pendientes")["filas"]], ["A.java"])
        self.respuestas = ["aceptar"]
        self.hacer("aplicar", "actualizar")
        self.assertEqual(leer(self.copia("A")), leer(self.ruta("src", "p", "A.java")))
        self.assertIsNone(self.aviso())
        # Vuelve a como era y otra vez a lo de antes: son cambios nuevos, y se avisa
        self.original("A", "la primera")
        self.assertIsNotNone(self.aviso())
        self.hacer("analizar_actualizar")
        self.respuestas = ["aceptar"]
        self.hacer("aplicar", "actualizar")
        self.original("A", "otra")
        self.assertIsNone(self.aviso())      # justo lo que ya se cerró: de la primera a la otra

    def test_se_corta_antes_de_escribir(self):
        dentro, seguir = threading.Event(), threading.Event()

        def lento(_carpeta, _traslado, _sabidas, cancelada):
            dentro.set()
            seguir.wait(10)
            self.assertTrue(cancelada())
            return []
        with mock.patch.object(puente_extraer, "originales_cambiados", lento):
            self.acabada.clear()
            self.puente.revisar_constante("lenta")
            self.assertTrue(dentro.wait(10))
            threading.Timer(0.1, seguir.set).start()
            self.puente._parar_revision()    # espera a que suelte los ficheros
            self.assertTrue(self.acabada.wait(10))
        self.assertEqual(self.ultimo["tipo"], "cancelada")
        # Mientras se escribe no se mira nada, ni se quita el aviso que hubiera
        with self.puente._sin_interrumpir():
            self.assertIsNone(self.hacer("revisar_constante"))

    def test_lo_cerrado_en_la_configuracion(self):
        self.poner_config({"version": 9, "constante_vistos": ["a", 3, None, "b"]})
        cfg = Configuracion()
        self.assertEqual(cfg.constante_vistos, ["a", "b"])
        cfg.ver_constante(["c", "a"])
        self.assertEqual(cfg.constante_vistos, ["c", "a", "b"])
        cfg.ver_constante([str(n) for n in range(MAX_AVISOS_VISTOS)])
        self.assertEqual(len(cfg.constante_vistos), MAX_AVISOS_VISTOS)
        self.poner_config({"version": 8, "constante_vistos": "no"})
        self.assertEqual(Configuracion().constante_vistos, [])


class ConWorkspaces(CasoWorkspaces):

    def aviso(self):
        return self.hacer("revisar_constante")["aviso"]

    def test_se_miran_los_del_activo(self):
        self.extraer(self.main, nombre_carpeta="ConstanteJAVA")
        self.poner(self.feature, "A", "de feature")
        self.cambiar(self.main)
        self.assertIsNone(self.aviso())
        self.cambiar(self.feature)
        self.assertEqual(self.aviso()["texto"], "1 fichero de ConstanteJAVA ha cambiado en proyecto-feature")
        self.puente.cerrar_aviso_constante()
        self.assertIsNone(self.aviso())
        # Ir a otro y volver no es un cambio: sigue cerrado
        self.cambiar(self.main)
        self.poner(self.main, "B", "de main")
        self.assertIn("en proyecto", self.aviso()["texto"])
        self.puente.cerrar_aviso_constante()
        self.cambiar(self.feature)
        self.assertIsNone(self.aviso())
        # Lo que no está en el activo no cuenta
        os.remove(os.path.join(self.feature, SRC, "B.java"))
        self.assertIsNone(self.aviso())

    def test_se_puede_atender_aunque_falte_una_carpeta_de_busqueda(self):
        """Una que solo está en main: con feature activo, el registro ya sabe dónde está todo."""
        self.poner(self.main, "A", "la de siempre")
        self.puente._cfg.raices_busqueda = [os.path.join(self.main, "src"), os.path.join(self.main, "extra")]
        os.makedirs(os.path.join(self.main, "extra"))
        self.extraer(self.main, nombre_carpeta="ConstanteJAVA")
        self.poner(self.feature, "A", "de feature")
        self.cambiar(self.feature)
        constante = self.aviso()["carpeta"]
        self.puente.entrar_carpetas("actualizar", [constante])
        self.dialogos.clear()
        self.assertTrue(self.hacer("analizar_actualizar"))
        self.assertEqual((self.dialogos, self.ver("actualizar")["estados"]["A"]), ([], "cambiado"))
        self.respuestas = ["aceptar"]
        self.hacer("aplicar", "actualizar")
        self.assertIsNone(self.aviso())
        # Con una carpeta sin registro hay que buscar, y ahí sí hace falta
        os.remove(os.path.join(constante, REGISTRO_ORIGENES))
        self.respuestas = ["aceptar"]
        self.assertIsNone(self.hacer("analizar_actualizar"))
        self.assertIn("extra", self.dialogos[-1]["texto"])
