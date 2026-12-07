# -*- coding: utf-8 -*-
import unittest

from tests.comun import CasoInterfaz, ej, escribir, leer


def fila(nombre, estado="igual", origen="C:\\o", marcado=False, carpeta="C:\\copia", via=""):
    return {"nombre": nombre, "estado": estado, "origen": origen, "marcado": marcado,
            "carpeta": carpeta, "via": via, "candidatos": [], "local": ""}


def nombres(filas):
    return [f["nombre"] for f in filas]


class Orden(unittest.TestCase):

    def test_estados_por_importancia(self):
        esperado = ["conflicto", "cambiado", "sin_referencia", "varios", "no_encontrado",
                    "error", "devuelto", "origen_nuevo", "no_registrado", "igual"]
        filas = [fila(e, e) for e in sorted(esperado)]
        self.assertEqual(nombres(ej.ordenar_filas(filas, "estado")), esperado)
        self.assertEqual(nombres(ej.ordenar_filas(filas, "estado", True)), esperado[::-1])

    def test_todos_los_estados_tienen_prioridad(self):
        self.assertEqual(set(ej.ORDEN_ESTADOS), set(ej.ESTADOS) | set(ej.ESTADOS_DEVOLVER))

    def test_sin_mayusculas_ni_tildes(self):
        filas = [fila("zeta"), fila("Árbol"), fila("arco"), fila("Ñu"), fila("nube")]
        self.assertEqual(nombres(ej.ordenar_filas(filas, "fichero")),
                         ["Árbol", "arco", "Ñu", "nube", "zeta"])

    def test_desempate_por_fichero_tambien_invertido(self):
        filas = [fila("b", "igual"), fila("a", "igual"), fila("c", "cambiado")]
        self.assertEqual(nombres(ej.ordenar_filas(filas, "estado")), ["c", "a", "b"])
        self.assertEqual(nombres(ej.ordenar_filas(filas, "estado", True)), ["a", "b", "c"])

    def test_otras_columnas(self):
        filas = [fila("1", origen=None), fila("2", origen="C:\\b"), fila("3", origen="C:\\A")]
        self.assertEqual(nombres(ej.ordenar_filas(filas, "origen")), ["3", "2", "1"])
        filas = [fila("1", carpeta="C:\\x\\Zeta"), fila("2", carpeta="C:\\z\\alfa")]
        self.assertEqual(nombres(ej.ordenar_filas(filas, "carpeta")), ["2", "1"])
        filas = [fila("1", via="registro"), fila("2", via="nombre")]
        self.assertEqual(nombres(ej.ordenar_filas(filas, "via")), ["2", "1"])


class Pestanas(unittest.TestCase):

    def test_cada_estado_cae_en_un_solo_grupo(self):
        for grupos, estados in ((ej.GRUPOS_DEVOLVER, ej.ESTADOS_DEVOLVER),
                                (ej.GRUPOS_ACTUALIZAR, ej.ESTADOS)):
            for estado in estados:
                en = [c for c, _, e in grupos if e and estado in e]
                self.assertEqual(len(en), 1, estado)

    def test_contadores(self):
        filas = [fila("a", "cambiado", marcado=True), fila("b", "conflicto"),
                 fila("c", "sin_referencia"), fila("d", "devuelto"), fila("e", "igual"),
                 fila("f", "origen_nuevo"), fila("g", "no_registrado"), fila("h", "varios"),
                 fila("i", "no_encontrado"), fila("j", "error")]
        self.assertEqual(ej.contar_grupos(filas, ej.GRUPOS_DEVOLVER), {
            "todos": 10, "marcados": 1, "pendientes": 3, "hechos": 1,
            "sin_cambios": 3, "problemas": 3})


