"""Extraer: formulario, favoritos, recientes y la extracción."""

import hashlib
import os
from datetime import datetime

from extractj import winapi
from extractj.extraccion import (
    buscar_ficheros, carpeta_libre, error_almacen, error_destino, extraer_en_limpio,
    extraer_sin_vaciar,
    planificar_encima, resumen_extraccion,
)
from extractj.filtros import filtros_activos, formatear_numero, leer_filtros, normalizar_filtros
from extractj.formulario import (
    cargar_grupo, carpeta_escrita, falta_destino, filtro_global, limpiar_ruta, linea_vacia,
    recoger_lineas, resumen_linea,
)
from extractj.grupos import (
    AQUI, clave_reciente, detalle_grupo, info_grupo, modo_destino, resumen_rutas, titulo_grupo,
)
from extractj.historial import tipo_historial
from extractj.nombres import (
    error_nombre_carpeta, nombre_carpeta_destino, normalizar_extension, parsear_extensiones,
    sustituir_global,
)
from extractj.registro import (
    REGISTRO_ORIGENES, es_preexistente, firma_carpeta, firma_fichero,
)
from extractj.revision import (
    cambios_sin_devolver, limpiar_devoluciones, originales_cambiados, subcarpetas_con_algo,
)
from extractj.rutas import acortar, formatear_tamano, nombre_carpeta, normalizar_ruta
from extractj.tareas import comprobar_cancelado
from extractj.textos import enumerar, plural, tx
from extractj.workspaces import Traslado


def identificador(grupo):
    """Con lo que la página nombra un favorito o un reciente: su tipo y sus carpetas."""
    tipo, rutas = clave_reciente(grupo)
    return hashlib.sha1("\n".join([tipo, *sorted(rutas)]).encode("utf-8")).hexdigest()[:16]


def buscar_grupo(grupos, quien):
    return next((g for g in grupos if identificador(g) == quien), None)


