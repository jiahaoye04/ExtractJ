import unittest

from extractj.nombres import error_nombre_carpeta, nombre_carpeta_destino


def rutas(*listas):
    return [{"ruta": "C:\\r%d" % i, "extensiones": list(l)} for i, l in enumerate(listas)]


class Nombres(unittest.TestCase):

    def test_automatico_como_siempre(self):
        self.assertEqual(nombre_carpeta_destino(rutas([".java"])), "CopiaJAVA")
        self.assertEqual(nombre_carpeta_destino(rutas([".java"], [".jsp"])), "CopiaMIXTO")
        self.assertEqual(nombre_carpeta_destino(rutas([".java"], [])), "CopiaMIXTO")
        self.assertEqual(nombre_carpeta_destino(rutas([], [])), "CopiaTODO")

    def test_personalizado_y_ext(self):
        java = rutas([".java"])
        self.assertEqual(nombre_carpeta_destino(java, "ConstanteJAVA"), "ConstanteJAVA")
        self.assertEqual(nombre_carpeta_destino(java, "Constante{EXT}"), "ConstanteJAVA")
        self.assertEqual(nombre_carpeta_destino(rutas([]), "{ext}_x"), "TODO_x")
        self.assertEqual(nombre_carpeta_destino(java, "   "), "CopiaJAVA")

    def test_validos(self):
        for nombre in ("", "ConstanteJAVA", "con espacios", "v1.2", "CONSTANTE", "COM10",
                       ".oculta", "Ñandú (2)"):
            self.assertEqual(error_nombre_carpeta(nombre), "", nombre)

    def test_no_validos(self):
        for nombre in ("a\\b", "a/b", "C:", "a*", "a?", 'a"', "a<", "a>", "a|", ".", "..",
                       "acaba ", "acaba.", "CON", "nul", "Com1", "lpt9.txt", "a\tb", "x" * 300):
            self.assertNotEqual(error_nombre_carpeta(nombre), "", nombre)
