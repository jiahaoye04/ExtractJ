"""
Lo que la página puede pedir a Python. pywebview enseña a la página los métodos
que no empiezan por «_», y los llama cada uno en su hilo.

Se reparte por secciones: cada una es una clase con sus métodos, y `Puente` las
junta. Nada de esto necesita una ventana: las pruebas le pasan un `emitir` propio.
"""

import os

from extractj import temas, winapi
from extractj.config import Configuracion, normalizar_interfaz
from extractj.filtros import MODOS_AZAR, MODOS_FILTRO
from extractj.grupos import AQUI, DENTRO
from extractj.historial import TIPOS_HISTORIAL
from extractj.puente_ajustes import PuenteAjustes
from extractj.puente_extraer import PuenteExtraer
from extractj.puente_historial import PuenteHistorial
from extractj.puente_revision import PuenteRevision
from extractj.puente_workspaces import PuenteWorkspaces
from extractj.revision import limpiar_devoluciones
from extractj.tareas import Tareas
from extractj.textos import ES, tx
from extractj.version import NOMBRE_APP, VERSION


class Puente(PuenteExtraer, PuenteRevision, PuenteHistorial, PuenteAjustes, PuenteWorkspaces,
             Tareas):

    def __init__(self, emitir, ventana=None):
        Tareas.__init__(self, emitir)
        self._cfg = Configuracion()
        self._ventana = ventana              # lo que hace falta de la ventana: ventana.Ventana
        self._preparar_workspaces()
        self._preparar_extraer()
        self._preparar_revision()
        self._preparar_historial()

    # ---------------------------------------------------------------- arranque
    def _datos(self):
        """Todo lo que necesita la página para pintarse la primera vez."""
        return {
            "nombre": NOMBRE_APP, "version": VERSION, "textos": ES,
            "modos_filtro": MODOS_FILTRO, "modos_azar": MODOS_AZAR,
            "modos_destino": (DENTRO, AQUI), "temas": temas.TEMAS_APP,
            "tipos_historial": TIPOS_HISTORIAL,
            "aspecto": self.aspecto(), "ajustes": self._ajustes(), "grupos": self._grupos(),
            "formulario": self._formulario, "interfaz": self._cfg.interfaz,
            "workspaces": self._ver_workspaces(),
        }

    def lista(self):
        """La página ya se ha pintado."""
        if self._ventana:
            self._ventana.ensenar()

    def limpiar(self):
        """Copias de seguridad que ya no caben. Se pide poco después de abrir."""
        with self._cerrojo:
            datos = self._cfg.almacen(), self._cfg.devoluciones_dias, self._cfg.devoluciones_max
        limpiar_devoluciones(*datos)

    # ------------------------------------------------------------------- común
    def _guardar(self):
        with self._cerrojo:
            error = self._cfg.guardar()
        if error:
            self._emitir_aparte({"tipo": "aviso", "titulo": tx("comun.error_inesperado"),
                                 "texto": tx("comun.error_guardar", error=error)})

    def guardar_interfaz(self, cambios):
        """Panel de diferencias, reparto y lo demás que se recuerda sin ser un ajuste."""
        with self._cerrojo:
            self._cfg.interfaz = normalizar_interfaz({**self._cfg.interfaz, **cambios})
            self._guardar()
            return self._cfg.interfaz

    def elegir_carpeta(self, inicial=""):
        inicial = inicial if os.path.isdir(inicial or "") else ""
        elegida = self._ventana.elegir_carpeta(inicial)
        return os.path.normpath(elegida) if elegida else None

    def existen(self, rutas):
        """Cuáles siguen en el disco, para el menú de una fila."""
        return [bool(r) and os.path.exists(r) for r in rutas]

    def abrir(self, ruta, como="abrir"):
        """Abre una ruta, la enseña en su carpeta o la copia. Devuelve '' o el error."""
        if como == "copiar":
            return "" if winapi.copiar_texto(ruta) else tx("comun.no_copiado")
        if not os.path.exists(ruta or ""):
            return tx("comun.ya_no_esta", ruta=ruta or tx("comun.sin_ruta"))
        hecho = winapi.mostrar_en_carpeta(ruta) if como == "mostrar" else winapi.abrir_ruta(ruta)
        return "" if hecho else tx("comun.no_se_puede_abrir", ruta=ruta)

    # ------------------------------------------------------------------ cerrar
    def _cerrar(self):
        """Se quiere cerrar la ventana. True si se puede ya."""
        with self._cerrojo:
            if self._en_critica:
                if self._extrayendo:
                    self._emitir_aparte({"tipo": "salir"})
                else:                        # una devolución dura un momento: se espera
                    self._al_quedar_libre = self._ventana.cerrar
                return False
            self._apuntar_formulario()
            geometria = self._ventana.geometria() if self._ventana else None
            if geometria:
                self._cfg.interfaz.update(ventana=list(geometria[:4]), maximizada=geometria[4])
            self._cfg.guardar()
            return True

    def salir(self):
        """Confirmado: se cancela la extracción bien y se cierra al acabar de recoger."""
        with self._cerrojo:
            self._al_quedar_libre = self._ventana.cerrar
            tarea = self._extrayendo
            libre = not self._en_critica
        if tarea:
            tarea.cancelar()
        if libre:
            self._ventana.cerrar()
