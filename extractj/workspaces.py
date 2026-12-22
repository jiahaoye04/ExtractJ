"""
Workspaces: las carpetas en las que se trabaja a la vez con un mismo repositorio, cada
una en su rama. Sin ventana.

Un workspace es la carpeta que contiene .git: la principal del repositorio, cada uno de sus
worktrees y los clones que añada el usuario. Un proyecto son los workspaces de un mismo
repositorio, y cada proyecto tiene uno activo. En la configuración:

    workspaces = [{"id", "nombre", "raiz", "manual", "proyecto", "comun", "principal"}]
    workspaces_activos = {proyecto: id}

`nombre` va vacío si es el automático, que es el de la carpeta. Los que se borran del disco
no se ofrecen, pero se recuerdan un tiempo: así se sabe de quién eran sus copias y a qué
proyecto pertenecen las rutas que apuntaban a ellos.

Una ruta de un favorito o un reciente lleva `proyecto` y `relativa` (lo que va detrás de la
raíz) además de la ruta completa, que es la última conocida.
"""

import hashlib
import os

from extractj.git import (
    clave_carpeta, hay_workspace, misma_carpeta, raices_del_repositorio, rama_git, repositorio,
)
from extractj.nombres import limpiar_nombre
from extractj.registro import raices_de_registro
from extractj.rutas import esta_dentro, nombre_carpeta, normalizar_ruta

MAX_BORRADOS = 30                    # de los que ya no están, sin contar los que se han tocado
RAMAS_PRINCIPALES = ("main", "master", "trunk", "develop")


def _id(ruta):
    return hashlib.sha1(clave_carpeta(ruta).encode("utf-8")).hexdigest()[:12]


def _relativa(ruta, raiz):
    """Con «/» en cualquier sistema; '' si es la propia raíz."""
    relativa = os.path.relpath(ruta, raiz).replace(os.sep, "/")
    return "" if relativa == "." else relativa


def _dentro_de(raiz, relativa):
    return os.path.normpath(os.path.join(raiz, *relativa.split("/"))) if relativa else raiz


def normalizar_workspaces(bruto):
    """La lista de la configuración, limpia. Lo que no cuadre se quita: lo que siga en el
    disco se vuelve a detectar."""
    limpios, vistos = [], set()
    for w in bruto if isinstance(bruto, list) else []:
        if isinstance(w, dict) and all(isinstance(w.get(k), str) and w[k] for k in (
                "id", "raiz", "proyecto", "comun")) and w["id"] not in vistos:
            vistos.add(w["id"])
            limpios.append({"id": w["id"], "nombre": str(w.get("nombre") or ""),
                            "raiz": w["raiz"], "manual": bool(w.get("manual")),
                            "proyecto": w["proyecto"], "comun": w["comun"],
                            "principal": bool(w.get("principal"))})
    return limpios


def normalizar_activos(bruto):
    return {str(k): v for k, v in bruto.items() if isinstance(v, str)} \
        if isinstance(bruto, dict) else {}


