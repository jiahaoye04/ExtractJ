"""Lo que hace falta saber de git, leyendo sus ficheros. No se ejecuta git."""

import os
import re

from extractj.rutas import normalizar_ruta


def _leer_head(git):
    """La rama que dice el HEAD de una carpeta de git, '' si no se sabe, o None
    si no hay HEAD (no es un repositorio)."""
    try:
        with open(os.path.join(git, "HEAD"), "r", encoding="utf-8", errors="replace") as f:
            texto = f.read(4096).strip()
    except OSError:
        return None
    if texto.startswith("ref:"):
        rama = texto[4:].strip()
        if rama.startswith("refs/heads/"):
            rama = rama[len("refs/heads/"):]
        # Con el formato reftable HEAD lleva un valor de relleno.
        return "" if rama == ".invalid" else rama
    if re.match(r"[0-9a-fA-F]{40}", texto):
        # Se guarda en los registros y se compara: no es un texto de la interfaz.
        return "separado en " + texto[:7].lower()
    return ""


def rama_git(carpeta, cache=None):
    """Rama actual del repositorio de una carpeta, o '' si no esta en ninguno.

    Se lee .git/HEAD directamente, sin ejecutar git. En los worktrees y los
    submodulos .git es un fichero que dice donde esta la carpeta de verdad.
    'cache' es un dict que dura lo que dure la operacion: al recorrer muchos
    ficheros solo se lee una vez por repositorio. La carpeta puede no existir
    (en esta rama): se sube igual hasta dar con el repositorio.
    """
    cache = {} if cache is None else cache
    vistas = []
    rama = ""
    actual = os.path.abspath(carpeta)
    while True:
        if actual in cache:
            rama = cache[actual]
            break
        vistas.append(actual)
        git = os.path.join(actual, ".git")
        if os.path.isfile(git):
            try:
                with open(git, "r", encoding="utf-8", errors="replace") as f:
                    texto = f.read(4096).strip()
            except OSError:
                texto = ""
            git = os.path.join(actual, texto[7:].strip()) \
                if texto.startswith("gitdir:") else ""
        leida = _leer_head(git) if git else None
        if leida is not None:
            rama = leida
            break
        superior = os.path.dirname(actual)
        if superior == actual:
            break
        actual = superior
    for vista in vistas:
        cache[vista] = rama
    return rama


# -- repositorios y worktrees --------------------------------------------------
#
# En un worktree, .git es un fichero: «gitdir: <comun>/worktrees/<id>». Ahi hay un
# 'commondir' que lleva a la carpeta comun y un 'gitdir' que lleva de vuelta al .git del
# worktree. Desde git 2.48 las tres rutas pueden ser relativas a la carpeta del fichero
# que las contiene.

def _leer_ruta(fichero, prefijo=""):
    """La ruta que hay escrita en un fichero de git, ya absoluta, o ''."""
    try:
        with open(fichero, "r", encoding="utf-8", errors="replace") as f:
            texto = f.read(4096).strip()
    except OSError:
        return ""
    ruta = texto[len(prefijo):].strip() if texto.startswith(prefijo) else ""
    return os.path.normpath(os.path.join(os.path.dirname(fichero), ruta)) if ruta else ""


def _carpeta_git(raiz):
    """La carpeta de git de 'raiz': su .git, o adonde lleve si es un fichero. '' si ahi
    no hay un repositorio."""
    git = os.path.join(raiz, ".git")
    if os.path.isfile(git):
        git = _leer_ruta(git, "gitdir:")
    return git if git and os.path.isfile(os.path.join(git, "HEAD")) else ""


def _es_submodulo(git):
    """Los guarda el repositorio que los contiene, en <su carpeta de git>/modules/."""
    actual = os.path.dirname(git)
    while os.path.dirname(actual) != actual:
        if os.path.basename(actual) == "modules" and os.path.isfile(
                os.path.join(os.path.dirname(actual), "HEAD")):
            return True
        actual = os.path.dirname(actual)
    return False


def repositorio(carpeta, cache=None):
    """(raiz, carpeta comun de git) del repositorio de una carpeta, o None. La raiz es la
    carpeta que contiene .git, tambien en un worktree. Un submodulo cuenta como parte del
    repositorio que lo contiene. La carpeta puede no existir. 'cache', como en rama_git."""
    cache = {} if cache is None else cache
    vistas, actual, hallado = [], os.path.abspath(carpeta), None
    while True:
        if actual in cache:
            hallado = cache[actual]
            break
        vistas.append(actual)
        git = _carpeta_git(actual)
        if git:
            comun = _leer_ruta(os.path.join(git, "commondir"))
            if comun or not _es_submodulo(git):
                hallado = (actual, comun or git)
                break
        superior = os.path.dirname(actual)
        if superior == actual:
            break
        actual = superior
    for vista in vistas:
        cache[vista] = hallado
    return hallado


def _es_bare(comun):
    try:
        with open(os.path.join(comun, "config"), "r", encoding="utf-8", errors="replace") as f:
            return bool(re.search(r"^\s*bare\s*=\s*true\s*$", f.read(65536), re.M | re.I))
    except OSError:
        return False


def raices_del_repositorio(comun):
    """[(raiz, es la principal)] de un repositorio, desde su carpeta comun: la que contiene
    .git y la de cada worktree que siga en el disco."""
    raices = []
    if os.path.basename(comun) == ".git" and os.path.isfile(os.path.join(comun, "HEAD")) \
            and not _es_bare(comun):
        raices.append((os.path.dirname(comun), True))
    carpeta = os.path.join(comun, "worktrees")
    try:
        nombres = sorted(os.listdir(carpeta))
    except OSError:
        nombres = []
    for nombre in nombres:
        propia = os.path.join(carpeta, nombre)
        git = _leer_ruta(os.path.join(propia, "gitdir"))
        # Que lleve de vuelta aqui: en su sitio puede haber ahora otro repositorio
        if git and os.path.isfile(git) and misma_carpeta(_leer_ruta(git, "gitdir:"), propia):
            raices.append((os.path.dirname(git), False))
    return raices


def clave_carpeta(ruta):
    """Para comparar carpetas de git: git escribe la ruta real, y el usuario puede llegar
    por un enlace o una unidad de subst."""
    return normalizar_ruta(os.path.realpath(ruta))


def misma_carpeta(una, otra):
    return bool(una and otra) and clave_carpeta(una) == clave_carpeta(otra)


def hay_workspace(raiz):
    """Si la raiz sigue siendo un repositorio o un worktree."""
    return bool(raiz) and os.path.lexists(os.path.join(raiz, ".git"))


def raiz_de_original(original, rama="", cache=None):
    """La raiz del repositorio de un original, para los registros que no la llevan. Si ya
    no esta en ninguno pero se sabe que tenia rama, su worktree se ha borrado: la raiz es
    la primera carpeta que falta. '' si no es de git."""
    carpeta = os.path.dirname(os.path.abspath(original))
    raiz = raiz_git(carpeta, cache)
    if raiz:
        return raiz
    falta = ""
    while rama and not os.path.isdir(carpeta):
        falta, superior = carpeta, os.path.dirname(carpeta)
        if superior == carpeta:
            break
        carpeta = superior
    return falta


def raiz_git(carpeta, cache=None):
    """La raiz del repositorio de una carpeta, o ''."""
    repo = repositorio(carpeta, cache)
    return repo[0] if repo else ""
