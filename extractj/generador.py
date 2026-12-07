"""
Genera todos los colores de un tema a partir de una base y un acento, con
contraste WCAG AA garantizado en cada texto. Viene de BarraJ
(barraj/generador.py), con los colores de las tablas y de las diferencias.
"""

import random

from .color import contraste, hex_a_oklch, luminancia, oklch_a_hex

AA = 4.5
AA_INTERFAZ = 3.0                   # líneas y controles, no texto

DIFERENCIAS = (
    "dif_borrada", "dif_anadida", "dif_cambiada", "dif_hueco",
    "dif_borrada_trozo", "dif_anadida_trozo", "dif_cambiada_trozo",
)
ESTADOS = ("estado_cambiado", "estado_aviso", "estado_hecho")

# Cada texto, con los fondos sobre los que se llega a escribir
PAREJAS = {
    "texto": ("fondo", "superficie", "boton", "boton_activo", "seleccion", *DIFERENCIAS),
    "texto_tenue": ("fondo", "superficie", "boton", "seleccion"),
    "error": ("fondo", "superficie", "boton", "seleccion"),
    **{estado: ("fondo", "superficie", "boton", "seleccion") for estado in ESTADOS},
    "acento_texto": ("acento",),
    "tooltip_texto": ("tooltip_fondo",),
    "aviso_texto": ("aviso_fondo",),
}

# Luminosidad OKLCH de cada superficie
_LUCES = {
    "oscuro": {
        "fondo": 0.235, "superficie": 0.285, "boton": 0.31, "boton_activo": 0.36,
        "borde": 0.40, "tooltip_fondo": 0.18,
    },
    "claro": {
        "fondo": 0.965, "superficie": 0.995, "boton": 0.925, "boton_activo": 0.885,
        "borde": 0.82, "tooltip_fondo": 0.995,
    },
}

# Los de siempre en todos los temas, para no tener que aprenderlos otra vez
ROJO, VERDE, AMBAR = 25, 148, 80


def legible(color: str, fondos, minimo: float = AA) -> str:
    """El mismo tono, aclarado u oscurecido lo justo para leerse sobre `fondos`."""
    if all(contraste(color, f) >= minimo for f in fondos):
        return color
    l, c, h = hex_a_oklch(color)
    claro = sum(luminancia(f) for f in fondos) / len(fondos) < 0.18
    while 0.0 < l < 1.0:
        l += 0.01 if claro else -0.01
        candidato = oklch_a_hex(l, c, h)
        if all(contraste(candidato, f) >= minimo for f in fondos):
            return candidato
    return "#ffffff" if claro else "#000000"


def fondo_para(textos, l: float, c: float, h: float) -> str:
    """Lo contrario: un fondo que se aleja de `textos` hasta que todos se leen."""
    oscuro = sum(luminancia(t) for t in textos) / len(textos) > 0.18
    while 0.0 < l < 1.0:
        candidato = oklch_a_hex(l, c, h)
        if all(contraste(t, candidato) >= AA for t in textos):
            return candidato
        l += -0.01 if oscuro else 0.01
    return "#000000" if oscuro else "#ffffff"


def texto_sobre(fondo: str) -> str:
    """Blanco o negro, con un toque del tono del fondo si se sigue leyendo bien."""
    _, c, h = hex_a_oklch(fondo)
    blanco = contraste("#ffffff", fondo) >= contraste("#000000", fondo)
    extremo = "#ffffff" if blanco else "#000000"
    matiz = oklch_a_hex(0.97 if blanco else 0.2, min(c, 0.03), h)
    return matiz if contraste(matiz, fondo) >= AA else extremo