class Workspaces:
    """Los de una configuración. `buscar` lee el disco y no cambia nada; `poner` apunta lo
    encontrado. Las listas se cambian enteras: se puede leer desde otro hilo."""

    def __init__(self, cfg):
        self._cfg = cfg
        self._cache = {}                 # {carpeta: repositorio}, hasta la próxima búsqueda
        self._vivos = set()              # los id que siguen en el disco
        self.listo = False               # hasta la primera búsqueda no se anota ninguna ruta

    # ---------------------------------------------------------------- detección
    def buscar(self, rutas):
        """Los workspaces de todos los repositorios de `rutas`, y los hermanos de los que ya
        se conocen. Sin ejecutar git."""
        cache, comunes, hallados = {}, {}, {}
        conocidos = list(self._cfg.workspaces)
        repos = [repositorio(r, cache) for r in rutas]
        repos += [r for r in (repositorio(w["raiz"], cache) for w in conocidos
                              if hay_workspace(w["raiz"])) if r]
        for repo in filter(None, repos):
            hallados.setdefault(clave_carpeta(repo[0]), {"raiz": repo[0], "comun": repo[1],
                                                         "principal": False})
            comunes.setdefault(clave_carpeta(repo[1]), repo[1])
        for w in conocidos:              # aunque se haya borrado el que se conocía
            comunes.setdefault(clave_carpeta(w["comun"]), w["comun"])
        for comun in comunes.values():
            for raiz, principal in raices_del_repositorio(comun):
                w = hallados.setdefault(clave_carpeta(raiz), {"raiz": raiz, "comun": comun})
                w["principal"] = principal
        return hallados, cache

    def poner(self, busqueda):
        """Apunta lo encontrado. True si cambia algo de la configuración."""
        hallados, cache = busqueda
        cfg, antes = self._cfg, (self._cfg.workspaces, self._cfg.workspaces_activos)
        proyectos = {clave_carpeta(w["comun"]): w["proyecto"] for w in cfg.workspaces}
        previos = {w["id"]: w for w in cfg.workspaces}
        vivos, lista = set(), []
        for h in sorted(hallados.values(), key=lambda h: (not h["principal"], h["raiz"].lower())):
            quien, comun = _id(h["raiz"]), h["comun"]
            previo = previos.pop(quien, None)
            if previo and not misma_carpeta(previo["comun"], comun):
                previo = None            # en su sitio hay ahora otro repositorio
            vivos.add(quien)
            lista.append({
                "id": quien, "nombre": previo["nombre"] if previo else "", "raiz": h["raiz"],
                "manual": bool(previo and previo["manual"]),
                "proyecto": proyectos.get(clave_carpeta(comun)) or _id(comun), "comun": comun,
                "principal": h["principal"]})
        for proyecto in {w["proyecto"] for w in lista}:
            self._elegir_principal(proyecto, [w for w in lista if w["proyecto"] == proyecto], antes[0])
        # Lo que ya no está: siempre, los que el usuario ha añadido o ha puesto nombre
        borrados = [{**w, "principal": False} for w in previos.values()]
        tocados = [w for w in borrados if w["manual"] or w["nombre"]]
        lista += tocados + [w for w in borrados if w not in tocados][:MAX_BORRADOS]
        proyectos = {w["proyecto"] for w in lista}
        cfg.workspaces = lista
        cfg.workspaces_activos = {p: i for p, i in antes[1].items() if p in proyectos}
        self._vivos, self._cache, self.listo = vivos, cache, True
        return antes != (cfg.workspaces, cfg.workspaces_activos)

    @staticmethod
    def _elegir_principal(proyecto, suyos, previos):
        """Uno por proyecto: el que contiene .git. Un clon añadido a mano no lo es del
        proyecto al que se añade. Si no hay ninguno (un repositorio «bare»), el que lo era o el
        que esté en la rama principal, para que sus copias se llamen como siempre."""
        for w in suyos:
            w["principal"] = w["principal"] and _id(w["comun"]) == proyecto
        if any(w["principal"] for w in suyos):
            return
        eran = {w["id"] for w in previos if w["principal"]}

        def orden(w):
            rama = rama_git(w["raiz"])
            return (w["id"] not in eran, RAMAS_PRINCIPALES.index(rama)
                    if rama in RAMAS_PRINCIPALES else len(RAMAS_PRINCIPALES))
        min(suyos, key=orden)["principal"] = True

    # ----------------------------------------------------------------- consultas
    def de_proyecto(self, proyecto):
        """Los que siguen en el disco, el principal primero."""
        return sorted((w for w in self._cfg.workspaces
                       if w["proyecto"] == proyecto and w["id"] in self._vivos),
                      key=lambda w: (not w["principal"], self.nombre(w).lower()))

    def proyectos(self):
        """{proyecto: sus workspaces}, por nombre."""
        todos = {w["proyecto"]: None for w in self._cfg.workspaces if w["id"] in self._vivos}
        todos = {p: self.de_proyecto(p) for p in todos}
        return dict(sorted(todos.items(), key=lambda par: self.nombre_proyecto(par[0]).lower()))

    def hay_varios(self, proyecto):
        return len(self.de_proyecto(proyecto)) > 1

    def nombre(self, w):
        """El que le haya puesto el usuario o el de su carpeta; si hay otro igual en el
        proyecto, con la de encima."""
        if w["nombre"]:
            return w["nombre"]
        nombre = nombre_carpeta(w["raiz"])
        iguales = [o for o in self._cfg.workspaces if o["proyecto"] == w["proyecto"]
                   and o["id"] != w["id"] and o["id"] in self._vivos
                   and (o["nombre"] or nombre_carpeta(o["raiz"])).lower() == nombre.lower()]
        return "%s (%s)" % (nombre, nombre_carpeta(os.path.dirname(w["raiz"]))) \
            if iguales and not w["principal"] else nombre

    def nombre_proyecto(self, proyecto):
        suyos = self.de_proyecto(proyecto)
        comun = next((w["comun"] for w in suyos if _id(w["comun"]) == proyecto), "")
        if not comun:
            return self.nombre(suyos[0]) if suyos else ""
        if nombre_carpeta(comun) in (".git", ".bare"):
            comun = os.path.dirname(comun)
        return nombre_carpeta(comun).removesuffix(".git")

    def activo(self, proyecto):
        """El workspace con el que se trabaja, o None. Si el elegido se ha borrado, el
        principal."""
        suyos = self.de_proyecto(proyecto)
        elegido = self._cfg.workspaces_activos.get(proyecto)
        return next((w for w in suyos if w["id"] == elegido), suyos[0] if suyos else None)

    def estrenar_activos(self, recientes):
        """El primer activo de cada proyecto con varios: el del reciente más nuevo, que es
        donde se estaba trabajando, o el principal. Se apunta: si no, cambiaría solo al
        extraer de otro. True si se ha elegido alguno."""
        nuevos = {}
        for proyecto, suyos in self.proyectos().items():
            if len(suyos) > 1 and proyecto not in self._cfg.workspaces_activos:
                de_recientes = (w["id"] for g in recientes if g.get("tipo") != "actualizacion"
                                for w in self._de_rutas([r["ruta"] for r in g["rutas"]]))
                vivos = {w["id"] for w in suyos}
                nuevos[proyecto] = next((i for i in de_recientes if i in vivos), suyos[0]["id"])
        if nuevos:
            self._cfg.workspaces_activos = {**self._cfg.workspaces_activos, **nuevos}
        return bool(nuevos)

    def borradas(self):
        """Las raíces de los que ya no están en el disco."""
        return [w["raiz"] for w in self._cfg.workspaces if w["id"] not in self._vivos] \
            if self.listo else []

    def por_id(self, quien):
        return next((w for w in self._cfg.workspaces if w["id"] == quien), None)

    def de_raiz(self, raiz):
        """El workspace de una raíz, esté o no en el disco, o None."""
        return self.por_id(_id(raiz)) if raiz else None

    def nombre_de_raiz(self, raiz):
        w = self.de_raiz(raiz)
        return self.nombre(w) if w else nombre_carpeta(raiz)

    def activo_de_raiz(self, raiz):
        """El activo del proyecto al que pertenece esa raíz, o None."""
        w = self.de_raiz(raiz)
        return self.activo(w["proyecto"]) if w else None

    def ubicar(self, ruta):
        """{"proyecto", "raiz", "relativa"} de una ruta, exista o no, o None si no está en
        ningún workspace."""
        if not self.listo or not os.path.isabs(ruta):
            return None
        repo = repositorio(ruta, self._cache)
        raiz = repo[0] if repo else ""
        # Uno borrado cuenta si está más cerca que el repositorio encontrado al subir
        for w in self._cfg.workspaces:
            if w["id"] not in self._vivos and esta_dentro(ruta, w["raiz"]) \
                    and (not raiz or esta_dentro(w["raiz"], raiz)) and not misma_carpeta(raiz, w["raiz"]):
                raiz, repo = w["raiz"], (w["raiz"], w["comun"])
        if not repo:
            return None
        clave = clave_carpeta(repo[1])
        proyecto = next((w["proyecto"] for w in self._cfg.workspaces
                         if clave_carpeta(w["comun"]) == clave), None) or _id(repo[1])
        return {"proyecto": proyecto, "raiz": raiz, "relativa": _relativa(ruta, raiz)}

    # --------------------------------------------------------------------- rutas
    def al_activo(self, ruta):
        """La misma ruta en el workspace activo de su proyecto."""
        sitio = self.ubicar(ruta)
        activo = sitio and self.activo(sitio["proyecto"])
        if not activo or misma_carpeta(activo["raiz"], sitio["raiz"]):
            return ruta
        return _dentro_de(activo["raiz"], sitio["relativa"])

    def raices_para(self, raices, propias=()):
        """Las raíces de búsqueda, en el workspace activo de cada proyecto, sin repetir. Con
        `propias`, las raíces de las que salieron unas copias, en el suyo."""
        suyas, resueltas = {}, {}
        for w in filter(None, map(self.de_raiz, propias)):
            if w["id"] in self._vivos:
                suyas.setdefault(w["proyecto"], w["raiz"])
        for ruta in raices:
            sitio = self.ubicar(ruta) if suyas else None
            if sitio and sitio["proyecto"] in suyas:
                ruta = _dentro_de(suyas[sitio["proyecto"]], sitio["relativa"])
            else:
                ruta = self.al_activo(ruta)
            resueltas.setdefault(normalizar_ruta(ruta), ruta)
        return list(resueltas.values())

    def nota(self, ruta):
        """Lo que hay que saber de una carpeta escrita: ("no_existe", su workspace) o
        ("otro", su workspace), si no es del activo. None si no hay nada que decir."""
        sitio = self.ubicar(ruta)
        w = sitio and self.de_raiz(sitio["raiz"])
        if not w or not self.hay_varios(w["proyecto"]) and w["id"] in self._vivos:
            return None
        if not os.path.isdir(ruta):
            return "no_existe", self.nombre(w)
        activo = self.activo(w["proyecto"])
        return ("otro", self.nombre(w)) if activo and activo["id"] != w["id"] else None

    def nombres_de(self, rutas):
        """Los workspaces de unas carpetas, para leerlos. Vacío si no hay entre qué
        distinguir."""
        return [self.nombre(w) for w in self._de_rutas(rutas)
                if self.hay_varios(w["proyecto"]) or w["id"] not in self._vivos]

    def desconocidas(self, rutas):
        """Si alguna está en un repositorio que aún no se ha detectado."""
        sitios = filter(None, map(self.ubicar, rutas))
        return any(not self.de_raiz(sitio["raiz"]) for sitio in sitios)

    def anotar(self, rutas):
        """Las rutas de un grupo, con su proyecto y su relativa. Un grupo con la misma
        carpeta de dos workspaces se queda con las rutas completas: si no, al cargarlo
        serían la misma."""
        sitios = [self.ubicar(r["ruta"]) for r in rutas]
        raices = {}
        for sitio in filter(None, sitios):
            raices.setdefault(sitio["proyecto"], set()).add(clave_carpeta(sitio["raiz"]))
        anotadas = []
        for entrada, sitio in zip(rutas, sitios):
            limpia = {k: v for k, v in entrada.items() if k not in ("proyecto", "relativa")}
            if entrada.get("proyecto") and not os.path.isdir(entrada["ruta"]) and (
                    not sitio or sitio["relativa"] != entrada["relativa"]):
                limpia = entrada         # ya no está: vale lo que se sabía
            elif sitio and len(raices[sitio["proyecto"]]) == 1:
                limpia.update(proyecto=sitio["proyecto"], relativa=sitio["relativa"])
            anotadas.append(limpia)
        return anotadas

    def resolver(self, entrada):
        """Dónde está ahora la ruta de un favorito: en el workspace activo de su proyecto. No
        se comprueba si existe allí: eso se dice, no se arregla en silencio."""
        activo = entrada.get("proyecto") and self.activo(entrada["proyecto"])
        return _dentro_de(activo["raiz"], entrada["relativa"]) if activo else entrada["ruta"]

    def mover(self, rutas, proyecto):
        """Las rutas ya escritas, al workspace activo del proyecto. Si hay de varios, se han
        puesto a propósito: no se tocan."""
        sitios = [self.ubicar(r) for r in rutas]
        suyos = [s for s in sitios if s and s["proyecto"] == proyecto]
        activo = self.activo(proyecto)
        if not activo or len({clave_carpeta(s["raiz"]) for s in suyos}) != 1:
            return list(rutas)
        return [_dentro_de(activo["raiz"], s["relativa"]) if s in suyos else r
                for r, s in zip(rutas, sitios)]

    # -------------------------------------------------------- carpetas de copias
    def _de_rutas(self, rutas):
        """Los workspaces de los que salen unas carpetas, sin repetir."""
        vistos = {}
        for ruta in rutas:
            sitio = self.ubicar(ruta)
            w = sitio and self.de_raiz(sitio["raiz"])
            if w:
                vistos[w["id"]] = w
        return list(vistos.values())

    def _sufijo(self, w):
        return "" if w["principal"] else limpiar_nombre(self.nombre(w))

    def sufijo(self, rutas):
        """Lo que se añade al nombre de la carpeta de copias: '' en el principal."""
        return "-".join(dict.fromkeys(filter(None, map(self._sufijo, self._de_rutas(rutas)))))

    def sufijo_propio(self, rutas):
        """Como `sufijo`, pero también el principal dice su nombre."""
        return "-".join(dict.fromkeys(
            limpiar_nombre(self.nombre(w)) for w in self._de_rutas(rutas))) or "2"

    def sufijos_hermanos(self, rutas):
        """Los de los demás workspaces de los mismos proyectos."""
        suyos = self._de_rutas(rutas)
        return {self._sufijo(o) for w in suyos for o in self.de_proyecto(w["proyecto"])
                if o["id"] not in {s["id"] for s in suyos}}

    def ajenas(self, raices, rutas):
        """De las `raices` de unas copias, las de otro workspace de los mismos proyectos que
        `rutas`: extraer ahí mezclaría o vaciaría lo de otro."""
        suyos = self._de_rutas(rutas)
        ids, proyectos = {w["id"] for w in suyos}, {w["proyecto"] for w in suyos}
        return [r for r in raices if (w := self.de_raiz(r))
                and w["proyecto"] in proyectos and w["id"] not in ids]

    # ------------------------------------------------------------------- a mano
    def anadir(self, ruta, proyecto):
        """Suma un clon a un proyecto, con sus worktrees. Hay que volver a buscar después."""
        raiz, comun = repositorio(ruta)
        clave, quien, lista = clave_carpeta(comun), _id(raiz), []
        for w in self._cfg.workspaces:
            if clave_carpeta(w["comun"]) == clave:
                w = {**w, "proyecto": proyecto, "manual": w["manual"] or w["id"] == quien}
            lista.append(w)
        if quien not in {w["id"] for w in lista}:
            lista.append({"id": quien, "nombre": "", "raiz": raiz, "manual": True,
                          "proyecto": proyecto, "comun": comun, "principal": False})
        self._cfg.workspaces = lista

    def quitar(self, quien):
        """Un clon añadido a mano vuelve a ser un proyecto aparte. Hay que volver a buscar."""
        fuera = self.por_id(quien)
        if not fuera or not fuera["manual"]:
            return
        clave = clave_carpeta(fuera["comun"])
        self._cfg.workspaces = [
            {**w, "manual": False, "proyecto": _id(w["comun"])}
            if clave_carpeta(w["comun"]) == clave else w for w in self._cfg.workspaces]

    def renombrar(self, quien, nombre):
        self._cfg.workspaces = [{**w, "nombre": nombre} if w["id"] == quien else w
                                for w in self._cfg.workspaces]

    def activar(self, quien):
        """Su proyecto, o '' si ya no está."""
        w = self.por_id(quien)
        if not w or quien not in self._vivos:
            return ""
        self._cfg.workspaces_activos = {**self._cfg.workspaces_activos, w["proyecto"]: quien}
        return w["proyecto"]


class Traslado:
    """A qué workspace va el original de cada copia: al suyo o al activo. Sin workspaces, los
    originales están donde dice el registro."""

    def __init__(self, workspaces=None, al_activo=False):
        self._ws, self._al_activo, self._raices = workspaces, al_activo, {}

    def raices(self, registro):
        """La raíz de la que salió cada copia de una carpeta."""
        return raices_de_registro(registro, self._ws.borradas() if self._ws else ())

    def llevar(self, original, raiz):
        """(original, raíz) con los que se trabaja."""
        if not self._al_activo or not raiz:
            return original, raiz
        if raiz not in self._raices:
            activo = self._ws.activo_de_raiz(raiz)
            self._raices[raiz] = activo["raiz"] if activo else raiz
        otra = self._raices[raiz]
        if misma_carpeta(otra, raiz) or not esta_dentro(original, raiz):
            return original, raiz
        return _dentro_de(otra, _relativa(original, raiz)), otra
