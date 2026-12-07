"""
La ventana: HTML y CSS con pywebview. Viene de BarraJ (barraj/ventana.py), aquí en
un solo proceso.
"""

import json
import os
import traceback

from extractj import winapi
from extractj.puente import Puente
from extractj.textos import tx
from extractj.version import NOMBRE_APP, VERSION

CARPETA_WEB = os.path.join(os.path.dirname(os.path.abspath(__file__)), "web")
GUIONES = ("base.js", "dialogos.js", "tabla.js", "extraer.js", "diferencias.js", "revision.js",
           "historial.js", "ajustes.js", "inicio.js")
ANCHO, ALTO = 1180, 800              # a 96 ppp
ANCHO_MIN, ALTO_MIN = 760, 520
# Para probar sin molestar a quien usa el equipo: con EXTRACTJ_MONITOR=secundario (o
# su número) la ventana sale en ese monitor, sin quitar el foco, y no se recuerda
# dónde estaba.
VARIABLE_MONITOR = "EXTRACTJ_MONITOR"


def _archivo(nombre):
    with open(os.path.join(CARPETA_WEB, nombre), encoding="utf-8") as f:
        return f.read()


def pagina(datos):
    """Todo en un solo HTML: así no hace falta servidor, y ninguna ruta del usuario
    pasa por un puerto del equipo."""
    incrustado = json.dumps(datos, ensure_ascii=False).replace("<", r"\u003c")
    html = _archivo("index.html")
    for marca, contenido in (
        ("/*ESTILO*/", _archivo("estilo.css")),
        ("/*CODIGO*/", "\n".join(map(_archivo, GUIONES))),
        ("/*DATOS*/", incrustado),           # el último: lleva textos del usuario
    ):
        html = html.replace(marca, contenido, 1)
    return html


def colocar(guardada, monitores):
    """(x, y, ancho, alto) en píxeles físicos. Si lo guardado no se ve en ningún
    monitor de ahora, centrada en el principal."""
    if guardada:
        x, y, ancho, alto = guardada
        for m in monitores:
            izq, arriba, der, abajo = m.trabajo
            # Lo que tiene que verse es un buen trozo de la barra de título
            visible = min(x + ancho, der) - max(x, izq)
            if visible >= min(200, ancho) and arriba - 10 <= y < abajo - 40:
                return x, y, min(ancho, der - izq + 20), min(alto, abajo - arriba + 20)
    principal = next((m for m in monitores if m.principal), monitores[0])
    return centrar(principal)


def centrar(monitor):
    izq, arriba, der, abajo = monitor.trabajo
    ancho = min(int(ANCHO * monitor.escala), der - izq)
    alto = min(int(ALTO * monitor.escala), abajo - arriba)
    return izq + (der - izq - ancho) // 2, arriba + (abajo - arriba - alto) // 2, ancho, alto


