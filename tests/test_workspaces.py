"""Workspaces: detectarlos, los favoritos en cada uno, y extraer, actualizar y devolver sin
mezclarlos. Los repositorios son de mentira, hechos a mano; uno, con git de verdad."""

import json
import os
import shutil
import subprocess
import unittest
from unittest import mock

from extractj import git
from extractj.config import Configuracion
from extractj.nombres import nombre_carpeta_destino
from extractj.registro import (
    REGISTRO_ORIGENES, leer_base, leer_contenido_guardado, leer_registro_completo,
    raices_de_registro,
)
from extractj.revision import cambios_sin_devolver
from extractj.rutas import normalizar_ruta
from extractj.workspaces import Workspaces
from tests.comun import CasoPuente, CasoTemporal, escribir, leer

SRC = os.path.join("src", "com", "x")


class ConRepos:
    """`proyecto` en main y `proyecto-feature`, un worktree suyo en feature."""

    def crear_repo(self, nombre, rama="main"):
        raiz = self.ruta("git", nombre)
        escribir(os.path.join(raiz, ".git", "HEAD"), "ref: refs/heads/%s\n" % rama)
        escribir(os.path.join(raiz, ".git", "config"), "[core]\n\tbare = false\n")
        return raiz

    def crear_worktree(self, principal, nombre, rama, relativas=False, comun=None):
        raiz = self.ruta("git", nombre)
        propia = os.path.join(comun or os.path.join(principal, ".git"), "worktrees",
                              os.path.basename(nombre))
        os.makedirs(raiz)

        def como(ruta, desde):
            return os.path.relpath(ruta, desde).replace(os.sep, "/") if relativas else ruta
        escribir(os.path.join(raiz, ".git"), "gitdir: %s\n" % como(propia, raiz))
        escribir(os.path.join(propia, "HEAD"), "ref: refs/heads/%s\n" % rama)
        escribir(os.path.join(propia, "commondir"), "../..\n")
        escribir(os.path.join(propia, "gitdir"), como(os.path.join(raiz, ".git"), propia) + "\n")
        return raiz

    def dos_workspaces(self):
        self.main = self.crear_repo("proyecto")
        self.feature = self.crear_worktree(self.main, "proyecto-feature", "feature")
        for raiz in (self.main, self.feature):
            for nombre in ("A", "B"):
                self.poner(raiz, nombre, "de los dos")

    def poner(self, raiz, nombre, texto):
        return escribir(os.path.join(raiz, SRC, nombre + ".java"), "package com.x;\n// %s\n" % texto)

    def lee(self, raiz, nombre):
        return leer(os.path.join(raiz, SRC, nombre + ".java")).decode().split("// ")[1].strip()

    def borrar_worktree(self, raiz):
        """git worktree remove."""
        shutil.rmtree(raiz)
        shutil.rmtree(os.path.join(self.main, ".git", "worktrees", os.path.basename(raiz)))


