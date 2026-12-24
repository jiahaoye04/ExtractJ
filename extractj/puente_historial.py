"""Historial, deshacer una devolución y Ver ficheros."""

import itertools
import os
from datetime import datetime

from extractj.aplicar import restaurar_originales, separar_tocados
from extractj.grupos import resumen_extensiones
from extractj.historial import (
    exportar_csv, filtrar_historial, leer_fecha, origenes_de, rutas_entrada, se_puede_deshacer,
    texto_tipo,
)
from extractj.puente_extraer import buscar_grupo
from extractj.registro import leer_contenido_guardado
from extractj.revision import (
    SUBCARPETA_ANTES_DESHACER, evaluar_devolucion, poner_choques, poner_no_elegidas,
    poner_solo_formato,
)
from extractj.rutas import formatear_tamano, normalizar_ruta
from extractj.textos import lista_corta, plural, tx
from extractj.workspaces import Traslado


class PuenteHistorial:

    def _preparar_historial(self):
        self._numeros_historial = itertools.count(1)
        self._entradas = {}                  # {id: entrada}, lo que conoce la página
        self._visibles = []                  # con el filtro puesto: lo que se exporta

    # ------------------------------------------------------------------- tabla
    def ver_historial(self, filtro):
        """Las filas que pasan el filtro. Una fecha mal escrita no filtra nada y lo
        dice, en vez de vaciar la tabla."""
        aviso = ""
        try:
            desde, hasta = leer_fecha(filtro.get("desde")), leer_fecha(filtro.get("hasta"))
        except ValueError as error:
            desde = hasta = None
            aviso = tx("historial.fecha_mal", fecha=error)
        with self._cerrojo:
            historial = self._cfg.historial
            # Cada entrada conserva su número mientras siga en el historial
            numeros = {id(e): n for n, e in self._entradas.items()}
            self._entradas = {numeros.get(id(e)) or next(self._numeros_historial): e
                              for e in historial}
            numeros = {id(e): n for n, e in self._entradas.items()}
            self._visibles = filtrar_historial(
                historial, filtro.get("texto", ""), filtro.get("tipo", ""), desde, hasta)
            filas = [self._fila_historial(numeros[id(e)], e) for e in self._visibles]
        n, total = len(filas), len(historial)
        return {
            "filas": filas, "aviso": aviso, "hay": total > 0,
            "cuenta": "" if not total else plural("historial.cuenta", total) if n == total
            else tx("historial.cuenta_filtro", n=n, total=total),
        }

    @staticmethod
    def _fila_historial(numero, entrada):
        origenes = origenes_de(entrada)
        return {
            "id": numero, "fecha": entrada.get("fecha", ""), "hora": entrada.get("hora", ""),
            "tipo": texto_tipo(entrada), "total": entrada.get("total", 0),
            "rama": ", ".join(entrada.get("ramas") or []),
            "desde": origenes[0] if origenes else "", "mas": max(0, len(origenes) - 1),
            "destino": entrada.get("destino", ""), "deshacer": se_puede_deshacer(entrada),
        }

    def menu_historial(self, quien):
        """Las rutas de una entrada, y si se pueden ver las versiones que sustituyó."""
        entrada = self._entradas.get(quien) or {}
        copia, original = rutas_entrada(entrada)
        sustituidos = entrada.get("sustituidos")
        return {"copia": copia, "original": original,
                "sustituidos": bool(sustituidos and leer_contenido_guardado(sustituidos))}

    # ------------------------------------------------------- exportar y vaciar
    def exportar_historial(self, tarea):
        self._lanzar(tarea, self._exportar)

    def _exportar(self, tarea):
        with self._cerrojo:
            entradas = list(self._visibles)
        if not entradas:
            return tarea.avisar(tx("historial.nada_exportar"), tx("historial.nada_exportar_texto"))
        ruta = self._ventana.guardar_fichero(
            "historial_extractj_%s.csv" % datetime.now().strftime("%Y-%m-%d"),
            (tx("historial.csv") + " (*.csv)",))
        if not ruta:
            return None
        try:
            exportar_csv(ruta, entradas)
        except OSError as error:
            return tarea.avisar(tx("historial.no_exportado"), str(error), "error")
        return tarea.avisar(plural("historial.exportado", len(entradas)), ruta, "hecho")

    def vaciar_historial(self, tarea):
        self._lanzar(tarea, self._vaciar)

    def _vaciar(self, tarea):
        if not self._cfg.historial or not tarea.confirmar(
                tx("historial.vaciar_titulo"), tx("historial.vaciar_texto"),
                tx("historial.vaciar"), por_defecto=False):
            return
        with self._cerrojo:
            self._cfg.historial = []
            self._guardar()

    # ---------------------------------------------------------------- deshacer
    def deshacer(self, tarea, quien):
        """Vuelve a poner los originales que sobrescribió una devolución. Acaba en
        True si se ha restaurado algo."""
        self._lanzar(tarea, lambda t: self._deshacer(t, self._entradas.get(quien)))

    def _deshacer(self, tarea, entrada):
        if not entrada or not se_puede_deshacer(entrada):
            return False
        carpeta = entrada.get("copia_seguridad", "")
        datos = leer_contenido_guardado(carpeta) if carpeta else None
        if not datos or datos.get("tipo") != "devolucion":
            tarea.avisar(tx("deshacer.no_se_puede"), tx("deshacer.sin_copia"))
            return False
        ficheros = [f for f in datos.get("ficheros") or [] if f.get("aplicado")]
        if not ficheros:
            tarea.avisar(tx("deshacer.no_se_puede"), tx("deshacer.nada"))
            return False

        elegidos, tocados = separar_tocados(ficheros)
        if tocados:
            botones = [("todos", tx("deshacer.todos")), ("cancelar", tx("comun.cancelar"))]
            if elegidos:
                botones.insert(1, ("seguros", plural("deshacer.solo", len(elegidos))))
            eleccion = tarea.elegir(
                tx("deshacer.titulo"), plural(
                    "deshacer.tocados", len(tocados), carpeta=SUBCARPETA_ANTES_DESHACER,
                    ficheros=lista_corta(["· " + os.path.basename(f["original"])
                                          for f in tocados])),
                botones, "seguros" if elegidos else "cancelar")
            if eleccion == "todos":
                elegidos = elegidos + tocados
            elif eleccion != "seguros":
                return False
        else:
            texto = plural("deshacer.confirmar", len(elegidos), fecha=entrada.get("fecha", ""),
                           hora=entrada.get("hora", ""))
            creados = sum(1 for f in elegidos if f.get("creado"))
            if creados:
                texto += "\n\n" + plural("deshacer.creados", creados)
            if not tarea.confirmar(tx("deshacer.titulo"), texto, tx("deshacer.boton")):
                return False

        self._parar_revision()
        with self._sin_interrumpir():
            restaurados, fallidos, sin_recuperar = restaurar_originales(carpeta, elegidos)
            if restaurados:
                originales = [f["original"] for f in restaurados]
                with self._cerrojo:
                    entrada["deshecha"] = datetime.now().strftime("%d/%m/%Y %H:%M")
                    self._cfg.anadir_historial_deshacer(entrada, originales)
                    self._guardar()
                self._repasar_devueltos(restaurados)
        partes = [tx("deshacer.hecho_texto")] if restaurados else []
        if fallidos:
            partes.append(tx("deshacer.fallidos", ficheros=lista_corta(fallidos)))
        if sin_recuperar:
            partes.append(tx("deshacer.sin_recuperar", ficheros=lista_corta(sin_recuperar)))
        tarea.avisar(plural("deshacer.hecho", len(restaurados)), "\n\n".join(partes),
                     "aviso" if fallidos or sin_recuperar else "hecho")
        return bool(restaurados)

    def _repasar_devueltos(self, restaurados):
        """En Devolver siguen las filas del último análisis: lo restaurado vuelve a
        estar pendiente, y las copias que se descartaron al devolverlo."""
        def clave(carpeta, nombre):
            return normalizar_ruta(carpeta or ""), (nombre or "").lower()
        originales = {normalizar_ruta(f["original"]) for f in restaurados}
        copias = {clave(f.get("carpeta_copia"), f.get("nombre_copia")): f for f in restaurados}
        traslado = Traslado(self._ws, self._al_activo)
        for fila in self._revisiones["devolver"].filas:
            if not fila["origen"] or normalizar_ruta(fila["origen"]) not in originales:
                continue
            # Se vuelve a evaluar, y eso puede marcarla: si entra en un grupo, que entre como
            # nueva. Con el grupo de antes, esa marca pasaría por una elección del usuario.
            nueva = {**fila, "choca": "", "desmarcada": False}
            fichero = copias.get(clave(fila["carpeta"], fila["nombre"]))
            if fichero:                      # su copia, y no otra del mismo original
                previo = fichero.get("previo") or {}
                nueva["base"] = previo.get("huella") if "previo" in fichero \
                    else fichero.get("huella_previa")
                if "previo" in fichero:
                    nueva.update(de_raiz=previo.get("raiz", ""), rama=previo.get("rama", ""))
                if previo:
                    nueva["origen"], nueva["raiz"] = traslado.llevar(
                        os.path.normpath(previo["original"]), previo["raiz"])
            poner_no_elegidas(poner_solo_formato(
                [evaluar_devolucion(nueva)], self._cfg.respetar_formato))
            with self._cerrojo:
                fila.update(nueva)
        with self._cerrojo:
            poner_choques(self._revisiones["devolver"].filas, self._cfg.respetar_formato)

    # ------------------------------------------------------------- ver ficheros
    def ver_ficheros(self, de, quien):
        """Los ficheros de la copia de un reciente, o las versiones que sustituyó una
        entrada del historial. Si la copia ya no está, {error, grupos}."""
        with self._cerrojo:
            grupo = buscar_grupo(self._cfg.recientes, quien) if de == "reciente" else None
            carpeta = ((grupo or {}).get("guardado") or {}).get("carpeta", "") if de == "reciente" \
                else (self._entradas.get(quien) or {}).get("sustituidos", "")
        datos = leer_contenido_guardado(carpeta) if carpeta else None
        if not datos:
            if grupo:
                with self._cerrojo:
                    self._cfg.olvidar_guardado(grupo)
                    self._guardar()
            return {"error": tx("guardado.no_esta_texto", carpeta=carpeta or tx("comun.sin_ruta")),
                    "grupos": self._grupos()}

        ficheros = sorted((f for f in datos.get("ficheros") or [] if isinstance(f, dict)),
                          key=lambda f: str(f.get("nombre", "")).lower())
        n, rutas, tipo = len(ficheros), datos.get("rutas") or [], datos.get("tipo")
        fecha = datos.get("fecha", "?")
        if tipo in ("actualizacion", "sustitucion"):
            titulo = tx("guardado_titulo." + tipo, fecha=fecha)
            resumen = plural("guardado.sustituidos", n, carpeta=datos.get("carpeta_actualizada", ""))
        else:
            titulo = tx("guardado_titulo.extraccion", fecha=fecha)
            resumen = "  ·  ".join([
                plural("ficheros", n), resumen_extensiones(rutas) or tx("extraer.todos_los_tipos"),
                plural("guardado.origenes", len(rutas))])
        return {"titulo": titulo, "resumen": resumen, "carpeta": carpeta, "filas": [
            self._fila_guardado(i, f, carpeta) for i, f in enumerate(ficheros)]}

    @staticmethod
    def _fila_guardado(numero, fichero, carpeta):
        nombre, original = str(fichero.get("nombre") or ""), str(fichero.get("origen") or "")
        return {"id": numero, "fichero": nombre, "desde": os.path.dirname(original),
                "tamano": formatear_tamano(fichero.get("bytes")), "original": original,
                "copia": os.path.join(carpeta, nombre) if nombre else ""}
