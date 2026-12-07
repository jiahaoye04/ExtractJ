"""
Temas como datos. Viene de BarraJ (barraj/temas.py).

Cada tema es un JSON de `temas/`: unas semillas de las que se generan todos sus
colores, los colores por nombre de token, o las dos cosas. La página los pone
como variables CSS.
"""

import json
import os

from .color import color_valido
from .generador import DIFERENCIAS, ESTADOS, completar_tokens, generar_tokens

TOKENS = (
    "fondo", "superficie", "texto", "texto_tenue", "borde",
    "boton", "boton_activo", "acento", "acento_texto", "error",
    "tooltip_fondo", "tooltip_texto", "seleccion",
    "aviso_fondo", "aviso_texto", "aviso_borde", *ESTADOS, *DIFERENCIAS,
)
CARPETA_TEMAS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "temas")

# En el orden en que se ofrecen. «sistema» sigue a Windows y «propio» es Mi tema.
TEMAS_APP = ("sistema", "claro", "oscuro", "medianoche", "sakura", "bosque", "terminal",
             "cafe", "contraste", "propio")
SEMILLAS_DE_FABRICA = {"base": "oscuro", "acento": "#a371f7", "tinte": "#a371f7"}


def normalizar_semillas(valor) -> dict:
    """Las semillas de «Mi tema» que vienen del config. Lo que no cuadre, de fábrica."""
    valor = valor if isinstance(valor, dict) else {}
    acento = color_valido(valor.get("acento"), SEMILLAS_DE_FABRICA["acento"])
    base = valor.get("base")
    return {
        "base": base if base in ("claro", "oscuro") else SEMILLAS_DE_FABRICA["base"],
        "acento": acento,
        "tinte": color_valido(valor.get("tinte"), acento),
    }


def leer_tema(ruta: str) -> dict:
    """
    {"base", "tokens"} de un tema. Los colores salen de sus semillas y los que
    traiga escritos mandan. ValueError si falta alguno o no vale.
    """
    with open(ruta, encoding="utf-8") as f:
        datos = json.load(f)
    tokens = {}
    if "semillas" in datos:
        tokens = generar_tokens({**datos["semillas"], "base": datos["base"]})
    tokens.update(datos.get("tokens", {}))
    try:
        tokens = completar_tokens(datos["base"], tokens)
    except (KeyError, ValueError):
        pass                        # falta alguno de los básicos: se dice abajo cuál
    malos = [t for t in TOKENS if not color_valido(tokens.get(t), "")]
    if malos:
        raise ValueError(f"{os.path.basename(ruta)}: tokens que faltan o no valen: {', '.join(malos)}")
    return {"base": datos["base"], "tokens": {t: tokens[t].lower() for t in TOKENS}}


def tema_propio(semillas: dict) -> dict:
    tokens = completar_tokens(semillas["base"], generar_tokens(semillas))
    return {"base": semillas["base"], "tokens": {t: tokens[t] for t in TOKENS}}


TEMAS = {
    nombre[:-5]: leer_tema(os.path.join(CARPETA_TEMAS, nombre))
    for nombre in sorted(os.listdir(CARPETA_TEMAS)) if nombre.endswith(".json")
}


def resolver(tema: str, semillas: dict, tema_windows: str) -> dict:
    """{"base", "tokens"} del tema elegido."""
    if tema == "propio":
        return tema_propio(semillas)
    return TEMAS[tema_windows if tema == "sistema" else tema]


def muestras(semillas: dict, tema_windows: str) -> dict[str, dict]:
    """Los cuatro colores de la miniatura de cada tema."""
    return {
        tema: {k: resolver(tema, semillas, tema_windows)["tokens"][k]
               for k in ("fondo", "borde", "texto", "acento")}
        for tema in TEMAS_APP
    }
