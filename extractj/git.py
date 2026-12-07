"""Rama de git de una carpeta, leyendo .git/HEAD. No se ejecuta git."""

import os
import re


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
