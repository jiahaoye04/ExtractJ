"""Filtros de nombre, tamaño y muestra al azar."""

import math
import os
import random

from extractj.textos import tx

# Modos del filtro global de nombre. La clave es lo que se guarda en config.
MODOS_FILTRO = ("contiene", "empieza", "termina")

# Modos de la muestra aleatoria por carpeta.
MODOS_AZAR = ("", "numero", "porcentaje")


def nombre_base(nombre_fichero):
    """Nombre sin extension y en minusculas: contra esto se comparan los
    filtros de texto, por eso 'holacocina.java' termina por 'cocina'."""
    return os.path.splitext(nombre_fichero)[0].lower()


def coincide_filtro(nombre_fichero, inclusion, modo, exclusion):
    """Filtro GLOBAL de nombre (el de la cabecera, para todas las lineas)."""
    base = nombre_base(nombre_fichero)

    if exclusion and exclusion in base:
        return False
    if not inclusion:
        return True
    if modo == "empieza":
        return base.startswith(inclusion)
    if modo == "termina":
        return base.endswith(inclusion)
    return inclusion in base


def recorrer_ficheros(raiz, subcarpetas=True):
    """(carpeta, nombre) de cada fichero de 'raiz'. Sin subcarpetas, solo los
    que cuelgan directamente de ella."""
    if subcarpetas:
        for carpeta, _, ficheros in os.walk(raiz):
            for nombre in ficheros:
                yield carpeta, nombre
        return
    try:
        nombres = os.listdir(raiz)
    except OSError:
        return
    for nombre in nombres:
        if os.path.isfile(os.path.join(raiz, nombre)):
            yield raiz, nombre


def formatear_numero(valor):
    """1.0 -> '1', 2.5 -> '2.5'. Para mostrar KB sin decimales inutiles."""
    if valor is None:
        return ""
    return ("%f" % valor).rstrip("0").rstrip(".")


def leer_numero(texto):
    """'1,5' o '1.5' -> 1.5. Vacio -> None. Lanza ValueError si no es numero."""
    texto = (texto or "").strip().replace(",", ".")
    if not texto:
        return None
    return float(texto)


# Cada ruta de origen lleva un dict de filtros:
#   {"min_kb": float|None, "max_kb": float|None, "contiene": str,
#    "azar_modo": "" | "numero" | "porcentaje", "azar_valor": int}
# Se aplican DESPUES de la extension y del filtro global de nombre. La muestra
# aleatoria va la ultima, sobre lo que ya ha sobrevivido al resto.
def filtros_vacios():
    return {"min_kb": None, "max_kb": None, "contiene": "",
            "azar_modo": "", "azar_valor": 0}


def normalizar_filtros(bruto):
    """Limpia un dict de filtros venido del config o de la ventana.

    Todo valor raro se descarta en silencio: un config editado a mano no debe
    poder romper el arranque.
    """
    limpio = filtros_vacios()
    if not isinstance(bruto, dict):
        return limpio

    for clave in ("min_kb", "max_kb"):
        valor = bruto.get(clave)
        try:
            valor = leer_numero(str(valor)) if valor is not None else None
        except (TypeError, ValueError):
            valor = None
        if valor is not None and valor < 0:
            valor = None
        limpio[clave] = valor

    if (limpio["min_kb"] is not None and limpio["max_kb"] is not None
            and limpio["min_kb"] > limpio["max_kb"]):
        limpio["min_kb"], limpio["max_kb"] = None, None

    limpio["contiene"] = str(bruto.get("contiene") or "").strip().lower()

    modo = bruto.get("azar_modo") or ""
    try:
        valor = int(bruto.get("azar_valor") or 0)
    except (TypeError, ValueError):
        valor = 0
    if modo == "numero" and valor >= 1:
        limpio["azar_modo"], limpio["azar_valor"] = modo, valor
    elif modo == "porcentaje" and 1 <= valor <= 100:
        limpio["azar_modo"], limpio["azar_valor"] = modo, valor

    return limpio


