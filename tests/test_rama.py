import os

from extractj.git import rama_git
from extractj.revision import aviso_ramas
from tests.comun import CasoTemporal, escribir


class Rama(CasoTemporal):

    def repo(self, head, *partes):
        escribir(self.ruta(*(partes + (".git", "HEAD"))), head)
        carpeta = self.ruta(*(partes + ("src", "com")))
        os.makedirs(carpeta, exist_ok=True)
        return carpeta

    def test_rama(self):
        self.assertEqual(rama_git(self.repo("ref: refs/heads/feature/x\n", "r")),
                         "feature/x")

    def test_separado(self):
        self.assertEqual(rama_git(self.repo("1A2B3C4" + "d" * 33 + "\n", "r")),
                         "separado en 1a2b3c4")

    def test_git_como_fichero(self):
        for indice, destino in enumerate((self.ruta("real"), "../real")):
            escribir(self.ruta("real", "HEAD"), "ref: refs/heads/otra\n")
            raiz = self.ruta("wt%d" % indice)
            escribir(os.path.join(raiz, ".git"), "gitdir: %s\n" % destino)
            self.assertEqual(rama_git(raiz), "otra")

    def test_sin_repo_y_raros(self):
        os.makedirs(self.ruta("suelta"))
        self.assertEqual(rama_git(self.ruta("suelta")), "")
        self.assertEqual(rama_git(self.repo("ref: refs/heads/.invalid", "r")), "")
        self.assertEqual(rama_git(self.repo("basura", "r2")), "")
        escribir(self.ruta("r3", ".git"), "gitdir: no/existe")
        self.assertEqual(rama_git(self.ruta("r3")), "")

    def test_carpeta_que_no_existe_en_esta_rama(self):
        carpeta = self.repo("ref: refs/heads/master", "r")
        self.assertEqual(rama_git(os.path.join(carpeta, "nueva", "mas")), "master")

    def test_cache(self):
        cache = {}
        carpeta = self.repo("ref: refs/heads/a", "r")
        self.assertEqual(rama_git(carpeta, cache), "a")
        self.repo("ref: refs/heads/b", "r")
        self.assertEqual(rama_git(os.path.dirname(carpeta), cache), "a")
        self.assertEqual(rama_git(carpeta, {}), "b")

    def test_aviso(self):
        def fila(rama, actual):
            return {"rama": rama, "rama_actual": actual}
        self.assertEqual(aviso_ramas([fila("a", "a"), fila("", "b"), fila("a", "")]), "")
        self.assertEqual(aviso_ramas([fila("x", "master")]),
                         "Extrajiste en «x» y ahora el repo está en «master»")
        self.assertIn("(1 de 2 ficheros)", aviso_ramas([fila("x", "m"), fila("", "m")]))
