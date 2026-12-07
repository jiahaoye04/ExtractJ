import hashlib
import json
import os
import shutil
import stat
from unittest import mock

from extractj.extraccion import CARPETA_SUSTITUIDOS, extraer_encima, planificar_encima
from extractj.registro import (
    REGISTRO_ORIGENES, SUFIJO_TEMPORAL, actualizar_base, es_preexistente,
    escribir_registro_origenes, leer_base, leer_contenido_guardado, leer_registro,
    leer_registro_completo,
)
from extractj.revision import analizar_devolucion, devoluciones_sobrantes, limpiar_devoluciones
from tests.comun import CasoTemporal, escribir, leer


def sha(texto):
    return hashlib.sha1(texto.encode("utf-8")).hexdigest()


def foto(carpeta):
    """{nombre: contenido} de todo lo que hay en una carpeta."""
    return {n: leer(os.path.join(carpeta, n)) for n in os.listdir(carpeta)
            if os.path.isfile(os.path.join(carpeta, n))}


class Propiedad(CasoTemporal):
    """Que carpetas se pueden vaciar y cuales no."""

    def registro_viejo(self, nombre):
        carpeta = self.ruta(nombre)
        escribir(os.path.join(carpeta, REGISTRO_ORIGENES), json.dumps({
            "programa": "ExtractJ", "version": 2, "origenes": {"A.java": "x"},
            "huellas": {"A.java": "h"}}))
        return carpeta

    def test_sin_registro_es_del_usuario(self):
        os.makedirs(self.ruta("CopiaJAVA"))
        self.assertTrue(es_preexistente(self.ruta("CopiaJAVA")))
        escribir(self.ruta("CopiaJAVA", REGISTRO_ORIGENES), "{roto")
        self.assertTrue(es_preexistente(self.ruta("CopiaJAVA")))

    def test_registro_de_la_2x(self):
        for nombre in ("CopiaJAVA", "CopiaMIXTO", "CopiaTODO", "copiajsp"):
            self.assertFalse(es_preexistente(self.registro_viejo(nombre)), nombre)
        # Actualizar carpeta tambien dejaba registro en la Constante.
        for nombre in ("ConstanteJAVA", "Copia", "CopiaDeSeguridad"):
            self.assertTrue(es_preexistente(self.registro_viejo(nombre)), nombre)

    def test_el_campo_no_se_pierde(self):
        carpeta = self.ruta("CopiaJAVA")
        os.makedirs(carpeta)
        escribir_registro_origenes(carpeta, {"A": "x"}, {"A": "h"}, {"A": "master"},
                                      preexistente=True)
        escribir_registro_origenes(carpeta, {"A": "x", "B": "y"})
        registro = leer_registro_completo(carpeta)
        self.assertTrue(registro["preexistente"])
        self.assertEqual((registro["huellas"], registro["ramas"]),
                         ({"A": "h"}, {"A": "master"}))

    def test_actualizar_una_hecha_a_mano(self):
        carpeta = self.ruta("CopiaJAVA")
        os.makedirs(carpeta)
        escribir_registro_origenes(carpeta, {"A": "x"}, {"A": "h"})
        self.assertTrue(es_preexistente(carpeta))


