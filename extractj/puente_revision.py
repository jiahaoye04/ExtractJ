"""
Devolver al origen y Actualizar carpeta: análisis, tabla, diferencias y aplicar.

Actualizar trabaja siempre con el workspace activo. Devolver lleva cada copia al suyo,
salvo que se pida el activo (`_al_activo`): dura lo que el análisis y no se recuerda.
"""

import itertools
import os
from datetime import datetime

from extractj.aplicar import (
    actualizar_ficheros, apartar_no_elegidas, copia_seguridad, copias_editadas, devolver_ficheros,
    entrada_actualizacion, guardar_versiones, preparar_escritura, registrar_devolucion,
    separar_movidas,
)
from extractj.diferencias import (
    bloques_de_filas, comparar_fuentes, contar_cambios, pliegues_de_filas,
)
from extractj.git import raiz_git, rama_git
from extractj.historial import tipo_historial
from extractj.registro import (
    apuntar_no_elegidas, borrar_carpeta_guardada, firma_fichero, leer_base, leer_con_formato,
    leer_registro, leer_registro_origenes,
)
from extractj.revision import (
    ESTADOS, ESTADOS_DEVOLVER, GRUPOS_ACTUALIZAR, GRUPOS_DEVOLVER, MARCABLES_DEVOLVER,
    PROBLEMAS, analizar_carpeta, analizar_devolucion, aviso_borrados, aviso_choques,
    aviso_ramas, aviso_workspaces, cambia_de_workspace, carpetas_que_faltan, coincide_ignorado,
    contar_grupos, copias_que_chocan, en_otra_rama, evaluar_devolucion, fila_en_grupo,
    grupos_que_chocan, juntar_grupos, limpiar_devoluciones, nombre_de_grupo, nombres_de_copias,
    ordenar_filas, poner_choques, poner_ignorados, poner_no_elegidas,
    poner_solo_formato, resolver_fila, ruta_ignorado, sin_elegir, sitio_de_devolucion,
)
from extractj.rutas import directorio_programa, nombre_carpeta, normalizar_ruta
from extractj.tareas import comprobar_cancelado
from extractj.textos import enumerar, lista_corta, plural, tx
from extractj.workspaces import Traslado

_numeros = itertools.count(1)                # el id de cada fila no se repite nunca


class Revision:
    """Las filas de un análisis. Son de aquí: la página solo enseña la vista que pide."""

    def __init__(self, clave, estados, marcables, grupos):
        self.clave = clave
        self.estados = estados               # {estado: tono con que se pinta}
        self.marcables = marcables
        self.grupos = grupos
        self.filas = []
        self.por_id = {}
        self.carpetas = []                   # las del último análisis
        self.tarea = None                    # el análisis en marcha
        self.aplicando = False               # lo confirmado no puede cambiar a medias

    def poner(self, filas):
        for fila in filas:
            fila.setdefault("id", next(_numeros))
        self.filas = filas
        self.por_id = {f["id"]: f for f in filas}

    def visibles(self, pestana):
        return [f for f in self.filas if fila_en_grupo(f, pestana, self.grupos)]

    def marcadas(self):
        """Las que se van a aplicar: con original o, al devolver, para crear."""
        return [f for f in self.filas if f["marcado"] and f["estado"] in self.marcables
                and (f["origen"] or f["estado"] == "crear")]

    def resumen(self):
        cuenta = {}
        for fila in self.filas:
            cuenta[fila["estado"]] = cuenta.get(fila["estado"], 0) + 1
        piezas = [plural("ficheros", len(self.filas))] if self.filas else []
        piezas += ["%s: %d" % (tx("estado." + e), cuenta[e]) for e in self.estados if e in cuenta]
        marcados = len(self.marcadas())
        return {
            "cuentas": contar_grupos(self.filas, self.grupos), "texto": "  ·  ".join(piezas),
            "franja": aviso_ramas(self.filas), "marcados": marcados,
            # Actualizar sin marcados también sirve: guarda el registro de orígenes, y
            # es como se apuntan los originales elegidos a mano.
            "se_puede": bool(marcados) or self.clave == "actualizar"
            and any(f["origen"] for f in self.filas),
        }

    def ver_fila(self, fila):
        return {
            "id": fila["id"], "fichero": fila["nombre"], "estado": fila["estado"],
            "tono": self.estados[fila["estado"]],
            "marcado": fila["marcado"] if fila["estado"] in self.marcables else None,
            "carpeta": nombre_carpeta(fila.get("carpeta", "")),
            "carpeta_copia": fila.get("carpeta", ""),
            "via": tx("via." + fila["via"]) if fila["via"] else "",
            "texto_origen": _texto_origen(fila), "copia": fila["local"],
            "original": fila["origen"] or "",
            "se_crea": fila["destino"] if fila["estado"] == "crear" else "",
            "ignorable": fila["estado"] in PROBLEMAS[self.clave],
            "ignorado": fila["estado"] == "ignorado",
            "elige": _que_se_elige(self.clave, fila),
            "admite_carpeta": self.clave == "devolver" and _admite_carpeta(fila),
            "rama": tx("explicacion.rama", antes=fila["rama"], ahora=fila["rama_actual"])
            if en_otra_rama(fila) else "",
            "choca": tx("explicacion.choca") if fila.get("choca") else "",
        }

    def ver_filas(self, filas):
        """Las filas ya ordenadas, para la página. Las copias que van al mismo original,
        juntas, y cada una dice de qué grupo es y cómo distinguirla de las demás."""
        vistas = [self.ver_fila(f) for f in juntar_grupos(filas)]
        por_id = {v["id"]: v for v in vistas}
        for suyas in grupos_que_chocan(self.filas).values():
            n, fichero = len(suyas), nombre_de_grupo(suyas)
            for fila, nombre in zip(suyas, nombres_de_copias(suyas)):
                if fila["id"] in por_id:
                    por_id[fila["id"]]["grupo"] = {
                        "id": suyas[0]["id"], "titulo": tx("grupo.titulo", fichero=fichero, n=n),
                        "copia": nombre, "fecha": _fecha(fila["local"])}
        return vistas


def _fecha(ruta):
    try:
        return datetime.fromtimestamp(os.path.getmtime(ruta)).strftime("%d/%m/%Y %H:%M")
    except (OSError, ValueError, OverflowError):
        return ""


def _posibles(fila):
    """Entre qué hay que elegir: los originales que existen o, si no hay ninguno,
    los sitios donde se podría crear."""
    return fila["candidatos"] if len(fila["candidatos"]) > 1 else fila.get("destinos") or []


def _que_se_elige(clave, fila):
    """Con «Elegir»: de una «lista»; la «carpeta» donde va lo que no viene de la
    extracción o se iba a crear; o el «fichero» original."""
    estado = fila.get("antes", "") if fila["estado"] == "ignorado" else fila["estado"]
    if len(_posibles(fila)) > 1:
        return "lista"
    if clave == "devolver" and estado in ("no_registrado", "crear") and not fila.get("perdido"):
        return "carpeta"
    return "fichero"


