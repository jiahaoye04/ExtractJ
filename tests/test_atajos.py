# -*- coding: utf-8 -*-
import os
from unittest import mock

from tests.comun import CasoInterfaz, ej, escribir


class Atajos(CasoInterfaz):

    def pulsar(self, secuencia, widget):
        widget.focus_force()
        self.app.update()
        widget.event_generate(secuencia)
        self.app.update()

    def actual(self):
        return type(self.app.pantalla_actual()).__name__

    def test_ctrl_h_en_un_campo_no_borra(self):
        app = self.abrir_app()
        campo = app.entrada_nombre
        app.var_nombre_carpeta.set("Constante")
        campo.icursor("end")
        self.pulsar("<Control-h>", campo)
        self.assertEqual(app.var_nombre_carpeta.get(), "Constante")
        self.assertEqual(self.actual(), "PantallaHistorial")
        app.volver()
        self.pulsar("<BackSpace>", campo)               # lo normal sigue igual
        self.assertEqual(app.var_nombre_carpeta.get(), "Constant")
        self.pulsar("<h>", campo)
        self.assertEqual(app.var_nombre_carpeta.get(), "Constanth")

    def test_globales(self):
        app = self.abrir_app()
        for tecla, pantalla in (("d", "PantallaDevolver"), ("U", "PantallaActualizar"),
                                ("H", "PantallaHistorial"), ("D", "PantallaDevolver")):
            foco = app.pantalla_actual()
            self.pulsar("<Control-%s>" % tecla,
                        foco.foco_inicial() if foco else app.boton_extraer)
            self.assertEqual(self.actual(), pantalla)
        self.assertEqual(len(app.pila), 1)               # Devolver ya estaba: se vuelve
        self.pulsar("<Alt-Left>", app.pantalla_actual().foco_inicial())
        self.assertEqual(app.pila, [])

    def test_con_un_dialogo_o_extrayendo_no_hacen_nada(self):
        app = self.abrir_app()
        app.lineas[0]["ruta"].set(self.tmp)
        dialogo = ej.VentanaFiltros(app, self.tmp, ej.filtros_vacios())
        app.update()

        def campos(widget):
            for hijo in widget.winfo_children():
                if isinstance(hijo, ej.ttk.Entry) and not isinstance(hijo, ej.ttk.Combobox):
                    yield hijo
                yield from campos(hijo)
        campo = next(campos(dialogo))
        campo.insert(0, "abc")
        self.pulsar("<Control-h>", campo)
        self.assertEqual(campo.get(), "abc")
        self.pulsar("<Control-d>", app.entrada_nombre)
        self.assertEqual(app.pila, [])
        dialogo.destroy()
        app._extrayendo = True
        self.pulsar("<Control-h>", app.entrada_nombre)
        self.assertEqual(app.pila, [])
        app._extrayendo = False

    def test_ctrl_enter(self):
        app = self.abrir_app()
        with mock.patch.object(app, "_iniciar_extraccion") as extraer:
            self.pulsar("<Control-Return>", app.entrada_nombre)
            self.assertEqual(extraer.call_count, 1)
            app._extrayendo = True
            self.pulsar("<Control-Return>", app.entrada_nombre)
            app._extrayendo = False
            app._abrir_historial()
            self.pulsar("<Control-Return>", app.pantalla_actual().tabla)
            self.assertEqual(extraer.call_count, 1)

    def test_alt_flechas_en_toda_la_pantalla(self):
        app = self.abrir_app()
        escribir(self.ruta("src", "A.java"), "a\nb\nc\nd\n")
        self.extraer(self.ruta("src"))
        copia = self.ruta("destino", "CopiaJAVA")
        escribir(os.path.join(copia, "A.java"), "A1\nb\nc\nD1\n")
        app._abrir_devolver([copia])
        pantalla = app.pantalla_actual()
        self.esperar(lambda: pantalla.filas)
        pantalla.tabla.arbol.selection_set("0")
        panel = pantalla.tabla.panel
        self.esperar(lambda: len(panel.bloques) == 2)
        panel.bloque = 0
        self.pulsar("<Alt-Down>", pantalla.boton_volver)
        self.assertEqual(panel.bloque, 1)
        self.pulsar("<Alt-Up>", pantalla.tabla.arbol)
        self.assertEqual(panel.bloque, 0)
        dias = pantalla.var_dias.get()
        giro = next(w for w in pantalla.cuerpo.winfo_children()[1].winfo_children()
                    if isinstance(w, ej.ttk.Spinbox))
        self.pulsar("<Alt-Down>", giro)
        self.assertEqual((panel.bloque, pantalla.var_dias.get()), (1, dias))