class PuenteExtraer:

    def _preparar_extraer(self):
        self._formulario = {
            "extension": self._cfg.extension, "filtro_modo": self._cfg.filtro_modo,
            "incluir": "", "excluir": "", "modo_destino": self._cfg.modo_destino,
            "destino": self._cfg.destino_aqui if self._cfg.modo_destino == AQUI
            else self._cfg.destino,
            "nombre_carpeta": "",            # no se recuerda de una vez para otra
            "lineas": [linea_vacia()],
        }
        self._global_aplicada = []           # lo que la global puso la última vez
        self._propiedad_vista = (None, False)
        self._cambios = {}                   # {carpeta: (firma, ficheros sin devolver)}
        self._de_fondo = {}                  # {qué se revisa: su tarea}, lo que lee sin molestar
        self._originales_vistos = {}         # {original: (firma, huella)}, para la Constante
        self._aviso_constante = []           # los cambios que se están enseñando
        self._extrayendo = None              # la tarea, mientras copia

    # -------------------------------------------------------------- formulario
    def _apuntar_formulario(self):
        """Lo que se recuerda del formulario al extraer y al cerrar."""
        formulario, cfg = self._formulario, self._cfg
        cfg.extension = normalizar_extension(formulario["extension"])
        destino = limpiar_ruta(formulario["destino"])
        if destino:
            # La Constante cuelga del destino de «Crear carpeta dentro»: usar una carpeta
            # suelta no la mueve
            cfg.modo_destino = modo_destino(formulario)
            setattr(cfg, "destino_aqui" if cfg.modo_destino == AQUI else "destino",
                    os.path.normpath(destino))
        cfg.filtro_modo = filtro_global(formulario)[1]

    def revisar_formulario(self, formulario):
        """Lo que se ve según se escribe: resumen de cada línea, estrella, nombre
        automático y qué pasará con la carpeta de destino."""
        with self._cerrojo:
            self._formulario = formulario
            self._apuntar_formulario()       # la Constante sale del destino escrito
            grupo = self._grupo_escrito(formulario)
            rutas = grupo["rutas"]
            origenes = [r["ruta"] for r in rutas]
            return {
                "lineas": [{**resumen_linea(l), "nota": nota} for l, nota in zip(
                    formulario["lineas"], self._notas_de_lineas(formulario))],
                "favorito": bool(self._cfg.favorito_exacto(grupo)),
                "automatico": tx("extraer.automatico_es", nombre=nombre_carpeta_destino(
                    rutas, "", self._ws.sufijo(origenes))) if rutas else tx("extraer.automatico"),
                "destino": self._ver_destino(formulario, rutas),
                "detectar": self._sin_ensenar or self._ws.desconocidas(origenes),
            }

    def _ver_destino(self, formulario, rutas):
        """La ruta final y qué va a pasar con ella, o por qué no vale. `error` es del
        nombre de carpeta; `mal`, de la de Destino."""
        carpeta, error = self._carpeta_final(formulario, rutas)
        if error:
            return {"error": error}
        if modo_destino(formulario) != AQUI and not rutas:
            return {}                        # el nombre automático aún no se sabe
        falta, error = falta_destino(formulario)
        if error:
            return {"mal": " ".join(error.split())}
        if falta:
            aviso = "extraer.se_creara_todo"
        elif not os.path.isdir(carpeta):
            aviso = "extraer.se_creara"
        elif self._copias_de_otro(carpeta, rutas):
            aviso = "extraer.de_otro_workspace"
        else:
            aviso = "extraer.encima" if self._se_extrae_encima(carpeta) else "extraer.se_vaciara"
        return {"aviso": tx(aviso), "carpeta": carpeta}

    def _se_extrae_encima(self, carpeta):
        """es_preexistente con memoria: se pregunta con cada tecla y el registro de
        una carpeta grande pesa."""
        clave = (normalizar_ruta(carpeta), firma_fichero(os.path.join(carpeta, REGISTRO_ORIGENES)))
        if self._propiedad_vista[0] != clave:
            self._propiedad_vista = (clave, es_preexistente(carpeta))
        return self._propiedad_vista[1]

    def _copias_de_otro(self, carpeta, rutas):
        """Las raíces de otro workspace del mismo proyecto con copias en esa carpeta."""
        return self._ws.ajenas(self._raices_de_copias(carpeta), [r["ruta"] for r in rutas])

    def aplicar_global(self, extension, escritas):
        """Escribe la extensión global en todas las líneas. En cada una se quita lo
        que puso la anterior y se añade lo nuevo; lo suyo se respeta."""
        nuevas, _ = parsear_extensiones(extension)
        with self._cerrojo:
            viejas, self._global_aplicada = self._global_aplicada, nuevas
        return [sustituir_global(texto, viejas, nuevas) for texto in escritas]

    def filtros_para_editar(self, filtros):
        limpios = normalizar_filtros(filtros)
        return {**limpios, "min_kb": formatear_numero(limpios["min_kb"]),
                "max_kb": formatear_numero(limpios["max_kb"]),
                "azar_valor": str(limpios["azar_valor"] or "")}

    def leer_filtros(self, escrito):
        filtros, error = leer_filtros(escrito)
        return {"error": error} if error else {"filtros": filtros}

    # ------------------------------------------------------ favoritos y recientes
    def _grupos(self):
        """Favoritos y recientes, como los pinta la página."""
        with self._cerrojo:
            favoritos = [{
                "id": identificador(g), "nombre": g.get("nombre") or titulo_grupo(g["rutas"]),
                **self._leer_grupo(self._resuelto(g)),
            } for g in self._cfg.favoritos]
            recientes, vistas = [], set()
            for grupo in self._cfg.recientes:
                ficha = self._ficha_reciente(grupo)
                # Si varios recientes comparten carpeta, la marca de cambios la lleva
                # el primero: es el que dejó lo que hay ahora en ella.
                carpeta = self._carpeta_de_reciente(grupo)
                if carpeta and normalizar_ruta(carpeta) not in vistas:
                    vistas.add(normalizar_ruta(carpeta))
                    ficha["carpeta"] = carpeta
                    ficha["marca"] = self._marca(carpeta)
                recientes.append(ficha)
            return {"favoritos": favoritos, "recientes": recientes}

    def _leer_grupo(self, grupo):
        workspace = self._ws.sufijo([r["ruta"] for r in grupo["rutas"]])
        return {"info": info_grupo(grupo, workspace), "detalle": detalle_grupo(grupo, workspace)}

    def _ficha_reciente(self, grupo):
        rutas, guardado = grupo["rutas"], grupo.get("guardado")
        ficha = {"id": identificador(grupo), "tipo": grupo.get("tipo") or "extraccion"}
        if ficha["tipo"] == "actualizacion":
            carpeta = rutas[0]["ruta"]
            ficha.update(titulo=tx("extraer.actualizacion_de", carpeta=nombre_carpeta(carpeta)),
                         info=carpeta, detalle=tx("extraer.actualizacion_ayuda", carpeta=carpeta),
                         actualizar=carpeta)
        else:
            ficha.update(titulo=titulo_grupo(rutas), **self._leer_grupo(grupo),
                         favorito=bool(self._cfg.favorito_exacto(grupo)))
            workspaces = self._ws.nombres_de([r["ruta"] for r in rutas])
            if workspaces:
                ficha["info"] = enumerar(workspaces) + "  ·  " + ficha["info"]
                ficha["detalle"] += "\n" + tx("grupo.workspace", workspace=enumerar(workspaces))
        if guardado:
            ficha["guardado"] = tx("extraer.ver_viejas" if ficha["tipo"] == "actualizacion"
                                   else "extraer.ver_ficheros", n=guardado.get("total", 0))
            if guardado.get("fecha"):
                ficha["info"] += "  ·  " + tx("extraer.guardado", fecha=guardado["fecha"])
        return ficha

    def _carpeta_de_reciente(self, grupo):
        """La carpeta de copias de un reciente, o ''. Los de antes de la 3.0 no la
        llevan apuntada: se busca en el historial."""
        if grupo.get("tipo") == "actualizacion":
            return grupo["rutas"][0]["ruta"]
        if grupo.get("destino"):
            return grupo["destino"]
        buscadas = {normalizar_ruta(r["ruta"]) for r in grupo["rutas"]}
        for entrada in self._cfg.historial:
            if tipo_historial(entrada) == "extraccion" and buscadas == {
                    normalizar_ruta(str(o)) for o in entrada.get("origenes") or []}:
                return entrada.get("destino", "")
        return ""

    def cargar_grupo(self, cual, quien, formulario):
        """El formulario con un favorito o reciente cargado, con sus carpetas en el
        workspace activo. None si ya no está."""
        self._asegurar_workspaces()
        with self._cerrojo:
            grupo = buscar_grupo(getattr(self._cfg, "recientes" if cual == "recientes" else "favoritos"),
                            quien)
            return grupo and {
                **cargar_grupo(formulario, self._resuelto(grupo), self._cfg.sustituir_al_cargar,
                               self._cfg.destino),
                "favorito": quien if cual == "favoritos" else ""}

    def _favorito_cargado(self, formulario):
        """El último que se ha cargado, si sigue ahí, o None. Decide entre dos favoritos con
        las mismas carpetas, uno por workspace: al cargarlos, sus rutas ya no los distinguen."""
        return buscar_grupo(self._cfg.favoritos, formulario.get("favorito"))

    def alternar_favorito(self, tarea, formulario):
        def trabajo(t):
            self._detectar(self._rutas_del_formulario(formulario))
            return self._alternar_favorito(t, self._grupo_escrito(formulario),
                                           self._favorito_cargado(formulario))
        self._lanzar(tarea, trabajo)

    def alternar_favorito_reciente(self, tarea, quien):
        def trabajo(t):
            with self._cerrojo:
                grupo = buscar_grupo(self._cfg.recientes, quien)
            if not grupo:
                return self._grupos()
            return self._alternar_favorito(t, grupo)
        self._lanzar(tarea, trabajo)

    def _alternar_favorito(self, tarea, grupo, cargado=None):
        rutas, exacto = grupo["rutas"], self._cfg.favorito_exacto(grupo, cargado)
        if exacto:
            with self._cerrojo:
                self._cfg.quitar_favorito(exacto)
            self._guardar()
            return self._grupos()
        if not rutas:
            error = tx("favorito.sin_carpetas")
        else:
            error = "" if modo_destino(grupo) == AQUI else error_nombre_carpeta(
                nombre_carpeta_destino(rutas, grupo["nombre_carpeta"],
                                       self._ws.sufijo([r["ruta"] for r in rutas])))
            error = error or next((tx("favorito.no_existe", ruta=r["ruta"]) for r in rutas
                                   if not os.path.isdir(r["ruta"])), "")
        if error:
            tarea.avisar(tx("favorito.no_guardado"), error, "error")
            return self._grupos()

        # Si esas mismas carpetas ya son un favorito, el viejo se cambia entero por el
        # actual. Su nombre se ofrece de entrada, pero se puede cambiar.
        existente = self._cfg.buscar_favorito(rutas, cargado)
        inicial = (existente or {}).get("nombre") or titulo_grupo(rutas)
        nombre = tarea.preguntar(
            "texto", titulo=tx("favorito.titulo"), etiqueta=tx("favorito.nombre"), valor=inicial,
            texto=tx("favorito.sustituir", nombre=inicial) if existente else "", boton=tx("favorito.guardar"))
        if nombre is not None:
            with self._cerrojo:
                self._cfg.guardar_favorito(grupo, nombre.strip() or inicial, cargado)
            self._guardar()
        return self._grupos()

    def renombrar_favorito(self, tarea, quien):
        def trabajo(t):
            grupo = buscar_grupo(self._cfg.favoritos, quien)
            nombre = grupo and t.preguntar(
                "texto", titulo=tx("favorito.renombrar"), etiqueta=tx("favorito.renombrar_texto"),
                valor=grupo.get("nombre") or titulo_grupo(grupo["rutas"]), texto="",
                boton=tx("favorito.guardar"))
            if nombre is not None:
                with self._cerrojo:
                    grupo["nombre"] = nombre.strip() or resumen_rutas(grupo["rutas"])
                self._guardar()
            return self._grupos()
        self._lanzar(tarea, trabajo)

    def quitar_favorito(self, quien):
        with self._cerrojo:
            grupo = buscar_grupo(self._cfg.favoritos, quien)
            if grupo:
                self._cfg.quitar_favorito(grupo)
                self._guardar()
            return self._grupos()

    # ------------------------------------------- cambios sin devolver en Recientes
    def _marca(self, carpeta):
        """Lo que se lee en la marca de un reciente, o None si no hay cambios."""
        n = self._cambios.get(normalizar_ruta(carpeta), (None, 0))[1]
        return {"n": n, "ayuda": plural("extraer.marca", n, carpeta=nombre_carpeta(carpeta))} \
            if n else None

    def revisar_recientes(self, tarea, carpetas):
        """Cuenta en segundo plano los ficheros cambiados de cada carpeta. Si la firma
        de la carpeta no ha cambiado, vale lo que ya se sabía."""
        def trabajo(t):
            for carpeta in carpetas:
                clave, firma = normalizar_ruta(carpeta), firma_carpeta(carpeta)
                if firma is None or self._cambios.get(clave, (None, 0))[0] != firma:
                    try:
                        cuantos = cambios_sin_devolver(
                            carpeta, t.cancelada, self._cfg.respetar_formato,
                            no_elegidas=False)[0] if firma else 0
                    except (OSError, ValueError):    # una carpeta rara se queda sin marca
                        cuantos = 0
                    self._cambios[clave] = (firma, cuantos)
                t.progreso(carpeta=carpeta, marca=self._marca(carpeta))
        self._revisar_de_fondo("recientes", tarea, trabajo)

    def _revisar_de_fondo(self, cual, tarea, trabajo):
        """Lanza una revisión en lugar de la anterior de su clase. Mientras se escribe en
        las carpetas no se mira nada, y acaba en None."""
        self._parar_revision(cual)
        with self._cerrojo:
            self._lanzar(tarea, (lambda _t: None) if self._en_critica else trabajo)
            self._de_fondo[cual] = self._tareas[tarea]

    def _parar_revision(self, *cuales):
        """Corta esas revisiones, o todas, y espera a que suelten los ficheros: en Windows
        no se puede borrar ni renombrar encima de uno que está abierto."""
        with self._cerrojo:
            tareas = [self._de_fondo.pop(c) for c in cuales or list(self._de_fondo)
                      if c in self._de_fondo]
        for tarea in tareas:
            tarea.cancelar()
        for tarea in tareas:
            tarea.hilo.join(2)

    # ------------------------------------------------- la Constante, desactualizada
    def revisar_constante(self, tarea):
        """Mira en segundo plano si han cambiado los originales de la Constante, los del
        workspace activo. Acaba en {"aviso"}: {"texto", "carpeta"}, o None si no hay nada que
        decir o ya se cerró el aviso de esos mismos cambios."""
        self._revisar_de_fondo("constante", tarea, self._revisar_constante)

    def _revisar_constante(self, tarea):
        self._asegurar_workspaces()
        with self._cerrojo:
            carpeta = self._cfg.carpeta_constante()
        cambiados = originales_cambiados(
            carpeta, Traslado(self._ws, al_activo=True), self._originales_vistos, tarea.cancelada)
        cambios = [hashlib.sha1("\n".join([normalizar_ruta(original), base, huella]).encode(
            "utf-8", "surrogatepass")).hexdigest()[:12] for original, base, huella in cambiados]
        with self._cerrojo:
            comprobar_cancelado(tarea.cancelada)
            self._aviso_constante = cambios
            if set(cambios) <= set(self._cfg.constante_vistos):
                return {"aviso": None}
            donde = enumerar(self._ws.nombres_de(dict.fromkeys(o for o, _, _ in cambiados)))
        datos = {"carpeta": nombre_carpeta(carpeta), "workspace": donde}
        return {"aviso": {"carpeta": carpeta, "texto": plural(
            "constante.cambiados_en" if donde else "constante.cambiados", len(cambios), **datos)}}

    def cerrar_aviso_constante(self):
        """No vuelve a salir hasta que cambie algo más, tampoco al volver a abrir."""
        with self._cerrojo:
            self._cfg.ver_constante(self._aviso_constante)
            self._guardar()

    # ---------------------------------------------------------------- extraer
    def extraer(self, tarea, formulario):
        """Todo el camino, preguntando lo que haga falta. El resultado lleva el texto
        de `estado`; `devolver`, si se ha elegido devolver antes los cambios; y
        `campo`, si hay que corregir uno."""
        self._lanzar(tarea, lambda t: self._extraer(t, formulario))

    def _extraer(self, tarea, formulario):
        with self._cerrojo:
            self._formulario = formulario
        rutas, error = recoger_lineas(formulario)
        falta, error_base = falta_destino(formulario)
        if error or error_base:
            return self._no_se_puede(tarea, error or error_base)
        self._detectar([r["ruta"] for r in rutas])
        rutas = self._ws.anotar(rutas)
        destino, error = self._carpeta_final(formulario, rutas)
        if error:
            return self._no_se_puede(tarea, error, campo="nombre")

        aqui, almacen = modo_destino(formulario) == AQUI, self._cfg.almacen()
        guardar = bool(self._cfg.max_guardados)
        error = error_destino(destino, rutas, almacen) or (
            error_almacen(almacen, rutas) if guardar else "")
        if error:
            return self._no_se_puede(tarea, error)

        tarea.progreso(texto=tx("extraer.buscando"))
        incluir, modo, excluir = filtro_global(formulario)
        ficheros, muestras = buscar_ficheros(rutas, incluir, modo, excluir, tarea.cancelada)
        if not ficheros:
            texto = tx("extraer.nada_en", carpetas="\n".join("· " + r["ruta"] for r in rutas))
            if incluir or excluir or any(filtros_activos(r["filtros"]) for r in rutas):
                texto += "\n\n" + tx("extraer.nada_filtros")
            tarea.avisar(tx("extraer.nada"), texto, "aviso")
            return {"estado": tx("extraer.listo")}

        if falta and not tarea.confirmar(tx("extraer.crear_destino"), tx(
                "extraer.crear_destino_texto", destino=destino), tx("extraer.crear_destino_boton")):
            return {"estado": tx("extraer.cancelado")}

        destino, salida = self._no_mezclar(tarea, destino, rutas, almacen)
        if salida:
            return salida

        # Tres casos: la carpeta no existe, la creó ExtractJ (se vacía) o ya existía
        # (se copia encima, sin borrar nada).
        plan, existe = None, os.path.isdir(destino)
        if existe:
            if es_preexistente(destino):
                plan, salida = self._preparar_encima(tarea, ficheros, destino, rutas, almacen)
            else:
                salida = self._confirmar_vaciar(tarea, destino)
            if salida:
                return salida

        with self._cerrojo:
            self._apuntar_formulario()
        self._guardar()
        self._parar_revision()
        total = len(plan or ficheros)

        def avisar(n, nombre):
            tarea.avanzar(n, total, tx("extraer.copiando", nombre=acortar(nombre, 60)) if nombre
                          else tx("extraer.guardando_sustituidos"))

        def decir(texto):
            tarea.progreso(texto=texto)

        fallo = ""
        with self._sin_interrumpir():
            self._extrayendo = tarea
            try:
                avisar(0, "" if plan and any(i["accion"] == "sustituir" for i in plan)
                       else os.path.basename(ficheros[0]))
                if plan is None:
                    resultado = extraer_en_limpio(
                        ficheros, destino, rutas, almacen if guardar else None, existe,
                        tarea.cancelada, avisar, decir, del_usuario=aqui and not existe)
                else:
                    resultado = extraer_sin_vaciar(
                        plan, destino, rutas, almacen, guardar, tarea.cancelada, avisar, decir,
                        self._ws.borradas())
                if not resultado["cancelado"]:
                    self._apuntar_extraccion(resultado, rutas, formulario)
            except OSError as error:
                fallo = tx("extraer.error_preparar", error=error) if plan is None else str(error)
            finally:
                self._extrayendo = None
        if self._al_quedar_libre:            # se pidió salir: ya no hay a quién contarlo
            return {"estado": ""}

        if fallo:
            tarea.avisar(tx("extraer.fallo"), fallo, "error")
            return {"estado": tx("extraer.error")}
        n = resultado["copiados"]
        if resultado["cancelado"]:
            tarea.avisar(tx("extraer.cancelada"), tx(
                "extraer.cancelada_texto", n=n, total=resultado["total"],
                detalle=resultado["cancelado"]))
            return {"estado": tx("extraer.cancelada_estado", n=n, total=resultado["total"])}

        tarea.progreso(n=total, total=total, texto=plural("extraer.hecho", n),
                       grupos=self._grupos())
        texto, con_avisos = resumen_extraccion(resultado, rutas, muestras)
        tarea.avisar(plural("resumen.titulo", n), texto, "aviso" if con_avisos else "hecho")
        estado = plural("extraer.hecho", n)
        # Se abre después del aviso, para que el explorador no tape el diálogo
        if self._cfg.abrir_al_terminar and n and not winapi.abrir_carpeta(destino):
            estado += " " + tx("extraer.no_abierta")
        return {"estado": estado, "grupos": self._grupos()}

    @staticmethod
    def _no_se_puede(tarea, error, **extra):
        tarea.avisar(tx("extraer.no_se_puede"), error, "error")
        return {"estado": tx("extraer.revisa"), **extra}

    def _no_mezclar(self, tarea, destino, rutas, almacen):
        """(destino, None), o (None, resultado) si no se sigue. Si ahí hay copias de otro
        workspace, vaciar la carpeta las perdería y copiar encima las mezclaría: se propone
        otra al lado."""
        self._detectar(self._raices_de_copias(destino))
        ajenas = self._copias_de_otro(destino, rutas)
        if not ajenas:
            return destino, None
        otra = carpeta_libre(
            "%s-%s" % (destino, self._ws.sufijo_propio([r["ruta"] for r in rutas])),
            lambda carpeta: not self._copias_de_otro(carpeta, rutas))
        opciones = [("esta", tx("workspace.usar_esta")), ("cancelar", tx("comun.cancelar"))]
        if not error_destino(otra, rutas, almacen):
            opciones.insert(0, ("otra", tx("workspace.usar_otra", nombre=nombre_carpeta(otra))))
        eleccion = tarea.elegir(
            tx("workspace.mezcla"), tx(
                "workspace.mezcla_texto", destino=destino,
                workspaces=enumerar([self._ws.nombre_de_raiz(r) for r in ajenas])),
            opciones, "otra" if len(opciones) == 3 else "cancelar")
        if eleccion in ("otra", "esta"):
            return otra if eleccion == "otra" else destino, None
        return None, {"estado": tx("extraer.cancelado")}

    def _preparar_encima(self, tarea, ficheros, destino, rutas, almacen):
        """(plan, None) con todas las colisiones decididas, o (None, resultado) si no
        se sigue. Se decide todo antes de copiar el primer fichero."""
        cancelado = {"estado": tx("extraer.cancelado")}
        tarea.progreso(texto=tx("extraer.comparando"))
        cambiados, _ = cambios_sin_devolver(destino, tarea.cancelada, self._cfg.respetar_formato)
        if cambiados:
            eleccion = tarea.elegir(
                tx("extraer.sin_devolver"),
                tx("extraer.encima_cambios", destino=destino,
                   cambiados=plural("extraer.pieza_cambiados", cambiados)),
                [("devolver", tx("extraer.devolver_primero")),
                 ("extraer", tx("extraer.extraer_igualmente")),
                 ("cancelar", tx("comun.cancelar"))])
            if eleccion == "devolver":
                return None, {**cancelado, "devolver": [destino]}
            if eleccion != "extraer":
                return None, cancelado
        try:
            plan = planificar_encima(ficheros, destino)
        except OSError as error:
            return None, self._no_se_puede(tarea, tx("extraer.error_leer_destino", error=error))

        colisiones = [i for i in plan if i["accion"] == "colision"]
        if colisiones:
            decisiones = tarea.preguntar("colisiones", colisiones=[
                _ver_colision(i, destino) for i in colisiones])
            if decisiones is None or len(decisiones) != len(colisiones):
                return None, cancelado
            for item, decision in zip(colisiones, decisiones):
                item["accion"] = "sustituir" if decision == "sustituir" else "mantener"
        if any(i["accion"] == "sustituir" for i in plan):
            error = error_almacen(almacen, rutas)
            if error:
                return None, self._no_se_puede(tarea, error)
        return plan, None

    def _confirmar_vaciar(self, tarea, destino):
        """La carpeta se borra entera antes de copiar. Si tiene cambios sin devolver,
        se ofrece devolverlos primero. None si se sigue adelante."""
        cancelado = {"estado": tx("extraer.cancelado")}
        tarea.progreso(texto=tx("extraer.revisando"))
        cambiados, nuevos = cambios_sin_devolver(
            destino, tarea.cancelada, self._cfg.respetar_formato)
        subcarpetas = len(subcarpetas_con_algo(destino))
        if not cambiados and not nuevos and not subcarpetas:
            seguir = tarea.confirmar(tx("extraer.vaciar"), tx("extraer.vaciar_texto", destino=destino),
                                     tx("extraer.vaciar_boton"))
            return None if seguir else cancelado

        piezas = []
        if cambiados:
            piezas.append(plural("extraer.pieza_cambiados", cambiados))
        if nuevos:
            piezas.append(plural("extraer.pieza_nuevos", nuevos))
        if subcarpetas:
            piezas.append(plural("extraer.pieza_subcarpetas", subcarpetas))
        opciones = [("extraer", tx("extraer.extraer_igualmente")), ("cancelar", tx("comun.cancelar"))]
        if cambiados:
            opciones.insert(0, ("devolver", tx("extraer.devolver_primero")))
        eleccion = tarea.elegir(
            tx("extraer.sin_devolver"),
            tx("extraer.vaciar_cambios", destino=destino, piezas=enumerar(piezas)),
            opciones, "devolver" if cambiados else "cancelar")
        if eleccion == "devolver":
            return {**cancelado, "devolver": [destino]}
        return None if eleccion == "extraer" else cancelado

    def _apuntar_extraccion(self, resultado, rutas, formulario):
        """Recientes se apunta al TERMINAR: una extracción cancelada no cuenta."""
        copia = (resultado["encima"] or {}).get("copia", "")
        with self._cerrojo:
            cfg = self._cfg
            cfg.anadir_reciente(rutas, carpeta=carpeta_escrita(formulario),
                                destino=resultado["destino"], modo=modo_destino(formulario))
            cfg.anadir_historial(resultado["copiados"], rutas, resultado["destino"], copia,
                                 resultado["ramas"])
            if resultado["guardado"]:
                cfg.asignar_guardado(rutas, resultado["guardado"])
            self._guardar()
            retencion = cfg.almacen(), cfg.devoluciones_dias, cfg.devoluciones_max
        if copia:
            limpiar_devoluciones(*retencion)


def _ver_colision(item, destino):
    """Los dos ficheros de una colisión, con su fecha y su tamaño."""
    lados, fechas = {}, {}
    for lado, ruta in (("existente", os.path.join(destino, item["nombre"])),
                       ("nuevo", item["origen"])):
        try:
            datos = os.stat(ruta)
            fechas[lado] = int(datos.st_mtime)
            fecha = datetime.fromtimestamp(datos.st_mtime).strftime("%d/%m/%Y %H:%M:%S")
            lados[lado] = {"carpeta": os.path.dirname(ruta), "fecha": fecha,
                           "tamano": formatear_tamano(datos.st_size)}
        except (OSError, ValueError, OverflowError):
            lados[lado] = {"carpeta": os.path.dirname(ruta), "fecha": "", "tamano": ""}
    if len(fechas) == 2 and fechas["existente"] != fechas["nuevo"]:
        lados[max(fechas, key=fechas.get)]["reciente"] = True
    return {"nombre": item["nombre"], **lados}
