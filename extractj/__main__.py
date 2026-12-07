"""Arranque: `python -m extractj`, o los lanzadores."""

import importlib.util
import sys

from extractj import winapi
from extractj.textos import tx
from extractj.version import NOMBRE_APP


def main():
    if importlib.util.find_spec("webview") is None:     # con pythonw, si no, no se vería nada
        winapi.mensaje_error(NOMBRE_APP, tx("arranque.falta_pywebview"))
        sys.exit(1)
    from extractj import ventana
    ventana.main()


if __name__ == "__main__":
    main()
