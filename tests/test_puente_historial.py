"""Historial, deshacer y Ver ficheros, por el Puente y sin ventana."""

import csv
import os
import shutil
from unittest import mock

from extractj import aplicar, historial
from extractj.registro import leer_registro
from extractj.revision import SUBCARPETA_ANTES_DESHACER
from tests.comun import CasoPuente, escribir, leer

ENTRADAS = [
    {"fecha": "05/12/2026", "hora": "10:00:00", "tipo": "devolucion", "extension": "devolucion",
     "total": 2, "origen": "C:\\copias\\A", "origenes": ["C:\\copias\\A"], "destino": "C:\\r\\src",
     "originales": ["C:\\r\\src\\p\\Uno.java", "C:\\r\\src\\q\\Dos.java"], "copia_seguridad": "C:\\no"},
    {"fecha": "04/12/2026", "hora": "09:00:00", "extension": "actualizacion", "total": 3,
     "origen": "C:\\Constante", "origenes": ["C:\\Constante"], "destino": "C:\\Constante"},
    {"fecha": "01/12/2026", "hora": "08:00:00", "extension": ".java", "total": 40,
     "origen": "C:\\r\\src", "origenes": ["C:\\r\\src", "C:\\r\\módulo"],
     "destino": "C:\\copias\\A", "ramas": ["feature/pagos"]},
    {"fecha": "20/11/2026", "hora": "08:00:00", "extension": "", "total": 1,
     "origen": "D:\\viejo", "destino": "D:\\copia"},      # como las de las primeras versiones
]


class Historial(CasoPuente):

    def setUp(self):
        super().setUp()
        self.puente._cfg.historial = [dict(e) for e in ENTRADAS]

    def ver(self, **filtro):
        return self.puente.ver_historial(filtro)

    def horas(self, **filtro):
        return [(f["fecha"][:5], f["tipo"]) for f in self.ver(**filtro)["filas"]]

    def test_lo_que_se_ve(self):
        r = self.ver()
        self.assertEqual([f["tipo"] for f in r["filas"]],
                         ["Devolución", "Actualización", ".java", "Todos los tipos"])
        self.assertEqual(r["cuenta"], "4 entradas")
        self.assertEqual((r["filas"][2]["desde"], r["filas"][2]["mas"], r["filas"][2]["rama"]),
                         ("C:\\r\\src", 1, "feature/pagos"))
        self.assertEqual(r["filas"][3]["desde"], "D:\\viejo")
        self.assertEqual([f["deshacer"] for f in r["filas"]], [True, False, False, False])

    def test_filtros(self):
        self.assertEqual(self.horas(tipo="devolucion"), [("05/12", "Devolución")])
        self.assertEqual(self.horas(tipo="extraccion"), [("01/12", ".java"), ("20/11", "Todos los tipos")])
        self.assertEqual(self.horas(desde="1/12/2026", hasta="04-12-2026"),
                         [("04/12", "Actualización"), ("01/12", ".java")])
        for texto, cuantas in (("PAGOS", 1), ("dos.java", 1), ("constante", 1), ("modulo", 1),
                               ("devolucion", 1), ("devolución", 1), ("nada de esto", 0)):
            self.assertEqual(len(self.horas(texto=texto)), cuantas, texto)
        self.assertEqual(self.ver(texto="pagos")["cuenta"], "1 de 4 entradas")

    def test_una_fecha_mal_escrita_no_filtra_y_lo_dice(self):
        r = self.ver(desde="31/02/2026", tipo="devolucion")
        self.assertEqual(len(r["filas"]), 1)
        self.assertIn("31/02/2026", r["aviso"])

    def test_cada_entrada_conserva_su_numero(self):
        antes = [f["id"] for f in self.ver()["filas"]]
        self.puente._cfg.anadir_historial(1, [{"ruta": "C:\\x", "extensiones": []}], "C:\\y")
        self.assertEqual([f["id"] for f in self.ver()["filas"]][1:], antes)
        self.assertEqual([f["id"] for f in self.ver(tipo="actualizacion")["filas"]], [antes[1]])

    def test_rutas_del_menu(self):
        menus = [self.puente.menu_historial(f["id"]) for f in self.ver()["filas"]]
        self.assertEqual([(m["copia"], m["original"]) for m in menus], [
            ("C:\\copias\\A", "C:\\r\\src"), ("C:\\Constante", ""),
            ("C:\\copias\\A", "C:\\r\\src"), ("D:\\copia", "D:\\viejo")])
        uno = {"tipo": "deshacer", "origen": "C:\\a", "originales": ["C:\\r\\Uno.java"]}
        self.assertEqual(historial.rutas_entrada(uno), ("C:\\a", "C:\\r\\Uno.java"))
        uno["originales"].append("D:\\Dos.java")
        self.assertEqual(historial.rutas_entrada(uno), ("C:\\a", ""))
        self.assertFalse(self.puente.menu_historial(999)["sustituidos"])

    def test_exportar_lo_que_se_ve(self):
        self.ver(texto="modulo")
        self.ventana.elegida = self.ruta("h.csv")
        self.respuestas = ["aceptar"]
        self.hacer("exportar_historial")
        self.assertRegex(self.ventana.propuesto, r"^historial_extractj_\d{4}-\d\d-\d\d\.csv$")
        self.assertTrue(leer(self.ruta("h.csv")).startswith(b"\xef\xbb\xbf"))
        with open(self.ruta("h.csv"), encoding="utf-8-sig", newline="") as f:
            filas = list(csv.reader(f, delimiter=";"))
        self.assertEqual(filas, [
            ["Fecha", "Hora", "Tipo", "Ficheros", "Origen", "Destino", "Originales", "Rama"],
            ["01/12/2026", "08:00:00", ".java", "40", "C:\\r\\src | C:\\r\\módulo", "C:\\copias\\A",
             "", "feature/pagos"]])

    def test_exportar_sin_filas_sin_elegir_o_sin_poder(self):
        self.ver(texto="nada de esto")
        self.respuestas = ["aceptar"]
        self.hacer("exportar_historial")
        self.assertEqual(self.dialogos[-1]["titulo"], "No hay nada que exportar")
        self.ver()
        self.hacer("exportar_historial")     # cerrado el diálogo de Windows: sin más avisos
        self.ventana.elegida = self.ruta("no", "existe", "h.csv")
        self.respuestas = ["aceptar"]
        self.hacer("exportar_historial")
        self.assertEqual(self.dialogos[-1]["tono"], "error")

    def test_vaciar(self):
        self.respuestas = ["no"]
        self.hacer("vaciar_historial")
        self.assertEqual(len(self.puente._cfg.historial), 4)
        self.assertEqual(self.dialogos[-1]["defecto"], "no")
        self.respuestas = ["si"]
        self.hacer("vaciar_historial")
        self.assertEqual(self.leer_config()["historial"], [])
        r = self.ver()
        self.assertEqual((r["filas"], r["hay"], r["cuenta"]), ([], False, ""))


