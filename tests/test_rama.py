# -*- coding: utf-8 -*-
import os

from tests.comun import CasoInterfaz, CasoTemporal, ej, escribir, leer


class Rama(CasoTemporal):

    def repo(self, head, *partes):
        escribir(self.ruta(*(partes + (".git", "HEAD"))), head)
        carpeta = self.ruta(*(partes + ("src", "com")))
        os.makedirs(carpeta, exist_ok=True)
        return carpeta

    def test_rama(self):
        self.assertEqual(ej.rama_git(self.repo("ref: refs/heads/feature/x\n", "r")),
                         "feature/x")

    def test_separado(self):
        self.assertEqual(ej.rama_git(self.repo("1A2B3C4" + "d" * 33 + "\n", "r")),
                         "separado en 1a2b3c4")

    def test_git_como_fichero(self):
        for indice, destino in enumerate((self.ruta("real"), "../real")):
            escribir(self.ruta("real", "HEAD"), "ref: refs/heads/otra\n")
            raiz = self.ruta("wt%d" % indice)
            escribir(os.path.join(raiz, ".git"), "gitdir: %s\n" % destino)
            self.assertEqual(ej.rama_git(raiz), "otra")

    def test_sin_repo_y_raros(self):
        os.makedirs(self.ruta("suelta"))
        self.assertEqual(ej.rama_git(self.ruta("suelta")), "")
        self.assertEqual(ej.rama_git(self.repo("ref: refs/heads/.invalid", "r")), "")
        self.assertEqual(ej.rama_git(self.repo("basura", "r2")), "")
        escribir(self.ruta("r3", ".git"), "gitdir: no/existe")
        self.assertEqual(ej.rama_git(self.ruta("r3")), "")

    def test_carpeta_que_no_existe_en_esta_rama(self):
        carpeta = self.repo("ref: refs/heads/master", "r")
        self.assertEqual(ej.rama_git(os.path.join(carpeta, "nueva", "mas")), "master")

    def test_cache(self):
        cache = {}
        carpeta = self.repo("ref: refs/heads/a", "r")
        self.assertEqual(ej.rama_git(carpeta, cache), "a")
        self.repo("ref: refs/heads/b", "r")
        self.assertEqual(ej.rama_git(os.path.dirname(carpeta), cache), "a")
        self.assertEqual(ej.rama_git(carpeta, {}), "b")

    def test_aviso(self):
        def fila(rama, actual):
            return {"rama": rama, "rama_actual": actual}
        self.assertEqual(ej.aviso_ramas([fila("a", "a"), fila("", "b"), fila("a", "")]), "")
        self.assertEqual(ej.aviso_ramas([fila("x", "master")]),
                         "Extrajiste en 'x' y ahora el repo esta en 'master'")
        self.assertIn("(1 de 2 ficheros)", ej.aviso_ramas([fila("x", "m"), fila("", "m")]))


class RamaInterfaz(CasoInterfaz):

    def head(self, rama):
        escribir(self.ruta("repo", ".git", "HEAD"), "ref: refs/heads/%s\n" % rama)

    def test_de_extraer_a_devolver(self):
        app = self.abrir_app()
        self.head("feature/x")
        original = escribir(self.ruta("repo", "src", "A.java"), "a")
        self.extraer(self.ruta("repo", "src"))
        copia = self.ruta("destino", "CopiaJAVA")
        self.assertEqual(ej.leer_registro_completo(copia)["ramas"], {"A.java": "feature/x"})
        self.assertEqual(app.config_app.historial[0]["ramas"], ["feature/x"])
        escribir(os.path.join(copia, "A.java"), "a retocada")

        # En su rama no hay franja.
        app._abrir_devolver([copia])
        pantalla = app.pantalla_actual()
        self.esperar(lambda: pantalla.filas)
        self.assertFalse(pantalla.franja.winfo_ismapped())

        # La rama cambia despues de analizar: lo ve al devolver y pregunta.
        self.head("master")
        self.avisos.clear()
        self.respuesta = False
        pantalla._aplicar()
        self.assertIn("de 'feature/x' a 'master'", self.avisos[0][1])
        self.assertEqual(leer(original), b"a")
        app.update()
        self.assertTrue(pantalla.franja.winfo_ismapped())
        pantalla.tabla.arbol.selection_set("0")
        app.update()
        self.assertIn("'master'", pantalla.var_explicacion.get())

        self.respuesta = True
        pantalla._aplicar()
        app.update()
        self.assertEqual(leer(original), b"a retocada")
        self.assertEqual(ej.leer_registro_completo(copia)["ramas"], {"A.java": "master"})
        self.assertFalse(pantalla.franja.winfo_ismapped())

    def test_actualizar_e_historial(self):
        self.head("feature/x")
        original = escribir(self.ruta("repo", "src", "A.java"), "a")
        app = self.abrir_app({"raices_busqueda": [self.ruta("repo", "src")]})
        self.extraer(self.ruta("repo", "src"))
        copia = self.ruta("destino", "CopiaJAVA")
        self.head("master")
        escribir(original, "a nueva")
        app._abrir_actualizar(copia)
        pantalla = app.pantalla_actual()
        self.esperar(lambda: pantalla.filas)
        self.assertTrue(pantalla.franja.winfo_ismapped())
        pantalla._aplicar()
        app.update()
        self.assertFalse(pantalla.franja.winfo_ismapped())
        self.assertEqual(ej.leer_registro_completo(copia)["ramas"], {"A.java": "master"})

        app._abrir_historial()
        historial = app.pantalla_actual()
        historial.var_texto.set("feature/x")
        self.assertEqual(len(historial.visibles), 1)
        fila = historial.tabla.item(historial.tabla.get_children()[0], "values")
        self.assertIn("feature/x", fila)
