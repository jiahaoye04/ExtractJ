"""Devolver al origen y Actualizar carpeta, por el Puente y sin ventana."""

import json
import os
import shutil
import threading
from unittest import mock

from extractj import aplicar, puente_revision
from extractj.registro import FICHERO_BASE, MARCADOR_GUARDADO, huella_fichero, leer_registro
from tests.comun import CasoPuente, escribir, leer


class CasoRevision(CasoPuente):

    def setUp(self):
        super().setUp()
        self.src = self.ruta("src")
        for nombre in ("A", "B", "C"):
            escribir(self.ruta("src", "p", nombre + ".java"), "package p;\nclass %s {}\n" % nombre)
        self.copia = self.ruta("CopiaJAVA")

    def extraer(self):
        self.respuestas = ["aceptar"]
        self.hacer("extraer", self.formulario((self.src, ".java")))
        self.dialogos.clear()

    def original(self, nombre):
        return self.ruta("src", "p", nombre)

    def vista(self, pestana="todos"):
        return self.puente.ver_revision(self.SECCION, pestana)

    def fila(self, nombre):
        return next(f for f in self.vista()["filas"] if f["fichero"] == nombre)

    def estados(self):
        return {f["fichero"]: f["estado"] for f in self.vista()["filas"]}

    def dif(self, nombre, modo="actual", forzar=False, vista=""):
        return self.hacer("diferencias", self.SECCION, self.fila(nombre)["id"], modo, forzar, vista)


