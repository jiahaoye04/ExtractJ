"""
Trabajo largo en hilos: progreso, preguntas, cancelar y errores. Sin ventana.

Cada tarea la identifica la página. Todo lo que tiene que decir sale por un solo
sitio, `emitir(evento)`, con un dict:

    {"tipo": "progreso", "tarea": id, ...}          por dónde va
    {"tipo": "pregunta", "tarea": id, "dialogo"}    espera a `responder(id, valor)`
    {"tipo": "fin", "tarea": id, "resultado"}       acabada
    {"tipo": "cancelada", "tarea": id}
    {"tipo": "error", "tarea": id, "texto"}         algo inesperado

Siempre llega uno de los tres últimos: la página nunca se queda esperando.
"""

import contextlib
import queue
import threading
import time
import traceback

from extractj.textos import tx

PAUSA_AVISOS_S = 0.06                # avisar a la página con cada fichero frenaría la copia


class AnalisisCancelado(Exception):
    """El usuario ha salido de la pantalla: el hilo deja lo que este haciendo."""


def comprobar_cancelado(cancelar):
    """'cancelar' es una funcion sin argumentos (Event.is_set) o None."""
    if cancelar is not None and cancelar():
        raise AnalisisCancelado()


class Tarea:
    def __init__(self, identificador, emitir):
        self.id = identificador
        self.hilo = None
        self._emitir = emitir
        self._parada = threading.Event()
        self._respuestas = queue.Queue()
        self._ultimo_aviso = 0.0

    def cancelar(self):
        self._parada.set()

    def cancelada(self):
        return self._parada.is_set()

    def progreso(self, **datos):
        self._emitir({"tipo": "progreso", "tarea": self.id, **datos})

    def avanzar(self, n, total, texto=""):
        """Como progreso(), pero sin pasar de unos 15 avisos por segundo."""
        ahora = time.monotonic()
        if n >= total or ahora - self._ultimo_aviso >= PAUSA_AVISOS_S:
            self._ultimo_aviso = ahora
            self.progreso(n=n, total=total, texto=texto)

    def responder(self, valor):
        self._respuestas.put(valor)

    def preguntar(self, clase, **datos):
        """Enseña un diálogo en la página y espera la respuesta. None = cerrado sin
        elegir."""
        self._emitir({"tipo": "pregunta", "tarea": self.id, "dialogo": {"clase": clase, **datos}})
        return self._respuestas.get()

    def elegir(self, titulo, texto, botones, defecto=None, tono="aviso"):
        """Una pregunta con botones [(valor, etiqueta)]. Cerrarla es None."""
        return self.preguntar("opciones", titulo=titulo, texto=texto, tono=tono,
                              botones=[list(b) for b in botones],
                              defecto=botones[0][0] if defecto is None else defecto)

    def confirmar(self, titulo, texto, boton, por_defecto=True, tono="aviso"):
        return self.elegir(titulo, texto, [("si", boton), ("no", tx("comun.cancelar"))],
                           "si" if por_defecto else "no", tono) == "si"

    def avisar(self, titulo, texto, tono="info"):
        self.elegir(titulo, texto, [("aceptar", tx("comun.aceptar"))], tono=tono)


class Tareas:
    """Las tareas en marcha. `Puente` hereda de aquí."""

    def __init__(self, emitir):
        self._cerrojo = threading.RLock()    # la configuración y todo lo compartido
        self._tareas = {}
        self._destino_eventos = emitir
        self._en_critica = 0
        self._critica = threading.Lock()
        self._al_quedar_libre = None

    def _emitir(self, evento):
        try:
            self._destino_eventos(evento)
        except Exception:                    # la ventana se ha cerrado: el trabajo sigue
            traceback.print_exc()

    def _emitir_aparte(self, evento):
        """Emitir espera a la página, y la página, al hilo de la ventana: desde ese
        hilo, o con el cerrojo cogido, se quedarían los dos esperando."""
        threading.Thread(target=self._emitir, args=(evento,), daemon=True).start()

    def _lanzar(self, identificador, funcion):
        """Corre `funcion(tarea)` en un hilo."""
        tarea = Tarea(identificador, self._emitir)

        def correr():
            evento = {"tipo": "cancelada"}
            try:
                evento = {"tipo": "fin", "resultado": funcion(tarea)}
            except AnalisisCancelado:
                pass
            except Exception as error:
                traceback.print_exc()
                evento = {"tipo": "error", "titulo": tx("comun.error_inesperado"), "texto": tx(
                    "comun.error_inesperado_texto", error=str(error) or type(error).__name__)}
            finally:
                with self._cerrojo:
                    self._tareas.pop(identificador, None)
            self._emitir({**evento, "tarea": identificador})

        tarea.hilo = threading.Thread(target=correr, daemon=True)
        with self._cerrojo:
            self._tareas[identificador] = tarea
        tarea.hilo.start()

    @contextlib.contextmanager
    def _sin_interrumpir(self):
        """Mientras se escribe en las carpetas del usuario: de una en una, y la
        ventana no se cierra hasta acabar."""
        with self._critica:
            with self._cerrojo:
                self._en_critica += 1
            try:
                yield
            finally:
                with self._cerrojo:
                    self._en_critica -= 1
                    al_acabar = self._al_quedar_libre
                if al_acabar:
                    al_acabar()

    def cancelar(self, identificador):
        with self._cerrojo:
            tarea = self._tareas.get(identificador)
        if tarea:
            tarea.cancelar()

    def responder(self, identificador, valor):
        with self._cerrojo:
            tarea = self._tareas.get(identificador)
        if tarea:
            tarea.responder(valor)
