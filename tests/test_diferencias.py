# -*- coding: utf-8 -*-
import threading
import time
import unittest
from unittest import mock

from tests.comun import CasoInterfaz, CasoTemporal, ej, escribir


def tipos(filas):
    return [f[0] for f in filas]


class Filas(unittest.TestCase):

    def test_partir_lineas(self):
        self.assertEqual(ej.partir_lineas("a\r\nb\nc"), [("a", "\r\n"), ("b", "\n"), ("c", "")])
        self.assertEqual(ej.partir_lineas("a\n"), [("a", "\n")])
        self.assertEqual(ej.partir_lineas("a\n\n"), [("a", "\n"), ("", "\n")])
        self.assertEqual(ej.partir_lineas(""), [])
        self.assertEqual(ej.partir_lineas("a\x0cb\n"), [("a\x0cb", "\n")])

    def test_borrada_anadida_y_numeros(self):
        filas = ej.construir_filas("a\nb\nc\n", "a\nc\nd\n")
        self.assertEqual(tipos(filas), ["igual", "borrada", "igual", "anadida"])
        self.assertEqual([(f[1], f[3]) for f in filas], [(1, 1), (2, None), (3, 2), (None, 3)])
        self.assertIsNone(filas[1][4])
        self.assertEqual(ej.contar_cambios(filas), (1, 1))
        self.assertEqual(ej.bloques_de_filas(filas), [1, 3])

    def test_resaltado_dentro_de_la_linea(self):
        filas = ej.construir_filas("int total = 10;\n", "int total = 250;\n")
        self.assertEqual(tipos(filas), ["cambiada"])
        _, _, izq, _, der, trozos_izq, trozos_der = filas[0]
        self.assertEqual([izq[a:b] for a, b in trozos_izq], ["10"])
        self.assertEqual([der[a:b] for a, b in trozos_der], ["250"])

    def test_ignorar_espacios(self):
        izq, der = "if (a)  {\r\n\tx = 1;  \r\n}", "if (a) {\n    x = 1;\n}\n"
        self.assertEqual(set(tipos(ej.construir_filas(izq, der, True))), {"igual"})
        self.assertEqual(set(tipos(ej.construir_filas(izq, der, False))), {"cambiada"})

    def test_ignorar_espacios_en_el_detalle(self):
        filas = ej.construir_filas("a   = uno;  \n", "a = dos;\n", True)
        self.assertEqual([filas[0][2][a:b] for a, b in filas[0][5]], ["uno"])
        self.assertEqual([filas[0][4][a:b] for a, b in filas[0][6]], ["dos"])
        filas = ej.construir_filas("a   = uno;\n", "a = uno;\n", False)
        self.assertEqual([filas[0][2][a:b] for a, b in filas[0][5]], ["   "])

    def test_el_salto_distinto_se_ve(self):
        fila = ej.construir_filas("a\r\n", "a\n", False)[0]
        self.assertEqual((fila[2], fila[4]), ("a [CRLF]", "a [LF]"))
        self.assertEqual(fila[2][slice(*fila[5][0])], " [CRLF]")

    def test_linea_cambiada_con_otra_insertada_encima(self):
        filas = ej.construir_filas("uno\nreturn calcular(a, b);\nfin\n",
                                   "uno\nlog.info(x);\nreturn calcular(a, c);\nfin\n")
        self.assertEqual(tipos(filas), ["igual", "anadida", "cambiada", "igual"])

    def test_reconstruye_los_dos_lados(self):
        import random
        azar = random.Random(3)
        for _ in range(150):
            izq = [azar.choice("abc{}") * azar.randint(0, 3) for _ in range(azar.randint(0, 14))]
            der = list(izq)
            for _ in range(azar.randint(0, 6)):
                if der and azar.random() < 0.5:
                    der.pop(azar.randrange(len(der)))
                else:
                    der.insert(azar.randint(0, len(der)), azar.choice("abcxyz") * 2)
            filas = ej.construir_filas("".join(l + "\n" for l in izq),
                                       "".join(l + "\n" for l in der), azar.random() < 0.5)
            self.assertEqual([f[2] for f in filas if f[1]], izq)
            self.assertEqual([f[4] for f in filas if f[3]], der)
            self.assertEqual([f[1] for f in filas if f[1]], list(range(1, len(izq) + 1)))

    def test_fichero_largo_en_tiempo_razonable(self):
        izq = ["    }" if i % 3 else "linea %d" % i for i in range(3500)]
        der = list(izq)
        der[5], der[3400] = "otra", "otra mas"
        inicio = time.time()
        ej.construir_filas("\n".join(izq), "\n".join(der))
        ej.trozos_cambiados("x" * 300000 + "1", "x" * 300000 + "2", True)
        self.assertLess(time.time() - inicio, 8)


