"""Devolver sin cambiar el formato del original: codificación, BOM y saltos de línea."""

import json
import os
from unittest import mock

from extractj import aplicar
from extractj.registro import (
    MARCADOR_GUARDADO, MAX_BYTES_TEXTO, con_formato_de, huella_fichero, leer_base,
    leer_registro, solo_cambia_el_formato,
)
from extractj.revision import SUBCARPETA_COPIAS, cambios_sin_devolver
from tests.comun import CasoPuente, CasoTemporal, escribir, leer

BOM = b"\xef\xbb\xbf"


class Reglas(CasoTemporal):
    """con_formato_de: cada fila de la tabla de reglas."""

    def formato(self, original, copia, esperado, no_caben=()):
        self.assertEqual(con_formato_de(original, copia), (esperado, list(no_caben)))

    def test_utf8_con_el_mismo_bom(self):
        for copia in ("año 2".encode(), BOM + "año 2".encode(), "año 2".encode("cp1252")):
            self.formato("año".encode(), copia, "año 2".encode())
            self.formato(BOM + "año".encode(), copia, BOM + "año 2".encode())
        self.formato(BOM + b"abc", "año".encode("cp1252"), BOM + "año".encode())

    def test_cp1252(self):
        for copia in ("año € 2".encode(), BOM + "año € 2".encode(), "año € 2".encode("cp1252")):
            self.formato("año".encode("cp1252"), copia, "año € 2".encode("cp1252"))

    def test_un_cp1252_que_parece_utf8(self):
        # Quitada la «ñ» suelta, lo que queda es UTF-8 válido por casualidad
        original = "// Ã±\r\n// ñ\r\n".encode("cp1252")
        self.formato(original, "// Ã±\r\n// n\r\n".encode("cp1252"), "// Ã±\r\n// n\r\n".encode("cp1252"))

    def test_lo_que_no_cabe_no_se_convierte_a_medias(self):
        copia = "año\nuno → dos\n→ 中 🙂\n"
        self.formato("año\r\n".encode("cp1252"), copia.encode(), copia.replace("\n", "\r\n").encode(),
                     [("→", 2), ("中", 3), ("🙂", 3)])
        self.formato("año".encode("cp1252"), BOM + "→".encode(), "→".encode(), [("→", 1)])

    def test_solo_ascii_deja_la_codificacion_de_la_copia(self):
        for codificacion in ("utf-8", "cp1252"):
            self.formato(b"abc\r\n", "año\n".encode(codificacion), "año\r\n".encode(codificacion))
        self.formato(b"abc", BOM + "año".encode(), "año".encode())       # BOM sí se sabe que no tiene
        self.formato(b"", BOM + "año\n".encode(), BOM + "año\n".encode())     # vacío: no se sabe nada

    def test_saltos(self):
        for salto, otro in ((b"\r\n", b"\n"), (b"\n", b"\r\n")):
            original = b"a" + salto + b"b" + salto
            self.formato(original, b"a" + otro + b"c" + salto + b"d", b"a" + salto + b"c" + salto + b"d")
        for original in (b"a\r\nb\n", b"a\rb\r", b"a\r\nb\rc\r\n", b"a"):      # mezclados, o sin CRLF ni LF
            for copia in (b"x\ny\n", b"x\r\ny\r\n", b"x\r\ny\n"):
                self.formato(original, copia, copia)

    def test_el_salto_final_es_contenido(self):
        self.formato(b"a\r\nb\r\n", b"a\nb", b"a\r\nb")
        self.formato(b"a\r\nb", b"a\nb\n", b"a\r\nb\r\n")

    def test_si_la_copia_declara_otra_codificacion_es_a_proposito(self):
        """Con la del original, el fichero diría una y llevaría otra."""
        xml = '<?xml version="1.0" encoding="%s"?>\r\n<a>año →</a>\r\n'
        jsp = '<%%-- x --%%>\n<%%@ page contentType="text/html; charset=x" pageEncoding="%s" %%>\n<p>año</p>\n'
        html = '<!DOCTYPE html>\n<html><head><meta charset="%s"><title>año</title>\n'
        css = '@charset "%s";\na::after { content: "ñ"; }\n'
        for texto in (xml.replace(" →", ""), jsp, html, css):
            vieja, nueva = (texto % c for c in ("windows-1252", "UTF-8"))
            self.formato(vieja.encode("cp1252"), nueva.encode(), nueva.encode())
            self.formato(nueva.encode(), vieja.encode("cp1252"), vieja.encode("cp1252"))
            # Si declaran la misma, aunque se escriba de otra manera, se respeta la del original
            otra = (texto % "Windows-1252") + "más"
            self.formato(vieja.encode("cp1252"), otra.encode(), otra.encode("cp1252"))
        # Los saltos, los del original; y no hay nada que preguntar por la flecha
        nueva = xml % "UTF-8"
        self.formato((xml.replace(" →", "") % "windows-1252").encode("cp1252"),
                     nueva.replace("\r\n", "\n").encode(), nueva.encode())
        # Quitarla también es cambiarla: un XML sin declaración es UTF-8
        self.formato("<?xml version='1.0' encoding='cp1252'?><a>ñ</a>".encode("cp1252"),
                     "<a>ñ</a>".encode(), "<a>ñ</a>".encode())

        # Pero solo en un XML: en lo demás, el original conserva la suya
        html = '<html>%s\r\n<p>año%s</p>\r\n'
        self.formato((html % ("<meta charset='windows-1252'>", "")).encode("cp1252"),
                     (html % ("", " 2")).encode(), (html % ("", " 2")).encode("cp1252"))

    def test_se_escribe_en_la_que_declara_la_copia_aunque_el_editor_use_otra(self):
        jsp = '<%%@ page pageEncoding="%s" %%>\r\n<p>año€</p>\r\n'
        meta = '<html>%s\r\n<p>año</p>\r\n'
        vieja = (jsp % "ISO-8859-1").encode("cp1252")
        for nombre, codificacion in (("windows-1252", "cp1252"), ("ISO-8859-15", "iso8859-15")):
            nueva = jsp % nombre
            self.formato(vieja, nueva.replace("\r\n", "\n").encode(), nueva.encode(codificacion))
        # Declararla sin haberla dicho antes
        nueva = meta % '<meta charset="windows-1252">'
        self.formato((meta % "").encode("cp1252"), BOM + nueva.encode(), nueva.encode("cp1252"))
        self.formato(BOM + (meta % "").encode(), BOM + nueva.encode(), nueva.encode("cp1252"))
        # Un original en ASCII no dice cuál usa, salvo que la declare
        self.formato((jsp % "ISO-8859-1").replace("año€", "").encode(), (jsp % "ISO-8859-1").encode(),
                     vieja)
        # Al revés: se declara UTF-8 y el editor sigue en Windows-1252
        self.formato(vieja, (jsp % "UTF-8").encode("cp1252"), (jsp % "UTF-8").encode())
        # Lo que no cabe en la nueva se pregunta, igual que siempre
        self.formato((meta % "").encode(), (nueva + "→").encode(), (nueva + "→").encode(), [("→", 3)])
        # Ya está en UTF-8 y lo dice: no se vuelve a convertir por una línea que coincida
        mezcla = b"<html>\r\n<p>\xc3\xb1</p>\r\n<p>\xf1</p>\r\n"
        buena = '<html><meta charset="utf-8">\r\n<p>ñ</p>\r\n<p>ñ</p>\r\n'.encode()
        self.formato(mezcla, buena, buena)

    def test_lo_que_no_se_sabe_leer_o_escribir_se_queda_como_en_la_copia(self):
        xml = '<?xml version="1.0" encoding="%s"?>\r\n<a>año</a>\r\n'
        vieja = (xml % "windows-1252").encode("cp1252")
        for nombre in ("UTF-16", "US-ASCII", "rot13", "inventada"):
            for codificacion in ("utf-8", "cp1252"):
                copia = (xml % nombre).encode(codificacion)
                self.formato(vieja, copia, copia)
        # Si no es UTF-8, puede estar ya en la que dice, y leerla como Windows-1252 la rompería
        polaco = '<?xml version="1.0" encoding="%s"?>\r\n<a>łódź</a>\r\n'
        dos = (polaco % "ISO-8859-2").encode("iso8859-2")
        self.formato(vieja, dos, dos)
        copia = (polaco % "UTF-8").encode("iso8859-2")
        self.formato(dos, copia, copia)

    def test_una_etiqueta_de_jsp_no_cambia_la_declaracion(self):
        """Con <% se dejaba de mirar el <meta>, y parecía que se había quitado."""
        pagina = '<html>\r\n<head><meta charset="windows-1252"></head>\r\n<p>Añadir</p>\r\n</html>\r\n'
        con_taglib = '<%@ taglib prefix="c" uri="c" %>\r\n' + pagina
        for una, otra in ((pagina, con_taglib), (con_taglib, pagina)):
            self.formato(una.encode("cp1252"), otra.replace("\r\n", "\n").encode(), otra.encode("cp1252"))
        # Y si la etiqueta trae la suya, esa es la que vale
        nueva = '<%@ page pageEncoding="UTF-8" %>\r\n' + pagina
        self.formato(pagina.encode("cp1252"), nueva.encode(), nueva.encode())

    def test_lo_que_parece_una_declaracion_pero_no_lo_es(self):
        java = 'class A { String s = "%s <meta charset=%s>"; } // año\n'
        self.formato((java % ("x", "windows-1252")).encode("cp1252"), (java % ("x", "utf-8")).encode(),
                     (java % ("x", "utf-8")).encode("cp1252"))
        # En un JSP, <meta> es de la página que genera, no del fichero
        jsp = '<%%@ page pageEncoding="windows-1252" %%>\n<meta charset="%s"> año\n'
        self.formato((jsp % "windows-1252").encode("cp1252"), (jsp % "utf-8").encode(),
                     (jsp % "utf-8").encode("cp1252"))

    def test_binarios_y_grandes_tal_cual(self):
        self.formato(b"PK\0\1\r\n", b"a\n", b"a\n")
        self.formato(b"a\r\n", b"PK\0\1\n", b"PK\0\1\n")
        grande, copia = (escribir(self.ruta(n), d * (MAX_BYTES_TEXTO // 2 + 1)) for n, d in
                         (("o", b"a\n"), ("c", b"a\r\n")))
        self.assertFalse(solo_cambia_el_formato(copia, grande))


class Devolver(CasoPuente):

    def setUp(self):
        super().setUp()
        self.copia = self.ruta("CopiaJAVA")

    def extraer(self, **ficheros):
        for nombre, datos in ficheros.items():
            escribir(self.original(nombre), datos)
        self.respuestas = ["aceptar"]
        self.hacer("extraer", self.formulario((self.ruta("src"), ".java")))
        self.dialogos.clear()

    def original(self, nombre):
        return self.ruta("src", "p", nombre + ".java")

    def copiado(self, nombre):
        return os.path.join(self.copia, nombre + ".java")

    def analizar(self):
        self.puente.entrar_carpetas("devolver", [self.copia])
        self.hacer("analizar_devolver")
        return self.estados()

    def filas(self):
        return {f["fichero"][:-5]: f for f in self.puente.ver_revision("devolver", "todos")["filas"]}

    def estados(self):
        return {n: f["estado"] for n, f in self.filas().items()}

    def devolver(self, *respuestas):
        self.respuestas = list(respuestas)
        self.dialogos.clear()
        return self.hacer("aplicar", "devolver")

    def deshacer(self, *respuestas):
        fila = next(f for f in self.puente.ver_historial({})["filas"] if f["deshacer"])
        self.respuestas = list(respuestas)
        return self.hacer("deshacer", fila["id"])

    def marcador(self):
        carpeta = self.puente._cfg.historial[0]["copia_seguridad"]
        with open(os.path.join(carpeta, MARCADOR_GUARDADO), encoding="utf-8") as f:
            return carpeta, json.load(f)["ficheros"]

    # Cada fila de la tabla: (original, copia, lo que tiene que quedar en los dos)
    CASOS = {
        "Utf8": ("// año\r\n".encode(), BOM + "// año 2\n".encode(), "// año 2\r\n".encode()),
        "Bom": (BOM + "// año\n".encode(), "// año 2\r\n".encode(), BOM + "// año 2\n".encode()),
        "Viejo": ("// año\r\n".encode("cp1252"), "// año 2\n".encode(), "// año 2\r\n".encode("cp1252")),
        "Ascii": (b"// a\r\n", "// año\n".encode(), "// año\r\n".encode()),
        "Mezclado": (b"// a\r\n//\n", b"// b\n//\n", b"// b\n//\n"),
        "Binario": (b"\0a\r\n", b"\0b\n", b"\0b\n"),
        "Igual": ("// año\r\n".encode("cp1252"), "// año 3\r\n".encode("cp1252"),
                  "// año 3\r\n".encode("cp1252")),
    }

    def preparar_casos(self):
        self.extraer(**{n: o for n, (o, _, _) in self.CASOS.items()})
        for nombre, (_, copia, _) in self.CASOS.items():
            escribir(self.copiado(nombre), copia)
        self.assertEqual(set(self.analizar().values()), {"cambiado"})

    def test_ida_y_vuelta(self):
        self.preparar_casos()
        self.assertTrue(self.devolver("aceptar"))
        self.assertIn("4 se han escrito con la codificación", self.dialogos[0]["texto"])
        origenes, huellas = leer_registro(self.copia)
        for nombre, (_, _, final) in self.CASOS.items():
            with self.subTest(nombre):
                self.assertEqual(leer(self.original(nombre)), final)
                self.assertEqual(leer(self.copiado(nombre)), final)
                fichero = nombre + ".java"
                self.assertEqual(huellas[fichero], huella_fichero(self.original(nombre)))
                if nombre != "Binario":
                    self.assertEqual(leer_base(self.copia, fichero, huellas[fichero]), final)
        carpeta, ficheros = self.marcador()
        self.assertEqual({f["nombre"][:-5] for f in ficheros if f.get("copia_previa")},
                         {"Utf8", "Bom", "Viejo", "Ascii"})
        self.assertEqual(len(os.listdir(os.path.join(carpeta, SUBCARPETA_COPIAS))), 4)
        self.assertEqual(set(self.estados().values()), {"devuelto"})
        self.assertEqual(set(self.analizar().values()), {"igual"})       # no vuelve a salir cambiado

        # Deshacer: nada tocado después, y los dos lados como antes, byte a byte
        self.assertTrue(self.deshacer("si", "aceptar"))
        for nombre, (original, copia, _) in self.CASOS.items():
            with self.subTest(nombre):
                self.assertEqual(leer(self.original(nombre)), original)
                self.assertEqual(leer(self.copiado(nombre)), copia)
        self.assertEqual(set(self.estados().values()), {"cambiado"})
        self.assertEqual(set(self.analizar().values()), {"cambiado"})

    def test_apagado_son_los_bytes_de_la_copia(self):
        self.preparar_casos()
        self.assertFalse(self.hacer("cambiar_ajuste", "respetar_formato", False)["ajustes"]["respetar_formato"])
        self.assertTrue(self.devolver("aceptar"))
        for nombre, (_, copia, _) in self.CASOS.items():
            self.assertEqual(leer(self.original(nombre)), copia, nombre)
            self.assertEqual(leer(self.copiado(nombre)), copia, nombre)
        self.assertFalse(any(f.get("copia_previa") for f in self.marcador()[1]))
        self.assertFalse(self.leer_config()["respetar_formato"])
        self.abrir_puente()
        self.assertFalse(self.puente.ajustes()["respetar_formato"])

    def test_si_solo_cambia_el_formato_no_hay_nada_que_devolver(self):
        self.extraer(A="// año\r\n".encode("cp1252"), B=b"b")
        escribir(self.copiado("A"), "// año\n".encode())
        self.assertEqual(self.analizar(), {"A": "solo_formato", "B": "igual"})
        vista = self.puente.ver_revision("devolver", "sin_cambios")
        self.assertEqual((len(vista["filas"]), vista["marcados"], vista["se_puede"]), (2, 0, False))
        self.assertIsNone(self.filas()["A"]["marcado"])
        self.assertEqual(cambios_sin_devolver(self.copia), (0, 0))
        self.assertEqual(cambios_sin_devolver(self.copia, respetar_formato=False), (1, 0))
        # Con el ajuste apagado, sí; y al encenderlo otra vez, no
        self.hacer("cambiar_ajuste", "respetar_formato", False)
        self.assertEqual((self.estados()["A"], self.filas()["A"]["marcado"]), ("cambiado", True))
        self.assertEqual(self.analizar()["A"], "cambiado")
        self.hacer("cambiar_ajuste", "respetar_formato", True)
        self.assertEqual((self.estados()["A"], self.filas()["A"]["marcado"]), ("solo_formato", None))

    # -- caracteres que no caben ---------------------------------------------------
    def no_caben(self):
        self.extraer(A="// año\r\n".encode("cp1252"), B=b"b\r\n")
        escribir(self.copiado("A"), "// año\n// a → b\n".encode())
        escribir(self.copiado("B"), b"c\n")
        self.analizar()

    def test_lo_que_no_cabe_en_utf8(self):
        self.no_caben()
        self.assertTrue(self.devolver("utf8", "aceptar"))
        self.assertIn("· A.java: «→» (línea 2)", self.dialogos[0]["texto"])
        self.assertEqual(self.dialogos[0]["defecto"], "resto")
        hecho = self.dialogos[1]["texto"]
        self.assertIn("1 se ha escrito con la codificación", hecho)      # B; A va en UTF-8
        self.assertIn("Ahora el original está en UTF-8:\nA.java", hecho)
        final = "// año\r\n// a → b\r\n".encode()
        self.assertEqual((leer(self.original("A")), leer(self.copiado("A"))), (final, final))
        self.assertEqual(leer(self.original("B")), b"c\r\n")
        self.assertTrue(self.deshacer("si", "aceptar"))
        self.assertEqual(leer(self.original("A")), "// año\r\n".encode("cp1252"))
        self.assertEqual(leer(self.copiado("A")), "// año\n// a → b\n".encode())

    def test_lo_que_no_cabe_se_puede_saltar_o_cancelar(self):
        self.no_caben()
        self.assertIsNone(self.devolver("cancelar"))
        self.assertEqual(leer(self.original("B")), b"b\r\n")
        self.assertTrue(self.devolver("resto", "aceptar"))
        self.assertEqual(leer(self.original("A")), "// año\r\n".encode("cp1252"))
        self.assertEqual(leer(self.original("B")), b"c\r\n")
        self.assertEqual(self.estados(), {"A": "cambiado", "B": "devuelto"})
        # Ya solo queda ese: no hay «los otros», y de serie no se toca
        self.assertIsNone(self.devolver(None))
        self.assertEqual(self.dialogos[0]["defecto"], "cancelar")
        # Haber dicho que sí una vez no vale para la siguiente
        self.assertEqual([b[0] for b in self.dialogos[0]["botones"]], ["utf8", "cancelar"])

    # -- que no se pierda nada -------------------------------------------------------
    def test_deshacer_no_pisa_lo_escrito_despues_en_la_copia(self):
        self.extraer(A="// año\r\n".encode("cp1252"))
        escribir(self.copiado("A"), "// año 2\n".encode())
        self.analizar()
        self.devolver("aceptar")
        escribir(self.copiado("A"), b"// sigo trabajando\r\n")
        self.assertTrue(self.deshacer("si", "aceptar"))
        self.assertEqual(leer(self.original("A")), "// año\r\n".encode("cp1252"))
        self.assertEqual(leer(self.copiado("A")), b"// sigo trabajando\r\n")

    def test_deshacer_no_recrea_una_copia_borrada(self):
        self.extraer(A=b"a\r\n")
        escribir(self.copiado("A"), b"b\n")
        self.analizar()
        self.devolver("aceptar")
        os.remove(self.copiado("A"))
        self.assertTrue(self.deshacer("si", "aceptar"))
        self.assertEqual(leer(self.original("A")), b"a\r\n")
        self.assertFalse(os.path.exists(self.copiado("A")))

    def test_si_no_se_puede_escribir_en_la_copia(self):
        self.extraer(A="// año\r\n".encode("cp1252"))
        escribir(self.copiado("A"), "// año 2\n".encode())
        self.analizar()
        atomica = aplicar.escritura_atomica

        def falla(ruta):
            if ruta == self.copiado("A"):
                raise PermissionError("abierta en otro programa")
            return atomica(ruta)
        with mock.patch.object(aplicar, "escritura_atomica", falla):
            self.assertTrue(self.devolver("aceptar"))
        self.assertIn("su copia sigue como estaba", self.dialogos[0]["texto"])
        self.assertEqual(leer(self.original("A")), "// año 2\r\n".encode("cp1252"))
        self.assertEqual(leer(self.copiado("A")), "// año 2\n".encode())
        self.assertEqual(self.analizar(), {"A": "solo_formato"})
        self.assertTrue(self.deshacer("si", "aceptar"))
        self.assertEqual(leer(self.original("A")), "// año\r\n".encode("cp1252"))
        self.assertEqual(leer(self.copiado("A")), "// año 2\n".encode())

    def test_lo_guardado_en_la_copia_mientras_se_devuelve_no_se_pisa(self):
        self.extraer(A=b"a\r\n")
        escribir(self.copiado("A"), b"b\n")
        self.analizar()
        de_verdad = aplicar._escribir_original

        def y_mientras(fila):
            de_verdad(fila)
            escribir(self.copiado("A"), b"c\n")
        with mock.patch.object(aplicar, "_escribir_original", y_mientras):
            self.assertTrue(self.devolver("aceptar"))
        self.assertEqual((leer(self.original("A")), leer(self.copiado("A"))), (b"b\r\n", b"c\n"))
        self.assertEqual(self.analizar(), {"A": "cambiado"})

    def test_dos_copias_con_el_mismo_nombre(self):
        self.extraer(A=b"a\r\n")
        otra = self.ruta("otra", "A.java")
        self.respuestas = ["aceptar"]
        self.hacer("extraer", self.formulario((self.ruta("src"), ".java"), nombre_carpeta="otra"))
        escribir(self.ruta("src2", "A.java"), b"z\r\n")
        escribir(self.copiado("A"), b"b\n")
        escribir(otra, b"c\n")
        self.puente.entrar_carpetas("devolver", [self.copia, self.ruta("otra")])
        self.hacer("analizar_devolver")
        fila = next(f for f in self.puente._revisiones["devolver"].filas if f["local"] == otra)
        self.ventana.elegida = self.ruta("src2", "A.java")       # cada una, a su original
        self.hacer("elegir_original", "devolver", fila["id"])
        self.puente.marcar("devolver", fila["id"], True)
        self.devolver(*(["si"] if fila["estado"] == "conflicto" else []), "aceptar")
        self.assertEqual((leer(self.original("A")), leer(self.ventana.elegida)), (b"b\r\n", b"c\r\n"))
        self.assertTrue(self.deshacer("si", "aceptar"))
        self.assertEqual((leer(self.copiado("A")), leer(otra)), (b"b\n", b"c\n"))

    def test_conserva_la_fecha_de_la_copia(self):
        self.extraer(A=b"a\r\n")
        escribir(self.copiado("A"), b"b\n")
        os.utime(self.copiado("A"), (1_600_000_000, 1_600_000_000))
        self.analizar()
        self.devolver("aceptar")
        self.assertEqual(int(os.stat(self.original("A")).st_mtime), 1_600_000_000)

    def test_crear_y_actualizar_no_cambian_nada(self):
        self.extraer(A="// año\r\n".encode("cp1252"), B=b"b\r\n")
        escribir(self.copiado("A"), "// año\n".encode())
        os.remove(self.original("A"))
        self.assertEqual(self.analizar()["A"], "crear")
        self.puente.marcar("devolver", self.filas()["A"]["id"], True)
        self.devolver("crear", "aceptar")
        self.assertEqual(leer(self.original("A")), "// año\n".encode())
        # Actualizar trae el original tal cual, también si solo cambia el formato
        self.hacer("cambiar_ajuste", "raiz_nueva", self.ruta("src"))
        escribir(self.original("B"), b"b\n")
        self.puente.entrar_carpetas("actualizar", [self.copia])
        self.hacer("analizar_actualizar")
        self.respuestas = ["aceptar"]
        self.hacer("aplicar", "actualizar")
        self.assertEqual(leer(self.copiado("B")), b"b\n")