def generar_tokens(semillas: dict) -> dict[str, str]:
    """`semillas`: base («claro» u «oscuro»), acento y, si se quiere, tinte del fondo."""
    base = semillas["base"]
    oscuro = base == "oscuro"
    _, c_tinte, h_tinte = hex_a_oklch(semillas.get("tinte") or semillas["acento"])
    matiz = min(c_tinte * 0.16, 0.03)
    t = {k: oklch_a_hex(l, matiz, h_tinte) for k, l in _LUCES[base].items()}
    solidos = [t[k] for k in ("fondo", "superficie", "boton", "boton_activo")]

    t["acento"] = legible(semillas["acento"], (t["fondo"], t["superficie"]), AA_INTERFAZ)
    t["acento_texto"] = texto_sobre(t["acento"])
    t["texto"] = legible(oklch_a_hex(0.93 if oscuro else 0.22, matiz, h_tinte), solidos)
    t["texto_tenue"] = legible(oklch_a_hex(0.62 if oscuro else 0.58, matiz, h_tinte), solidos[:3])
    t["error"] = legible(oklch_a_hex(0.72 if oscuro else 0.52, 0.17, ROJO), solidos[:3])
    t["tooltip_texto"] = legible(t["texto"], (t["tooltip_fondo"],))
    return t


def completar_tokens(base: str, tokens: dict) -> dict[str, str]:
    """
    Los colores de las tablas, los avisos y las diferencias que falten. Salen de
    los demás, así que valen igual para un tema generado que para uno escrito.
    """
    oscuro = base == "oscuro"
    t = dict(tokens)

    def poner(nombre: str, valor) -> None:
        if nombre not in t:
            t[nombre] = valor()

    _, c_acento, h_acento = hex_a_oklch(t["acento"])
    poner("seleccion", lambda: fondo_para(
        (t["texto"], t["texto_tenue"], t["error"]),
        0.37 if oscuro else 0.91, min(c_acento * 0.45, 0.06 if oscuro else 0.04), h_acento))

    fondos = [t[k] for k in PAREJAS["estado_aviso"]]
    luz = 0.78 if oscuro else 0.48
    poner("estado_cambiado", lambda: legible(t["acento"], fondos))
    poner("estado_aviso", lambda: legible(oklch_a_hex(luz + 0.02, 0.13, AMBAR - 10), fondos))
    poner("estado_hecho", lambda: legible(oklch_a_hex(luz, 0.13, VERDE), fondos))

    poner("aviso_fondo", lambda: oklch_a_hex(0.33 if oscuro else 0.95, 0.05, AMBAR))
    poner("aviso_texto", lambda: legible(
        oklch_a_hex(0.92 if oscuro else 0.36, 0.06, AMBAR), (t["aviso_fondo"],)))
    poner("aviso_borde", lambda: oklch_a_hex(0.52 if oscuro else 0.82, 0.10, AMBAR))

    for nombre, tono in (("borrada", ROJO), ("anadida", VERDE), ("cambiada", AMBAR)):
        poner(f"dif_{nombre}", lambda: fondo_para(
            (t["texto"],), 0.33 if oscuro else 0.94, 0.06 if oscuro else 0.045, tono))
        poner(f"dif_{nombre}_trozo", lambda: fondo_para(
            (t["texto"],), 0.45 if oscuro else 0.85, 0.11 if oscuro else 0.10, tono))
    l, c, h = hex_a_oklch(t["superficie"])
    poner("dif_hueco", lambda: fondo_para((t["texto"],), l + (0.04 if oscuro else -0.04), c, h))
    return t


def semillas_de(acento: str, base: str) -> dict:
    return {"base": base, "acento": acento}


def semillas_al_azar(azar: random.Random | None = None) -> dict:
    azar = azar or random.Random()
    base = azar.choice(("claro", "oscuro"))
    tono = azar.randrange(360)
    luz = azar.uniform(0.68, 0.80) if base == "oscuro" else azar.uniform(0.45, 0.58)
    return {
        "base": base,
        "acento": oklch_a_hex(luz, azar.uniform(0.11, 0.18), tono),
        "tinte": oklch_a_hex(0.6, azar.uniform(0.04, 0.18), tono + azar.choice((0, 35, -35, 180))),
    }
