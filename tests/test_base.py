import hashlib
import os
import zipfile
from unittest import mock

from extractj.registro import (
    FICHERO_BASE, MAX_BYTES_TEXTO, actualizar_base, decodificar_texto, leer_base,
)
from tests.comun import CasoTemporal, escribir, leer


def sha(datos):
    return hashlib.sha1(datos).hexdigest()


class Textos(CasoTemporal):

    def test_utf8_bom_y_cp1252(self):
        self.assertEqual(decodificar_texto("año €".encode("utf-8")), "año €")
        self.assertEqual(decodificar_texto("año".encode("utf-8-sig")), "año")
        self.assertEqual(decodificar_texto("año €".encode("cp1252")), "año €")

    def test_binarios(self):
        self.assertIsNone(decodificar_texto(b"PK\x00\x01"))
        self.assertIsNone(decodificar_texto(b"\x81\x8d\xff"))     # ni UTF-8 ni cp1252
        self.assertIsNotNone(decodificar_texto(b"a" * 9000 + b"\x00"))


class Base(CasoTemporal):

    def nombres(self):
        with zipfile.ZipFile(self.ruta(FICHERO_BASE)) as z:
            return sorted(z.namelist())

    def test_escribir_y_leer(self):
        a = escribir(self.ruta("A.java"), "class A {}\r\n")
        b = escribir(self.ruta("b.bin"), b"\x00\x01")
        g = escribir(self.ruta("g.txt"), b"x" * (MAX_BYTES_TEXTO + 1))
        actualizar_base(self.tmp, {"A.java": a, "b.bin": b, "g.txt": g})
        self.assertEqual(self.nombres(), ["A.java"])
        self.assertEqual(leer_base(self.tmp, "A.java", sha(b"class A {}\r\n")),
                         b"class A {}\r\n")
        self.assertIsNone(leer_base(self.tmp, "A.java", sha(b"otra")))
        self.assertIsNone(leer_base(self.tmp, "b.bin", sha(b"\x00\x01")))

    def test_fusion(self):
        a, b = escribir(self.ruta("A.java"), "a1"), escribir(self.ruta("B.java"), "b1")
        actualizar_base(self.tmp, {"A.java": a, "B.java": b})
        escribir(a, "a2")
        actualizar_base(self.tmp, {"A.java": a})
        self.assertEqual(leer_base(self.tmp, "A.java", sha(b"a2")), b"a2")
        self.assertEqual(leer_base(self.tmp, "B.java", sha(b"b1")), b"b1")
        escribir(b, b"\x00binario ahora")         # la entrada vieja ya no vale
        actualizar_base(self.tmp, {"B.java": b})
        self.assertEqual(self.nombres(), ["A.java"])
        actualizar_base(self.tmp, {}, conservar=False)
        self.assertEqual(self.nombres(), [])

    def test_si_falla_queda_la_anterior(self):
        a = escribir(self.ruta("A.java"), "a1")
        actualizar_base(self.tmp, {"A.java": a})
        antes = leer(self.ruta(FICHERO_BASE))
        escribir(a, "a2")
        with mock.patch.object(os, "replace", side_effect=OSError("disco")):
            with self.assertRaises(OSError):
                actualizar_base(self.tmp, {"A.java": a})
        self.assertEqual(leer(self.ruta(FICHERO_BASE)), antes)
        self.assertEqual(sorted(os.listdir(self.tmp)), ["A.java", FICHERO_BASE])

    def test_zip_estropeado(self):
        a = escribir(self.ruta("A.java"), "a1")
        escribir(self.ruta(FICHERO_BASE), b"esto no es un zip")
        self.assertIsNone(leer_base(self.tmp, "A.java", sha(b"a1")))
        actualizar_base(self.tmp, {"A.java": a})
        self.assertEqual(leer_base(self.tmp, "A.java", sha(b"a1")), b"a1")