class Fuentes(CasoTemporal):

    def comparar(self, izq, der, **opciones):
        return ej.comparar_fuentes(escribir(self.ruta("i"), izq), escribir(self.ruta("d"), der),
                                   **opciones)

    def test_notas_sin_diferencias(self):
        self.assertEqual(self.comparar("a\n", "a\n")["nota"], ej.TEXTO_IDENTICOS)
        self.assertEqual(self.comparar("a\r\n", "a\n")["nota"], ej.TEXTO_SOLO_ESPACIOS)
        self.assertEqual(self.comparar("ñ".encode("cp1252"), "ñ")["nota"],
                         ej.TEXTO_SOLO_CODIFICACION)
        self.assertEqual(self.comparar("a\r\n", "a\n", ignorar_espacios=False)["nota"], "")

    def test_binario_grande_e_ilegible(self):
        self.assertEqual(self.comparar(b"\x00", "a")["mensaje"], ej.TEXTO_BINARIO)
        grande = self.comparar(b"a\n" * (1024 * 1024 + 1), "a\n")
        self.assertTrue(grande["forzar"])
        self.assertIn("filas", self.comparar(b"a\n" * (1024 * 1024 + 1), "a\n", forzar=True))
        self.assertIn("No se ha podido leer",
                      ej.comparar_fuentes(self.ruta("no"), self.ruta("d"))["mensaje"])