class Deteccion(ConRepos, CasoTemporal):

    def setUp(self):
        super().setUp()
        self.cfg = Configuracion()
        self.ws = Workspaces(self.cfg)

    def detectar(self, *rutas):
        self.ws.poner(self.ws.buscar(rutas))
        return {self.ws.nombre_proyecto(p): [self.ws.nombre(w) for w in suyos]
                for p, suyos in self.ws.proyectos().items()}

    def test_desde_cualquiera_salen_todos(self):
        self.dos_workspaces()
        self.crear_worktree(self.main, "arreglo", "arreglo", relativas=True)
        esperado = {"proyecto": ["proyecto", "arreglo", "proyecto-feature"]}
        for raiz in (self.main, self.feature, self.ruta("git", "arreglo")):
            self.cfg.workspaces = []
            self.assertEqual(self.detectar(os.path.join(raiz, SRC)), esperado, raiz)

    def test_la_carpeta_puede_no_existir_y_sin_git_no_hay_nada(self):
        self.dos_workspaces()
        self.assertEqual(self.detectar(self.ruta("suelta", "src")), {})
        self.assertIsNone(self.ws.ubicar(self.ruta("suelta", "src")))
        self.detectar(os.path.join(self.feature, "no", "existe"))
        sitio = self.ws.ubicar(os.path.join(self.feature, "no", "existe"))
        self.assertEqual((sitio["raiz"], sitio["relativa"]), (self.feature, "no/existe"))

    def test_un_worktree_borrado_no_se_ofrece_pero_se_recuerda(self):
        self.dos_workspaces()
        self.detectar(self.main)
        shutil.rmtree(self.feature)          # sin «git worktree prune»
        self.assertEqual(self.detectar(self.main), {"proyecto": ["proyecto"]})
        sitio = self.ws.ubicar(os.path.join(self.feature, SRC))
        self.assertEqual(sitio["raiz"], self.feature)
        self.assertEqual(self.ws.al_activo(os.path.join(self.feature, SRC)),
                         os.path.join(self.main, SRC))

    def test_borrado_dentro_del_principal(self):
        self.main = self.crear_repo("proyecto")
        dentro = self.crear_worktree(self.main, os.path.join("proyecto", ".trabajo", "f"), "f")
        self.detectar(dentro)
        self.assertEqual(self.ws.ubicar(os.path.join(dentro, "src"))["relativa"], "src")
        shutil.rmtree(dentro)
        self.detectar()
        self.assertEqual(self.ws.ubicar(os.path.join(dentro, "src"))["relativa"], "src")

    def test_un_submodulo_no_es_un_workspace(self):
        self.dos_workspaces()
        for raiz, git_de in ((self.main, os.path.join(self.main, ".git")), (
                self.feature, os.path.join(self.main, ".git", "worktrees", "proyecto-feature"))):
            propia = os.path.join(git_de, "modules", "libs", "comun")
            escribir(os.path.join(propia, "HEAD"), "ref: refs/heads/main\n")
            escribir(os.path.join(raiz, "libs", "comun", ".git"), "gitdir: %s\n" % propia)
            self.detectar(os.path.join(raiz, "libs", "comun", "src"))
            sitio = self.ws.ubicar(os.path.join(raiz, "libs", "comun", "src"))
            self.assertEqual((sitio["raiz"], sitio["relativa"]), (raiz, "libs/comun/src"))
        self.assertEqual(len(self.cfg.workspaces), 2)

    def test_repositorio_bare_con_worktrees(self):
        comun = self.ruta("git", "proyecto.git")
        escribir(os.path.join(comun, "HEAD"), "ref: refs/heads/main\n")
        escribir(os.path.join(comun, "config"), "[core]\n\tbare = true\n")
        self.crear_worktree(None, "a-otra", "otra", comun=comun)
        principal = self.crear_worktree(None, "z-main", "main", comun=comun)
        self.assertEqual(self.detectar(principal), {"proyecto": ["z-main", "a-otra"]})
        self.assertEqual(self.ws.sufijo([principal]), "")

    def test_un_clon_se_anade_y_se_quita(self):
        self.dos_workspaces()
        clon = self.crear_repo("clon", "prueba")
        self.crear_worktree(clon, "clon-dos", "dos")
        self.detectar(self.main)
        proyecto = self.ws.de_raiz(self.main)["proyecto"]
        self.ws.anadir(os.path.join(clon, "src"), proyecto)
        todos = {"proyecto": ["proyecto", "clon", "clon-dos", "proyecto-feature"]}
        self.assertEqual(self.detectar(), todos)
        self.cfg.guardar()
        self.ws = Workspaces(Configuracion())
        self.cfg = self.ws._cfg
        self.assertEqual(self.detectar(), todos)
        self.assertEqual(self.ws.sufijo([clon]), "clon")       # el principal es el de siempre
        self.ws.quitar(self.ws.de_raiz(clon)["id"])
        self.assertEqual(self.detectar(), {
            "clon": ["clon", "clon-dos"], "proyecto": ["proyecto", "proyecto-feature"]})

    def test_prefijos_y_mayusculas(self):
        """«proyecto» es el principio de «proyecto-feature»: se compara por carpetas."""
        self.dos_workspaces()
        self.detectar(self.main)
        self.borrar_worktree(self.feature)
        self.detectar()
        self.assertEqual(self.ws.ubicar(self.feature + "-otra"), None)
        self.assertEqual(self.ws.ubicar(os.path.join(self.feature, "a"))["raiz"], self.feature)
        self.assertEqual(self.ws.ubicar(os.path.join(self.main, "a"))["raiz"], self.main)
        with mock.patch.object(os.path, "normcase", str.lower):     # como en Windows
            self.assertEqual(self.ws.ubicar(os.path.join(self.feature.upper(), "SRC"))["raiz"],
                             self.feature)
            self.assertTrue(git.misma_carpeta(self.main, self.main.upper()))

    def test_nombres_repetidos(self):
        self.main = self.crear_repo("proyecto")
        self.crear_worktree(self.main, os.path.join("uno", "proyecto"), "uno")
        self.assertEqual(self.detectar(self.main), {"proyecto": ["proyecto", "proyecto (uno)"]})

    @unittest.skipUnless(shutil.which("git"), "sin git")
    def test_con_git_de_verdad(self):
        raiz = self.ruta("git", "tienda")
        os.makedirs(raiz)

        def ejecutar(*orden):
            subprocess.run(["git", "-c", "user.name=x", "-c", "user.email=x@example.com", *orden],
                           cwd=raiz, check=True, capture_output=True)
        ejecutar("init", "-b", "main")
        ejecutar("commit", "--allow-empty", "-m", "uno")
        ejecutar("worktree", "add", "-b", "feature", self.ruta("git", "tienda-feature"))
        self.assertEqual(self.detectar(self.ruta("git", "tienda-feature", "src")),
                         {"tienda": ["tienda", "tienda-feature"]})
        ejecutar("worktree", "remove", self.ruta("git", "tienda-feature"))
        self.assertEqual(self.detectar(), {"tienda": ["tienda"]})


class Nombres(unittest.TestCase):

    def test_marca_de_workspace(self):
        rutas = [{"ruta": "x", "extensiones": [".java"]}]
        for escrito, principal, otro in (
                ("", "CopiaJAVA", "CopiaJAVA-feature"), ("Rev-{WS}", "Rev", "Rev-feature"),
                ("{ws}_Rev", "Rev", "feature_Rev"), ("a-{WS}-b", "a-b", "a-feature-b"),
                ("a {WS}", "a", "a feature"), ("{WS}", "CopiaJAVA", "feature"),
                ("{EXT}-{WS}", "JAVA", "JAVA-feature"), ("Mia", "Mia", "Mia")):
            self.assertEqual(nombre_carpeta_destino(rutas, escrito), principal, escrito)
            self.assertEqual(nombre_carpeta_destino(rutas, escrito, "feature"), otro, escrito)


class CasoWorkspaces(ConRepos, CasoPuente):

    def setUp(self):
        super().setUp()
        self.dos_workspaces()
        os.makedirs(self.ruta("salida"))
        self.puente._cfg.abrir_al_terminar = False
        self.puente._detectar([self.main])

    def id_de(self, raiz):
        return self.puente._ws.de_raiz(raiz)["id"]

    def cambiar(self, raiz, formulario=None):
        return self.puente.cambiar_workspace(self.id_de(raiz), formulario or self.formulario(("", "")))

    def de(self, raiz, **cambios):
        return self.formulario((os.path.join(raiz, "src"), ".java"),
                               **{"destino": self.ruta("salida"), **cambios})

    def extraer(self, raiz, *respuestas, **cambios):
        self.respuestas[:] = [*respuestas, "aceptar"]
        self.hacer("extraer", self.de(raiz, **cambios))
        return self.dialogos[-1]["texto"].split("Destino:\n")[1].split("\n")[0]

    def cambiar_copia(self, copia, nombre="A", texto="mio"):
        escribir(os.path.join(copia, nombre + ".java"), "package com.x;\n// %s\n" % texto)

    def registro(self, copia):
        with open(os.path.join(copia, REGISTRO_ORIGENES), encoding="utf-8") as f:
            datos = json.load(f)
        datos.pop("actualizado")
        return datos

    def hacer_antiguo(self, copia, ramas=True):
        """El registro, como lo dejaba la 4.1 o, sin ramas, una mucho más vieja."""
        datos = self.registro(copia)
        del datos["raices"]
        if not ramas:
            del datos["ramas"]
        escribir(os.path.join(copia, REGISTRO_ORIGENES), json.dumps({**datos, "version": 3}))

    def analizar(self, *copias, al_activo=False):
        self.puente.entrar_carpetas("devolver", list(copias))
        self.hacer("analizar_devolver", al_activo)
        return self.ver()

    def ver(self, seccion="devolver"):
        r = self.puente.ver_revision(seccion, "todos")
        r["estados"] = {f["fichero"][0]: f["estado"] for f in r["filas"]}
        return r

    def marcar(self, *nombres):
        for fila in self.ver()["filas"]:
            self.puente.marcar("devolver", fila["id"], fila["fichero"][0] in nombres)


