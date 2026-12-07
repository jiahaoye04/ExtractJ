"""Devolver al origen y Actualizar carpeta: análisis, tabla, diferencias y aplicar."""

import itertools
import os

from extractj.aplicar import (
    actualizar_ficheros, copia_seguridad, devolver_ficheros, entrada_actualizacion,
    guardar_versiones, registrar_devolucion, separar_movidas,
)
from extractj.config import NOMBRE_CONSTANTE_DEFECTO
from extractj.diferencias import bloques_de_filas, comparar_fuentes, contar_cambios
from extractj.formulario import limpiar_ruta
from extractj.git import rama_git
from extractj.historial import tipo_historial
from extractj.registro import borrar_carpeta_guardada, firma_fichero, leer_base, leer_registro
from extractj.revision import (
    ESTADOS, ESTADOS_DEVOLVER, GRUPOS_ACTUALIZAR, GRUPOS_DEVOLVER, MARCABLES_DEVOLVER,
    analizar_carpeta, analizar_devolucion, aviso_ramas, contar_grupos, en_otra_rama,
    evaluar_devolucion, fila_en_grupo, limpiar_devoluciones, ordenar_filas, resolver_fila,
)
from extractj.rutas import directorio_programa, nombre_carpeta, normalizar_ruta
from extractj.tareas import comprobar_cancelado
from extractj.textos import plural, tx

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
        self.carpeta = ""                    # la analizada, en Actualizar
        self.tarea = None                    # el análisis en marcha

    def poner(self, filas):
        for fila in filas:
            fila.setdefault("id", next(_numeros))
        self.filas = filas
        self.por_id = {f["id"]: f for f in filas}

    def visibles(self, pestana):
        return [f for f in self.filas if fila_en_grupo(f, pestana, self.grupos)]

    def marcadas(self):
        return [f for f in self.filas
                if f["marcado"] and f["estado"] in self.marcables and f["origen"]]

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
            "via": tx("via." + fila["via"]) if fila["via"] else "",
            "texto_origen": _texto_origen(fila), "copia": fila["local"],
            "original": fila["origen"] or "",
            "rama": tx("explicacion.rama", antes=fila["rama"], ahora=fila["rama_actual"])
            if en_otra_rama(fila) else "",
        }


def _texto_origen(fila):
    if fila["origen"]:
        return fila["origen"]
    if fila.get("perdido"):
        return tx("origen.perdido", ruta=fila["perdido"])
    if fila["estado"] == "varios":
        return tx("origen.varios", n=len(fila["candidatos"]))
    return tx("origen.no_encontrado") if fila["estado"] == "no_encontrado" else ""


def _sin_comparar(fila):
    """Por qué no hay con qué comparar una fila, o ''."""
    if fila["origen"]:
        return ""
    if fila.get("perdido"):
        return tx("dif.perdido", ruta=fila["perdido"])
    if fila["estado"] == "varios":
        return tx("dif.varios", n=len(fila["candidatos"]))
    return tx("dif.no_registrado" if fila["estado"] == "no_registrado" else "dif.no_encontrado")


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


def _lista(nombres):
    """Como mucho diez, uno por línea."""
    lineas = nombres[:10] + ([tx("comun.y_mas", n=len(nombres) - 10)] if len(nombres) > 10 else [])
    return "\n".join(lineas)