class Panel(CasoInterfaz):

    def abrir(self, config=None):
        app = self.abrir_app(config)
        for nombre in ("A", "B", "C"):
            escribir(self.ruta("src", nombre + ".java"),
                     "".join("linea %d de %s\n" % (i, nombre) for i in range(60)))
        self.extraer(self.ruta("src"))
        self.copia = self.ruta("destino", "CopiaJAVA")
        return app

    def analizar(self, app):
        app._abrir_devolver([self.copia])
        pantalla = app.pantalla_actual()
        self.esperar(lambda: pantalla.filas and not pantalla.analizando())
        self.panel = pantalla.tabla.panel
        return pantalla

    def seleccionar(self, pantalla, nombre):
        indice = next(i for i, f in enumerate(pantalla.filas) if f["nombre"] == nombre)
        pantalla.tabla.arbol.selection_set(str(indice))
        self.app.update()
        self.esperar(lambda: self.panel.etiqueta_resumen.cget("text") != "Comparando...")

    def test_resumen_bloques_y_scroll(self):
        app = self.abrir()
        lineas = ["linea %d de A" % i for i in range(60)]
        lineas[10] = "linea 10 cambiada"
        lineas[50:50] = ["nueva " + "x" * 400]
        escribir(self.copia + "\\A.java", "\n".join(lineas) + "\n")
        pantalla = self.analizar(app)
        self.seleccionar(pantalla, "A.java")
        panel = self.panel
        self.assertEqual(panel.etiqueta_resumen.cget("text"), "+2 −1 · 2 bloques")
        self.assertEqual(panel.texto_izq.index("end"), panel.texto_der.index("end"))
        app.update()
        arriba = panel.texto_izq.yview()[0]
        panel.ir_a_bloque(1)
        app.update()
        self.assertGreater(panel.texto_izq.yview()[0], arriba)
        panel._mover_x("moveto", "0.3")
        app.update()
        for texto in panel.todos:
            self.assertAlmostEqual(texto.yview()[0], panel.texto_izq.yview()[0], 4)
        self.assertGreater(panel.texto_der.xview()[0], 0.2)
        self.assertAlmostEqual(panel.texto_der.xview()[0], panel.texto_izq.xview()[0], 2)
        seleccion = pantalla.tabla.arbol.selection()
        pantalla.tabla.arbol.focus_force()
        pantalla.tabla.arbol.event_generate("<Alt-Up>")
        app.update()
        self.assertEqual(panel.bloque, 0)
        self.assertEqual(pantalla.tabla.arbol.selection(), seleccion)

    def test_conflicto_con_y_sin_base(self):
        app = self.abrir()
        escribir(self.copia + "\\A.java", "mio\n")
        escribir(self.ruta("src", "A.java"), "suyo\n")
        pantalla = self.analizar(app)
        self.seleccionar(pantalla, "A.java")
        panel = self.panel
        self.assertTrue(panel.marco_modos.winfo_ismapped())
        panel.elegir_modo("tuyo")
        self.esperar(lambda: panel.titulo_der.cget("text") == "Tu copia")
        self.assertIn("mio", panel.texto_der.get("1.0", "end"))
        self.assertIn("linea 5 de A", panel.texto_izq.get("1.0", "end"))
        panel.elegir_modo("original")
        self.esperar(lambda: panel.titulo_der.cget("text") == "Original actual")
        self.assertIn("suyo", panel.texto_der.get("1.0", "end"))

        ej.os.remove(ej.os.path.join(self.copia, ej.FICHERO_BASE))
        pantalla._analizar()
        self.esperar(lambda: pantalla.filas and not pantalla.analizando())
        self.seleccionar(pantalla, "A.java")
        self.assertEqual(panel.modo, "actual")
        self.assertTrue(panel.botones_modo["tuyo"].instate(["disabled"]))
        self.assertIn("No disponible", panel.ayudas_modo["tuyo"].texto)

    def test_motivo_si_no_hay_original(self):
        app = self.abrir()
        ej.os.remove(self.ruta("src", "A.java"))
        escribir(self.copia + "\\Nuevo.java", "x")
        pantalla = self.analizar(app)
        self.seleccionar(pantalla, "A.java")
        self.assertIn("ya no existe", self.panel.etiqueta_mensaje.cget("text"))
        self.seleccionar(pantalla, "Nuevo.java")
        self.assertIn("No viene de la extraccion", self.panel.etiqueta_mensaje.cget("text"))

    def test_solo_espacios_y_casilla(self):
        app = self.abrir()
        escribir(self.copia + "\\A.java",
                 "".join("linea %d de A\r\n" % i for i in range(60)))
        pantalla = self.analizar(app)
        self.seleccionar(pantalla, "A.java")
        self.assertEqual(self.panel.etiqueta_resumen.cget("text"), ej.TEXTO_SOLO_ESPACIOS)
        self.panel.var_ignorar.set(False)
        self.panel._cambiar_ignorar()
        self.esperar(lambda: "bloque" in self.panel.etiqueta_resumen.cget("text"))
        self.assertFalse(self.leer_config()["interfaz"]["ignorar_espacios"])

    def test_descarta_el_resultado_de_otra_seleccion(self):
        app = self.abrir()
        escribir(self.copia + "\\A.java", "a\n")
        escribir(self.copia + "\\B.java", "b\n")
        pantalla = self.analizar(app)
        real, freno, entrado = ej.comparar_fuentes, threading.Event(), threading.Event()

        def comparar(izq, der, *resto):
            if der.endswith("A.java"):
                entrado.set()
                freno.wait(5)
            return real(izq, der, *resto)

        with mock.patch.object(ej, "comparar_fuentes", comparar):
            indice = next(i for i, f in enumerate(pantalla.filas) if f["nombre"] == "A.java")
            pantalla.tabla.arbol.selection_set(str(indice))
            self.esperar(entrado.is_set)
            self.seleccionar(pantalla, "B.java")
            freno.set()
            for _ in range(20):
                app.update()
                time.sleep(0.01)
        self.assertEqual(self.panel.texto_der.get("1.0", "end").strip(), "b")

    def test_plegar_se_recuerda(self):
        app = self.abrir()
        pantalla = self.analizar(app)
        pantalla.tabla.alternar_panel()
        app.update()
        self.assertFalse(self.panel.winfo_ismapped())
        app.volver()
        self.assertFalse(self.leer_config()["interfaz"]["diferencias_abierto"])
        pantalla = self.analizar(app)
        self.assertFalse(self.panel.winfo_ismapped())
        pantalla.tabla.alternar_panel()
        self.esperar(self.panel.winfo_ismapped)

    def test_tema_en_caliente(self):
        app = self.abrir()
        self.analizar(app)
        claro = self.panel.texto_izq.tag_cget("anadida", "background")
        app.var_tema.set("Oscuro")
        app._cambiar_tema()
        app.update()
        self.assertEqual(self.panel.texto_izq.cget("bg"), ej.PALETAS["oscuro"]["campo"])
        self.assertNotEqual(self.panel.texto_izq.tag_cget("anadida", "background"), claro)
