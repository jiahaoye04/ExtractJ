import time
import unittest

from extractj.diferencias import (
    TEXTO_BINARIO, TEXTO_IDENTICOS, TEXTO_SOLO_CODIFICACION, TEXTO_SOLO_ESPACIOS,
    bloques_de_filas, comparar_fuentes, construir_filas, contar_cambios, partir_lineas,
    pliegues_de_filas, trozos_cambiados,
)
from tests.comun import CasoTemporal, escribir, leer


def tipos(filas):
    return [f[0] for f in filas]


class Filas(unittest.TestCase):

    def test_partir_lineas(self):
        self.assertEqual(partir_lineas("a\r\nb\nc"), [("a", "\r\n"), ("b", "\n"), ("c", "")])
        self.assertEqual(partir_lineas("a\n"), [("a", "\n")])
        self.assertEqual(partir_lineas("a\n\n"), [("a", "\n"), ("", "\n")])
        self.assertEqual(partir_lineas(""), [])
        self.assertEqual(partir_lineas("a\x0cb\n"), [("a\x0cb", "\n")])

    def test_borrada_anadida_y_numeros(self):
        filas = construir_filas("a\nb\nc\n", "a\nc\nd\n")
        self.assertEqual(tipos(filas), ["igual", "borrada", "igual", "anadida"])
        self.assertEqual([(f[1], f[3]) for f in filas], [(1, 1), (2, None), (3, 2), (None, 3)])
        self.assertIsNone(filas[1][4])
        self.assertEqual(contar_cambios(filas), (1, 1))
        self.assertEqual(bloques_de_filas(filas), [1, 3])

    def test_pliegues(self):
        def pliegues(patron):
            """«=» es una fila igual; lo demás, cambios."""
            return pliegues_de_filas([("igual" if c == "=" else "cambiada",) for c in patron])
        # Tres de contexto a cada lado; por los extremos se pliega hasta el final
        self.assertEqual(pliegues("=" * 10 + "x" + "=" * 10), [(0, 7), (14, 21)])
        self.assertEqual(pliegues("x" + "=" * 8 + "xx"), [(4, 6)])
        # Una sola línea ocuparía lo mismo plegada, y sin hueco no hay nada que plegar
        self.assertEqual(pliegues("x" + "=" * 7 + "x"), [])
        self.assertEqual(pliegues("====x===="), [])
        self.assertEqual(pliegues("x=x==x"), [])
        self.assertEqual(pliegues("xxx"), [])
        self.assertEqual(pliegues(""), [])
        # Sin cambios (solo la codificación), todo en uno
        self.assertEqual(pliegues("=" * 5), [(0, 5)])

    def test_resaltado_dentro_de_la_linea(self):
        filas = construir_filas("int total = 10;\n", "int total = 250;\n")
        self.assertEqual(tipos(filas), ["cambiada"])
        _, _, izq, _, der, trozos_izq, trozos_der = filas[0]
        self.assertEqual([izq[a:b] for a, b in trozos_izq], ["10"])
        self.assertEqual([der[a:b] for a, b in trozos_der], ["250"])

    def test_ignorar_espacios(self):
        izq, der = "if (a)  {\r\n\tx = 1;  \r\n}", "if (a) {\n    x = 1;\n}\n"
        self.assertEqual(set(tipos(construir_filas(izq, der, True))), {"igual"})
        self.assertEqual(set(tipos(construir_filas(izq, der, False))), {"cambiada"})

    def test_ignorar_espacios_en_el_detalle(self):
        filas = construir_filas("a   = uno;  \n", "a = dos;\n", True)
        self.assertEqual([filas[0][2][a:b] for a, b in filas[0][5]], ["uno"])
        self.assertEqual([filas[0][4][a:b] for a, b in filas[0][6]], ["dos"])
        filas = construir_filas("a   = uno;\n", "a = uno;\n", False)
        self.assertEqual([filas[0][2][a:b] for a, b in filas[0][5]], ["   "])

    def test_el_salto_distinto_se_ve(self):
        fila = construir_filas("a\r\n", "a\n", False)[0]
        self.assertEqual((fila[2], fila[4]), ("a [CRLF]", "a [LF]"))
        self.assertEqual(fila[2][slice(*fila[5][0])], " [CRLF]")

    def test_linea_cambiada_con_otra_insertada_encima(self):
        filas = construir_filas("uno\nreturn calcular(a, b);\nfin\n",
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
            filas = construir_filas("".join(l + "\n" for l in izq),
                                       "".join(l + "\n" for l in der), azar.random() < 0.5)
            self.assertEqual([f[2] for f in filas if f[1]], izq)
            self.assertEqual([f[4] for f in filas if f[3]], der)
            self.assertEqual([f[1] for f in filas if f[1]], list(range(1, len(izq) + 1)))

    def test_fichero_largo_en_tiempo_razonable(self):
        izq = ["    }" if i % 3 else "linea %d" % i for i in range(3500)]
        der = list(izq)
        der[5], der[3400] = "otra", "otra mas"
        inicio = time.time()
        construir_filas("\n".join(izq), "\n".join(der))
        trozos_cambiados("x" * 300000 + "1", "x" * 300000 + "2", True)
        self.assertLess(time.time() - inicio, 8)


class Fuentes(CasoTemporal):

    def comparar(self, izq, der, **opciones):
        return comparar_fuentes(escribir(self.ruta("i"), izq), escribir(self.ruta("d"), der),
                                   **opciones)

    def test_notas_sin_diferencias(self):
        self.assertEqual(self.comparar("a\n", "a\n")["nota"], TEXTO_IDENTICOS)
        self.assertEqual(self.comparar("a\r\n", "a\n")["nota"], TEXTO_SOLO_ESPACIOS)
        self.assertEqual(self.comparar("ñ".encode("cp1252"), "ñ")["nota"],
                         TEXTO_SOLO_CODIFICACION)
        self.assertEqual(self.comparar("a\r\n", "a\n", ignorar_espacios=False)["nota"], "")

    def test_binario_grande_e_ilegible(self):
        self.assertEqual(self.comparar(b"\x00", "a")["mensaje"], TEXTO_BINARIO)
        grande = self.comparar(b"a\n" * (1024 * 1024 + 1), "a\n")
        self.assertTrue(grande["forzar"])
        self.assertIn("filas", self.comparar(b"a\n" * (1024 * 1024 + 1), "a\n", forzar=True))
        self.assertIn("No se ha podido leer",
                      comparar_fuentes(self.ruta("no"), self.ruta("d"))["mensaje"])