class Devolver(CasoRevision):
    SECCION = "devolver"

    def setUp(self):
        super().setUp()
        self.extraer()

    def analizar(self, *carpetas):
        self.puente.entrar_devolver(list(carpetas) or [self.copia])
        return self.hacer("analizar_devolver")

    def test_propone_la_ultima_extraccion(self):
        ver = self.puente.entrar_devolver([])
        self.assertEqual([c["ruta"] for c in ver["carpetas"]], [self.copia])
        self.assertIn("con registro", ver["carpetas"][0]["nota"])
        # Lo pedido desde un reciente sustituye a lo que hubiera
        otra = self.ruta("otra")
        os.makedirs(otra)
        self.assertEqual([c["ruta"] for c in self.puente.entrar_devolver([otra])["carpetas"]], [otra])
        # y ya no se cambia sola al volver
        self.assertEqual([c["ruta"] for c in self.puente.entrar_devolver([])["carpetas"]], [otra])

    def test_anadir_y_quitar_carpetas(self):
        self.analizar()
        self.assertEqual(len(self.puente.sumar_carpeta("ultima")["carpetas"]), 1)
        self.assertTrue(self.puente.sumar_carpeta("constante")["error"])
        otra = self.ruta("otra")
        self.assertEqual(self.puente.sumar_carpeta("ruta", otra)["carpetas"][1]["mal"], True)
        self.respuestas = ["aceptar"]
        self.assertIsNone(self.hacer("analizar_devolver"))
        self.assertIn(otra, self.dialogos[0]["texto"])
        self.assertEqual(len(self.vista()["filas"]), 3)      # lo que había sigue
        self.puente.quitar_carpeta(self.copia)
        self.assertEqual(self.vista()["filas"], [])

    def test_devolver_y_lo_que_queda_escrito(self):
        antes = leer(self.original("A.java"))
        escribir(os.path.join(self.copia, "A.java"), "package p;\nclass A { int x; }\n")
        self.assertEqual(self.analizar(), 3)
        vista = self.vista()
        self.assertEqual(vista["marcados"], 1)
        self.assertEqual(vista["cuentas"]["pendientes"], 1)
        self.assertEqual(vista["texto"], "3 ficheros  ·  Cambiado: 1  ·  Igual: 2")
        self.assertEqual(vista["filas"][0]["fichero"], "A.java")
        self.assertIsNone(vista["filas"][1]["marcado"])

        self.respuestas = ["aceptar"]
        self.assertTrue(self.hacer("aplicar", "devolver"))
        self.assertEqual(leer(self.original("A.java")), leer(os.path.join(self.copia, "A.java")))
        self.assertEqual(self.estados()["A.java"], "devuelto")
        entrada = self.puente._cfg.historial[0]
        self.assertEqual((entrada["tipo"], entrada["total"]), ("devolucion", 1))
        self.assertEqual(leer(os.path.join(entrada["copia_seguridad"], "A.java")), antes)
        with open(os.path.join(entrada["copia_seguridad"], MARCADOR_GUARDADO), encoding="utf-8") as f:
            self.assertEqual([x["aplicado"] for x in json.load(f)["ficheros"]], [True])
        self.assertEqual(leer_registro(self.copia)[1]["A.java"],
                         huella_fichero(self.original("A.java")))
        self.analizar()
        self.assertEqual(set(self.estados().values()), {"igual"})

    def test_un_conflicto_se_marca_a_mano_y_se_confirma(self):
        for nombre, donde in (("A.java", self.copia), ("B.java", self.copia),
                              ("B.java", self.ruta("src", "p"))):
            escribir(os.path.join(donde, nombre), "de " + donde)
        self.analizar()
        self.assertEqual(self.estados(), {"B.java": "conflicto", "A.java": "cambiado", "C.java": "igual"})
        self.puente.marcar_visibles("devolver", "todos", False)
        self.assertFalse(self.vista()["se_puede"])
        self.assertEqual(self.puente.marcar_visibles("devolver", "todos", True)["marcados"], 1)
        b, c = self.fila("B.java"), self.fila("C.java")
        self.assertEqual(self.puente.marcar("devolver", c["id"], True)["marcados"], 1)
        self.assertEqual(self.puente.marcar("devolver", b["id"], True)["marcados"], 2)
        self.assertEqual(len(self.vista("marcados")["filas"]), 2)

        self.respuestas = ["no"]
        self.assertIsNone(self.hacer("aplicar", "devolver"))
        self.assertIn("B.java", self.dialogos[0]["texto"])
        self.assertNotIn("A.java", self.dialogos[0]["texto"])
        self.assertEqual(leer(self.original("B.java")), b"de " + self.ruta("src", "p").encode())
        self.respuestas = ["si", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(leer(self.original("B.java")), b"de " + self.copia.encode())

    def test_en_otra_rama_se_pregunta_y_por_defecto_es_no(self):
        escribir(self.ruta("src", ".git", "HEAD"), "ref: refs/heads/main\n")
        shutil.rmtree(self.copia)
        self.extraer()
        escribir(os.path.join(self.copia, "A.java"), "nuevo")
        self.analizar()
        self.assertEqual(self.vista()["franja"], "")
        escribir(self.ruta("src", ".git", "HEAD"), "ref: refs/heads/otra\n")
        self.respuestas = [None]
        self.assertIsNone(self.hacer("aplicar", "devolver"))
        self.assertEqual(self.dialogos[0]["defecto"], "no")
        self.assertIn("otra", self.dialogos[0]["texto"])
        self.assertNotEqual(leer(self.original("A.java")), b"nuevo")
        self.assertIn("otra", self.vista()["franja"])
        self.assertIn("otra", self.fila("A.java")["rama"])

    def test_lo_que_cambia_tras_el_analisis_no_se_toca(self):
        for nombre in ("A.java", "B.java"):
            escribir(os.path.join(self.copia, nombre), "copia")
        self.analizar()
        escribir(self.original("A.java"), "tocado mientras")
        self.respuestas = ["aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(leer(self.original("A.java")), b"tocado mientras")
        self.assertEqual(leer(self.original("B.java")), b"copia")
        self.assertIn("A.java", self.dialogos[0]["texto"])
        self.assertEqual(self.dialogos[0]["tono"], "aviso")
        self.respuestas = ["aceptar"]
        self.assertIsNone(self.hacer("aplicar", "devolver"))

    def test_sin_copia_de_seguridad_no_se_devuelve(self):
        escribir(os.path.join(self.copia, "A.java"), "copia")
        self.analizar()
        antes = leer(self.original("A.java"))
        self.respuestas = ["aceptar"]
        with mock.patch.object(aplicar, "carpeta_nueva", side_effect=OSError("sin sitio")):
            self.assertIsNone(self.hacer("aplicar", "devolver"))
        self.assertIn("sin sitio", self.dialogos[0]["texto"])
        self.assertEqual(leer(self.original("A.java")), antes)

    def test_si_no_se_puede_escribir_ninguno_no_queda_rastro(self):
        escribir(os.path.join(self.copia, "A.java"), "copia")
        self.analizar()
        os.chmod(self.original("A.java"), 0o444)
        self.addCleanup(os.chmod, self.original("A.java"), 0o666)
        self.respuestas = ["aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(self.estados()["A.java"], "cambiado")
        self.assertNotEqual(self.puente._cfg.historial[0].get("tipo"), "devolucion")
        self.assertEqual(os.listdir(os.path.join(self.puente._cfg.almacen(), "_devoluciones")), [])

    def test_original_perdido_y_elegido_a_mano(self):
        escribir(os.path.join(self.copia, "Nuevo.java"), "x")
        os.rename(self.original("A.java"), self.ruta("src", "Movido.java"))
        self.analizar()
        self.assertEqual(self.estados()["A.java"], "no_encontrado")
        self.assertIn("ya no existe", self.dif("A.java")["mensaje"])
        self.respuestas = ["aceptar"]
        self.assertFalse(self.hacer("elegir_original", "devolver", self.fila("Nuevo.java")["id"]))
        quien = self.fila("A.java")["id"]
        self.ventana.elegida = os.path.join(self.copia, "A.java")
        self.respuestas = ["aceptar"]
        self.assertFalse(self.hacer("elegir_original", "devolver", quien))
        self.ventana.elegida = self.ruta("src", "Movido.java")
        self.assertTrue(self.hacer("elegir_original", "devolver", quien))
        self.assertEqual(self.ventana.inicial, self.ruta("src", "p"))
        fila = self.fila("A.java")
        self.assertEqual((fila["estado"], fila["original"]), ("igual", self.ventana.elegida))

    def test_sin_registro_ni_donde_buscar_avisa_y_analiza(self):
        suelta = self.ruta("suelta")
        escribir(os.path.join(suelta, "A.java"), "package p;\n")
        self.respuestas = ["aceptar"]
        self.assertEqual(self.analizar(suelta), 1)
        self.assertEqual(self.estados(), {"A.java": "no_encontrado"})

    # -- diferencias -------------------------------------------------------------
    def test_diferencias(self):
        escribir(os.path.join(self.copia, "A.java"), "package p;\nclass A { int 😀x; }\nfin\n")
        self.analizar()
        r = self.dif("A.java")
        self.assertEqual(r["resumen"], "+2 −1 · 1 bloque")
        self.assertEqual(r["renglones"][0], [1, 1, "package p;"])
        self.assertEqual(r["bloques"], [1])
        self.assertEqual(r["titulos"], ["Original", "Copia"])
        self.assertIsNone(r["modos"])
        izq, der, tipo, _, trozos = r["renglones"][1][2:]
        self.assertEqual(tipo, "cambiada")
        # Los trozos cuentan como JavaScript: el emoji son dos
        marcado = "".join(der.encode("utf-16-le")[2 * a:2 * b].decode("utf-16-le") for a, b in trozos)
        self.assertEqual(marcado.strip(), "int 😀x;")
        self.assertTrue(self.dif("A.java", vista=r["clave"])["igual"])
        self.puente.guardar_interfaz({"ignorar_espacios": False})
        self.assertNotIn("igual", self.dif("A.java", vista=r["clave"]))

    def test_las_tres_comparaciones_de_un_conflicto(self):
        escribir(os.path.join(self.copia, "A.java"), "package p;\nclass A {}\nmia\n")
        escribir(self.original("A.java"), "suya\npackage p;\nclass A {}\n")
        self.analizar()
        self.assertEqual(self.dif("A.java")["modos"], {"base": True})
        tuyo, original = self.dif("A.java", "tuyo"), self.dif("A.java", "original")
        self.assertEqual(tuyo["titulos"], ["Como se extrajo", "Tu copia"])
        self.assertEqual((tuyo["resumen"], original["resumen"]), ("+1 −0 · 1 bloque",) * 2)
        self.assertEqual((tuyo["bloques"], original["bloques"]), ([2], [0]))
        os.remove(os.path.join(self.copia, FICHERO_BASE))
        sin = self.dif("A.java", "tuyo")
        self.assertEqual((sin["modos"], sin["modo"]), ({"base": False}, "actual"))

    def test_binarios_y_grandes(self):
        escribir(os.path.join(self.copia, "A.java"), b"\0\1")
        escribir(os.path.join(self.copia, "B.java"), "x\n" * (1024 * 1024 + 10))
        self.analizar()
        self.assertFalse(self.dif("A.java")["forzar"])
        self.assertTrue(self.dif("B.java")["forzar"])
        self.assertIn("renglones", self.dif("B.java", forzar=True))

    # -- análisis abandonados -----------------------------------------------------
    def test_un_analisis_cancelado_no_cambia_la_tabla(self):
        parado, seguir = threading.Event(), threading.Event()

        def lento(*_):
            parado.set()
            seguir.wait(10)
            return [{"nombre": "viejo"}]
        self.puente.entrar_devolver([self.copia])
        with mock.patch.object(puente_revision, "analizar_devolucion", lento):
            self.acabada.clear()
            self.puente.analizar_devolver("lenta")
            self.assertTrue(parado.wait(10))
            self.puente.cancelar("lenta")
            seguir.set()
            self.assertTrue(self.acabada.wait(10))
        self.assertEqual(self.ultimo["tipo"], "cancelada")
        self.assertEqual(self.vista()["filas"], [])
        self.assertEqual(self.hacer("analizar_devolver"), 3)


class Actualizar(CasoRevision):
    SECCION = "actualizar"

    def setUp(self):
        super().setUp()
        self.carpeta = self.ruta("Constante")
        for nombre in ("A", "B"):
            escribir(os.path.join(self.carpeta, nombre + ".java"), "package p;\nvieja\n")
        shutil.copy2(self.original("C.java"), self.carpeta)

    def analizar(self, *raices):
        for raiz in raices or (self.src,):
            self.hacer("cambiar_ajuste", "raiz_nueva", raiz)
        return self.hacer("analizar_actualizar", self.tmp, "Constante")

    def test_lo_que_hace_falta(self):
        self.assertEqual(self.puente.ver_actualizar(self.tmp, "")["carpeta"], "")
        self.assertIn("No existe", self.puente.ver_actualizar(self.tmp, "nada")["aviso"])
        self.respuestas = ["aceptar"]
        self.assertIsNone(self.hacer("analizar_actualizar", self.tmp, "Constante"))
        self.assertIn("Ajustes", self.dialogos[0]["texto"])
        self.hacer("cambiar_ajuste", "raiz_nueva", self.src)
        self.assertTrue(self.puente.ver_actualizar(self.tmp, "Constante")["raices"][0]["existe"])
        self.respuestas = ["aceptar"]
        self.assertIsNone(self.hacer("analizar_actualizar", self.tmp, "nada"))

    def test_la_constante_sigue_al_destino(self):
        self.puente._cfg.destino = self.tmp
        self.assertEqual(self.puente.recordar_constante(self.tmp, "X")["constante_base"], "")
        ajustes = self.puente.recordar_constante(self.src, "")
        self.assertEqual((ajustes["constante_base"], ajustes["constante_nombre"]),
                         (self.src, "ConstanteJAVA"))

    def test_actualizar_y_lo_que_queda_escrito(self):
        self.assertEqual(self.analizar(), 3)
        vista = self.vista()
        self.assertEqual(self.estados(), {"A.java": "cambiado", "B.java": "cambiado", "C.java": "igual"})
        self.assertEqual(vista["filas"][0]["via"], "Package")
        r = self.dif("A.java")
        self.assertTrue(r["entra_izquierda"])
        self.puente.marcar("actualizar", self.fila("B.java")["id"], False)
        self.respuestas = ["aceptar"]
        # Los campos pueden haber cambiado: se escribe en la carpeta que se analizó
        self.puente.recordar_constante(self.src, "otra")
        self.assertTrue(self.hacer("aplicar", "actualizar")["grupos"]["recientes"])
        self.assertEqual(leer(os.path.join(self.carpeta, "A.java")), leer(self.original("A.java")))
        self.assertIn(b"vieja", leer(os.path.join(self.carpeta, "B.java")))
        self.assertEqual(self.estados()["A.java"], "actualizado")
        origenes, huellas = leer_registro(self.carpeta)
        self.assertEqual(set(origenes), {"A.java", "B.java", "C.java"})
        self.assertEqual(set(huellas), {"A.java", "C.java"})
        reciente = self.puente._cfg.recientes[0]
        self.assertEqual(reciente["tipo"], "actualizacion")
        self.assertIn(b"vieja", leer(os.path.join(reciente["guardado"]["carpeta"], "A.java")))
        self.assertEqual(self.puente._cfg.historial[0]["total"], 1)

    def test_varios_candidatos_y_sin_marcar_se_recuerda_lo_elegido(self):
        otra = self.ruta("otra")
        shutil.copytree(self.src, otra)
        self.analizar(self.src, otra)
        self.assertEqual(self.estados()["A.java"], "varios")
        elegido = os.path.join(otra, "p", "A.java")
        self.respuestas = [elegido]
        self.assertTrue(self.hacer("elegir_original", "actualizar", self.fila("A.java")["id"]))
        self.assertEqual(len(self.dialogos[0]["opciones"]), 2)
        self.assertEqual(self.fila("A.java")["via"], "Package")
        self.puente.marcar_visibles("actualizar", "todos", False)
        self.assertTrue(self.vista()["se_puede"])
        self.respuestas = ["aceptar"]
        self.hacer("aplicar", "actualizar")
        self.assertIn(b"vieja", leer(os.path.join(self.carpeta, "A.java")))
        self.assertEqual(leer_registro(self.carpeta)[0], {"A.java": elegido})

    def test_si_no_se_guardan_las_viejas_se_pregunta(self):
        self.analizar()
        self.respuestas = ["no"]
        with mock.patch.object(aplicar, "carpeta_nueva", side_effect=OSError("sin sitio")):
            self.assertIsNone(self.hacer("aplicar", "actualizar"))
        self.assertEqual(self.dialogos[0]["defecto"], "no")
        self.assertIn(b"vieja", leer(os.path.join(self.carpeta, "A.java")))

    def test_orden_guardado(self):
        self.analizar()
        self.puente.guardar_interfaz({"orden": {"actualizar": {"columna": "fichero", "inverso": True}}})
        self.assertEqual([f["fichero"] for f in self.vista()["filas"]], ["C.java", "B.java", "A.java"])
        self.assertEqual(self.leer_config()["interfaz"]["orden"]["actualizar"]["inverso"], True)