class TablaEnPantalla(CasoInterfaz):

    def preparar(self):
        app = self.abrir_app()
        for nombre in ("A", "B", "C", "D"):
            escribir(self.ruta("src", "p", nombre + ".java"), "class %s {}" % nombre)
        self.extraer(self.ruta("src"))
        self.copia = self.ruta("destino", "CopiaJAVA")
        escribir(self.copia + "\\B.java", "class B { int b; }")
        escribir(self.copia + "\\C.java", "class C { int c; }")
        escribir(self.copia + "\\D.java", "class D { int d; }")
        escribir(self.ruta("src", "p", "D.java"), "class D { long d; }")
        app._abrir_devolver([self.copia])
        self.pantalla = app.pantalla_actual()
        self.esperar(lambda: self.pantalla.filas and not self.pantalla.analizando())
        self.tabla = self.pantalla.tabla
        return app

    def en_pantalla(self):
        return [self.tabla.arbol.set(i, "fichero") for i in self.tabla.arbol.get_children()]

    def test_orden_y_flecha(self):
        app = self.preparar()
        self.assertEqual(self.en_pantalla(), ["D.java", "B.java", "C.java", "A.java"])
        self.tabla.ordenar_por("fichero")
        self.assertEqual(self.en_pantalla(), ["A.java", "B.java", "C.java", "D.java"])
        self.assertIn("\u25b2", self.tabla.arbol.heading("fichero", "text"))
        self.tabla.ordenar_por("fichero")
        self.assertEqual(self.en_pantalla(), ["D.java", "C.java", "B.java", "A.java"])
        self.assertIn("\u25bc", self.tabla.arbol.heading("fichero", "text"))
        self.assertEqual(self.leer_config()["interfaz"]["orden"]["devolver"],
                         {"columna": "fichero", "inverso": True})
        # Se mantiene al cambiar de pestana, al reanalizar y al reabrir.
        self.tabla.elegir_grupo("pendientes")
        self.assertEqual(self.en_pantalla(), ["D.java", "C.java", "B.java"])
        self.pantalla._analizar()
        self.esperar(lambda: not self.pantalla.analizando())
        self.assertEqual(self.en_pantalla(), ["D.java", "C.java", "B.java"])
        app.volver()
        app._abrir_devolver([self.copia])
        self.pantalla = app.pantalla_actual()
        self.tabla = self.pantalla.tabla
        self.esperar(lambda: self.pantalla.filas)
        self.assertEqual(self.en_pantalla(), ["D.java", "C.java", "B.java", "A.java"])

    def test_marcar_solo_lo_visible_y_aplicar_todo(self):
        self.preparar()
        tabla = self.tabla
        self.assertEqual(tabla.pestanas["marcados"].cget("text"), "Marcados (2)")
        tabla.elegir_grupo("sin_cambios")
        tabla.marcar_visibles(False)              # B y C no se ven: siguen marcados
        self.assertEqual(tabla.pestanas["marcados"].cget("text"), "Marcados (2)")
        tabla.elegir_grupo("pendientes")
        iid_d = next(i for i in tabla.arbol.get_children()
                     if tabla.arbol.set(i, "fichero") == "D.java")
        tabla.alternar(iid_d)
        self.assertEqual(tabla.pestanas["marcados"].cget("text"), "Marcados (3)")
        tabla.elegir_grupo("marcados")
        tabla.alternar(iid_d)
        self.assertEqual(self.en_pantalla(), ["B.java", "C.java"])
        tabla.elegir_grupo("hechos")              # no se ve ninguno de los marcados
        self.pantalla._aplicar()
        self.assertEqual(self.en_pantalla(), ["B.java", "C.java"])
        self.assertEqual(tabla.pestanas["marcados"].cget("text"), "Marcados (0)")
        self.assertEqual(tabla.pestanas["marcados"].cget("style"), "PestanaVacia.TButton")
        self.assertEqual(leer(self.ruta("src", "p", "B.java")), b"class B { int b; }")
        self.assertEqual(leer(self.ruta("src", "p", "D.java")), b"class D { long d; }")

    def test_actualizar_usa_la_misma_tabla(self):
        app = self.abrir_app({"raices_busqueda": [self.ruta("src")]})
        escribir(self.ruta("src", "p", "A.java"), "package p; class A { int nuevo; }")
        escribir(self.ruta("src", "p", "B.java"), "package p; class B {}")
        escribir(self.ruta("Constante", "A.java"), "package p; class A {}")
        escribir(self.ruta("Constante", "B.java"), "package p; class B {}")
        escribir(self.ruta("Constante", "X.java"), "package p; class X {}")
        app._abrir_actualizar(self.ruta("Constante"))
        self.pantalla = app.pantalla_actual()
        self.esperar(lambda: self.pantalla.filas and not self.pantalla.analizando())
        self.tabla = self.pantalla.tabla
        self.assertEqual(self.en_pantalla(), ["A.java", "X.java", "B.java"])
        self.assertEqual(self.tabla.pestanas["problemas"].cget("text"), "Problemas (1)")
        self.pantalla._aplicar()
        self.assertIn(b"nuevo", leer(self.ruta("Constante", "A.java")))
        self.assertEqual(self.tabla.pestanas["hechos"].cget("text"), "Actualizados (1)")
