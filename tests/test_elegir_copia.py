"""Varias copias que van al mismo original: elegir una, y lo que pasa con las demás."""

import json
import os
from unittest import mock

from extractj import registro, revision
from extractj.registro import REGISTRO_ORIGENES, huella_fichero, leer_registro_completo
from extractj.revision import cambios_sin_devolver
from tests.comun import PROGRAMA, CasoPuente, escribir, leer


class ElegirCopia(CasoPuente):
    """El mismo árbol extraído en varias carpetas, con A.java editado en cada una."""

    def setUp(self):
        super().setUp()
        self.src = self.ruta("src")
        for nombre in ("A", "B"):
            escribir(self.original(nombre), "package p;\nclass %s {}\n" % nombre)
        self.copias = []
        for nombre in ("Una", "Dos"):
            self.otra_copia(nombre)

    def original(self, nombre="A"):
        return self.ruta("src", "p", nombre + ".java")

    def otra_copia(self, nombre):
        self.respuestas = ["aceptar"]
        self.hacer("extraer", self.formulario((self.src, ".java"), nombre_carpeta=nombre))
        self.copias.append(self.ruta(nombre))
        self.editar(nombre, "de " + nombre)

    def editar(self, copia, texto, nombre="A.java"):
        escribir(self.ruta(copia, nombre), "package p;\n%s\n" % texto)

    def analizar(self, *copias):
        self.puente.entrar_carpetas("devolver", [self.ruta(c) for c in copias] or self.copias)
        self.hacer("analizar_devolver")
        return self.vista()

    def vista(self, pestana="todos"):
        return self.puente.ver_revision("devolver", pestana)

    def suyas(self, pestana="todos"):
        return {f["carpeta"]: f for f in self.vista(pestana)["filas"] if f["fichero"] == "A.java"}

    def estados(self):
        return {c: f["estado"] for c, f in self.suyas().items()}

    def marcadas(self):
        return {c for c, f in self.suyas().items() if f["marcado"]}

    def marcar(self, copia, valor=True):
        return self.puente.marcar("devolver", self.suyas()[copia]["id"], valor)

    def devolver(self, copia, *antes):
        self.marcar(copia)
        self.respuestas = [*antes, "aceptar"]
        self.hacer("aplicar", "devolver")

    def deshacer(self):
        fila = next(f for f in self.puente.ver_historial({})["filas"]
                    if f["tipo"].startswith("Devolución") and f["deshacer"])
        self.respuestas = ["si", "aceptar"]
        self.assertTrue(self.hacer("deshacer", fila["id"]))

    def no_elegidas(self, copia):
        return leer_registro_completo(self.ruta(copia))["no_elegidas"]

    def tener_en_cuenta(self, copia):
        return self.puente.tener_en_cuenta([self.suyas()[copia]["id"]])

    # -- el grupo ------------------------------------------------------------------------
    def test_salen_juntas_y_sin_elegir_ninguna(self):
        self.otra_copia("Tres")
        r = self.analizar()
        self.assertEqual([(f["fichero"], f["carpeta"]) for f in r["filas"][:3]],
                         [("A.java", "Una"), ("A.java", "Dos"), ("A.java", "Tres")])
        grupos = [f["grupo"] for f in r["filas"][:3]]
        self.assertEqual({(g["id"], g["titulo"]) for g in grupos},
                         {(r["filas"][0]["id"], "A.java · 3 copias")})
        self.assertEqual([g["copia"] for g in grupos], ["Una", "Dos", "Tres"])
        for g in grupos:
            self.assertRegex(g["fecha"], r"^\d\d/\d\d/\d{4} \d\d:\d\d$")
        self.assertEqual((r["marcados"], r["sin_elegir"]), (0, 1))
        self.assertIn("A.java", r["franja"])
        self.assertFalse(any("grupo" in f for f in r["filas"][3:]))

    def test_juntas_tambien_si_el_orden_las_separa(self):
        escribir(self.original(), "package p;\nha cambiado el original\n")
        self.editar("Dos", "de Dos", "B.java")
        self.analizar("Una", "Dos")
        self.hacer("cambiar_ajuste", "raiz_nueva", self.src)
        os.remove(self.ruta("Una", REGISTRO_ORIGENES))               # la de Una sale sin referencia
        self.puente.guardar_interfaz({"orden": {**self.puente._cfg.interfaz["orden"], "devolver": {
            "columna": "estado", "inverso": False}}})
        filas = [(f["fichero"], f["estado"]) for f in self.analizar("Una", "Dos")["filas"]]
        self.assertEqual(filas[:3], [("A.java", "conflicto"), ("A.java", "sin_referencia"),
                                     ("B.java", "cambiado")])

    def test_dos_carpetas_que_se_llaman_igual_se_distinguen(self):
        for donde in ("x", "y"):
            os.makedirs(self.ruta(donde))
            self.respuestas = ["aceptar"]
            self.hacer("extraer", self.formulario((self.src, ".java"), nombre_carpeta="Igual",
                                                  destino=self.ruta(donde)))
            self.editar(os.path.join(donde, "Igual"), "de " + donde)
        r = self.analizar(os.path.join("x", "Igual"), os.path.join("y", "Igual"))
        self.assertEqual([f["grupo"]["copia"] for f in r["filas"][:2]],
                         [self.ruta("x", "Igual"), self.ruta("y", "Igual")])

    def test_elegir_una_quita_las_demas(self):
        self.otra_copia("Tres")
        self.analizar()
        for copia in ("Una", "Dos", "Tres", "Dos"):
            r = self.marcar(copia)
            self.assertEqual(self.marcadas(), {copia})
            self.assertEqual((r["marcados"], r["sin_elegir"], r["franja"]), (1, 0, ""))
        r = self.marcar("Dos", False)                                # y se puede volver a ninguna
        self.assertEqual((self.marcadas(), r["sin_elegir"]), (set(), 1))
        self.puente.marcar_visibles("devolver", "todos", True)       # «Marcar cambiados» no elige
        self.assertEqual(self.marcadas(), set())
        self.marcar("Una")
        self.puente.marcar_visibles("devolver", "todos", True)       # ni quita lo elegido
        self.assertEqual(self.marcadas(), {"Una"})

    def test_quitar_la_carpeta_de_la_otra_deshace_el_grupo(self):
        self.analizar()
        self.puente.activar_carpeta("devolver", self.ruta("Dos"), False)
        fila = self.suyas()["Una"]
        self.assertEqual((fila["marcado"], fila["choca"], "grupo" in fila), (True, "", False))

    def test_lo_que_queda_sin_elegir_se_dice_y_no_estorba(self):
        self.editar("Una", "nuevo", "B.java")
        self.assertEqual(self.analizar()["marcados"], 1)
        self.respuestas = ["aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertIn("no has elegido ninguna. Sigue pendiente:\n· A.java", self.dialogos[-1]["texto"])
        self.assertEqual(leer(self.original("B")), b"package p;\nnuevo\n")
        self.assertEqual(leer(self.original()), b"package p;\nclass A {}\n")
        self.assertEqual(self.estados(), {"Una": "cambiado", "Dos": "cambiado"})
        self.assertEqual((self.no_elegidas("Una"), self.no_elegidas("Dos")), ({}, {}))

    def test_iguales_no_forman_grupo(self):
        self.editar("Dos", "de Una")
        r = self.analizar()
        self.assertEqual((r["marcados"], r["franja"], r["sin_elegir"]), (2, "", 0))
        self.assertFalse(any("grupo" in f for f in r["filas"]))

    # -- comparar ------------------------------------------------------------------------
    def comparar(self, copia, modo="actual", vista=""):
        return self.hacer("diferencias", "devolver", self.suyas()[copia]["id"], modo, False, vista)

    def test_comparar_con_el_original_o_con_la_otra(self):
        self.analizar()
        r = self.comparar("Dos")
        self.assertEqual((r["modos"], r["titulos"]), (None, ["Original", "Copia"]))
        (modo, texto, ayuda), = r["copias"]
        self.assertEqual((texto, self.ruta("Una", "A.java") in ayuda), ("Con la otra copia", True))
        otra = self.comparar("Dos", modo, r["clave"])
        self.assertEqual(otra["modo"], modo)
        self.assertEqual(otra["titulos"], ["La copia de Una", "Esta copia, la de Dos"])
        self.assertEqual(otra["renglones"][1][2:4], ["de Una", "de Dos"])
        self.assertTrue(self.comparar("Dos", modo, otra["clave"])["igual"])
        self.assertEqual(self.comparar("Dos", "copia:99999")["modo"], "actual")   # ya no está

    def test_comparar_con_tres_y_en_conflicto(self):
        self.otra_copia("Tres")
        escribir(self.original(), "package p;\ntocado\n")
        self.analizar()
        r = self.comparar("Una")
        self.assertEqual([c[1] for c in r["copias"]], ["Con Dos", "Con Tres"])
        self.assertEqual(r["modos"], {"base": True})
        self.assertEqual(self.comparar("Una", "tuyo")["titulos"], ["Como se extrajo", "Tu copia"])
        self.assertEqual(self.comparar("Una", r["copias"][1][0])["titulos"][0], "La copia de Tres")
        self.assertEqual(self.comparar("Una", "copia:99999")["titulos"], ["Original", "Copia"])

    def test_comparar_las_que_se_iban_a_crear(self):
        os.remove(self.original())
        self.analizar()
        r = self.comparar("Una")
        self.assertIn("no existe", r["mensaje"].lower())
        otra = self.comparar("Una", r["copias"][0][0])
        self.assertEqual(otra["titulos"], ["La copia de Dos", "Esta copia, la de Una"])
        self.assertTrue(otra["renglones"])

    # -- «No elegida» --------------------------------------------------------------------
    def test_al_devolver_una_las_demas_quedan_como_no_elegidas(self):
        self.otra_copia("Tres")
        self.analizar()
        self.marcar("Dos")
        self.assertEqual(self.no_elegidas("Una"), {})                # antes de devolver, nada
        self.devolver("Dos")
        self.assertNotIn("no has elegido", self.dialogos[-1]["texto"])
        self.assertEqual(self.estados(), {"Una": "no_elegida", "Dos": "devuelto", "Tres": "no_elegida"})
        self.assertEqual(leer(self.original()), b"package p;\nde Dos\n")
        for copia in ("Una", "Tres"):                                # la copia, ni tocarla
            self.assertEqual(leer(self.ruta(copia, "A.java")).decode(), "package p;\nde %s\n" % copia)
            self.assertEqual(self.no_elegidas(copia)["A.java"]["original"], self.original())
        self.assertEqual(self.no_elegidas("Dos"), {})
        r = self.vista()
        self.assertEqual((r["franja"], r["marcados"], r["cuentas"]["pendientes"]), ("", 0, 0))
        self.assertEqual(set(self.suyas("sin_cambios")), {"Una", "Tres"})
        fila = self.suyas()["Una"]
        self.assertEqual((fila["tono"], fila["marcado"], fila["choca"]), ("normal", None, ""))
        # Se recuerda entre análisis y entre sesiones
        self.analizar()
        self.assertEqual(self.estados(), {"Una": "no_elegida", "Dos": "igual", "Tres": "no_elegida"})
        self.abrir_puente()
        self.analizar()
        self.assertEqual(self.estados()["Una"], "no_elegida")

    def test_si_se_vuelve_a_editar_deja_de_valer(self):
        self.analizar()
        self.devolver("Dos")
        self.editar("Una", "otra idea")
        r = self.analizar()
        self.assertEqual(self.estados(), {"Una": "conflicto", "Dos": "igual"})
        self.assertEqual(r["marcados"], 0)
        # Y se puede devolver: entonces ya no queda apuntada
        self.devolver("Una", "si")
        self.assertEqual(self.estados()["Una"], "devuelto")
        self.assertEqual(self.no_elegidas("Una"), {})

    def test_lo_editado_despues_de_analizar_no_se_descarta(self):
        self.analizar()
        self.editar("Una", "guardado sin volver a analizar")
        self.devolver("Dos")
        self.assertEqual(self.estados(), {"Una": "conflicto", "Dos": "devuelto"})
        self.assertEqual(self.no_elegidas("Una"), {})

    def test_volver_a_tener_en_cuenta(self):
        self.analizar()
        self.devolver("Dos")
        r = self.tener_en_cuenta("Una")
        self.assertEqual((r["error"], r["cuentas"]["pendientes"]), ("", 1))
        self.assertEqual((self.estados()["Una"], self.no_elegidas("Una")), ("conflicto", {}))
        self.analizar()
        self.assertEqual(self.estados()["Una"], "conflicto")
        # A quien no se descartó no le pasa nada
        self.tener_en_cuenta("Dos")
        self.assertEqual(self.estados(), {"Una": "conflicto", "Dos": "igual"})

    def test_elegirle_el_original_tambien_la_recupera(self):
        self.analizar()
        self.devolver("Dos")
        self.ventana.elegida = self.original()
        self.assertTrue(self.hacer("elegir_original", "devolver", self.suyas()["Una"]["id"]))
        self.assertEqual((self.estados()["Una"], self.no_elegidas("Una")), ("conflicto", {}))

    def test_al_deshacer_vuelven_todas(self):
        self.otra_copia("Tres")
        self.analizar()
        self.devolver("Dos")
        self.deshacer()
        for analisis in (False, True):
            if analisis:
                self.analizar()
            self.assertEqual(set(self.estados().values()), {"cambiado"})
            r = self.vista()
            self.assertEqual((r["marcados"], r["sin_elegir"]), (0, 1))
            self.assertEqual(len([f for f in r["filas"] if "grupo" in f]), 3)
        self.assertEqual([self.no_elegidas(c) for c in ("Una", "Dos", "Tres")], [{}] * 3)
        self.devolver("Tres")                                        # y se puede elegir otra
        self.assertEqual(self.estados(), {"Una": "no_elegida", "Dos": "no_elegida", "Tres": "devuelto"})

    def test_deshacer_una_no_recupera_lo_descartado_por_otra(self):
        self.analizar()
        self.devolver("Dos")
        self.editar("Dos", "segunda vuelta")
        self.analizar("Dos")
        self.devolver("Dos")                                         # aquí no se descarta a nadie
        self.deshacer()
        self.analizar()
        self.assertEqual(self.estados(), {"Una": "no_elegida", "Dos": "cambiado"})

    def test_las_que_se_iban_a_crear(self):
        os.remove(self.original())
        self.analizar()
        self.assertEqual(self.vista()["sin_elegir"], 1)
        self.devolver("Una", "crear")
        self.assertEqual(self.estados(), {"Una": "creado", "Dos": "no_elegida"})
        self.deshacer()
        self.assertFalse(os.path.exists(self.original()))
        self.assertEqual(self.estados(), {"Una": "crear", "Dos": "crear"})
        self.devolver("Una", "crear")
        os.remove(self.original())                   # la descartada puede ser lo único que queda
        self.analizar("Dos")
        self.assertEqual(self.estados(), {"Dos": "crear"})

    def test_solo_vale_para_ese_original(self):
        self.analizar()
        self.devolver("Dos")
        otro = escribir(self.ruta("src", "q", "A.java"), "package q;\n")
        ruta = self.ruta("Una", REGISTRO_ORIGENES)
        datos = json.loads(leer(ruta))
        datos["origenes"]["A.java"] = otro
        escribir(ruta, json.dumps(datos))
        self.analizar("Una")
        self.assertEqual(self.estados(), {"Una": "conflicto"})

    def test_sin_registro_tambien_se_recuerda(self):
        """Una carpeta hecha a mano: se busca el original, y no hay con qué saber qué ha cambiado."""
        self.hacer("cambiar_ajuste", "raiz_nueva", self.src)
        self.editar("Mano", "a mano")
        self.analizar("Mano", "Dos")
        self.assertEqual(self.estados(), {"Mano": "sin_referencia", "Dos": "cambiado"})
        self.devolver("Dos")
        self.analizar("Mano", "Dos")
        self.assertEqual(self.estados(), {"Mano": "no_elegida", "Dos": "igual"})
        registro = leer_registro_completo(self.ruta("Mano"))
        self.assertTrue(registro["preexistente"])
        self.assertEqual(cambios_sin_devolver(self.ruta("Mano")), (1, 0))
        self.assertEqual(cambios_sin_devolver(self.ruta("Mano"), no_elegidas=False), (0, 0))

    def test_deshacer_otra_devolucion_no_elige_por_el_usuario(self):
        """Las dos copias siguen en la lista, en conflicto con lo que devolvió la tercera. Al
        deshacerla vuelven a ser cambios normales, que se marcan solos: en un grupo, no."""
        self.otra_copia("Tres")
        self.analizar("Tres")
        self.devolver("Tres")
        self.analizar("Una", "Dos")
        self.assertEqual(self.estados(), {"Una": "conflicto", "Dos": "conflicto"})
        for elegida in ("", "Una"):                                  # tampoco si ya había una elegida
            if elegida:
                self.analizar("Tres")
                self.devolver("Tres")
                self.analizar("Una", "Dos")
                self.marcar(elegida)
            self.deshacer()
            self.assertEqual(self.estados(), {"Una": "cambiado", "Dos": "cambiado"})
            r = self.vista()
            self.assertEqual((self.marcadas(), r["marcados"], r["sin_elegir"]), (set(), 0, 1))
            self.assertIn("A.java", r["franja"])
        self.devolver("Una")
        self.assertEqual(self.estados(), {"Una": "devuelto", "Dos": "no_elegida"})

    def test_si_al_deshacer_no_se_puede_recuperar_se_dice(self):
        real = registro.escritura_atomica

        def en_uso(ruta, *resto):
            if os.path.dirname(ruta) == self.ruta("Una"):
                raise PermissionError("en uso")
            return real(ruta, *resto)
        self.analizar()
        self.devolver("Dos")
        with mock.patch.object(registro, "escritura_atomica", en_uso):
            self.deshacer()
        self.assertIn("Volver a tener en cuenta:\n· A.java (Una)", self.dialogos[-1]["texto"])
        self.assertEqual(leer(self.original()), b"package p;\nclass A {}\n")
        self.assertEqual(self.estados(), {"Una": "no_elegida", "Dos": "cambiado"})
        self.tener_en_cuenta("Una")                                  # y es verdad que se puede
        self.assertEqual(self.estados(), {"Una": "cambiado", "Dos": "cambiado"})
        self.assertEqual((self.marcadas(), self.vista()["sin_elegir"]), (set(), 1))

    # -- que no se pierda ----------------------------------------------------------------
    def test_no_marca_el_reciente_pero_avisa_antes_de_vaciar(self):
        self.analizar()
        self.devolver("Dos")
        una = self.ruta("Una")
        self.assertEqual(cambios_sin_devolver(una), (1, 0))
        self.hacer("revisar_recientes", [una, self.ruta("Dos")])
        self.assertIsNone(self.puente._marca(una))
        # La carpeta se iba a vaciar para extraer otra vez
        self.respuestas = ["cancelar"]
        self.hacer("extraer", self.formulario((self.src, ".java"), nombre_carpeta="Una"))
        self.assertIn("1 fichero modificado", self.dialogos[-1]["texto"])
        self.assertEqual(leer(self.ruta("Una", "A.java")), b"package p;\nde Una\n")
        # Al editarla deja de valer, y vuelve la marca
        self.editar("Una", "otra idea")
        self.hacer("revisar_recientes", [una])
        self.assertEqual(self.puente._marca(una)["n"], 1)

    def test_avisa_antes_de_actualizarla(self):
        self.analizar()
        self.devolver("Dos")
        self.puente.entrar_carpetas("actualizar", [self.ruta("Una")])
        self.hacer("analizar_actualizar")
        self.respuestas = ["cancelar"]
        self.assertIsNone(self.hacer("aplicar", "actualizar"))
        self.assertIn("A.java", self.dialogos[-1]["texto"])
        self.respuestas = ["todas", "aceptar"]                       # y con permiso, ya no es la descartada
        self.hacer("aplicar", "actualizar")
        self.assertEqual(self.no_elegidas("Una"), {})
        self.assertEqual(cambios_sin_devolver(self.ruta("Una")), (0, 0))

    def test_al_extraer_encima_se_avisa_y_se_puede_mantener(self):
        self.hacer("cambiar_ajuste", "raiz_nueva", self.src)
        self.editar("Mano", "a mano")
        self.analizar("Mano", "Dos")
        self.devolver("Dos")
        for decision, quedan in (("mantener", ["A.java"]), ("sustituir", [])):
            self.respuestas = ["extraer", lambda d: [decision] * len(d["colisiones"]), "aceptar"]
            self.hacer("extraer", self.formulario((self.src, ".java"), nombre_carpeta="Mano"))
            self.assertEqual(list(self.no_elegidas("Mano")), quedan, decision)
            self.assertEqual("a mano" in leer(self.ruta("Mano", "A.java")).decode(), bool(quedan))
        self.assertIn("a mano", "".join(                             # y lo sustituido, guardado
            leer(os.path.join(c, f)).decode() for c, _, fs in os.walk(PROGRAMA) for f in fs
            if f == "A.java" and "_sustituidos" in c))

    def test_uno_nuevo_no_elegido_tambien_cuenta(self):
        """No venía de la extracción: el registro no tiene su huella, solo su original."""
        for copia in ("Una", "Dos"):
            escribir(self.ruta(copia, "notas.xml"), "<%s/>" % copia)
        self.analizar()
        quienes = [f["id"] for f in self.vista()["filas"] if f["fichero"] == "notas.xml"]
        self.ventana.elegida = self.src
        self.assertTrue(self.hacer("elegir_carpeta_para", quienes))
        self.puente.marcar("devolver", quienes[0], True)
        self.respuestas = ["crear", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(leer(self.ruta("src", "notas.xml")), b"<Una/>")
        self.analizar()
        self.assertEqual({f["carpeta"]: f["estado"] for f in self.vista()["filas"]
                          if f["fichero"] == "notas.xml"}, {"Una": "igual", "Dos": "no_elegida"})
        dos = self.ruta("Dos")
        self.assertEqual(cambios_sin_devolver(dos), (2, 0))          # y el A.java pendiente
        # Ni con huella ni sin ella: lo que no se puede leer no se da por igual
        for nombre in ("notas.xml", "A.java"):
            with mock.patch.object(revision, "huella_fichero", lambda ruta, malo=nombre: None
                                   if os.path.basename(ruta) == malo else huella_fichero(ruta)):
                self.assertEqual(cambios_sin_devolver(dos), (2, 0), nombre)

    # -- el registro ---------------------------------------------------------------------
    def test_un_registro_de_antes_se_lee_y_se_escribe_igual(self):
        ruta = self.ruta("Una", REGISTRO_ORIGENES)
        datos = json.loads(leer(ruta))
        self.assertEqual((datos["version"], datos.pop("no_elegidas")), (5, {}))
        datos["version"] = 4
        escribir(ruta, json.dumps(datos))
        self.assertEqual(self.no_elegidas("Una"), {})
        self.analizar()
        self.devolver("Dos")
        nuevos = json.loads(leer(ruta))
        for clave in ("origenes", "huellas", "ramas", "raices", "carpeta_preexistente"):
            self.assertEqual(nuevos[clave], datos[clave], clave)
        self.assertEqual((nuevos["version"], list(nuevos["no_elegidas"])), (5, ["A.java"]))

    def test_un_registro_que_no_se_puede_leer_no_se_pisa(self):
        """Escribir uno nuevo encima perdería los originales y las huellas de los demás."""
        ruta = self.ruta("Una", REGISTRO_ORIGENES)
        self.analizar()
        escribir(ruta, "{a medias")
        self.devolver("Dos")
        self.assertEqual(leer(ruta), b"{a medias")
        self.assertIn("no se puede leer", self.dialogos[-1]["texto"])
        self.assertEqual(leer(self.original()), b"package p;\nde Dos\n")
        self.assertEqual(leer(self.ruta("Una", "A.java")), b"package p;\nde Una\n")

    def test_un_registro_estropeado_no_descarta_nada(self):
        ruta = self.ruta("Una", REGISTRO_ORIGENES)
        for malo in ([], "x", {"A.java": 3}, {"A.java": {"huella": "x"}},
                     {"A.java": {"huella": 1, "original": 2}}):
            datos = json.loads(leer(ruta))
            datos["no_elegidas"] = malo
            escribir(ruta, json.dumps(datos))
            self.assertEqual(self.no_elegidas("Una"), {})
        self.analizar()
        self.assertEqual(self.estados()["Una"], "cambiado")