class Favoritos(CasoWorkspaces):

    def guardar(self, raiz, nombre):
        self.respuestas[:] = [nombre]
        return self.hacer("alternar_favorito", self.de(raiz))

    def test_guardado_en_uno_y_cargado_en_otro(self):
        quien = self.guardar(self.main, "Mío")["favoritos"][0]["id"]
        self.cambiar(self.feature)
        self.assertIn(self.feature, self.puente._grupos()["favoritos"][0]["info"])
        nuevo = self.puente.cargar_grupo("favoritos", quien, self.formulario(("", "")))
        self.assertEqual([l["ruta"] for l in nuevo["lineas"]], [os.path.join(self.feature, "src")])
        self.assertNotIn("proyecto", nuevo["lineas"][0])
        r = self.puente.revisar_formulario(nuevo)
        self.assertTrue(r["favorito"])       # la estrella, en cualquiera
        self.assertEqual(r["lineas"][0]["nota"], "")
        guardada = self.leer_config()["favoritos"][0]["rutas"][0]
        self.assertEqual((guardada["ruta"], guardada["relativa"]),
                         (os.path.join(self.main, "src"), "src"))

    def test_recien_abierto_tambien_se_resuelve(self):
        self.guardar(self.main, "Mío")
        self.cambiar(self.feature)
        self.abrir_puente()                  # sin haber buscado todavía los workspaces
        quien = self.puente._grupos()["favoritos"][0]["id"]
        nuevo = self.puente.cargar_grupo("favoritos", quien, self.formulario(("", "")))
        self.assertEqual(nuevo["lineas"][0]["ruta"], os.path.join(self.feature, "src"))

    def test_guardarlo_en_el_otro_sustituye_al_mismo(self):
        self.guardar(self.main, "Mío")
        self.respuestas[:] = [lambda d: d["valor"]]
        self.hacer("alternar_favorito", {**self.de(self.feature), "lineas": [
            {**self.de(self.feature)["lineas"][0], "extensiones": ".jsp"}]})
        favoritos = self.puente._cfg.favoritos
        self.assertEqual([(f["nombre"], f["rutas"][0]["extensiones"]) for f in favoritos],
                         [("Mío", [".jsp"])])

    def test_al_cambiar_las_lineas_pasan_a_la_nueva_raiz(self):
        suelta = self.ruta("suelta")
        formulario = self.formulario((os.path.join(self.main, "src"), ".java .jsp"), (suelta, ".css"),
                                     (os.path.join(self.main, "solo_main"), ""), ("", ".xml"))
        formulario["lineas"][0].update(subcarpetas=False, filtros={"contiene": "x"})
        os.makedirs(os.path.join(self.main, "solo_main"))
        r = self.cambiar(self.feature, formulario)
        lineas = r["formulario"]["lineas"]
        self.assertEqual([l["ruta"] for l in lineas], [
            os.path.join(self.feature, "src"), suelta, os.path.join(self.feature, "solo_main"), ""])
        for antes, ahora in zip(formulario["lineas"], lineas):
            self.assertEqual({**antes, "ruta": ""}, {**ahora, "ruta": ""})
        notas = [l["nota"] for l in self.puente.revisar_formulario(r["formulario"])["lineas"]]
        self.assertEqual(notas, ["", "", "No existe en proyecto-feature", ""])
        self.assertEqual(r["workspaces"]["proyectos"][0]["activo"], self.id_de(self.feature))

    def test_las_dos_a_la_vez_no_se_mueven(self):
        """Quien pone la misma carpeta de dos workspaces lo hace a propósito."""
        dos = self.formulario(*((os.path.join(r, "src"), ".java") for r in (self.main, self.feature)))
        self.assertEqual(self.cambiar(self.feature, dos)["formulario"]["lineas"], dos["lineas"])
        self.respuestas[:] = ["Los dos"]
        quien = self.hacer("alternar_favorito", dos)["favoritos"][0]["id"]
        nuevo = self.puente.cargar_grupo("favoritos", quien, self.formulario(("", "")))
        self.assertEqual(len(nuevo["lineas"]), 2)
        self.assertNotEqual(nuevo["lineas"][0]["ruta"], nuevo["lineas"][1]["ruta"])

    def test_formato_7_con_favoritos_gemelos(self):
        def favorito(nombre, raiz, extension):
            return {"nombre": nombre, "rutas": [{
                "ruta": os.path.join(raiz, "src"), "extensiones": [extension], "filtros": {}}]}
        self.poner_config({"version": 7, "favoritos": [
            favorito("En main", self.main, ".java"), favorito("En feature", self.feature, ".jsp"),
            favorito("Fuera", self.ruta("suelta"), ".css")]})
        self.abrir_puente()
        for _ in range(2):                   # al convertirlos y al volver a abrir
            grupos = self.hacer("detectar_workspaces")["grupos"]["favoritos"]
            self.assertEqual([g["nombre"] for g in grupos], ["En main", "En feature", "Fuera"])
            self.assertEqual(len({g["id"] for g in grupos}), 3)
            self.abrir_puente()
        datos = self.leer_config()
        self.assertEqual(datos["version"], 10)
        self.assertEqual([f["rutas"][0].get("relativa") for f in datos["favoritos"]],
                         ["src", "src", None])
        self.assertEqual([f["rutas"][0]["ruta"] for f in datos["favoritos"]], [
            os.path.join(r, "src") for r in (self.main, self.feature, self.ruta("suelta"))[:2]]
            + [self.ruta("suelta", "src")])
        # Quitar uno deja el otro
        self.hacer("detectar_workspaces")
        quedan = self.puente.quitar_favorito(grupos[1]["id"])["favoritos"]
        self.assertEqual([g["nombre"] for g in quedan], ["En main", "Fuera"])

    def gemelos(self, **config):
        """Los que se guardaban en la 4.1, uno por rama."""
        def grupo(nombre, raiz, carpeta):
            return {"nombre": nombre, "nombre_carpeta": carpeta, "rutas": [
                {"ruta": os.path.join(raiz, "src"), "extensiones": [".java"], "filtros": {}}]}
        self.poner_config({"version": 7, "destino": self.ruta("salida"), "favoritos": [
            grupo("Principal", self.main, ""), grupo("Mi rama", self.feature, "MiRama")], **config})
        self.abrir_puente()
        self.hacer("detectar_workspaces")
        return {f["nombre"]: f["id"] for f in self.puente._grupos()["favoritos"]}

    def cargar(self, quien):
        return self.puente.cargar_grupo("favoritos", quien, self.formulario(("", "")))

    def activo(self):
        return self.puente._ws.activo_de_raiz(self.main)["raiz"]

    def test_la_primera_vez_el_activo_es_el_del_ultimo_reciente(self):
        def reciente(raiz):
            return {"rutas": [{"ruta": os.path.join(raiz, "src"), "extensiones": [".java"]}]}
        for recientes, esperado in (([self.feature, self.main], self.feature),
                                    ([self.main, self.feature], self.main), ([], self.main)):
            quien = self.gemelos(recientes=[reciente(r) for r in recientes])["Mi rama"]
            self.assertEqual(self.activo(), esperado)
            self.assertEqual(self.cargar(quien)["lineas"][0]["ruta"], os.path.join(esperado, "src"))
        # Elegido queda: extraer a mano de otro no lo cambia
        self.extraer(self.feature)
        self.abrir_puente()
        self.hacer("detectar_workspaces")
        self.assertEqual(self.activo(), self.main)

    def test_un_gemelo_de_otro_workspace_lo_dice_en_su_linea(self):
        gemelos = self.gemelos()
        notas = {n: self.puente.revisar_formulario(self.cargar(q))["lineas"][0]["nota"]
                 for n, q in gemelos.items()}
        self.assertEqual(notas, {
            "Principal": "", "Mi rama": "El favorito se guardó en proyecto-feature; se usa el activo"})
        self.cambiar(self.feature)
        nota = self.puente.revisar_formulario(self.cargar(gemelos["Mi rama"]))["lineas"][0]["nota"]
        self.assertEqual(nota, "")

    def test_al_guardar_se_sustituye_el_gemelo_cargado(self):
        nuevo = self.cargar(self.gemelos()["Mi rama"])
        nuevo["lineas"][0]["extensiones"] = ".java .xml"
        self.respuestas[:] = [lambda d: d["valor"]]
        self.hacer("alternar_favorito", nuevo)
        self.assertIn("«Mi rama»", self.dialogos[-1]["texto"])
        for _ in range(2):                   # y al volver a abrir siguen los dos
            self.assertEqual([(f["nombre"], f["nombre_carpeta"], f["rutas"][0]["extensiones"])
                              for f in self.puente._cfg.favoritos],
                             [("Principal", "", [".java"]), ("Mi rama", "MiRama", [".java", ".xml"])])
            self.assertEqual(len({f["id"] for f in self.puente._grupos()["favoritos"]}), 2)
            self.abrir_puente()
            self.hacer("detectar_workspaces")

    def test_la_estrella_quita_el_gemelo_cargado(self):
        gemelos = self.gemelos()
        for favorito in self.puente._cfg.favoritos:
            favorito["nombre_carpeta"] = ""  # ahora son iguales en todo
        self.hacer("alternar_favorito", self.cargar(gemelos["Mi rama"]))
        self.assertEqual([f["nombre"] for f in self.puente._cfg.favoritos], ["Principal"])

    def test_los_recientes_dicen_de_donde_salieron(self):
        self.extraer(self.main)
        self.extraer(self.feature)
        self.assertEqual([r["info"].split("  ·  ")[0] for r in self.puente._grupos()["recientes"]],
                         ["proyecto-feature", "proyecto"])

    def test_con_uno_solo_no_hay_selector_ni_cambia_nada(self):
        self.borrar_worktree(self.feature)
        self.assertEqual(self.hacer("detectar_workspaces")["workspaces"],
                         {"actual": "", "proyectos": []})
        self.assertTrue(self.extraer(self.main).endswith("CopiaJAVA"))
        self.assertEqual(self.puente._grupos()["recientes"][0]["info"].split("  ·  ")[0], ".java")