class Deshacer(CasoPuente):

    def setUp(self):
        super().setUp()
        for n in "AB":
            escribir(self.original(n), "class %s {}\n" % n)
        self.copia = self.ruta("CopiaJAVA")
        self.respuestas = ["aceptar"]
        self.hacer("extraer", self.formulario((self.ruta("src"), ".java")))
        for n in "AB":
            escribir(os.path.join(self.copia, n + ".java"), "class %s { int x; }\n" % n)
        self.puente.entrar_carpetas("devolver", [self.copia])
        self.hacer("analizar_devolver")
        self.respuestas = ["aceptar"]
        self.hacer("aplicar", "devolver")
        self.dialogos.clear()

    def original(self, n):
        return self.ruta("src", "p", n + ".java")

    def deshacer(self, *respuestas):
        fila = next(f for f in self.puente.ver_historial({})["filas"]
                    if f["tipo"].startswith("Devolución"))
        self.respuestas = list(respuestas)
        return self.hacer("deshacer", fila["id"])

    def estados(self):
        return [(f["fichero"], f["estado"], f["marcado"])
                for f in self.puente.ver_revision("devolver", "todos")["filas"]]

    def test_ida_y_vuelta(self):
        self.assertIn(b"int x", leer(self.original("A")))
        self.assertEqual({e for _, e, _ in self.estados()}, {"devuelto"})
        self.assertTrue(self.deshacer("si", "aceptar"))
        self.assertIn("2 originales", self.dialogos[0]["texto"])
        self.assertEqual(leer(self.original("A")), b"class A {}\n")
        tipos = [f["tipo"] for f in self.puente.ver_historial({})["filas"]]
        self.assertEqual(tipos, ["Deshacer devolución", "Devolución (deshecha)", ".java"])
        self.assertEqual(self.leer_config()["historial"][1]["deshecha"][:2].isdigit(), True)
        # Lo restaurado vuelve a estar pendiente, aquí y al analizar otra vez
        esperado = [("A.java", "cambiado", True), ("B.java", "cambiado", True)]
        self.assertEqual(sorted(self.estados()), esperado)
        self.hacer("analizar_devolver")
        self.assertEqual(sorted(self.estados()), esperado)
        self.assertFalse(self.deshacer())    # dos veces no

    def test_cancelar_no_toca_nada(self):
        self.assertFalse(self.deshacer("no"))
        self.assertIn(b"int x", leer(self.original("A")))
        self.assertEqual(len(self.puente._cfg.historial), 2)

    def test_tocados_despues(self):
        escribir(self.original("A"), "otra cosa")
        self.assertFalse(self.deshacer(None))
        self.assertEqual(self.dialogos[0]["defecto"], "seguros")
        self.assertIn("A.java", self.dialogos[0]["texto"])
        self.assertTrue(self.deshacer("seguros", "aceptar"))
        self.assertEqual(leer(self.original("A")), b"otra cosa")
        self.assertEqual(leer(self.original("B")), b"class B {}\n")

    def test_restaurar_tambien_los_tocados_guarda_lo_que_habia(self):
        escribir(self.original("A"), "otra cosa")
        escribir(self.original("B"), "y otra")
        self.assertTrue(self.deshacer("todos", "aceptar"))
        self.assertEqual(self.dialogos[0]["defecto"], "cancelar")
        self.assertEqual(leer(self.original("A")), b"class A {}\n")
        copia = self.puente._cfg.historial[1]["copia_seguridad"]
        self.assertEqual(leer(os.path.join(copia, SUBCARPETA_ANTES_DESHACER, "A.java")), b"otra cosa")

    def test_un_original_borrado_se_vuelve_a_crear(self):
        shutil.rmtree(self.ruta("src", "p"))
        self.assertTrue(self.deshacer("si", "aceptar"))
        self.assertEqual(leer(self.original("B")), b"class B {}\n")

    def test_sin_copia_de_seguridad(self):
        shutil.rmtree(self.puente._cfg.historial[0]["copia_seguridad"])
        self.assertFalse(self.deshacer("aceptar"))
        self.assertIn("ya no existe", self.dialogos[0]["texto"])
        self.assertNotIn("deshecha", self.puente._cfg.historial[0])

    def test_si_falla_uno_se_dice_y_los_demas_se_restauran(self):
        copiar = shutil.copy2

        def falla(origen, destino):
            if destino == self.original("A"):
                raise PermissionError("en uso")
            return copiar(origen, destino)
        with mock.patch.object(aplicar.shutil, "copy2", falla):
            self.assertTrue(self.deshacer("si", "aceptar"))
        self.assertEqual(self.dialogos[-1]["tono"], "aviso")
        self.assertIn("A.java: en uso", self.dialogos[-1]["texto"])
        self.assertEqual(leer(self.original("B")), b"class B {}\n")
        self.assertEqual(sorted(self.estados())[0][1], "devuelto")
        origenes, _ = leer_registro(self.copia)
        self.assertEqual(len(origenes), 2)


