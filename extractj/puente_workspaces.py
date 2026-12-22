"""Workspaces: detectarlos, el selector del menú y lo que se cambia en Ajustes."""

import os
import threading

from extractj.formulario import carpeta_final, grupo_escrito, limpiar_ruta
from extractj.git import hay_workspace, rama_git, repositorio
from extractj.nombres import limpiar_nombre
from extractj.registro import (
    REGISTRO_ORIGENES, firma_fichero, leer_registro_completo, raices_de_registro,
)
from extractj.rutas import nombre_carpeta, normalizar_ruta
from extractj.textos import tx
from extractj.workspaces import Workspaces


class PuenteWorkspaces:

    def _preparar_workspaces(self):
        self._ws = Workspaces(self._cfg)
        self._buscando = threading.Lock()    # las búsquedas, de una en una
        self._raices_vistas = {}             # {carpeta de copias: (firma del registro, raíces)}
        self._proyecto = ""                  # el último que se ha cambiado
        self._sin_ensenar = False            # han cambiado y la página no lo sabe

    # -------------------------------------------------------------- detección
    def detectar_workspaces(self, tarea):
        """Se pide al abrir, al volver a la ventana y al desplegar el selector."""
        def trabajo(_t):
            self._detectar()
            self._sin_ensenar = False
            return {"workspaces": self._ver_workspaces(), "grupos": self._grupos()}
        self._lanzar(tarea, trabajo)

    def _detectar(self, mas=()):
        """Busca los workspaces de todo lo que se conoce y de `mas`. El disco se mira sin
        el cerrojo: una unidad de red lenta no para a los demás."""
        with self._buscando:
            with self._cerrojo:
                rutas, copias = self._rutas_conocidas()
            for carpeta in copias:
                rutas += self._raices_de_copias(carpeta)
            hallado = self._ws.buscar([r for r in [*rutas, *mas] if os.path.isabs(r)])
            with self._cerrojo:
                cambia = self._ws.poner(hallado)
                cambia = self._ws.estrenar_activos(self._cfg.recientes) or cambia
                if self._cfg.anotar_grupos(self._ws.anotar) or cambia:
                    self._sin_ensenar = True
                    self._guardar()

    def _asegurar_workspaces(self):
        """Antes de resolver una ruta: sin haber buscado, se usaría la última conocida."""
        if not self._ws.listo:
            self._detectar()

    def _rutas_conocidas(self):
        """(carpetas de origen, carpetas de copias) de todo lo que hay apuntado."""
        cfg = self._cfg
        rutas = [*cfg.raices_busqueda, *self._rutas_del_formulario(self._formulario)]
        copias = [cfg.carpeta_constante(), *(
            c["ruta"] for c in [*cfg.carpetas_devolver, *(cfg.carpetas_actualizar or [])])]
        for grupo in cfg.favoritos + cfg.recientes:
            suyas = [r["ruta"] for r in grupo["rutas"]]
            (copias if grupo.get("tipo") == "actualizacion" else rutas).extend(suyas)
        copias += [g["destino"] for g in cfg.recientes if g.get("destino")]
        return rutas, list(dict.fromkeys(copias))

    @staticmethod
    def _rutas_del_formulario(formulario):
        escritas = [limpiar_ruta(l["ruta"]) for l in formulario["lineas"]]
        return [os.path.normpath(r) for r in escritas if r]

    def _raices_de_copias(self, carpeta):
        """Las raíces de las que salieron las copias de una carpeta, la más repetida
        primero. Con memoria: se piden a menudo y un registro grande pesa."""
        borradas = self._ws.borradas()
        firma = firma_fichero(os.path.join(carpeta, REGISTRO_ORIGENES))
        firma = firma and (firma, borradas)
        vista = self._raices_vistas.get(carpeta)
        if vista is None or vista[0] != firma:
            registro = leer_registro_completo(carpeta) if firma else None
            raices = list(raices_de_registro(registro, borradas).values()) if registro else []
            vista = firma, sorted(set(raices), key=lambda r: (-raices.count(r), r))
            self._raices_vistas[carpeta] = vista
        return list(vista[1])

    # ------------------------------------------------------ carpetas y grupos
    def _carpeta_final(self, formulario, rutas):
        """carpeta_final con el workspace del que salen las rutas."""
        origenes = [r["ruta"] for r in rutas]
        return carpeta_final(formulario, rutas, self._ws.sufijo(origenes),
                             self._ws.sufijos_hermanos(origenes))

    def _grupo_escrito(self, formulario):
        grupo = grupo_escrito(formulario)
        return {**grupo, "rutas": self._ws.anotar(grupo["rutas"])}

    def _resuelto(self, grupo):
        """Un favorito o un reciente con sus carpetas en el workspace activo."""
        return {**grupo, "rutas": [{**r, "ruta": self._ws.resolver(r)} for r in grupo["rutas"]]}

    def _notas_de_lineas(self, formulario):
        """Lo que hay que saber del workspace de cada línea, o ''."""
        notas, de_otro = [], self._guardadas_en_otro(formulario)
        for linea in formulario["lineas"]:
            ruta = limpiar_ruta(linea["ruta"])
            nota = ruta and (self._ws.nota(os.path.normpath(ruta))
                             or de_otro.get(normalizar_ruta(ruta)))
            notas.append(tx("workspace_linea." + nota[0], workspace=nota[1]) if nota else "")
        return notas

    def _guardadas_en_otro(self, formulario):
        """{carpeta: nota} de las del favorito cargado que se guardaron en otro workspace.
        Solo si hay otro favorito con las mismas: venían de antes de la 4.2, uno por rama, y
        en el activo los dos cargan lo mismo."""
        favorito = self._favorito_cargado(formulario)
        if not favorito or len(self._cfg.favoritos_iguales(favorito["rutas"])) < 2:
            return {}
        notas = {}
        for entrada in favorito["rutas"]:
            ahora, guardado = self._ws.resolver(entrada), self._ws.nombres_de([entrada["ruta"]])
            if guardado and normalizar_ruta(ahora) != normalizar_ruta(entrada["ruta"]):
                notas[normalizar_ruta(ahora)] = "guardado", guardado[0]
        return notas

    # --------------------------------------------------------------- selector
    def _ver_workspaces(self):
        """Los proyectos con más de un workspace: los demás no se enseñan. `actual` es el
        proyecto que se lee sin desplegar: el de lo que hay escrito en Extraer o, si no
        está en ninguno, el último que se ha cambiado."""
        with self._cerrojo:
            proyectos = [{
                "id": p, "nombre": self._ws.nombre_proyecto(p), "activo": self._ws.activo(p)["id"],
                "workspaces": [{
                    "id": w["id"], "nombre": self._ws.nombre(w), "raiz": w["raiz"],
                    "automatico": nombre_carpeta(w["raiz"]), "manual": w["manual"]} for w in suyos],
            } for p, suyos in self._ws.proyectos().items() if len(suyos) > 1]
            escritos = [s["proyecto"] for s in map(
                self._ws.ubicar, self._rutas_del_formulario(self._formulario)) if s]
        cache = {}
        for p in proyectos:
            for w in p["workspaces"]:
                w["rama"] = rama_git(w["raiz"], cache)
        visibles = [p["id"] for p in proyectos]
        actual = next((p for p in [*escritos, self._proyecto, *visibles] if p in visibles), "")
        return {"actual": actual, "proyectos": proyectos}

    def cambiar_workspace(self, quien, formulario):
        """Activa uno. Las líneas de Extraer pasan a él, y lo analizado contra el anterior
        se olvida: la página lo vuelve a pedir."""
        w = self._ws.por_id(quien)
        aviso = ""
        if not w or not hay_workspace(w["raiz"]):
            self._detectar()
            aviso = tx("workspace.ya_no_existe", raiz=w["raiz"] if w else "")
        with self._cerrojo:
            if not aviso and not self._en_critica:
                self._proyecto = self._ws.activar(quien) or self._proyecto
                formulario = self._mover_lineas(formulario, self._proyecto)
                self._formulario = formulario
                self._olvidar_analisis("actualizar")
                if self._al_activo:
                    self._olvidar_analisis("devolver")
                self._guardar()
            return {"aviso": aviso, "formulario": formulario, "grupos": self._grupos(),
                    "workspaces": self._ver_workspaces()}

    def _mover_lineas(self, formulario, proyecto):
        lineas = [dict(l) for l in formulario["lineas"]]
        escritas = [l for l in lineas if limpiar_ruta(l["ruta"])]
        antes = self._rutas_del_formulario(formulario)
        for linea, vieja, nueva in zip(escritas, antes, self._ws.mover(antes, proyecto)):
            if nueva != vieja:
                linea["ruta"] = nueva
        return {**formulario, "lineas": lineas}

    # ---------------------------------------------------------------- ajustes
    def _poner_workspace_nuevo(self, tarea, ruta):
        """Añade un clon al proyecto que se diga. Los worktrees salen solos."""
        repo = repositorio(ruta)
        if not repo:
            return tx("workspace.no_es_git", ruta=ruta)
        estaba = self._ws.de_raiz(repo[0])
        self._detectar([ruta])
        conocido = self._ws.de_raiz(repo[0])
        if self._ws.hay_varios(conocido["proyecto"]):    # con encontrarlo ha bastado
            return tx("workspace.repetido", workspace=self._ws.nombre(conocido)) if estaba else ""
        opciones = {}
        for proyecto, suyos in self._ws.proyectos().items():
            if proyecto != conocido["proyecto"]:
                opciones["%s  ·  %s" % (self._ws.nombre_proyecto(proyecto), suyos[0]["raiz"])] = proyecto
        if not opciones:
            return tx("workspace.sin_proyecto")
        elegido = next(iter(opciones)) if len(opciones) == 1 else tarea.preguntar(
            "lista", titulo=tx("workspace.a_cual"),
            texto=tx("workspace.a_cual_texto", raiz=repo[0]),
            opciones=list(opciones), elegida=next(iter(opciones)), boton=tx("comun.aceptar"))
        if elegido:
            with self._cerrojo:
                self._ws.anadir(ruta, opciones[elegido])
            self._detectar()
        return ""

    def _poner_workspace_quitado(self, _tarea, quien):
        with self._cerrojo:
            self._ws.quitar(quien)
        self._detectar()

    def _poner_workspace_nombre(self, _tarea, valor):
        """El nombre se lee en el selector y en las carpetas de copias: dos iguales en un
        proyecto compartirían carpeta. Vacío vuelve al automático."""
        quien, nombre = valor["id"], (valor["nombre"] or "").strip()
        with self._cerrojo:
            w = self._ws.por_id(quien)
            if not w:
                return ""
            if nombre.lower() == nombre_carpeta(w["raiz"]).lower():
                nombre = ""
            if nombre and not limpiar_nombre(nombre):
                return tx("nombre.no_es", nombre=nombre)
            buscado = limpiar_nombre(nombre or nombre_carpeta(w["raiz"])).lower()
            if nombre and any(limpiar_nombre(self._ws.nombre(o)).lower() == buscado
                              for o in self._ws.de_proyecto(w["proyecto"]) if o["id"] != quien):
                return tx("workspace.nombre_repetido", nombre=nombre)
            self._ws.renombrar(quien, nombre)
        return ""
