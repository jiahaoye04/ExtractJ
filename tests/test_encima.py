# -*- coding: utf-8 -*-
import hashlib
import json
import os
import stat
from unittest import mock

from tests.comun import CasoInterfaz, CasoTemporal, ej, escribir, leer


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
        escribir(os.path.join(carpeta, ej.REGISTRO_ORIGENES), json.dumps({
            "programa": "ExtractJ", "version": 2, "origenes": {"A.java": "x"},
            "huellas": {"A.java": "h"}}))
        return carpeta

    def test_sin_registro_es_del_usuario(self):
        os.makedirs(self.ruta("CopiaJAVA"))
        self.assertTrue(ej.es_preexistente(self.ruta("CopiaJAVA")))
        escribir(self.ruta("CopiaJAVA", ej.REGISTRO_ORIGENES), "{roto")
        self.assertTrue(ej.es_preexistente(self.ruta("CopiaJAVA")))

    def test_registro_de_la_2x(self):
        for nombre in ("CopiaJAVA", "CopiaMIXTO", "CopiaTODO", "copiajsp"):
            self.assertFalse(ej.es_preexistente(self.registro_viejo(nombre)), nombre)
        # Actualizar carpeta tambien dejaba registro en la Constante.
        for nombre in ("ConstanteJAVA", "Copia", "CopiaDeSeguridad"):
            self.assertTrue(ej.es_preexistente(self.registro_viejo(nombre)), nombre)

    def test_el_campo_no_se_pierde(self):
        carpeta = self.ruta("CopiaJAVA")
        os.makedirs(carpeta)
        ej.escribir_registro_origenes(carpeta, {"A": "x"}, {"A": "h"}, {"A": "master"},
                                      preexistente=True)
        ej.escribir_registro_origenes(carpeta, {"A": "x", "B": "y"})
        registro = ej.leer_registro_completo(carpeta)
        self.assertTrue(registro["preexistente"])
        self.assertEqual((registro["huellas"], registro["ramas"]),
                         ({"A": "h"}, {"A": "master"}))

    def test_actualizar_una_hecha_a_mano(self):
        carpeta = self.ruta("CopiaJAVA")
        os.makedirs(carpeta)
        ej.escribir_registro_origenes(carpeta, {"A": "x"}, {"A": "h"})
        self.assertTrue(ej.es_preexistente(carpeta))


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
        plan = ej.planificar_encima([self.nuevo, self.igual, self.choca, self.otro],
                                    self.destino)
        for item in plan:
            if item["accion"] == "colision":
                item["accion"] = decisiones.get(item["nombre"].split(".")[0], "sustituir")
        return plan

    def test_plan(self):
        plan = ej.planificar_encima([self.nuevo, self.igual, self.choca, self.otro],
                                    self.destino)
        self.assertEqual([(i["nombre"], i["accion"]) for i in plan],
                         [("Nuevo.java", "copiar"), ("Igual.java", "identico"),
                          ("Choca.java", "colision"), ("Otro.java", "colision")])

    def test_plan_repetidos_y_carpeta_con_el_mismo_nombre(self):
        b = escribir(self.ruta("src2", "Nuevo.java"), "segundo")
        os.makedirs(os.path.join(self.destino, "Nuevo_1.java"))
        plan = ej.planificar_encima([self.nuevo, b], self.destino)
        self.assertEqual([(i["nombre"], i["accion"]) for i in plan],
                         [("Nuevo.java", "copiar"), ("Nuevo_1.java", "imposible")])

    def test_copia_sustituye_y_no_borra(self):
        r = ej.extraer_encima(self.plan(Otro="mantener"), self.destino, self.almacen)
        self.assertEqual([len(r[c]) for c in ("nuevos", "sustituidos", "identicos",
                                              "mantenidos", "fallidos")], [1, 1, 1, 1, 0])
        contenido = foto(self.destino)
        self.assertEqual(contenido["Nuevo.java"], b"nuevo")
        self.assertEqual(contenido["Choca.java"], b"del origen")
        self.assertEqual(contenido["Otro.java"], b"otro a mano")
        self.assertEqual(contenido["Suelto.java"], b"suelto")
        self.assertEqual(leer(os.path.join(r["copia"], "Choca.java")), b"a mano")
        self.assertEqual(ej.leer_contenido_guardado(r["copia"])["tipo"], "sustitucion")

        registro = ej.leer_registro_completo(self.destino)
        self.assertTrue(registro["preexistente"])
        self.assertEqual(registro["origenes"]["Choca.java"], self.choca)
        self.assertEqual(registro["huellas"], {"Nuevo.java": sha("nuevo"),
                                               "Igual.java": sha("igual"),
                                               "Choca.java": sha("del origen")})
        self.assertIn("Otro.java", registro["origenes"])      # sin huella: sin referencia
        self.assertEqual(ej.leer_base(self.destino, "Igual.java", sha("igual")), b"igual")
        self.assertFalse([n for n in contenido if n.endswith(ej.SUFIJO_TEMPORAL)])

    def test_registro_y_base_se_fusionan(self):
        suelto = os.path.join(self.destino, "Suelto.java")
        ej.escribir_registro_origenes(self.destino, {"Suelto.java": "x"},
                                      {"Suelto.java": sha("suelto")})
        ej.actualizar_base(self.destino, {"Suelto.java": suelto})
        ej.extraer_encima(self.plan(), self.destino, self.almacen)
        self.assertEqual(ej.leer_registro(self.destino)[1]["Suelto.java"], sha("suelto"))
        self.assertEqual(ej.leer_base(self.destino, "Suelto.java", sha("suelto")), b"suelto")

    def cancelar_tras(self, veces):
        cuenta = [0]

        def cancelar():
            cuenta[0] += 1
            return cuenta[0] > veces
        return cancelar

    def test_cancelar_lo_deja_todo_como_estaba(self):
        ej.extraer_encima(self.plan(Choca="mantener", Otro="mantener"), self.destino,
                          self.almacen)
        os.remove(os.path.join(self.destino, "Nuevo.java"))
        os.chmod(self.nuevo, stat.S_IREAD)     # los de solo lectura tambien se quitan
        self.addCleanup(os.chmod, self.nuevo, stat.S_IWRITE)
        antes = foto(self.destino)
        # 2 sustituidos + 4 ficheros + la comprobacion final
        for veces in range(7):
            r = ej.extraer_encima(self.plan(), self.destino, self.almacen,
                                  self.cancelar_tras(veces))
            self.assertTrue(r["cancelado"], veces)
            self.assertEqual(r["sin_restaurar"], [])
            self.assertEqual(foto(self.destino), antes, veces)
            self.assertEqual(os.listdir(os.path.join(self.almacen, ej.CARPETA_SUSTITUIDOS)),
                             [], veces)
        r = ej.extraer_encima(self.plan(), self.destino, self.almacen, self.cancelar_tras(7))
        self.assertFalse(r["cancelado"])

    def test_sin_copia_de_seguridad_no_se_toca_nada(self):
        antes = foto(self.destino)
        escribir(self.almacen, "un fichero donde iria la carpeta")
        with self.assertRaises(OSError):
            ej.extraer_encima(self.plan(), self.destino, self.almacen)
        self.assertEqual(foto(self.destino), antes)

    def test_error_inesperado_restaura(self):
        antes = foto(self.destino)

        def avisar(indice, _nombre):
            if indice == 4:
                raise RuntimeError("algo")
        with self.assertRaises(RuntimeError):
            ej.extraer_encima(self.plan(), self.destino, self.almacen, None, avisar)
        self.assertEqual(foto(self.destino), antes)

    def test_si_no_se_puede_restaurar_se_conserva_la_copia(self):
        real = ej.shutil.copy2

        def falla(origen, destino, *a, **k):
            if destino.endswith(ej.SUFIJO_TEMPORAL):
                raise OSError("disco")
            return real(origen, destino, *a, **k)
        with mock.patch.object(ej.shutil, "copy2", falla):
            r = ej.extraer_encima(self.plan(), self.destino, self.almacen,
                                  self.cancelar_tras(6))
        self.assertEqual(sorted(r["sin_restaurar"]), ["Choca.java", "Otro.java"])
        self.assertEqual(leer(os.path.join(r["copia"], "Choca.java")), b"a mano")

    def test_lo_que_aparece_o_cambia_despues_del_plan_no_se_pisa(self):
        plan = self.plan()
        escribir(os.path.join(self.destino, "Nuevo.java"), "de otro programa")

        def avisar(indice, _nombre):
            if indice == 2:
                escribir(os.path.join(self.destino, "Otro.java"), "recien tocado")
        r = ej.extraer_encima(plan, self.destino, self.almacen, None, avisar)
        self.assertEqual([i["nombre"] for i in r["fallidos"]], ["Nuevo.java", "Otro.java"])
        self.assertEqual(foto(self.destino)["Nuevo.java"], b"de otro programa")
        self.assertEqual(foto(self.destino)["Otro.java"], b"recien tocado")

    def test_retencion(self):
        for _ in range(3):
            plan = self.plan()
            ej.extraer_encima(plan, self.destino, self.almacen)
            escribir(os.path.join(self.destino, "Choca.java"), "otra vez a mano")
        self.assertEqual(len(ej.devoluciones_sobrantes(self.almacen, 7, 2)), 1)
        self.assertEqual(ej.limpiar_devoluciones(self.almacen, 7, 2), 1)

    def test_devolver_busca_lo_que_no_esta_en_el_registro(self):
        ej.extraer_encima(self.plan(), self.destino, self.almacen)
        original = escribir(self.ruta("raiz", "x", "Suelto.java"), "suelto original")
        filas = {f["nombre"]: f for f in ej.analizar_devolucion(
            self.destino, [self.ruta("raiz")])}
        self.assertEqual((filas["Suelto.java"]["estado"], filas["Suelto.java"]["origen"],
                          filas["Suelto.java"]["marcado"]),
                         ("sin_referencia", original, False))
        self.assertEqual(filas["Choca.java"]["estado"], "igual")
        filas = {f["nombre"]: f for f in ej.analizar_devolucion(self.destino, [])}
        self.assertEqual(filas["Suelto.java"]["estado"], "no_registrado")


