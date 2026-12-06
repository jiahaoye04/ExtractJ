# -*- coding: utf-8 -*-
import hashlib
import os
import zipfile
from unittest import mock

from tests.comun import CasoInterfaz, CasoTemporal, ej, escribir, leer


def sha(datos):
    return hashlib.sha1(datos).hexdigest()


class Textos(CasoTemporal):

    def test_utf8_bom_y_cp1252(self):
        self.assertEqual(ej.decodificar_texto("año €".encode("utf-8")), "año €")
        self.assertEqual(ej.decodificar_texto("año".encode("utf-8-sig")), "año")
        self.assertEqual(ej.decodificar_texto("año €".encode("cp1252")), "año €")

    def test_binarios(self):
        self.assertIsNone(ej.decodificar_texto(b"PK\x00\x01"))
        self.assertIsNone(ej.decodificar_texto(b"\x81\x8d\xff"))     # ni UTF-8 ni cp1252
        self.assertIsNotNone(ej.decodificar_texto(b"a" * 9000 + b"\x00"))


class Base(CasoTemporal):

    def nombres(self):
        with zipfile.ZipFile(self.ruta(ej.FICHERO_BASE)) as z:
            return sorted(z.namelist())

    def test_escribir_y_leer(self):
        a = escribir(self.ruta("A.java"), "class A {}\r\n")
        b = escribir(self.ruta("b.bin"), b"\x00\x01")
        g = escribir(self.ruta("g.txt"), b"x" * (ej.MAX_BYTES_TEXTO + 1))
        ej.actualizar_base(self.tmp, {"A.java": a, "b.bin": b, "g.txt": g})
        self.assertEqual(self.nombres(), ["A.java"])
        self.assertEqual(ej.leer_base(self.tmp, "A.java", sha(b"class A {}\r\n")),
                         b"class A {}\r\n")
        self.assertIsNone(ej.leer_base(self.tmp, "A.java", sha(b"otra")))
        self.assertIsNone(ej.leer_base(self.tmp, "b.bin", sha(b"\x00\x01")))

    def test_fusion(self):
        a, b = escribir(self.ruta("A.java"), "a1"), escribir(self.ruta("B.java"), "b1")
        ej.actualizar_base(self.tmp, {"A.java": a, "B.java": b})
        escribir(a, "a2")
        ej.actualizar_base(self.tmp, {"A.java": a})
        self.assertEqual(ej.leer_base(self.tmp, "A.java", sha(b"a2")), b"a2")
        self.assertEqual(ej.leer_base(self.tmp, "B.java", sha(b"b1")), b"b1")
        escribir(b, b"\x00binario ahora")         # la entrada vieja ya no vale
        ej.actualizar_base(self.tmp, {"B.java": b})
        self.assertEqual(self.nombres(), ["A.java"])
        ej.actualizar_base(self.tmp, {}, conservar=False)
        self.assertEqual(self.nombres(), [])

    def test_si_falla_queda_la_anterior(self):
        a = escribir(self.ruta("A.java"), "a1")
        ej.actualizar_base(self.tmp, {"A.java": a})
        antes = leer(self.ruta(ej.FICHERO_BASE))
        escribir(a, "a2")
        with mock.patch.object(ej.os, "replace", side_effect=OSError("disco")):
            with self.assertRaises(OSError):
                ej.actualizar_base(self.tmp, {"A.java": a})
        self.assertEqual(leer(self.ruta(ej.FICHERO_BASE)), antes)
        self.assertEqual(sorted(os.listdir(self.tmp)), ["A.java", ej.FICHERO_BASE])

    def test_zip_estropeado(self):
        a = escribir(self.ruta("A.java"), "a1")
        escribir(self.ruta(ej.FICHERO_BASE), b"esto no es un zip")
        self.assertIsNone(ej.leer_base(self.tmp, "A.java", sha(b"a1")))
        ej.actualizar_base(self.tmp, {"A.java": a})
        self.assertEqual(ej.leer_base(self.tmp, "A.java", sha(b"a1")), b"a1")


class BaseEnLosFlujos(CasoInterfaz):

    def base(self, carpeta, nombre):
        with zipfile.ZipFile(os.path.join(carpeta, ej.FICHERO_BASE)) as z:
            return z.read(nombre)

    def test_extraer_devolver_y_deshacer(self):
        app = self.abrir_app()
        original = escribir(self.ruta("src", "Á.java"), "uno")
        escribir(self.ruta("src", "B.java"), "be")
        self.extraer(self.ruta("src"))
        copia = self.ruta("destino", "CopiaJAVA")
        self.assertEqual(self.base(copia, "Á.java"), b"uno")
        guardada = app.config_app.recientes[0]["guardado"]["carpeta"]
        self.assertEqual(self.base(guardada, "Á.java"), b"uno")
        self.assertNotIn(ej.FICHERO_BASE, ej.ficheros_de_carpeta(copia))

        escribir(os.path.join(copia, "Á.java"), "dos")
        app._abrir_devolver([copia])
        pantalla = app.pantalla_actual()
        self.esperar(lambda: pantalla.filas)
        pantalla._aplicar()
        self.assertEqual(leer(original), b"dos")
        self.assertEqual(self.base(copia, "Á.java"), b"dos")
        self.assertEqual(self.base(copia, "B.java"), b"be")

        self.assertTrue(ej.deshacer_devolucion(app, app.config_app,
                                               app.config_app.historial[0]))
        self.assertEqual(leer(original), b"uno")
        self.assertEqual(self.base(copia, "Á.java"), b"uno")

    def test_actualizar(self):
        app = self.abrir_app({"raices_busqueda": [self.ruta("src")]})
        escribir(self.ruta("src", "A.jsp"), "nuevo")
        escribir(self.ruta("Constante", "A.jsp"), "viejo")
        app._abrir_actualizar(self.ruta("Constante"))
        pantalla = app.pantalla_actual()
        self.esperar(lambda: pantalla.filas)
        pantalla._aplicar()
        self.assertEqual(self.base(self.ruta("Constante"), "A.jsp"), b"nuevo")

    def test_no_se_extraen_los_ficheros_propios(self):
        self.abrir_app()
        escribir(self.ruta("src", "A.java"), "uno")
        self.extraer(self.ruta("src"))
        ej.shutil.move(self.ruta("destino", "CopiaJAVA"), self.ruta("otra"))
        self.extraer(self.ruta("otra"), ())
        self.assertEqual(ej.ficheros_de_carpeta(self.ruta("destino", "CopiaTODO")),
                         ["A.java"])
        self.assertEqual(list(ej.leer_registro_origenes(self.ruta("destino", "CopiaTODO"))),
                         ["A.java"])
