"""Ajustes: tema, recientes, copias guardadas, búsqueda de originales y Constante."""

import os

from extractj import temas, winapi
from extractj.color import color_valido
from extractj.config import TOPE_DEVOLUCIONES, TOPE_DIAS_DEVOLUCION, TOPE_RECIENTES
from extractj.generador import semillas_al_azar, semillas_de
from extractj.nombres import error_nombre_carpeta
from extractj.revision import devoluciones_sobrantes, limpiar_devoluciones
from extractj.rutas import almacen_por_defecto, directorio_programa, normalizar_ruta
from extractj.textos import plural, tx


def _entero(valor, minimo, maximo):
    try:
        return max(minimo, min(int(valor), maximo))
    except (TypeError, ValueError, OverflowError):
        return None


class PuenteAjustes:

    # ------------------------------------------------------------------ temas
    def aspecto(self):
        with self._cerrojo:
            tema, semillas = self._cfg.tema, self._cfg.tema_propio
        windows = winapi.tema_de_windows()
        resuelto = temas.resolver(tema, semillas, windows)
        if self._ventana:
            self._ventana.barra_titulo(resuelto["base"] == "oscuro")
        return {"tema": tema, "semillas": semillas, "muestras": temas.muestras(semillas, windows),
                **resuelto}

    def cambiar_tema(self, tema):
        with self._cerrojo:
            if tema in temas.TEMAS_APP:
                self._cfg.tema = tema
                self._guardar()
        return self.aspecto()                # fuera del cerrojo: toca la ventana

    def crear_tema(self, desde, color=""):
        """«Mi tema» desde un color, desde el acento de Windows o al azar. None si
        Windows no dice su acento."""
        if desde == "azar":
            semillas = semillas_al_azar()
        elif desde == "windows":
            acento = winapi.color_acento()
            if not acento:
                return None
            semillas = semillas_de(acento, winapi.tema_de_windows())
        else:
            semillas = semillas_de(color_valido(color, temas.SEMILLAS_DE_FABRICA["acento"]),
                                   self.aspecto()["base"])
        with self._cerrojo:
            self._cfg.tema = "propio"
            self._cfg.tema_propio = temas.normalizar_semillas(semillas)
            self._guardar()
        return self.aspecto()

    # ---------------------------------------------------------------- general
    def ajustes(self):
        with self._cerrojo:
            return self._ajustes()

    def _ajustes(self):
        cfg = self._cfg
        base = cfg.destino or directorio_programa()
        return {
            "max_recientes": cfg.max_recientes, "max_guardados": cfg.max_guardados,
            "tope_recientes": TOPE_RECIENTES,
            "devoluciones_dias": cfg.devoluciones_dias, "tope_dias": TOPE_DIAS_DEVOLUCION,
            "devoluciones_max": cfg.devoluciones_max, "tope_devoluciones": TOPE_DEVOLUCIONES,
            "carpeta_guardados": cfg.carpeta_guardados, "almacen": cfg.almacen(),
            "raices_busqueda": list(cfg.raices_busqueda),
            "constante_nombre": cfg.constante_nombre, "constante_base": cfg.constante_base,
            "constante_base_real": cfg.constante_base or base,
            "constante": cfg.carpeta_constante(),
            "ignorados": [{**e, "indice": i} for i, e in enumerate(cfg.ignorados)],
            "abrir_al_terminar": cfg.abrir_al_terminar,
            "sustituir_al_cargar": cfg.sustituir_al_cargar,
            "respetar_formato": cfg.respetar_formato,
        }

    def cambiar_ajuste(self, tarea, clave, valor):
        """Cambia un ajuste y devuelve todos, con los recientes por si se recortan."""
        self._lanzar(tarea, lambda t: self._cambiar_ajuste(t, clave, valor))

    def _cambiar_ajuste(self, tarea, clave, valor):
        error = getattr(self, "_poner_" + clave)(tarea, valor) or ""
        self._guardar()
        with self._cerrojo:
            return {"ajustes": self._ajustes(), "grupos": self._grupos(),
                    "workspaces": self._ver_workspaces(), "error": error}

    def _poner_abrir_al_terminar(self, _tarea, valor):
        self._cfg.abrir_al_terminar = bool(valor)

    def _poner_sustituir_al_cargar(self, _tarea, valor):
        self._cfg.sustituir_al_cargar = bool(valor)

    def _poner_respetar_formato(self, _tarea, valor):
        self._cfg.respetar_formato = bool(valor)
        self._cambios.clear()                # la marca de los recientes depende de esto
        self._repasar_formato()

    def _borrar_si_acepta(self, tarea, cuantas):
        return not cuantas or tarea.confirmar(
            tx("ajustes.borrar_copias"), plural("ajustes.borrar_copias_texto", cuantas),
            tx("ajustes.borrar_copias_boton"), por_defecto=False)

    def _copias_que_sobran(self, recientes, guardados):
        """Cuántas copias guardadas se borrarían con esos límites."""
        limite = min(recientes, guardados)
        return sum(1 for g in self._cfg.recientes[limite:] if g.get("guardado"))

    def _poner_max_recientes(self, tarea, valor):
        valor = _entero(valor, 1, TOPE_RECIENTES)
        if valor and self._borrar_si_acepta(
                tarea, self._copias_que_sobran(valor, self._cfg.max_guardados)):
            with self._cerrojo:
                # Guardar nunca puede pasar de Recordar: si este baja, el otro con él
                self._cfg.max_recientes = valor
                self._cfg.recortar_recientes()

    def _poner_max_guardados(self, tarea, valor):
        valor = _entero(valor, 0, self._cfg.max_recientes)
        if valor is not None and self._borrar_si_acepta(
                tarea, self._copias_que_sobran(self._cfg.max_recientes, valor)):
            with self._cerrojo:
                self._cfg.cambiar_max_guardados(valor)

    def _poner_carpeta_guardados(self, _tarea, ruta):
        # Elegir la de por defecto la deja como «por defecto», para que siga al
        # programa si algún día se cambia de sitio.
        if ruta and normalizar_ruta(ruta) == normalizar_ruta(almacen_por_defecto()):
            ruta = ""
        self._cfg.carpeta_guardados = os.path.normpath(ruta) if ruta else ""

    def _poner_retencion(self, tarea, dias, maximo):
        if dias is None or maximo is None:
            return
        almacen = self._cfg.almacen()
        if self._borrar_si_acepta(tarea, len(devoluciones_sobrantes(almacen, dias, maximo))):
            with self._cerrojo:
                self._cfg.devoluciones_dias, self._cfg.devoluciones_max = dias, maximo
            limpiar_devoluciones(almacen, dias, maximo)

    def _poner_devoluciones_dias(self, tarea, valor):
        self._poner_retencion(tarea, _entero(valor, 1, TOPE_DIAS_DEVOLUCION),
                              self._cfg.devoluciones_max)

    def _poner_devoluciones_max(self, tarea, valor):
        self._poner_retencion(tarea, self._cfg.devoluciones_dias,
                              _entero(valor, 1, TOPE_DEVOLUCIONES))

    def _poner_ignorado_quitado(self, _tarea, indice):
        """Deja de ignorar uno de la lista. Si está en la tabla de su pantalla,
        vuelve a salir en Problemas."""
        with self._cerrojo:
            if isinstance(indice, int) and 0 <= indice < len(self._cfg.ignorados):
                del self._cfg.ignorados[indice]
        self._repasar_ignorados()

    def _poner_ignorados_vaciados(self, _tarea, _valor):
        with self._cerrojo:
            self._cfg.ignorados = []
        self._repasar_ignorados()

    def _poner_raiz_nueva(self, _tarea, ruta):
        with self._cerrojo:
            if normalizar_ruta(ruta) in map(normalizar_ruta, self._cfg.raices_busqueda):
                return tx("ajustes.raiz_repetida")
            self._cfg.raices_busqueda.append(os.path.normpath(ruta))

    def _poner_raiz_quitada(self, _tarea, ruta):
        with self._cerrojo:
            self._cfg.raices_busqueda = [r for r in self._cfg.raices_busqueda if r != ruta]

    def _poner_constante_base(self, _tarea, ruta):
        self._cfg.constante_base = os.path.normpath(ruta) if ruta else ""

    def _poner_constante_nombre(self, _tarea, nombre):
        nombre = (nombre or "").strip()
        error = error_nombre_carpeta(nombre) if nombre else tx("ajustes.constante_vacia")
        if not error:
            self._cfg.constante_nombre = nombre
        return error
