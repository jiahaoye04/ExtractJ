import unittest

from extractj.revision import (
    ESTADOS, ESTADOS_DEVOLVER, GRUPOS_ACTUALIZAR, GRUPOS_DEVOLVER, ORDEN_ESTADOS, contar_grupos,
    ordenar_filas,
)


def fila(nombre, estado="igual", origen="C:\\o", marcado=False, carpeta="C:\\copia", via=""):
    return {"nombre": nombre, "estado": estado, "origen": origen, "marcado": marcado,
            "carpeta": carpeta, "via": via, "candidatos": [], "local": ""}


def nombres(filas):
    return [f["nombre"] for f in filas]


class Orden(unittest.TestCase):

    def test_estados_por_importancia(self):
        esperado = ["conflicto", "cambiado", "sin_referencia", "crear", "varios",
                    "no_registrado", "no_encontrado", "error", "devuelto", "creado",
                    "origen_nuevo",
                    "ignorado", "igual"]
        filas = [fila(e, e) for e in sorted(esperado)]
        self.assertEqual(nombres(ordenar_filas(filas, "estado")), esperado)
        self.assertEqual(nombres(ordenar_filas(filas, "estado", True)), esperado[::-1])

    def test_todos_los_estados_tienen_prioridad(self):
        self.assertEqual(set(ORDEN_ESTADOS), set(ESTADOS) | set(ESTADOS_DEVOLVER))

    def test_sin_mayusculas_ni_tildes(self):
        filas = [fila("zeta"), fila("Árbol"), fila("arco"), fila("Ñu"), fila("nube")]
        self.assertEqual(nombres(ordenar_filas(filas, "fichero")),
                         ["Árbol", "arco", "Ñu", "nube", "zeta"])

    def test_desempate_por_fichero_tambien_invertido(self):
        filas = [fila("b", "igual"), fila("a", "igual"), fila("c", "cambiado")]
        self.assertEqual(nombres(ordenar_filas(filas, "estado")), ["c", "a", "b"])
        self.assertEqual(nombres(ordenar_filas(filas, "estado", True)), ["a", "b", "c"])

    def test_otras_columnas(self):
        filas = [fila("1", origen=None), fila("2", origen="C:\\b"), fila("3", origen="C:\\A")]
        self.assertEqual(nombres(ordenar_filas(filas, "origen")), ["3", "2", "1"])
        filas = [fila("1", carpeta="C:\\x\\Zeta"), fila("2", carpeta="C:\\z\\alfa")]
        self.assertEqual(nombres(ordenar_filas(filas, "carpeta")), ["2", "1"])
        filas = [fila("1", via="registro"), fila("2", via="nombre")]
        self.assertEqual(nombres(ordenar_filas(filas, "via")), ["2", "1"])


class Pestanas(unittest.TestCase):

    def test_cada_estado_cae_en_un_solo_grupo(self):
        for grupos, estados in ((GRUPOS_DEVOLVER, ESTADOS_DEVOLVER),
                                (GRUPOS_ACTUALIZAR, ESTADOS)):
            for estado in estados:
                en = [c for c, e in grupos if e and estado in e]
                self.assertEqual(len(en), 1, estado)

    def test_contadores(self):
        filas = [fila("a", "cambiado", marcado=True), fila("b", "conflicto"),
                 fila("c", "sin_referencia"), fila("d", "devuelto"), fila("e", "igual"),
                 fila("f", "origen_nuevo"), fila("g", "no_registrado"), fila("h", "varios"),
                 fila("i", "no_encontrado"), fila("j", "error"), fila("k", "crear"),
                 fila("l", "ignorado"), fila("m", "creado")]
        # Lo que no viene de la extracción, o no está en el origen, es un problema; lo
        # ignorado ya no
        self.assertEqual(contar_grupos(filas, GRUPOS_DEVOLVER), {
            "todos": 13, "marcados": 1, "pendientes": 3, "hechos": 2,
            "sin_cambios": 3, "problemas": 5})