class Encima(CasoTemporal):

    def setUp(self):
        super().setUp()
        self.destino, self.almacen = self.ruta("ConstanteJAVA"), self.ruta("almacen")
        self.nuevo = escribir(self.ruta("src", "Nuevo.java"), "nuevo")
        self.igual = escribir(self.ruta("src", "Igual.java"), "igual")
        self.choca = escribir(self.ruta("src", "choca.java"), "del origen")
        self.otro = escribir(self.ruta("src", "Otro.java"), "otro del origen")
        for nombre, texto in (("Igual.java", "igual"), ("Choca.java", "a mano"),
                              ("Otro.java", "otro a mano"), ("Suelto.java", "suelto")):
            escribir(os.path.join(self.destino, nombre), texto)

    def plan(self, **decisiones):
        plan = planificar_encima([self.nuevo, self.igual, self.choca, self.otro],
                                    self.destino)
        for item in plan:
            if item["accion"] == "colision":
                item["accion"] = decisiones.get(item["nombre"].split(".")[0], "sustituir")
        return plan

    def test_plan(self):
        plan = planificar_encima([self.nuevo, self.igual, self.choca, self.otro],
                                    self.destino)
        self.assertEqual([(i["nombre"], i["accion"]) for i in plan],
                         [("Nuevo.java", "copiar"), ("Igual.java", "identico"),
                          ("Choca.java", "colision"), ("Otro.java", "colision")])

    def test_plan_repetidos_y_carpeta_con_el_mismo_nombre(self):
        b = escribir(self.ruta("src2", "Nuevo.java"), "segundo")
        os.makedirs(os.path.join(self.destino, "Nuevo_1.java"))
        plan = planificar_encima([self.nuevo, b], self.destino)
        self.assertEqual([(i["nombre"], i["accion"]) for i in plan],
                         [("Nuevo.java", "copiar"), ("Nuevo_1.java", "imposible")])

    def test_copia_sustituye_y_no_borra(self):
        r = extraer_encima(self.plan(Otro="mantener"), self.destino, self.almacen)
        self.assertEqual([len(r[c]) for c in ("nuevos", "sustituidos", "identicos",
                                              "mantenidos", "fallidos")], [1, 1, 1, 1, 0])
        contenido = foto(self.destino)
        self.assertEqual(contenido["Nuevo.java"], b"nuevo")
        self.assertEqual(contenido["Choca.java"], b"del origen")
        self.assertEqual(contenido["Otro.java"], b"otro a mano")
        self.assertEqual(contenido["Suelto.java"], b"suelto")
        self.assertEqual(leer(os.path.join(r["copia"], "Choca.java")), b"a mano")
        self.assertEqual(leer_contenido_guardado(r["copia"])["tipo"], "sustitucion")

        registro = leer_registro_completo(self.destino)
        self.assertTrue(registro["preexistente"])
        self.assertEqual(registro["origenes"]["Choca.java"], self.choca)
        self.assertEqual(registro["huellas"], {"Nuevo.java": sha("nuevo"),
                                               "Igual.java": sha("igual"),
                                               "Choca.java": sha("del origen")})
        self.assertIn("Otro.java", registro["origenes"])      # sin huella: sin referencia
        self.assertEqual(leer_base(self.destino, "Igual.java", sha("igual")), b"igual")
        self.assertFalse([n for n in contenido if n.endswith(SUFIJO_TEMPORAL)])

    def test_registro_y_base_se_fusionan(self):
        suelto = os.path.join(self.destino, "Suelto.java")
        escribir_registro_origenes(self.destino, {"Suelto.java": "x"},
                                      {"Suelto.java": sha("suelto")})
        actualizar_base(self.destino, {"Suelto.java": suelto})
        extraer_encima(self.plan(), self.destino, self.almacen)
        self.assertEqual(leer_registro(self.destino)[1]["Suelto.java"], sha("suelto"))
        self.assertEqual(leer_base(self.destino, "Suelto.java", sha("suelto")), b"suelto")

    def cancelar_tras(self, veces):
        cuenta = [0]

        def cancelar():
            cuenta[0] += 1
            return cuenta[0] > veces
        return cancelar

    def test_cancelar_lo_deja_todo_como_estaba(self):
        extraer_encima(self.plan(Choca="mantener", Otro="mantener"), self.destino,
                          self.almacen)
        os.remove(os.path.join(self.destino, "Nuevo.java"))
        os.chmod(self.nuevo, stat.S_IREAD)     # los de solo lectura tambien se quitan
        self.addCleanup(os.chmod, self.nuevo, stat.S_IWRITE)
        antes = foto(self.destino)
        # 2 sustituidos + 4 ficheros + la comprobacion final
        for veces in range(7):
            r = extraer_encima(self.plan(), self.destino, self.almacen,
                                  self.cancelar_tras(veces))
            self.assertTrue(r["cancelado"], veces)
            self.assertEqual(r["sin_restaurar"], [])
            self.assertEqual(foto(self.destino), antes, veces)
            self.assertEqual(os.listdir(os.path.join(self.almacen, CARPETA_SUSTITUIDOS)),
                             [], veces)
        r = extraer_encima(self.plan(), self.destino, self.almacen, self.cancelar_tras(7))
        self.assertFalse(r["cancelado"])

    def test_sin_copia_de_seguridad_no_se_toca_nada(self):
        antes = foto(self.destino)
        escribir(self.almacen, "un fichero donde iria la carpeta")
        with self.assertRaises(OSError):
            extraer_encima(self.plan(), self.destino, self.almacen)
        self.assertEqual(foto(self.destino), antes)

    def test_error_inesperado_restaura(self):
        antes = foto(self.destino)

        def avisar(indice, _nombre):
            if indice == 4:
                raise RuntimeError("algo")
        with self.assertRaises(RuntimeError):
            extraer_encima(self.plan(), self.destino, self.almacen, None, avisar)
        self.assertEqual(foto(self.destino), antes)

    def test_si_no_se_puede_restaurar_se_conserva_la_copia(self):
        real = shutil.copy2

        def falla(origen, destino, *a, **k):
            if destino.endswith(SUFIJO_TEMPORAL):
                raise OSError("disco")
            return real(origen, destino, *a, **k)
        with mock.patch.object(shutil, "copy2", falla):
            r = extraer_encima(self.plan(), self.destino, self.almacen,
                                  self.cancelar_tras(6))
        self.assertEqual(sorted(r["sin_restaurar"]), ["Choca.java", "Otro.java"])
        self.assertEqual(leer(os.path.join(r["copia"], "Choca.java")), b"a mano")

    def test_lo_que_aparece_o_cambia_despues_del_plan_no_se_pisa(self):
        plan = self.plan()
        escribir(os.path.join(self.destino, "Nuevo.java"), "de otro programa")

        def avisar(indice, _nombre):
            if indice == 2:
                escribir(os.path.join(self.destino, "Otro.java"), "recien tocado")
        r = extraer_encima(plan, self.destino, self.almacen, None, avisar)
        self.assertEqual([i["nombre"] for i in r["fallidos"]], ["Nuevo.java", "Otro.java"])
        self.assertEqual(foto(self.destino)["Nuevo.java"], b"de otro programa")
        self.assertEqual(foto(self.destino)["Otro.java"], b"recien tocado")

    def test_retencion(self):
        for _ in range(3):
            plan = self.plan()
            extraer_encima(plan, self.destino, self.almacen)
            escribir(os.path.join(self.destino, "Choca.java"), "otra vez a mano")
        self.assertEqual(len(devoluciones_sobrantes(self.almacen, 7, 2)), 1)
        self.assertEqual(limpiar_devoluciones(self.almacen, 7, 2), 1)

    def test_devolver_busca_lo_que_no_esta_en_el_registro(self):
        extraer_encima(self.plan(), self.destino, self.almacen)
        original = escribir(self.ruta("raiz", "x", "Suelto.java"), "suelto original")
        filas = {f["nombre"]: f for f in analizar_devolucion(
            self.destino, [self.ruta("raiz")])}
        self.assertEqual((filas["Suelto.java"]["estado"], filas["Suelto.java"]["origen"],
                          filas["Suelto.java"]["marcado"]),
                         ("sin_referencia", original, False))
        self.assertEqual(filas["Choca.java"]["estado"], "igual")
        filas = {f["nombre"]: f for f in analizar_devolucion(self.destino, [])}
        self.assertEqual(filas["Suelto.java"]["estado"], "no_registrado")