def _admite_carpeta(fila):
    """Si se le puede decir en qué carpeta va, junto con otros: no tiene original ni
    varios entre los que elegir."""
    return not fila["origen"] and len(_posibles(fila)) < 2


def _texto_origen(fila):
    if fila["origen"]:
        return fila["origen"]
    estado = fila.get("antes", "") if fila["estado"] == "ignorado" else fila["estado"]
    if estado == "crear":
        return plural("origen.crear", len(fila["faltan"]), ruta=fila["destino"]) \
            if fila["faltan"] else tx("origen.crear_sin_carpetas", ruta=fila["destino"])
    if estado == "varios":
        return tx("origen.varios", n=len(_posibles(fila)))
    if estado == "no_registrado":
        return tx("origen.no_registrado")
    return tx("origen." + estado) if estado in ("no_encontrado", "sin_workspace") else ""


def _sin_comparar(clave, fila):
    """Por qué no hay con qué comparar una fila, o ''."""
    if fila["origen"]:
        return ""
    if fila["estado"] == "ignorado":
        return tx("dif_ignorado." + clave)
    if fila["estado"] == "crear":
        texto = tx("dif.crear", ruta=fila["destino"])
        if fila["faltan"]:
            texto += "\n\n" + plural("dif.crear_carpetas", len(fila["faltan"]),
                                      carpetas="\n".join(fila["faltan"]))
        return texto
    if fila["estado"] == "varios":
        return tx("dif.varios", n=len(_posibles(fila)))
    estado = fila["estado"]
    return tx("dif." + (estado if estado in ("no_registrado", "sin_workspace") else "no_encontrado"))


