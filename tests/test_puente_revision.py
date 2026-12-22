"""Devolver al origen y Actualizar carpeta, por el Puente y sin ventana."""

import json
import os
import shutil
import threading
from unittest import mock

from extractj import aplicar, puente_revision
from extractj.registro import FICHERO_BASE, MARCADOR_GUARDADO, huella_fichero, leer_registro
from extractj.revision import cambios_sin_devolver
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
        self.puente.entrar_carpetas("devolver", list(carpetas) or [self.copia])
        return self.hacer("analizar_devolver")

    def activas(self, ver):
        return [c["ruta"] for c in ver["carpetas"] if c["activa"]]

    def test_propone_la_ultima_extraccion(self):
        ver = self.puente.entrar_carpetas("devolver", [])
        self.assertEqual([c["ruta"] for c in ver["carpetas"]], [self.copia])
        self.assertIn("con registro", ver["carpetas"][0]["nota"])
        # Lo pedido desde un reciente queda como la única marcada; las demás siguen
        otra = self.ruta("otra")
        os.makedirs(otra)
        ver = self.puente.entrar_carpetas("devolver", [otra])
        self.assertEqual([c["ruta"] for c in ver["carpetas"]], [self.copia, otra])
        self.assertEqual(self.activas(ver), [otra])
        # y al volver, la lista sigue como estaba
        self.assertEqual(self.activas(self.puente.entrar_carpetas("devolver", [])), [otra])

    def test_la_lista_se_guarda_con_sus_casillas(self):
        otra = self.ruta("otra")
        os.makedirs(otra)
        self.puente.entrar_carpetas("devolver", [])
        self.puente.sumar_carpeta("devolver", "ruta", otra)
        self.puente.activar_carpeta("devolver", self.copia, False)
        self.abrir_puente()
        ver = self.puente.entrar_carpetas("devolver", [])
        self.assertEqual([(c["ruta"], c["activa"]) for c in ver["carpetas"]],
                         [(self.copia, False), (otra, True)])
        self.assertEqual(self.leer_config()["carpetas_devolver"][0], {"ruta": self.copia, "activa": False})

    def test_una_carpeta_desmarcada_no_se_analiza_y_sus_filas_se_van(self):
        otra = self.ruta("otra")
        escribir(os.path.join(otra, "Z.java"), "package p;\nclass Z {}\n")
        self.puente.entrar_carpetas("devolver", [self.copia, otra])
        self.respuestas = ["aceptar"]                # no tiene registro: se busca y no hay raíces
        self.assertEqual(self.hacer("analizar_devolver"), 4)
        self.puente.activar_carpeta("devolver", otra, False)
        self.assertEqual(sorted(self.estados()), ["A.java", "B.java", "C.java"])
        self.assertEqual(self.hacer("analizar_devolver"), 3)
        self.puente.activar_carpeta("devolver", self.copia, False)
        self.respuestas = ["aceptar"]
        self.assertIsNone(self.hacer("analizar_devolver"))
        self.assertIn("Marca al menos", self.dialogos[-1]["texto"])

    def test_anadir_y_quitar_carpetas(self):
        self.analizar()
        self.assertEqual(len(self.puente.sumar_carpeta("devolver", "ultima")["carpetas"]), 1)
        self.assertTrue(self.puente.sumar_carpeta("devolver", "constante")["error"])
        otra = self.ruta("otra")
        self.assertEqual(self.puente.sumar_carpeta("devolver", "ruta", otra)["carpetas"][1]["mal"], True)
        self.respuestas = ["aceptar"]
        self.assertIsNone(self.hacer("analizar_devolver"))
        self.assertIn(otra, self.dialogos[0]["texto"])
        self.assertEqual(len(self.vista()["filas"]), 3)      # lo que había sigue
        self.puente.quitar_carpeta("devolver", self.copia)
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
        os.rename(self.original("A.java"), self.ruta("src", "Movido.java"))
        self.analizar()
        # Se sabe dónde estaba: se puede volver a crear allí, o elegir dónde está ahora
        fila = self.fila("A.java")
        self.assertEqual((fila["estado"], fila["elige"]), ("crear", "fichero"))
        self.assertIn(self.original("A.java"), fila["texto_origen"])
        self.assertIn("No existe en el origen", self.dif("A.java")["mensaje"])
        quien = fila["id"]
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

    def devolver(self, *respuestas):
        self.respuestas = [*respuestas, "aceptar"]
        self.eventos.clear()
        self.hacer("aplicar", "devolver")
        return next(e["devueltas"] for e in self.eventos if e.get("hecho"))

    def test_lo_devuelto_se_compara_con_como_era_el_original(self):
        lineas = ["linea %d" % n for n in range(30)]
        escribir(self.original("A.java"), "\r\n".join(lineas).encode())
        shutil.rmtree(self.copia)
        self.extraer()
        lineas[15] = "otra cosa"
        escribir(os.path.join(self.copia, "A.java"), "\n".join(lineas))     # y con otros saltos
        self.analizar()
        self.assertEqual(self.dif("A.java")["pliegues"], [])
        quien = self.fila("A.java")["id"]
        self.assertEqual(self.devolver(), [quien])
        self.assertEqual([f["id"] for f in self.vista("hechos")["filas"]], [quien])

        r = self.dif("A.java")
        self.assertEqual((r["titulos"], r["resumen"]), (["Antes", "Ahora"], "+1 −1 · 1 bloque"))
        self.assertEqual(r["renglones"][15][2:5], ["linea 15", "otra cosa", "cambiada"])
        self.assertEqual(r["pliegues"], [])
        compacto = self.hacer("diferencias", "devolver", quien, "actual", False, r["clave"], True)
        self.assertEqual(compacto["pliegues"], [(0, 12), (19, 30)])
        # Lo que se vea es lo que hay ahora en el original
        escribir(self.original("A.java"), "\r\n".join(lineas + ["y esto"]).encode())
        self.assertEqual(self.dif("A.java")["resumen"], "+2 −1 · 2 bloques")
        # Sin la copia de seguridad se dice, y no se enseña un diff vacío
        shutil.rmtree(self.puente._cfg.historial[0]["copia_seguridad"])
        r = self.dif("A.java")
        self.assertIn("copia de seguridad", r["mensaje"])
        self.assertNotIn("renglones", r)

    def test_lo_creado_al_devolver_se_ve_entero_como_nuevo(self):
        for nombre, texto in (("A", "package p;\nclass A {}\n"), ("B", "")):
            escribir(os.path.join(self.copia, nombre + ".java"), texto)
            os.remove(self.original(nombre + ".java"))
        self.analizar()
        for nombre in ("A.java", "B.java"):
            self.puente.marcar("devolver", self.fila(nombre)["id"], True)
        self.assertEqual(len(self.devolver("crear")), 2)
        r = self.dif("A.java")
        self.assertEqual((r["titulos"][0], r["resumen"]), ("Antes (no existía)", "+2 −0 · 1 bloque"))
        self.assertEqual({x[4] for x in r["renglones"]}, {"anadida"})
        self.assertIn("sin contenido", self.dif("B.java")["resumen"])

    def test_deshecho_vuelve_a_compararse_con_la_copia(self):
        escribir(os.path.join(self.copia, "A.java"), "package p;\nmia\n")
        self.analizar()
        self.devolver()
        quien = self.puente.ver_historial({})["filas"][0]["id"]
        self.respuestas = ["si", "aceptar"]
        self.assertTrue(self.hacer("deshacer", quien))
        self.assertEqual(self.vista("hechos")["filas"], [])
        self.assertEqual(self.dif("A.java")["titulos"], ["Original", "Copia"])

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
        self.puente.entrar_carpetas("devolver", [self.copia])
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
        self.puente.entrar_carpetas("actualizar", [self.carpeta])
        return self.hacer("analizar_actualizar")

    def test_lo_que_hace_falta(self):
        # Sin donde buscar no se puede, aunque haya carpeta
        self.puente.entrar_carpetas("actualizar", [self.carpeta])
        self.respuestas = ["aceptar"]
        self.assertIsNone(self.hacer("analizar_actualizar"))
        self.assertIn("Ajustes", self.dialogos[0]["texto"])
        self.hacer("cambiar_ajuste", "raiz_nueva", self.src)
        self.assertTrue(self.puente.entrar_carpetas("actualizar", [])["raices"][0]["existe"])
        # Una carpeta marcada que no existe
        ver = self.puente.sumar_carpeta("actualizar", "ruta", self.ruta("nada"))
        self.assertTrue(ver["carpetas"][-1]["mal"])
        self.respuestas = ["aceptar"]
        self.assertIsNone(self.hacer("analizar_actualizar"))
        self.assertIn("nada", self.dialogos[-1]["texto"])

    def test_empieza_con_la_constante(self):
        self.puente._cfg.destino = self.tmp
        self.puente._cfg.constante_nombre = "Constante"
        ver = self.puente.entrar_carpetas("actualizar", [])
        self.assertEqual([(c["ruta"], c["activa"]) for c in ver["carpetas"]], [(self.carpeta, True)])
        self.assertEqual(self.leer_config()["carpetas_actualizar"], [{"ruta": self.carpeta, "activa": True}])

    def test_varias_carpetas_a_la_vez(self):
        otra = self.ruta("OtraConstante")
        escribir(os.path.join(otra, "A.java"), "package p;\nde la otra\n")
        self.hacer("cambiar_ajuste", "raiz_nueva", self.src)
        self.puente.entrar_carpetas("actualizar", [self.carpeta])
        self.puente.sumar_carpeta("actualizar", "ruta", otra)
        self.assertEqual(self.hacer("analizar_actualizar"), 4)
        self.assertEqual({(f["fichero"], f["carpeta"]) for f in self.vista("pendientes")["filas"]},
                         {("A.java", "Constante"), ("B.java", "Constante"), ("A.java", "OtraConstante")})
        self.respuestas = ["aceptar"]
        self.hacer("aplicar", "actualizar")
        for carpeta in (self.carpeta, otra):
            self.assertEqual(leer(os.path.join(carpeta, "A.java")), leer(self.original("A.java")))
            self.assertIn("A.java", leer_registro(carpeta)[0])
        self.assertEqual([e["origen"] for e in self.puente._cfg.historial[:2]], [otra, self.carpeta])
        # Desmarcada, se queda en la lista y no se analiza
        self.puente.activar_carpeta("actualizar", otra, False)
        self.assertEqual(len(self.vista()["filas"]), 3)
        self.assertEqual(self.hacer("analizar_actualizar"), 3)

    def actualizar(self, *respuestas):
        self.respuestas = [*respuestas, "aceptar"]
        return self.hacer("aplicar", "actualizar")

    def test_lo_editado_despues_de_analizar_no_se_da_por_igual(self):
        self.analizar()
        mia = escribir(os.path.join(self.carpeta, "C.java"), "package p;\nmio\n")
        self.actualizar()                    # C.java salía «Igual»: no se toca ni se apunta
        self.assertEqual(leer(mia), b"package p;\nmio\n")
        self.assertEqual(set(leer_registro(self.carpeta)[1]), {"A.java", "B.java"})
        self.analizar()
        self.actualizar()                    # ahora, con referencia, y editada otra vez tras analizar
        self.analizar()
        escribir(mia, "package p;\notra vez\n")
        self.actualizar()
        self.assertEqual(cambios_sin_devolver(self.carpeta), (1, 0))
        self.puente.entrar_carpetas("devolver", [self.carpeta])
        self.hacer("analizar_devolver")
        self.assertEqual({f["fichero"]: f["marcado"] for f in self.puente.ver_revision(
            "devolver", "pendientes")["filas"]}, {"C.java": True})

    def test_avisa_antes_de_pisar_cambios_sin_devolver(self):
        self.analizar()
        self.actualizar()
        mia = escribir(os.path.join(self.carpeta, "A.java"), "package p;\nmio\n")
        for nombre in ("A.java", "B.java"):
            escribir(self.original(nombre), "package p;\nnuevo\n")
        self.analizar()
        self.respuestas = ["cancelar"]
        self.assertIsNone(self.hacer("aplicar", "actualizar"))
        dialogo = self.dialogos[-1]
        self.assertIn("A.java", dialogo["texto"])
        self.assertNotIn("B.java", dialogo["texto"])
        self.assertIn("se guarda una copia", dialogo["texto"])
        self.assertEqual(dialogo["defecto"], "resto")
        self.actualizar("resto")
        self.assertEqual((leer(mia), leer(os.path.join(self.carpeta, "B.java"))),
                         (b"package p;\nmio\n", b"package p;\nnuevo\n"))
        self.puente._cfg.max_guardados = 0
        self.actualizar("todas")
        self.assertIn("No se guarda copia", self.dialogos[-2]["texto"])
        self.assertEqual(self.dialogos[-2]["defecto"], "cancelar")
        self.assertEqual(leer(mia), b"package p;\nnuevo\n")

    def test_una_copia_borrada_tras_analizar_no_esta_editada(self):
        self.analizar()
        self.actualizar()
        escribir(self.original("A.java"), "package p;\nnuevo\n")
        self.analizar()
        os.remove(os.path.join(self.carpeta, "A.java"))
        self.dialogos.clear()
        self.actualizar()                    # ni la da por editada ni falla al guardar la vieja
        self.assertEqual(len(self.dialogos), 1)
        self.assertEqual(leer(os.path.join(self.carpeta, "A.java")), b"package p;\nnuevo\n")

    def test_actualizar_y_lo_que_queda_escrito(self):
        self.assertEqual(self.analizar(), 3)
        vista = self.vista()
        self.assertEqual(self.estados(), {"A.java": "cambiado", "B.java": "cambiado", "C.java": "igual"})
        self.assertEqual(vista["filas"][0]["via"], "Package")
        r = self.dif("A.java")
        self.assertTrue(r["entra_izquierda"])
        self.puente.marcar("actualizar", self.fila("B.java")["id"], False)
        self.respuestas = ["aceptar"]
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

    def test_ignorar_problemas_se_recuerda_y_no_toca_devolver(self):
        escribir(os.path.join(self.carpeta, "notas.xml"), "<x/>")
        otra = self.ruta("Otra")
        escribir(os.path.join(otra, "notas.xml"), "<x/>")
        self.analizar()
        nota = self.fila("notas.xml")
        self.assertEqual((nota["estado"], nota["ignorable"]), ("no_encontrado", True))
        # Lo que no es un problema no se ignora
        r = self.puente.ignorar("actualizar", [nota["id"], self.fila("A.java")["id"]], True)
        self.assertEqual((r["cambiadas"], r["cuentas"]["problemas"], r["cuentas"]["sin_cambios"]),
                         (1, 0, 2))
        self.assertIn("ni se actualiza", self.dif("notas.xml")["mensaje"])
        self.assertEqual([(e["en"], e["ruta"]) for e in self.leer_config()["ignorados"]],
                         [("actualizar", os.path.join(self.carpeta, "notas.xml"))])

        # Al volver a abrir sigue ignorado aquí, pero no en otra carpeta ni en Devolver
        self.abrir_puente()
        self.puente.entrar_carpetas("actualizar", [self.carpeta, otra])
        self.hacer("analizar_actualizar")
        self.assertEqual([f["carpeta"] for f in self.vista("problemas")["filas"]], ["Otra"])
        self.puente.entrar_carpetas("devolver", [self.carpeta])
        self.hacer("analizar_devolver")
        suya = next(f for f in self.puente.ver_revision("devolver", "problemas")["filas"]
                    if f["fichero"] == "notas.xml")
        self.puente.ignorar("devolver", [suya["id"]], True)
        self.assertEqual([e["en"] for e in self.puente._cfg.ignorados], ["actualizar", "devolver"])

        # Dejar de ignorarlo en una pantalla no lo cambia en la otra
        ignorada = next(f for f in self.vista("sin_cambios")["filas"] if f["ignorado"])
        self.puente.ignorar("actualizar", [ignorada["id"]], False)
        self.assertEqual([e["en"] for e in self.puente._cfg.ignorados], ["devolver"])
        self.assertEqual(self.vista()["cuentas"]["problemas"], 2)
        self.assertEqual(self.puente.ver_revision("devolver", "problemas")["cuentas"]["problemas"], 0)
        self.hacer("cambiar_ajuste", "ignorados_vaciados", True)
        self.assertEqual(self.puente.ver_revision("devolver", "todos")["cuentas"]["problemas"], 1)

    def test_lo_ignorado_no_se_actualiza(self):
        otra = self.ruta("otra")
        shutil.copytree(self.src, otra)
        self.analizar(self.src, otra)        # los tres, con dos candidatos
        self.puente.ignorar("actualizar", [f["id"] for f in self.vista()["filas"]], True)
        self.assertEqual(set(self.estados().values()), {"ignorado"})
        self.assertFalse(self.vista()["se_puede"])
        # Al elegir su original deja de estar ignorado
        self.respuestas = [self.original("A.java")]
        self.assertTrue(self.hacer("elegir_original", "actualizar", self.fila("A.java")["id"]))
        self.assertEqual(self.estados()["A.java"], "cambiado")
        self.actualizar()
        self.assertEqual(set(leer_registro(self.carpeta)[0]), {"A.java"})
        self.assertIn(b"vieja", leer(os.path.join(self.carpeta, "B.java")))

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