class EncimaInterfaz(CasoInterfaz):

    def preparar(self, config=None):
        app = self.abrir_app(config)
        app.var_nombre_carpeta.set("ConstanteJAVA")
        self.destino = self.ruta("destino", "ConstanteJAVA")
        escribir(os.path.join(self.destino, "A.java"), "a mano")
        escribir(os.path.join(self.destino, "B.java"), "b a mano")
        escribir(os.path.join(self.destino, "Mia.java"), "mia")
        escribir(self.ruta("src", "A.java"), "a")
        escribir(self.ruta("src", "B.java"), "b")
        escribir(self.ruta("src", "C.java"), "c")
        return app

    def extraer_respondiendo(self, *respuestas):
        """respuestas = (resultado, para_todos) de cada dialogo de colision."""
        pendientes, vistos, terminado = list(respuestas), [], []

        def contestar():
            if terminado:
                return
            for ventana in self.ventanas()[1:]:
                if isinstance(ventana, ej.DialogoColision):
                    resultado, todos = pendientes.pop(0)
                    vistos.append(ventana)
                    ventana._var_todos.set(todos)
                    if resultado:
                        ventana.elegir(resultado)
                    else:
                        ventana.destroy()
            self.app.after(20, contestar)
        self.app.after(20, contestar)
        self.app._limpiar_lineas()
        self.app.var_nombre_carpeta.set("ConstanteJAVA")
        self.app.lineas[0]["ruta"].set(self.ruta("src"))
        self.app.lineas[0]["extensiones"].set(".java")
        self.app._iniciar_extraccion()
        self.esperar(lambda: not self.app._extrayendo)
        terminado.append(True)
        self.assertEqual(pendientes, [])
        return len(vistos)

    def test_dos_extracciones_no_vacian_la_constante(self):
        app = self.preparar()
        self.assertEqual(self.extraer_respondiendo(("sustituir", False),
                                                   ("mantener", False)), 2)
        self.assertEqual(foto(self.destino)["A.java"], b"a")
        self.assertEqual(foto(self.destino)["B.java"], b"b a mano")
        self.assertIn("sin borrar nada", app.etiqueta_destino_final.cget("text"))
        entrada = app.config_app.historial[0]
        self.assertEqual(entrada["total"], 2)
        self.assertEqual(leer(os.path.join(entrada["sustituidos"], "A.java")), b"a mano")
        # La copia guardada lleva solo lo extraido, con su registro.
        guardado = app.config_app.recientes[0]["guardado"]["carpeta"]
        self.assertNotIn("Mia.java", os.listdir(guardado))
        self.assertEqual(sorted(ej.leer_registro(guardado)[1]), ["A.java", "C.java"])

        # La segunda vez la carpeta ya tiene registro, y sigue sin vaciarse.
        self.assertEqual(self.extraer_respondiendo(("sustituir", True)), 1)
        self.assertEqual(foto(self.destino)["Mia.java"], b"mia")
        self.assertIn("2 que ya eran iguales", self.avisos[-1][1])
        app._abrir_contenido(entrada["sustituidos"],
                             ej.leer_contenido_guardado(entrada["sustituidos"]))
        app.update()

    def test_aplicar_a_los_restantes_y_cancelar(self):
        self.preparar()
        antes = foto(self.destino)
        self.assertEqual(self.extraer_respondiendo(("sustituir", False), (None, False)), 2)
        self.assertEqual(foto(self.destino), antes)
        self.assertEqual(self.app.config_app.historial, [])
        self.assertEqual(self.extraer_respondiendo(("mantener", True)), 1)
        self.assertEqual(foto(self.destino)["B.java"], b"b a mano")
        self.assertEqual(foto(self.destino)["C.java"], b"c")

    def test_se_guarda_lo_sustituido_aunque_no_se_guarden_copias(self):
        app = self.preparar({"max_guardados": 0})
        self.extraer_respondiendo(("sustituir", True))
        self.assertNotIn("guardado", app.config_app.recientes[0])
        self.assertTrue(os.path.isdir(app.config_app.historial[0]["sustituidos"]))

    def test_cancelar_desde_el_boton(self):
        app = self.preparar()
        antes = foto(self.destino)
        real = ej._extraer_item

        def lento(*args):
            real(*args)
            app._evento_cancelar.set()
        with mock.patch.object(ej, "_extraer_item", lento):
            self.extraer_respondiendo(("sustituir", True))
        self.assertEqual(foto(self.destino), antes)
        self.assertIn("se ha dejado como estaba", self.avisos[-1][1])
        self.assertEqual(app.config_app.historial, [])

    def test_aviso_de_cambios_sin_devolver(self):
        self.preparar()
        self.extraer_respondiendo(("sustituir", True))
        escribir(os.path.join(self.destino, "A.java"), "a retocada")
        with mock.patch.object(ej, "preguntar_opciones", return_value="cancelar") as pregunta:
            self.extraer_respondiendo()
        self.assertIn("1 fichero(s) modificados", pregunta.call_args[0][2])
        self.assertEqual(foto(self.destino)["A.java"], b"a retocada")

    def test_la_creada_por_extractj_se_vacia(self):
        app = self.abrir_app()
        escribir(self.ruta("src", "A.java"), "a")
        self.extraer(self.ruta("src"))
        destino = self.ruta("destino", "CopiaJAVA")
        self.assertFalse(ej.es_preexistente(destino))
        self.assertIn("se vaciara", app.etiqueta_destino_final.cget("text"))
        escribir(self.ruta("src", "B.java"), "b")
        os.remove(self.ruta("src", "A.java"))
        self.extraer(self.ruta("src"))
        self.assertNotIn("A.java", os.listdir(destino))

    def test_destinos_que_no_valen(self):
        app = self.abrir_app()
        rutas = [{"ruta": self.ruta("x", "src")}]
        for destino in (self.ruta("x", "src"), self.ruta("x", "src", "y"), self.ruta("x"),
                        ej.directorio_programa(), escribir(self.ruta("fichero"), "")):
            self.assertTrue(app._error_destino(destino, rutas), destino)
        self.assertEqual(app._error_destino(self.ruta("x", "src2"), rutas), "")
