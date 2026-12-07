"""Colores, generador y temas: todo texto se lee (WCAG AA) en todos ellos."""

import json
import os
import random
import tempfile
import unittest

from extractj import color, generador, temas


class Oklch(unittest.TestCase):
    def test_ida_y_vuelta(self):
        r = random.Random(1)
        for _ in range(300):
            c = f"#{r.randrange(1 << 24):06x}"
            self.assertEqual(color.oklch_a_hex(*color.hex_a_oklch(c)), c)

    def test_contraste_conocido(self):
        self.assertAlmostEqual(color.contraste("#000000", "#ffffff"), 21, places=3)
        self.assertAlmostEqual(color.contraste("#777777", "#ffffff"), 4.48, places=2)


class Temas(unittest.TestCase):
    def comprobar(self, tokens, nombre):
        self.assertEqual(set(tokens), set(temas.TOKENS), nombre)
        for texto, fondos in generador.PAREJAS.items():
            for fondo in fondos:
                c = color.contraste(tokens[texto], tokens[fondo])
                self.assertGreaterEqual(c, generador.AA, (nombre, texto, fondo, tokens[texto], tokens[fondo]))
        # Borrada, añadida y cambiada se distinguen entre sí, del fondo y de su trozo
        for a, b in (("dif_borrada", "dif_anadida"), ("dif_borrada", "dif_cambiada"),
                     ("dif_anadida", "dif_cambiada"), ("dif_borrada", "superficie"),
                     ("dif_anadida", "superficie"), ("dif_cambiada", "superficie"),
                     ("dif_borrada", "dif_borrada_trozo"), ("dif_anadida", "dif_anadida_trozo"),
                     ("dif_cambiada", "dif_cambiada_trozo"), ("seleccion", "superficie")):
            self.assertGreater(color.distancia(tokens[a], tokens[b]), 0.02, (nombre, a, b))

    def test_incluidos(self):
        for nombre, tema in temas.TEMAS.items():
            self.comprobar(tema["tokens"], nombre)

    def test_mil_generados(self):
        r = random.Random(4)
        for i in range(1000):
            semillas = generador.semillas_al_azar(r) if i % 2 else {
                "base": r.choice(("claro", "oscuro")), "acento": f"#{r.randrange(1 << 24):06x}",
            }
            self.comprobar(temas.tema_propio(semillas)["tokens"], semillas)

    def test_los_incluidos_son_los_que_se_pueden_elegir(self):
        self.assertEqual(set(temas.TEMAS_APP) - {"sistema", "propio"}, set(temas.TEMAS))

    def test_rojo_verde_y_ambar_en_todos(self):
        for nombre, tema in temas.TEMAS.items():
            for token, tono in (("borrada", 25), ("anadida", 148), ("cambiada", 80)):
                h = color.hex_a_oklch(tema["tokens"][f"dif_{token}_trozo"])[2]
                self.assertLess(abs(h - tono), 20, (nombre, token))

    def test_tema_incompleto_se_rechaza(self):
        with tempfile.TemporaryDirectory() as d:
            ruta = os.path.join(d, "malo.json")
            with open(ruta, "w", encoding="utf-8") as f:
                json.dump({"base": "claro", "tokens": {"fondo": "#ffffff", "texto": "negro"}}, f)
            with self.assertRaises(ValueError) as e:
                temas.leer_tema(ruta)
            self.assertIn("texto", str(e.exception))

    def test_sistema_sigue_a_windows_y_propio_a_sus_semillas(self):
        semillas = temas.normalizar_semillas({"base": "claro", "acento": "#AA3366"})
        self.assertEqual(semillas, {"base": "claro", "acento": "#aa3366", "tinte": "#aa3366"})
        self.assertIs(temas.resolver("sistema", semillas, "oscuro"), temas.TEMAS["oscuro"])
        self.assertIs(temas.resolver("sistema", semillas, "claro"), temas.TEMAS["claro"])
        self.assertEqual(temas.resolver("propio", semillas, "oscuro")["base"], "claro")
        self.assertEqual(set(temas.muestras(semillas, "claro")), set(temas.TEMAS_APP))

    def test_semillas_raras(self):
        for raras in (None, [], {"base": 3, "acento": "rojo"}, {"acento": None}):
            self.assertEqual(temas.normalizar_semillas(raras), temas.SEMILLAS_DE_FABRICA)


if __name__ == "__main__":
    unittest.main()