class PuenteRevision:

    def _preparar_revision(self):
        self._revisiones = {
            "devolver": Revision("devolver", ESTADOS_DEVOLVER, MARCABLES_DEVOLVER, GRUPOS_DEVOLVER),
            "actualizar": Revision("actualizar", ESTADOS, {"cambiado"}, GRUPOS_ACTUALIZAR),
        }
        self._carpetas = []                  # las de Devolver
        self._carpeta_propuesta = ""         # la que se puso sola, si nadie ha tocado nada

    # ------------------------------------------------------------------ tabla
    def ver_revision(self, seccion, pestana):
        """Las filas de una pestaña, ya ordenadas, y los contadores de todas."""
        with self._cerrojo:
            r, orden = self._revisiones[seccion], self._cfg.interfaz["orden"][seccion]
            return {**r.resumen(), "filas": [r.ver_fila(f) for f in ordenar_filas(
                r.visibles(pestana), orden["columna"], orden["inverso"])]}

    def marcar(self, seccion, quien, valor):
        with self._cerrojo:
            r = self._revisiones[seccion]
            fila = r.por_id.get(quien)
            if fila and fila["estado"] in r.marcables:
                fila["marcado"] = bool(valor)
            return r.resumen()

    def marcar_visibles(self, seccion, pestana, valor):
        """Solo toca lo que se ve en la pestaña. «Marcar cambiados» solo marca los
        cambiados: los conflictos y lo que no tiene referencia, uno a uno, a propósito."""
        with self._cerrojo:
            for fila in self._revisiones[seccion].visibles(pestana):
                if not valor or fila["estado"] == "cambiado":
                    fila["marcado"] = bool(valor)
            return self.ver_revision(seccion, pestana)

    # ------------------------------------------------------------ diferencias
    def diferencias(self, tarea, seccion, quien, modo, forzar, vista):
        """Compara la copia y el original de una fila. `vista` es la clave de lo que ya
        se está viendo: si es lo mismo no se repite, y no se pierde el punto de lectura."""
        self._lanzar(tarea, lambda t: self._comparar(
            self._revisiones[seccion], quien, modo, forzar, vista))

    def _comparar(self, revision, quien, modo, forzar, vista):
        with self._cerrojo:
            fila = dict(revision.por_id.get(quien) or {})
            ignorar = self._cfg.interfaz["ignorar_espacios"]
        if not fila:
            return {}
        motivo = _sin_comparar(fila)
        if motivo:
            return {"clave": "", "mensaje": motivo}

        original, copia, base, modos = fila["origen"], fila["local"], None, None
        if fila["estado"] == "conflicto":
            with self._critica:              # nadie está cambiando el fichero de textos base
                base = leer_base(fila["carpeta"], fila["nombre"], fila.get("base"))
            modos = {"base": base is not None}
        if base is None:
            modo = "actual"
        clave = repr((original, firma_fichero(original), copia, firma_fichero(copia), modo, ignorar))
        comun = {"clave": clave, "modo": modo, "modos": modos}
        if clave == vista and not forzar:
            return {**comun, "igual": True}

        izquierda, derecha = {"actual": (original, copia), "tuyo": (base, copia),
                              "original": (base, original)}[modo]
        resultado = comparar_fuentes(izquierda, derecha, ignorar, forzar)
        if "filas" not in resultado:
            return {**comun, **resultado}
        # En Actualizar entra lo de la izquierda: esas líneas son las que se añaden,
        # aunque al comparar salgan como «solo a la izquierda».
        entra = revision.clave == "actualizar" and modo == "actual"
        bloques = bloques_de_filas(resultado["filas"])
        mas, menos = contar_cambios(resultado["filas"])[::-1 if entra else 1]
        lados = "dif_lados." + (revision.clave if modo == "actual" else modo)
        return {
            **comun, "renglones": [_ver_renglon(f) for f in resultado["filas"]],
            "bloques": bloques, "entra_izquierda": entra,
            "titulos": [tx(lados + lado) for lado in ("_izq", "_der")],
            "resumen": resultado["nota"] or plural("dif.resumen", len(bloques), mas=mas, menos=menos),
        }

    # -------------------------------------------------------- elegir original
    def elegir_original(self, tarea, seccion, quien):
        """Entre los candidatos si hay varios y, si no, con el diálogo de Windows."""
        self._lanzar(tarea, lambda t: self._elegir_original(t, self._revisiones[seccion], quien))

    def _elegir_original(self, tarea, revision, quien):
        fila = revision.por_id.get(quien)
        if not fila:
            return False
        if fila["estado"] == "no_registrado":
            tarea.avisar(tx("original.no_tiene"), tx("original.no_registrado"))
            return False
        if len(fila["candidatos"]) > 1:
            elegido = tarea.preguntar(
                "lista", titulo=tx("original.varios", nombre=fila["nombre"]),
                texto=tx("original.varios_texto"), opciones=fila["candidatos"],
                elegida=fila["origen"] or fila["candidatos"][0], boton=tx("comun.aceptar"))
        else:
            inicial = os.path.dirname(fila["origen"] or fila.get("perdido") or "")
            if not os.path.isdir(inicial):
                inicial = next(iter(self._raices()), directorio_programa())
            elegido = self._ventana.elegir_fichero(inicial)
        if not elegido:
            return False
        if normalizar_ruta(elegido) == normalizar_ruta(fila["local"]):
            tarea.avisar(tx("comun.no_se_puede"), tx("original.es_la_copia"), "error")
            return False
        nueva = {**fila, "origen": os.path.normpath(elegido)}
        nueva.pop("perdido", None)
        if revision.clave == "devolver":
            nueva["via"] = "elegido"
            evaluar_devolucion(nueva)
        else:
            resolver_fila(nueva, elegido)
            if nueva["via"] != "package" or nueva["origen"] not in nueva["candidatos"]:
                nueva["via"] = "elegido"
        nueva["rama_actual"] = rama_git(os.path.dirname(nueva["origen"]))
        with self._cerrojo:                  # de una vez: la página puede estar mirando
            fila.pop("perdido", None)
            fila.update(nueva)
        return True

    def _raices(self):
        return [r for r in self._cfg.raices_busqueda if os.path.isdir(r)]

    # --------------------------------------------------------------- analizar
    def _analizar(self, tarea, revision, trabajo, carpeta=""):
        """`trabajo(avisar, cancelar)` devuelve las filas. Un análisis abandonado no
        cambia nada: solo cuenta el último."""
        with self._cerrojo:
            if revision.tarea:
                revision.tarea.cancelar()
            revision.tarea = tarea
            revision.poner([])
        tarea.progreso(empieza=True)
        filas = trabajo(lambda texto: tarea.progreso(texto=texto), tarea.cancelada)
        with self._cerrojo:
            comprobar_cancelado(tarea.cancelada)
            revision.poner(filas)
            revision.carpeta = carpeta
            revision.tarea = None
        return len(filas)

    # --------------------------------------------------- Devolver: las carpetas
    def _ver_carpetas(self, error=""):
        carpetas = []
        for carpeta in self._carpetas:
            registro = leer_registro(carpeta) or ({}, {})
            nota = ("no_existe" if not os.path.isdir(carpeta) else "con_registro" if registro[1]
                    else "sin_huellas" if registro[0] else "sin_registro")
            carpetas.append({"ruta": carpeta, "nota": tx("nota_carpeta." + nota),
                             "mal": nota == "no_existe"})
        return {"carpetas": carpetas, "error": error}

    def _ultima_extraccion(self):
        """La carpeta de la extracción más reciente que siga en el disco, o ''."""
        for entrada in self._cfg.historial:
            destino = entrada.get("destino")
            if tipo_historial(entrada) == "extraccion" and destino and os.path.isdir(destino):
                return destino
        return ""

    def _sumar_carpeta(self, ruta):
        ruta = os.path.normpath(ruta)
        if normalizar_ruta(ruta) not in map(normalizar_ruta, self._carpetas):
            self._carpetas.append(ruta)
        self._carpeta_propuesta = ""

    def entrar_devolver(self, carpetas):
        """Al entrar. Con carpetas, se cambia lo que hubiera por ellas. Si no hay nada
        puesto, se propone la última extracción."""
        with self._cerrojo:
            if carpetas:
                self._carpetas = []
            for carpeta in carpetas:
                self._sumar_carpeta(carpeta)
            sin_tocar = not self._carpetas or (
                self._carpetas == [self._carpeta_propuesta]
                and not self._revisiones["devolver"].filas)
            if sin_tocar:
                ultima = self._ultima_extraccion()
                self._carpetas = [ultima] if ultima else []
                self._carpeta_propuesta = ultima
            return self._ver_carpetas()

    def sumar_carpeta(self, cual, ruta=""):
        """`cual`: la elegida («ruta»), la última extracción o la Constante."""
        with self._cerrojo:
            if cual == "ultima":
                ruta = self._ultima_extraccion()
                if not ruta:
                    return self._ver_carpetas(tx("devolver.sin_ultima"))
            elif cual == "constante":
                ruta = self._cfg.carpeta_constante()
                if not os.path.isdir(ruta):
                    return self._ver_carpetas(tx("devolver.sin_constante", ruta=ruta))
            self._sumar_carpeta(ruta)
            return self._ver_carpetas()

    def quitar_carpeta(self, ruta):
        """Con ella se van sus filas."""
        with self._cerrojo:
            self._carpetas = [c for c in self._carpetas if c != ruta]
            self._carpeta_propuesta = ""
            r = self._revisiones["devolver"]
            r.poner([f for f in r.filas if normalizar_ruta(f["carpeta"]) != normalizar_ruta(ruta)])
            return self._ver_carpetas()

    def analizar_devolver(self, tarea):
        """El resultado es el número de ficheros, o None si no se ha podido analizar."""
        self._lanzar(tarea, self._analizar_devolver)

    def _analizar_devolver(self, tarea):
        titulo = tx("analisis.no_se_puede")
        with self._cerrojo:
            carpetas, raices = list(self._carpetas), self._raices()
            self._carpeta_propuesta = ""
        if not carpetas:
            return tarea.avisar(titulo, tx("devolver.falta_carpeta"))
        faltan = [c for c in carpetas if not os.path.isdir(c)]
        if faltan:
            return tarea.avisar(titulo, tx("devolver.no_existen", carpetas="\n".join(faltan)), "error")
        sin_registro = [c for c in carpetas if not (leer_registro(c) or ({},))[0]]
        if sin_registro and not raices:
            tarea.avisar(tx("devolver.sin_registro"), tx(
                "devolver.sin_registro_texto", carpetas="\n".join(sin_registro)), "aviso")
        excluir = [self._cfg.almacen()] + carpetas

        def trabajo(avisar, cancelar):
            filas = []
            for carpeta in carpetas:
                avisar(tx("analisis.carpeta", carpeta=nombre_carpeta(carpeta)))
                filas += analizar_devolucion(carpeta, raices, excluir, avisar, cancelar)
            return filas
        n = self._analizar(tarea, self._revisiones["devolver"], trabajo)
        if not n:
            tarea.avisar(tx("analisis.vacio"), tx("devolver.vacias"))
        return n

    # -------------------------------------------------- Actualizar: la carpeta
    @staticmethod
    def _carpeta_a_actualizar(base, nombre):
        base, nombre = limpiar_ruta(base), limpiar_ruta(nombre)
        return os.path.normpath(os.path.join(base, nombre)) if base and nombre else ""

    def ver_actualizar(self, base, nombre):
        """Lo que se lee bajo los campos, y dónde se van a buscar los originales."""
        carpeta = self._carpeta_a_actualizar(base, nombre)
        aviso = ("actualizar.falta" if not carpeta else "actualizar.se_actualizara"
                 if os.path.isdir(carpeta) else "actualizar.no_existe")
        with self._cerrojo:
            raices = list(self._cfg.raices_busqueda)
        return {"aviso": tx(aviso), "carpeta": carpeta,
                "raices": [{"ruta": r, "existe": os.path.isdir(r)} for r in raices]}

    def partir_carpeta(self, ruta):
        """Dónde está y cómo se llama, que es como se escribe en la página."""
        return list(os.path.split(os.path.normpath(ruta)))

    def recordar_constante(self, base, nombre):
        """Si la ruta es la de destino se guarda vacía: así sigue al destino."""
        base = limpiar_ruta(base)
        with self._cerrojo:
            cfg = self._cfg
            igual = base and cfg.destino and normalizar_ruta(base) == normalizar_ruta(cfg.destino)
            cfg.constante_base = "" if igual else base
            cfg.constante_nombre = limpiar_ruta(nombre) or NOMBRE_CONSTANTE_DEFECTO
            self._guardar()
            return self._ajustes()

    def analizar_actualizar(self, tarea, base, nombre):
        """El resultado es el número de ficheros, o None si no se ha podido analizar."""
        self._lanzar(tarea, lambda t: self._analizar_actualizar(t, base, nombre))

    def _analizar_actualizar(self, tarea, base, nombre):
        titulo, carpeta = tx("analisis.no_se_puede"), self._carpeta_a_actualizar(base, nombre)
        with self._cerrojo:
            raices, almacen = list(self._cfg.raices_busqueda), self._cfg.almacen()
        if not raices:
            return tarea.avisar(titulo, tx("actualizar.sin_raices"), "error")
        faltan = [r for r in raices if not os.path.isdir(r)]
        if faltan:
            return tarea.avisar(titulo, tx("actualizar.raices_no_existen",
                                           carpetas="\n".join(faltan)), "error")
        if not os.path.isdir(carpeta):
            return tarea.avisar(titulo, tx("actualizar.carpeta_no_existe",
                                           ruta=carpeta or tx("comun.sin_ruta")), "error")
        self.recordar_constante(base, nombre)
        n = self._analizar(tarea, self._revisiones["actualizar"], lambda avisar, cancelar:
                           analizar_carpeta(carpeta, raices, [almacen], avisar, cancelar), carpeta)
        if not n:
            tarea.avisar(tx("analisis.vacio"), tx("actualizar.vacia"))
        return n

    # ------------------------------------------------------ aplicar: actualizar
    def aplicar(self, tarea, seccion):
        """Devuelve o actualiza lo marcado. El resultado lleva `grupos` si cambian."""
        self._lanzar(tarea, getattr(self, "_aplicar_" + seccion))

    def _aplicar_actualizar(self, tarea):
        r, cfg = self._revisiones["actualizar"], self._cfg
        carpeta, marcadas = r.carpeta, r.marcadas()
        if not os.path.isdir(carpeta):
            return tarea.avisar(tx("comun.no_se_puede"), tx("actualizar.ya_no_existe", ruta=carpeta),
                                "error")
        self._parar_revision()
        guardar, guardado = bool(marcadas and cfg.max_guardados), None
        if guardar:
            tarea.progreso(texto=tx("actualizar.guardando"))
            with self._sin_interrumpir():
                guardado, error = guardar_versiones(carpeta, marcadas, cfg.almacen())
            if error and not tarea.confirmar(
                    tx("actualizar.sin_copia"), tx("actualizar.sin_copia_texto", error=error),
                    tx("actualizar.sin_copia_boton"), por_defecto=False):
                return None
        with self._sin_interrumpir():
            n, fallidos, error_registro = actualizar_ficheros(
                carpeta, r.filas, marcadas, lambda i, nombre: tarea.avanzar(
                    i, len(marcadas), tx("extraer.copiando", nombre=nombre)))
            entrada = entrada_actualizacion(carpeta)
            with self._cerrojo:
                cfg.anadir_reciente(entrada, tipo="actualizacion")
                if guardado:
                    cfg.asignar_guardado(entrada, guardado, tipo="actualizacion")
                cfg.anadir_historial_actualizacion(carpeta, n)
                self._guardar()

        partes = [tx("actualizar.hecho_en", carpeta=carpeta)]
        if not marcadas:
            partes = [tx("actualizar.solo_registro", carpeta=carpeta)]
        elif guardado:
            partes.append(tx("actualizar.viejas_en", carpeta=guardado["carpeta"]))
        elif not guardar:
            partes.append(tx("actualizar.viejas_no"))
        if fallidos:
            partes.append(tx("actualizar.fallidos", ficheros=_lista(fallidos)))
        if error_registro:
            partes.append(tx("actualizar.error_registro", error=error_registro))
        tarea.progreso(hecho=True)
        tarea.avisar(plural("actualizar.hecho", n) if marcadas else tx("actualizar.registrado"),
                     "\n\n".join(partes), "aviso" if fallidos or error_registro else "hecho")
        return {"grupos": self._grupos()}

    # -------------------------------------------------------- aplicar: devolver
    def _aplicar_devolver(self, tarea):
        r, cfg = self._revisiones["devolver"], self._cfg
        marcadas = r.marcadas()
        if not marcadas or not self._confirmar_devolver(tarea, marcadas):
            return None
        self._parar_revision()
        with self._sin_interrumpir():
            # Si algo se ha movido desde el análisis, ese fichero se salta. Y sin copia
            # de seguridad no se toca nada: poder deshacer es parte de la función.
            validas, movidas = separar_movidas(marcadas)
            copia, error = copia_seguridad(validas, cfg.almacen()) if validas else (None, "")
            if copia:
                devueltas, fallidos = devolver_ficheros(copia, lambda i, nombre: tarea.avanzar(
                    i, len(validas), tx("extraer.copiando", nombre=nombre)))
                errores_registro = registrar_devolucion(r.filas, devueltas)
                tocadas = [f for f in validas if f["aplicado"]]
                with self._cerrojo:
                    if tocadas:
                        cfg.anadir_historial_devolucion(
                            sorted({f["carpeta"] for f in tocadas}, key=str.lower),
                            [(f["origen"], f["nombre"]) for f in tocadas], copia["carpeta"])
                    for fila in devueltas:
                        fila.update(estado="devuelto", marcado=False, h_origen=fila["h_local"],
                                    base=fila["h_local"])
                    self._guardar()
                if not tocadas:
                    borrar_carpeta_guardada(copia["carpeta"])
                limpiar_devoluciones(cfg.almacen(), cfg.devoluciones_dias, cfg.devoluciones_max)
        if not validas:
            return tarea.avisar(tx("devolver.nada"), tx("devolver.movidos_todos"), "aviso")
        if not copia:
            return tarea.avisar(tx("devolver.nada"), tx("devolver.sin_copia", error=error), "error")

        partes = []
        if tocadas:
            partes.append(tx("devolver.copia_en", carpeta=copia["carpeta"]))
            partes.append(tx("devolver.se_puede_deshacer", n=cfg.devoluciones_max,
                             dias=plural("dias", cfg.devoluciones_dias)))
        if movidas:
            partes.append(tx("devolver.movidos", ficheros=_lista([f["nombre"] for f in movidas])))
        if fallidos:
            partes.append(tx("devolver.fallidos", ficheros=_lista(fallidos)))
        if errores_registro:
            partes.append(tx("devolver.error_registro", carpetas="\n".join(errores_registro)))
        tarea.progreso(hecho=True)
        tarea.avisar(plural("devolver.hecho", len(devueltas)), "\n\n".join(partes),
                     "aviso" if movidas or fallidos or errores_registro else "hecho")
        return {"grupos": self._grupos()}

    def _confirmar_devolver(self, tarea, marcadas):
        # La rama se vuelve a mirar ahora: puede haber cambiado desde el análisis
        cache = {}
        with self._cerrojo:
            for fila in marcadas:
                fila["rama_actual"] = rama_git(os.path.dirname(fila["origen"]), cache)
        ajenas = [f for f in marcadas if en_otra_rama(f)]
        if ajenas:
            lista = _lista([tx("devolver.otra_rama_linea", nombre=f["nombre"], antes=f["rama"],
                               ahora=f["rama_actual"]) for f in ajenas])
            if not tarea.confirmar(
                    tx("devolver.otra_rama"), plural("devolver.otra_rama_texto", len(ajenas),
                                                     ficheros=lista),
                    tx("devolver.igualmente"), por_defecto=False):
                return False
        arriesgadas = ["· " + f["nombre"] for f in marcadas if f["estado"] != "cambiado"]
        return not arriesgadas or tarea.confirmar(
            tx("devolver.arriesgado"), plural("devolver.arriesgado_texto", len(arriesgadas),
                                              ficheros=_lista(arriesgadas)),
            tx("devolver.sobrescribir"))
