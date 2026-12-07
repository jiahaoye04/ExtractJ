# -*- coding: utf-8 -*-
"""Recorrido completo por la interfaz, con los dos temas y sin mainloop."""
import os

from tests.comun import CasoInterfaz, ej, escribir


class Humo(CasoInterfaz):

    def una_sola_ventana(self):
        self.app.update()
        self.assertEqual(self.ventanas(), [self.app])

    def test_recorrido(self):
        escribir(self.ruta("repo", ".git", "HEAD"), "ref: refs/heads/feature/x")
        lineas = ["linea %d;" % i for i in range(60)]
        for nombre in ("Cambiado", "Conflicto", "Igual", "Perdido"):
            escribir(self.ruta("repo", "src", nombre + ".java"), "\n".join(lineas))
        escribir(self.ruta("repo", "src", "Imagen.java"), b"\x00\x01")
        app = self.abrir_app({"raices_busqueda": [self.ruta("repo", "src")]})
        self.extraer(self.ruta("repo", "src"))
        copia = self.ruta("destino", "CopiaJAVA")
        mias = list(lineas)
        mias[3], mias[40] = "linea tres;", "linea  cuarenta;"
        for nombre in ("Cambiado", "Conflicto"):
            escribir(os.path.join(copia, nombre + ".java"), "\r\n".join(mias))
        escribir(os.path.join(copia, "Imagen.java"), b"\x00\x02")
        escribir(self.ruta("repo", "src", "Conflicto.java"), "\n".join(lineas[:-5] + ["x"]))
        os.remove(self.ruta("repo", "src", "Perdido.java"))
        escribir(self.ruta("repo", ".git", "HEAD"), "ref: refs/heads/master")

        def cambiar_tema():
            for tema in ("oscuro", "claro"):
                app.config_app.tema = tema
                app._aplicar_tema()
                self.una_sola_ventana()

        cambiar_tema()
        for abrir in (app._abrir_devolver, app._abrir_actualizar):
            abrir([copia] if abrir == app._abrir_devolver else copia)
            pantalla = app.pantalla_actual()
            self.esperar(lambda: pantalla.filas)
            self.assertTrue(pantalla.franja.winfo_ismapped())
            for indice in range(len(pantalla.filas)):
                pantalla.tabla.arbol.selection_set(str(indice))
                panel = pantalla.tabla.panel
                self.esperar(lambda: panel._tarea is None and not panel._leyendo)
                for modo in ("tuyo", "original", "actual"):
                    panel.elegir_modo(modo)
                    self.esperar(lambda: panel._tarea is None and not panel._leyendo)
                panel.var_ignorar.set(not panel.var_ignorar.get())
                panel._cambiar_ignorar()
            for clave, _, _ in pantalla.GRUPOS:
                pantalla.tabla.elegir_grupo(clave)
            for columna in ej.COLUMNAS_ORDENABLES[pantalla.CLAVE]:
                pantalla.tabla.ordenar_por(columna)
                pantalla.tabla.ordenar_por(columna)
            cambiar_tema()
            pantalla.tabla.alternar_panel()
            self.una_sola_ventana()
            pantalla.tabla.alternar_panel()
            self.una_sola_ventana()

        app._abrir_historial()
        cambiar_tema()
        app._ver_guardado(app.config_app.recientes[0])
        cambiar_tema()
        self.assertEqual(len(app.pila), 4)
        while app.pila:
            app.volver()
            self.una_sola_ventana()
        self.assertEqual(app.title(), ej.TITULO)
        self.assertFalse([a for a in self.avisos if a[0] == "showerror"])