class Ventana:
    """Lo que el Puente necesita de la ventana."""

    def __init__(self):
        self._web = None
        self._hwnd = 0
        self._dpi = 0
        self._puente = Puente(self._emitir, self)
        self._monitor_pruebas = self._elegir_monitor(os.environ.get(VARIABLE_MONITOR))

    @staticmethod
    def _elegir_monitor(cual):
        if not cual:
            return None
        otros = [m for m in winapi.monitores() if not m.principal]
        if not otros:
            raise RuntimeError("no hay ningún monitor secundario")
        return otros[int(cual) % len(otros)] if cual.isdigit() else otros[0]

    def _emitir(self, evento):
        self._web.run_js("recibir(%s)" % json.dumps(evento))

    # -------------------------------------------------------- lo que pide el Puente
    def ensenar(self):
        """La página ya está pintada: se enseña, sin destello en blanco."""
        self._hwnd = self._web.native.Handle.ToInt64()
        self._puente.aspecto()               # la barra de título, antes de que se vea
        interfaz = self._puente._cfg.interfaz
        sitio = centrar(self._monitor_pruebas) if self._monitor_pruebas else colocar(
            interfaz["ventana"], winapi.monitores())
        winapi.mover_ventana(self._hwnd, *sitio)
        self._poner_minimo()
        winapi.mover_ventana(self._hwnd, *sitio)
        if self._monitor_pruebas:
            winapi.mostrar_sin_activar(self._hwnd)
        else:
            self._web.show()
        winapi.mover_ventana(self._hwnd, *sitio)     # al enseñarla puede cambiar de escala
        if interfaz["maximizada"] and not self._monitor_pruebas:
            winapi.maximizar(self._hwnd)

    def _poner_minimo(self):
        """pywebview calcula el tamaño mínimo con la escala del monitor principal: en
        otro con menos escala, la ventana saldría enorme y no se podría encoger."""
        dpi = winapi.dpi_de_ventana(self._hwnd) if self._hwnd else self._dpi
        if dpi == self._dpi:
            return
        self._dpi = dpi
        from System import Action
        from System.Drawing import Size
        forma = self._web.native
        minimo = Size(ANCHO_MIN * dpi // 96, ALTO_MIN * dpi // 96)
        forma.Invoke(Action(lambda: setattr(forma, "MinimumSize", minimo)))

    def barra_titulo(self, oscura):
        if self._hwnd:
            winapi.barra_titulo_oscura(self._hwnd, oscura)

    def geometria(self):
        return winapi.geometria(self._hwnd) if self._hwnd and not self._monitor_pruebas else None

    def elegir_carpeta(self, inicial):
        import webview
        elegidas = self._web.create_file_dialog(webview.FileDialog.FOLDER, directory=inicial)
        return elegidas[0] if elegidas else None

    def elegir_fichero(self, inicial):
        import webview
        elegidos = self._web.create_file_dialog(webview.FileDialog.OPEN, directory=inicial)
        return elegidos[0] if elegidos else None

    def guardar_fichero(self, nombre, tipos):
        import webview
        elegido = self._web.create_file_dialog(webview.FileDialog.SAVE, save_filename=nombre,
                                               file_types=tipos)
        return (elegido if isinstance(elegido, str) else elegido[0]) if elegido else None

    def cerrar(self):
        self._web.destroy()

    # --------------------------------------------------------------------- abrir
    def _comprobar_motor(self):
        """Sin WebView2, pywebview abre Internet Explorer, y ahí la página no va."""
        import webview
        if webview.renderer != "edgechromium":
            winapi.mensaje_error(NOMBRE_APP, tx("arranque.falta_webview2"))
            os._exit(1)

    def abrir(self):
        import webview
        datos = self._puente._datos()
        opciones = {}
        if self._monitor_pruebas:
            izq, arriba = self._monitor_pruebas.trabajo[:2]
            opciones = {"x": izq, "y": arriba, "focus": False}
        self._web = webview.create_window(
            tx("app.titulo", nombre=NOMBRE_APP, version=VERSION), html=pagina(datos),
            js_api=self._puente, width=ANCHO, height=ALTO, min_size=(ANCHO_MIN, ALTO_MIN),
            hidden=True, background_color=datos["aspecto"]["tokens"]["fondo"], text_select=True,
            **opciones)
        self._web.events.moved += lambda *_: self._poner_minimo()
        self._web.events.closing += self._puente._cerrar
        webview.start(self._comprobar_motor, gui="edgechromium", private_mode=True)


def main():
    codigo = 0
    try:
        winapi.activar_dpi_por_monitor()
        Ventana().abrir()
    except Exception as error:
        traceback.print_exc()
        winapi.mensaje_error(NOMBRE_APP, tx(
            "arranque.fallo", error=f"{type(error).__name__}: {error}"))
        codigo = 1
    finally:
        os._exit(codigo)                     # los hilos de .NET a veces no acaban solos
