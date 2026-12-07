"""Colores: validación, OKLCH y contraste WCAG. Viene de BarraJ (barraj/color.py)."""

import math


def color_valido(valor, por_defecto: str) -> str:
    if isinstance(valor, str) and len(valor) == 7 and valor.startswith("#"):
        try:
            int(valor[1:], 16)
            return valor.lower()
        except ValueError:
            pass
    return por_defecto


def hex_a_rgb(c: str) -> tuple[int, int, int]:
    return int(c[1:3], 16), int(c[3:5], 16), int(c[5:7], 16)


def rgb_a_hex(rgb) -> str:
    return "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, int(v))) for v in rgb))


# --------------------------------------------------------------------------
# OKLab y OKLCH (https://bottosson.github.io/posts/oklab/): en este espacio, la
# misma distancia se ve como la misma diferencia, y girar el tono no cambia la
# luminosidad. L va de 0 a 1; C, de 0 a ~0,32; H, en grados.
# --------------------------------------------------------------------------
def _lineal(v: float) -> float:
    return v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4


def _gamma(v: float) -> float:
    return 12.92 * v if v <= 0.0031308 else 1.055 * v ** (1 / 2.4) - 0.055


def hex_a_oklab(c: str) -> tuple[float, float, float]:
    r, g, b = (_lineal(v / 255) for v in hex_a_rgb(c))
    lms = (
        0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b,
        0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b,
        0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b,
    )
    l, m, s = (v ** (1 / 3) for v in lms)
    return (
        0.2104542553 * l + 0.7936177850 * m - 0.0040720468 * s,
        1.9779984951 * l - 2.4285922050 * m + 0.4505937099 * s,
        0.0259040371 * l + 0.7827717662 * m - 0.8086757660 * s,
    )


def hex_a_oklch(c: str) -> tuple[float, float, float]:
    l, a, b = hex_a_oklab(c)
    return l, math.hypot(a, b), math.degrees(math.atan2(b, a)) % 360


def _oklch_a_lineal(l: float, c: float, h: float) -> tuple[float, float, float]:
    a, b = c * math.cos(math.radians(h)), c * math.sin(math.radians(h))
    l_ = (l + 0.3963377774 * a + 0.2158037573 * b) ** 3
    m_ = (l - 0.1055613458 * a - 0.0638541728 * b) ** 3
    s_ = (l - 0.0894841775 * a - 1.2914855480 * b) ** 3
    return (
        4.0767416621 * l_ - 3.3077115913 * m_ + 0.2309699292 * s_,
        -1.2684380046 * l_ + 2.6097574011 * m_ - 0.3413193965 * s_,
        -0.0041960863 * l_ - 0.7034186147 * m_ + 1.7076147010 * s_,
    )


def oklch_a_rgb(l: float, c: float, h: float) -> tuple[int, int, int]:
    """Si el color no existe en sRGB, baja el croma: conserva tono y luminosidad."""
    l = max(0.0, min(1.0, l))

    def cabe(rgb) -> bool:
        return all(-0.0005 <= v <= 1.0005 for v in rgb)

    rgb = _oklch_a_lineal(l, c, h)
    if not cabe(rgb):
        bajo, alto = 0.0, c
        for _ in range(12):
            medio = (bajo + alto) / 2
            if cabe(_oklch_a_lineal(l, medio, h)):
                bajo = medio
            else:
                alto = medio
        rgb = _oklch_a_lineal(l, bajo, h)
    return tuple(math.floor(255 * _gamma(max(0.0, min(1.0, v))) + 0.5) for v in rgb)


def oklch_a_hex(l: float, c: float, h: float) -> str:
    return rgb_a_hex(oklch_a_rgb(l, c, h))


def distancia(a: str, b: str) -> float:
    """Diferencia percibida (ΔE en OKLab). Por debajo de ~0,02 parecen iguales."""
    return math.dist(hex_a_oklab(a), hex_a_oklab(b))


def luminancia(c: str) -> float:
    r, g, b = (_lineal(v / 255) for v in hex_a_rgb(c))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b


def contraste(a: str, b: str) -> float:
    """Relación de contraste WCAG, de 1 a 21."""
    x, y = sorted((luminancia(a), luminancia(b)))
    return (y + 0.05) / (x + 0.05)