def _en_utf16(texto, trozos):
    """Las posiciones como las cuenta JavaScript: un emoji ocupa dos."""
    if not trozos or texto.isascii():
        return trozos
    return [[len(texto[:p].encode("utf-16-le", "surrogatepass")) // 2 for p in t] for t in trozos]


def _ver_renglon(fila):
    """[n izq, n der, texto] si los dos lados son iguales, que es casi siempre, o
    [n izq, n der, texto izq, texto der, tipo, trozos izq, trozos der]."""
    tipo, n_izq, izq, n_der, der, trozos_izq, trozos_der = fila
    if tipo == "igual" and izq == der:
        return [n_izq, n_der, izq]
    return [n_izq, n_der, izq, der, tipo, _en_utf16(izq, trozos_izq), _en_utf16(der, trozos_der)]


class PuenteRevision:

    def _preparar_revision(self):
        self._revisiones = {
            "devolver": Revision("devolver", ESTADOS_DEVOLVER, MARCABLES_DEVOLVER, GRUPOS_DEVOLVER),
            "actualizar": Revision("actualizar", ESTADOS, {"cambiado"}, GRUPOS_ACTUALIZAR),
        }
        self._al_activo = False

    # ------------------------------------------------------------- workspaces
    def _resumir(self, r):
        """El resumen de una revisión, con lo que tiene que ver con los workspaces."""
        resumen, nombre = r.resumen(), self._ws.nombre_de_raiz
        avisos = [resumen["franja"]]
        if r.clave == "actualizar":
            avisos.append(aviso_workspaces(r.filas, nombre))
        else:
            avisos += [aviso_borrados(r.filas, nombre), aviso_choques(r.filas)]
            resumen["sin_elegir"] = len(sin_elegir(r.filas))
            resumen.update(self._interruptor(r))
        return {**resumen, "franja": "\n".join(filter(None, avisos))}

    def _interruptor(self, r):
        """A qué workspace se devuelve. Solo se puede elegir si hay copias que no salieron
        del activo de su proyecto. `destino` es el que se lee en el botón."""
        suyos, activos = {}, {}
        for raiz in dict.fromkeys(f["de_raiz"] for f in r.filas if f.get("de_raiz")):
            suyo, activo = self._ws.de_raiz(raiz), self._ws.activo_de_raiz(raiz)
            if activo and activo["id"] != suyo["id"]:
                suyos[suyo["id"]], activos[activo["id"]] = self._ws.nombre(suyo), self._ws.nombre(activo)
        van = {f["raiz"]: None for f in r.marcadas() if f.get("raiz")} if self._al_activo else {}
        return {
            "interruptor": {"al_activo": self._al_activo, "suyo": enumerar(list(suyos.values())),
                            "activo": enumerar(list(activos.values()))} if suyos else None,
            "borrado": any(f["estado"] == "sin_workspace" for f in r.filas),
            "destino": self._ws.nombre_de_raiz(next(iter(van))) if len(van) == 1 else ""}

    def _olvidar_analisis(self, seccion):
        """Lo que se analizó contra otro workspace ya no vale, tampoco a medias."""
        with self._cerrojo:
            r = self._revisiones[seccion]
            if r.tarea:
                r.tarea.cancelar()
                r.tarea = None
            r.poner([])
            r.carpetas = []
            if seccion == "devolver":
                self._al_activo = False

    def salir_de_devolver(self):
        """Devolver al activo no se recuerda: al salir de la pantalla, vuelve a lo de serie."""
        with self._cerrojo:
            if self._al_activo and not self._en_critica:
                self._olvidar_analisis("devolver")

    # ------------------------------------------------------------------ tabla
    def ver_revision(self, seccion, pestana):
        """Las filas de una pestaña, ya ordenadas, y los contadores de todas."""
        with self._cerrojo:
            r, orden = self._revisiones[seccion], self._cfg.interfaz["orden"][seccion]
            return {**self._resumir(r), "filas": r.ver_filas(ordenar_filas(
                r.visibles(pestana), orden["columna"], orden["inverso"]))}

    def marcar(self, seccion, quien, valor):
        """De las copias que van al mismo original solo vale una: marcar una quita las demás."""
        with self._cerrojo:
            r = self._revisiones[seccion]
            fila = r.por_id.get(quien)
            if fila and fila["estado"] in r.marcables:
                if valor and fila.get("choca"):
                    for otra in grupos_que_chocan(r.filas)[fila["choca"]]:
                        otra["marcado"] = False
                fila["marcado"], fila["desmarcada"] = bool(valor), False
            return self._resumir(r)

    def marcar_visibles(self, seccion, pestana, valor):
        """Solo toca lo que se ve en la pestaña. «Marcar cambiados» solo marca los
        cambiados: los conflictos, lo que no tiene referencia y las copias que van al mismo
        original, uno a uno, a propósito."""
        with self._cerrojo:
            for fila in self._revisiones[seccion].visibles(pestana):
                if not valor or fila["estado"] == "cambiado" and not fila.get("choca"):
                    fila["marcado"], fila["desmarcada"] = bool(valor), False
            return self.ver_revision(seccion, pestana)

    # --------------------------------------------------------------- ignorar
    def ignorar(self, seccion, quienes, valor):
        """Ignora (o deja de ignorar) los problemas elegidos en esa pantalla, y solo en
        ella. Se guarda en la configuración: sirve también para otra vez."""
        with self._cerrojo:
            r, cfg = self._revisiones[seccion], self._cfg
            filas = [r.por_id[q] for q in quienes if q in r.por_id]
            if valor:
                cfg.ignorar(seccion, [{"nombre": f["nombre"], "ruta": ruta_ignorado(f, seccion)}
                                      for f in filas if f["estado"] in PROBLEMAS[seccion]])
            else:
                quitar = [f for f in filas if f["estado"] == "ignorado"]
                cfg.ignorados = [e for e in cfg.ignorados
                                 if not any(coincide_ignorado(e, f, seccion) for f in quitar)]
            cambiadas = poner_ignorados(r.filas, cfg.ignorados, seccion)
            self._guardar()
            return {**self._resumir(r), "cambiadas": len(cambiadas)}

    def _repasar_ignorados(self):
        """Tras cambiar la lista desde Ajustes."""
        with self._cerrojo:
            for clave, r in self._revisiones.items():
                poner_ignorados(r.filas, self._cfg.ignorados, clave)

    def _repasar_formato(self):
        """Tras cambiar el ajuste de respetar el formato del original."""
        with self._cerrojo:
            filas = self._revisiones["devolver"].filas
            poner_choques(poner_no_elegidas(poner_solo_formato(filas, self._cfg.respetar_formato)),
                          self._cfg.respetar_formato)

    def tener_en_cuenta(self, quienes):
        """Las copias no elegidas vuelven a contar como las demás. Devuelve el resumen, con
        `error` si alguna no se ha podido quitar de la lista."""
        with self._cerrojo:
            r, por_carpeta, errores = self._revisiones["devolver"], {}, []
            if not r.aplicando:
                for fila in (r.por_id[q] for q in quienes if q in r.por_id):
                    if fila["estado"] == "no_elegida":
                        por_carpeta.setdefault(fila["carpeta"], []).append(fila)
            for carpeta, filas in por_carpeta.items():
                try:
                    apuntar_no_elegidas(carpeta, {f["nombre"]: None for f in filas})
                except OSError as error:
                    errores.append("%s (%s)" % (carpeta, error))
                    continue
                for fila in filas:
                    poner_solo_formato([evaluar_devolucion(fila)], self._cfg.respetar_formato)
            poner_choques(r.filas, self._cfg.respetar_formato)
            return {**self._resumir(r), "error": "\n".join(errores)}

    # ------------------------------------------------------------ diferencias
    def diferencias(self, tarea, seccion, quien, modo, forzar, vista, compacto=False):
        """Compara la copia y el original de una fila o, si ya se ha devuelto, el original
        de antes con el de ahora. `vista` es la clave de lo que ya se está viendo: si es lo
        mismo no se repite, y no se pierde el punto de lectura. Con `compacto`, dice
        también qué líneas iguales se pueden plegar."""
        self._lanzar(tarea, lambda t: self._comparar(
            self._revisiones[seccion], quien, modo, forzar, vista, bool(compacto)))

    def _comparar(self, revision, quien, modo, forzar, vista, compacto):
        with self._cerrojo:
            fila = dict(revision.por_id.get(quien) or {})
            ignorar = self._cfg.interfaz["ignorar_espacios"]
            otras, propia = self._otras_copias(revision, fila)
        if not fila:
            return {}
        otra = otras.get(modo)
        comun = {"copias": [[m, o["boton"], o["ayuda"]] for m, o in otras.items()]}
        motivo = "" if otra else _sin_comparar(revision.clave, fila)
        if motivo:
            return {**comun, "clave": "", "modo": "actual", "mensaje": motivo}

        original, copia, base, modos = fila["origen"], fila["local"], None, None
        lados = revision.clave
        if fila["estado"] in ("devuelto", "creado"):
            # Copia y original ya son iguales: lo que se quiere ver es qué ha cambiado
            original, copia = fila["respaldo"], original
            lados = fila["estado"]
            if original and not os.path.isfile(original):
                return {"clave": "", "mensaje": tx("dif.sin_respaldo")}
        elif fila["estado"] == "conflicto":
            with self._critica:              # nadie está cambiando el fichero de textos base
                base = leer_base(fila["carpeta"], fila["nombre"], fila.get("base"))
            modos = {"base": base is not None}
        if otra:
            original = otra["local"]
        elif base is None or modo not in ("tuyo", "original"):
            modo = "actual"
        clave = repr((original, firma_fichero(original), copia, firma_fichero(copia), modo, ignorar,
                      compacto))
        comun.update(clave=clave, modo=modo, modos=modos)
        if clave == vista and not forzar:
            return {**comun, "igual": True}

        izquierda, derecha = {"tuyo": (base, copia), "original": (base, original)}.get(
            modo, (original or b"", copia))
        resultado = comparar_fuentes(izquierda, derecha, ignorar, forzar)
        if "filas" not in resultado:
            return {**comun, **resultado}
        # En Actualizar entra lo de la izquierda: esas líneas son las que se añaden,
        # aunque al comparar salgan como «solo a la izquierda».
        entra = revision.clave == "actualizar" and modo == "actual"
        bloques = bloques_de_filas(resultado["filas"])
        mas, menos = contar_cambios(resultado["filas"])[::-1 if entra else 1]
        if lados == "creado" and not resultado["filas"]:
            resultado["nota"] = tx("dif.creado_vacio")
        lados = "dif_lados." + (lados if modo == "actual" else modo)
        titulos = [otra["titulo"], propia] if otra else [tx(lados + lado) for lado in ("_izq", "_der")]
        return {
            **comun, "renglones": [_ver_renglon(f) for f in resultado["filas"]],
            "bloques": bloques, "entra_izquierda": entra,
            "pliegues": pliegues_de_filas(resultado["filas"]) if compacto else [],
            "titulos": titulos,
            "resumen": resultado["nota"] or plural("dif.resumen", len(bloques), mas=mas, menos=menos),
        }

    @staticmethod
    def _otras_copias(revision, fila):
        """Con qué otras copias del mismo original se puede comparar esta, {modo: {local,
        boton, ayuda, titulo}}, y el título de la suya. Se llama con el cerrojo."""
        if not fila.get("choca"):
            return {}, ""
        suyas, otras, propia = grupos_que_chocan(revision.filas)[fila["choca"]], {}, ""
        for f, nombre in zip(suyas, nombres_de_copias(suyas)):
            if f["id"] == fila["id"]:
                propia = tx("dif_copia.esta", carpeta=nombre)
                continue
            otras["copia:%d" % f["id"]] = {
                "local": f["local"], "ayuda": tx("dif_copia.ayuda", ruta=f["local"]),
                "titulo": tx("dif_copia.otra", carpeta=nombre),
                "boton": tx("dif_copia.boton") if len(suyas) == 2
                else tx("dif_copia.boton_varias", carpeta=nombre)}
        return otras, propia

    # -------------------------------------------------------- elegir original
    def elegir_original(self, tarea, seccion, quien):
        """Entre los candidatos si hay varios y, si no, con el diálogo de Windows."""
        self._lanzar(tarea, lambda t: self._elegir_original(t, self._revisiones[seccion], quien))

    def _inicial(self, ruta):
        """La carpeta más cercana a `ruta` que exista, para abrir un diálogo."""
        carpeta = os.path.dirname(ruta or "")
        while carpeta and not os.path.isdir(carpeta) and os.path.dirname(carpeta) != carpeta:
            carpeta = os.path.dirname(carpeta)
        return carpeta if carpeta and os.path.isdir(carpeta) else \
            next(iter(self._raices()), directorio_programa())

    def _elegir_original(self, tarea, revision, quien):
        """Entre varios, de la lista. Si no viene de la extracción (o lo que no está se
        iba a crear), se elige la carpeta donde va; si no, el fichero original."""
        fila = revision.por_id.get(quien)
        if not fila:
            return False
        posibles, elige = _posibles(fila), _que_se_elige(revision.clave, fila)
        if elige == "lista":
            de_crear = posibles is not fila["candidatos"]
            elegido = tarea.preguntar(
                "lista", titulo=tx("original.varios", nombre=fila["nombre"]),
                texto=tx("original.destinos_texto" if de_crear else "original.varios_texto"),
                opciones=posibles, elegida=fila["origen"] or posibles[0], boton=tx("comun.aceptar"))
        elif elige == "carpeta":
            carpeta = self._ventana.elegir_carpeta(self._inicial(fila.get("destino") or ""))
            elegido = os.path.join(carpeta, fila["nombre"]) if carpeta else ""
        else:
            elegido = self._ventana.elegir_fichero(self._inicial(
                fila["origen"] or fila.get("perdido") or ""))
        if not elegido:
            return False
        if normalizar_ruta(elegido) == normalizar_ruta(fila["local"]):
            tarea.avisar(tx("comun.no_se_puede"), tx("original.es_la_copia"), "error")
            return False
        return self._poner_elegidos(
            revision, [(fila, self._con_original(revision, fila, elegido))])

    def elegir_carpeta_para(self, tarea, quienes):
        """La carpeta del origen a la que van varios ficheros de Devolver, elegida una sola
        vez. True si se ha puesto alguno."""
        self._lanzar(tarea, lambda t: self._elegir_carpeta_para(t, quienes))

    def _elegir_carpeta_para(self, tarea, quienes):
        """El que ya esté allí se compara; el que no, se creará al devolver. Los que ya
        tienen original, o varios entre los que elegir, se saltan y se dice."""
        revision = self._revisiones["devolver"]
        filas = [revision.por_id[q] for q in quienes if q in revision.por_id]
        suyas = [f for f in filas if _admite_carpeta(f)]
        saltadas = [f["nombre"] for f in filas if not _admite_carpeta(f)]
        if not suyas:
            return False
        carpeta = self._ventana.elegir_carpeta(self._inicial(
            next((f["destino"] for f in suyas if f.get("destino")), "")))
        if not carpeta:
            return False
        if any(normalizar_ruta(os.path.dirname(f["local"])) == normalizar_ruta(carpeta) for f in suyas):
            tarea.avisar(tx("comun.no_se_puede"), tx("original.es_la_carpeta"), "error")
            return False
        nuevas = []
        for fila in suyas:
            comprobar_cancelado(tarea.cancelada)
            nuevas.append((fila, self._con_original(
                revision, fila, os.path.join(carpeta, fila["nombre"]))))
        if not self._poner_elegidos(revision, nuevas):
            return False
        if saltadas:
            tarea.progreso(hecho=True)
            tarea.avisar(plural("original.carpeta_puesta", len(suyas)), plural(
                "original.saltados", len(saltadas), ficheros=lista_corta(
                    ["· " + nombre for nombre in saltadas])))
        return True

    def _con_original(self, revision, fila, elegido):
        """La fila con ese original, ya comparada. No toca la de la tabla. Con otro original,
        si chocaba con otra copia hay que volver a mirarlo desde cero."""
        nueva = {**fila, "origen": os.path.normpath(elegido), "destinos": [],
                 "choca": "", "desmarcada": False,
                 "raiz": raiz_git(os.path.dirname(elegido))}
        nueva.pop("perdido", None)
        nueva.pop("antes", None)
        if revision.clave == "devolver":
            nueva["via"] = "elegido"
            poner_solo_formato([evaluar_devolucion(nueva)], self._cfg.respetar_formato)
        else:
            resolver_fila(nueva, elegido)
            if nueva["via"] != "package" or nueva["origen"] not in nueva["candidatos"]:
                nueva["via"] = "elegido"
        nueva["rama_actual"] = rama_git(os.path.dirname(nueva["origen"] or nueva["destino"]))
        return nueva

    def _poner_elegidos(self, revision, pares):
        """[(fila, como queda)], todas de una vez: la página puede estar mirando. False si ya
        se está devolviendo o actualizando: se escribe lo que se ha confirmado, no otra cosa.
        Lo elegido deja de estar ignorado: si no, volvería a ignorarse solo."""
        problemas = (*PROBLEMAS[revision.clave], "ignorado")
        with self._cerrojo:
            if revision.aplicando:
                return False
            quedan = [e for e in self._cfg.ignorados if not any(
                f["estado"] in problemas and coincide_ignorado(e, f, revision.clave)
                for par in pares for f in par)]
            for fila, nueva in pares:
                if fila["estado"] == "no_elegida":       # se ha vuelto a pensar
                    try:
                        apuntar_no_elegidas(fila["carpeta"], {fila["nombre"]: None})
                    except OSError:
                        pass
                fila.pop("perdido", None)
                fila.pop("antes", None)
                fila.update(nueva)
            if len(quedan) < len(self._cfg.ignorados):
                self._cfg.ignorados = quedan
                poner_ignorados(revision.filas, quedan, revision.clave)
                self._guardar()
            if revision.clave == "devolver":
                poner_choques(revision.filas, self._cfg.respetar_formato)
            return True

    def _raices(self, propias=()):
        """Dónde buscar los originales: en el workspace activo o, con `propias`, en el de
        esas copias. Solo lo que existe."""
        return [r for r in self._ws.raices_para(self._cfg.raices_busqueda, propias)
                if os.path.isdir(r)]

    # --------------------------------------------------------------- analizar
    def _analizar(self, tarea, revision, trabajo, carpetas, al_activo=False):
        """`trabajo(avisar, cancelar)` devuelve las filas. Un análisis abandonado no
        cambia nada: solo cuenta el último."""
        with self._cerrojo:
            if revision.tarea:
                revision.tarea.cancelar()
            revision.tarea = tarea
            revision.poner([])
            if revision.clave == "devolver":
                self._al_activo = al_activo
        tarea.progreso(empieza=True)
        filas = trabajo(lambda texto: tarea.progreso(texto=texto), tarea.cancelada)
        with self._cerrojo:
            comprobar_cancelado(tarea.cancelada)
            poner_ignorados(filas, self._cfg.ignorados, revision.clave)
            revision.poner(filas)
            revision.carpetas = list(carpetas)
            revision.tarea = None
        return len(filas)

    # -------------------------------------------------- las carpetas de cada pantalla
    # Devolver y Actualizar tienen su lista de carpetas, guardada en la configuración.
    # Cada una con su casilla: las desmarcadas se quedan apuntadas, pero no se analizan
    # ni se tocan.
    def _lista(self, seccion):
        cfg = self._cfg
        if seccion == "actualizar" and cfg.carpetas_actualizar is None:
            cfg.carpetas_actualizar = [{"ruta": cfg.carpeta_constante(), "activa": True}]
        return cfg.carpetas_devolver if seccion == "devolver" else cfg.carpetas_actualizar

    def _activas(self, seccion):
        return [c["ruta"] for c in self._lista(seccion) if c["activa"]]

    def _ver_carpetas(self, seccion, error=""):
        carpetas = []
        for c in self._lista(seccion):
            ruta = c["ruta"]
            if not os.path.isdir(ruta):
                nota = "no_existe"
            elif seccion == "actualizar":
                nota = "con_registro" if leer_registro(ruta) else "sin_registro_actualizar"
            else:
                registro = leer_registro(ruta) or ({}, {})
                nota = ("con_registro" if registro[1] else "sin_huellas" if registro[0]
                        else "sin_registro")
            carpetas.append({"ruta": ruta, "activa": c["activa"], "nota": tx("nota_carpeta." + nota),
                             "mal": nota == "no_existe"})
        return {"carpetas": carpetas, "error": error,
                "raices": [{"ruta": r, "existe": os.path.isdir(r)}
                           for r in self._ws.raices_para(self._cfg.raices_busqueda)]}

    def _ultima_extraccion(self):
        """La carpeta de la extracción más reciente que siga en el disco, o ''."""
        for entrada in self._cfg.historial:
            destino = entrada.get("destino")
            if tipo_historial(entrada) == "extraccion" and destino and os.path.isdir(destino):
                return destino
        return ""

    def _sumar_carpeta(self, seccion, ruta, activa=True):
        ruta = os.path.normpath(ruta)
        lista = self._lista(seccion)
        for c in lista:
            if normalizar_ruta(c["ruta"]) == normalizar_ruta(ruta):
                c["activa"] = c["activa"] or activa
                return
        lista.append({"ruta": ruta, "activa": activa})

    def _quitar_filas(self, seccion, rutas):
        r = self._revisiones[seccion]
        fuera = {normalizar_ruta(x) for x in rutas}
        r.poner([f for f in r.filas if normalizar_ruta(f.get("carpeta", "")) not in fuera])
        if seccion == "devolver":
            poner_choques(r.filas, self._cfg.respetar_formato)

    def entrar_carpetas(self, seccion, carpetas):
        """Al entrar. Con carpetas (desde un reciente o al extraer), esas quedan como
        las únicas marcadas; las demás siguen en la lista. Si la lista de Devolver
        está vacía, se propone la última extracción."""
        with self._cerrojo:
            lista = self._lista(seccion)         # la de Actualizar empieza con la Constante
            if carpetas:
                for c in lista:
                    c["activa"] = False
                for carpeta in carpetas:
                    self._sumar_carpeta(seccion, carpeta)
                self._quitar_filas(seccion, [c["ruta"] for c in self._lista(seccion)
                                             if not c["activa"]])
            elif seccion == "devolver" and not lista:
                ultima = self._ultima_extraccion()
                if ultima:
                    self._sumar_carpeta(seccion, ultima)
            self._guardar()
            return self._ver_carpetas(seccion)

    def sumar_carpeta(self, seccion, cual, ruta=""):
        """`cual`: la elegida («ruta»), la última extracción o la Constante."""
        with self._cerrojo:
            if cual == "ultima":
                ruta = self._ultima_extraccion()
                if not ruta:
                    return self._ver_carpetas(seccion, tx("devolver.sin_ultima"))
            elif cual == "constante":
                ruta = self._cfg.carpeta_constante()
                if not os.path.isdir(ruta):
                    return self._ver_carpetas(seccion, tx("devolver.sin_constante", ruta=ruta))
            self._sumar_carpeta(seccion, ruta)
            self._guardar()
            return self._ver_carpetas(seccion)

    def quitar_carpeta(self, seccion, ruta):
        """Con ella se van sus filas."""
        with self._cerrojo:
            lista = self._lista(seccion)
            lista[:] = [c for c in lista if c["ruta"] != ruta]
            self._quitar_filas(seccion, [ruta])
            self._guardar()
            return self._ver_carpetas(seccion)

    def activar_carpeta(self, seccion, ruta, valor):
        """Desmarcada, sus filas salen de la tabla. Al volver a marcarla, la página
        vuelve a analizar."""
        with self._cerrojo:
            for c in self._lista(seccion):
                if c["ruta"] == ruta:
                    c["activa"] = bool(valor)
            if not valor:
                self._quitar_filas(seccion, [ruta])
            self._guardar()
            return self._ver_carpetas(seccion)

    def _carpetas_para_analizar(self, tarea, seccion):
        """Las marcadas, o None tras avisar de por qué no se puede."""
        titulo = tx("analisis.no_se_puede")
        with self._cerrojo:
            hay, carpetas = bool(self._lista(seccion)), self._activas(seccion)
        if not carpetas:
            return tarea.avisar(titulo, tx("carpetas.ninguna_marcada" if hay
                                           else "carpetas.ninguna." + seccion))
        faltan = [c for c in carpetas if not os.path.isdir(c)]
        if faltan:
            return tarea.avisar(titulo, tx("carpetas.no_existen", carpetas="\n".join(faltan)),
                                "error")
        return carpetas

    # ------------------------------------------------------------ Devolver: analizar
    def analizar_devolver(self, tarea, al_activo=False):
        """El resultado es el número de ficheros, o None si no se ha podido analizar. Con
        `al_activo`, contra el workspace activo en vez del que salió cada copia."""
        self._lanzar(tarea, lambda t: self._analizar_devolver(t, bool(al_activo)))

    def _analizar_devolver(self, tarea, al_activo):
        carpetas = self._carpetas_para_analizar(tarea, "devolver")
        if not carpetas:
            return None
        self._detectar([r for c in carpetas for r in self._raices_de_copias(c)])
        with self._cerrojo:
            raices = self._raices()
        sin_registro = [c for c in carpetas if not (leer_registro(c) or ({},))[0]]
        if sin_registro and not raices:
            tarea.avisar(tx("devolver.sin_registro"), tx(
                "devolver.sin_registro_texto", carpetas="\n".join(sin_registro)), "aviso")
        excluir = [self._cfg.almacen()] + carpetas

        traslado = Traslado(self._ws, al_activo)

        def trabajo(avisar, cancelar):
            filas = []
            for carpeta in carpetas:
                avisar(tx("analisis.carpeta", carpeta=nombre_carpeta(carpeta)))
                propias = () if al_activo else self._raices_de_copias(carpeta)
                filas += analizar_devolucion(carpeta, self._raices(propias), excluir, avisar,
                                             cancelar, traslado)
            filas = poner_no_elegidas(poner_solo_formato(filas, self._cfg.respetar_formato, cancelar))
            return poner_choques(filas, self._cfg.respetar_formato)
        n = self._analizar(tarea, self._revisiones["devolver"], trabajo, carpetas, al_activo)
        if not n:
            tarea.avisar(tx("analisis.vacio"), tx("devolver.vacias"))
        return n

    # ---------------------------------------------------------- Actualizar: analizar
    def analizar_actualizar(self, tarea):
        """El resultado es el número de ficheros, o None si no se ha podido analizar."""
        self._lanzar(tarea, self._analizar_actualizar)

    def _analizar_actualizar(self, tarea):
        titulo = tx("analisis.no_se_puede")
        carpetas = self._carpetas_para_analizar(tarea, "actualizar")
        if not carpetas:
            return None
        self._detectar()
        with self._cerrojo:
            raices, almacen = self._ws.raices_para(self._cfg.raices_busqueda), self._cfg.almacen()
        faltan = [r for r in raices if not os.path.isdir(r)]
        # Con registro ya se sabe dónde está cada original: se busca donde se pueda. Una
        # carpeta de búsqueda puede no existir en la rama activa.
        if not all(leer_registro_origenes(c) for c in carpetas):
            if not raices:
                return tarea.avisar(titulo, tx("actualizar.sin_raices"), "error")
            if faltan:
                return tarea.avisar(titulo, tx("actualizar.raices_no_existen",
                                               carpetas="\n".join(faltan)), "error")
        raices = [r for r in raices if r not in faltan]

        traslado = Traslado(self._ws, al_activo=True)

        def trabajo(avisar, cancelar):
            filas = []
            for carpeta in carpetas:
                avisar(tx("analisis.carpeta", carpeta=nombre_carpeta(carpeta)))
                otras = [c for c in carpetas if c != carpeta]
                for fila in analizar_carpeta(carpeta, raices, [almacen] + otras, avisar, cancelar,
                                             None, traslado):
                    fila["carpeta"] = carpeta
                    filas.append(fila)
            return filas
        n = self._analizar(tarea, self._revisiones["actualizar"], trabajo, carpetas)
        if not n:
            tarea.avisar(tx("analisis.vacio"), tx("actualizar.vacia"))
        return n

    # ------------------------------------------------------ aplicar: actualizar
    def aplicar(self, tarea, seccion):
        """Devuelve o actualiza lo marcado. El resultado lleva `grupos` si cambian. Al
        devolver, el progreso de `hecho` dice cuáles han sido."""
        self._lanzar(tarea, lambda t: self._aplicar(t, seccion))

    def _aplicar(self, tarea, seccion):
        r = self._revisiones[seccion]
        with self._cerrojo:
            r.aplicando = True
        try:
            return getattr(self, "_aplicar_" + seccion)(tarea)
        finally:
            with self._cerrojo:
                r.aplicando = False

    def _aplicar_actualizar(self, tarea):
        """Carpeta a carpeta: actualiza lo marcado y apunta el original de cada fichero,
        aunque no haya nada marcado. Antes de tocar nada se guardan, de todas, las
        versiones que se van a sustituir."""
        r, cfg = self._revisiones["actualizar"], self._cfg
        carpetas = [c for c in r.carpetas if any(normalizar_ruta(f["carpeta"]) == normalizar_ruta(c)
                                                 and f["origen"] for f in r.filas)]
        perdidas = [c for c in carpetas if not os.path.isdir(c)]
        if perdidas:
            return tarea.avisar(tx("comun.no_se_puede"), tx(
                "actualizar.ya_no_existe", carpetas="\n".join(perdidas)), "error")
        todas = self._confirmar_editadas(tarea, r.marcadas())
        if todas is None:
            return None
        self._parar_revision()
        trabajo = []                         # (carpeta, sus filas, sus marcadas)
        for carpeta in carpetas:
            suyas = [f for f in r.filas if normalizar_ruta(f["carpeta"]) == normalizar_ruta(carpeta)]
            trabajo.append((carpeta, suyas, [f for f in todas if f in suyas]))

        guardar, guardados, errores = bool(todas and cfg.max_guardados), {}, []
        if guardar:
            tarea.progreso(texto=tx("actualizar.guardando"))
            with self._sin_interrumpir():
                for carpeta, _, marcadas in trabajo:
                    viejas = [f for f in marcadas if os.path.lexists(f["local"])]
                    if viejas:               # una copia borrada tras analizar se vuelve a traer
                        guardado, error = guardar_versiones(carpeta, viejas, cfg.almacen())
                        if error:
                            errores.append("%s: %s" % (carpeta, error))
                        else:
                            guardados[carpeta] = guardado
            if errores and not tarea.confirmar(
                    tx("actualizar.sin_copia"), tx("actualizar.sin_copia_texto",
                                                   error="\n".join(errores)),
                    tx("actualizar.sin_copia_boton"), por_defecto=False):
                for guardado in guardados.values():
                    borrar_carpeta_guardada(guardado["carpeta"])
                return None

        total, partes, problemas = 0, [], bool(errores)
        with self._sin_interrumpir():
            for carpeta, suyas, marcadas in trabajo:
                n, fallidos, error_registro = actualizar_ficheros(
                    carpeta, suyas, marcadas, lambda i, nombre: tarea.avanzar(
                        i, len(marcadas), tx("extraer.copiando", nombre=nombre)),
                    self._ws.borradas())
                guardado = guardados.get(carpeta)
                entrada = entrada_actualizacion(carpeta)
                with self._cerrojo:
                    cfg.anadir_reciente(entrada, tipo="actualizacion")
                    if guardado:
                        cfg.asignar_guardado(entrada, guardado, tipo="actualizacion")
                    cfg.anadir_historial_actualizacion(carpeta, n)
                    self._guardar()
                total += n
                parte = [tx("actualizar.hecho_en", carpeta=carpeta) if marcadas
                         else tx("actualizar.solo_registro", carpeta=carpeta)]
                if guardado:
                    parte.append(tx("actualizar.viejas_en", carpeta=guardado["carpeta"]))
                elif marcadas and not guardar:
                    parte.append(tx("actualizar.viejas_no"))
                if fallidos:
                    parte.append(tx("actualizar.fallidos", ficheros=lista_corta(fallidos)))
                if error_registro:
                    parte.append(tx("actualizar.error_registro", error=error_registro))
                problemas = problemas or bool(fallidos or error_registro)
                partes.append("\n".join(parte))

        tarea.progreso(hecho=True)
        tarea.avisar(plural("actualizar.hecho", total) if todas else tx("actualizar.registrado"),
                     "\n\n".join(partes), "aviso" if problemas else "hecho")
        return {"grupos": self._grupos()}

    def _confirmar_editadas(self, tarea, marcadas):
        """Actualizar sustituye la copia entera: si lleva cambios sin devolver, se dice
        antes. Las filas que se actualizan al final, o None si se cancela."""
        editadas = copias_editadas(marcadas)
        if not editadas:
            return marcadas
        varias = len({f["carpeta"] for f in marcadas}) > 1
        lista = ["· " + f["nombre"] + ("  (%s)" % nombre_carpeta(f["carpeta"]) if varias else "")
                 for f in editadas]
        fuera = {f["id"] for f in editadas}
        resto = [f for f in marcadas if f["id"] not in fuera]
        botones = [("todas", tx("actualizar.editadas_boton"))]
        if resto:
            botones.append(("resto", plural("actualizar.solo_resto", len(resto))))
        botones.append(("cancelar", tx("comun.cancelar")))
        eleccion = tarea.elegir(
            tx("actualizar.editadas"),
            plural("actualizar.editadas_texto", len(editadas), ficheros=lista_corta(lista))
            + "\n\n" + tx("actualizar.editadas_se_guardan" if self._cfg.max_guardados
                          else "actualizar.editadas_se_pierden"),
            botones, "resto" if resto else "cancelar")
        return {"todas": marcadas, "resto": resto}.get(eleccion)

    # -------------------------------------------------------- aplicar: devolver
    def _aplicar_devolver(self, tarea):
        r, cfg = self._revisiones["devolver"], self._cfg
        marcadas = self._confirmar_devolver(tarea, r.marcadas()) if r.marcadas() else None
        if not marcadas:
            return None
        self._parar_revision()
        with self._cerrojo:
            sin_decidir = sin_elegir(r.filas)
            grupos = grupos_que_chocan(r.filas)
            for fila in marcadas:            # las que se descartan al elegir esta
                fila["otras"] = [{"local": f["local"], "carpeta": f["carpeta"], "nombre": f["nombre"],
                                  "huella": f["h_local"]}
                                 for f in grupos.get(fila.get("choca"), []) if f is not fila]
        with self._sin_interrumpir():
            # Si algo se ha movido desde el análisis, ese fichero se salta. Y sin copia
            # de seguridad no se toca nada: poder deshacer es parte de la función.
            validas, movidas = separar_movidas(marcadas)
            validas, tampoco = preparar_escritura(validas, cfg.respetar_formato)
            movidas += tampoco
            borradas = self._ws.borradas()
            copia, error = copia_seguridad(validas, cfg.almacen(), borradas) \
                if validas else (None, "")
            if copia:
                devueltas, fallidos = devolver_ficheros(copia, lambda i, nombre: tarea.avanzar(
                    i, len(validas), tx("extraer.copiando", nombre=nombre)))
                errores_registro = registrar_devolucion(r.filas, devueltas, borradas) \
                    + apartar_no_elegidas(devueltas)
                tocadas = [f for f in validas if f["aplicado"]]
                with self._cerrojo:
                    if tocadas:
                        cfg.anadir_historial_devolucion(
                            sorted({f["carpeta"] for f in tocadas}, key=str.lower),
                            [(f["origen"], f["nombre"]) for f in tocadas], copia["carpeta"],
                            sum(f["creado"] for f in tocadas))
                    for fila in devueltas:
                        # Cómo era el original, para enseñar qué ha cambiado: '' si no estaba
                        fila["respaldo"] = "" if fila["creado"] else os.path.join(
                            copia["carpeta"], fila["guardado_como"])
                        fila.update(estado="creado" if fila["creado"] else "devuelto",
                                    marcado=False, h_origen=fila["h_nueva"],
                                    base=fila["h_nueva"], candidatos=[fila["origen"]],
                                    destino=None, destinos=[], faltan=[], suelto=False)
                    self._repasar_vecinas(r.filas, devueltas)
                    self._guardar()
                convertidas = [f for f in devueltas if f["escribir"] is not None]
                for fila in validas:
                    fila["escribir"] = None          # ya escrito: no hace falta en memoria
                if not tocadas:
                    borrar_carpeta_guardada(copia["carpeta"])
                limpiar_devoluciones(cfg.almacen(), cfg.devoluciones_dias, cfg.devoluciones_max)
        if not validas:
            return tarea.avisar(tx("devolver.nada"), tx("devolver.movidos_todos"), "aviso")
        if not copia:
            return tarea.avisar(tx("devolver.nada"), tx("devolver.sin_copia", error=error), "error")

        partes = []
        creados = [f for f in devueltas if f["creado"]]
        if creados:
            carpetas_nuevas = sum(len(f["creadas"]) for f in creados)
            partes.append(plural("devolver.creados", len(creados)) + (
                " " + plural("devolver.carpetas_creadas", carpetas_nuevas)
                if carpetas_nuevas else ""))
        if any(not f["creado"] for f in tocadas):
            partes.append(tx("devolver.copia_en", carpeta=copia["carpeta"]))
        en_utf8 = [f["nombre"] for f in devueltas if f.get("en_utf8")]
        con_formato = [f for f in convertidas if not f.get("en_utf8")]
        if con_formato:
            partes.append(plural("devolver.con_formato", len(con_formato)))
        if en_utf8:
            partes.append(tx("devolver.hecho_utf8", ficheros=lista_corta(en_utf8)))
        sin_igualar = [f["nombre"] for f in convertidas if f["sin_igualar"]]
        if sin_igualar:
            partes.append(tx("devolver.sin_igualar", ficheros=lista_corta(sin_igualar)))
        if tocadas:
            partes.append(tx("devolver.se_puede_deshacer", n=cfg.devoluciones_max,
                             dias=plural("dias", cfg.devoluciones_dias)))
        if sin_decidir:
            partes.append(plural("devolver.sin_elegir", len(sin_decidir), ficheros=lista_corta(
                ["· " + nombre_de_grupo(suyas) for suyas in sin_decidir])))
        if movidas:
            partes.append(tx("devolver.movidos", ficheros=lista_corta([f["nombre"] for f in movidas])))
        if fallidos:
            partes.append(tx("devolver.fallidos", ficheros=lista_corta(fallidos)))
        if errores_registro:
            partes.append(tx("devolver.error_registro", carpetas="\n".join(errores_registro)))
        tarea.progreso(hecho=True, devueltas=[f["id"] for f in devueltas])
        tarea.avisar(plural("devolver.hecho", len(devueltas)), "\n\n".join(partes),
                     "aviso" if movidas or fallidos or errores_registro else "hecho")
        return {"grupos": self._grupos()}

    def _repasar_vecinas(self, filas, devueltas):
        """Las demás copias de lo que se acaba de devolver: su original ya es otro, o se han
        descartado al elegir la que se ha devuelto."""
        hechas, sitios = {id(f) for f in devueltas}, {sitio_de_devolucion(f) for f in devueltas}
        for fila in filas:
            if id(fila) in hechas or not (fila["origen"] or fila.get("destino")) \
                    or sitio_de_devolucion(fila) not in sitios:
                continue
            if fila["estado"] == "igual":
                fila["base"] = fila["h_local"]       # es lo que acaba de quedar apuntado
            elif fila["estado"] == "ignorado":
                continue
            fila["origen"] = fila["origen"] or fila["destino"]
            fila["candidatos"] = [fila["origen"]]
            poner_no_elegidas(poner_solo_formato(
                [evaluar_devolucion(fila)], self._cfg.respetar_formato))
        poner_choques(filas, self._cfg.respetar_formato)

    def _confirmar_choques(self, tarea, marcadas):
        """Dos copias distintas no caben en el mismo original: la segunda machacaría a la
        primera, y ese trabajo se perdería sin que nadie lo dijera. No va ninguna."""
        chocan = copias_que_chocan(marcadas, self._cfg.respetar_formato)
        if not chocan:
            return marcadas
        fuera = {f["id"] for suyas in chocan for f in suyas}
        resto = [f for f in marcadas if f["id"] not in fuera]
        texto = plural("devolver.chocan_texto", len(chocan), ficheros=lista_corta([
            tx("devolver.chocan_linea", nombre=suyas[0]["nombre"],
               carpetas="\n".join("    " + f["carpeta"] for f in suyas)) for suyas in chocan]))
        if not resto:
            return tarea.avisar(tx("devolver.chocan"), texto, "aviso")
        eleccion = tarea.elegir(tx("devolver.chocan"), texto, [
            ("resto", plural("devolver.solo_resto", len(resto))),
            ("cancelar", tx("comun.cancelar"))], "cancelar")
        return resto if eleccion == "resto" else None

    def _confirmar_devolver(self, tarea, marcadas):
        """Las filas que se devuelven al final, o None si se cancela."""
        marcadas = self._confirmar_choques(tarea, marcadas)
        if not marcadas:
            return None
        ajenas = [f for f in marcadas if f["via"] != "elegido" and cambia_de_workspace(f)]
        if ajenas:
            antes, ahora = [enumerar(list(dict.fromkeys(self._ws.nombre_de_raiz(f[clave]) for f in ajenas)))
                            for clave in ("de_raiz", "raiz")]
            if not tarea.confirmar(
                    tx("workspace.devolver", workspace=ahora),
                    plural("workspace.devolver_texto", len(ajenas), antes=antes, ahora=ahora),
                    tx("workspace.devolver_boton", workspace=ahora)):
                return None
        # La rama se vuelve a mirar ahora: puede haber cambiado desde el análisis
        cache = {}
        with self._cerrojo:
            for fila in marcadas:
                fila["rama_actual"] = rama_git(os.path.dirname(fila["origen"] or fila["destino"]),
                                               cache)
        ajenas = [f for f in marcadas if en_otra_rama(f)]
        if ajenas:
            lista = lista_corta([tx("devolver.otra_rama_linea", nombre=f["nombre"], antes=f["rama"],
                               ahora=f["rama_actual"]) for f in ajenas])
            if not tarea.confirmar(
                    tx("devolver.otra_rama"), plural("devolver.otra_rama_texto", len(ajenas),
                                                     ficheros=lista),
                    tx("devolver.igualmente"), por_defecto=False):
                return None
        arriesgadas = ["· " + f["nombre"] for f in marcadas
                       if f["estado"] not in ("cambiado", "crear")]
        if arriesgadas and not tarea.confirmar(
                tx("devolver.arriesgado"), plural("devolver.arriesgado_texto", len(arriesgadas),
                                                  ficheros=lista_corta(arriesgadas)),
                tx("devolver.sobrescribir")):
            return None
        marcadas = self._confirmar_crear(tarea, marcadas)
        return self._confirmar_formato(tarea, marcadas) if marcadas else None

    def _confirmar_formato(self, tarea, marcadas):
        """Los caracteres que no existen en la codificación del original no se convierten
        a medias ni se cambian por «?»: ese fichero va en UTF-8, o no va."""
        lineas, afectadas = [], []
        for fila in marcadas:
            fila["en_utf8"] = False
            if self._cfg.respetar_formato and fila["estado"] != "crear":
                no_caben = leer_con_formato(fila["local"], fila["origen"])[1]
                if no_caben:
                    afectadas.append(fila)
                    lineas.append(tx("devolver.no_caben_linea", nombre=fila["nombre"], donde=", ".join(
                        [tx("devolver.no_caben_caracter", caracter=c if c.isprintable()
                            else "U+%04X" % ord(c), linea=n) for c, n in no_caben[:3]]
                        + (["…"] if len(no_caben) > 3 else []))))
        if not afectadas:
            return marcadas
        fuera = {f["id"] for f in afectadas}
        resto = [f for f in marcadas if f["id"] not in fuera]
        botones = [("utf8", tx("devolver.en_utf8"))]
        if resto:
            botones.append(("resto", plural("devolver.solo_resto", len(resto))))
        botones.append(("cancelar", tx("comun.cancelar")))
        eleccion = tarea.elegir(
            tx("devolver.no_caben"), plural("devolver.no_caben_texto", len(afectadas),
                                            ficheros=lista_corta(lineas)),
            botones, "resto" if resto else "cancelar")
        if eleccion == "utf8":
            for fila in afectadas:
                fila["en_utf8"] = True
            return marcadas
        return resto if eleccion == "resto" else None

    def _confirmar_crear(self, tarea, marcadas):
        """Lo que no está en el origen solo se crea, con sus carpetas, si se acepta.
        Se puede devolver solo lo demás."""
        nuevas = [f for f in marcadas if f["estado"] == "crear"]
        if not nuevas:
            return marcadas
        carpetas, vistas = [], set()
        with self._cerrojo:
            for fila in nuevas:
                fila["faltan"] = carpetas_que_faltan(fila["destino"])
                for carpeta in fila["faltan"]:
                    if normalizar_ruta(carpeta) not in vistas:
                        vistas.add(normalizar_ruta(carpeta))
                        carpetas.append(carpeta)
        texto = plural("devolver.crear_texto", len(nuevas), ficheros=lista_corta(
            [tx("devolver.crear_linea", nombre=f["nombre"], ruta=f["destino"]) for f in nuevas]))
        if carpetas:
            texto += "\n\n" + plural("devolver.crear_carpetas", len(carpetas),
                                      carpetas=lista_corta(carpetas))
        resto = [f for f in marcadas if f["estado"] != "crear"]
        botones = [("crear", tx("devolver.crear_boton_carpetas" if carpetas else "devolver.crear_boton"))]
        if resto:
            botones.append(("resto", plural("devolver.solo_resto", len(resto))))
        botones.append(("cancelar", tx("comun.cancelar")))
        eleccion = tarea.elegir(tx("devolver.crear_titulo_carpetas" if carpetas
                                   else "devolver.crear_titulo"), texto, botones, "cancelar")
        if eleccion == "resto":
            return resto
        return marcadas if eleccion == "crear" else None