class VerFicheros(CasoPuente):

    def setUp(self):
        super().setUp()
        escribir(self.ruta("src", "p", "b.java"), "x" * 2048)
        escribir(self.ruta("src", "A.java"), "a")

    def extraer(self, *respuestas, **cambios):
        self.respuestas = [*respuestas, "aceptar"]
        self.hacer("extraer", self.formulario((self.ruta("src"), ".java"), **cambios))

    def reciente(self):
        return self.puente._grupos()["recientes"][0]

    def test_los_de_un_reciente(self):
        self.extraer()
        r = self.puente.ver_ficheros("reciente", self.reciente()["id"])
        self.assertRegex(r["titulo"], r"^Extracción del \d\d/")
        self.assertEqual(r["resumen"], "2 ficheros  ·  .java  ·  1 carpeta de origen")
        self.assertEqual([(f["fichero"], f["desde"], f["tamano"]) for f in r["filas"]], [
            ("A.java", self.ruta("src"), "1 B"), ("b.java", self.ruta("src", "p"), "2.0 KB")])
        for fila in r["filas"]:
            self.assertEqual(self.puente.existen([fila["copia"], fila["original"]]), [True, True])

    def test_si_la_copia_ya_no_esta_se_olvida(self):
        self.extraer()
        shutil.rmtree(self.puente._cfg.recientes[0]["guardado"]["carpeta"])
        r = self.puente.ver_ficheros("reciente", self.reciente()["id"])
        self.assertIn("ya no está", r["error"])
        self.assertNotIn("guardado", r["grupos"]["recientes"][0])
        self.assertIn("error", self.puente.ver_ficheros("reciente", "nadie"))

    def test_las_versiones_sustituidas_al_extraer_encima(self):
        escribir(self.ruta("Mia", "A.java"), "la de antes")
        self.extraer(["sustituir"], nombre_carpeta="Mia")
        fila = self.puente.ver_historial({})["filas"][0]
        self.assertTrue(self.puente.menu_historial(fila["id"])["sustituidos"])
        r = self.puente.ver_ficheros("historial", fila["id"])
        self.assertRegex(r["titulo"], r"^Versiones anteriores · extracción del ")
        self.assertEqual(r["resumen"], "1 fichero sustituido en " + self.ruta("Mia"))
        self.assertEqual(leer(r["filas"][0]["copia"]), b"la de antes")
