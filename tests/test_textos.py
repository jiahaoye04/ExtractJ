"""Que cada texto que se usa existe y que ninguno sobra, en Python y en la página."""

import ast
import glob
import os
import re
import unittest

from extractj import filtros, grupos, temas, ventana
from extractj.textos import ES, plural, tx

PAQUETE = os.path.dirname(ventana.CARPETA_WEB)
FAMILIAS = {clave.split(".")[0] for clave in ES}


def _leer(ruta):
    with open(ruta, encoding="utf-8") as f:
        return f.read()


def cadenas():
    """Las cadenas con pinta de clave de todo el código: «extraer.destino», o
    «estado.» si el resto se calcula."""
    for ruta in glob.glob(os.path.join(PAQUETE, "*.py")):
        if ruta.endswith("textos.py"):       # ahí están todas: solo las que usa
            yield from re.findall(r'tx\("([^"]+)"', _leer(ruta))
        else:
            for nodo in ast.walk(ast.parse(_leer(ruta))):
                if isinstance(nodo, ast.Constant) and isinstance(nodo.value, str):
                    yield nodo.value
    for ruta in glob.glob(os.path.join(PAQUETE, "web", "*.js")):
        yield from re.findall(r'"([^"\n]*)"', _leer(ruta))


class Textos(unittest.TestCase):

    def test_todos_existen_y_ninguno_sobra(self):
        claves, prefijos = set(), set()
        for cadena in cadenas():
            if cadena + ".uno" in ES:
                claves.add(cadena)
            elif (cadena.split(".")[0] in FAMILIAS and not cadena.endswith(".js")
                    and re.fullmatch(r"\w+\.(\w+\.?)*", cadena)):
                (prefijos if cadena.endswith(".") else claves).add(cadena)
        dobles = {k for c in claves for k in (c + ".uno", c + ".varios")}
        self.assertEqual({c for c in claves if c not in ES and c + ".uno" not in ES}, set())
        self.assertEqual({k for k in ES if k not in claves | dobles
                          and not any(k.startswith(p) for p in prefijos)}, set())

    def test_los_dobles_van_de_dos_en_dos(self):
        for clave in ES:
            if clave.endswith(".uno"):
                self.assertIn(clave[:-4] + ".varios", ES)

    def test_hay_etiqueta_para_cada_opcion(self):
        for prefijo, valores in (("tema.", temas.TEMAS_APP), ("filtro_modo.", filtros.MODOS_FILTRO),
                                 ("modo_destino.", (grupos.DENTRO, grupos.AQUI)),
                                 ("azar.", [m or "todos" for m in filtros.MODOS_AZAR])):
            for valor in valores:
                self.assertIn(prefijo + valor, ES)

    def test_huecos(self):
        self.assertIn("{EXT}", tx("extraer.nombre_ayuda"))
        self.assertEqual(plural("ficheros", 1), "1 fichero")
        self.assertEqual(plural("ficheros", 3), "3 ficheros")


class Pagina(unittest.TestCase):

    def test_se_monta_entera_y_los_datos_no_rompen_el_html(self):
        html = ventana.pagina({"ruta": "</script><script>malo()"})
        self.assertFalse("<script>malo" in html)
        for marca in ("/*ESTILO*/", "/*CODIGO*/", "/*DATOS*/"):
            self.assertFalse(marca in html, marca)
        self.assertEqual({os.path.basename(r) for r in glob.glob(
            os.path.join(ventana.CARPETA_WEB, "*.js"))}, set(ventana.GUIONES))

    def test_el_logo_va_dentro_y_el_icono_trae_sus_tamanos(self):
        self.assertTrue(ventana.logo().startswith("data:image/png;base64,iVBOR"))
        self.assertIn("img-src data:", _leer(os.path.join(ventana.CARPETA_WEB, "index.html")))
        with open(ventana.ICONO, "rb") as f:
            datos = f.read()
        # Cabecera de 6 bytes con el número de imágenes; luego, 16 por imagen: el primero, el ancho
        lados = [datos[6 + 16 * i] or 256 for i in range(int.from_bytes(datos[4:6], "little"))]
        self.assertEqual(lados, [16, 32, 64, 256])

    def test_donde_sale_la_ventana(self):
        principal = ventana.winapi.Monitor((0, 0, 3840, 2160), (0, 0, 3840, 2080), 144, True)
        otro = ventana.winapi.Monitor((3840, 0, 5760, 1080), (3840, 0, 5760, 1040))
        dos = [otro, principal]
        x, y, ancho, alto = ventana.colocar(None, dos)
        self.assertEqual((ancho, alto), (1770, 1200))
        self.assertEqual((x + ancho // 2, y + alto // 2), (1920, 1040))
        self.assertEqual(ventana.colocar([4000, 50, 900, 700], dos), (4000, 50, 900, 700))
        # Ese monitor ya no está: centrada en el principal
        self.assertEqual(ventana.colocar([4000, 50, 900, 700], [principal]), (x, y, ancho, alto))
        self.assertEqual(ventana.colocar([100, -500, 900, 700], dos), (x, y, ancho, alto))