class Extraer(CasoWorkspaces):

    def test_cada_uno_en_su_carpeta(self):
        una = self.extraer(self.main)
        self.cambiar_copia(una)
        antes = {n: leer(os.path.join(una, n)) for n in os.listdir(una)}
        otra = self.extraer(self.feature)
        self.assertEqual([os.path.basename(r) for r in (una, otra)],
                         ["CopiaJAVA", "CopiaJAVA-proyecto-feature"])
        self.assertEqual({n: leer(os.path.join(una, n)) for n in os.listdir(una)}, antes)
        registro = self.registro(otra)
        self.assertEqual(registro["version"], 5)
        self.assertEqual(registro["raices"], dict.fromkeys(("A.java", "B.java"), self.feature))

    def test_con_la_carpeta_del_otro_elegida_va_a_su_lado(self):
        una = self.extraer(self.main)
        otra = self.extraer(self.feature, destino=una)
        self.assertEqual(otra, una + "-proyecto-feature")
        self.assertEqual(self.extraer(self.main, "si", destino=otra), una)

    def test_red_de_seguridad(self):
        una = self.extraer(self.main, nombre_carpeta="Mia")
        self.cambiar_copia(una)
        aviso = self.puente.revisar_formulario(self.de(self.feature, nombre_carpeta="Mia"))
        self.assertIn("otro workspace", aviso["destino"]["aviso"])

        otra = self.extraer(self.feature, lambda d: d["defecto"], nombre_carpeta="Mia")
        self.assertIn("proyecto", self.dialogos[-2]["texto"])
        self.assertEqual(otra, una + "-proyecto-feature")
        self.assertIn(b"mio", leer(os.path.join(una, "A.java")))
        # La segunda vez la propuesta ya es suya: se vacía como siempre
        self.assertEqual(self.extraer(self.feature, "otra", "si", nombre_carpeta="Mia"), otra)

        self.respuestas[:] = ["cancelar"]
        self.hacer("extraer", self.de(self.feature, nombre_carpeta="Mia"))
        self.assertIn(b"mio", leer(os.path.join(una, "A.java")))
        # De todos modos: el camino de antes, con su aviso de cambios sin devolver
        self.respuestas[:] = ["esta", "cancelar"]
        self.hacer("extraer", self.de(self.feature, nombre_carpeta="Mia"))
        self.assertEqual([b[0] for b in self.dialogos[-1]["botones"]],
                         ["devolver", "extraer", "cancelar"])
        self.assertIn(b"mio", leer(os.path.join(una, "A.java")))

    def test_la_propuesta_no_pisa_una_carpeta_que_no_es_de_extractj(self):
        una = self.extraer(self.main, nombre_carpeta="Mia")
        escribir(una + "-proyecto-feature" + os.sep + "apuntes.txt", "del usuario")
        self.assertEqual(self.extraer(self.feature, "otra", nombre_carpeta="Mia"),
                         una + "-proyecto-feature_2")

    def test_usar_esta_carpeta(self):
        mia = self.ruta("mia")
        os.makedirs(mia)
        self.extraer(self.main, modo_destino="aqui", destino=mia)
        otra = self.extraer(self.feature, "otra", modo_destino="aqui", destino=mia)
        self.assertEqual(otra, mia + "-proyecto-feature")
        self.assertEqual(self.registro(mia)["raices"]["A.java"], self.main)

    def test_registro_antiguo_se_deduce(self):
        copia = self.extraer(self.feature)
        datos = self.registro(copia)
        del datos["raices"]
        datos["version"] = 3
        escribir(os.path.join(copia, REGISTRO_ORIGENES), json.dumps(datos))
        for _ in range(2):                   # y con el worktree ya borrado
            raices = raices_de_registro(leer_registro_completo(copia))
            self.assertEqual(raices, dict.fromkeys(("A.java", "B.java"), self.feature))
            shutil.rmtree(self.feature, ignore_errors=True)


    def test_encima_de_un_registro_antiguo_se_apunta_el_workspace_borrado(self):
        dentro = self.crear_worktree(self.main, os.path.join("proyecto", ".trabajo", "f"), "f")
        self.poner(dentro, "Z", "de f")
        self.puente._detectar()
        mia = self.ruta("mia")
        os.makedirs(mia)
        self.extraer(dentro, modo_destino="aqui", destino=mia)
        self.hacer_antiguo(mia)
        self.borrar_worktree(dentro)
        self.extraer(self.main, "esta", modo_destino="aqui", destino=mia)
        self.assertEqual(self.registro(mia)["raices"], {
            "A.java": self.main, "B.java": self.main, "Z.java": dentro})