def filtros_activos(filtros):
    f = normalizar_filtros(filtros)
    return bool(f["min_kb"] is not None or f["max_kb"] is not None
                or f["contiene"] or f["azar_modo"])


def resumen_filtros(filtros):
    """'≥ 10 KB · nombre con «cocina» · 10 al azar'. Vacio si no hay nada."""
    f = normalizar_filtros(filtros)
    piezas = []
    if f["min_kb"] is not None and f["max_kb"] is not None:
        piezas.append(tx("filtros.entre_kb", min=formatear_numero(f["min_kb"]),
                         max=formatear_numero(f["max_kb"])))
    elif f["min_kb"] is not None:
        piezas.append(tx("filtros.desde_kb", min=formatear_numero(f["min_kb"])))
    elif f["max_kb"] is not None:
        piezas.append(tx("filtros.hasta_kb", max=formatear_numero(f["max_kb"])))
    if f["contiene"]:
        piezas.append(tx("filtros.con_texto", texto=f["contiene"]))
    if f["azar_modo"] == "numero":
        piezas.append(tx("filtros.al_azar", n=f["azar_valor"]))
    elif f["azar_modo"] == "porcentaje":
        piezas.append(tx("filtros.por_ciento", n=f["azar_valor"]))
    return " \u00b7 ".join(piezas)


def clave_filtros(filtros):
    f = normalizar_filtros(filtros)
    return (f["min_kb"], f["max_kb"], f["contiene"], f["azar_modo"], f["azar_valor"])


def pasa_filtros_carpeta(ruta_fichero, nombre_fichero, filtros):
    """Tamano y texto. La muestra aleatoria se aplica aparte, sobre el total."""
    if filtros["contiene"] and filtros["contiene"] not in nombre_base(nombre_fichero):
        return False
    if filtros["min_kb"] is None and filtros["max_kb"] is None:
        return True
    try:
        kb = os.path.getsize(ruta_fichero) / 1024.0
    except OSError:
        return False
    if filtros["min_kb"] is not None and kb < filtros["min_kb"]:
        return False
    if filtros["max_kb"] is not None and kb > filtros["max_kb"]:
        return False
    return True


def aplicar_muestra(ficheros, filtros):
    """Devuelve una muestra aleatoria segun el modo, o la lista tal cual."""
    total = len(ficheros)
    if not total or not filtros["azar_modo"]:
        return list(ficheros)
    if filtros["azar_modo"] == "numero":
        cuantos = min(filtros["azar_valor"], total)
    else:
        # Con porcentaje se redondea hacia arriba: un 10 % de 3 ficheros saca
        # 1, no 0. Una muestra vacia no le sirve a nadie.
        cuantos = min(total, max(1, int(math.ceil(total * filtros["azar_valor"] / 100.0))))
    return random.sample(list(ficheros), cuantos)


def leer_filtros(escrito):
    """Valida lo escrito en el dialogo de filtros: (filtros, '') o (None, error)."""
    try:
        minimo, maximo = leer_numero(escrito.get("min_kb")), leer_numero(escrito.get("max_kb"))
        if not all(v is None or math.isfinite(v) for v in (minimo, maximo)):
            raise ValueError
    except ValueError:
        return None, tx("filtros.error_tamano")
    if (minimo is not None and minimo < 0) or (maximo is not None and maximo < 0):
        return None, tx("filtros.error_negativo")
    if minimo is not None and maximo is not None and minimo > maximo:
        return None, tx("filtros.error_orden")

    modo, valor = escrito.get("azar_modo") or "", 0
    if modo:
        texto = str(escrito.get("azar_valor") or "").strip()
        if not (texto.isascii() and texto.isdigit()):
            return None, tx("filtros.error_entero")
        valor = int(texto)
        if modo == "numero" and valor < 1:
            return None, tx("filtros.error_uno")
        if modo == "porcentaje" and not 1 <= valor <= 100:
            return None, tx("filtros.error_porcentaje")
    return normalizar_filtros({"min_kb": minimo, "max_kb": maximo,
                               "contiene": escrito.get("contiene"),
                               "azar_modo": modo, "azar_valor": valor}), ""