class Actualizar(CasoWorkspaces):

    def test_se_actualiza_desde_el_activo(self):
        self.poner(self.feature, "A", "de feature")
        copia = self.extraer(self.main)
        self.puente._cfg.raices_busqueda = [os.path.join(r, "src") for r in (self.main, self.feature)]
        self.cambiar(self.feature)
        self.assertEqual([r["ruta"] for r in self.puente.entrar_carpetas("actualizar", [copia])["raices"]],
                         [os.path.join(self.feature, "src")])
        self.hacer("analizar_actualizar")
        r = self.ver("actualizar")
        self.assertEqual(r["estados"], {"A": "cambiado", "B": "igual"})
        self.assertEqual(r["franja"],
                         "Estas copias salieron de proyecto; se actualizarán desde proyecto-feature.")
        self.respuestas[:] = ["aceptar"]
        self.hacer("aplicar", "actualizar")
        self.assertIn(b"de feature", leer(os.path.join(copia, "A.java")))
        registro = self.registro(copia)
        self.assertEqual(set(registro["raices"].values()), {self.feature})
        self.assertEqual(set(registro["ramas"].values()), {"feature"})
        # Y ahora vuelven a feature
        self.cambiar_copia(copia)
        self.assertEqual(self.analizar(copia)["filas"][0]["original"],
                         os.path.join(self.feature, SRC, "A.java"))

    def test_lo_que_no_se_actualiza_sigue_siendo_del_de_antes(self):
        self.poner(self.feature, "A", "de feature")
        os.remove(os.path.join(self.feature, SRC, "B.java"))
        copia = self.extraer(self.main)
        self.puente._cfg.raices_busqueda = [os.path.join(self.main, "src")]
        self.cambiar(self.feature)
        self.puente.entrar_carpetas("actualizar", [copia])
        self.hacer("analizar_actualizar")
        # Lo que no está en el activo no se coge del otro en silencio
        self.assertEqual(self.ver("actualizar")["estados"], {"A": "cambiado", "B": "no_encontrado"})
        self.puente.marcar_visibles("actualizar", "todos", False)
        antes = self.registro(copia)
        self.respuestas[:] = ["aceptar"]
        self.hacer("aplicar", "actualizar")
        self.assertEqual(self.registro(copia), antes)

    def test_cambiar_de_workspace_olvida_lo_analizado(self):
        copia = self.extraer(self.main)
        self.puente._cfg.raices_busqueda = [os.path.join(self.main, "src")]
        self.puente.entrar_carpetas("actualizar", [copia])
        self.hacer("analizar_actualizar")
        self.assertEqual(len(self.ver("actualizar")["filas"]), 2)
        self.cambiar(self.feature)
        self.assertEqual(self.ver("actualizar")["filas"], [])


class Devolver(CasoWorkspaces):

    def test_cada_copia_vuelve_al_suyo(self):
        copia = self.extraer(self.main)
        self.cambiar_copia(copia)
        self.cambiar(self.feature)
        r = self.analizar(copia)
        self.assertEqual(r["interruptor"], {
            "al_activo": False, "suyo": "proyecto", "activo": "proyecto-feature"})
        self.assertEqual((r["destino"], r["franja"]), ("", ""))
        self.respuestas[:] = ["aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual([self.lee(r, "A") for r in (self.main, self.feature)], ["mio", "de los dos"])

    def test_sin_copias_de_otro_no_hay_interruptor(self):
        copia = self.extraer(self.main)
        self.assertIsNone(self.analizar(copia)["interruptor"])

    def test_al_activo_y_deshacer(self):
        copia = self.extraer(self.main)
        self.cambiar_copia(copia)
        antes = self.registro(copia)
        base = leer_base(copia, "A.java", antes["huellas"]["A.java"])
        self.cambiar(self.feature)
        r = self.analizar(copia, al_activo=True)
        self.assertEqual((r["estados"], r["destino"]),
                         ({"A": "cambiado", "B": "igual"}, "proyecto-feature"))
        self.assertEqual(r["franja"], "")    # sin el aviso de otra rama
        self.respuestas[:] = ["si", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertIn("proyecto-feature, aunque salió de proyecto", self.dialogos[-2]["texto"])
        self.assertEqual([self.lee(r, "A") for r in (self.main, self.feature)], ["de los dos", "mio"])
        # Lo devuelto es de feature; lo demás sigue siendo de main
        ahora = self.registro(copia)
        self.assertEqual(ahora["raices"], {"A.java": self.feature, "B.java": self.main})
        self.assertEqual(ahora["ramas"], {"A.java": "feature", "B.java": "main"})
        self.assertIn(b"mio", leer_base(copia, "A.java", ahora["huellas"]["A.java"]))

        self.respuestas[:] = ["si", "aceptar"]
        self.assertTrue(self.hacer("deshacer", self.puente.ver_historial({})["filas"][0]["id"]))
        self.assertEqual(self.registro(copia), antes)
        self.assertEqual(leer_base(copia, "A.java", antes["huellas"]["A.java"]), base)
        self.assertEqual(self.lee(self.feature, "A"), "de los dos")
        self.assertEqual(self.ver()["estados"], {"A": "cambiado", "B": "igual"})
        self.assertEqual(self.ver()["interruptor"]["suyo"], "proyecto")

    def test_conflicto_y_deshacer(self):
        copia = self.extraer(self.main)
        self.cambiar_copia(copia)
        self.poner(self.feature, "A", "otra cosa")
        antes = self.registro(copia)
        base = leer_base(copia, "A.java", antes["huellas"]["A.java"])
        self.cambiar(self.feature)
        r = self.analizar(copia, al_activo=True)
        self.assertEqual((r["estados"]["A"], r["marcados"]), ("conflicto", 0))
        self.marcar("A")
        self.respuestas[:] = ["si", "si", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(self.lee(self.feature, "A"), "mio")
        self.respuestas[:] = ["si", "aceptar"]
        self.hacer("deshacer", self.puente.ver_historial({})["filas"][0]["id"])
        self.assertEqual(self.lee(self.feature, "A"), "otra cosa")
        self.assertEqual(self.registro(copia), antes)
        self.assertEqual(leer_base(copia, "A.java", antes["huellas"]["A.java"]), base)

    def test_si_falta_el_texto_base_se_queda_sin_el(self):
        copia = self.extraer(self.main)
        self.cambiar_copia(copia)
        self.cambiar(self.feature)
        self.analizar(copia, al_activo=True)
        self.respuestas[:] = ["si", "aceptar"]
        self.hacer("aplicar", "devolver")
        seguridad = self.puente._cfg.historial[0]["copia_seguridad"]
        previo = leer_contenido_guardado(seguridad)["ficheros"][0]["previo"]
        os.remove(os.path.join(seguridad, "_bases", previo["base"]))
        self.respuestas[:] = ["si", "aceptar"]
        self.hacer("deshacer", self.puente.ver_historial({})["filas"][0]["id"])
        self.assertIsNone(leer_base(copia, "A.java", self.registro(copia)["huellas"]["A.java"]))

    def test_crear_en_el_activo_y_deshacer(self):
        copia = self.extraer(self.main)
        self.cambiar_copia(copia)
        antes = self.registro(copia)
        shutil.rmtree(os.path.join(self.feature, "src"))
        self.cambiar(self.feature)
        self.assertEqual(self.analizar(copia, al_activo=True)["estados"], {"A": "crear", "B": "crear"})
        self.marcar("A")
        self.respuestas[:] = ["si", "crear", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(self.lee(self.feature, "A"), "mio")
        self.respuestas[:] = ["si", "aceptar"]
        self.hacer("deshacer", self.puente.ver_historial({})["filas"][0]["id"])
        self.assertFalse(os.path.exists(os.path.join(self.feature, "src")))
        self.assertEqual(self.registro(copia), antes)

    def test_no_se_recuerda(self):
        copia = self.extraer(self.main)
        self.cambiar_copia(copia)
        self.cambiar(self.feature)
        self.assertTrue(self.analizar(copia, al_activo=True)["interruptor"]["al_activo"])
        self.puente.salir_de_devolver()
        self.assertEqual(self.ver()["filas"], [])
        self.assertFalse(self.analizar(copia)["interruptor"]["al_activo"])
        self.puente.salir_de_devolver()      # sin haberlo cambiado, la tabla se queda
        self.assertEqual(len(self.ver()["filas"]), 2)

    def test_workspace_borrado_no_crea_carpetas(self):
        copia = self.extraer(self.feature)
        self.cambiar_copia(copia)
        self.borrar_worktree(self.feature)
        r = self.analizar(copia)
        self.assertEqual((r["estados"], r["marcados"], r["borrado"]),
                         ({"A": "sin_workspace", "B": "sin_workspace"}, 0, True))
        self.assertIn("«proyecto-feature» ya no existe", r["franja"])
        self.marcar("A", "B")
        self.hacer("aplicar", "devolver")
        self.assertFalse(os.path.exists(self.feature))
        r = self.analizar(copia, al_activo=True)
        self.assertEqual((r["estados"], r["destino"]), ({"A": "cambiado", "B": "igual"}, "proyecto"))
        self.respuestas[:] = ["si", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(self.lee(self.main, "A"), "mio")

    def test_workspace_borrado_con_un_registro_antiguo(self):
        """El registro no dice la raíz: subiendo se daría con el repositorio principal, o con
        nada, y se ofrecería crear las carpetas en la ruta muerta."""
        for nombre, ramas in (("dentro", True), ("dentro2", False), ("fuera", False)):
            with self.subTest(nombre):
                donde = os.path.join("proyecto", ".trabajo", nombre) if nombre != "fuera" else nombre
                raiz = self.crear_worktree(self.main, donde, nombre)
                for fichero in ("A", "B"):
                    self.poner(raiz, fichero, "de los dos")
                self.puente._detectar()
                copia = self.extraer(raiz)
                self.cambiar_copia(copia, texto=nombre)
                self.hacer_antiguo(copia, ramas)
                self.borrar_worktree(raiz)
                r = self.analizar(copia)
                self.assertEqual(r["estados"], {"A": "sin_workspace", "B": "sin_workspace"})
                self.assertEqual(r["interruptor"]["suyo"], nombre)
                # Al activo; lo que no se devuelve sigue siendo del borrado
                self.assertEqual(self.analizar(copia, al_activo=True)["estados"]["A"], "cambiado")
                self.respuestas[:] = ["si", "aceptar"]
                self.hacer("aplicar", "devolver")
                self.assertEqual(self.lee(self.main, "A"), nombre)
                self.assertEqual(self.registro(copia)["raices"], {"A.java": self.main, "B.java": raiz})
                self.assertFalse(os.path.exists(raiz))
                self.respuestas[:] = ["si", "aceptar"]
                self.hacer("deshacer", self.puente.ver_historial({})["filas"][0]["id"])
                self.assertEqual(set(self.registro(copia)["raices"].values()), {raiz})

    def dos_copias(self, una="de la primera", otra="de la segunda"):
        """La misma A.java, editada en las copias de main y en las de feature."""
        copias = self.extraer(self.main), self.extraer(self.feature)
        for copia, texto in zip(copias, (una, otra)):
            self.cambiar_copia(copia, texto=texto)
        return copias

    def marcadas(self):
        return [(f["carpeta"], f["marcado"]) for f in self.ver()["filas"] if f["fichero"] == "A.java"]

    def marcar_en(self, *carpetas):
        for fila in self.ver()["filas"]:
            self.puente.marcar("devolver", fila["id"],
                               fila["fichero"] == "A.java" and fila["carpeta"] in carpetas)

    def marcar_todas_por_dentro(self):
        """Desde la pantalla no se puede: es para la última defensa."""
        for fila in self.puente._revisiones["devolver"].filas:
            fila["marcado"] = fila["nombre"] == "A.java"

    def test_dos_copias_distintas_no_caben_en_el_mismo_original(self):
        copias = self.dos_copias()
        nombres = [os.path.basename(c) for c in copias]
        self.assertEqual(self.analizar(*copias)["marcados"], 2)      # cada una al suyo: caben
        self.cambiar(self.feature)
        r = self.analizar(*copias, al_activo=True)
        self.assertEqual(self.marcadas(), [(n, False) for n in nombres])
        self.assertIn("copias distintas de A.java", r["franja"])
        self.assertTrue(r["filas"][0]["choca"])
        self.puente.marcar_visibles("devolver", "todos", True)       # «Marcar cambiados» tampoco
        self.assertEqual(self.ver()["marcados"], 0)

        self.marcar_en(*nombres)             # solo se queda la última
        self.assertEqual(self.marcadas(), [(nombres[0], False), (nombres[1], True)])
        self.marcar_todas_por_dentro()       # y si llegaran a estar las dos, no va ninguna
        self.respuestas[:] = ["aceptar"]
        self.assertIsNone(self.hacer("aplicar", "devolver"))
        for copia in copias:
            self.assertIn(copia, self.dialogos[-1]["texto"])
        self.assertEqual(self.lee(self.feature, "A"), "de los dos")

        self.marcar_en(nombres[0])
        self.respuestas[:] = ["si", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(self.lee(self.feature, "A"), "de la primera")
        self.assertEqual({f["carpeta"]: f["estado"] for f in self.ver()["filas"]
                          if f["fichero"] == "A.java"}, dict(zip(nombres, ("devuelto", "no_elegida"))))
        self.assertEqual(self.ver()["franja"], "")
        self.analizar(*copias)
        self.assertEqual({f["estado"] for f in self.ver()["filas"] if f["fichero"] == "A.java"},
                         {"igual", "no_elegida"})
        for copia, cambiados in zip(copias, (0, 1)):
            self.assertEqual(cambios_sin_devolver(copia), (cambiados, 0))
        # Y al deshacer vuelven a chocar... pero solo contra el activo
        self.respuestas[:] = ["si", "aceptar"]
        self.hacer("deshacer", self.puente.ver_historial({})["filas"][0]["id"])
        self.analizar(*copias, al_activo=True)
        self.assertEqual(self.marcadas(), [(n, False) for n in nombres])

    def test_no_elegida_solo_para_ese_original(self):
        """La de main se descarta en el activo; en el suyo sigue siendo un cambio por devolver."""
        copias = self.dos_copias()
        nombres = [os.path.basename(c) for c in copias]
        self.cambiar(self.feature)
        self.analizar(*copias, al_activo=True)
        self.marcar_en(nombres[1])
        self.respuestas[:] = ["aceptar"]
        self.hacer("aplicar", "devolver")
        for al_activo, estado in ((True, "no_elegida"), (False, "cambiado")):
            self.analizar(*copias, al_activo=al_activo)
            self.assertEqual({f["carpeta"]: f["estado"] for f in self.ver()["filas"]
                              if f["fichero"] == "A.java"}, dict(zip(nombres, (estado, "igual"))))

    def test_dos_copias_distintas_que_se_iban_a_crear(self):
        copias = self.dos_copias()
        nombres = [os.path.basename(c) for c in copias]
        os.remove(os.path.join(self.feature, SRC, "A.java"))
        self.cambiar(self.feature)
        self.assertIn("A.java", self.analizar(*copias, al_activo=True)["franja"])
        self.marcar_todas_por_dentro()
        self.respuestas[:] = ["aceptar"]
        self.assertIsNone(self.hacer("aplicar", "devolver"))
        self.assertFalse(os.path.exists(os.path.join(self.feature, SRC, "A.java")))
        self.marcar_en(nombres[1])
        self.respuestas[:] = ["crear", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(self.lee(self.feature, "A"), "de la segunda")
        self.assertEqual({f["carpeta"]: f["estado"] for f in self.ver()["filas"]
                          if f["fichero"] == "A.java"}, dict(zip(nombres, ("no_elegida", "creado"))))

    def test_las_demas_se_pueden_devolver_aunque_choquen_dos(self):
        copias = self.dos_copias()
        self.cambiar_copia(copias[0], "B", "nuevo")
        self.cambiar(self.feature)
        self.assertEqual(self.analizar(*copias, al_activo=True)["marcados"], 1)
        for fila in self.puente._revisiones["devolver"].filas:       # por dentro, las dos
            fila["marcado"] = fila["marcado"] or fila["nombre"] == "A.java"
        self.respuestas[:] = ["resto", "si", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual([self.lee(self.feature, n) for n in "AB"], ["de los dos", "nuevo"])

    def test_dos_copias_iguales_si_caben(self):
        copias = self.dos_copias("lo mismo", "lo mismo")
        escribir(os.path.join(copias[1], "A.java"),          # aunque cambien los saltos de línea
                 leer(os.path.join(copias[1], "A.java")).replace(b"\n", b"\r\n"))
        self.cambiar(self.feature)
        r = self.analizar(*copias, al_activo=True)
        self.assertEqual((r["marcados"], r["franja"]), (2, ""))
        self.respuestas[:] = ["si", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertEqual(self.lee(self.feature, "A"), "lo mismo")
        self.respuestas[:] = ["si", "aceptar"]
        self.hacer("deshacer", self.puente.ver_historial({})["filas"][0]["id"])
        self.assertEqual(self.lee(self.feature, "A"), "de los dos")

    def test_borrado_entre_el_analisis_y_devolver(self):
        copia = self.extraer(self.feature)
        os.remove(os.path.join(self.feature, SRC, "A.java"))
        self.assertEqual(self.analizar(copia)["estados"]["A"], "crear")
        self.marcar("A")
        self.borrar_worktree(self.feature)
        self.respuestas[:] = ["crear", "aceptar"]
        self.hacer("aplicar", "devolver")
        self.assertFalse(os.path.exists(self.feature))

    def test_deshacer_en_un_workspace_borrado_no_lo_recrea(self):
        copia = self.extraer(self.feature)
        self.cambiar_copia(copia)
        self.analizar(copia)
        self.respuestas[:] = ["aceptar"]
        self.hacer("aplicar", "devolver")
        self.borrar_worktree(self.feature)
        self.respuestas[:] = ["si", "aceptar"]
        self.assertFalse(self.hacer("deshacer", self.puente.ver_historial({})["filas"][0]["id"]))
        self.assertFalse(os.path.exists(self.feature))

    def test_un_fichero_nuevo_va_al_workspace_de_su_carpeta(self):
        self.puente._cfg.raices_busqueda = [os.path.join(self.main, "src")]
        mia = self.ruta("mia")
        escribir(os.path.join(mia, "C.java"), "package com.x;\n// nuevo\n")
        self.extraer(self.feature, modo_destino="aqui", destino=mia)
        self.assertEqual(self.analizar(mia)["estados"]["C"], "crear")
        fila = next(f for f in self.ver()["filas"] if f["fichero"] == "C.java")
        self.assertIn(self.feature, fila["texto_origen"])


class Ajustes(CasoWorkspaces):

    def poner_ajuste(self, clave, valor):
        return self.hacer("cambiar_ajuste", clave, valor)

    def nombres(self):
        return [w["nombre"] for p in self.puente._ver_workspaces()["proyectos"] for w in p["workspaces"]]

    def test_renombrar(self):
        quien = self.id_de(self.feature)
        self.assertEqual(self.poner_ajuste("workspace_nombre", {"id": quien, "nombre": " Mejora "})["error"], "")
        self.assertEqual(self.nombres(), ["proyecto", "Mejora"])
        self.assertTrue(self.extraer(self.feature).endswith("CopiaJAVA-Mejora"))
        for malo in ("PROYECTO", "???"):
            self.assertTrue(self.poner_ajuste("workspace_nombre", {"id": quien, "nombre": malo})["error"])
        self.poner_ajuste("workspace_nombre", {"id": quien, "nombre": ""})
        self.assertEqual(self.nombres(), ["proyecto", "proyecto-feature"])

    def test_anadir_un_clon(self):
        self.assertIn("git", self.poner_ajuste("workspace_nuevo", self.ruta("salida"))["error"])
        self.assertIn("Ya está", self.poner_ajuste("workspace_nuevo", self.feature)["error"])
        clon = self.crear_repo("clon")
        self.assertEqual(self.poner_ajuste("workspace_nuevo", os.path.join(clon, "src"))["error"], "")
        self.assertEqual(self.nombres(), ["proyecto", "clon", "proyecto-feature"])
        self.assertIn("Ya está", self.poner_ajuste("workspace_nuevo", clon)["error"])
        self.poner_ajuste("workspace_quitado", self.id_de(clon))
        self.assertEqual(self.nombres(), ["proyecto", "proyecto-feature"])

    def test_si_hay_varios_proyectos_se_pregunta(self):
        otro, clon = self.crear_repo("otro"), self.crear_repo("clon")
        self.puente._detectar([otro])
        self.respuestas[:] = [lambda d: next(o for o in d["opciones"] if o.startswith("otro"))]
        r = self.poner_ajuste("workspace_nuevo", clon)
        self.assertEqual([(p["nombre"], len(p["workspaces"])) for p in r["workspaces"]["proyectos"]],
                         [("otro", 2), ("proyecto", 2)])
        self.assertEqual(normalizar_ruta(self.puente._ws.al_activo(os.path.join(clon, "src"))),
                         normalizar_ruta(os.path.join(otro, "src")))
