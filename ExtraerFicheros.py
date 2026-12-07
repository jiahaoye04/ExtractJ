#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
ExtraerFicheros
===============

Copia de forma recursiva los ficheros de una o varias carpetas de origen a una
unica carpeta destino plana (sin estructura de subcarpetas). Cada carpeta de
origen lleva su propio juego de extensiones y sus propios filtros (tamano,
texto en el nombre y muestra aleatoria), ademas del filtro global de nombre.
Opcionalmente conserva una copia de los ficheros de las ultimas extracciones.

Ademas puede ACTUALIZAR una carpeta de referencia: localiza el original de cada
fichero (por su package si es Java, por nombre si no) y sustituye las copias
que hayan cambiado.

Y al reves, puede DEVOLVER AL ORIGEN los cambios hechos en una carpeta de
copias: cada extraccion deja un registro con el original y la huella de cada
fichero, asi se sabe que se ha tocado y en que lado. Las diferencias se ven
linea a linea, y los originales sobrescritos se guardan un tiempo para poder
deshacer.

Todo pasa en una sola ventana: cada funcion es una pantalla que se apila sobre
la principal (ver Pantalla y Aplicacion.mostrar_pantalla).

Solo usa la biblioteca estandar de Python (tkinter incluido).
"""

import contextlib
import csv
import difflib
import filecmp
import hashlib
import json
import math
import os
import queue
import random
import re
import shutil
import stat
import subprocess
import sys
import threading
import time
import tkinter as tk
import unicodedata
import zipfile
import zlib
from datetime import datetime
from tkinter import filedialog, font as tkfont, messagebox, simpledialog, ttk

# ---------------------------------------------------------------------------
# Constantes
# ---------------------------------------------------------------------------

TITULO = "Extraer Ficheros"
VERSION = "3.0.0"
FICHERO_CONFIG = "config.json"
VERSION_CONFIG = 5

MAX_HISTORIAL = 200
TOPE_RECIENTES = 10          # maximo que admite el contador de la interfaz
RECIENTES_POR_DEFECTO = 3
GUARDADOS_POR_DEFECTO = 3    # nunca mas que recientes

# Copias de los ficheros de las ultimas extracciones.
NOMBRE_ALMACEN = "Extracciones guardadas"
# Fichero que ExtractJ deja dentro de cada copia guardada. Ademas de listar el
# contenido, es la firma que autoriza a borrarla: sin el, el borrado
# automatico no toca la carpeta, aunque el config apunte a ella.
MARCADOR_GUARDADO = "_contenido_extractj.json"
FIRMA_PROGRAMA = "ExtractJ"

# Actualizar carpeta.
# Registro que ExtractJ deja en la carpeta actualizada con el original de cada
# fichero: la segunda vez ya no hace falta buscar nada.
REGISTRO_ORIGENES = "_origenes_extractj.json"
# Contenido de cada fichero de texto la ultima vez que copia y original fueron
# iguales. Con el se distingue lo que has cambiado tu de lo que ha cambiado el
# original. Va junto al registro y la clave es el nombre del fichero.
FICHERO_BASE = "_base_extractj.zip"
MAX_BYTES_TEXTO = 2 * 1024 * 1024     # por encima, ni base ni comparacion directa
SUFIJO_TEMPORAL = ".extractj_tmp"     # escritura atomica: temporal y renombrar
PREFIJO_CONSTANTE = "Constante"
NOMBRE_CONSTANTE_DEFECTO = PREFIJO_CONSTANTE + "JAVA"
# Devolver al origen. Los originales que se sobrescriben se guardan en esta
# subcarpeta del almacen y se limpian con lo primero que se cumpla: una
# antiguedad en dias o un numero maximo de devoluciones.
CARPETA_DEVOLUCIONES = "_devoluciones"
# Lo que se sustituye al extraer encima de una carpeta que ya existia va a esta
# otra, con el mismo limite de dias y de numero.
CARPETA_SUSTITUIDOS = "_sustituidos"
SUBCARPETA_ANTES_DESHACER = "_antes_de_deshacer"
DIAS_DEVOLUCION_DEFECTO = 7
MAX_DEVOLUCIONES_DEFECTO = 10
TOPE_DIAS_DEVOLUCION = 365
TOPE_DEVOLUCIONES = 100

# Ficheros de la carpeta que nunca se intentan actualizar.
FICHEROS_PROPIOS = {REGISTRO_ORIGENES.lower(), MARCADOR_GUARDADO.lower(),
                    FICHERO_BASE.lower()}
FICHEROS_IGNORADOS = FICHEROS_PROPIOS | {"desktop.ini", "thumbs.db", ".ds_store"}
# Tipos de entrada del historial, para filtrar y exportar.
TIPOS_HISTORIAL = [
    ("", "Todos"),
    ("extraccion", "Extracciones"),
    ("actualizacion", "Actualizaciones"),
    ("devolucion", "Devoluciones"),
    ("deshacer", "Deshacer"),
]

# Lo que Windows ejecutaria con 'Abrir'. Los scripts se abren para editarlos; los
# programas, ni eso.
EXTENSIONES_SCRIPT = {".js", ".jse", ".vbs", ".vbe", ".wsf", ".wsh", ".hta", ".bat",
                      ".cmd", ".ps1", ".psm1", ".py", ".pyw", ".sh", ".reg", ".inf"}
EXTENSIONES_PROGRAMA = {".exe", ".com", ".scr", ".pif", ".msi", ".msp", ".jar", ".cpl",
                        ".msc", ".lnk", ".url", ".application", ".appref-ms"}

# Carpetas que no se recorren al buscar por nombre: control de versiones,
# configuracion del IDE y salidas de compilacion. En build/classes de Eclipse
# hay copias de .properties y .xml que darian falsos "varios candidatos".
# A los Java no les afecta: se localizan por package, sin recorrer nada.
DIRS_IGNORADOS = {".git", ".svn", ".hg", ".idea", ".settings", ".metadata",
                  "node_modules", "bin", "build", "target", "out", "classes"}

# Estados de cada fichero en la vista previa: (etiqueta, etiqueta de color).
ESTADOS = {
    "cambiado": ("Cambiado", "cambiado"),
    "igual": ("Igual", "igual"),
    "actualizado": ("Actualizado", "igual"),
    "varios": ("Varios candidatos", "aviso"),
    "no_encontrado": ("No encontrado", "error"),
    "error": ("Error al leer", "error"),
}
# Estados al devolver al origen. Los MARCABLES son los que se pueden enviar;
# solo 'cambiado' sale marcado de serie.
ESTADOS_DEVOLVER = {
    "cambiado": ("Cambiado", "cambiado"),
    "igual": ("Igual", "igual"),
    "devuelto": ("Devuelto", "igual"),
    "conflicto": ("Conflicto", "aviso"),
    "sin_referencia": ("Sin referencia", "aviso"),
    "origen_nuevo": ("Cambio el original", "igual"),
    "no_registrado": ("No registrado", "igual"),
    "varios": ("Varios candidatos", "aviso"),
    "no_encontrado": ("No encontrado", "error"),
    "error": ("Error al leer", "error"),
}
MARCABLES_DEVOLVER = {"cambiado", "conflicto", "sin_referencia"}
EXPLICACION_DEVOLVER = {
    "cambiado": "Solo ha cambiado la copia: se puede devolver sin riesgo.",
    "conflicto": "Han cambiado la copia Y el original. Si lo devuelves, se pierde "
                 "lo del original (queda en la copia de seguridad).",
    "sin_referencia": "No hay registro de como era al extraerlo: no se sabe si el "
                      "original ha cambiado por su lado.",
    "origen_nuevo": "Solo ha cambiado el original: no hay nada que devolver.",
    "no_registrado": "No viene de la extraccion (nuevo o renombrado): se ignora.",
    "igual": "La copia y el original son iguales: no hay nada que devolver.",
    "devuelto": "Devuelto en esta sesion. Se puede deshacer desde el historial.",
    "varios": "Hay varios originales posibles: doble clic para elegir el bueno.",
    "no_encontrado": "No se encuentra el original: doble clic para indicarlo a mano.",
    "error": "No se ha podido leer la copia o el original.",
}

VIAS = {
    "registro": "Registro",
    "package": "Package",
    "nombre": "Nombre",
    "elegido": "Elegido a mano",
    "": "",
}

# Orden de los estados en las tablas: por importancia, no alfabetico. Arriba, lo
# que pide una decision; abajo, lo que no tiene nada que hacer.
ORDEN_ESTADOS = ["conflicto", "cambiado", "sin_referencia", "varios", "no_encontrado",
                 "error", "devuelto", "actualizado", "origen_nuevo", "no_registrado",
                 "igual"]

# Pestanas de las tablas: (clave, etiqueta, estados). None = no depende del
# estado: 'todos' son todos y 'marcados', los que tienen la casilla puesta.
_PROBLEMAS = ("varios", "no_encontrado", "error")
GRUPOS_DEVOLVER = [
    ("todos", "Todos", None),
    ("marcados", "Marcados", None),
    ("pendientes", "Para devolver", ("cambiado", "conflicto", "sin_referencia")),
    ("hechos", "Devueltos", ("devuelto",)),
    ("sin_cambios", "Sin cambios", ("igual", "origen_nuevo", "no_registrado")),
    ("problemas", "Problemas", _PROBLEMAS),
]
GRUPOS_ACTUALIZAR = [
    ("todos", "Todos", None),
    ("marcados", "Marcados", None),
    ("pendientes", "Para actualizar", ("cambiado",)),
    ("hechos", "Actualizados", ("actualizado",)),
    ("sin_cambios", "Sin cambios", ("igual",)),
    ("problemas", "Problemas", _PROBLEMAS),
]

# La ventana se ajusta al contenido hasta este porcentaje del alto de pantalla.
FRACCION_ALTO_MAX = 0.80
ANCHO_INICIAL = 1120
ANCHO_MINIMO = 940
ALTO_MINIMO = 460

# Filas visibles como maximo en cada panel antes de que aparezca su scroll.
FILAS_MAX_ORIGEN = 8
FILAS_MAX_FAVORITOS = 12
ALTO_MINIMO_PANEL = 60
PAD_FILA = 3                 # separacion vertical entre tarjetas

PREFIJO_CARPETA = "Copia"
SUFIJO_MIXTO = "MIXTO"
SUFIJO_TODO = "TODO"
MARCA_EXTENSION = "{EXT}"    # en un nombre propio, se cambia por el sufijo
NOMBRES_RESERVADOS = ({"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
                      | {d + n for d in ("COM", "LPT") for n in "123456789\u00b9\u00b2\u00b3"})
TEXTO_TODOS = "todos los tipos"

# La extension global se escribe en las lineas este tiempo despues de la
# ultima tecla. Letra a letra, escribir '.cs' pasaria por '.c' (valida) y
# podria llevarse un '.c' que la linea tuviera escrito a mano.
MS_APLICAR_GLOBAL = 500

FUENTE = "Segoe UI"
FUENTE_CODIGO = "Consolas"

# Temas. "sistema" sigue al de Windows; los otros dos lo fuerzan.
TEMAS = [
    ("sistema", "Sistema"),
    ("claro", "Claro"),
    ("oscuro", "Oscuro"),
]
SEGUNDOS_VIGILAR_SISTEMA = 3

PALETAS = {
    "claro": {
        "fondo": "#f2f2f2",
        "tarjeta": "#ffffff",
        "borde": "#d6d6d6",
        "texto": "#1e1e1e",
        "suave": "#6b6b6b",
        "muy_suave": "#9a9a9a",
        "estado": "#444444",
        "filtro": "#1f6fb2",        # resumen de filtros cuando hay alguno
        "estrella_on": "#e8a800",
        "estrella_off": "#a0a0a0",
        "ayuda_fondo": "#ffffe6",
        "ayuda_texto": "#222222",
        "campo": "#ffffff",
        "campo_borde": "#bdbdbd",
        "campo_off": "#ececec",
        "boton": "#e4e4e4",
        "boton_activo": "#d8d8d8",
        "boton_pulsado": "#c9c9c9",
        "boton_borde": "#b8b8b8",
        "acento": "#2f7fd1",
        "acento_activo": "#2770bb",
        "acento_texto": "#ffffff",
        # Boton de ejecucion (Extraer, Actualizar). En claro es el acento tal cual.
        "principal": "#2f7fd1",
        "principal_activo": "#2770bb",
        "principal_pulsado": "#235f9e",
        "principal_texto": "#ffffff",
        "seleccion": "#cfe3f7",
        "seleccion_texto": "#1e1e1e",
        "canal": "#e2e2e2",         # fondo de barras de progreso y scroll
        "desactivado": "#a3a3a3",
        "aviso": "#9a6700",
        "error": "#b3261e",
        # Panel de diferencias: fondo de cada tipo de linea y, mas fuerte, el
        # trozo que cambia dentro de una linea.
        "dif_borrada": "#fbdfdc",
        "dif_anadida": "#daf2dd",
        "dif_cambiada": "#fdf1d0",
        "dif_trozo": "#f4cb6a",
        "dif_hueco": "#e8e8e8",
        # Franja de aviso encima de una tabla (otra rama de git).
        "franja": "#fdf1d0",
        "franja_texto": "#6b4700",
    },
    # Gris carbon, no negro puro: el negro absoluto cansa y hace que los
    # bordes de las tarjetas se pierdan. Las tarjetas van un punto mas
    # claras que el fondo, que es lo que en oscuro marca la profundidad.
    "oscuro": {
        "fondo": "#1f2124",
        "tarjeta": "#2a2d31",
        "borde": "#3b3f45",
        "texto": "#e7e7e7",
        "suave": "#a4a9b0",
        "muy_suave": "#7b8189",
        "estado": "#c9c9c9",
        "filtro": "#74b8ff",
        "estrella_on": "#f2c14e",
        "estrella_off": "#6c727a",
        "ayuda_fondo": "#34373c",
        "ayuda_texto": "#eeeeee",
        "campo": "#17191b",
        "campo_borde": "#464a51",
        "campo_off": "#232528",
        "boton": "#353940",
        "boton_activo": "#3f444b",
        "boton_pulsado": "#4a4f57",
        "boton_borde": "#4b5058",
        "acento": "#3d8ee0",
        "acento_activo": "#4a9aea",
        "acento_texto": "#ffffff",
        # Sobre fondo oscuro el mismo azul destaca mucho mas que en claro: el
        # boton de ejecucion va en un azul apagado y se aclara al pasar por
        # encima. Sigue distinguiendose de los botones grises, sin gritar.
        "principal": "#2b4a6b",
        "principal_activo": "#33587f",
        "principal_pulsado": "#26425f",
        "principal_texto": "#dce7f3",
        "seleccion": "#2d5a8a",
        "seleccion_texto": "#ffffff",
        "canal": "#2a2d31",
        "desactivado": "#6a7078",
        "aviso": "#e3b341",
        "error": "#ff8a80",
        "dif_borrada": "#4d2c2e",
        "dif_anadida": "#25432d",
        "dif_cambiada": "#423820",
        "dif_trozo": "#7d6420",
        "dif_hueco": "#222427",
        "franja": "#423820",
        "franja_texto": "#f0cf7d",
    },
}

# Paleta ACTIVA. Se modifica en sitio al cambiar de tema, asi que todo lo que
# lea de aqui al crearse (tarjetas, ayudas, dialogos) sale ya con el tema
# bueno, y lo ya creado se repinta desde Aplicacion._aplicar_tema.
P = dict(PALETAS["claro"])

# Modos del filtro global de nombre. La clave es lo que se guarda en config.
MODOS_FILTRO = [
    ("contiene", "Contiene"),
    ("empieza", "Empieza por"),
    ("termina", "Termina por"),
]

# Modos de la muestra aleatoria por carpeta.
MODOS_AZAR = [
    ("", "Todos los ficheros"),
    ("numero", "Numero fijo al azar"),
    ("porcentaje", "Porcentaje al azar"),
]

# Lista blanca de extensiones admitidas. Si la extension escrita no esta aqui,
# se considera invalida y no se lanza la extraccion.
EXTENSIONES_VALIDAS = {
    # Codigo fuente
    ".java", ".py", ".pyw", ".c", ".h", ".cpp", ".cc", ".hpp", ".cs", ".go",
    ".rs", ".rb", ".php", ".pl", ".lua", ".swift", ".kt", ".kts", ".scala",
    ".groovy", ".dart", ".r", ".m", ".vb", ".pas", ".asm", ".sql", ".ps1",
    ".sh", ".bat", ".cmd", ".js", ".jsx", ".ts", ".tsx", ".vue", ".css",
    ".scss", ".sass", ".less", ".html", ".htm", ".jsp", ".asp", ".aspx",
    # Datos y configuracion
    ".json", ".xml", ".yaml", ".yml", ".ini", ".cfg", ".conf", ".properties",
    ".toml", ".env", ".csv", ".tsv", ".log", ".md", ".rst", ".txt",
    # Documentos
    ".pdf", ".doc", ".docx", ".odt", ".rtf", ".xls", ".xlsx", ".ods",
    ".ppt", ".pptx", ".odp", ".epub", ".tex",
    # Imagenes
    ".png", ".jpg", ".jpeg", ".gif", ".bmp", ".svg", ".webp", ".ico", ".tif",
    ".tiff", ".psd", ".ai",
    # Audio y video
    ".mp3", ".wav", ".ogg", ".flac", ".aac", ".m4a", ".mp4", ".avi", ".mkv",
    ".mov", ".wmv", ".webm",
    # Comprimidos y binarios
    ".zip", ".rar", ".7z", ".tar", ".gz", ".bz2", ".xz", ".iso", ".jar",
    ".war", ".ear", ".dll", ".exe", ".so", ".bin", ".class", ".o", ".a",
    ".db", ".sqlite", ".bak",
    # Fuentes tipograficas
    ".ttf", ".otf", ".woff", ".woff2",
}


# ---------------------------------------------------------------------------
# Utilidades generales
# ---------------------------------------------------------------------------

def directorio_programa():
    """Devuelve la carpeta donde reside el programa (compatible con PyInstaller)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def normalizar_extension(texto):
    """Pasa 'java', '.JAVA', ' *.java ' a '.java'. Devuelve '' si no hay nada."""
    ext = (texto or "").strip().lower()
    if not ext:
        return ""
    if ext.startswith("*"):
        ext = ext[1:]
    if not ext.startswith("."):
        ext = "." + ext
    return ext


def trocear_extensiones(texto):
    """Parte '.java, .jsp css' en piezas sueltas, sin normalizar todavia."""
    bruto = (texto or "").replace(",", " ").replace(";", " ")
    return [pieza for pieza in bruto.split() if pieza]


def parsear_extensiones(texto):
    """Devuelve (lista_valida, lista_invalida) a partir de un campo de texto.

    La lista valida va normalizada, en minusculas y sin repetidos, conservando
    el orden en que se escribieron. La invalida guarda el texto tal cual lo
    escribio el usuario, para poder decirle exactamente que pieza falla.
    """
    validas = []
    invalidas = []
    for pieza in trocear_extensiones(texto):
        ext = normalizar_extension(pieza)
        if ext and ext in EXTENSIONES_VALIDAS:
            if ext not in validas:
                validas.append(ext)
        else:
            invalidas.append(pieza)
    return validas, invalidas


def formatear_extensiones(extensiones):
    """['.java', '.jsp'] -> '.java .jsp'."""
    return " ".join(extensiones)


def sufijo_extension(rutas):
    """Lo que va detras de 'Copia' en el nombre automatico.

    Una linea SIN extensiones extrae todos los tipos. Si todas son asi, sale
    'TODO'; si se mezclan con lineas que si tienen, 'MIXTO'. Si todas
    comparten una unica extension, 'JAVA' y similares.
    """
    listas = [r.get("extensiones", []) for r in rutas]
    if not listas:
        return SUFIJO_MIXTO
    if all(not exts for exts in listas):
        return SUFIJO_TODO
    if any(not exts for exts in listas):
        return SUFIJO_MIXTO
    unicas = sorted({ext for exts in listas for ext in exts})
    if len(unicas) == 1:
        return unicas[0].lstrip(".").upper()
    return SUFIJO_MIXTO


def nombre_carpeta_destino(rutas, personalizado=""):
    """Nombre de la carpeta de extraccion. Sin nombre propio, el automatico
    ('CopiaJAVA'); con el, se sustituye {EXT} por ese mismo sufijo."""
    personalizado = (personalizado or "").lstrip()
    if not personalizado:
        return PREFIJO_CARPETA + sufijo_extension(rutas)
    return re.sub(re.escape(MARCA_EXTENSION), sufijo_extension(rutas), personalizado,
                  flags=re.I)


def error_nombre_carpeta(nombre):
    """Por que no vale un nombre de carpeta en Windows, o '' si vale. El vacio
    vale: es el automatico. Se comprueba ya con {EXT} sustituido."""
    nombre = (nombre or "").lstrip()
    if not nombre:
        return ""
    prohibidos = sorted({c for c in nombre if c in '\\/:*?"<>|'})
    if prohibidos:
        return "El nombre de carpeta no puede llevar  %s" % " ".join(prohibidos)
    if any(ord(c) < 32 for c in nombre):
        return "El nombre de carpeta lleva caracteres no validos"
    if nombre in (".", ".."):
        return "'%s' no es un nombre de carpeta" % nombre
    if nombre[-1] in " .":
        return "El nombre de carpeta no puede acabar en espacio ni en punto"
    if nombre.split(".")[0].rstrip().upper() in NOMBRES_RESERVADOS:
        return "'%s' es un nombre reservado de Windows" % nombre
    if len(nombre) > 200:
        return "El nombre de carpeta es demasiado largo"
    return ""


def sustituir_global(texto_linea, viejas, nuevas):
    """Cambia en el campo de una linea las extensiones de la global anterior
    por las de la global nueva, respetando lo que la linea tenga suyo.

    Lo que hay escrito se conserva tal cual, incluso piezas invalidas: si la
    linea tiene un error, que lo siga teniendo y el aviso al extraer lo diga.
    Cualquier pieza igual a una extension de la global anterior cuenta como
    puesta por la global y se quita.
    """
    viejas = set(viejas)
    piezas = [pieza for pieza in trocear_extensiones(texto_linea)
              if normalizar_extension(pieza) not in viejas]
    presentes = {normalizar_extension(pieza) for pieza in piezas}
    for ext in nuevas:
        if ext not in presentes:
            piezas.append(ext)
            presentes.add(ext)
    return " ".join(piezas)


def acortar(ruta, maximo=58):
    """Recorta una ruta larga por el centro para que quepa en la interfaz."""
    if len(ruta) <= maximo:
        return ruta
    mitad = (maximo - 3) // 2
    return ruta[:mitad] + "..." + ruta[-mitad:]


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


def abrir_carpeta(ruta):
    """Abre una carpeta en el explorador del sistema. Devuelve True si va bien.

    En Windows basta con os.startfile, que es biblioteca estandar. Los otros
    dos casos estan por si algun dia esto se ejecuta fuera de Windows.
    """
    if not ruta or not os.path.isdir(ruta):
        return False
    try:
        if hasattr(os, "startfile"):          # Windows
            os.startfile(ruta)                # noqa: S606
        elif sys.platform == "darwin":        # macOS
            subprocess.Popen(["open", ruta])
        else:                                 # Linux y similares
            subprocess.Popen(["xdg-open", ruta])
        return True
    except (OSError, ValueError):
        return False


def mostrar_en_carpeta(ruta):
    """Abre el explorador con el fichero (o la carpeta) ya seleccionado."""
    if os.name == "nt" and os.path.exists(ruta):
        try:
            # Como texto y no como lista: explorer no entiende las comillas que
            # pone subprocess alrededor de '/select,...'. Y siempre sale con
            # codigo 1, asi que no hay nada que comprobar despues.
            subprocess.Popen('explorer /select,"%s"' % os.path.normpath(ruta))
            return True
        except OSError:
            pass
    return abrir_carpeta(os.path.dirname(ruta))


def abrir_ruta(ruta):
    """Abre un fichero con su programa, o una carpeta. True si va bien.

    Abrir es para LEER: un .js o un .bat con doble clic se ejecutan, asi que los
    scripts se abren para editar y los ejecutables solo se ensenan en su carpeta.
    """
    if os.path.isdir(ruta):
        return abrir_carpeta(ruta)
    if not os.path.isfile(ruta):
        return False
    extension = os.path.splitext(ruta)[1].lower()
    if extension in EXTENSIONES_PROGRAMA:
        return mostrar_en_carpeta(ruta)
    try:
        if not hasattr(os, "startfile"):
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", ruta])
        elif extension in EXTENSIONES_SCRIPT:
            try:
                os.startfile(ruta, "edit")        # noqa: S606
            except OSError:
                subprocess.Popen(["notepad.exe", ruta])
        else:
            try:
                os.startfile(ruta)                # noqa: S606
            except OSError:
                # Sin programa asociado (.java, .jsp...): que Windows pregunte.
                subprocess.Popen('rundll32.exe shell32.dll,OpenAs_RunDLL %s' % ruta)
        return True
    except (OSError, ValueError):
        return False


def normalizar_ruta(ruta):
    return os.path.normcase(os.path.normpath(ruta))


def esta_dentro(ruta, carpeta):
    """True si 'ruta' es 'carpeta' o cuelga de ella."""
    ruta, carpeta = normalizar_ruta(ruta), normalizar_ruta(carpeta)
    return ruta == carpeta or ruta.startswith(carpeta.rstrip(os.sep) + os.sep)


def almacen_por_defecto():
    return os.path.join(directorio_programa(), NOMBRE_ALMACEN)


def formatear_tamano(octetos):
    try:
        octetos = int(octetos)
    except (TypeError, ValueError):
        return ""
    if octetos < 1024:
        return "%d B" % octetos
    if octetos < 1024 * 1024:
        return "%.1f KB" % (octetos / 1024.0)
    return "%.1f MB" % (octetos / (1024.0 * 1024.0))


def leer_contenido_guardado(carpeta):
    """El marcador de una copia guardada, o None si no esta o no es nuestro."""
    try:
        with open(os.path.join(carpeta, MARCADOR_GUARDADO), "r", encoding="utf-8") as f:
            datos = json.load(f)
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(datos, dict) or datos.get("programa") != FIRMA_PROGRAMA:
        return None
    return datos


def borrar_carpeta_guardada(carpeta):
    """Borra una copia guardada SOLO si lleva el marcador de ExtractJ.

    Es la unica funcion que borra copias. La comprobacion del marcador es la
    red de seguridad: un config editado a mano, o una ruta que apunte a otra
    cosa, nunca acaba en un rmtree de algo que no haya creado el programa.
    """
    if not carpeta or leer_contenido_guardado(carpeta) is None:
        return False
    shutil.rmtree(carpeta, ignore_errors=True)
    return True


# ---------------------------------------------------------------------------
# Actualizar carpeta: localizar el original de cada fichero
# ---------------------------------------------------------------------------

_PATRON_PACKAGE = re.compile(
    rb"^\s*package\s+([A-Za-z_$][\w$]*(?:\s*\.\s*[A-Za-z_$][\w$]*)*)\s*;", re.M)


def leer_package(ruta):
    """Devuelve el package de un .java ('com.ejemplo.app'), '' si no declara
    ninguno (paquete por defecto) o None si no se puede leer.

    Se trabaja en bytes y solo con los primeros 64 KB: el package siempre va
    arriba, y asi da igual que el fichero este en UTF-8 o en Windows-1252.
    Antes se quitan los comentarios: es muy habitual que la cabecera de
    copyright vaya en un bloque /** ... */ justo encima de la linea del package.
    """
    try:
        with open(ruta, "rb") as fichero:
            datos = fichero.read(64 * 1024)
    except OSError:
        return None
    datos = re.sub(rb"/\*.*?\*/", b" ", datos, flags=re.S)
    datos = re.sub(rb"//[^\n]*", b"", datos)
    encontrado = _PATRON_PACKAGE.search(datos)
    if not encontrado:
        return ""
    return re.sub(rb"\s", b"", encontrado.group(1)).decode("ascii", "replace")


@contextlib.contextmanager
def escritura_atomica(ruta):
    """Abre un temporal junto a 'ruta' y, si todo va bien, lo renombra encima.
    Si algo falla a medias, el fichero de antes sigue intacto."""
    temporal = ruta + SUFIJO_TEMPORAL
    try:
        with open(temporal, "wb") as fichero:
            yield fichero
        os.replace(temporal, ruta)
    except BaseException:
        try:
            os.remove(temporal)
        except OSError:
            pass
        raise


def leer_registro_completo(carpeta):
    """El registro de la carpeta como dict, o None si no hay o no es nuestro.

    origenes     = {nombre del fichero: ruta original}
    huellas      = {nombre del fichero: sha1 del contenido la ultima vez que copia
                    y original fueron iguales}. Es la referencia que permite saber
                    si ha cambiado la copia, el original o los dos. El formato 1
                    (de la 2.1) no la trae: se lee con huellas vacias.
    ramas        = {nombre del fichero: rama de git del original en ese momento}
    preexistente = True si la carpeta no la creo ExtractJ, False si la creo, None
                   si el registro es anterior a la 3.0 y no lo dice.
    """
    try:
        with open(os.path.join(carpeta, REGISTRO_ORIGENES), "r", encoding="utf-8") as f:
            datos = json.load(f)
    except (OSError, ValueError, TypeError):
        return None
    if not isinstance(datos, dict) or datos.get("programa") != FIRMA_PROGRAMA:
        return None
    registro = {}
    for clave in ("origenes", "huellas", "ramas"):
        bruto = datos.get(clave)
        registro[clave] = {str(k): str(v) for k, v in bruto.items() if k and v} \
            if isinstance(bruto, dict) else {}
    preexistente = datos.get("carpeta_preexistente")
    registro["preexistente"] = preexistente if isinstance(preexistente, bool) else None
    return registro


def leer_registro(carpeta):
    """(origenes, huellas) del registro de la carpeta, o None si no hay."""
    registro = leer_registro_completo(carpeta)
    return (registro["origenes"], registro["huellas"]) if registro else None


def leer_registro_origenes(carpeta):
    """{nombre del fichero: ruta original} guardado en la carpeta. {} si no hay."""
    registro = leer_registro(carpeta)
    return registro[0] if registro else {}


def es_nombre_automatico(nombre):
    """True para CopiaJAVA, CopiaMIXTO, CopiaTODO... Hasta la 2.2, las unicas
    carpetas que creaba una extraccion."""
    nombre = nombre.upper()
    if not nombre.startswith(PREFIJO_CARPETA.upper()):
        return False
    sufijo = nombre[len(PREFIJO_CARPETA):]
    return sufijo in (SUFIJO_MIXTO, SUFIJO_TODO) or "." + sufijo.lower() in EXTENSIONES_VALIDAS


def es_preexistente(carpeta):
    """True si la carpeta la habia hecho el usuario: ExtractJ no la vacia nunca.

    Manda lo que diga el registro. Sin registro legible, es del usuario. Un
    registro anterior a la 3.0 no lo dice, y no basta con que exista: Actualizar
    y Devolver tambien lo dejan en carpetas hechas a mano (la Constante). Ahi
    solo se da por creada por ExtractJ si lleva un nombre automatico. Ante la
    duda, no se borra.
    """
    registro = leer_registro_completo(carpeta)
    if registro is None:
        return True
    if registro["preexistente"] is not None:
        return registro["preexistente"]
    return not es_nombre_automatico(nombre_carpeta(carpeta))


def escribir_registro_origenes(carpeta, origenes, huellas=None, ramas=None,
                               preexistente=None):
    """Escribe el registro. Lo que no se indica se conserva: las huellas y las
    ramas de los ficheros que siguen en 'origenes', y de quien es la carpeta."""
    if preexistente is None:
        preexistente = es_preexistente(carpeta)
    if huellas is None or ramas is None:
        previo = leer_registro_completo(carpeta) or {"huellas": {}, "ramas": {}}
        huellas = previo["huellas"] if huellas is None else huellas
        ramas = previo["ramas"] if ramas is None else ramas

    def ordenado(valores):
        return dict(sorted(((k, v) for k, v in valores.items() if k in origenes and v),
                           key=lambda par: par[0].lower()))

    datos = json.dumps({
        "programa": FIRMA_PROGRAMA,
        "version": 3,
        "actualizado": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "carpeta_preexistente": bool(preexistente),
        "origenes": ordenado(origenes),
        "huellas": ordenado(huellas),
        "ramas": ordenado(ramas),
    }, indent=2, ensure_ascii=False)
    with escritura_atomica(os.path.join(carpeta, REGISTRO_ORIGENES)) as f:
        f.write(datos.encode("utf-8"))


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


def huella_fichero(ruta):
    """sha1 del contenido, o None si no se puede leer."""
    h = hashlib.sha1()
    try:
        with open(ruta, "rb") as fichero:
            while True:
                bloque = fichero.read(1024 * 1024)
                if not bloque:
                    break
                h.update(bloque)
    except OSError:
        return None
    return h.hexdigest()


def copiar_con_huella(origen, destino):
    """Como shutil.copy2, pero calcula el sha1 en la misma lectura. Devuelve
    la huella. Lanza OSError si falla la copia."""
    h = hashlib.sha1()
    with open(origen, "rb") as entrada, open(destino, "wb") as salida:
        while True:
            bloque = entrada.read(1024 * 1024)
            if not bloque:
                break
            h.update(bloque)
            salida.write(bloque)
    try:
        shutil.copystat(origen, destino)
    except OSError:
        pass                      # las fechas no son imprescindibles
    return h.hexdigest()


def decodificar_texto(datos):
    """El texto de unos bytes, o None si es binario. Primero UTF-8 (con o sin
    BOM) y, si no cuadra, cp1252, que es lo habitual en proyectos viejos."""
    if b"\0" in datos[:8192]:
        return None
    for codificacion in ("utf-8-sig", "cp1252"):
        try:
            return datos.decode(codificacion)
        except UnicodeDecodeError:
            pass
    return None


def leer_texto_pequeno(ruta):
    """Los bytes de un fichero si es texto y no pasa de MAX_BYTES_TEXTO."""
    try:
        with open(ruta, "rb") as fichero:
            datos = fichero.read(MAX_BYTES_TEXTO + 1)
    except OSError:
        return None
    if len(datos) > MAX_BYTES_TEXTO or decodificar_texto(datos) is None:
        return None
    return datos


def leer_base(carpeta, nombre, huella):
    """Los bytes del texto base de un fichero, o None si no hay.

    Solo vale si coincide con la huella del registro: si la carpeta la ha
    tocado despues una version anterior a la 3.0, el registro avanza y la base
    no, y comparar con una base vieja enganaria."""
    try:
        with zipfile.ZipFile(os.path.join(carpeta, FICHERO_BASE)) as z:
            datos = z.read(nombre)
    except (OSError, KeyError, zipfile.BadZipFile, zlib.error, RuntimeError,
            NotImplementedError, EOFError):
        return None
    return datos if hashlib.sha1(datos).hexdigest() == huella else None


def actualizar_base(carpeta, rutas, conservar=True):
    """Pone al dia el texto base de una carpeta de copias.

    rutas = {nombre en la carpeta: fichero del que leer el contenido}. Lo que
    no es texto, o es demasiado grande, se queda sin entrada (y si tenia una
    vieja, se quita). Con 'conservar' se mantienen las de los demas ficheros.
    Lanza OSError si no se puede escribir; la base anterior queda como estaba.
    """
    destino = os.path.join(carpeta, FICHERO_BASE)
    if not rutas and conservar:
        return
    previa = None
    if conservar and os.path.isfile(destino):
        try:
            previa = zipfile.ZipFile(destino)
        except (OSError, zipfile.BadZipFile):
            previa = None                # estropeada: se empieza de cero
    try:
        with escritura_atomica(destino) as fichero:
            with zipfile.ZipFile(fichero, "w", zipfile.ZIP_DEFLATED) as nueva:
                for nombre in (previa.namelist() if previa else ()):
                    if nombre in rutas:
                        continue
                    try:
                        nueva.writestr(nombre, previa.read(nombre))
                    except (zipfile.BadZipFile, zlib.error, EOFError):
                        pass
                for nombre in sorted(rutas, key=str.lower):
                    datos = leer_texto_pequeno(rutas[nombre])
                    if datos is not None:
                        nueva.writestr(nombre, datos)
            if previa:
                previa.close()           # en Windows no se renombra encima abierto
    finally:
        if previa:
            previa.close()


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


def ficheros_de_carpeta(carpeta):
    """Ficheros que cuelgan directamente de la carpeta, sin subcarpetas ni los
    ficheros propios de ExtractJ. Lanza OSError si no se puede leer."""
    nombres = []
    for nombre in os.listdir(carpeta):
        if nombre.lower() in FICHEROS_IGNORADOS or nombre.endswith(SUFIJO_TEMPORAL):
            continue
        if os.path.isfile(os.path.join(carpeta, nombre)):
            nombres.append(nombre)
    return sorted(nombres, key=str.lower)


def _sin_repetidos(rutas):
    vistas = set()
    limpias = []
    for ruta in rutas:
        clave = normalizar_ruta(ruta)
        if clave not in vistas:
            vistas.add(clave)
            limpias.append(os.path.normpath(ruta))
    return limpias


class AnalisisCancelado(Exception):
    """El usuario ha salido de la pantalla: el hilo deja lo que este haciendo."""


def comprobar_cancelado(cancelar):
    """'cancelar' es una funcion sin argumentos (Event.is_set) o None."""
    if cancelar is not None and cancelar():
        raise AnalisisCancelado()


def indexar_por_nombre(raices, nombres, excluir, avisar=None, cancelar=None):
    """Recorre las raices UNA vez y apunta donde esta cada nombre buscado.

    Solo se guardan los nombres que interesan (en minusculas), asi el indice
    ocupa poco aunque las raices tengan miles de ficheros. 'excluir' son
    carpetas que no hay que mirar: la propia carpeta que se actualiza y el
    almacen de copias, por si cuelgan de una raiz.
    """
    buscados = {n.lower() for n in nombres}
    excluidas = {normalizar_ruta(e) for e in excluir if e}
    indice = {}
    for raiz in raices:
        if avisar:
            avisar("Buscando por nombre en " + acortar(raiz, 60) + "...")
        for carpeta, subcarpetas, ficheros in os.walk(raiz):
            comprobar_cancelado(cancelar)
            subcarpetas[:] = [
                d for d in subcarpetas
                if d.lower() not in DIRS_IGNORADOS
                and normalizar_ruta(os.path.join(carpeta, d)) not in excluidas]
            for nombre in ficheros:
                clave = nombre.lower()
                if clave in buscados:
                    indice.setdefault(clave, []).append(os.path.join(carpeta, nombre))
    return indice


def anotar_ramas(filas, carpeta):
    """Pone en cada fila la rama apuntada al extraer ('rama') y la que tiene
    ahora el repositorio de su original ('rama_actual')."""
    registro = leer_registro_completo(carpeta)
    ramas = registro["ramas"] if registro else {}
    cache = {}
    for fila in filas:
        original = fila["origen"] or fila.get("perdido")
        fila["rama"] = ramas.get(fila["nombre"], "")
        fila["rama_actual"] = rama_git(os.path.dirname(original), cache) if original else ""
    return filas


def en_otra_rama(fila):
    """True si se sabe la rama de las dos veces y no es la misma."""
    return bool(fila.get("rama") and fila.get("rama_actual")
                and fila["rama"] != fila["rama_actual"])


def aviso_ramas(filas):
    """Texto de la franja de aviso, o '' si todo sigue en su rama."""
    cambios = {}
    for fila in filas:
        if en_otra_rama(fila):
            clave = (fila["rama"], fila["rama_actual"])
            cambios[clave] = cambios.get(clave, 0) + 1
    if not cambios:
        return ""
    varios = len(cambios) > 1 or sum(cambios.values()) < len(filas)
    lineas = []
    for (antes, ahora), cuantos in sorted(cambios.items(), key=lambda c: -c[1]):
        linea = "Extrajiste en '%s' y ahora el repo esta en '%s'" % (antes, ahora)
        lineas.append(linea + "  (%d de %d ficheros)" % (cuantos, len(filas))
                      if varios else linea)
    if len(lineas) > 3:
        lineas = lineas[:3] + ["... y %d cambios de rama mas" % (len(lineas) - 3)]
    return "\n".join(lineas)


def estado_frente_a(local, origen):
    """'igual', 'cambiado' o 'error' comparando el CONTENIDO, no la fecha."""
    try:
        return "igual" if filecmp.cmp(local, origen, shallow=False) else "cambiado"
    except OSError:
        return "error"


def analizar_carpeta(carpeta, raices, excluir=(), avisar=None, cancelar=None,
                     nombres=None):
    """Localiza el original de cada fichero de la carpeta y lo compara.

    Orden de busqueda por fichero:
      1. El registro que dejo una actualizacion anterior, si el original
         sigue existiendo.
      2. Si es .java: raiz + package + nombre, probado en cada raiz.
      3. Por nombre en todas las raices (indice construido una sola vez).
    Devuelve una lista de dicts, uno por fichero. Con 'nombres', solo esos.
    """
    registro = leer_registro_origenes(carpeta)
    nombres = ficheros_de_carpeta(carpeta) if nombres is None else nombres
    propia = normalizar_ruta(carpeta)

    filas = []
    pendientes = []
    for nombre in nombres:
        comprobar_cancelado(cancelar)
        local = os.path.join(carpeta, nombre)
        fila = {"nombre": nombre, "local": local, "candidatos": [], "origen": None,
                "via": "", "estado": "no_encontrado", "marcado": False}

        registrado = registro.get(nombre)
        if registrado and os.path.isfile(registrado):
            fila["candidatos"], fila["via"] = [os.path.normpath(registrado)], "registro"
        elif nombre.lower().endswith(".java"):
            paquete = leer_package(local)
            if paquete is not None:
                relativa = paquete.replace(".", os.sep)
                encontrados = [os.path.join(r, relativa, nombre) for r in raices]
                encontrados = [c for c in encontrados if os.path.isfile(c)]
                if encontrados:
                    fila["candidatos"], fila["via"] = _sin_repetidos(encontrados), "package"

        if not fila["candidatos"]:
            pendientes.append(fila)
        filas.append(fila)

    # Lo que no ha salido por registro ni por package, por nombre.
    if pendientes:
        indice = indexar_por_nombre(raices, [f["nombre"] for f in pendientes],
                                    list(excluir) + [carpeta], avisar, cancelar)
        for fila in pendientes:
            encontrados = [c for c in indice.get(fila["nombre"].lower(), [])
                           if normalizar_ruta(os.path.dirname(c)) != propia]
            if encontrados:
                fila["candidatos"], fila["via"] = _sin_repetidos(encontrados), "nombre"

    if avisar:
        avisar("Comparando contenidos...")
    for fila in filas:
        comprobar_cancelado(cancelar)
        resolver_fila(fila)
    return anotar_ramas(filas, carpeta)


def resolver_fila(fila, origen=None):
    """Fija el estado de una fila segun sus candidatos (o el origen elegido)."""
    if origen:
        fila["origen"] = os.path.normpath(origen)
    elif len(fila["candidatos"]) == 1:
        fila["origen"] = fila["candidatos"][0]
    else:
        fila["origen"] = None

    if fila["origen"]:
        fila["estado"] = estado_frente_a(fila["local"], fila["origen"])
    elif fila["candidatos"]:
        fila["estado"] = "varios"
    else:
        fila["estado"] = "no_encontrado"
    fila["marcado"] = fila["estado"] == "cambiado"
    return fila


# ---------------------------------------------------------------------------
# Tablas de revision: orden y pestanas
# ---------------------------------------------------------------------------

def texto_orden(texto):
    """Clave para ordenar texto sin distinguir mayusculas ni tildes."""
    plano = unicodedata.normalize("NFD", str(texto or ""))
    return "".join(c for c in plano if not unicodedata.combining(c)).casefold()


def ordenar_filas(filas, columna, inverso=False):
    """Copia ordenada de las filas. El desempate es siempre el nombre del
    fichero, de la A a la Z, tambien con el orden invertido."""
    def clave(fila):
        if columna == "estado":
            estado = fila["estado"]
            return ORDEN_ESTADOS.index(estado) if estado in ORDEN_ESTADOS \
                else len(ORDEN_ESTADOS)
        if columna == "carpeta":
            return texto_orden(nombre_carpeta(fila.get("carpeta", "")))
        if columna == "via":
            return texto_orden(VIAS.get(fila.get("via", ""), ""))
        if columna == "origen":
            # Sin original van juntas al final: su texto es un aviso, no una ruta.
            return (0 if fila.get("origen") else 1, texto_orden(fila.get("origen")))
        return texto_orden(fila["nombre"])

    ordenadas = sorted(filas, key=lambda f: texto_orden(f["nombre"]))
    ordenadas.sort(key=clave, reverse=bool(inverso))      # sort es estable
    return ordenadas


def fila_en_grupo(fila, clave, grupos):
    if clave == "todos":
        return True
    if clave == "marcados":
        return bool(fila.get("marcado"))
    estados = next(e for c, _, e in grupos if c == clave)
    return fila["estado"] in estados


def contar_grupos(filas, grupos):
    """{clave de pestana: cuantas filas tiene}."""
    return {clave: sum(1 for f in filas if fila_en_grupo(f, clave, grupos))
            for clave, _, _ in grupos}


# ---------------------------------------------------------------------------
# Diferencias lado a lado
# ---------------------------------------------------------------------------
#
# Todo esto es calculo puro, sin interfaz: corre en un hilo. El resultado es una
# lista de filas ya alineadas, una por renglon del panel:
#   (tipo, numero izq, texto izq, numero der, texto der, trozos izq, trozos der)
# tipo: 'igual', 'cambiada', 'borrada' (solo a la izquierda) o 'anadida' (solo a
# la derecha). Donde no hay linea, numero y texto son None. Los trozos son
# parejas (inicio, fin) de lo que cambia dentro de la linea.

_PATRON_LINEA = re.compile(r"([^\r\n]*)(\r\n|\r|\n|$)")
_PATRON_PIEZA = re.compile(r"\w+|\s+|[^\w\s]")
_NOMBRE_SALTO = {"\r\n": " [CRLF]", "\n": " [LF]", "\r": " [CR]", "": " [sin salto final]"}

# Por encima de esto se renuncia a afinar, para no tardar segundos.
MAX_LINEAS_SIN_ATAJOS = 4000         # SequenceMatcher sin autojunk
MAX_PAREJAS_AFINADAS = 600           # emparejar por parecido en un bloque
MAX_LARGO_AFINADO = 4000             # detalle por palabras dentro de una linea

TEXTO_SOLO_ESPACIOS = "Solo cambian espacios o finales de linea"
TEXTO_SOLO_CODIFICACION = "El texto es el mismo: solo cambia la codificacion del fichero"
TEXTO_IDENTICOS = "Son iguales"
TEXTO_BINARIO = "Fichero binario: no se puede comparar"


def partir_lineas(texto):
    """[(linea, salto)] conservando que salto lleva cada una. No se usa
    splitlines porque corta tambien por caracteres que no son saltos."""
    lineas = [m.groups() for m in _PATRON_LINEA.finditer(texto)]
    if lineas and lineas[-1] == ("", ""):
        lineas.pop()                     # tras el ultimo salto no hay linea
    return lineas


def linea_sin_espacios(linea):
    """La linea como la ve 'Ignorar espacios': sin los del final y con los
    repetidos (o tabuladores) reducidos a uno."""
    return re.sub(r"\s+", " ", linea).rstrip()


def opcodes_lineas(a, b):
    """Como SequenceMatcher.get_opcodes, quitando antes lo comun del principio
    y del final, que en un fichero retocado es casi todo."""
    inicio, tope = 0, min(len(a), len(b))
    while inicio < tope and a[inicio] == b[inicio]:
        inicio += 1
    fin = 0
    while fin < tope - inicio and a[len(a) - 1 - fin] == b[len(b) - 1 - fin]:
        fin += 1
    medio_a, medio_b = a[inicio:len(a) - fin], b[inicio:len(b) - fin]
    opcodes = [("equal", 0, inicio, 0, inicio)] if inicio else []
    if medio_a or medio_b:
        # autojunk ignora las lineas muy repetidas (llaves, blancos) y alinea
        # peor; solo se deja para ficheros enormes, donde sin el tarda mucho.
        comparador = difflib.SequenceMatcher(
            None, medio_a, medio_b,
            autojunk=max(len(medio_a), len(medio_b)) > MAX_LINEAS_SIN_ATAJOS)
        opcodes.extend((t, i1 + inicio, i2 + inicio, j1 + inicio, j2 + inicio)
                       for t, i1, i2, j1, j2 in comparador.get_opcodes())
    if fin:
        opcodes.append(("equal", len(a) - fin, len(a), len(b) - fin, len(b)))
    return opcodes


def emparejar_bloque(a, b):
    """Parejas (i, j) de un bloque sustituido; None en el lado que no tiene.

    Con las mismas lineas en los dos lados, una a una. Si no, se buscan las que
    mas se parecen: cambiar una linea y anadir otra encima no debe pintar las
    dos como si no tuvieran nada que ver.
    """
    n, m = len(a), len(b)
    if n != m and n * m <= MAX_PAREJAS_AFINADAS:
        parecido = [[0.0] * m for _ in range(n)]
        for i in range(n):
            for j in range(m):
                valor = difflib.SequenceMatcher(None, a[i][:200], b[j][:200],
                                                autojunk=False).ratio()
                parecido[i][j] = valor if valor >= 0.4 else 0.0
        mejor = [[0.0] * (m + 1) for _ in range(n + 1)]
        for i in range(n - 1, -1, -1):
            for j in range(m - 1, -1, -1):
                mejor[i][j] = max(mejor[i + 1][j], mejor[i][j + 1],
                                  mejor[i + 1][j + 1] + parecido[i][j])
        if mejor[0][0] > 0:
            parejas, i, j = [], 0, 0
            while i < n and j < m:
                if parecido[i][j] and mejor[i][j] == mejor[i + 1][j + 1] + parecido[i][j]:
                    parejas.append((i, j))
                    i, j = i + 1, j + 1
                elif mejor[i][j] == mejor[i + 1][j]:
                    parejas.append((i, None))
                    i += 1
                else:
                    parejas.append((None, j))
                    j += 1
            parejas.extend((k, None) for k in range(i, n))
            parejas.extend((None, k) for k in range(j, m))
            return parejas
    return [(k if k < n else None, k if k < m else None) for k in range(max(n, m))]


def _unir_trozos(trozos):
    unidos = []
    for inicio, fin in trozos:
        if inicio == fin:
            continue
        if unidos and unidos[-1][1] == inicio:
            unidos[-1] = (unidos[-1][0], fin)
        else:
            unidos.append((inicio, fin))
    return tuple(unidos)


def trozos_cambiados(izq, der, ignorar_espacios):
    """Que parte de cada linea cambia, por palabras: (trozos izq, trozos der)."""
    if max(len(izq), len(der)) > MAX_LARGO_AFINADO:
        # Lineas kilometricas (js minificado): desde donde empiezan a diferir
        # hasta donde vuelven a coincidir.
        inicio, tope = 0, min(len(izq), len(der))
        while inicio < tope and izq[inicio] == der[inicio]:
            inicio += 1
        fin = 0
        while fin < tope - inicio and izq[-1 - fin] == der[-1 - fin]:
            fin += 1
        return (_unir_trozos([(inicio, len(izq) - fin)]),
                _unir_trozos([(inicio, len(der) - fin)]))

    piezas_i, piezas_d = _PATRON_PIEZA.findall(izq), _PATRON_PIEZA.findall(der)

    def claves(piezas):
        if not ignorar_espacios:
            return piezas
        return [" " if pieza.isspace() else pieza for pieza in piezas]

    def posiciones(piezas):
        lugares, total = [0], 0
        for pieza in piezas:
            total += len(pieza)
            lugares.append(total)
        return lugares

    pos_i, pos_d = posiciones(piezas_i), posiciones(piezas_d)
    trozos_i, trozos_d = [], []
    comparador = difflib.SequenceMatcher(None, claves(piezas_i), claves(piezas_d),
                                         autojunk=False)
    for tipo, i1, i2, j1, j2 in comparador.get_opcodes():
        if tipo != "equal":
            trozos_i.append((pos_i[i1], pos_i[i2]))
            trozos_d.append((pos_d[j1], pos_d[j2]))
    if ignorar_espacios:                 # los espacios del final no cuentan
        trozos_i = [t for t in trozos_i if izq[t[0]:t[1]].strip() or izq[t[1]:].strip()]
        trozos_d = [t for t in trozos_d if der[t[0]:t[1]].strip() or der[t[1]:].strip()]
    return _unir_trozos(trozos_i), _unir_trozos(trozos_d)


def construir_filas(texto_izq, texto_der, ignorar_espacios=True):
    """Las filas alineadas de los dos textos."""
    izq, der = partir_lineas(texto_izq), partir_lineas(texto_der)
    if ignorar_espacios:
        claves_i = [linea_sin_espacios(t) for t, _ in izq]
        claves_d = [linea_sin_espacios(t) for t, _ in der]
    else:
        claves_i = [t + s for t, s in izq]
        claves_d = [t + s for t, s in der]

    filas = []
    for tipo, i1, i2, j1, j2 in opcodes_lineas(claves_i, claves_d):
        if tipo == "equal":
            filas.extend(("igual", i + 1, izq[i][0], j + 1, der[j][0], (), ())
                         for i, j in zip(range(i1, i2), range(j1, j2)))
            continue
        for i, j in emparejar_bloque(claves_i[i1:i2], claves_d[j1:j2]):
            if j is None:
                filas.append(("borrada", i1 + i + 1, izq[i1 + i][0], None, None, (), ()))
            elif i is None:
                filas.append(("anadida", None, None, j1 + j + 1, der[j1 + j][0], (), ()))
            else:
                (t_i, s_i), (t_d, s_d) = izq[i1 + i], der[j1 + j]
                if claves_i[i1 + i] == claves_d[j1 + j]:
                    filas.append(("igual", i1 + i + 1, t_i, j1 + j + 1, t_d, (), ()))
                    continue
                trozos_i, trozos_d = trozos_cambiados(t_i, t_d, ignorar_espacios)
                if not ignorar_espacios and s_i != s_d:
                    # El salto no se ve: se escribe al final de la linea.
                    for texto, salto, trozos in ((t_i, s_i, "i"), (t_d, s_d, "d")):
                        nota = _NOMBRE_SALTO[salto]
                        extra = ((len(texto), len(texto) + len(nota)),)
                        if trozos == "i":
                            t_i, trozos_i = texto + nota, trozos_i + extra
                        else:
                            t_d, trozos_d = texto + nota, trozos_d + extra
                filas.append(("cambiada", i1 + i + 1, t_i, j1 + j + 1, t_d,
                              trozos_i, trozos_d))
    return filas


def bloques_de_filas(filas):
    """Posicion de la primera fila de cada bloque de cambios seguidos."""
    bloques, dentro = [], False
    for indice, fila in enumerate(filas):
        if fila[0] == "igual":
            dentro = False
        elif not dentro:
            bloques.append(indice)
            dentro = True
    return bloques


def contar_cambios(filas):
    """(anadidas, borradas). Una linea cambiada cuenta en los dos, como en git."""
    anadidas = sum(1 for f in filas if f[0] in ("anadida", "cambiada"))
    borradas = sum(1 for f in filas if f[0] in ("borrada", "cambiada"))
    return anadidas, borradas


def _leer_fuente(fuente):
    """Los bytes de una ruta (str) o los propios bytes."""
    if isinstance(fuente, bytes):
        return fuente
    with open(fuente, "rb") as fichero:
        return fichero.read()


def comparar_fuentes(izquierda, derecha, ignorar_espacios=True, forzar=False):
    """Compara dos ficheros (rutas o bytes). Devuelve un dict:

        {"filas": [...], "nota": str}        nota: si no hay diferencias, por que
        {"mensaje": str, "forzar": bool}     no se ha comparado; con 'forzar',
                                             se puede pedir igualmente
    """
    try:
        if not forzar:
            for fuente in (izquierda, derecha):
                octetos = len(fuente) if isinstance(fuente, bytes) else os.path.getsize(fuente)
                if octetos > MAX_BYTES_TEXTO:
                    return {"mensaje": "Fichero grande (%s): no se compara solo"
                                       % formatear_tamano(octetos), "forzar": True}
        bytes_i, bytes_d = _leer_fuente(izquierda), _leer_fuente(derecha)
    except OSError as error:
        return {"mensaje": "No se ha podido leer: %s" % error, "forzar": False}

    texto_i, texto_d = decodificar_texto(bytes_i), decodificar_texto(bytes_d)
    if texto_i is None or texto_d is None:
        return {"mensaje": TEXTO_BINARIO, "forzar": False}

    filas = construir_filas(texto_i, texto_d, ignorar_espacios)
    nota = ""
    if not bloques_de_filas(filas):
        if bytes_i == bytes_d:
            nota = TEXTO_IDENTICOS
        elif texto_i == texto_d:
            nota = TEXTO_SOLO_CODIFICACION
        else:
            nota = TEXTO_SOLO_ESPACIOS
    return {"filas": filas, "nota": nota}


def firma_fichero(ruta):
    """(fecha, tamano), para saber si hay que volver a comparar."""
    try:
        datos = os.stat(ruta)
        return datos.st_mtime_ns, datos.st_size
    except (OSError, TypeError, ValueError):
        return None


# ---------------------------------------------------------------------------
# Devolver al origen
# ---------------------------------------------------------------------------

def estado_devolucion(local_h, origen_h, base_h):
    """Decide el estado de un fichero a partir de tres huellas.

    local_h  = la copia ahora;  origen_h = el original ahora;
    base_h   = como eran los dos la ultima vez que coincidieron (None si la
               carpeta no trae registro de la extraccion).
    """
    if local_h is None or origen_h is None:
        return "error"
    if local_h == origen_h:
        return "igual"
    if not base_h:
        return "sin_referencia"
    if origen_h == base_h:
        return "cambiado"          # solo se ha tocado la copia
    if local_h == base_h:
        return "origen_nuevo"      # solo se ha tocado el original
    return "conflicto"             # los dos


def evaluar_devolucion(fila):
    """Rellena huellas y estado de una fila que ya tiene 'origen'."""
    fila["h_local"] = huella_fichero(fila["local"])
    fila["h_origen"] = huella_fichero(fila["origen"]) if fila["origen"] else None
    if not fila["origen"]:
        fila["estado"] = "varios" if fila["candidatos"] else "no_encontrado"
    else:
        fila["estado"] = estado_devolucion(fila["h_local"], fila["h_origen"],
                                           fila.get("base"))
    fila["marcado"] = fila["estado"] == "cambiado"
    return fila


def analizar_devolucion(carpeta, raices, excluir=(), avisar=None, cancelar=None):
    """Filas de 'Devolver al origen' para UNA carpeta de copias.

    Si la carpeta trae registro (toda extraccion de la 2.2 lo deja, y las
    actualizaciones tambien), manda el registro: lo que no este en el es un
    fichero nuevo o renombrado y se ignora. Si no trae, se busca igual que en
    Actualizar carpeta y, como no hay referencia, nada sale marcado.

    En una carpeta que ya existia (la Constante), lo que no esta en el registro
    no es nuevo: ya estaba antes de extraer encima. Esos tambien se buscan.
    """
    registro = leer_registro(carpeta)
    if registro and registro[0]:
        origenes, huellas = registro
        filas = []
        for nombre in ficheros_de_carpeta(carpeta):
            comprobar_cancelado(cancelar)
            fila = {"nombre": nombre, "local": os.path.join(carpeta, nombre),
                    "carpeta": carpeta, "candidatos": [], "origen": None,
                    "via": "registro", "base": huellas.get(nombre),
                    "estado": "no_registrado", "marcado": False}
            origen = origenes.get(nombre)
            if origen:
                if os.path.isfile(origen):
                    fila["origen"] = os.path.normpath(origen)
                    fila["candidatos"] = [fila["origen"]]
                else:
                    fila["perdido"] = origen
                evaluar_devolucion(fila)
            filas.append(fila)
        sueltos = [f["nombre"] for f in filas if f["estado"] == "no_registrado"]
        if sueltos and raices and es_preexistente(carpeta):
            hallados = {}
            for fila in analizar_carpeta(carpeta, raices, excluir, avisar, cancelar,
                                         sueltos):
                if fila["candidatos"]:
                    fila["carpeta"], fila["base"] = carpeta, None
                    hallados[fila["nombre"]] = evaluar_devolucion(fila)
            filas = [hallados.get(f["nombre"], f) for f in filas]
        if avisar:
            avisar("Comparando contenidos...")
        return anotar_ramas(filas, carpeta)

    filas = analizar_carpeta(carpeta, raices, excluir, avisar, cancelar)
    for fila in filas:
        comprobar_cancelado(cancelar)
        fila["carpeta"] = carpeta
        fila["base"] = None
        evaluar_devolucion(fila)
    return filas


def copias_de_seguridad(almacen, subcarpeta, tipo):
    """[(marca de tiempo, carpeta)] de las copias de un tipo, mas nuevas
    primero. Solo cuentan las que llevan el marcador de ExtractJ."""
    base = os.path.join(almacen, subcarpeta)
    try:
        nombres = os.listdir(base)
    except OSError:
        return []
    lista = []
    for nombre in nombres:
        carpeta = os.path.join(base, nombre)
        datos = leer_contenido_guardado(carpeta) if os.path.isdir(carpeta) else None
        if not datos or datos.get("tipo") != tipo:
            continue
        try:
            marca = float(datos.get("marca_tiempo") or 0)
        except (TypeError, ValueError):
            marca = 0.0
        lista.append((marca, carpeta))
    lista.sort(reverse=True)
    return lista


def devoluciones_sobrantes(almacen, dias, maximo, ahora=None):
    """Las copias de seguridad que ya no caben: mas viejas que 'dias' o mas alla
    de las 'maximo' mas recientes de su tipo. Lo primero que se cumpla. Cuentan
    por separado las devoluciones y lo sustituido al extraer encima."""
    ahora = time.time() if ahora is None else ahora
    limite = ahora - dias * 86400
    sobrantes = []
    for subcarpeta, tipo in ((CARPETA_DEVOLUCIONES, "devolucion"),
                             (CARPETA_SUSTITUIDOS, "sustitucion")):
        for indice, (marca, carpeta) in enumerate(
                copias_de_seguridad(almacen, subcarpeta, tipo)):
            if indice >= maximo or marca < limite:
                sobrantes.append(carpeta)
    return sobrantes


def limpiar_devoluciones(almacen, dias, maximo):
    """Borra las copias sobrantes. Solo toca carpetas con marcador."""
    borradas = 0
    for carpeta in devoluciones_sobrantes(almacen, dias, maximo):
        if borrar_carpeta_guardada(carpeta):
            borradas += 1
    return borradas


def nombre_unico(carpeta, nombre, usados):
    """'Foo.java', 'Foo_2.java'... sin repetir dentro de 'usados' (minusculas)."""
    base, ext = os.path.splitext(nombre)
    candidato, contador = nombre, 2
    while candidato.lower() in usados or os.path.exists(os.path.join(carpeta, candidato)):
        candidato = "%s_%d%s" % (base, contador, ext)
        contador += 1
    usados.add(candidato.lower())
    return candidato


def cambios_sin_devolver(carpeta, cancelar=None):
    """Lo que se perderia al borrar una carpeta de copias.

    Devuelve (cambiados, nuevos): ficheros del registro cuya copia ya no es
    como se extrajo (y tampoco igual al original), y ficheros que no vienen
    de la extraccion. Sin registro con huellas no se puede saber: (0, 0).
    """
    registro = leer_registro(carpeta)
    if not registro or not registro[1]:
        return 0, 0
    origenes, huellas = registro
    cambiados, nuevos = 0, 0
    try:
        nombres = ficheros_de_carpeta(carpeta)
    except OSError:
        return 0, 0
    for nombre in nombres:
        comprobar_cancelado(cancelar)
        if nombre not in origenes:
            nuevos += 1
            continue
        base = huellas.get(nombre)
        if not base:
            continue
        local = os.path.join(carpeta, nombre)
        if huella_fichero(local) == base:
            continue
        origen = origenes[nombre]
        try:
            if os.path.isfile(origen) and filecmp.cmp(local, origen, shallow=False):
                continue
        except OSError:
            pass
        cambiados += 1
    return cambiados, nuevos


def firma_carpeta(carpeta):
    """(fecha mas reciente, numero de ficheros, tamano total), registro incluido.
    Si no cambia, no hace falta volver a leer el contenido. None si no existe."""
    reciente = cuantos = octetos = 0
    try:
        with os.scandir(carpeta) as entradas:
            for entrada in entradas:
                if entrada.is_file():
                    datos = entrada.stat()
                    reciente = max(reciente, datos.st_mtime_ns)
                    cuantos += 1
                    octetos += datos.st_size
    except OSError:
        return None
    return reciente, cuantos, octetos


# ---------------------------------------------------------------------------
# Extraer encima de una carpeta que ya existia
# ---------------------------------------------------------------------------

def nombres_de_extraccion(ficheros):
    """[(ruta original, nombre en la carpeta plana)]. Si dos originales se
    llaman igual, el segundo pasa a ser Foo_1.java."""
    usados = set()
    pares = []
    for ruta in ficheros:
        nombre = os.path.basename(ruta)
        base, ext = os.path.splitext(nombre)
        candidato, contador = nombre, 1
        while candidato.lower() in usados:
            candidato = "%s_%d%s" % (base, contador, ext)
            contador += 1
        usados.add(candidato.lower())
        pares.append((ruta, candidato))
    return pares


def planificar_encima(ficheros, destino):
    """Que hacer con cada fichero al extraer en una carpeta que no se vacia.

    Devuelve dicts {origen, nombre, accion}, con accion:
      copiar     no hay nada con ese nombre
      identico   ya esta, con el mismo contenido (lleva su 'huella')
      colision   ya hay otro distinto: lo decide el usuario, que lo cambia por
                 'sustituir' o 'mantener'
      imposible  hay una carpeta con ese nombre
    Si el nombre solo cambia en mayusculas, para Windows es el mismo fichero:
    se usa el que ya tiene.
    """
    existentes = {n.lower(): n for n in os.listdir(destino)}
    plan = []
    for origen, nombre in nombres_de_extraccion(ficheros):
        item = {"origen": origen, "nombre": existentes.get(nombre.lower(), nombre),
                "accion": "copiar"}
        local = os.path.join(destino, item["nombre"])
        if os.path.isdir(local):
            item["accion"] = "imposible"
        elif os.path.lexists(local):
            item["accion"] = "colision"
            try:
                if filecmp.cmp(origen, local, shallow=False):
                    item["huella"] = huella_fichero(local)
                    if item["huella"]:
                        item["accion"] = "identico"
            except OSError:
                pass
        plan.append(item)
    return plan


def quitar_fichero(ruta):
    """os.remove que tambien puede con los de solo lectura."""
    try:
        os.remove(ruta)
    except PermissionError:
        os.chmod(ruta, stat.S_IWRITE)
        os.remove(ruta)


def carpeta_nueva(base, nombre):
    """Crea base/nombre (o nombre_2, nombre_3...) y devuelve su ruta."""
    carpeta = os.path.join(base, nombre)
    sufijo = 2
    while os.path.exists(carpeta):
        carpeta = os.path.join(base, "%s_%d" % (nombre, sufijo))
        sufijo += 1
    os.makedirs(carpeta)
    return carpeta


def guardar_sustituidos(items, destino, almacen, cancelar=None):
    """Copia al almacen lo que se va a sustituir en 'destino' y apunta en cada
    item la huella de lo guardado ('previa'). Devuelve la carpeta. Si falla (o
    se cancela) no deja nada a medias."""
    ahora = datetime.now()
    carpeta = carpeta_nueva(
        os.path.join(almacen, CARPETA_SUSTITUIDOS),
        "%s_%s" % (ahora.strftime("%Y-%m-%d_%H-%M-%S"), nombre_carpeta(destino)))
    try:
        ficheros = []
        for item in items:
            comprobar_cancelado(cancelar)
            guardado = os.path.join(carpeta, item["nombre"])
            item["previa"] = copiar_con_huella(os.path.join(destino, item["nombre"]),
                                               guardado)
            ficheros.append({"nombre": item["nombre"], "origen": item["origen"],
                             "copia": os.path.join(destino, item["nombre"]),
                             "bytes": os.path.getsize(guardado)})
        with open(os.path.join(carpeta, MARCADOR_GUARDADO), "w", encoding="utf-8") as f:
            json.dump({
                "programa": FIRMA_PROGRAMA,
                "version": 1,
                "tipo": "sustitucion",
                "fecha": ahora.strftime("%d/%m/%Y %H:%M:%S"),
                "marca_tiempo": time.mktime(ahora.timetuple()),
                "carpeta_actualizada": destino,
                "rutas": [],
                "ficheros": ficheros,
            }, f, indent=2, ensure_ascii=False)
    except BaseException:
        shutil.rmtree(carpeta, ignore_errors=True)
        raise
    return carpeta


def extraer_encima(plan, destino, almacen, cancelar=None, avisar=None):
    """Ejecuta un plan ya decidido, sin vaciar la carpeta.

    Primero se guarda todo lo que se va a sustituir; si no se puede, no se toca
    nada. Cada fichero se copia a un temporal y se renombra, asi nunca hay uno a
    medio escribir. Si se cancela, o salta algo inesperado, se borra lo creado y
    se restaura lo sustituido. El registro y la base se escriben al final, asi
    que hasta entonces siguen como estaban.

    Devuelve un dict con las listas de items 'nuevos', 'sustituidos',
    'identicos', 'mantenidos' y 'fallidos', la 'copia' de lo sustituido ('' si no
    hay), 'cancelado', 'sin_restaurar' (nombres) y 'error_registro'.
    """
    por_accion = {}
    for item in plan:
        por_accion.setdefault(item["accion"], []).append(item)
    resultado = {"nuevos": [], "sustituidos": [], "copia": "", "cancelado": False,
                 "identicos": por_accion.get("identico", []),
                 "mantenidos": por_accion.get("mantener", []),
                 "fallidos": list(por_accion.get("imposible", [])),
                 "sin_restaurar": [], "error_registro": None}
    sustituir = por_accion.get("sustituir", [])
    cache = {}
    for item in plan:
        item["rama"] = rama_git(os.path.dirname(item["origen"]), cache)
    try:
        if sustituir:
            if avisar:
                avisar(0, "lo que se va a sustituir")
            resultado["copia"] = guardar_sustituidos(sustituir, destino, almacen, cancelar)
        for indice, item in enumerate(plan, start=1):
            comprobar_cancelado(cancelar)
            if item["accion"] in ("copiar", "sustituir"):
                _extraer_item(item, destino, resultado)
            if avisar:
                avisar(indice, item["nombre"])
        comprobar_cancelado(cancelar)
    except BaseException as error:
        _deshacer_encima(destino, resultado)
        if isinstance(error, AnalisisCancelado):
            resultado["cancelado"] = True
            return resultado
        if resultado["sin_restaurar"]:
            raise OSError("%s\n\nAdemas, no se ha podido dejar como estaba: %s.\nLa version "
                          "anterior de lo sustituido esta en:\n%s" % (
                              error, ", ".join(resultado["sin_restaurar"][:10]),
                              resultado["copia"] or "(no se habia sustituido nada)"))
        raise

    if resultado["copia"] and not resultado["sustituidos"]:
        borrar_carpeta_guardada(resultado["copia"])
        resultado["copia"] = ""

    # Registro y base: se suman a lo que hubiera.
    registro = leer_registro_completo(destino) or {"origenes": {}, "huellas": {}, "ramas": {}}
    origenes, huellas, ramas = (registro["origenes"], registro["huellas"],
                                registro["ramas"])
    bases = {}
    for item in resultado["nuevos"] + resultado["sustituidos"] + resultado["identicos"]:
        nombre = item["nombre"]
        origenes[nombre], huellas[nombre] = item["origen"], item["huella"]
        ramas[nombre] = item["rama"]
        bases[nombre] = os.path.join(destino, nombre)
    for item in resultado["mantenidos"]:
        # No se ha tocado, asi que lo que hubiera apuntado sigue valiendo. Si no
        # habia nada, al menos ya se sabe de donde viene.
        origenes.setdefault(item["nombre"], item["origen"])
    try:
        escribir_registro_origenes(destino, origenes, huellas, ramas, preexistente=True)
        actualizar_base(destino, bases)
    except OSError as error:
        resultado["error_registro"] = str(error)
    return resultado


def _extraer_item(item, destino, resultado):
    final = os.path.join(destino, item["nombre"])
    temporal = final + SUFIJO_TEMPORAL
    try:
        item["huella"] = copiar_con_huella(item["origen"], temporal)
        if item["accion"] == "copiar":
            if os.path.lexists(final):
                raise OSError("ha aparecido mientras se copiaba")
            os.rename(temporal, final)
            resultado["nuevos"].append(item)
        else:
            if huella_fichero(final) != item["previa"]:
                raise OSError("ha cambiado mientras se copiaba")
            os.replace(temporal, final)
            resultado["sustituidos"].append(item)
    except OSError:
        resultado["fallidos"].append(item)
    finally:
        if os.path.lexists(temporal):
            try:
                quitar_fichero(temporal)
            except OSError:
                pass


def _deshacer_encima(destino, resultado):
    """Deja la carpeta como estaba antes de extraer encima."""
    for item in resultado["nuevos"]:
        try:
            quitar_fichero(os.path.join(destino, item["nombre"]))
        except FileNotFoundError:
            pass
        except OSError:
            resultado["sin_restaurar"].append(item["nombre"])
    perdidos = False
    for item in resultado["sustituidos"]:
        final = os.path.join(destino, item["nombre"])
        temporal = final + SUFIJO_TEMPORAL
        try:
            shutil.copy2(os.path.join(resultado["copia"], item["nombre"]), temporal)
            os.replace(temporal, final)
        except OSError:
            perdidos = True
            resultado["sin_restaurar"].append(item["nombre"])
    if resultado["copia"] and not perdidos:
        borrar_carpeta_guardada(resultado["copia"])
        resultado["copia"] = ""


def tipo_historial(entrada):
    """'extraccion', 'actualizacion', 'devolucion' o 'deshacer'."""
    tipo = entrada.get("tipo")
    if tipo in ("devolucion", "deshacer", "actualizacion"):
        return tipo
    if entrada.get("extension") == "actualizacion":
        return "actualizacion"
    return "extraccion"


def leer_fecha(texto):
    """'3/12/2026' -> datetime. Vacio -> None. ValueError si no es fecha."""
    texto = (texto or "").strip()
    if not texto:
        return None
    for formato in ("%d/%m/%Y", "%d-%m-%Y", "%d/%m/%y"):
        try:
            return datetime.strptime(texto, formato)
        except ValueError:
            pass
    raise ValueError(texto)


def clave_reciente(grupo):
    """Identidad de una fila de Recientes: el tipo y el conjunto de carpetas.

    Una extraccion y una actualizacion de la misma carpeta son filas distintas.
    """
    return (grupo.get("tipo") or "extraccion", clave_rutas(grupo["rutas"]))


def tema_de_windows():
    """'oscuro' o 'claro' segun Configuracion > Personalizacion > Colores.

    Lee AppsUseLightTheme del registro con winreg (biblioteca estandar).
    Fuera de Windows, o si la clave no existe, se asume claro.
    """
    if sys.platform != "win32":
        return "claro"
    try:
        import winreg
        clave = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        try:
            valor, _ = winreg.QueryValueEx(clave, "AppsUseLightTheme")
        finally:
            winreg.CloseKey(clave)
        return "claro" if valor else "oscuro"
    except (OSError, ImportError):
        return "claro"


def pintar_barra_titulo(ventana, oscuro):
    """Oscurece (o aclara) la barra de titulo nativa en Windows 10/11.

    Tk no controla esa barra: es de Windows. Se le pide al gestor de ventanas
    con DwmSetWindowAttribute via ctypes (biblioteca estandar). El atributo es
    el 20 en Windows 11 y en Windows 10 desde 20H1; en builds anteriores era el
    19, por eso se prueban los dos. Despues hay que forzar un repintado del
    marco, o el cambio no se ve hasta que la ventana pierde el foco.
    """
    if sys.platform != "win32":
        return
    try:
        import ctypes
        ventana.update_idletasks()
        hwnd = ctypes.windll.user32.GetParent(ventana.winfo_id()) or ventana.winfo_id()
        valor = ctypes.c_int(1 if oscuro else 0)
        for atributo in (20, 19):
            resultado = ctypes.windll.dwmapi.DwmSetWindowAttribute(
                hwnd, atributo, ctypes.byref(valor), ctypes.sizeof(valor))
            if resultado == 0:
                break
        # SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED
        ctypes.windll.user32.SetWindowPos(hwnd, 0, 0, 0, 0, 0,
                                          0x0002 | 0x0001 | 0x0004 | 0x0020)
    except (AttributeError, OSError, tk.TclError):
        pass


def area_trabajo(ventana):
    """(izquierda, arriba, derecha, abajo) del monitor donde esta la ventana,
    sin la barra de tareas. Tk solo conoce el monitor principal; en Windows se
    pregunta al sistema por el que toca."""
    if sys.platform == "win32":
        try:
            import ctypes
            from ctypes import wintypes

            class InfoMonitor(ctypes.Structure):
                _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                            ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

            usuario = ctypes.WinDLL("user32")
            usuario.MonitorFromWindow.restype = ctypes.c_void_p
            usuario.MonitorFromWindow.argtypes = [ctypes.c_void_p, wintypes.DWORD]
            usuario.GetMonitorInfoW.argtypes = [ctypes.c_void_p, ctypes.c_void_p]
            # 2 = MONITOR_DEFAULTTONEAREST
            monitor = usuario.MonitorFromWindow(ventana.winfo_id(), 2)
            info = InfoMonitor()
            info.cbSize = ctypes.sizeof(InfoMonitor)
            if usuario.GetMonitorInfoW(monitor, ctypes.byref(info)):
                r = info.rcWork
                return r.left, r.top, r.right, r.bottom
        except (AttributeError, OSError, ValueError):
            pass
    return 0, 0, ventana.winfo_screenwidth(), ventana.winfo_screenheight()


def nombre_carpeta(ruta):
    """Ultimo tramo de una ruta, cortando por / y por \\ en cualquier sistema."""
    limpia = (ruta or "").rstrip("\\/")
    return re.split(r"[\\/]", limpia)[-1] or ruta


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


# ---------------------------------------------------------------------------
# Filtros por carpeta
# ---------------------------------------------------------------------------
#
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
    """'>= 10 KB · <= 500 KB · "cocina" · 10 al azar'. Vacio si no hay nada."""
    f = normalizar_filtros(filtros)
    piezas = []
    if f["min_kb"] is not None and f["max_kb"] is not None:
        piezas.append("%s-%s KB" % (formatear_numero(f["min_kb"]),
                                    formatear_numero(f["max_kb"])))
    elif f["min_kb"] is not None:
        piezas.append(">= %s KB" % formatear_numero(f["min_kb"]))
    elif f["max_kb"] is not None:
        piezas.append("<= %s KB" % formatear_numero(f["max_kb"]))
    if f["contiene"]:
        piezas.append('nombre con "%s"' % f["contiene"])
    if f["azar_modo"] == "numero":
        piezas.append("%d al azar" % f["azar_valor"])
    elif f["azar_modo"] == "porcentaje":
        piezas.append("%d %% al azar" % f["azar_valor"])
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


# ---------------------------------------------------------------------------
# Grupos de rutas (favoritos y recientes)
# ---------------------------------------------------------------------------

def copiar_entrada(entrada):
    """Copia profunda de una ruta de un grupo, para no compartir listas."""
    return {"ruta": entrada["ruta"],
            "extensiones": list(entrada.get("extensiones", [])),
            "filtros": normalizar_filtros(entrada.get("filtros")),
            "subcarpetas": bool(entrada.get("subcarpetas", True))}


def clave_rutas(rutas):
    """Identidad de un grupo: el CONJUNTO de rutas, sin mirar nada mas.

    Decide si guardar un favorito es una alta o una sobrescritura, y si un
    reciente nuevo sustituye a uno viejo.
    """
    return frozenset(normalizar_ruta(r["ruta"]) for r in rutas if r.get("ruta"))


def clave_completa(rutas, carpeta=""):
    """Identidad estricta: rutas, extensiones, filtros, subcarpetas Y nombre de
    la carpeta de extraccion. Enciende la estrella. None sin rutas."""
    piezas = []
    for entrada in rutas:
        if not entrada.get("ruta"):
            continue
        piezas.append((normalizar_ruta(entrada["ruta"]),
                       tuple(sorted(entrada.get("extensiones", []))),
                       clave_filtros(entrada.get("filtros")),
                       bool(entrada.get("subcarpetas", True))))
    if not piezas:
        return None
    return frozenset(piezas), (carpeta or "").lstrip().lower()


def resumen_originales(originales):
    """Carpeta del primer original, con (+N) si hay mas carpetas distintas."""
    carpetas = []
    for ruta in originales:
        carpeta = os.path.dirname(ruta)
        if carpeta not in carpetas:
            carpetas.append(carpeta)
    if not carpetas:
        return ""
    texto = carpetas[0]
    if len(carpetas) > 1:
        texto += "  (+%d)" % (len(carpetas) - 1)
    return texto


def resumen_rutas(rutas, maximo=52):
    """'C:\\...\\proyecto  (+2)' para mostrar un grupo en una sola linea."""
    if not rutas:
        return "(sin rutas)"
    texto = acortar(rutas[0].get("ruta", ""), maximo)
    if len(rutas) > 1:
        texto += "  (+%d)" % (len(rutas) - 1)
    return texto


def resumen_extensiones(rutas):
    """Todas las extensiones de un grupo, sin repetir. Si alguna linea va sin
    extensiones (todos los tipos) se dice al final."""
    todas = []
    alguna_todas = False
    for entrada in rutas:
        exts = entrada.get("extensiones", [])
        if not exts:
            alguna_todas = True
        for ext in exts:
            if ext not in todas:
                todas.append(ext)
    texto = formatear_extensiones(sorted(todas))
    if alguna_todas:
        texto = (texto + " + " + TEXTO_TODOS) if texto else TEXTO_TODOS
    return texto


def detalle_grupo(rutas, carpeta=""):
    """Texto largo con TODAS las rutas, para la ayuda emergente."""
    lineas = []
    for numero, entrada in enumerate(rutas, start=1):
        lineas.append("%d. %s" % (numero, entrada.get("ruta", "")))
        texto = "     " + (formatear_extensiones(entrada.get("extensiones", []))
                           or TEXTO_TODOS)
        filtros = resumen_filtros(entrada.get("filtros"))
        if filtros:
            texto += "  \u00b7  " + filtros
        if not entrada.get("subcarpetas", True):
            texto += "  \u00b7  solo este nivel"
        lineas.append(texto)
    if carpeta:
        lineas.append("Carpeta de extraccion: " + nombre_carpeta_destino(rutas, carpeta))
    return "\n".join(lineas)


# ---------------------------------------------------------------------------
# Preferencias de la interfaz
# ---------------------------------------------------------------------------

# Columnas por las que se puede ordenar cada tabla de revision.
COLUMNAS_ORDENABLES = {
    "devolver": ("fichero", "carpeta", "estado", "origen"),
    "actualizar": ("fichero", "estado", "via", "origen"),
}
PANTALLAS_CON_TAMANO = ("principal", "historial", "devolver", "actualizar", "contenido")


def interfaz_por_defecto():
    return {
        "orden": {clave: {"columna": "estado", "inverso": False}
                  for clave in COLUMNAS_ORDENABLES},
        "diferencias_abierto": True,
        "ignorar_espacios": True,
        "reparto": {},           # {pantalla: fraccion del alto para la tabla}
        "tamanos": {},           # {pantalla: [ancho, alto]}
    }


def normalizar_interfaz(bruto):
    """Limpia el bloque 'interfaz' del config. Lo que no cuadre vuelve a su
    valor de fabrica: un config editado a mano no debe romper el arranque."""
    limpio = interfaz_por_defecto()
    if not isinstance(bruto, dict):
        return limpio

    orden = bruto.get("orden")
    for clave, columnas in COLUMNAS_ORDENABLES.items():
        valor = orden.get(clave) if isinstance(orden, dict) else None
        if isinstance(valor, dict) and valor.get("columna") in columnas:
            limpio["orden"][clave] = {"columna": valor["columna"],
                                      "inverso": bool(valor.get("inverso", False))}

    for clave in ("diferencias_abierto", "ignorar_espacios"):
        if isinstance(bruto.get(clave), bool):
            limpio[clave] = bruto[clave]

    reparto = bruto.get("reparto")
    if isinstance(reparto, dict):
        for clave in COLUMNAS_ORDENABLES:
            valor = reparto.get(clave)
            if isinstance(valor, (int, float)) and 0.1 <= valor <= 0.9:
                limpio["reparto"][clave] = round(float(valor), 3)

    tamanos = bruto.get("tamanos")
    if isinstance(tamanos, dict):
        for clave in PANTALLAS_CON_TAMANO:
            valor = tamanos.get(clave)
            if (isinstance(valor, (list, tuple)) and len(valor) == 2
                    and all(isinstance(v, int) and 100 <= v <= 20000 for v in valor)):
                limpio["tamanos"][clave] = list(valor)
    return limpio


# ---------------------------------------------------------------------------
# Configuracion persistente
# ---------------------------------------------------------------------------

class Configuracion:
    """Lectura y escritura del config.json situado junto al programa.

    Formato 5: favoritos y recientes son GRUPOS; cada ruta lleva filtros y
    si baja o no a subcarpetas, y cada grupo, el nombre de la carpeta de
    extraccion ("" = automatico).
        favorito = {"nombre": str, "nombre_carpeta": str,
                    "rutas": [{"ruta": str, "extensiones": [], "filtros": {},
                               "subcarpetas": bool}]}
        reciente = {"rutas": [...], "nombre_carpeta": str}
    Ademas, "interfaz" guarda el orden de las tablas, el panel de diferencias
    y el tamano de cada pantalla.
    Los formatos 1 a 4 se migran al cargar (sin 'subcarpetas' = True y sin
    'nombre_carpeta' = "", que es como funcionaba antes).
    """

    def __init__(self):
        self.ruta = os.path.join(directorio_programa(), FICHERO_CONFIG)
        self.extension = ""
        self.destino = directorio_programa()
        self.abrir_al_terminar = True
        self.max_recientes = RECIENTES_POR_DEFECTO
        self.max_guardados = GUARDADOS_POR_DEFECTO
        self.carpeta_guardados = ""          # vacio = junto al programa
        self.sustituir_al_cargar = False     # False = anadir por encima
        self.filtro_modo = "contiene"
        self.tema = "sistema"
        self.raices_busqueda = []            # vacio = Actualizar no funciona
        self.constante_base = ""             # vacio = carpeta de destino
        self.constante_nombre = NOMBRE_CONSTANTE_DEFECTO
        self.devoluciones_dias = DIAS_DEVOLUCION_DEFECTO
        self.devoluciones_max = MAX_DEVOLUCIONES_DEFECTO
        self.interfaz = interfaz_por_defecto()
        self.favoritos = []
        self.recientes = []
        self.historial = []
        self.cargar()

    # -- persistencia -------------------------------------------------------

    def cargar(self):
        try:
            with open(self.ruta, "r", encoding="utf-8") as fichero:
                datos = json.load(fichero)
        except (OSError, ValueError):
            return

        self.extension = normalizar_extension(datos.get("extension", ""))
        self.destino = datos.get("destino", self.destino) or self.destino
        self.abrir_al_terminar = bool(datos.get("abrir_al_terminar", True))
        self.sustituir_al_cargar = bool(datos.get("sustituir_al_cargar", False))

        modo = datos.get("filtro_modo", "contiene")
        if modo in dict(MODOS_FILTRO):
            self.filtro_modo = modo

        tema = datos.get("tema", "sistema")
        if tema in dict(TEMAS):
            self.tema = tema

        try:
            tope = int(datos.get("max_recientes", RECIENTES_POR_DEFECTO))
        except (TypeError, ValueError):
            tope = RECIENTES_POR_DEFECTO
        self.max_recientes = max(1, min(tope, TOPE_RECIENTES))

        try:
            guardados = int(datos.get("max_guardados", GUARDADOS_POR_DEFECTO))
        except (TypeError, ValueError):
            guardados = GUARDADOS_POR_DEFECTO
        self.max_guardados = max(0, min(guardados, self.max_recientes))
        carpeta = datos.get("carpeta_guardados") or ""
        self.carpeta_guardados = carpeta if isinstance(carpeta, str) else ""

        raices = datos.get("raices_busqueda") or []
        self.raices_busqueda = [str(r) for r in raices if isinstance(r, str) and r.strip()] \
            if isinstance(raices, list) else []
        base = datos.get("constante_base") or ""
        self.constante_base = base if isinstance(base, str) else ""
        nombre = datos.get("constante_nombre") or ""
        self.constante_nombre = (nombre.strip() if isinstance(nombre, str) else "") \
            or NOMBRE_CONSTANTE_DEFECTO

        for clave, defecto, tope in (
                ("devoluciones_dias", DIAS_DEVOLUCION_DEFECTO, TOPE_DIAS_DEVOLUCION),
                ("devoluciones_max", MAX_DEVOLUCIONES_DEFECTO, TOPE_DEVOLUCIONES)):
            try:
                valor = int(datos.get(clave, defecto))
            except (TypeError, ValueError):
                valor = defecto
            setattr(self, clave, max(1, min(valor, tope)))

        self.interfaz = normalizar_interfaz(datos.get("interfaz"))

        ext_defecto = self.extension or ".java"
        self.favoritos = self._migrar_grupos(datos.get("favoritos", []),
                                             ext_defecto, con_nombre=True)
        self.recientes = self._migrar_grupos(datos.get("recientes", []),
                                             ext_defecto, con_nombre=False)
        self.historial = [h for h in datos.get("historial", []) if isinstance(h, dict)]

        self._fusionar_favoritos_repetidos()
        self._deduplicar_recientes()
        antes = self._carpetas_guardadas()
        del self.recientes[self.max_recientes:]
        self._podar_guardados(antes)
        del self.historial[MAX_HISTORIAL:]

    def guardar(self):
        datos = {
            "version": VERSION_CONFIG,
            "extension": self.extension,
            "destino": self.destino,
            "abrir_al_terminar": self.abrir_al_terminar,
            "sustituir_al_cargar": self.sustituir_al_cargar,
            "max_recientes": self.max_recientes,
            "max_guardados": self.max_guardados,
            "carpeta_guardados": self.carpeta_guardados,
            "filtro_modo": self.filtro_modo,
            "tema": self.tema,
            "raices_busqueda": self.raices_busqueda,
            "constante_base": self.constante_base,
            "constante_nombre": self.constante_nombre,
            "devoluciones_dias": self.devoluciones_dias,
            "devoluciones_max": self.devoluciones_max,
            "interfaz": self.interfaz,
            "favoritos": self.favoritos,
            "recientes": self.recientes,
            "historial": self.historial,
        }
        try:
            with open(self.ruta, "w", encoding="utf-8") as fichero:
                json.dump(datos, fichero, indent=2, ensure_ascii=False)
        except OSError as error:
            messagebox.showwarning(
                TITULO,
                "No se ha podido guardar la configuracion:\n%s" % error,
            )

    # -- migracion de formatos ---------------------------------------------

    @staticmethod
    def _migrar_grupos(bruto, extension_defecto, con_nombre):
        """Acepta todos los formatos historicos y los deja como grupos v5.

        1. Cadena suelta con la ruta (lo mas viejo de todo).
        2. Dict con ruta + extension (formato 1).
        3. Dict con nombre + rutas (formato 2 en adelante; el 2 no trae
           filtros y hasta el 4 no hay nombre de carpeta).
        """
        grupos = []
        for elemento in bruto:
            if isinstance(elemento, str):
                if not elemento:
                    continue
                grupo = {"rutas": [{"ruta": elemento,
                                    "extensiones": [extension_defecto],
                                    "filtros": filtros_vacios()}],
                         "nombre_carpeta": ""}
                if con_nombre:
                    grupo["nombre"] = elemento
                grupos.append(grupo)

            elif isinstance(elemento, dict) and isinstance(elemento.get("rutas"), list):
                rutas = []
                for entrada in elemento["rutas"]:
                    if not isinstance(entrada, dict) or not entrada.get("ruta"):
                        continue
                    exts, _ = parsear_extensiones(
                        formatear_extensiones(entrada.get("extensiones") or []))
                    rutas.append({"ruta": entrada["ruta"], "extensiones": exts,
                                  "filtros": normalizar_filtros(entrada.get("filtros")),
                                  "subcarpetas": bool(entrada.get("subcarpetas", True))})
                if not rutas:
                    continue
                carpeta = elemento.get("nombre_carpeta")
                grupo = {"rutas": rutas,
                         "nombre_carpeta": carpeta if isinstance(carpeta, str) else ""}
                if con_nombre:
                    grupo["nombre"] = elemento.get("nombre") or resumen_rutas(rutas)
                else:
                    if elemento.get("tipo") == "actualizacion":
                        grupo["tipo"] = "actualizacion"
                    if isinstance(elemento.get("destino"), str) and elemento["destino"]:
                        grupo["destino"] = elemento["destino"]
                    guardado = elemento.get("guardado")
                    if isinstance(guardado, dict) and guardado.get("carpeta"):
                        grupo["guardado"] = {
                            "carpeta": str(guardado["carpeta"]),
                            "fecha": str(guardado.get("fecha", "")),
                            "total": int(guardado.get("total") or 0),
                        }
                grupos.append(grupo)

            elif isinstance(elemento, dict) and elemento.get("ruta"):
                ext = normalizar_extension(elemento.get("extension", extension_defecto)) \
                    or extension_defecto
                grupo = {"rutas": [{"ruta": elemento["ruta"], "extensiones": [ext],
                                    "filtros": filtros_vacios()}],
                         "nombre_carpeta": ""}
                if con_nombre:
                    grupo["nombre"] = elemento.get("nombre") or elemento["ruta"]
                grupos.append(grupo)

        return grupos

    def _fusionar_favoritos_repetidos(self):
        """Tras migrar del formato 1 puede haber varios favoritos con la misma
        ruta (uno por extension). Se unen en uno solo, sumando extensiones y
        conservando el nombre y los filtros del primero."""
        fusionados = []
        indice = {}
        for grupo in self.favoritos:
            clave = clave_rutas(grupo["rutas"])
            if not clave:
                continue
            if clave in indice:
                destino = indice[clave]
                for entrada in grupo["rutas"]:
                    gemela = next(
                        (r for r in destino["rutas"]
                         if normalizar_ruta(r["ruta"]) == normalizar_ruta(entrada["ruta"])),
                        None)
                    if gemela is None:
                        destino["rutas"].append(entrada)
                    else:
                        for ext in entrada.get("extensiones", []):
                            if ext not in gemela["extensiones"]:
                                gemela["extensiones"].append(ext)
            else:
                indice[clave] = grupo
                fusionados.append(grupo)
        self.favoritos = fusionados

    def _deduplicar_recientes(self):
        """Un config viejo puede traer la misma carpeta dos veces con distinta
        extension. Con la regla nueva es una sola fila: gana la mas reciente,
        que es la primera de la lista."""
        vistos = set()
        limpios = []
        for grupo in self.recientes:
            clave = clave_reciente(grupo)
            if clave[1] and clave not in vistos:
                vistos.add(clave)
                limpios.append(grupo)
        self.recientes = limpios

    # -- favoritos ----------------------------------------------------------
    #
    # La identidad de un favorito es el CONJUNTO DE RUTAS. Guardar un grupo
    # cuyas rutas ya existen sobrescribe el viejo por completo: extensiones y
    # filtros pasan a ser los nuevos, no se acumulan. Una ruta de mas o de
    # menos ya es otro favorito distinto.

    def buscar_favorito(self, rutas):
        clave = clave_rutas(rutas)
        for grupo in self.favoritos:
            if clave_rutas(grupo["rutas"]) == clave:
                return grupo
        return None

    def es_favorito_exacto(self, rutas, carpeta=""):
        """True solo si coinciden rutas, extensiones, filtros y nombre de la
        carpeta de extraccion."""
        clave = clave_completa(rutas, carpeta)
        if not clave:
            return False
        return any(clave_completa(g["rutas"], g.get("nombre_carpeta")) == clave
                   for g in self.favoritos)

    def guardar_favorito(self, rutas, nombre, carpeta=""):
        """Alta o sobrescritura. Devuelve el grupo guardado."""
        clave = clave_rutas(rutas)
        nuevo = {"nombre": nombre, "nombre_carpeta": carpeta,
                 "rutas": [copiar_entrada(r) for r in rutas]}

        for indice, grupo in enumerate(self.favoritos):
            if clave_rutas(grupo["rutas"]) == clave:
                self.favoritos[indice] = nuevo   # el viejo desaparece entero
                return nuevo

        self.favoritos.append(nuevo)
        return nuevo

    def quitar_favorito(self, rutas):
        clave = clave_rutas(rutas)
        self.favoritos = [g for g in self.favoritos
                          if clave_rutas(g["rutas"]) != clave]

    def renombrar_favorito(self, rutas, nombre):
        grupo = self.buscar_favorito(rutas)
        if grupo is not None:
            grupo["nombre"] = nombre or resumen_rutas(grupo["rutas"])

    # -- recientes ----------------------------------------------------------

    def anadir_reciente(self, rutas, tipo="extraccion", carpeta="", destino=""):
        """Una fila por CONJUNTO DE CARPETAS, aunque cambien las extensiones o
        los filtros. Repetir una extraccion sube su fila arriba con lo ultimo
        que se uso; no crea otra.

        Si la fila vieja tenia ficheros guardados, se los queda la nueva hasta
        que esta extraccion guarde los suyos. Asi, si falla o no copia nada, no
        se pierde la copia anterior de esas mismas carpetas.

        'carpeta' es el nombre escrito (con {EXT} si lo lleva) y 'destino', la
        ruta real donde se extrajo.
        """
        nuevo = {"rutas": [copiar_entrada(r) for r in rutas], "nombre_carpeta": carpeta}
        if destino:
            nuevo["destino"] = destino
        if tipo != "extraccion":
            nuevo["tipo"] = tipo
        clave = clave_reciente(nuevo)
        antes = self._carpetas_guardadas()
        heredado = None
        restantes = []
        for grupo in self.recientes:
            if clave_reciente(grupo) == clave:
                heredado = heredado or grupo.get("guardado")
            else:
                restantes.append(grupo)
        if heredado:
            nuevo["guardado"] = heredado
        self.recientes = [nuevo] + restantes
        del self.recientes[self.max_recientes:]
        self._podar_guardados(antes)

    def recortar_recientes(self):
        antes = self._carpetas_guardadas()
        del self.recientes[self.max_recientes:]
        self.max_guardados = min(self.max_guardados, self.max_recientes)
        self._podar_guardados(antes)

    # -- ficheros guardados de las ultimas extracciones ------------------------
    #
    # Cada copia guardada cuelga de su reciente ("guardado": carpeta, fecha y
    # total). Solo conservan copia los max_guardados recientes mas nuevos, y
    # nunca hay mas guardados que recientes. Toda copia que deja de estar
    # referenciada se borra del disco en _podar_guardados.

    def almacen(self):
        return self.carpeta_guardados or almacen_por_defecto()

    def _carpetas_guardadas(self):
        return {g["guardado"]["carpeta"] for g in self.recientes if g.get("guardado")}

    def _podar_guardados(self, antes):
        """Quita la copia a los recientes que ya no caben y borra del disco
        todas las que estaban en 'antes' y ya no las referencia nadie."""
        for indice, grupo in enumerate(self.recientes):
            if indice >= self.max_guardados:
                grupo.pop("guardado", None)
        sobrantes = set(antes) - self._carpetas_guardadas()
        for carpeta in sobrantes:
            borrar_carpeta_guardada(carpeta)
        return sobrantes

    def cambiar_max_guardados(self, valor):
        antes = self._carpetas_guardadas()
        self.max_guardados = max(0, min(int(valor), self.max_recientes))
        self._podar_guardados(antes)

    def asignar_guardado(self, rutas, info, tipo="extraccion"):
        """Engancha una copia recien hecha a su reciente. Si ese reciente ya no
        tiene derecho a copia (por ejemplo, el contador esta en 0), la copia
        se borra en el acto."""
        antes = self._carpetas_guardadas() | {info["carpeta"]}
        clave = (tipo, clave_rutas(rutas))
        for indice, grupo in enumerate(self.recientes):
            if clave_reciente(grupo) == clave and indice < self.max_guardados:
                grupo["guardado"] = info
                break
        self._podar_guardados(antes)

    def olvidar_guardado(self, grupo):
        """Para cuando la carpeta ya no existe: solo quita la referencia."""
        grupo.pop("guardado", None)

    # -- actualizar carpeta ----------------------------------------------------

    def carpeta_constante(self):
        base = self.constante_base or self.destino or directorio_programa()
        return os.path.join(base, self.constante_nombre or NOMBRE_CONSTANTE_DEFECTO)

    def anadir_historial_actualizacion(self, carpeta, total):
        ahora = datetime.now()
        self.historial.insert(0, {
            "fecha": ahora.strftime("%d/%m/%Y"),
            "hora": ahora.strftime("%H:%M:%S"),
            "extension": "actualizacion",
            "total": total,
            "origen": carpeta,
            "origenes": [carpeta],
            "destino": carpeta,
        })
        del self.historial[MAX_HISTORIAL:]

    # -- devoluciones ---------------------------------------------------------

    def anadir_historial_devolucion(self, carpetas, ficheros, copia):
        """ficheros = [(original, nombre en la copia)]. 'copia' es la carpeta
        con los originales sobrescritos: la que usa Deshacer."""
        ahora = datetime.now()
        originales = [o for o, _ in ficheros]
        self.historial.insert(0, {
            "fecha": ahora.strftime("%d/%m/%Y"),
            "hora": ahora.strftime("%H:%M:%S"),
            "tipo": "devolucion",
            "extension": "devolucion",
            "total": len(ficheros),
            "origen": carpetas[0] if carpetas else "",
            "origenes": list(carpetas),
            "destino": resumen_originales(originales),
            "originales": originales,
            "copia_seguridad": copia,
        })
        del self.historial[MAX_HISTORIAL:]

    def anadir_historial_deshacer(self, entrada_devolucion, restaurados):
        ahora = datetime.now()
        self.historial.insert(0, {
            "fecha": ahora.strftime("%d/%m/%Y"),
            "hora": ahora.strftime("%H:%M:%S"),
            "tipo": "deshacer",
            "extension": "deshacer",
            "total": len(restaurados),
            "origen": entrada_devolucion.get("origen", ""),
            "origenes": list(entrada_devolucion.get("origenes") or []),
            "destino": resumen_originales(restaurados),
            "originales": list(restaurados),
            "deshace": "%s %s" % (entrada_devolucion.get("fecha", ""),
                                  entrada_devolucion.get("hora", "")),
        })
        del self.historial[MAX_HISTORIAL:]

    # -- historial ----------------------------------------------------------

    def anadir_historial(self, total, rutas, destino, sustituidos="", ramas=()):
        """'sustituidos' es la carpeta con lo que se sustituyo al extraer encima
        de una que ya existia. 'ramas', las de git de los originales."""
        ahora = datetime.now()
        origenes = [r["ruta"] for r in rutas]
        entrada = {
            "fecha": ahora.strftime("%d/%m/%Y"),
            "hora": ahora.strftime("%H:%M:%S"),
            "extension": resumen_extensiones(rutas),
            "total": total,
            "origen": origenes[0] if origenes else "",
            "origenes": origenes,
            "destino": destino,
        }
        if sustituidos:
            entrada["sustituidos"] = sustituidos
        if ramas:
            entrada["ramas"] = list(ramas)
        self.historial.insert(0, entrada)
        del self.historial[MAX_HISTORIAL:]


# ---------------------------------------------------------------------------
# Panel con barra de desplazamiento propia
# ---------------------------------------------------------------------------

class PanelDesplazable(ttk.Frame):
    """Lienzo + marco interior + barra que solo aparece cuando hace falta.

    Cuidado al tocar esto: los manejadores de <Configure> NO pueden mostrar ni
    ocultar la barra. Hacerlo cambia el ancho del lienzo, lo que dispara otro
    <Configure>, y se entra en un bucle infinito de eventos que cuelga la
    aplicacion dentro de update_idletasks(). Por eso la visibilidad de la barra
    se decide siempre con retardo real (after) y cancelando la tarea anterior.

    La rueda del raton NO se gestiona aqui: la recoge la aplicacion con un
    unico manejador global (ver Aplicacion._rueda_global).
    """

    # El lienzo es un widget tk clasico, no ttk: no sigue a los estilos y hay
    # que repintarlo a mano al cambiar de tema. Por eso se lleva la cuenta.
    instancias = []

    def __init__(self, padre, **kwargs):
        super().__init__(padre, **kwargs)
        PanelDesplazable.instancias.append(self)

        self.lienzo = tk.Canvas(self, bg=P["fondo"], highlightthickness=0,
                                bd=0, height=1)
        self.barra = ttk.Scrollbar(self, orient="vertical",
                                   command=self.lienzo.yview)
        self.lienzo.configure(yscrollcommand=self.barra.set)
        self.lienzo.pack(side="left", fill="both", expand=True)

        self.interior = ttk.Frame(self.lienzo)
        self._id_ventana = self.lienzo.create_window((0, 0), window=self.interior,
                                                     anchor="nw")

        self._barra_visible = False
        self._tarea = None

        self.lienzo.bind("<Configure>", self._al_redimensionar)
        self.interior.bind("<Configure>", lambda _e: self._region())

    # -- interno ------------------------------------------------------------

    def _al_redimensionar(self, evento):
        self.lienzo.itemconfigure(self._id_ventana, width=evento.width)
        self._region()
        self.programar_revision()

    def _region(self):
        self.lienzo.configure(scrollregion=self.lienzo.bbox("all"))

    def programar_revision(self):
        if self._tarea is not None:
            try:
                self.after_cancel(self._tarea)
            except tk.TclError:
                pass
        self._tarea = self.after(120, self._revisar_barra)

    def _revisar_barra(self):
        self._tarea = None
        self._region()
        hace_falta = self.alto_contenido() > self.lienzo.winfo_height() + 2

        if hace_falta and not self._barra_visible:
            self.barra.pack(side="right", fill="y", padx=(4, 0))
            self._barra_visible = True
        elif not hace_falta and self._barra_visible:
            self.barra.pack_forget()
            self._barra_visible = False
            self.lienzo.yview_moveto(0)

    # -- uso desde fuera ----------------------------------------------------

    def desplazar(self, pasos):
        if self._barra_visible:
            self.lienzo.yview_scroll(pasos, "units")

    def alto_contenido(self):
        return max(self.interior.winfo_reqheight(), 1)

    def alto_fila(self, por_defecto=48):
        """Alto de la primera fila con su separacion, para calcular cuantas caben."""
        hijos = self.interior.winfo_children()
        if not hijos:
            return por_defecto
        return max(hijos[0].winfo_reqheight(), 1) + 2 * PAD_FILA

    def fijar_alto(self, alto):
        self.lienzo.configure(height=max(int(alto), 1))

    def alto_fijado(self):
        try:
            return int(float(self.lienzo.cget("height")))
        except (TypeError, ValueError):
            return 1

    def vaciar(self):
        for hijo in self.interior.winfo_children():
            hijo.destroy()

    def repintar(self):
        self.lienzo.configure(bg=P["fondo"])

    @property
    def barra_visible(self):
        return self._barra_visible


# ---------------------------------------------------------------------------
# Ayuda emergente
# ---------------------------------------------------------------------------

class AyudaEmergente:
    """Recuadro que aparece al dejar el raton quieto sobre una tarjeta.

    Se usa para ver TODAS las rutas de un favorito o reciente, que en la
    tarjeta solo caben como 'primera ruta (+N)'. Un mismo objeto se vincula a
    la tarjeta y a sus hijos: al pasar de uno a otro, el Leave del primero y
    el Enter del segundo se compensan por el pequeno retardo al ocultar.
    """

    def __init__(self, app, propietario, texto):
        self.app = app
        self.propietario = propietario   # al destruirlo, la ayuda muere con el
        self.texto = texto
        self.ventana = None
        self._tarea = None

    def vincular(self, *widgets):
        for widget in widgets:
            widget.bind("<Enter>", self._entrar, add="+")
            widget.bind("<Leave>", self._salir, add="+")

    def _cancelar(self):
        if self._tarea is not None:
            try:
                self.app.after_cancel(self._tarea)
            except tk.TclError:
                pass
            self._tarea = None

    def _entrar(self, _evento=None):
        self._cancelar()
        if self.ventana is None:
            self._tarea = self.app.after(650, self._mostrar)

    def _salir(self, _evento=None):
        self._cancelar()
        self._tarea = self.app.after(80, self._ocultar)

    def _mostrar(self):
        self._tarea = None
        try:
            if not self.propietario.winfo_exists():
                return
        except tk.TclError:
            return
        x, y = self.app.winfo_pointerxy()
        ventana = tk.Toplevel(self.propietario)
        ventana.wm_overrideredirect(True)
        try:
            ventana.attributes("-topmost", True)
        except tk.TclError:
            pass
        tk.Label(ventana, text=self.texto, justify="left", bg=P["ayuda_fondo"],
                 fg=P["ayuda_texto"], relief="solid", bd=1, padx=8, pady=6,
                 highlightthickness=1, highlightbackground=P["borde"],
                 font=(FUENTE, 9)).pack()
        ventana.geometry("+%d+%d" % (x + 16, y + 14))
        self.ventana = ventana

    def _ocultar(self):
        self._tarea = None
        if self.ventana is not None:
            try:
                self.ventana.destroy()
            except tk.TclError:
                pass
            self.ventana = None


# ---------------------------------------------------------------------------
# Ventana de filtros de una carpeta
# ---------------------------------------------------------------------------

class VentanaFiltros(tk.Toplevel):
    """Dialogo modal con los filtros de UNA linea de origen.

    Tras cerrarse, self.resultado vale el dict de filtros elegido, o None si
    se ha cancelado. 'Quitar filtros' devuelve un dict vacio.
    """

    def __init__(self, padre, ruta, filtros):
        padre = padre.winfo_toplevel()
        super().__init__(padre)
        self.resultado = None
        f = normalizar_filtros(filtros)

        self.title("Filtros de la carpeta")
        self.resizable(False, False)
        self.transient(padre)
        self.configure(bg=P["fondo"])

        marco = ttk.Frame(self, padding=16)
        marco.pack(fill="both", expand=True)
        marco.columnconfigure(1, weight=1)

        ttk.Label(marco, text="Filtros de esta carpeta",
                  font=(FUENTE, 11, "bold")).grid(row=0, column=0, columnspan=3,
                                                  sticky="w")
        ttk.Label(marco, text=acortar(ruta or "(sin carpeta todavia)", 64),
                  style="Suave.TLabel").grid(row=1, column=0, columnspan=3,
                                               sticky="w", pady=(2, 12))

        # --- Tamano ---------------------------------------------------------
        ttk.Label(marco, text="Tamano",
                  font=(FUENTE, 10, "bold")).grid(row=2, column=0, sticky="w")

        self.var_min = tk.StringVar(value=formatear_numero(f["min_kb"]))
        self.var_max = tk.StringVar(value=formatear_numero(f["max_kb"]))

        fila_tam = ttk.Frame(marco)
        fila_tam.grid(row=3, column=0, columnspan=3, sticky="w", pady=(4, 12))
        ttk.Label(fila_tam, text="Minimo").pack(side="left")
        ttk.Entry(fila_tam, textvariable=self.var_min, width=9).pack(side="left",
                                                                     padx=(6, 4))
        ttk.Label(fila_tam, text="KB").pack(side="left", padx=(0, 18))
        ttk.Label(fila_tam, text="Maximo").pack(side="left")
        ttk.Entry(fila_tam, textvariable=self.var_max, width=9).pack(side="left",
                                                                     padx=(6, 4))
        ttk.Label(fila_tam, text="KB").pack(side="left")

        # --- Nombre ---------------------------------------------------------
        ttk.Label(marco, text="El nombre contiene",
                  font=(FUENTE, 10, "bold")).grid(row=4, column=0, sticky="w")
        self.var_contiene = tk.StringVar(value=f["contiene"])
        ttk.Entry(marco, textvariable=self.var_contiene, width=34).grid(
            row=5, column=0, columnspan=3, sticky="ew", pady=(4, 12))

        # --- Muestra aleatoria -----------------------------------------------
        ttk.Label(marco, text="Muestra aleatoria",
                  font=(FUENTE, 10, "bold")).grid(row=6, column=0, sticky="w")

        fila_azar = ttk.Frame(marco)
        fila_azar.grid(row=7, column=0, columnspan=3, sticky="w", pady=(4, 4))

        self.var_azar_modo = tk.StringVar(value=dict(MODOS_AZAR)[f["azar_modo"]])
        self.var_azar_valor = tk.StringVar(
            value=str(f["azar_valor"]) if f["azar_modo"] else "")
        self.combo_azar = ttk.Combobox(
            fila_azar, textvariable=self.var_azar_modo, state="readonly",
            values=[texto for _, texto in MODOS_AZAR], width=20)
        self.combo_azar.pack(side="left")
        self.entrada_azar = ttk.Entry(fila_azar, textvariable=self.var_azar_valor,
                                      width=7)
        self.entrada_azar.pack(side="left", padx=(8, 4))
        self.etiqueta_unidad = ttk.Label(fila_azar, text="")
        self.etiqueta_unidad.pack(side="left")
        self.combo_azar.bind("<<ComboboxSelected>>", lambda _e: self._refrescar_azar())
        self._refrescar_azar()

        ttk.Label(marco,
                  text="Se aplican tras la extension y el filtro global de nombre.\n"
                       "La muestra aleatoria va la ultima, sobre lo que quede.",
                  style="Suave.TLabel", justify="left").grid(
                      row=8, column=0, columnspan=3, sticky="w", pady=(8, 14))

        # --- Botones --------------------------------------------------------
        botones = ttk.Frame(marco)
        botones.grid(row=9, column=0, columnspan=3, sticky="ew")
        ttk.Button(botones, text="Quitar filtros",
                   command=self._quitar).pack(side="left")
        ttk.Button(botones, text="Aceptar",
                   command=self._aceptar).pack(side="right")
        ttk.Button(botones, text="Cancelar",
                   command=self.destroy).pack(side="right", padx=(0, 6))

        self.bind("<Return>", lambda _e: self._aceptar())
        self.bind("<Escape>", lambda _e: self.destroy())

        self.update_idletasks()
        x = padre.winfo_rootx() + (padre.winfo_width() - self.winfo_reqwidth()) // 2
        y = padre.winfo_rooty() + 80
        self.geometry("+%d+%d" % (max(x, 0), max(y, 0)))
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def _modo_azar(self):
        texto = self.var_azar_modo.get()
        for clave, etiqueta in MODOS_AZAR:
            if etiqueta == texto:
                return clave
        return ""

    def _refrescar_azar(self):
        modo = self._modo_azar()
        if modo == "numero":
            self.entrada_azar.config(state="normal")
            self.etiqueta_unidad.config(text="ficheros")
        elif modo == "porcentaje":
            self.entrada_azar.config(state="normal")
            self.etiqueta_unidad.config(text="%")
        else:
            self.var_azar_valor.set("")
            self.entrada_azar.config(state="disabled")
            self.etiqueta_unidad.config(text="")

    def _error(self, texto):
        messagebox.showerror(TITULO, texto, parent=self)

    def _aceptar(self):
        try:
            minimo = leer_numero(self.var_min.get())
            maximo = leer_numero(self.var_max.get())
        except ValueError:
            self._error("El tamano tiene que ser un numero, por ejemplo 500 o 1,5.")
            return
        if (minimo is not None and minimo < 0) or (maximo is not None and maximo < 0):
            self._error("El tamano no puede ser negativo.")
            return
        if minimo is not None and maximo is not None and minimo > maximo:
            self._error("El tamano minimo no puede ser mayor que el maximo.")
            return

        modo = self._modo_azar()
        valor = 0
        if modo:
            texto = self.var_azar_valor.get().strip()
            if not texto.isdigit():
                self._error("La cantidad de la muestra tiene que ser un numero entero.")
                return
            valor = int(texto)
            if modo == "numero" and valor < 1:
                self._error("Hay que sacar al menos 1 fichero.")
                return
            if modo == "porcentaje" and not 1 <= valor <= 100:
                self._error("El porcentaje tiene que estar entre 1 y 100.")
                return

        self.resultado = normalizar_filtros({
            "min_kb": minimo, "max_kb": maximo,
            "contiene": self.var_contiene.get(),
            "azar_modo": modo, "azar_valor": valor,
        })
        self.destroy()

    def _quitar(self):
        self.resultado = filtros_vacios()
        self.destroy()


# ---------------------------------------------------------------------------
# Pantallas
# ---------------------------------------------------------------------------

class MenuContextual:
    """Clic derecho (o la tecla de menu) sobre una fila de una tabla.

    'opciones' es una funcion que devuelve la lista para la fila seleccionada:
    (texto, accion), con accion None si no aplica (sale desactivada, no se
    esconde), o None para un separador.
    """

    def __init__(self, arbol, opciones):
        self.arbol = arbol
        self.opciones = opciones
        self.menu = None
        arbol.bind("<Button-3>", self._clic)
        for secuencia in ("<App>", "<Shift-F10>"):
            try:
                arbol.bind(secuencia, self._tecla)
            except tk.TclError:          # la tecla de menu solo existe en Windows
                pass

    def _clic(self, evento):
        fila = self.arbol.identify_row(evento.y)
        if not fila or self.arbol.identify_region(evento.x, evento.y) == "heading":
            return
        self.arbol.focus_set()
        self.arbol.selection_set(fila)
        self.arbol.focus(fila)
        self._abrir(evento.x_root, evento.y_root)

    def _tecla(self, _evento):
        seleccion = self.arbol.selection()
        caja = self.arbol.bbox(seleccion[0]) if seleccion else ""
        if caja:
            self._abrir(self.arbol.winfo_rootx() + 40,
                        self.arbol.winfo_rooty() + caja[1] + caja[3])
        return "break"

    def construir(self):
        """Se hace nuevo cada vez: asi sale siempre con el tema de ahora."""
        if self.menu is not None:
            self.menu.destroy()
        self.menu = tk.Menu(
            self.arbol, tearoff=0, bd=1, relief="solid", font=(FUENTE, 9),
            bg=P["tarjeta"], fg=P["texto"], activebackground=P["seleccion"],
            activeforeground=P["seleccion_texto"], disabledforeground=P["desactivado"])
        for opcion in self.opciones():
            if opcion is None:
                self.menu.add_separator()
            else:
                texto, accion = opcion
                self.menu.add_command(label=texto, command=accion or (lambda: None),
                                      state="normal" if accion else "disabled")
        return self.menu

    def _abrir(self, x, y):
        menu = self.construir()
        try:
            menu.tk_popup(x, y)
        finally:
            menu.grab_release()


def opciones_rutas(widget, copia, original):
    """Las seis opciones comunes del menu contextual. 'copia' y 'original' son
    rutas de ficheros o de carpetas, o vacias si la fila no tiene."""
    def abrir(ruta, como):
        if not como(ruta):
            messagebox.showerror(TITULO, "No se ha podido abrir:\n%s" % ruta, parent=widget)

    def copiar(ruta):
        widget.clipboard_clear()
        widget.clipboard_append(ruta)

    def accion(ruta, funcion, *resto):
        return (lambda: funcion(ruta, *resto)) if ruta and os.path.exists(ruta) else None

    copia, original = (os.path.normpath(r) if r else "" for r in (copia, original))
    return [
        ("Abrir copia", accion(copia, abrir, abrir_ruta)),
        ("Abrir original", accion(original, abrir, abrir_ruta)),
        None,
        ("Mostrar copia en la carpeta", accion(copia, abrir, mostrar_en_carpeta)),
        ("Mostrar original en la carpeta", accion(original, abrir, mostrar_en_carpeta)),
        None,
        ("Copiar ruta de la copia", accion(copia, copiar)),
        ("Copiar ruta del original", accion(original, copiar)),
    ]


class Pantalla(ttk.Frame):
    """Base de todo lo que se abre encima de la pantalla principal.

    ExtractJ es una sola ventana: abrir algo apila una pantalla y 'Volver' la
    destruye y ensena la de debajo tal como estaba. La pila la lleva
    Aplicacion; aqui solo vive lo comun: cabecera, tareas pendientes y avisos
    de entrada y salida.
    """

    CLAVE = ""                   # con la que se guarda su tamano en el config
    NOMBRE = ""
    TAMANO = (1000, 600)
    MINIMO = (760, 420)

    def __init__(self, app):
        super().__init__(app, padding=(16, 12, 16, 14))
        self.app = app
        self.config_app = app.config_app
        self._tareas = set()

        cabecera = ttk.Frame(self)
        cabecera.pack(side="top", fill="x")
        self.boton_volver = ttk.Button(cabecera, text="\u2190 Volver",
                                       style="Barra.TButton", command=app.volver)
        self.boton_volver.pack(side="left")
        AyudaEmergente(app, self.boton_volver, "Volver (Esc o Alt+Izquierda)").vincular(
            self.boton_volver)
        self.etiqueta_titulo = ttk.Label(cabecera, text=self.NOMBRE, style="Titulo.TLabel")
        self.etiqueta_titulo.pack(side="left", padx=(12, 0))
        ttk.Separator(self).pack(side="top", fill="x", pady=(10, 12))
        self.cuerpo = ttk.Frame(self)
        self.cuerpo.pack(side="top", fill="both", expand=True)

    def programar(self, ms, funcion):
        """Como after, pero la tarea muere con la pantalla: al volver no queda
        nada pendiente que llame a widgets destruidos."""
        tarea = []

        def lanzar():
            self._tareas.discard(tarea[0])
            funcion()

        tarea.append(self.after(ms, lanzar))
        self._tareas.add(tarea[0])
        return tarea[0]

    def desprogramar(self, tarea):
        if tarea in self._tareas:
            self._tareas.discard(tarea)
            self.after_cancel(tarea)

    def foco_inicial(self):
        """Widget que recibe el foco al abrirse."""
        return self.boton_volver

    def al_salir(self):
        """Antes de destruirse: cancelar trabajo en curso y guardar lo suyo."""

    def repintar_tema(self):
        """Lo que no sigue a los estilos ttk."""

    def destroy(self):
        for tarea in list(self._tareas):
            self.desprogramar(tarea)
        super().destroy()


class PanelDiferencias(ttk.Frame):
    """Dos ficheros lado a lado, con las lineas alineadas.

    Son cuatro Text de solo lectura (numeros y texto de cada lado) con el mismo
    numero de renglones, asi que basta con igualar su desplazamiento. Para que
    tambien cuadre el horizontal, cada pareja de renglones se rellena con
    espacios hasta el mismo largo: Text calcula su recorrido con lo que tiene a
    la vista.
    """

    COLUMNAS_TABULADOR = 4
    MS_ESPERA = 120                      # recorrer la tabla con las flechas no
    #                                      debe lanzar una comparacion por fila

    def __init__(self, padre, pantalla, al_plegar):
        super().__init__(padre)
        self.pantalla = pantalla
        self.config_app = pantalla.config_app
        self.cola = queue.Queue()
        self.peticion = None             # lo que se esta ensenando
        self.modo = "actual"             # comparacion elegida en un conflicto
        self.filas, self.bloques, self.bloque = [], [], -1
        self._turno = 0                  # cada comparacion anula a las anteriores
        self._clave = None
        self._tarea = None
        self._leyendo = False

        self.columnconfigure(0, weight=1)
        self.rowconfigure(2, weight=1)

        # --- Cabecera -----------------------------------------------------------
        cabecera = ttk.Frame(self)
        cabecera.grid(row=0, column=0, sticky="ew", pady=(6, 4))
        ttk.Button(cabecera, text="\u25be Diferencias", style="Barra.TButton",
                   command=al_plegar).pack(side="left")
        self.etiqueta_resumen = ttk.Label(cabecera, text="", style="Suave.TLabel")
        self.boton_siguiente = ttk.Button(cabecera, text="\u2193", style="Pequeno.TButton",
                                          command=lambda: self.ir_a_bloque(1))
        self.boton_siguiente.pack(side="right")
        self.boton_anterior = ttk.Button(cabecera, text="\u2191", style="Pequeno.TButton",
                                         command=lambda: self.ir_a_bloque(-1))
        self.boton_anterior.pack(side="right", padx=(10, 4))
        for boton, texto in ((self.boton_siguiente, "Cambio siguiente (Alt+Abajo)"),
                             (self.boton_anterior, "Cambio anterior (Alt+Arriba)")):
            AyudaEmergente(pantalla.app, boton, texto).vincular(boton)
        self.var_ignorar = tk.BooleanVar(value=self.config_app.interfaz["ignorar_espacios"])
        ttk.Checkbutton(cabecera, text="Ignorar espacios y finales de linea",
                        variable=self.var_ignorar,
                        command=self._cambiar_ignorar).pack(side="right")
        self.etiqueta_resumen.pack(side="left", padx=(10, 0))

        # --- Que se compara (solo en los conflictos) ------------------------------
        self.marco_modos = ttk.Frame(self)
        self.botones_modo, self.ayudas_modo = {}, {}
        for clave, texto in (("actual", "Copia y original actual"),
                             ("tuyo", "Lo que cambiaste tu"),
                             ("original", "Lo que cambio el original")):
            boton = ttk.Button(self.marco_modos, text=texto, style="Pestana.TButton",
                               command=lambda c=clave: self.elegir_modo(c))
            boton.pack(side="left", padx=(0, 4))
            self.botones_modo[clave] = boton
            self.ayudas_modo[clave] = AyudaEmergente(pantalla.app, boton, "")
            self.ayudas_modo[clave].vincular(boton)

        # --- Textos -------------------------------------------------------------
        zona = ttk.Frame(self)
        zona.grid(row=2, column=0, sticky="nsew")
        zona.columnconfigure(1, weight=1, uniform="lados")
        zona.columnconfigure(3, weight=1, uniform="lados")
        zona.rowconfigure(1, weight=1)
        self.zona = zona
        self.titulo_izq = ttk.Label(zona, text="", style="Suave.TLabel")
        self.titulo_izq.grid(row=0, column=0, columnspan=2, sticky="w")
        self.titulo_der = ttk.Label(zona, text="", style="Suave.TLabel")
        self.titulo_der.grid(row=0, column=2, columnspan=2, sticky="w", padx=(6, 0))

        self.fuente = tkfont.Font(self, family=FUENTE_CODIGO, size=10)
        tabulador = self.fuente.measure(" " * self.COLUMNAS_TABULADOR)
        opciones = dict(height=3, wrap="none", bd=0, highlightthickness=0, padx=4, pady=0,
                        font=self.fuente, cursor="arrow", state="disabled", undo=False)
        self.num_izq = tk.Text(zona, width=5, takefocus=0, **opciones)
        self.texto_izq = tk.Text(zona, width=20, tabs=(tabulador,), **opciones)
        self.num_der = tk.Text(zona, width=5, takefocus=0, **opciones)
        self.texto_der = tk.Text(zona, width=20, tabs=(tabulador,), **opciones)
        self.todos = (self.num_izq, self.texto_izq, self.num_der, self.texto_der)
        for columna, texto in enumerate(self.todos):
            texto.grid(row=1, column=columna, sticky="nsew",
                       padx=(6, 0) if columna == 2 else 0)
            texto.configure(yscrollcommand=self._al_mover_y)
        for texto in (self.num_izq, self.num_der):
            texto.tag_configure("derecha", justify="right")
        for texto in (self.texto_izq, self.texto_der):
            texto.configure(xscrollcommand=self._al_mover_x, cursor="xterm")
            texto.bind("<Button-1>", lambda e: e.widget.focus_set(), add="+")
            texto.bind("<<Copy>>", self._copiar)
        self.barra_y = ttk.Scrollbar(zona, orient="vertical", command=self._mover_y)
        self.barra_y.grid(row=1, column=4, sticky="ns")
        self.barra_x = ttk.Scrollbar(zona, orient="horizontal", command=self._mover_x)
        self.barra_x.grid(row=2, column=0, columnspan=4, sticky="ew")

        # --- Mensaje, cuando no hay nada que ensenar ------------------------------
        self.marco_mensaje = ttk.Frame(self)
        self.etiqueta_mensaje = ttk.Label(self.marco_mensaje, text="", style="Suave.TLabel",
                                          justify="center", wraplength=700)
        self.etiqueta_mensaje.pack(pady=(24, 8))
        self.boton_forzar = ttk.Button(self.marco_mensaje, text="Comparar igualmente",
                                       command=lambda: self._comparar(forzar=True))
        for secuencia, paso in (("<Alt-Down>", 1), ("<Alt-Up>", -1)):
            for widget in (self.texto_izq, self.texto_der):
                widget.bind(secuencia, lambda _e, s=paso: self.ir_a_bloque(s))

        self.repintar_tema()
        self.mostrar(None)

    def repintar_tema(self):
        for texto in self.todos:
            es_numero = texto in (self.num_izq, self.num_der)
            texto.configure(bg=P["fondo"] if es_numero else P["campo"],
                            fg=P["muy_suave"] if es_numero else P["texto"],
                            selectbackground=P["seleccion"],
                            selectforeground=P["seleccion_texto"],
                            inactiveselectbackground=P["seleccion"])
            for tipo in ("borrada", "anadida", "cambiada", "hueco", "trozo"):
                texto.tag_configure(tipo, background=P["dif_" + tipo])
            texto.tag_raise("trozo")
            texto.tag_raise("sel")

    # -- desplazamiento comun ------------------------------------------------------

    def _mover_y(self, *orden):
        self.texto_izq.yview(*orden)     # los demas le siguen por _al_mover_y

    def _mover_x(self, *orden):
        self.texto_izq.xview(*orden)

    def _al_mover_y(self, primero, ultimo):
        self.barra_y.set(primero, ultimo)
        for texto in self.todos:
            if abs(texto.yview()[0] - float(primero)) > 1e-6:
                texto.yview_moveto(primero)

    def _al_mover_x(self, primero, ultimo):
        self.barra_x.set(primero, ultimo)
        for texto in (self.texto_izq, self.texto_der):
            if abs(texto.xview()[0] - float(primero)) > 1e-6:
                texto.xview_moveto(primero)

    def _copiar(self, evento):
        """Al portapapeles, sin los espacios de relleno de cada renglon."""
        try:
            elegido = evento.widget.get("sel.first", "sel.last")
        except tk.TclError:
            return "break"
        self.clipboard_clear()
        self.clipboard_append("\n".join(l.rstrip() for l in elegido.split("\n")))
        return "break"

    # -- que se ensena ---------------------------------------------------------------

    def mostrar(self, peticion):
        """peticion = None (nada seleccionado) o un dict:

            izquierda, derecha   rutas que comparar
            titulo_izq, titulo_der
            entra_izquierda      True si lo de la izquierda es lo que va a entrar
                                 (Actualizar): sus lineas son las que se anaden
            motivo               texto si no hay con que comparar
            conflicto            True para ofrecer las tres comparaciones
            base                 bytes del texto base, o None
        """
        anterior = self.peticion
        self.peticion = peticion
        if peticion is None or anterior is None \
                or anterior.get("derecha") != peticion.get("derecha"):
            self.modo = "actual"
        if peticion and peticion.get("base") is None:
            self.modo = "actual"
        self._pintar_modos()
        self._preparar()

    def _pintar_modos(self):
        peticion = self.peticion
        if not peticion or not peticion.get("conflicto") or peticion.get("motivo"):
            self.marco_modos.grid_remove()
            return
        self.marco_modos.grid(row=1, column=0, sticky="w", pady=(0, 4))
        hay_base = peticion.get("base") is not None
        for clave, boton in self.botones_modo.items():
            boton.config(style="PestanaActiva.TButton" if clave == self.modo
                         else "Pestana.TButton")
            boton.state(["!disabled"] if clave == "actual" or hay_base else ["disabled"])
        explicaciones = {
            "actual": "Los dos ficheros tal como estan ahora.",
            "tuyo": "De como se extrajo a como esta tu copia.",
            "original": "De como se extrajo a como esta ahora el original.",
        }
        for clave, ayuda in self.ayudas_modo.items():
            ayuda.texto = explicaciones[clave] if clave == "actual" or hay_base else (
                "No disponible: no se guardo el texto de este fichero al extraerlo\n"
                "(carpeta de antes de la 3.0, binario o de mas de 2 MB).")

    def elegir_modo(self, modo):
        self.modo = modo
        self._pintar_modos()
        self._preparar()

    def _cambiar_ignorar(self):
        self.config_app.interfaz["ignorar_espacios"] = bool(self.var_ignorar.get())
        self.config_app.guardar()
        self._preparar()

    def _fuentes(self):
        """(izquierda, derecha, titulo izq, titulo der) segun el modo."""
        q = self.peticion
        if self.modo == "tuyo":
            return q["base"], q["derecha"], "Como se extrajo", "Tu copia"
        if self.modo == "original":
            return q["base"], q["izquierda"], "Como se extrajo", "Original actual"
        return q["izquierda"], q["derecha"], q["titulo_izq"], q["titulo_der"]

    def _preparar(self):
        """Decide si hay que comparar y lo programa. Si lo pedido es justo lo
        que ya se ve, no se toca: se perderia el punto de lectura."""
        peticion = self.peticion
        if not self.config_app.interfaz["diferencias_abierto"]:
            self._clave = None           # plegado: ya se comparara al abrirlo
            return
        if peticion is None or peticion.get("motivo"):
            self._anular()
            self._clave = None
            self._mensaje(peticion["motivo"] if peticion
                          else "Selecciona un fichero para ver sus diferencias")
            return
        clave = (peticion["izquierda"], firma_fichero(peticion["izquierda"]),
                 peticion["derecha"], firma_fichero(peticion["derecha"]),
                 self.modo, bool(self.var_ignorar.get()))
        if clave == self._clave:
            return
        self._anular()
        self._clave = clave
        self.etiqueta_resumen.config(text="Comparando...")
        self._tarea = self.pantalla.programar(self.MS_ESPERA, self._comparar)

    def _anular(self):
        self._turno += 1
        if self._tarea is not None:
            self.pantalla.desprogramar(self._tarea)
            self._tarea = None

    def _comparar(self, forzar=False):
        self._anular()
        turno = self._turno
        izquierda, derecha, _, _ = self._fuentes()
        ignorar = bool(self.var_ignorar.get())
        self.etiqueta_resumen.config(text="Comparando...")
        self.boton_forzar.pack_forget()

        def hilo():
            try:
                resultado = comparar_fuentes(izquierda, derecha, ignorar, forzar)
            except Exception as error:   # que no se quede en 'Comparando...'
                resultado = {"mensaje": "No se ha podido comparar: %s" % error,
                             "forzar": False}
            self.cola.put((turno, resultado))

        threading.Thread(target=hilo, daemon=True).start()
        if not self._leyendo:
            self._leyendo = True
            self.pantalla.programar(30, self._leer_cola)

    def _leer_cola(self):
        try:
            while True:
                turno, resultado = self.cola.get_nowait()
                if turno != self._turno:
                    continue             # ya se ha seleccionado otra cosa
                self._leyendo = False
                if "filas" in resultado:
                    self._pintar(resultado)
                else:
                    self._mensaje(resultado["mensaje"], resultado["forzar"])
                return
        except queue.Empty:
            pass
        self.pantalla.programar(30, self._leer_cola)

    # -- pintar ------------------------------------------------------------------------

    def _mensaje(self, texto, forzar=False):
        self.filas, self.bloques, self.bloque = [], [], -1
        self.zona.grid_remove()
        self.marco_mensaje.grid(row=2, column=0, sticky="nsew")
        self.etiqueta_mensaje.config(text=texto)
        self.boton_forzar.pack_forget()
        if forzar:
            self.boton_forzar.pack()
        self.etiqueta_resumen.config(text="")
        self._pintar_botones()

    def _pintar_botones(self):
        for boton in (self.boton_anterior, self.boton_siguiente):
            boton.state(["!disabled"] if self.bloques else ["disabled"])

    def _pintar(self, resultado):
        filas = resultado["filas"]
        self.filas = filas
        self.bloques = bloques_de_filas(filas)
        self.bloque = -1
        _, _, titulo_izq, titulo_der = self._fuentes()
        self.titulo_izq.config(text=titulo_izq)
        self.titulo_der.config(text=titulo_der)
        self.marco_mensaje.grid_remove()
        self.zona.grid()

        # En Actualizar lo que entra es lo de la izquierda: esas lineas son las
        # que se anaden, aunque al comparar salgan como 'solo a la izquierda'.
        invertir = self.modo == "actual" and self.peticion.get("entra_izquierda")
        color = {"borrada": "anadida", "anadida": "borrada"} if invertir else {}
        anadidas, borradas = contar_cambios(filas)
        if invertir:
            anadidas, borradas = borradas, anadidas
        if resultado["nota"]:
            self.etiqueta_resumen.config(text=resultado["nota"])
        else:
            self.etiqueta_resumen.config(text="+%d \u2212%d \u00b7 %s" % (
                anadidas, borradas, "1 bloque" if len(self.bloques) == 1
                else "%d bloques" % len(self.bloques)))

        piezas = {texto: [] for texto in self.todos}
        for tipo, n_izq, t_izq, n_der, t_der, trozos_izq, trozos_der in filas:
            largo = max(self._largo(t_izq), self._largo(t_der))
            etiqueta = color.get(tipo, tipo)
            for numero, contenido, trozos, num, texto in (
                    (n_izq, t_izq, trozos_izq, self.num_izq, self.texto_izq),
                    (n_der, t_der, trozos_der, self.num_der, self.texto_der)):
                tag = "hueco" if numero is None else etiqueta
                piezas[num] += ["%s\n" % ("" if numero is None else numero),
                                ("derecha", tag)]
                contenido = contenido or ""
                previo = 0
                for inicio, fin in trozos:
                    if inicio > previo:
                        piezas[texto] += [contenido[previo:inicio], (tag,)]
                    piezas[texto] += [contenido[inicio:fin], (tag, "trozo")]
                    previo = fin
                relleno = " " * (largo - self._largo(contenido))
                piezas[texto] += [contenido[previo:] + relleno + "\n", (tag,)]

        ancho = max(4, len(str(len(filas))) + 1)
        for texto in self.todos:
            texto.configure(state="normal")
            texto.delete("1.0", "end")
            if piezas[texto]:
                texto.insert("end", *piezas[texto])
                texto.delete("end-1c")   # el ultimo salto pintaria un renglon vacio
            texto.configure(state="disabled")
            texto.xview_moveto(0)
            texto.yview_moveto(0)
        self.num_izq.configure(width=ancho)
        self.num_der.configure(width=ancho)
        self._pintar_botones()
        if self.bloques:
            self.ir_a_bloque(1)

    def _largo(self, texto):
        return len((texto or "").expandtabs(self.COLUMNAS_TABULADOR))

    def ir_a_bloque(self, paso):
        """Al cambio siguiente (1) o anterior (-1), dejando algo de contexto."""
        if self.bloques:
            self.bloque = max(0, min(self.bloque + paso, len(self.bloques) - 1))
            fila = self.bloques[self.bloque]
            self.texto_izq.yview(max(fila - 2, 0))
        return "break"


class TablaRevision(ttk.Frame):
    """Vista previa comun de Devolver y Actualizar: pestanas por grupos, orden
    por columnas y casilla por fila.

    Las filas son los dicts del analisis y siguen siendo de la pantalla: aqui
    solo se ensenan. El iid de cada fila es su posicion en self.filas, asi que
    ordenar o cambiar de pestana no altera la seleccion.
    """

    def __init__(self, padre, pantalla, columnas, estados, marcables, grupos,
                 texto_origen, al_cambiar, al_seleccionar, al_doble_clic):
        super().__init__(padre)
        self.pantalla = pantalla
        self.config_app = pantalla.config_app
        self.clave = pantalla.CLAVE
        self.columnas = columnas           # (clave, texto, ancho, anclaje, estira)
        self.estados = estados
        self.marcables = marcables
        self.grupos = grupos
        self.texto_origen = texto_origen
        self.al_cambiar = al_cambiar
        self.al_seleccionar = al_seleccionar
        self.filas = []
        self.grupo = "todos"

        self.columnconfigure(0, weight=1)
        self.rowconfigure(1, weight=1)

        barra_grupos = ttk.Frame(self)
        barra_grupos.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        self.pestanas = {}
        for clave, _, _ in grupos:
            boton = ttk.Button(barra_grupos, command=lambda c=clave: self.elegir_grupo(c))
            boton.pack(side="left", padx=(0, 4))
            self.pestanas[clave] = boton

        # Tabla arriba y diferencias debajo, con el reparto que se quiera.
        self.reparto = ttk.PanedWindow(self, orient="vertical")
        self.reparto.grid(row=1, column=0, sticky="nsew")
        marco = ttk.Frame(self.reparto)
        marco.columnconfigure(0, weight=1)
        marco.rowconfigure(0, weight=1)
        self.reparto.add(marco, weight=1)
        self.arbol = ttk.Treeview(marco, columns=[c[0] for c in columnas],
                                  show="headings", selectmode="browse", height=4)
        for clave, _, ancho, anclaje, estira in columnas:
            self.arbol.column(clave, width=ancho, anchor=anclaje, stretch=estira)
            if clave in COLUMNAS_ORDENABLES[self.clave]:
                self.arbol.heading(clave, anchor="w",
                                   command=lambda c=clave: self.ordenar_por(c))
        barra = ttk.Scrollbar(marco, orient="vertical", command=self.arbol.yview)
        self.arbol.configure(yscrollcommand=barra.set)
        self.arbol.grid(row=0, column=0, sticky="nsew")
        barra.grid(row=0, column=1, sticky="ns")

        self.arbol.bind("<Button-1>", self._clic, add="+")
        self.arbol.bind("<space>", self._espacio)
        self.arbol.bind("<Double-1>", lambda e: self._doble_clic(e, al_doble_clic))
        self.arbol.bind("<<TreeviewSelect>>", lambda _e: self.al_seleccionar())

        self.menu = MenuContextual(self.arbol, self._opciones_menu)

        self.panel = PanelDiferencias(self.reparto, pantalla, self.alternar_panel)
        # Con el panel plegado queda esta barra para volver a abrirlo.
        self.barra_plegada = ttk.Button(self, text="\u25b8 Diferencias",
                                        style="Barra.TButton", command=self.alternar_panel)
        # Alt+flecha es del panel; sin esto moveria tambien la seleccion.
        self.arbol.bind("<Alt-Down>", lambda _e: self.panel.ir_a_bloque(1))
        self.arbol.bind("<Alt-Up>", lambda _e: self.panel.ir_a_bloque(-1))
        self._colocar_panel()

        self._pintar_cabeceras()
        self._pintar_pestanas()
        self.repintar_tema()

    def repintar_tema(self):
        """Los colores de cada estado van en etiquetas del Treeview, que no
        siguen a los estilos: se rehacen al cambiar de tema."""
        for etiqueta, color in (("cambiado", "filtro"), ("igual", "suave"),
                                ("aviso", "aviso"), ("error", "error")):
            self.arbol.tag_configure(etiqueta, foreground=P[color])
        self.panel.repintar_tema()

    # -- panel de diferencias -------------------------------------------------------

    def _colocar_panel(self):
        if self.config_app.interfaz["diferencias_abierto"]:
            self.barra_plegada.grid_remove()
            self.reparto.add(self.panel, weight=1)
            self.pantalla.programar(1, self._aplicar_reparto)
        else:
            self.barra_plegada.grid(row=2, column=0, sticky="w", pady=(6, 0))

    def _aplicar_reparto(self, intentos=20):
        """La barra divisoria solo se puede colocar con la pantalla ya visible y
        con su tamano bueno."""
        self.update_idletasks()
        alto = self.reparto.winfo_height()
        if len(self.reparto.panes()) < 2:
            return
        if alto <= 10 or not self.reparto.winfo_ismapped():
            if intentos:
                self.pantalla.programar(30, lambda: self._aplicar_reparto(intentos - 1))
            return
        fraccion = self.config_app.interfaz["reparto"].get(self.clave, 0.38)
        self.reparto.sashpos(0, int(alto * fraccion))

    def guardar_reparto(self):
        alto = self.reparto.winfo_height()
        if len(self.reparto.panes()) == 2 and alto > 10 and self.reparto.winfo_ismapped():
            fraccion = self.reparto.sashpos(0) / float(alto)
            self.config_app.interfaz["reparto"][self.clave] = round(
                max(0.1, min(fraccion, 0.9)), 3)

    def alternar_panel(self):
        interfaz = self.config_app.interfaz
        if interfaz["diferencias_abierto"]:
            self.guardar_reparto()
            self.reparto.forget(self.panel)
        interfaz["diferencias_abierto"] = not interfaz["diferencias_abierto"]
        self.config_app.guardar()
        self._colocar_panel()
        self.al_seleccionar()

    # -- orden ------------------------------------------------------------------

    def _orden(self):
        return self.config_app.interfaz["orden"][self.clave]

    def ordenar_por(self, columna):
        orden = self._orden()
        orden["inverso"] = not orden["inverso"] if orden["columna"] == columna else False
        orden["columna"] = columna
        self.config_app.guardar()
        self._pintar_cabeceras()
        self.pintar()

    def _pintar_cabeceras(self):
        orden = self._orden()
        for clave, texto, _, _, _ in self.columnas:
            if clave == orden["columna"]:
                texto += "  \u25bc" if orden["inverso"] else "  \u25b2"
            self.arbol.heading(clave, text=texto)

    # -- pestanas -----------------------------------------------------------------

    def elegir_grupo(self, clave):
        self.grupo = clave
        self.pintar()

    def _pintar_pestanas(self):
        cuenta = contar_grupos(self.filas, self.grupos)
        for clave, texto, _ in self.grupos:
            if clave == self.grupo:
                estilo = "PestanaActiva.TButton"
            else:
                estilo = "Pestana.TButton" if cuenta[clave] else "PestanaVacia.TButton"
            self.pestanas[clave].config(text="%s (%d)" % (texto, cuenta[clave]),
                                        style=estilo)

    # -- filas --------------------------------------------------------------------

    def poner_filas(self, filas):
        """Cambia el contenido entero (un analisis nuevo). El orden y la pestana
        se mantienen; la seleccion no, que era de otras filas."""
        self.arbol.selection_set(())
        self.filas = filas
        self.pintar()

    def visibles(self):
        return [f for f in self.filas if fila_en_grupo(f, self.grupo, self.grupos)]

    def _marca(self, fila):
        if fila["estado"] not in self.marcables:
            return ""
        return "\u2611" if fila["marcado"] else "\u2610"

    def _valores(self, fila):
        textos = {"marca": self._marca(fila), "fichero": fila["nombre"],
                  "carpeta": nombre_carpeta(fila.get("carpeta", "")),
                  "estado": self.estados[fila["estado"]][0],
                  "via": VIAS.get(fila.get("via", ""), ""),
                  "origen": self.texto_origen(fila)}
        return [textos[c[0]] for c in self.columnas]

    def pintar(self):
        seleccion = self.arbol.selection()
        arriba = self.arbol.yview()[0]
        self.arbol.delete(*self.arbol.get_children())
        posiciones = {id(f): str(i) for i, f in enumerate(self.filas)}
        orden = self._orden()
        for fila in ordenar_filas(self.visibles(), orden["columna"], orden["inverso"]):
            self.arbol.insert("", "end", iid=posiciones[id(fila)],
                              tags=(self.estados[fila["estado"]][1],),
                              values=self._valores(fila))
        if seleccion and self.arbol.exists(seleccion[0]):
            self.arbol.selection_set(seleccion[0])
            self.arbol.focus(seleccion[0])
            self.arbol.yview_moveto(arriba)
            self.arbol.see(seleccion[0])
        self._pintar_pestanas()
        self.al_cambiar()
        self.al_seleccionar()

    def seleccionada(self):
        """La fila seleccionada, o None."""
        seleccion = self.arbol.selection()
        if not seleccion or int(seleccion[0]) >= len(self.filas):
            return None
        return self.filas[int(seleccion[0])]

    def _opciones_menu(self):
        fila = self.seleccionada()
        return opciones_rutas(self.arbol, fila["local"], fila["origen"]) if fila else []

    # -- casillas -----------------------------------------------------------------

    def _clic(self, evento):
        if (self.arbol.identify_region(evento.x, evento.y) == "cell"
                and self.arbol.identify_column(evento.x) == "#1"):
            self.alternar(self.arbol.identify_row(evento.y))

    def _doble_clic(self, evento, accion):
        # Dos clics seguidos en una casilla son dos cambios de casilla, y en la
        # cabecera, dos cambios de orden: ninguno pide elegir original.
        if (self.arbol.identify_region(evento.x, evento.y) == "cell"
                and self.arbol.identify_column(evento.x) != "#1"):
            accion()

    def _espacio(self, _evento=None):
        seleccion = self.arbol.selection()
        if seleccion:
            self.alternar(seleccion[0])
        return "break"

    def alternar(self, iid):
        if not iid:
            return
        fila = self.filas[int(iid)]
        if fila["estado"] not in self.marcables:
            return
        fila["marcado"] = not fila["marcado"]
        if self.grupo == "marcados":
            self.pintar()                  # la fila sale de la pestana
            return
        self.arbol.set(iid, "marca", self._marca(fila))
        self._pintar_pestanas()
        self.al_cambiar()

    def marcar_visibles(self, valor):
        """Solo toca lo que se ve en la pestana. 'Marcar cambiados' solo marca
        los cambiados: los conflictos y los que no tienen referencia se marcan
        uno a uno, a proposito."""
        for fila in self.visibles():
            if valor and fila["estado"] == "cambiado":
                fila["marcado"] = True
            elif not valor:
                fila["marcado"] = False
        self.pintar()


class PantallaRevision(Pantalla):
    """Lo comun de Devolver y Actualizar: analizar en un hilo y poder dejarlo a
    medias. Cada analisis lleva su propio Event y su propia cola, asi uno
    abandonado no puede mezclarse con el siguiente."""

    def __init__(self, app):
        super().__init__(app)
        self.filas = []
        self._cancelar = None            # Event del analisis en curso, o None
        self.tabla = None                # TablaRevision, la crea cada pantalla
        self.var_estado = tk.StringVar(value="")
        self.var_resumen = tk.StringVar(value="")

    # Lo que cambia de una a otra.
    COLUMNAS = ()
    ESTADOS = {}
    MARCABLES = ()
    GRUPOS = ()
    TEXTO_APLICAR = ""

    def foco_inicial(self):
        return self.tabla.arbol

    def repintar_tema(self):
        self.tabla.repintar_tema()

    def _construir_previa(self, marco, fila):
        """Vista previa y pie, iguales en las dos pantallas. Ocupa las filas
        'fila' y 'fila' + 1 de la rejilla de 'marco'."""
        previa = ttk.Frame(marco)
        previa.grid(row=fila, column=0, sticky="nsew", pady=(14, 0))
        previa.columnconfigure(0, weight=1)
        previa.rowconfigure(2, weight=1)
        self.marco_previa = previa
        self.franja = ttk.Label(previa, style="Franja.TLabel", justify="left")
        self.franja.grid(row=1, column=0, sticky="ew", pady=(0, 8))
        self.franja.grid_remove()

        cabecera = ttk.Frame(previa)
        cabecera.grid(row=0, column=0, sticky="ew", pady=(0, 6))
        ttk.Label(cabecera, text="Vista previa",
                  style="Seccion.TLabel").pack(side="left")
        self.boton_analizar = ttk.Button(cabecera, text="Analizar",
                                         style="Barra.TButton", command=self._analizar)
        self.boton_analizar.pack(side="right")
        ttk.Label(cabecera, textvariable=self.var_resumen,
                  style="Suave.TLabel").pack(side="left", padx=(10, 0))

        pie = ttk.Frame(marco)
        pie.grid(row=fila + 1, column=0, sticky="ew", pady=(12, 0))
        pie.columnconfigure(3, weight=1)
        ttk.Button(pie, text="Marcar cambiados", style="Barra.TButton",
                   command=lambda: self.tabla.marcar_visibles(True)).grid(row=0, column=0)
        ttk.Button(pie, text="Ninguno", style="Barra.TButton",
                   command=lambda: self.tabla.marcar_visibles(False)).grid(
                       row=0, column=1, padx=(6, 0))
        ttk.Button(pie, text="Elegir original...", style="Barra.TButton",
                   command=self._elegir_origen).grid(row=0, column=2, padx=(6, 0))
        self.barra_progreso = ttk.Progressbar(pie, mode="indeterminate", length=120)
        ttk.Label(pie, textvariable=self.var_estado, style="Estado.TLabel").grid(
            row=0, column=3, sticky="w", padx=(14, 6))
        self.boton_aplicar = ttk.Button(pie, text=self.TEXTO_APLICAR,
                                        style="Principal.TButton", command=self._aplicar)
        self.boton_aplicar.grid(row=0, column=5)
        self.boton_aplicar.state(["disabled"])

        # La tabla, la ultima: al crearse ya avisa a resumen y botones.
        self.tabla = TablaRevision(
            previa, self, self.COLUMNAS, self.ESTADOS, self.MARCABLES, self.GRUPOS,
            self._texto_origen, self._pintar_resumen, self._al_seleccionar,
            self._elegir_origen)
        self.tabla.grid(row=2, column=0, sticky="nsew")

    def _poner_filas(self, filas):
        self.filas = filas
        self.tabla.poner_filas(filas)

    # Titulos de los dos lados del panel de diferencias.
    TITULOS_DIFERENCIAS = ("Original", "Copia")
    ENTRA_IZQUIERDA = False

    def _al_seleccionar(self):
        """Ha cambiado la fila seleccionada (o su contenido)."""
        if self.tabla:
            fila = self.tabla.seleccionada()
            self.tabla.panel.mostrar(self._peticion(fila) if fila else None)

    def _peticion(self, fila):
        """Lo que tiene que ensenar el panel de diferencias para una fila."""
        motivo = None
        if not fila["origen"]:
            if fila.get("perdido"):
                motivo = "El original ya no existe:\n%s" % fila["perdido"]
            else:
                motivo = {
                    "varios": "Hay %d originales posibles. Elige uno con doble clic para "
                              "ver las diferencias." % len(fila["candidatos"]),
                    "no_registrado": "No viene de la extraccion (nuevo o renombrado): no "
                                     "tiene original con el que comparar.",
                }.get(fila["estado"], "No se ha encontrado el original. Indicalo con "
                                      "doble clic para ver las diferencias.")
        conflicto = fila["estado"] == "conflicto"
        return {
            "izquierda": fila["origen"], "derecha": fila["local"],
            "titulo_izq": self.TITULOS_DIFERENCIAS[0],
            "titulo_der": self.TITULOS_DIFERENCIAS[1],
            "entra_izquierda": self.ENTRA_IZQUIERDA,
            "motivo": motivo, "conflicto": conflicto,
            "base": leer_base(fila["carpeta"], fila["nombre"], fila.get("base"))
            if conflicto else None,
        }

    @staticmethod
    def _texto_origen(fila):
        if fila["origen"]:
            return fila["origen"]
        if fila.get("perdido"):
            return "Ya no existe: %s (doble clic para indicarlo)" % fila["perdido"]
        if fila["estado"] == "varios":
            return "%d posibles: doble clic para elegir" % len(fila["candidatos"])
        if fila["estado"] == "no_encontrado":
            return "Doble clic para indicarlo a mano"
        return ""

    def _se_puede_aplicar(self, marcados):
        return bool(marcados)

    def _pintar_resumen(self):
        cuenta = {}
        for fila in self.filas:
            cuenta[fila["estado"]] = cuenta.get(fila["estado"], 0) + 1
        piezas = ["%d ficheros" % len(self.filas)] if self.filas else []
        for clave in self.ESTADOS:
            if cuenta.get(clave):
                piezas.append("%d %s" % (cuenta[clave], self.ESTADOS[clave][0].lower()))
        self.var_resumen.set("   \u00b7   ".join(piezas))
        aviso = aviso_ramas(self.filas)
        self.franja.config(text=aviso)
        if aviso:
            self.franja.grid()
        else:
            self.franja.grid_remove()
        marcados = sum(1 for f in self.filas if f["marcado"])
        self.boton_aplicar.config(text="%s (%d)" % (self.TEXTO_APLICAR, marcados)
                                  if marcados else self.TEXTO_APLICAR)
        self.boton_aplicar.state(["!disabled"] if self.filas
                                 and self._se_puede_aplicar(marcados) else ["disabled"])

    def analizando(self):
        return self._cancelar is not None

    def _cancelar_analisis(self):
        if self._cancelar is not None:
            self._cancelar.set()
            self._cancelar = None
            self._fin_ocupado()

    def al_salir(self):
        self._cancelar_analisis()
        self.tabla.guardar_reparto()

    def _fin_ocupado(self):
        self.barra_progreso.stop()
        self.barra_progreso.grid_remove()
        self.boton_analizar.state(["!disabled"])

    def _lanzar_analisis(self, trabajo):
        """trabajo(avisar, cancelar) devuelve las filas. Corre en un hilo."""
        self._cancelar_analisis()
        evento, cola = threading.Event(), queue.Queue()
        self._cancelar = evento

        self._poner_filas([])
        self.boton_analizar.state(["disabled"])
        self.boton_aplicar.state(["disabled"])
        self.barra_progreso.grid(row=0, column=4, padx=(0, 10))
        self.barra_progreso.start(12)
        self.var_estado.set("Analizando...")

        def hilo():
            try:
                cola.put(("fin", trabajo(lambda t: cola.put(("estado", t)),
                                         evento.is_set)))
            except AnalisisCancelado:
                pass
            except Exception as error:   # que la pantalla no se quede esperando
                cola.put(("error", str(error) or error.__class__.__name__))

        threading.Thread(target=hilo, daemon=True).start()
        self.programar(80, lambda: self._leer_cola(cola, evento))

    def _leer_cola(self, cola, evento):
        if evento.is_set():
            return                       # analisis abandonado: nadie lo lee
        try:
            while True:
                tipo, dato = cola.get_nowait()
                if tipo == "estado":
                    self.var_estado.set(dato)
                    continue
                self._cancelar = None
                self._fin_ocupado()
                if tipo == "error":
                    self.var_estado.set("Error.")
                    messagebox.showerror(TITULO, "No se ha podido analizar:\n%s" % dato,
                                         parent=self)
                else:
                    self.var_estado.set("")
                    self._fin_analisis(dato)
                return
        except queue.Empty:
            pass
        self.programar(80, lambda: self._leer_cola(cola, evento))


class PantallaContenido(Pantalla):
    """Lista de los ficheros de una extraccion guardada.

    Se rellena con el marcador que ExtractJ deja dentro de cada copia, que
    recuerda de que carpeta original salio cada fichero.
    """

    CLAVE = "contenido"
    NOMBRE = "Ficheros guardados"
    TAMANO = (900, 520)
    MINIMO = (640, 360)

    def __init__(self, app, carpeta, datos):
        super().__init__(app)
        self.cargar(carpeta, datos)

    def cargar(self, carpeta, datos):
        """Rellena la pantalla. Sirve tambien para reutilizarla con otra copia."""
        for hijo in self.cuerpo.winfo_children():
            hijo.destroy()
        self.carpeta = carpeta
        marco = self.cuerpo

        ficheros = datos.get("ficheros") or []
        rutas = datos.get("rutas") or []
        es_actualizacion = datos.get("tipo") in ("actualizacion", "sustitucion")

        if es_actualizacion:
            titulo = "Versiones anteriores \u00b7 %s del %s" % (
                "extraccion" if datos["tipo"] == "sustitucion" else "actualizacion",
                datos.get("fecha", "?"))
            resumen = "%d ficheros sustituidos en %s" % (
                len(ficheros), acortar(datos.get("carpeta_actualizada", ""), 80))
        else:
            titulo = "Extraccion del %s" % datos.get("fecha", "?")
            resumen = "%d ficheros   \u00b7   %s   \u00b7   %d carpeta(s) de origen" % (
                len(ficheros), resumen_extensiones(rutas) or TEXTO_TODOS, len(rutas))
        ttk.Label(marco, text=titulo, style="Seccion.TLabel").pack(anchor="w")
        ttk.Label(marco, text=resumen, style="Suave.TLabel").pack(anchor="w", pady=(2, 0))
        ttk.Label(marco, text="Guardado en: " + acortar(carpeta, 100),
                  style="Suave.TLabel").pack(anchor="w", pady=(2, 10))

        pie = ttk.Frame(marco)
        pie.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Button(pie, text="Abrir la carpeta",
                   command=self._abrir).pack(side="right")

        columnas = ("nombre", "origen", "tamano")
        tabla = ttk.Treeview(marco, columns=columnas, show="headings", selectmode="browse")
        for clave, texto, ancho, alineacion in (
                ("nombre", "Fichero", 230, "w"),
                ("origen", "Original" if es_actualizacion else "Carpeta de origen",
                 520, "w"),
                ("tamano", "Tamano", 90, "e")):
            tabla.heading(clave, text=texto)
            tabla.column(clave, width=ancho, anchor=alineacion)
        barra = ttk.Scrollbar(marco, orient="vertical", command=tabla.yview)
        tabla.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        tabla.pack(side="left", fill="both", expand=True)

        self.tabla = tabla
        self.ficheros = sorted(ficheros, key=lambda f: str(f.get("nombre", "")).lower())
        self.menu = MenuContextual(tabla, self._opciones_menu)
        for indice, fichero in enumerate(self.ficheros):
            tabla.insert("", "end", iid=str(indice), values=(
                fichero.get("nombre", ""),
                os.path.dirname(str(fichero.get("origen", ""))),
                formatear_tamano(fichero.get("bytes")),
            ))

    def _opciones_menu(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            return []
        fichero = self.ficheros[int(seleccion[0])]
        nombre = str(fichero.get("nombre") or "")
        return opciones_rutas(self, os.path.join(self.carpeta, nombre) if nombre else "",
                              str(fichero.get("origen") or ""))

    def _abrir(self):
        if not abrir_carpeta(self.carpeta):
            messagebox.showerror(TITULO, "No se ha podido abrir la carpeta:\n%s"
                                 % self.carpeta, parent=self)


class VentanaElegirOrigen(tk.Toplevel):
    """Dialogo para escoger entre varios originales posibles de un fichero."""

    def __init__(self, padre, nombre, candidatos):
        padre = padre.winfo_toplevel()
        super().__init__(padre)
        self.resultado = None
        self.candidatos = list(candidatos)

        self.title("Elegir original")
        self.geometry("760x320")
        self.minsize(520, 240)
        self.transient(padre)
        self.configure(bg=P["fondo"])

        marco = ttk.Frame(self, padding=14)
        marco.pack(fill="both", expand=True)
        ttk.Label(marco, text="Hay varios ficheros llamados %s" % nombre,
                  style="Seccion.TLabel").pack(anchor="w")
        ttk.Label(marco, text="Elige cual es el original. La eleccion se recuerda "
                              "en la carpeta al actualizar.",
                  style="Suave.TLabel").pack(anchor="w", pady=(2, 10))

        pie = ttk.Frame(marco)
        pie.pack(side="bottom", fill="x", pady=(10, 0))
        ttk.Button(pie, text="Aceptar", command=self._aceptar).pack(side="right")
        ttk.Button(pie, text="Cancelar", command=self.destroy).pack(side="right",
                                                                     padx=(0, 6))

        self.tabla = ttk.Treeview(marco, columns=("ruta",), show="headings",
                                  selectmode="browse")
        self.tabla.heading("ruta", text="Ruta")
        self.tabla.column("ruta", anchor="w")
        for indice, ruta in enumerate(self.candidatos):
            self.tabla.insert("", "end", iid=str(indice), values=(ruta,))
        if self.candidatos:
            self.tabla.selection_set("0")
        self.tabla.pack(fill="both", expand=True)
        self.tabla.bind("<Double-1>", lambda _e: self._aceptar())

        self.bind("<Return>", lambda _e: self._aceptar())
        self.bind("<Escape>", lambda _e: self.destroy())
        try:
            self.grab_set()
        except tk.TclError:
            pass

    def _aceptar(self):
        seleccion = self.tabla.selection()
        if seleccion:
            self.resultado = self.candidatos[int(seleccion[0])]
        self.destroy()


class PantallaActualizar(PantallaRevision):
    """Actualiza una carpeta de referencia con los originales de sus ficheros.

    Flujo: Analizar (en un hilo) -> vista previa -> Actualizar marcados.
    Nada se toca hasta pulsar el ultimo boton.
    """

    CLAVE = "actualizar"
    NOMBRE = "Actualizar carpeta"
    TAMANO = (1180, 860)
    MINIMO = (900, 600)
    COLUMNAS = (("marca", "", 34, "center", False),
                ("fichero", "Fichero", 230, "w", False),
                ("estado", "Estado", 130, "w", False),
                ("via", "Encontrado por", 138, "w", False),
                ("origen", "Original", 460, "w", True))
    ESTADOS = ESTADOS
    MARCABLES = ("cambiado",)
    GRUPOS = GRUPOS_ACTUALIZAR
    TEXTO_APLICAR = "Actualizar marcados"
    TITULOS_DIFERENCIAS = ("Original (lo que va a entrar)",
                           "Copia (lo que se va a sobrescribir)")
    ENTRA_IZQUIERDA = True

    def __init__(self, app, carpeta=None, analizar=False):
        super().__init__(app)
        cfg = self.config_app
        self.var_base = tk.StringVar(value=cfg.constante_base or cfg.destino)
        self.var_nombre = tk.StringVar(value=cfg.constante_nombre)
        if carpeta:
            self._poner_carpeta(carpeta)

        self._construir()
        self._refrescar_raices()
        self._refrescar_carpeta()
        self.var_base.trace_add("write", lambda *_: self._refrescar_carpeta())
        self.var_nombre.trace_add("write", lambda *_: self._refrescar_carpeta())

        if analizar:
            self.programar(150, self._analizar)

    def recibir(self, carpeta=None):
        """Se ha pedido abrir estando ya en la pila."""
        if carpeta:
            self._poner_carpeta(carpeta)
            self._analizar()

    # -- construccion ---------------------------------------------------------

    def _construir(self):
        marco = self.cuerpo
        marco.columnconfigure(0, weight=1)
        marco.rowconfigure(4, weight=1)

        # --- Carpeta a actualizar ---------------------------------------------
        ttk.Label(marco, text="Carpeta a actualizar",
                  style="Seccion.TLabel").grid(row=0, column=0, sticky="w")
        fila = ttk.Frame(marco)
        fila.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        fila.columnconfigure(1, weight=1)
        ttk.Label(fila, text="Ruta").grid(row=0, column=0, padx=(0, 8))
        ttk.Entry(fila, textvariable=self.var_base).grid(row=0, column=1, sticky="ew")
        ttk.Label(fila, text="Nombre").grid(row=0, column=2, padx=(12, 8))
        ttk.Entry(fila, textvariable=self.var_nombre, width=24).grid(row=0, column=3)
        ttk.Button(fila, text="Examinar...", command=self._elegir_carpeta).grid(
            row=0, column=4, padx=(6, 0))
        self.etiqueta_carpeta = ttk.Label(marco, text="", style="Suave.TLabel")
        self.etiqueta_carpeta.grid(row=2, column=0, sticky="w", pady=(4, 0))

        # --- Rutas de busqueda --------------------------------------------------
        bloque = ttk.Frame(marco)
        bloque.grid(row=3, column=0, sticky="ew", pady=(14, 0))
        bloque.columnconfigure(0, weight=1)
        titulo = ttk.Frame(bloque)
        titulo.grid(row=0, column=0, sticky="ew")
        ttk.Label(titulo, text="Rutas de busqueda",
                  style="Seccion.TLabel").pack(side="left")
        ttk.Button(titulo, text="Quitar", style="Barra.TButton",
                   command=self._quitar_raiz).pack(side="right")
        ttk.Button(titulo, text="+ Anadir ruta", style="Barra.TButton",
                   command=self._anadir_raiz).pack(side="right", padx=(0, 6))

        self.tabla_raices = ttk.Treeview(bloque, columns=("ruta",), show="tree",
                                         height=3, selectmode="browse")
        self.tabla_raices.column("#0", width=0, stretch=False)
        self.tabla_raices.column("ruta", anchor="w")
        self.tabla_raices.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        ttk.Label(bloque,
                  text="Los .java se buscan por su package dentro de cada ruta "
                       "(por ejemplo C:\\proyectos\\mi-app\\src); "
                       "el resto, por nombre.",
                  style="Suave.TLabel").grid(row=2, column=0, sticky="w", pady=(4, 0))

        self._construir_previa(marco, 4)

    # -- carpeta y raices -------------------------------------------------------

    def _poner_carpeta(self, ruta):
        ruta = os.path.normpath(ruta)
        self.var_base.set(os.path.dirname(ruta))
        self.var_nombre.set(os.path.basename(ruta))

    def carpeta(self):
        base = self.var_base.get().strip().strip('"')
        nombre = self.var_nombre.get().strip().strip('"')
        if not base or not nombre:
            return ""
        return os.path.normpath(os.path.join(base, nombre))

    def _refrescar_carpeta(self):
        ruta = self.carpeta()
        if not ruta:
            texto = "Indica la ruta y el nombre de la carpeta."
        elif os.path.isdir(ruta):
            texto = "Se actualizara: " + acortar(ruta, 110)
        else:
            texto = "No existe todavia: " + acortar(ruta, 100)
        self.etiqueta_carpeta.config(text=texto)

    def _elegir_carpeta(self):
        inicial = self.carpeta() if os.path.isdir(self.carpeta()) else (
            self.var_base.get() if os.path.isdir(self.var_base.get()) else directorio_programa())
        ruta = filedialog.askdirectory(parent=self, title="Carpeta a actualizar",
                                       initialdir=inicial)
        if ruta:
            self._poner_carpeta(ruta)
            self._guardar_config()

    def _refrescar_raices(self):
        self.tabla_raices.delete(*self.tabla_raices.get_children())
        if not self.config_app.raices_busqueda:
            self.tabla_raices.insert("", "end", iid="vacia", values=(
                "(ninguna: anade al menos una para poder actualizar)",))
            return
        for indice, raiz in enumerate(self.config_app.raices_busqueda):
            marca = "" if os.path.isdir(raiz) else "   (no existe)"
            self.tabla_raices.insert("", "end", iid=str(indice), values=(raiz + marca,))

    def _anadir_raiz(self):
        ruta = filedialog.askdirectory(parent=self, title="Ruta de busqueda",
                                       initialdir=directorio_programa())
        if not ruta:
            return
        ruta = os.path.normpath(ruta)
        if normalizar_ruta(ruta) not in {normalizar_ruta(r)
                                         for r in self.config_app.raices_busqueda}:
            self.config_app.raices_busqueda.append(ruta)
            self.config_app.guardar()
        self._refrescar_raices()

    def _quitar_raiz(self):
        seleccion = [i for i in self.tabla_raices.selection() if i != "vacia"]
        if not seleccion:
            return
        del self.config_app.raices_busqueda[int(seleccion[0])]
        self.config_app.guardar()
        self._refrescar_raices()

    def _guardar_config(self):
        cfg = self.config_app
        base = self.var_base.get().strip().strip('"')
        # Si la ruta es la de destino, se guarda vacia: asi sigue al destino.
        cfg.constante_base = "" if base and cfg.destino and \
            normalizar_ruta(base) == normalizar_ruta(cfg.destino) else base
        cfg.constante_nombre = self.var_nombre.get().strip() or NOMBRE_CONSTANTE_DEFECTO
        cfg.guardar()

    # -- analisis ---------------------------------------------------------------

    def _validar(self):
        """Devuelve (carpeta, raices) o None tras avisar del problema."""
        raices = self.config_app.raices_busqueda
        if not raices:
            messagebox.showerror(
                TITULO,
                "No hay ninguna ruta de busqueda configurada.\n\n"
                "Anade al menos una con '+ Anadir ruta', por ejemplo la carpeta "
                "src del proyecto: los .java se localizan a partir de ella con "
                "su package.", parent=self)
            return None
        faltan = [r for r in raices if not os.path.isdir(r)]
        if faltan:
            messagebox.showerror(TITULO, "Estas rutas de busqueda no existen:\n\n%s"
                                 % "\n".join(faltan), parent=self)
            return None
        carpeta = self.carpeta()
        if not carpeta or not os.path.isdir(carpeta):
            messagebox.showerror(TITULO, "La carpeta a actualizar no existe:\n\n%s"
                                 % (carpeta or "(sin indicar)"), parent=self)
            return None
        return carpeta, list(raices)

    def _analizar(self):
        validado = self._validar()
        if not validado:
            return
        carpeta, raices = validado
        self._guardar_config()
        excluir = [self.config_app.almacen()]
        self._lanzar_analisis(lambda avisar, cancelar: analizar_carpeta(
            carpeta, raices, excluir, avisar, cancelar))

    def _fin_analisis(self, filas):
        self._poner_filas(filas)
        if not filas:
            messagebox.showinfo(TITULO, "La carpeta no tiene ficheros que actualizar.",
                                parent=self)

    # -- tabla ------------------------------------------------------------------

    def _se_puede_aplicar(self, _marcados):
        # Sin marcados tambien se puede pulsar: guarda el registro de origenes,
        # y es como se apuntan las elecciones hechas a mano.
        return any(f["origen"] for f in self.filas)

    def _elegir_origen(self):
        fila = self.tabla.seleccionada()
        if fila is None:
            return
        if len(fila["candidatos"]) > 1:
            dialogo = VentanaElegirOrigen(self, fila["nombre"], fila["candidatos"])
            self.wait_window(dialogo)
            elegido = dialogo.resultado
        else:
            raices = [r for r in self.config_app.raices_busqueda if os.path.isdir(r)]
            elegido = filedialog.askopenfilename(
                parent=self, title="Original de " + fila["nombre"],
                initialdir=os.path.dirname(fila["origen"]) if fila["origen"]
                else (raices[0] if raices else directorio_programa()))
        if not elegido:
            return
        if normalizar_ruta(elegido) == normalizar_ruta(fila["local"]):
            messagebox.showerror(TITULO, "Ese es el propio fichero de la carpeta, "
                                 "no su original.", parent=self)
            return
        resolver_fila(fila, elegido)
        if fila["via"] != "package" or fila["origen"] not in fila["candidatos"]:
            fila["via"] = "elegido"
        self.tabla.pintar()

    # -- aplicar --------------------------------------------------------------

    def _aplicar(self):
        carpeta = self.carpeta()
        if not carpeta or not os.path.isdir(carpeta):
            messagebox.showerror(TITULO, "La carpeta a actualizar ya no existe.",
                                 parent=self)
            return
        marcadas = [f for f in self.filas if f["marcado"] and f["estado"] == "cambiado"]
        cfg = self.config_app

        # 1. Versiones viejas al almacen, si se guardan copias.
        guardado, error_copia = None, None
        if marcadas and cfg.max_guardados > 0:
            guardado, error_copia = self._guardar_versiones(carpeta, marcadas)
            if error_copia and not messagebox.askyesno(
                    TITULO,
                    "No se han podido guardar las versiones anteriores:\n%s\n\n"
                    "Actualizar igualmente, sin copia?" % error_copia, parent=self):
                return

        # 2. Sustituir.
        actualizados, fallidos = 0, []
        for fila in marcadas:
            try:
                shutil.copy2(fila["origen"], fila["local"])
                fila["estado"], fila["marcado"] = "actualizado", False
                actualizados += 1
            except OSError as error:
                fallidos.append("%s: %s" % (fila["nombre"], error))

        # 3. Registro de origenes: lo que haya en el registro mas lo resuelto
        #    ahora. Se conserva lo de ficheros que ya no se pudieron localizar,
        #    por si es algo temporal (otra rama, una raiz desconectada...).
        #    Donde copia y original quedan iguales se apunta la huella: es la
        #    referencia con la que Devolver al origen detecta conflictos.
        registro = leer_registro_completo(carpeta) or {
            "origenes": {}, "huellas": {}, "ramas": {}}
        origenes, huellas, ramas = (registro["origenes"], registro["huellas"],
                                    registro["ramas"])
        bases, cache = {}, {}
        for fila in self.filas:
            if fila["origen"]:
                origenes[fila["nombre"]] = fila["origen"]
                if fila["estado"] in ("igual", "actualizado"):
                    huella = huella_fichero(fila["local"])
                    if huella:
                        huellas[fila["nombre"]] = huella
                        bases[fila["nombre"]] = fila["local"]
                        fila["rama"] = fila["rama_actual"] = ramas[fila["nombre"]] = \
                            rama_git(os.path.dirname(fila["origen"]), cache)
        error_registro = None
        try:
            escribir_registro_origenes(carpeta, origenes, huellas, ramas)
            actualizar_base(carpeta, bases)
        except OSError as error:
            error_registro = str(error)

        # 4. Recientes, copia e historial.
        entrada = [{"ruta": carpeta, "extensiones": [], "filtros": filtros_vacios()}]
        cfg.anadir_reciente(entrada, tipo="actualizacion")
        if guardado:
            cfg.asignar_guardado(entrada, guardado, tipo="actualizacion")
        cfg.anadir_historial_actualizacion(carpeta, actualizados)
        cfg.guardar()
        self.app._refrescar_recientes()
        self.tabla.pintar()

        resumen = "Se han actualizado %d ficheros en:\n%s" % (actualizados, carpeta)
        if guardado:
            resumen += "\n\nVersiones anteriores guardadas en:\n%s" % guardado["carpeta"]
        elif marcadas and cfg.max_guardados == 0:
            resumen += ("\n\nNo se han guardado las versiones anteriores: "
                        "'Guardar ficheros de' esta a 0.")
        if fallidos:
            resumen += "\n\nNo se han podido actualizar:\n" + "\n".join(fallidos[:10])
        if error_registro:
            resumen += "\n\nNo se ha podido guardar el registro de origenes:\n" \
                + error_registro
        if fallidos or error_registro:
            messagebox.showwarning(TITULO, resumen, parent=self)
        else:
            messagebox.showinfo(TITULO, resumen, parent=self)

    def _guardar_versiones(self, carpeta, filas):
        """Copia al almacen las versiones que se van a sobrescribir."""
        ahora = datetime.now()
        nombre = "%s_Actualizacion_%s" % (ahora.strftime("%Y-%m-%d_%H-%M-%S"),
                                          nombre_carpeta(carpeta))
        almacen = self.config_app.almacen()
        destino = os.path.join(almacen, nombre)
        sufijo = 2
        while os.path.exists(destino):
            destino = os.path.join(almacen, "%s_%d" % (nombre, sufijo))
            sufijo += 1
        contenido = []
        try:
            os.makedirs(destino)
            for fila in filas:
                shutil.copy2(fila["local"], os.path.join(destino, fila["nombre"]))
                try:
                    octetos = os.path.getsize(fila["local"])
                except OSError:
                    octetos = 0
                contenido.append({"nombre": fila["nombre"], "origen": fila["origen"],
                                  "bytes": octetos})
            with open(os.path.join(destino, MARCADOR_GUARDADO), "w", encoding="utf-8") as f:
                json.dump({
                    "programa": FIRMA_PROGRAMA,
                    "version": 1,
                    "tipo": "actualizacion",
                    "fecha": ahora.strftime("%d/%m/%Y %H:%M:%S"),
                    "carpeta_actualizada": carpeta,
                    "rutas": [{"ruta": carpeta, "extensiones": [],
                               "filtros": filtros_vacios()}],
                    "ficheros": contenido,
                }, f, indent=2, ensure_ascii=False)
        except OSError as error:
            if os.path.isdir(destino):
                shutil.rmtree(destino, ignore_errors=True)
            return None, str(error)
        return {"carpeta": destino, "fecha": ahora.strftime("%d/%m/%Y %H:%M"),
                "total": len(contenido)}, None

    def al_salir(self):
        super().al_salir()
        self._guardar_config()


class DialogoOpciones(tk.Toplevel):
    """Mensaje modal con botones propios (messagebox no deja cambiar los
    textos). self.resultado es la clave del boton pulsado, o None."""

    def __init__(self, padre, titulo, texto, opciones, por_defecto=None):
        padre = padre.winfo_toplevel()
        super().__init__(padre)
        self.resultado = None
        self.title(titulo)
        self.resizable(False, False)
        self.transient(padre)
        self.configure(bg=P["fondo"])

        marco = ttk.Frame(self, padding=18)
        marco.pack(fill="both", expand=True)
        ttk.Label(marco, text=texto, justify="left", wraplength=520).pack(anchor="w")
        botones = ttk.Frame(marco)
        botones.pack(fill="x", pady=(16, 0))
        for clave, etiqueta in reversed(opciones):
            boton = ttk.Button(botones, text=etiqueta,
                               style="Principal.TButton" if clave == por_defecto
                               else "TButton",
                               command=lambda c=clave: self._elegir(c))
            boton.pack(side="right", padx=(6, 0))
            if clave == por_defecto:
                boton.focus_set()
        self.bind("<Escape>", lambda _e: self.destroy())

        colocar_modal(self, padre)

    def _elegir(self, clave):
        self.resultado = clave
        self.destroy()


def colocar_modal(dialogo, padre):
    """Centra un dialogo sobre su ventana y le da el control."""
    dialogo.update_idletasks()
    x = padre.winfo_rootx() + (padre.winfo_width() - dialogo.winfo_reqwidth()) // 2
    y = padre.winfo_rooty() + 120
    dialogo.geometry("+%d+%d" % (max(x, 0), max(y, 0)))
    try:
        dialogo.grab_set()
    except tk.TclError:
        pass


class DialogoColision(tk.Toplevel):
    """Al extraer encima de una carpeta que ya existia, un nombre coincide con
    un fichero distinto. self.resultado es 'sustituir', 'mantener' o None si se
    cancela la extraccion; self.para_todos, si vale para los que quedan."""

    def __init__(self, padre, item, destino, restantes):
        padre = padre.winfo_toplevel()
        super().__init__(padre)
        self.resultado = None
        self.para_todos = False
        self._var_todos = tk.BooleanVar(self, value=False)
        self.title("El fichero ya existe")
        self.resizable(False, False)
        self.transient(padre)
        self.configure(bg=P["fondo"])

        marco = ttk.Frame(self, padding=18)
        marco.pack(fill="both", expand=True)
        ttk.Label(marco, text=item["nombre"], style="Seccion.TLabel").pack(anchor="w")
        ttk.Label(marco, text="Ya hay un fichero con ese nombre en %s, y es distinto."
                  % nombre_carpeta(destino)).pack(anchor="w", pady=(4, 12))

        tabla = ttk.Frame(marco)
        tabla.pack(fill="x")
        local = os.path.join(destino, item["nombre"])
        fechas = [self._fecha(local), self._fecha(item["origen"])]
        for fila, (texto, ruta) in enumerate((("El que ya hay", local),
                                              ("El que se extrae", item["origen"]))):
            fecha, otra = fechas[fila], fechas[1 - fila]
            detalle = "%s   \u00b7   %s" % (
                datetime.fromtimestamp(fecha).strftime("%d/%m/%Y %H:%M:%S")
                if fecha else "fecha desconocida", self._tamano(ruta))
            if fecha and otra and int(fecha) > int(otra):
                detalle += "   \u00b7   mas reciente"
            ttk.Label(tabla, text=texto).grid(row=fila * 2, column=0, sticky="w",
                                              padx=(0, 18))
            ttk.Label(tabla, text=detalle).grid(row=fila * 2, column=1, sticky="w")
            ttk.Label(tabla, text=acortar(ruta, 84), style="Suave.TLabel").grid(
                row=fila * 2 + 1, column=1, sticky="w", pady=(0, 10))

        ttk.Label(marco, text="Si lo sustituyes, el que ya hay se guarda antes en las "
                  "copias guardadas.", style="Suave.TLabel").pack(anchor="w")
        if restantes:
            ttk.Checkbutton(
                marco, variable=self._var_todos,
                text="Aplicar al restante" if restantes == 1
                else "Aplicar a los %d restantes" % restantes).pack(anchor="w", pady=(12, 0))

        botones = ttk.Frame(marco)
        botones.pack(fill="x", pady=(16, 0))
        ttk.Button(botones, text="Cancelar extraccion",
                   command=self.destroy).pack(side="right", padx=(6, 0))
        mantener = ttk.Button(botones, text="Mantener el existente",
                              command=lambda: self.elegir("mantener"))
        mantener.pack(side="right", padx=(6, 0))
        ttk.Button(botones, text="Sustituir", style="Principal.TButton",
                   command=lambda: self.elegir("sustituir")).pack(side="right")
        mantener.focus_set()             # Espacio sin mirar no pisa nada
        self.bind("<Escape>", lambda _e: self.destroy())
        colocar_modal(self, padre)

    @staticmethod
    def _fecha(ruta):
        try:
            return os.path.getmtime(ruta)
        except OSError:
            return None

    @staticmethod
    def _tamano(ruta):
        try:
            return formatear_tamano(os.path.getsize(ruta))
        except OSError:
            return "tamano desconocido"

    def elegir(self, clave):
        self.resultado = clave
        self.para_todos = bool(self._var_todos.get())
        self.destroy()


def preguntar_opciones(padre, titulo, texto, opciones, por_defecto=None):
    dialogo = DialogoOpciones(padre, titulo, texto, opciones, por_defecto)
    padre.wait_window(dialogo)
    return dialogo.resultado


class PantallaDevolver(PantallaRevision):
    """Devuelve a su sitio original los ficheros cambiados en una o varias
    carpetas de copias (CopiaJAVA, CopiaMIXTO... o una copia guardada).

    Flujo: Analizar (en un hilo) -> vista previa -> Devolver marcados.
    Antes de escribir, los originales que se van a sobrescribir se copian al
    almacen (_devoluciones), y la devolucion queda en el historial, desde
    donde se puede deshacer mientras esa copia exista.
    """

    CLAVE = "devolver"
    NOMBRE = "Devolver al origen"
    TAMANO = (1180, 860)
    MINIMO = (900, 600)
    COLUMNAS = (("marca", "", 34, "center", False),
                ("fichero", "Fichero", 220, "w", False),
                ("carpeta", "Carpeta", 130, "w", False),
                ("estado", "Estado", 140, "w", False),
                ("origen", "Original", 440, "w", True))
    ESTADOS = ESTADOS_DEVOLVER
    MARCABLES = MARCABLES_DEVOLVER
    GRUPOS = GRUPOS_DEVOLVER
    TEXTO_APLICAR = "Devolver marcados"

    def __init__(self, app, carpetas=None, analizar=False):
        super().__init__(app)
        self.carpetas = []

        cfg = self.config_app
        self.var_explicacion = tk.StringVar(value="")
        self.var_dias = tk.StringVar(value=str(cfg.devoluciones_dias))
        self.var_max = tk.StringVar(value=str(cfg.devoluciones_max))

        self._construir()
        for carpeta in carpetas or []:
            self._anadir_carpeta(carpeta)
        self._pintar_carpetas()

        if analizar and self.carpetas:
            self.programar(150, self._analizar)

    def recibir(self, carpetas=None):
        """Se ha pedido abrir estando ya en la pila."""
        for carpeta in carpetas or []:
            self._anadir_carpeta(carpeta)
        self._pintar_carpetas()
        if carpetas:
            self._analizar()

    # -- construccion ---------------------------------------------------------

    def _construir(self):
        marco = self.cuerpo
        marco.columnconfigure(0, weight=1)
        marco.rowconfigure(2, weight=1)

        # --- Carpetas de copias ------------------------------------------------
        bloque = ttk.Frame(marco)
        bloque.grid(row=0, column=0, sticky="ew")
        bloque.columnconfigure(0, weight=1)
        titulo = ttk.Frame(bloque)
        titulo.grid(row=0, column=0, sticky="ew")
        ttk.Label(titulo, text="Carpetas con los cambios",
                  style="Seccion.TLabel").pack(side="left")
        ttk.Button(titulo, text="Quitar", style="Barra.TButton",
                   command=self._quitar_carpeta).pack(side="right")
        ttk.Button(titulo, text="Carpeta Constante", style="Barra.TButton",
                   command=self._anadir_constante).pack(side="right", padx=(0, 6))
        ttk.Button(titulo, text="Ultima extraccion", style="Barra.TButton",
                   command=self._anadir_ultima).pack(side="right", padx=(0, 6))
        ttk.Button(titulo, text="+ Anadir carpeta", style="Barra.TButton",
                   command=self._elegir_carpeta).pack(side="right", padx=(0, 6))

        self.tabla_carpetas = ttk.Treeview(bloque, columns=("ruta", "registro"),
                                           show="tree", height=2, selectmode="browse")
        self.tabla_carpetas.column("#0", width=0, stretch=False)
        self.tabla_carpetas.column("ruta", anchor="w", stretch=True)
        self.tabla_carpetas.column("registro", anchor="w", width=300, stretch=False)
        self.tabla_carpetas.grid(row=1, column=0, sticky="ew", pady=(6, 0))
        ttk.Label(bloque,
                  text="Con registro se sabe que ha cambiado y en que lado. Sin el, "
                       "se busca como en Actualizar carpeta y nada sale marcado.",
                  style="Suave.TLabel").grid(row=2, column=0, sticky="w", pady=(4, 0))

        # --- Copias de seguridad ------------------------------------------------
        retencion = ttk.Frame(marco)
        retencion.grid(row=1, column=0, sticky="ew", pady=(12, 0))
        ttk.Label(retencion, text="Copias de lo que se sobrescribe:",
                  style="Suave.TLabel").pack(side="left")
        ttk.Label(retencion, text="se conservan", style="Suave.TLabel").pack(
            side="left", padx=(6, 6))
        ttk.Spinbox(retencion, from_=1, to=TOPE_DIAS_DEVOLUCION, width=4,
                    textvariable=self.var_dias, state="readonly",
                    command=self._cambiar_retencion).pack(side="left")
        ttk.Label(retencion, text="dias, como mucho las ultimas",
                  style="Suave.TLabel").pack(side="left", padx=(6, 6))
        ttk.Spinbox(retencion, from_=1, to=TOPE_DEVOLUCIONES, width=4,
                    textvariable=self.var_max, state="readonly",
                    command=self._cambiar_retencion).pack(side="left")
        ttk.Label(retencion, text="de cada tipo (devoluciones y sustituciones al extraer)",
                  style="Suave.TLabel").pack(side="left", padx=(6, 0))

        self._construir_previa(marco, 2)
        ttk.Label(self.marco_previa, textvariable=self.var_explicacion,
                  style="Suave.TLabel").grid(row=3, column=0, sticky="w", pady=(4, 0))

    # -- carpetas -------------------------------------------------------------

    def _anadir_carpeta(self, ruta):
        if not ruta:
            return
        ruta = os.path.normpath(ruta)
        if normalizar_ruta(ruta) not in {normalizar_ruta(c) for c in self.carpetas}:
            self.carpetas.append(ruta)

    def _pintar_carpetas(self):
        self.tabla_carpetas.delete(*self.tabla_carpetas.get_children())
        if not self.carpetas:
            self.tabla_carpetas.insert("", "end", iid="vacia", values=(
                "(ninguna: anade la carpeta donde has hecho los cambios)", ""))
            return
        for indice, carpeta in enumerate(self.carpetas):
            if not os.path.isdir(carpeta):
                nota = "no existe"
            else:
                registro = leer_registro(carpeta)
                if registro and registro[1]:
                    nota = "con registro de la extraccion"
                elif registro and registro[0]:
                    nota = "registro sin huellas (de la 2.1)"
                else:
                    nota = "sin registro: busqueda por nombre"
            self.tabla_carpetas.insert("", "end", iid=str(indice),
                                       values=(carpeta, nota))

    def _elegir_carpeta(self):
        inicial = self.carpetas[-1] if self.carpetas else (
            self.config_app.destino or directorio_programa())
        ruta = filedialog.askdirectory(parent=self, title="Carpeta con los cambios",
                                       initialdir=inicial)
        if ruta:
            self._anadir_carpeta(ruta)
            self._pintar_carpetas()

    def _anadir_ultima(self):
        carpeta = self.app.ultima_extraccion()
        if not carpeta:
            messagebox.showinfo(TITULO, "No hay ninguna extraccion reciente cuya "
                                "carpeta siga en el disco.", parent=self)
            return
        self._anadir_carpeta(carpeta)
        self._pintar_carpetas()

    def _anadir_constante(self):
        carpeta = self.config_app.carpeta_constante()
        if not os.path.isdir(carpeta):
            messagebox.showinfo(TITULO, "La carpeta Constante no existe:\n%s"
                                % carpeta, parent=self)
            return
        self._anadir_carpeta(carpeta)
        self._pintar_carpetas()

    def _quitar_carpeta(self):
        seleccion = [i for i in self.tabla_carpetas.selection() if i != "vacia"]
        if not seleccion:
            return
        quitada = self.carpetas.pop(int(seleccion[0]))
        self._pintar_carpetas()
        self._poner_filas([f for f in self.filas
                           if normalizar_ruta(f["carpeta"]) != normalizar_ruta(quitada)])

    def _cambiar_retencion(self):
        cfg = self.config_app
        try:
            dias = max(1, min(int(self.var_dias.get()), TOPE_DIAS_DEVOLUCION))
            maximo = max(1, min(int(self.var_max.get()), TOPE_DEVOLUCIONES))
        except (TypeError, ValueError):
            return
        sobrantes = devoluciones_sobrantes(cfg.almacen(), dias, maximo)
        if sobrantes and not messagebox.askyesno(
                TITULO,
                "Con este limite se borran %d copia(s) de seguridad anteriores "
                "(devoluciones, que ya no se podran deshacer, o versiones sustituidas "
                "al extraer).\n\nContinuar?" % len(sobrantes),
                parent=self):
            self.var_dias.set(str(cfg.devoluciones_dias))
            self.var_max.set(str(cfg.devoluciones_max))
            return
        cfg.devoluciones_dias, cfg.devoluciones_max = dias, maximo
        cfg.guardar()
        limpiar_devoluciones(cfg.almacen(), dias, maximo)

    # -- analisis ---------------------------------------------------------------

    def _analizar(self):
        if not self.carpetas:
            messagebox.showinfo(TITULO, "Anade primero la carpeta donde has hecho "
                                "los cambios.", parent=self)
            return
        faltan = [c for c in self.carpetas if not os.path.isdir(c)]
        if faltan:
            messagebox.showerror(TITULO, "Estas carpetas no existen:\n\n%s"
                                 % "\n".join(faltan), parent=self)
            return
        carpetas = list(self.carpetas)
        raices = [r for r in self.config_app.raices_busqueda if os.path.isdir(r)]
        sin_registro = [c for c in carpetas
                        if not (leer_registro(c) or ({}, {}))[0]]
        if sin_registro and not raices:
            messagebox.showwarning(
                TITULO,
                "Estas carpetas no tienen registro de la extraccion y no hay rutas "
                "de busqueda configuradas, asi que no se encontrara su original:\n\n"
                "%s\n\nLas rutas se configuran en Actualizar carpeta."
                % "\n".join(sin_registro), parent=self)

        excluir = [self.config_app.almacen()] + carpetas

        def trabajo(avisar, cancelar):
            filas = []
            for carpeta in carpetas:
                avisar("Analizando " + nombre_carpeta(carpeta) + "...")
                filas.extend(analizar_devolucion(carpeta, raices, excluir, avisar,
                                                 cancelar))
            return filas

        self._lanzar_analisis(trabajo)

    def _fin_analisis(self, filas):
        self._pintar_carpetas()
        self._poner_filas(filas)
        if not filas:
            messagebox.showinfo(TITULO, "Las carpetas no tienen ficheros.", parent=self)

    # -- tabla ------------------------------------------------------------------

    def _al_seleccionar(self):
        fila = self.tabla.seleccionada() if self.tabla else None
        texto = EXPLICACION_DEVOLVER.get(fila["estado"], "") if fila else ""
        if fila and en_otra_rama(fila):
            texto += "  Se extrajo en '%s' y el repo esta en '%s'." % (
                fila["rama"], fila["rama_actual"])
        self.var_explicacion.set(texto)
        super()._al_seleccionar()

    def _elegir_origen(self):
        fila = self.tabla.seleccionada()
        if fila is None:
            return
        if fila["estado"] == "no_registrado":
            messagebox.showinfo(TITULO, "Este fichero no viene de la extraccion "
                                "(es nuevo o lo has renombrado), asi que no se "
                                "devuelve a ningun sitio.", parent=self)
            return
        if len(fila["candidatos"]) > 1:
            dialogo = VentanaElegirOrigen(self, fila["nombre"], fila["candidatos"])
            self.wait_window(dialogo)
            elegido = dialogo.resultado
        else:
            inicial = os.path.dirname(fila["origen"] or fila.get("perdido") or "")
            if not os.path.isdir(inicial):
                raices = [r for r in self.config_app.raices_busqueda if os.path.isdir(r)]
                inicial = raices[0] if raices else directorio_programa()
            elegido = filedialog.askopenfilename(
                parent=self, title="Original de " + fila["nombre"], initialdir=inicial)
        if not elegido:
            return
        if normalizar_ruta(elegido) == normalizar_ruta(fila["local"]):
            messagebox.showerror(TITULO, "Ese es el propio fichero de la copia, "
                                 "no su original.", parent=self)
            return
        fila["origen"] = os.path.normpath(elegido)
        fila["via"] = "elegido"
        fila.pop("perdido", None)
        evaluar_devolucion(fila)
        fila["rama_actual"] = rama_git(os.path.dirname(fila["origen"]))
        self.tabla.pintar()

    # -- aplicar --------------------------------------------------------------

    def _aplicar(self):
        cfg = self.config_app
        marcadas = [f for f in self.filas
                    if f["marcado"] and f["estado"] in MARCABLES_DEVOLVER and f["origen"]]
        if not marcadas:
            return

        # La rama se vuelve a mirar ahora: puede haber cambiado desde el analisis.
        cache = {}
        for fila in marcadas:
            fila["rama_actual"] = rama_git(os.path.dirname(fila["origen"]), cache)
        self._pintar_resumen()
        ajenas = [f for f in marcadas if en_otra_rama(f)]
        if ajenas:
            lista = "\n".join("- %s: de '%s' a '%s'" % (f["nombre"], f["rama"],
                                                       f["rama_actual"])
                              for f in ajenas[:10])
            if len(ajenas) > 10:
                lista += "\n- ... y %d mas" % (len(ajenas) - 10)
            if not messagebox.askyesno(
                    TITULO,
                    "El repositorio ya no esta en la rama de la que extrajiste. Vas a "
                    "devolver %d fichero(s) a otra rama:\n\n%s\n\nDevolverlos igualmente?"
                    % (len(ajenas), lista), default="no", parent=self):
                return
        arriesgadas = [f for f in marcadas if f["estado"] != "cambiado"]
        if arriesgadas:
            lista = "\n".join("- " + f["nombre"] for f in arriesgadas[:10])
            if len(arriesgadas) > 10:
                lista += "\n- ... y %d mas" % (len(arriesgadas) - 10)
            if not messagebox.askyesno(
                    TITULO,
                    "Vas a sobrescribir %d original(es) que tambien han cambiado por "
                    "su lado, o de los que no se sabe:\n\n%s\n\nLo que tengan ahora se "
                    "guarda en la copia de seguridad y se puede deshacer desde el "
                    "historial. Continuar?" % (len(arriesgadas), lista), parent=self):
                return

        # 1. Nada debe haber cambiado desde el analisis. Si algo se ha movido,
        #    ese fichero se salta y se avisa: hay que volver a analizar.
        validas, movidas = [], []
        for fila in marcadas:
            if (huella_fichero(fila["local"]) != fila["h_local"]
                    or huella_fichero(fila["origen"]) != fila["h_origen"]):
                movidas.append(fila["nombre"])
            else:
                validas.append(fila)
        if not validas:
            messagebox.showwarning(TITULO, "Los ficheros han cambiado desde el "
                                   "analisis. Vuelve a analizar.", parent=self)
            return

        # 2. Copia de seguridad de los originales. Sin ella no se toca nada:
        #    poder deshacer es parte de la funcion, no un extra.
        copia, error = self._copia_seguridad(validas)
        if error:
            messagebox.showerror(TITULO, "No se ha podido guardar la copia de "
                                 "seguridad de los originales, asi que no se ha "
                                 "devuelto nada:\n%s" % error, parent=self)
            return

        # 3. Escribir.
        devueltas, fallidos = [], []
        for fila in validas:
            try:
                shutil.copy2(fila["local"], fila["origen"])
                fila["aplicado"] = True
                devueltas.append(fila)
            except OSError as err:
                fila["aplicado"] = False
                fallidos.append("%s: %s" % (fila["nombre"], err))
        self._cerrar_copia_seguridad(copia, validas)

        # 4. Registro de cada carpeta: el original de cada fichero y, donde
        #    copia y original son ahora iguales, la nueva huella de referencia.
        errores_registro = self._actualizar_registros()

        # 5. Historial y limpieza de copias viejas.
        if devueltas:
            cfg.anadir_historial_devolucion(
                sorted({f["carpeta"] for f in devueltas}, key=str.lower),
                [(f["origen"], f["nombre"]) for f in devueltas], copia["carpeta"])
        else:
            borrar_carpeta_guardada(copia["carpeta"])
        cfg.guardar()
        limpiar_devoluciones(cfg.almacen(), cfg.devoluciones_dias, cfg.devoluciones_max)
        for fila in devueltas:
            fila["estado"], fila["marcado"] = "devuelto", False
            fila["h_origen"] = fila["h_local"]
        self.tabla.pintar()

        resumen = "Se han devuelto %d fichero(s) a su sitio original." % len(devueltas)
        if devueltas:
            resumen += ("\n\nLos originales anteriores estan guardados en:\n%s\n\n"
                        "Se puede deshacer desde Historial durante %d dia(s) o hasta "
                        "%d devoluciones mas." % (copia["carpeta"], cfg.devoluciones_dias,
                                                  cfg.devoluciones_max - 1))
        if movidas:
            resumen += ("\n\nNo se han tocado porque cambiaron desde el analisis:\n"
                        + "\n".join(movidas[:10]))
        if fallidos:
            resumen += "\n\nNo se han podido escribir:\n" + "\n".join(fallidos[:10])
        if errores_registro:
            resumen += "\n\nNo se ha podido actualizar el registro de:\n" \
                + "\n".join(errores_registro)
        if movidas or fallidos or errores_registro:
            messagebox.showwarning(TITULO, resumen, parent=self)
        else:
            messagebox.showinfo(TITULO, resumen, parent=self)

    def _copia_seguridad(self, filas):
        """Copia los originales que se van a sobrescribir. Devuelve
        ({carpeta, ficheros}, None) o (None, error). El marcador se escribe ya
        aqui, con todo pendiente: si algo se corta a medias, la carpeta queda
        firmada y la limpieza automatica la puede borrar."""
        ahora = datetime.now()
        base = os.path.join(self.config_app.almacen(), CARPETA_DEVOLUCIONES)
        nombre = ahora.strftime("%Y-%m-%d_%H-%M-%S") + "_Devolucion"
        carpeta = os.path.join(base, nombre)
        sufijo = 2
        while os.path.exists(carpeta):
            carpeta = os.path.join(base, "%s_%d" % (nombre, sufijo))
            sufijo += 1
        usados = set()
        ficheros = []
        try:
            os.makedirs(carpeta)
            for fila in filas:
                guardado = nombre_unico(carpeta, fila["nombre"], usados)
                shutil.copy2(fila["origen"], os.path.join(carpeta, guardado))
                fila["guardado_como"] = guardado
                ficheros.append(fila)
            datos = {"carpeta": carpeta, "fecha": ahora, "ficheros": ficheros}
            self._escribir_marcador(datos)
        except OSError as error:
            if os.path.isdir(carpeta):
                shutil.rmtree(carpeta, ignore_errors=True)
            return None, str(error)
        return datos, None

    def _cerrar_copia_seguridad(self, datos, filas):
        try:
            self._escribir_marcador(datos)
        except OSError:
            pass

    @staticmethod
    def _escribir_marcador(datos):
        ahora = datos["fecha"]
        with open(os.path.join(datos["carpeta"], MARCADOR_GUARDADO), "w",
                  encoding="utf-8") as f:
            json.dump({
                "programa": FIRMA_PROGRAMA,
                "version": 1,
                "tipo": "devolucion",
                "fecha": ahora.strftime("%d/%m/%Y %H:%M:%S"),
                "marca_tiempo": time.mktime(ahora.timetuple()),
                "ficheros": [{
                    "nombre": f["guardado_como"],
                    "original": f["origen"],
                    "copia": f["local"],
                    "carpeta_copia": f["carpeta"],
                    "nombre_copia": f["nombre"],
                    "huella_previa": f["h_origen"],
                    "huella_nueva": f["h_local"],
                    "bytes": os.path.getsize(os.path.join(datos["carpeta"],
                                                          f["guardado_como"])),
                    "aplicado": bool(f.get("aplicado")),
                } for f in datos["ficheros"]],
            }, f, indent=2, ensure_ascii=False)

    def _actualizar_registros(self):
        errores = []
        por_carpeta = {}
        for fila in self.filas:
            por_carpeta.setdefault(fila["carpeta"], []).append(fila)
        for carpeta, filas in por_carpeta.items():
            registro = leer_registro_completo(carpeta)
            if registro is None and not any(f.get("aplicado") for f in filas):
                continue          # sin registro y sin cambios: no se crea nada
            registro = registro or {"origenes": {}, "huellas": {}, "ramas": {}}
            origenes, huellas, ramas = (registro["origenes"], registro["huellas"],
                                        registro["ramas"])
            bases, cache = {}, {}
            for fila in filas:
                if not fila["origen"] or fila["estado"] == "no_registrado":
                    continue
                origenes[fila["nombre"]] = fila["origen"]
                if fila.get("aplicado") or fila["estado"] == "igual":
                    if fila["h_local"]:
                        huellas[fila["nombre"]] = fila["h_local"]
                        bases[fila["nombre"]] = fila["local"]
                        fila["rama"] = fila["rama_actual"] = ramas[fila["nombre"]] = \
                            rama_git(os.path.dirname(fila["origen"]), cache)
            try:
                escribir_registro_origenes(carpeta, origenes, huellas, ramas)
                actualizar_base(carpeta, bases)
            except OSError as error:
                errores.append("%s (%s)" % (carpeta, error))
        return errores


def deshacer_devolucion(padre, config, entrada):
    """Vuelve a poner los originales que sobrescribio una devolucion.

    Si un original se ha vuelto a tocar despues, se pregunta. Antes de
    restaurar, lo que hay ahora se guarda en _antes_de_deshacer dentro de la
    misma copia de seguridad. Devuelve True si se ha restaurado algo.
    """
    carpeta = entrada.get("copia_seguridad", "")
    datos = leer_contenido_guardado(carpeta) if carpeta else None
    if not datos or datos.get("tipo") != "devolucion":
        messagebox.showinfo(TITULO, "La copia de seguridad de esta devolucion ya no "
                            "existe (se limpio por antiguedad o por numero), asi que "
                            "no se puede deshacer.", parent=padre)
        return False
    ficheros = [f for f in datos.get("ficheros") or [] if f.get("aplicado")]
    if not ficheros:
        messagebox.showinfo(TITULO, "No hay nada que deshacer.", parent=padre)
        return False

    seguros, tocados = [], []
    for fichero in ficheros:
        actual = huella_fichero(fichero.get("original", ""))
        if actual is None or actual == fichero.get("huella_nueva"):
            seguros.append(fichero)
        else:
            tocados.append(fichero)

    elegidos = seguros
    if tocados:
        lista = "\n".join("- " + os.path.basename(f["original"]) for f in tocados[:10])
        opciones = [("todos", "Restaurar todos"), ("cancelar", "Cancelar")]
        if seguros:
            opciones.insert(1, ("seguros", "Solo los %d sin tocar" % len(seguros)))
        eleccion = preguntar_opciones(
            padre, "Deshacer devolucion",
            "%d original(es) se han vuelto a modificar despues de la devolucion:\n\n"
            "%s\n\nSi los restauras, lo que tienen ahora se guarda aparte en la copia "
            "de seguridad (%s)." % (len(tocados), lista, SUBCARPETA_ANTES_DESHACER),
            opciones, por_defecto="seguros" if seguros else "cancelar")
        if eleccion == "todos":
            elegidos = seguros + tocados
        elif eleccion != "seguros":
            return False
    elif not messagebox.askyesno(
            TITULO, "Se van a restaurar %d original(es) tal como estaban antes de la "
            "devolucion del %s %s.\n\nContinuar?" % (
                len(seguros), entrada.get("fecha", ""), entrada.get("hora", "")),
            parent=padre):
        return False

    aparte = os.path.join(carpeta, SUBCARPETA_ANTES_DESHACER)
    usados = set()
    restaurados, fallidos = [], []
    for fichero in elegidos:
        original = fichero["original"]
        try:
            if os.path.isfile(original):
                os.makedirs(aparte, exist_ok=True)
                shutil.copy2(original, os.path.join(
                    aparte, nombre_unico(aparte, os.path.basename(original), usados)))
            os.makedirs(os.path.dirname(original), exist_ok=True)
            shutil.copy2(os.path.join(carpeta, fichero["nombre"]), original)
            restaurados.append(fichero)
        except OSError as error:
            fallidos.append("%s: %s" % (os.path.basename(original), error))

    # La referencia de la copia vuelve a ser el original restaurado: asi esos
    # ficheros salen otra vez como 'Cambiado' y se pueden volver a devolver.
    por_carpeta = {}
    for fichero in restaurados:
        por_carpeta.setdefault(fichero.get("carpeta_copia", ""), []).append(fichero)
    for carpeta_copia, lista in por_carpeta.items():
        registro = leer_registro(carpeta_copia) if carpeta_copia else None
        if not registro:
            continue
        origenes, huellas = registro
        bases = {}
        for fichero in lista:
            nombre = fichero.get("nombre_copia")
            if nombre in origenes and normalizar_ruta(origenes[nombre]) == \
                    normalizar_ruta(fichero["original"]) and fichero.get("huella_previa"):
                huellas[nombre] = fichero["huella_previa"]
                bases[nombre] = os.path.join(carpeta, fichero["nombre"])
        try:
            escribir_registro_origenes(carpeta_copia, origenes, huellas)
            actualizar_base(carpeta_copia, bases)
        except OSError:
            pass

    if restaurados:
        entrada["deshecha"] = datetime.now().strftime("%d/%m/%Y %H:%M")
        config.anadir_historial_deshacer(entrada, [f["original"] for f in restaurados])
        config.guardar()
    texto = "Se han restaurado %d original(es)." % len(restaurados)
    if fallidos:
        texto += "\n\nNo se han podido restaurar:\n" + "\n".join(fallidos[:10])
        messagebox.showwarning(TITULO, texto, parent=padre)
    else:
        messagebox.showinfo(TITULO, texto, parent=padre)
    return bool(restaurados)


class PantallaHistorial(Pantalla):
    """Historial con filtro (texto, tipo y fechas), exportacion a CSV y
    Deshacer para las devoluciones al origen."""

    CLAVE = "historial"
    NOMBRE = "Historial"
    TAMANO = (1160, 560)
    MINIMO = (800, 380)

    def __init__(self, app):
        super().__init__(app)
        self.visibles = []            # indices de config.historial en pantalla

        self.var_texto = tk.StringVar()
        self.var_tipo = tk.StringVar(value=TIPOS_HISTORIAL[0][1])
        self.var_desde = tk.StringVar()
        self.var_hasta = tk.StringVar()

        marco = self.cuerpo

        # --- Filtros ----------------------------------------------------------
        filtros = ttk.Frame(marco)
        filtros.pack(side="top", fill="x", pady=(0, 10))
        filtros.columnconfigure(1, weight=1)
        ttk.Label(filtros, text="Buscar").grid(row=0, column=0, padx=(0, 6))
        ttk.Entry(filtros, textvariable=self.var_texto).grid(row=0, column=1, sticky="ew")
        ttk.Label(filtros, text="Tipo").grid(row=0, column=2, padx=(14, 6))
        combo = ttk.Combobox(filtros, textvariable=self.var_tipo, state="readonly",
                             values=[t for _, t in TIPOS_HISTORIAL], width=15)
        combo.grid(row=0, column=3)
        combo.bind("<<ComboboxSelected>>", lambda _e: self.rellenar())
        ttk.Label(filtros, text="Desde").grid(row=0, column=4, padx=(14, 6))
        ttk.Entry(filtros, textvariable=self.var_desde, width=11).grid(row=0, column=5)
        ttk.Label(filtros, text="Hasta").grid(row=0, column=6, padx=(10, 6))
        ttk.Entry(filtros, textvariable=self.var_hasta, width=11).grid(row=0, column=7)
        ttk.Button(filtros, text="Limpiar", style="Barra.TButton",
                   command=self._limpiar_filtros).grid(row=0, column=8, padx=(10, 0))
        self.etiqueta_aviso_fecha = ttk.Label(
            filtros, text="Fechas como 03/12/2026. Busca en carpetas, ficheros, ramas y tipos.",
            style="Suave.TLabel")
        self.etiqueta_aviso_fecha.grid(row=1, column=0, columnspan=9, sticky="w",
                                       pady=(4, 0))
        for var in (self.var_texto, self.var_desde, self.var_hasta):
            var.trace_add("write", lambda *_: self.rellenar())

        # --- Pie ----------------------------------------------------------------
        pie = ttk.Frame(marco)
        pie.pack(side="bottom", fill="x", pady=(10, 0))
        self.etiqueta_total = ttk.Label(pie, text="")
        self.etiqueta_total.pack(side="left")
        ttk.Button(pie, text="Vaciar historial",
                   command=self.vaciar).pack(side="right")
        ttk.Button(pie, text="Exportar CSV...",
                   command=self.exportar).pack(side="right", padx=(0, 6))
        self.boton_deshacer = ttk.Button(pie, text="Deshacer devolucion",
                                         command=self.deshacer)
        self.boton_deshacer.pack(side="right", padx=(0, 6))
        self.boton_deshacer.state(["disabled"])

        # --- Tabla --------------------------------------------------------------
        columnas = ("fecha", "hora", "tipo", "total", "rama", "origen", "destino")
        self.tabla = ttk.Treeview(marco, columns=columnas, show="headings", height=14,
                                  selectmode="browse")
        cabeceras = {
            "fecha": ("Fecha", 84, "center"),
            "hora": ("Hora", 70, "center"),
            "tipo": ("Tipo", 150, "center"),
            "total": ("Ficheros", 66, "center"),
            "rama": ("Rama", 120, "w"),
            "origen": ("Origen", 280, "w"),
            "destino": ("Destino", 280, "w"),
        }
        for clave, (texto, ancho, alineacion) in cabeceras.items():
            self.tabla.heading(clave, text=texto)
            self.tabla.column(clave, width=ancho, anchor=alineacion)
        barra = ttk.Scrollbar(marco, orient="vertical", command=self.tabla.yview)
        self.tabla.configure(yscrollcommand=barra.set)
        barra.pack(side="right", fill="y")
        self.tabla.pack(side="left", fill="both", expand=True)
        self.tabla.bind("<<TreeviewSelect>>", lambda _e: self._refrescar_deshacer())
        self.menu = MenuContextual(self.tabla, self._opciones_menu)

        self.rellenar()

    # -- filtro ---------------------------------------------------------------

    def _tipo_elegido(self):
        texto = self.var_tipo.get()
        for clave, etiqueta in TIPOS_HISTORIAL:
            if etiqueta == texto:
                return clave
        return ""

    @staticmethod
    def texto_tipo(entrada):
        tipo = tipo_historial(entrada)
        if tipo == "devolucion":
            return "Devolucion (deshecha)" if entrada.get("deshecha") else "Devolucion"
        if tipo == "deshacer":
            return "Deshacer devolucion"
        if tipo == "actualizacion":
            return "Actualizacion"
        return entrada.get("extension", "") or TEXTO_TODOS

    def _filtrados(self):
        """Indices de las entradas que pasan el filtro. Una fecha mal escrita
        no filtra nada y lo dice, en vez de vaciar la tabla."""
        texto = self.var_texto.get().strip().lower()
        tipo = self._tipo_elegido()
        aviso = ""
        try:
            desde = leer_fecha(self.var_desde.get())
            hasta = leer_fecha(self.var_hasta.get())
        except ValueError as error:
            desde = hasta = None
            aviso = "Fecha no valida: %s (usa 03/12/2026)" % error
        self.etiqueta_aviso_fecha.config(
            text=aviso or "Fechas como 03/12/2026. Busca en carpetas, ficheros, ramas y tipos.",
            style="Estado.TLabel" if aviso else "Suave.TLabel")

        indices = []
        for indice, entrada in enumerate(self.config_app.historial):
            if tipo and tipo_historial(entrada) != tipo:
                continue
            if desde or hasta:
                try:
                    fecha = datetime.strptime(entrada.get("fecha", ""), "%d/%m/%Y")
                except ValueError:
                    continue
                if (desde and fecha < desde) or (hasta and fecha > hasta):
                    continue
            if texto:
                pajar = " ".join([self.texto_tipo(entrada), entrada.get("destino", "")]
                                 + list(entrada.get("ramas") or [])
                                 + list(entrada.get("origenes") or [entrada.get("origen", "")])
                                 + list(entrada.get("originales") or [])).lower()
                if texto not in pajar:
                    continue
            indices.append(indice)
        return indices

    def _limpiar_filtros(self):
        self.var_tipo.set(TIPOS_HISTORIAL[0][1])
        for var in (self.var_texto, self.var_desde, self.var_hasta):
            var.set("")
        self.rellenar()

    def rellenar(self):
        self.tabla.delete(*self.tabla.get_children())
        self.visibles = self._filtrados()
        for indice in self.visibles:
            entrada = self.config_app.historial[indice]
            origenes = entrada.get("origenes") or [entrada.get("origen", "")]
            origen = acortar(origenes[0] if origenes else "", 44)
            if len(origenes) > 1:
                origen += "  (+%d)" % (len(origenes) - 1)
            self.tabla.insert("", "end", iid=str(indice), values=(
                entrada.get("fecha", ""),
                entrada.get("hora", ""),
                self.texto_tipo(entrada),
                entrada.get("total", 0),
                ", ".join(entrada.get("ramas") or []),
                origen,
                entrada.get("destino", ""),
            ))

        total = len(self.config_app.historial)
        if total == 0:
            texto = "No hay nada registrado."
        elif len(self.visibles) == total:
            texto = "1 entrada registrada." if total == 1 else \
                "%d entradas registradas." % total
        else:
            texto = "%d de %d entradas." % (len(self.visibles), total)
        self.etiqueta_total.config(text=texto)
        self._refrescar_deshacer()

    # -- deshacer -------------------------------------------------------------

    def _entrada_seleccionada(self):
        seleccion = self.tabla.selection()
        if not seleccion:
            return None
        indice = int(seleccion[0])
        if indice >= len(self.config_app.historial):
            return None
        return self.config_app.historial[indice]

    @staticmethod
    def _rutas_entrada(entrada):
        """(copia, original) de una operacion. Suelen ser carpetas; en una
        devolucion de un solo fichero, el original es ese fichero."""
        origen = entrada.get("origen", "")
        tipo = tipo_historial(entrada)
        if tipo == "extraccion":
            return entrada.get("destino", ""), origen
        if tipo == "actualizacion":
            return entrada.get("destino", ""), ""
        originales = [str(o) for o in entrada.get("originales") or []]
        if len(originales) < 2:
            return origen, originales[0] if originales else ""
        try:
            return origen, os.path.commonpath([os.path.dirname(o) for o in originales])
        except ValueError:               # en unidades distintas no hay carpeta comun
            return origen, ""

    def _opciones_menu(self):
        entrada = self._entrada_seleccionada()
        if not entrada:
            return []
        sustituidos = entrada.get("sustituidos", "")
        datos = leer_contenido_guardado(sustituidos) if sustituidos else None
        return opciones_rutas(self, *self._rutas_entrada(entrada)) + [
            None,
            ("Ver versiones sustituidas",
             (lambda: self.app._abrir_contenido(sustituidos, datos)) if datos else None),
            ("Deshacer devolucion",
             self.deshacer if self._se_puede_deshacer(entrada) else None),
        ]

    @staticmethod
    def _se_puede_deshacer(entrada):
        return bool(entrada and tipo_historial(entrada) == "devolucion"
                    and not entrada.get("deshecha"))

    def _refrescar_deshacer(self):
        se_puede = self._se_puede_deshacer(self._entrada_seleccionada())
        self.boton_deshacer.state(["!disabled"] if se_puede else ["disabled"])

    def deshacer(self):
        entrada = self._entrada_seleccionada()
        if not self._se_puede_deshacer(entrada):
            return
        if deshacer_devolucion(self, self.config_app, entrada):
            self.rellenar()

    # -- exportar y vaciar ------------------------------------------------------

    def exportar(self):
        """Exporta lo que se ve (con el filtro aplicado) a CSV.

        Separador ';' y BOM UTF-8: es lo que Excel en espanol abre bien con
        doble clic, con acentos y sin mezclar columnas."""
        if not self.visibles:
            messagebox.showinfo(TITULO, "No hay nada que exportar.", parent=self)
            return
        ruta = filedialog.asksaveasfilename(
            parent=self, title="Exportar historial", defaultextension=".csv",
            initialfile="historial_extractj_%s.csv" % datetime.now().strftime("%Y-%m-%d"),
            filetypes=[("CSV", "*.csv"), ("Todos los ficheros", "*.*")])
        if not ruta:
            return
        try:
            with open(ruta, "w", encoding="utf-8-sig", newline="") as fichero:
                escritor = csv.writer(fichero, delimiter=";")
                escritor.writerow(["Fecha", "Hora", "Tipo", "Ficheros", "Origen",
                                   "Destino", "Originales", "Rama"])
                for indice in self.visibles:
                    entrada = self.config_app.historial[indice]
                    origenes = entrada.get("origenes") or [entrada.get("origen", "")]
                    escritor.writerow([
                        entrada.get("fecha", ""), entrada.get("hora", ""),
                        self.texto_tipo(entrada), entrada.get("total", 0),
                        " | ".join(o for o in origenes if o),
                        entrada.get("destino", ""),
                        " | ".join(entrada.get("originales") or []),
                        " | ".join(entrada.get("ramas") or []),
                    ])
        except OSError as error:
            messagebox.showerror(TITULO, "No se ha podido exportar:\n%s" % error,
                                 parent=self)
            return
        messagebox.showinfo(TITULO, "Exportadas %d entradas a:\n%s"
                            % (len(self.visibles), ruta), parent=self)

    def vaciar(self):
        if not self.config_app.historial:
            return
        if not messagebox.askyesno(
            TITULO,
            "Se va a borrar todo el historial (tambien lo que no se ve con el "
            "filtro). Esta accion no se puede deshacer.\n\n"
            "Las devoluciones dejaran de poder deshacerse desde aqui, aunque sus "
            "copias de seguridad siguen en el almacen hasta que se limpien.\n\n"
            "Continuar?",
            parent=self,
        ):
            return
        self.config_app.historial = []
        self.config_app.guardar()
        self.rellenar()


# ---------------------------------------------------------------------------
# Ventana principal
# ---------------------------------------------------------------------------

class Aplicacion(tk.Tk):

    def __init__(self):
        super().__init__()

        self.config_app = Configuracion()
        self.cola = queue.Queue()
        self.hilo = None
        self._evento_cancelar = threading.Event()

        self._ancho_fijado = False

        # Pantallas abiertas encima de la principal, la visible al final.
        self.pila = []
        self._ancho_principal = None     # el que tenia al abrir una pantalla
        self._foco_previo = []           # foco de cada nivel, para devolverlo
        self._carpeta_en_curso = ""      # nombre escrito en la ultima extraccion
        self._propiedad_vista = (None, False)   # cache de _se_extrae_encima

        # Recientes con cambios sin devolver: se calcula en un hilo aparte.
        self._marcas = []                # (carpeta, boton, ayuda) de cada tarjeta
        self._cambios = {}               # {carpeta normalizada: (firma, cuantos)}
        self._revision = None            # (hilo, Event, cola) en marcha
        self._tarea_revision = None
        self._extrayendo = False         # con una copia en marcha no se navega
        self._cerrar_al_terminar = False

        # Extensiones que la global escribio en las lineas la ultima vez que se
        # aplico. Al arrancar no se ha aplicado nada, aunque el campo traiga
        # un valor guardado del config.
        self._global_aplicada = []
        self._tarea_global = None

        # Cada linea de origen es un dict: marco, StringVar de ruta y de
        # extensiones, dict de filtros y la etiqueta que los resume.
        self.lineas = []

        self.title(TITULO)
        self.minsize(ANCHO_MINIMO, ALTO_MINIMO)

        self.var_extension = tk.StringVar(value=self.config_app.extension)
        self.var_destino = tk.StringVar(value=self.config_app.destino)
        # No se recuerda entre sesiones: arrancar con el nombre de la ultima vez
        # meteria sin querer otra extraccion en esa carpeta.
        self.var_nombre_carpeta = tk.StringVar()
        self.var_estado = tk.StringVar(value="Listo.")
        self.var_contador = tk.StringVar(value="")
        self.var_abrir = tk.BooleanVar(value=self.config_app.abrir_al_terminar)
        self.var_sustituir = tk.BooleanVar(value=self.config_app.sustituir_al_cargar)
        self.var_incluir = tk.StringVar()
        self.var_excluir = tk.StringVar()
        self.var_modo_filtro = tk.StringVar(
            value=dict(MODOS_FILTRO)[self.config_app.filtro_modo])
        self.var_busqueda_fav = tk.StringVar()
        self.var_max_recientes = tk.StringVar(value=str(self.config_app.max_recientes))
        self.var_max_guardados = tk.StringVar(value=str(self.config_app.max_guardados))
        self.var_tema = tk.StringVar(value=dict(TEMAS)[self.config_app.tema])
        self._tema_aplicado = None

        # El tema se aplica ANTES de construir nada, para que todo nazca ya
        # con sus colores y no haya un parpadeo en claro al arrancar.
        self.estilo = ttk.Style(self)
        try:
            self.estilo.theme_use("clam")
        except tk.TclError:
            pass
        self._aplicar_tema(repintar=False)
        self._construir_interfaz()
        self._anadir_linea()
        self._refrescar_favoritos()
        self._refrescar_recientes()

        # Un solo manejador de rueda para los tres paneles: mira que hay bajo
        # el puntero y desplaza el panel que lo contiene.
        self.bind_all("<MouseWheel>", self._rueda_global)
        self.bind_all("<Button-4>", self._rueda_global)    # Linux
        self.bind_all("<Button-5>", self._rueda_global)

        # Cualquier Toplevel que se abra (filtros, opciones, el dialogo de
        # nombre de favorito) recibe la barra de titulo del tema al mostrarse.
        self.bind_class("Toplevel", "<Map>", self._al_mostrar_toplevel, add="+")
        self.after(50, lambda: pintar_barra_titulo(self, self._tema_aplicado == "oscuro"))
        self.after(SEGUNDOS_VIGILAR_SISTEMA * 1000, self._vigilar_tema_sistema)

        self.protocol("WM_DELETE_WINDOW", self._cerrar)
        self._enlazar_atajos()
        # Los cambios se hacen en otro programa: al volver a esta ventana se
        # miran de nuevo. Si no ha cambiado nada, solo cuesta leer las fechas.
        self.bind("<Activate>", lambda e: self._programar_revision()
                  if e.widget is self else None)

        # Copias de devoluciones caducadas: se limpian al arrancar, ademas de
        # tras cada devolucion, por si el programa ha estado dias cerrado.
        cfg = self.config_app
        self.after(1500, lambda: limpiar_devoluciones(
            cfg.almacen(), cfg.devoluciones_dias, cfg.devoluciones_max))

    # -- estilos ------------------------------------------------------------

    def _tema_efectivo(self):
        """'claro' u 'oscuro': resuelve 'sistema' leyendo Windows."""
        if self.config_app.tema == "sistema":
            return tema_de_windows()
        return self.config_app.tema

    def _aplicar_tema(self, repintar=True):
        """Carga la paleta del tema efectivo y repinta lo que haga falta.

        Los widgets ttk se actualizan solos al reconfigurar sus estilos. Lo que
        NO es ttk hay que tocarlo a mano: la ventana raiz, los lienzos de los
        paneles, las estrellas de recientes, las pantallas abiertas y los
        dialogos.
        """
        nombre = self._tema_efectivo()
        P.clear()
        P.update(PALETAS[nombre])
        self._tema_aplicado = nombre

        self.configure(bg=P["fondo"])
        self._configurar_estilos()
        self._opciones_tk_clasico()

        if not repintar:
            return
        for panel in list(PanelDesplazable.instancias):
            try:
                panel.repintar()
            except tk.TclError:
                PanelDesplazable.instancias.remove(panel)
        self._refrescar_recientes()          # las estrellas son tk.Button
        for pantalla in self.pila:
            pantalla.repintar_tema()
        pintar_barra_titulo(self, nombre == "oscuro")
        for hijo in self.winfo_children():
            if isinstance(hijo, tk.Toplevel) and not hijo.overrideredirect():
                hijo.configure(bg=P["fondo"])
                pintar_barra_titulo(hijo, nombre == "oscuro")

    def _opciones_tk_clasico(self):
        """Colores por defecto para widgets tk clasicos que crea tkinter por su
        cuenta: el dialogo de simpledialog (nombre de favorito) y la lista
        desplegable de los Combobox. Solo afecta a los que se creen despues,
        que es justo lo que se quiere: se crean al abrirlos."""
        opciones = {
            "*Background": P["fondo"],
            "*Foreground": P["texto"],
            "*highlightBackground": P["fondo"],
            "*Entry.Background": P["campo"],
            "*Entry.Foreground": P["texto"],
            "*Entry.insertBackground": P["texto"],
            "*Entry.selectBackground": P["seleccion"],
            "*Entry.selectForeground": P["seleccion_texto"],
            "*Button.Background": P["boton"],
            "*Button.Foreground": P["texto"],
            "*Button.activeBackground": P["boton_activo"],
            "*Button.activeForeground": P["texto"],
            "*TCombobox*Listbox.background": P["campo"],
            "*TCombobox*Listbox.foreground": P["texto"],
            "*TCombobox*Listbox.selectBackground": P["seleccion"],
            "*TCombobox*Listbox.selectForeground": P["seleccion_texto"],
        }
        for patron, valor in opciones.items():
            self.option_add(patron, valor)

    def _cambiar_tema(self, _evento=None):
        texto = self.var_tema.get()
        for clave, etiqueta in TEMAS:
            if etiqueta == texto:
                self.config_app.tema = clave
        self.config_app.guardar()
        self._aplicar_tema()

    def _vigilar_tema_sistema(self):
        """En modo Sistema, mira cada pocos segundos si Windows ha cambiado.

        Windows no avisa a Tk del cambio de tema, asi que se sondea. Leer una
        clave del registro cuesta microsegundos; no se nota.
        """
        try:
            if (self.config_app.tema == "sistema"
                    and tema_de_windows() != self._tema_aplicado):
                self._aplicar_tema()
        finally:
            self.after(SEGUNDOS_VIGILAR_SISTEMA * 1000, self._vigilar_tema_sistema)

    def _al_mostrar_toplevel(self, evento):
        ventana = evento.widget
        if not isinstance(ventana, tk.Toplevel):
            return
        try:
            if ventana.overrideredirect():       # ayudas emergentes: sin barra
                return
        except tk.TclError:
            return
        pintar_barra_titulo(ventana, self._tema_aplicado == "oscuro")

    def _configurar_estilos(self):
        """Todos los estilos ttk a partir de la paleta activa P.

        Se puede llamar las veces que haga falta: reconfigurar un estilo
        repinta al momento todos los widgets que lo usan.
        """
        e = self.estilo

        # -- base --------------------------------------------------------------
        e.configure(".", font=(FUENTE, 10), background=P["fondo"],
                    foreground=P["texto"], bordercolor=P["borde"],
                    troughcolor=P["canal"], focuscolor=P["acento"],
                    selectbackground=P["seleccion"],
                    selectforeground=P["seleccion_texto"],
                    insertcolor=P["texto"], fieldbackground=P["campo"])
        e.map(".", foreground=[("disabled", P["desactivado"])])
        e.configure("TFrame", background=P["fondo"])
        e.configure("TLabel", background=P["fondo"], foreground=P["texto"])
        e.configure("TSeparator", background=P["borde"])
        self.color_marco = P["fondo"]

        # -- botones -----------------------------------------------------------
        # En clam, lightcolor/darkcolor son el biselado 3D. Igualarlos al fondo
        # del boton lo deja plano, que encaja mejor con las tarjetas.
        e.configure("TButton", background=P["boton"], foreground=P["texto"],
                    bordercolor=P["boton_borde"], lightcolor=P["boton"],
                    darkcolor=P["boton"], focuscolor=P["boton"])
        e.map("TButton",
              background=[("disabled", P["campo_off"]), ("pressed", P["boton_pulsado"]),
                          ("active", P["boton_activo"])],
              lightcolor=[("pressed", P["boton_pulsado"]), ("active", P["boton_activo"])],
              darkcolor=[("pressed", P["boton_pulsado"]), ("active", P["boton_activo"])],
              foreground=[("disabled", P["desactivado"])])

        e.configure("Nombre.TButton", anchor="w", font=(FUENTE, 10, "bold"),
                    padding=(8, 3), width=0)
        e.configure("Ruta.TButton", anchor="w", padding=(8, 3), width=0)
        # clam impone a TButton un ancho minimo de 11 caracteres; en los
        # botones pequenos eso los vuelve enormes y estruja las rutas.
        e.configure("Pequeno.TButton", padding=(7, 2), font=(FUENTE, 9), width=0)
        e.configure("Marca.TButton", padding=(7, 2), font=(FUENTE, 9, "bold"), width=0,
                    foreground=P["aviso"])
        e.configure("Barra.TButton", padding=(9, 3), width=0)
        # Pestanas de las tablas de revision. La activa, con el color de
        # seleccion; las que no tienen nada, en gris (pero siguen ahi).
        e.configure("Pestana.TButton", padding=(9, 3), width=0)
        e.configure("PestanaVacia.TButton", padding=(9, 3), width=0,
                    foreground=P["muy_suave"])
        e.configure("PestanaActiva.TButton", padding=(9, 3), width=0,
                    background=P["seleccion"], foreground=P["seleccion_texto"],
                    bordercolor=P["acento"], lightcolor=P["seleccion"],
                    darkcolor=P["seleccion"])
        e.map("PestanaActiva.TButton",
              background=[("disabled", P["campo_off"]), ("active", P["seleccion"])],
              lightcolor=[("active", P["seleccion"])],
              darkcolor=[("active", P["seleccion"])])

        e.configure("Principal.TButton", font=(FUENTE, 11, "bold"), padding=(10, 8),
                    background=P["principal"], foreground=P["principal_texto"],
                    bordercolor=P["principal"], lightcolor=P["principal"],
                    darkcolor=P["principal"], focuscolor=P["principal"])
        e.map("Principal.TButton",
              background=[("disabled", P["campo_off"]), ("pressed", P["principal_pulsado"]),
                          ("active", P["principal_activo"])],
              lightcolor=[("pressed", P["principal_pulsado"]),
                          ("active", P["principal_activo"])],
              darkcolor=[("pressed", P["principal_pulsado"]),
                         ("active", P["principal_activo"])],
              foreground=[("disabled", P["desactivado"])])

        # -- campos de texto ---------------------------------------------------
        campos = dict(fieldbackground=P["campo"], foreground=P["texto"],
                      bordercolor=P["campo_borde"], lightcolor=P["campo"],
                      darkcolor=P["campo"], insertcolor=P["texto"],
                      selectbackground=P["seleccion"],
                      selectforeground=P["seleccion_texto"])
        mapa_campos = dict(
            fieldbackground=[("disabled", P["campo_off"]), ("readonly", P["campo"])],
            bordercolor=[("focus", P["acento"])],
            lightcolor=[("focus", P["acento"])],
            foreground=[("disabled", P["desactivado"])])
        e.configure("TEntry", **campos)
        e.map("TEntry", **mapa_campos)

        # Combobox y Spinbox de solo lectura: sin esto clam resalta el texto
        # como si estuviera seleccionado al darles el foco.
        for clase in ("TCombobox", "TSpinbox"):
            e.configure(clase, background=P["boton"], arrowcolor=P["texto"], **campos)
            e.map(clase,
                  selectbackground=[("readonly", P["campo"])],
                  selectforeground=[("readonly", P["texto"])],
                  background=[("active", P["boton_activo"]), ("pressed", P["boton_pulsado"])],
                  arrowcolor=[("disabled", P["desactivado"])],
                  **mapa_campos)

        # -- casillas ----------------------------------------------------------
        e.configure("TCheckbutton", background=P["fondo"], foreground=P["texto"],
                    indicatorbackground=P["campo"], indicatorforeground=P["texto"],
                    focuscolor=P["fondo"])
        e.map("TCheckbutton",
              background=[("active", P["fondo"])],
              indicatorbackground=[("pressed", P["boton_pulsado"]),
                                   ("active", P["campo"])])

        # -- barras ------------------------------------------------------------
        for orientacion in ("Vertical", "Horizontal"):
            e.configure("%s.TScrollbar" % orientacion, background=P["boton"],
                        troughcolor=P["fondo"], bordercolor=P["fondo"],
                        lightcolor=P["boton"], darkcolor=P["boton"],
                        arrowcolor=P["suave"])
            e.map("%s.TScrollbar" % orientacion,
                  background=[("pressed", P["boton_pulsado"]),
                              ("active", P["boton_activo"])],
                  lightcolor=[("active", P["boton_activo"])],
                  darkcolor=[("active", P["boton_activo"])])
        e.configure("Horizontal.TProgressbar", background=P["acento"],
                    troughcolor=P["canal"], bordercolor=P["borde"],
                    lightcolor=P["acento"], darkcolor=P["acento"])

        e.configure("TPanedwindow", background=P["fondo"])
        e.configure("Sash", sashthickness=7, gripcount=12, background=P["boton"],
                    bordercolor=P["borde"], lightcolor=P["borde"], darkcolor=P["borde"])

        # -- tabla del historial -----------------------------------------------
        e.configure("Treeview", background=P["tarjeta"], fieldbackground=P["tarjeta"],
                    foreground=P["texto"], bordercolor=P["borde"],
                    lightcolor=P["tarjeta"], darkcolor=P["tarjeta"])
        e.map("Treeview", background=[("selected", P["seleccion"])],
              foreground=[("selected", P["seleccion_texto"])])
        e.configure("Treeview.Heading", background=P["boton"], foreground=P["texto"],
                    bordercolor=P["borde"], lightcolor=P["boton"], darkcolor=P["boton"])
        e.map("Treeview.Heading", background=[("active", P["boton_activo"])])

        # -- textos ------------------------------------------------------------
        e.configure("Titulo.TLabel", font=(FUENTE, 15, "bold"))
        e.configure("Seccion.TLabel", font=(FUENTE, 11, "bold"))
        e.configure("Suave.TLabel", foreground=P["suave"])
        e.configure("Estado.TLabel", foreground=P["estado"])
        e.configure("Error.TLabel", foreground=P["error"])
        e.configure("Franja.TLabel", background=P["franja"], foreground=P["franja_texto"],
                    padding=(10, 6))
        e.configure("Fantasma.TLabel", background=P["campo"], foreground=P["muy_suave"])
        e.configure("Contador.TLabel", foreground=P["muy_suave"], font=(FUENTE, 10))

        # -- tarjetas ----------------------------------------------------------
        # Fondo propio con borde fino: es lo que separa visualmente cada
        # favorito, reciente o linea de origen.
        e.configure("Tarjeta.TFrame", background=P["tarjeta"],
                    bordercolor=P["borde"], lightcolor=P["borde"],
                    darkcolor=P["borde"], relief="solid", borderwidth=1)
        e.configure("Tarjeta.TLabel", background=P["tarjeta"], foreground=P["texto"])
        e.configure("TarjetaNumero.TLabel", background=P["tarjeta"],
                    foreground=P["muy_suave"], font=(FUENTE, 10, "bold"))
        e.configure("TarjetaSuave.TLabel", background=P["tarjeta"],
                    foreground=P["suave"], font=(FUENTE, 9))
        e.configure("TarjetaVacia.TLabel", background=P["tarjeta"],
                    foreground=P["muy_suave"], font=(FUENTE, 9))
        e.configure("TarjetaFiltro.TLabel", background=P["tarjeta"],
                    foreground=P["filtro"], font=(FUENTE, 9))
        e.configure("Tarjeta.TCheckbutton", background=P["tarjeta"],
                    foreground=P["suave"], font=(FUENTE, 9),
                    indicatorbackground=P["campo"], indicatorforeground=P["texto"],
                    focuscolor=P["tarjeta"])
        e.map("Tarjeta.TCheckbutton",
              background=[("active", P["tarjeta"])],
              indicatorbackground=[("pressed", P["boton_pulsado"]),
                                   ("active", P["campo"])])

    # -- construccion de la interfaz ---------------------------------------

    def _construir_interfaz(self):
        raiz = ttk.Frame(self, padding=(18, 14, 18, 14))
        raiz.pack(fill="both", expand=True)
        self.marco_raiz = raiz

        # El bloque inferior se empaqueta ANTES que el central: asi pack le
        # reserva su sitio y el boton Extraer nunca queda tapado por muchas
        # lineas, favoritos o recientes que haya.
        superior = ttk.Frame(raiz)
        superior.pack(side="top", fill="x")
        superior.columnconfigure(0, weight=1)

        inferior = ttk.Frame(raiz)
        inferior.pack(side="bottom", fill="x", pady=(14, 0))
        inferior.columnconfigure(0, weight=1)

        medio = ttk.Frame(raiz)
        medio.pack(side="top", fill="both", expand=True, pady=(14, 0))

        self._construir_cabecera(superior)
        self._construir_medio(medio)
        self._construir_inferior(inferior)

    def _construir_cabecera(self, padre):
        cabecera = ttk.Frame(padre)
        cabecera.grid(row=0, column=0, sticky="ew")
        cabecera.columnconfigure(0, weight=1)

        titulo = ttk.Frame(cabecera)
        titulo.grid(row=0, column=0, sticky="w")
        ttk.Label(titulo, text=TITULO, style="Titulo.TLabel").pack(side="left")
        # La version a la vista: es lo primero que hay que saber cuando algo
        # falla o cuando se comparan notas de version.
        ttk.Label(titulo, text="v" + VERSION, style="Contador.TLabel").pack(
            side="left", padx=(8, 0), pady=(6, 0))

        ttk.Label(cabecera, text="Tema", style="Suave.TLabel").grid(
            row=0, column=1, padx=(0, 6))
        self.combo_tema = ttk.Combobox(
            cabecera, textvariable=self.var_tema, state="readonly",
            values=[texto for _, texto in TEMAS], width=9)
        self.combo_tema.grid(row=0, column=2, padx=(0, 14))
        self.combo_tema.bind("<<ComboboxSelected>>", self._cambiar_tema)

        self.botones_navegar = []
        for columna, (texto, orden, ayuda) in enumerate((
                ("Actualizar carpeta", self._abrir_actualizar,
                 "Poner al dia una carpeta con sus originales (Ctrl+U)"),
                ("Devolver al origen", self._abrir_devolver,
                 "Llevar a los originales lo cambiado en las copias (Ctrl+D)"),
                ("Historial", self._abrir_historial,
                 "Todo lo que se ha hecho, con Deshacer (Ctrl+H)")), start=3):
            boton = ttk.Button(cabecera, text=texto, command=lambda o=orden: o())
            boton.grid(row=0, column=columna, sticky="e", padx=(6 if columna > 3 else 0, 0))
            AyudaEmergente(self, boton, ayuda).vincular(boton)
            self.botones_navegar.append(boton)

        ttk.Separator(padre).grid(row=1, column=0, sticky="ew", pady=(10, 12))

        # Las dos opciones globales en una sola franja: aplican a TODAS las
        # lineas, por eso van fuera de las columnas.
        opciones = ttk.Frame(padre)
        opciones.grid(row=2, column=0, sticky="ew")
        opciones.columnconfigure(5, weight=1)
        opciones.columnconfigure(7, weight=1)

        ttk.Label(opciones, text="Extension global").grid(row=0, column=0, sticky="w")
        ttk.Entry(opciones, textvariable=self.var_extension,
                  width=14).grid(row=0, column=1, padx=(8, 0))

        ttk.Separator(opciones, orient="vertical").grid(row=0, column=2, sticky="ns",
                                                        padx=18)

        ttk.Label(opciones, text="Filtro global de nombre").grid(row=0, column=3)
        self.combo_modo = ttk.Combobox(
            opciones, textvariable=self.var_modo_filtro, state="readonly",
            values=[texto for _, texto in MODOS_FILTRO], width=12)
        self.combo_modo.grid(row=0, column=4, padx=(8, 6))
        ttk.Entry(opciones, textvariable=self.var_incluir).grid(
            row=0, column=5, sticky="ew")
        ttk.Label(opciones, text="Excluir").grid(row=0, column=6, padx=(14, 6))
        ttk.Entry(opciones, textvariable=self.var_excluir).grid(
            row=0, column=7, sticky="ew")

        ttk.Label(opciones, text="Al modificarla se escribe en todas las lineas",
                  style="Suave.TLabel").grid(row=1, column=0, columnspan=2,
                                             sticky="w", pady=(3, 0))
        ttk.Label(opciones,
                  text="Contra el nombre sin extension, sin distinguir mayusculas",
                  style="Suave.TLabel").grid(row=1, column=3, columnspan=5,
                                             sticky="w", pady=(3, 0))

    def _construir_medio(self, padre):
        # Dos columnas. Izquierda: lo que se esta editando (origen) y, debajo,
        # lo que se ha extraido antes (recientes). Derecha: favoritos con todo
        # el alto, que es la lista que mas crece.
        padre.columnconfigure(0, weight=11, uniform="columnas")
        padre.columnconfigure(1, weight=9, uniform="columnas")
        padre.rowconfigure(0, weight=1)

        izquierda = ttk.Frame(padre)
        izquierda.grid(row=0, column=0, sticky="nsew", padx=(0, 10))
        derecha = ttk.Frame(padre)
        derecha.grid(row=0, column=1, sticky="nsew", padx=(10, 0))

        self.columna_izquierda = izquierda
        self.columna_derecha = derecha

        # Recientes se empaqueta antes que origen, anclado abajo, para que el
        # panel de origen pueda expandirse en el hueco que quede.
        self._construir_recientes(izquierda)
        self._construir_origen(izquierda)
        self._construir_favoritos(derecha)

    def _construir_origen(self, padre):
        titulo = ttk.Frame(padre)
        titulo.pack(side="top", fill="x", pady=(0, 6))

        ttk.Label(titulo, text="Carpetas de origen",
                  style="Seccion.TLabel").pack(side="left")
        self.etiqueta_num_lineas = ttk.Label(titulo, text="", style="Contador.TLabel")
        self.etiqueta_num_lineas.pack(side="left", padx=(6, 0))

        self.boton_favorito = ttk.Button(titulo, text="\u2606 Guardar favorito",
                                         style="Barra.TButton",
                                         command=self._alternar_favorito_actual)
        self.boton_favorito.pack(side="right")
        ttk.Button(titulo, text="Limpiar", style="Barra.TButton",
                   command=self._limpiar_lineas).pack(side="right", padx=(0, 6))
        ttk.Button(titulo, text="+ Anadir carpeta", style="Barra.TButton",
                   command=self._anadir_linea).pack(side="right", padx=(0, 6))

        ttk.Label(padre,
                  text="Extensiones separadas por espacios: .java .jsp .css   "
                       "\u00b7   Vacio = todos los tipos",
                  style="Suave.TLabel").pack(side="bottom", anchor="w", pady=(6, 0))

        self.panel_origen = PanelDesplazable(padre)
        self.panel_origen.pack(side="top", fill="both", expand=True)

    def _construir_favoritos(self, padre):
        titulo = ttk.Frame(padre)
        titulo.pack(side="top", fill="x", pady=(0, 6))
        ttk.Label(titulo, text="Favoritos",
                  style="Seccion.TLabel").pack(side="left")
        self.etiqueta_num_favoritos = ttk.Label(titulo, text="",
                                                style="Contador.TLabel")
        self.etiqueta_num_favoritos.pack(side="left", padx=(6, 0))
        ttk.Checkbutton(titulo, text="Sustituir al cargar",
                        variable=self.var_sustituir,
                        command=self._cambiar_modo_carga).pack(side="right")

        busqueda = ttk.Frame(padre)
        busqueda.pack(side="top", fill="x", pady=(0, 6))
        ttk.Label(busqueda, text="Buscar").pack(side="left")
        self.entrada_busqueda = ttk.Entry(busqueda, textvariable=self.var_busqueda_fav)
        self.entrada_busqueda.pack(side="left", fill="x", expand=True, padx=(8, 0))
        self.var_busqueda_fav.trace_add("write",
                                        lambda *_: self._refrescar_favoritos())

        self.panel_favoritos = PanelDesplazable(padre)
        self.panel_favoritos.pack(side="top", fill="both", expand=True)

    def _construir_recientes(self, padre):
        # Orden inverso a proposito: todo esto va con side="bottom".
        self.panel_recientes = PanelDesplazable(padre)
        self.panel_recientes.pack(side="bottom", fill="x")

        almacen = ttk.Frame(padre)
        almacen.pack(side="bottom", fill="x", pady=(0, 6))
        self.etiqueta_almacen = ttk.Label(almacen, text="", style="Suave.TLabel")
        self.etiqueta_almacen.pack(side="left")
        ttk.Button(almacen, text="Cambiar...", style="Pequeno.TButton",
                   command=self._elegir_almacen).pack(side="right")

        titulo = ttk.Frame(padre)
        titulo.pack(side="bottom", fill="x", pady=(16, 4))
        ttk.Label(titulo, text="Recientes",
                  style="Seccion.TLabel").pack(side="left")

        ttk.Spinbox(titulo, from_=0, to=TOPE_RECIENTES, width=4,
                    textvariable=self.var_max_guardados, state="readonly",
                    command=self._cambiar_max_guardados).pack(side="right")
        ttk.Label(titulo, text="Guardar ficheros de",
                  style="Suave.TLabel").pack(side="right", padx=(0, 6))
        ttk.Spinbox(titulo, from_=1, to=TOPE_RECIENTES, width=4,
                    textvariable=self.var_max_recientes, state="readonly",
                    command=self._cambiar_max_recientes).pack(side="right", padx=(0, 16))
        ttk.Label(titulo, text="Recordar",
                  style="Suave.TLabel").pack(side="right", padx=(0, 6))

        self._pintar_almacen()

    def _construir_inferior(self, padre):
        ttk.Separator(padre).grid(row=0, column=0, sticky="ew", pady=(0, 12))

        fila_destino = ttk.Frame(padre)
        fila_destino.grid(row=1, column=0, sticky="ew")
        fila_destino.columnconfigure(1, weight=1)

        ttk.Label(fila_destino, text="Destino",
                  style="Seccion.TLabel").grid(row=0, column=0, padx=(0, 10))
        ttk.Entry(fila_destino,
                  textvariable=self.var_destino).grid(row=0, column=1, sticky="ew")
        ttk.Button(fila_destino, text="Examinar...",
                   command=self._elegir_destino).grid(row=0, column=2, padx=(6, 0))
        ttk.Label(fila_destino, text="Nombre de carpeta").grid(row=0, column=3,
                                                               padx=(18, 8))
        self.entrada_nombre = ttk.Entry(fila_destino, width=28,
                                        textvariable=self.var_nombre_carpeta)
        self.entrada_nombre.grid(row=0, column=4)
        # ttk.Entry no tiene texto de relleno en Tk 8.6: se ensena con una
        # etiqueta encima del campo mientras esta vacio. No pasa por la variable,
        # asi que nunca se confunde con algo escrito.
        self.fantasma_nombre = ttk.Label(self.entrada_nombre, text="",
                                         style="Fantasma.TLabel", cursor="xterm")
        self.fantasma_nombre.bind("<Button-1>",
                                  lambda _e: self.entrada_nombre.focus_set())
        AyudaEmergente(self, self.entrada_nombre,
                       "Nombre de la carpeta que se crea dentro de Destino.\n"
                       "Vacio = automatico. {EXT} se cambia por JAVA, MIXTO, TODO...\n"
                       "Ejemplo: Constante{EXT} \u2192 ConstanteJAVA").vincular(
                           self.entrada_nombre, self.fantasma_nombre)

        fila_info = ttk.Frame(padre)
        fila_info.grid(row=2, column=0, sticky="ew", pady=(6, 0))
        self.etiqueta_destino_final = ttk.Label(fila_info, text="",
                                                style="Suave.TLabel")
        self.etiqueta_destino_final.pack(side="left")
        ttk.Checkbutton(fila_info, text="Abrir la carpeta al terminar",
                        variable=self.var_abrir,
                        command=self._cambiar_abrir).pack(side="right")

        # La extension global solo actua cuando se MODIFICA su campo: entonces
        # se escribe en todas las lineas. Cargar un favorito, anadir una linea
        # o arrancar el programa no la aplican.
        self.var_extension.trace_add("write", lambda *_: self._programar_global())
        self.var_destino.trace_add("write", lambda *_: self._refrescar_destino_final())
        self.var_nombre_carpeta.trace_add("write", lambda *_: self._refrescar_estrella())

        fila_progreso = ttk.Frame(padre)
        fila_progreso.grid(row=3, column=0, sticky="ew", pady=(12, 0))
        fila_progreso.columnconfigure(1, weight=1)

        ttk.Label(fila_progreso, textvariable=self.var_estado,
                  style="Estado.TLabel", width=40).grid(row=0, column=0, sticky="w")
        self.barra = ttk.Progressbar(fila_progreso, mode="determinate", maximum=100)
        self.barra.grid(row=0, column=1, sticky="ew", padx=(10, 0))
        ttk.Label(fila_progreso, textvariable=self.var_contador,
                  width=12, anchor="e").grid(row=0, column=2, padx=(8, 0))

        self.boton_extraer = ttk.Button(padre, text="Extraer ficheros",
                                        style="Principal.TButton",
                                        command=self._iniciar_extraccion)
        self.boton_extraer.grid(row=4, column=0, sticky="ew", pady=(12, 0))
        self.ayuda_extraer = AyudaEmergente(self, self.boton_extraer,
                                            "Copiar los ficheros al destino (Ctrl+Enter)")
        self.ayuda_extraer.vincular(self.boton_extraer)

    # -- rueda del raton ----------------------------------------------------

    def _rueda_global(self, evento):
        """Desplaza el panel que hay bajo el puntero, si lo hay.

        Antes cada panel enlazaba la rueda al entrar en su lienzo y la soltaba
        al salir. Pero Tk tambien genera <Leave> al pasar del lienzo a una de
        sus filas, asi que encima de las filas la rueda dejaba de responder.
        """
        try:
            widget = self.winfo_containing(evento.x_root, evento.y_root)
        except (KeyError, tk.TclError):
            return
        while widget is not None:
            if isinstance(widget, PanelDesplazable):
                if getattr(evento, "num", None) == 4:
                    pasos = -1
                elif getattr(evento, "num", None) == 5:
                    pasos = 1
                else:
                    pasos = -1 * int(evento.delta / 120) if evento.delta else 0
                if pasos:
                    widget.desplazar(pasos)
                return
            widget = getattr(widget, "master", None)

    # -- pantallas ----------------------------------------------------------
    #
    # Una sola ventana. self.pila guarda las pantallas abiertas encima de la
    # principal; solo se ve la ultima. La principal (marco_raiz) no se destruye
    # nunca: se oculta y al volver sigue como estaba.

    def pantalla_actual(self):
        return self.pila[-1] if self.pila else None

    def _hay_modal(self):
        """True con un dialogo modal (o una lista desplegable) abierto. Se
        pregunta a Tk directamente: grab_current() de tkinter falla con la
        lista de los Combobox, que no es un widget suyo."""
        try:
            return bool(self.tk.call("grab", "current"))
        except tk.TclError:
            return False

    def navegacion_libre(self):
        return not self._extrayendo and not self._hay_modal()

    def mostrar_pantalla(self, clase, crear, recibir):
        """Abre una pantalla encima de la actual. Si ya hay una de esa clase en
        la pila, no se duplica: se vuelve a ella y 'recibir' le pasa lo nuevo."""
        if not self.navegacion_libre():
            return None
        existente = next((p for p in self.pila if type(p) is clase), None)
        if existente is not None:
            if existente is not self.pantalla_actual():
                self._guardar_tamano()
                while self.pila[-1] is not existente:
                    self._quitar_superior()
                self._presentar()
            recibir(existente)
            return existente

        nueva = crear()                  # si falla, la actual sigue a la vista
        self._guardar_tamano()
        self._foco_previo.append(self._foco_actual())
        self._ocultar_actual()
        self.pila.append(nueva)
        self._presentar()
        nueva.foco_inicial().focus_set()
        return nueva

    def volver(self):
        """Cierra la pantalla visible y ensena la de debajo."""
        if not self.pila or not self.navegacion_libre():
            return
        self._guardar_tamano()
        foco = self._quitar_superior()
        self._presentar()
        self.config_app.guardar()
        try:
            if foco is not None and foco.winfo_exists():
                foco.focus_set()
            else:
                self.focus_set()
        except tk.TclError:
            pass

    def _foco_actual(self):
        try:
            return self.focus_get()
        except (KeyError, tk.TclError):  # el foco esta en un widget interno de Tk
            return None

    def _quitar_superior(self):
        pantalla = self.pila.pop()
        pantalla.al_salir()
        pantalla.destroy()
        return self._foco_previo.pop()

    def _ocultar_actual(self):
        actual = self.pantalla_actual()
        if actual is None:
            self._parar_revision()
            self._ancho_principal = max(self.winfo_width(), ANCHO_MINIMO)
            self.marco_raiz.pack_forget()
        else:
            actual.pack_forget()

    def _presentar(self):
        """Pone a la vista la pantalla de arriba, con su titulo y su tamano."""
        pantalla = self.pantalla_actual()
        if pantalla is None:
            self.title(TITULO)
            self.minsize(ANCHO_MINIMO, ALTO_MINIMO)
            self.marco_raiz.pack(fill="both", expand=True)
            self._ajustar_altura()
            self._refrescar_destino_final()
            self._programar_revision(50)
            return
        self.title("%s - %s" % (TITULO, pantalla.NOMBRE))
        self.minsize(*pantalla.MINIMO)
        ancho, alto = self.config_app.interfaz["tamanos"].get(
            pantalla.CLAVE, pantalla.TAMANO)
        self._fijar_tamano(max(ancho, pantalla.MINIMO[0]), max(alto, pantalla.MINIMO[1]))
        pantalla.pack(fill="both", expand=True)

    def _guardar_tamano(self):
        """Apunta el tamano de lo que se ve. Maximizada no cuenta: al restaurar
        interesa el tamano que tenia antes."""
        if self.state() != "normal":
            return
        pantalla = self.pantalla_actual()
        self.config_app.interfaz["tamanos"][pantalla.CLAVE if pantalla else "principal"] = [
            self.winfo_width(), self.winfo_height()]

    def _fijar_tamano(self, ancho, alto):
        """Cambia el tamano sin que la ventana se salga de su monitor. Con la
        ventana maximizada no se toca nada."""
        if self.state() == "zoomed":
            return
        self.update_idletasks()
        izquierda, arriba, derecha, abajo = area_trabajo(self)
        borde = max(self.winfo_rootx() - self.winfo_x(), 0)
        titulo = max(self.winfo_rooty() - self.winfo_y(), 0)
        ancho = min(ancho, derecha - izquierda - 2 * borde)
        alto = min(alto, abajo - arriba - titulo - borde)
        geometria = "%dx%d" % (ancho, alto)
        x, y = self.winfo_x(), self.winfo_y()
        x_bueno = max(min(x, derecha - ancho - borde), izquierda - borde)
        y_bueno = max(min(y, abajo - alto - titulo - borde), arriba)
        if self.winfo_viewable() and (x_bueno < x or y_bueno < y):
            geometria += "+%d+%d" % (min(x, x_bueno), min(y, y_bueno))
        self.geometry(geometria)

    # -- atajos ---------------------------------------------------------------

    def _enlazar_atajos(self):
        for secuencia in ("<Escape>", "<Alt-Left>"):
            self._atajo(secuencia, self.volver)
        self._atajo("<Control-Return>", self._extraer_con_teclado)
        # Con mayusculas tambien, por si esta puesto el bloqueo.
        for tecla, funcion in (("h", self._abrir_historial), ("d", self._abrir_devolver),
                               ("u", self._abrir_actualizar)):
            for variante in (tecla, tecla.upper()):
                self._atajo("<Control-%s>" % variante, funcion,
                            ("Entry", "TEntry", "TCombobox", "Spinbox", "TSpinbox", "Text"))
        for secuencia, paso in (("<Alt-Down>", 1), ("<Alt-Up>", -1)):
            self._atajo(secuencia, lambda s=paso: self._ir_a_cambio(s), ("TSpinbox",))

    def _atajo(self, secuencia, funcion, clases=()):
        """Atajo para toda la ventana.

        Tk atiende antes a la clase del widget que a 'all', y en los campos de
        texto Ctrl+H es borrar un caracter. Por eso en 'clases' el atajo OCUPA el
        sitio de lo que hiciera la tecla, tambien cuando ahora no toca atenderlo
        (con un dialogo abierto): que no borre letras solo a veces."""
        def manejador(evento):
            if not self._atajo_valido(evento):
                return None
            funcion()
            return "break"

        def en_clase(evento):
            manejador(evento)
            return "break"

        self.bind_all(secuencia, manejador)
        for clase in clases:
            self.bind_class(clase, secuencia, en_clase)

    def _extraer_con_teclado(self):
        """Solo extrae: con una copia en marcha no hace de boton de cancelar, y
        en las demas pantallas no hace nada."""
        if not self.pila and not self._extrayendo:
            self._iniciar_extraccion()

    def _ir_a_cambio(self, paso):
        pantalla = self.pantalla_actual()
        if isinstance(pantalla, PantallaRevision):
            pantalla.tabla.panel.ir_a_bloque(paso)

    def _atajo_valido(self, evento):
        """Los atajos solo valen en la ventana principal, sin nada modal.

        La lista de un Combobox es interna de Tk y llega como texto: su Escape
        la cierra a ella, no a la pantalla. Y el Escape que cierra un dialogo
        llega aqui con el dialogo ya destruido."""
        widget = evento.widget
        if isinstance(widget, str):
            return False
        try:
            if widget.winfo_toplevel() is not self:
                return False
        except (KeyError, tk.TclError):
            return False
        return self.navegacion_libre()

    # -- altura de la ventana -----------------------------------------------

    def _ajustar_altura(self):
        """Ajusta el alto de la ventana al contenido, con tope y scroll.

        Con dos columnas, el alto de la ventana lo marca la columna MAS ALTA.
        Cada panel pide lo que ocupa su contenido, limitado por su maximo de
        filas. Si aun asi se pasa del tope de pantalla, se recorta cada
        columna por separado hasta el mismo objetivo: a la izquierda las
        recientes y luego las lineas de origen; a la derecha, favoritos.

        Con otra pantalla delante no se hace nada: al volver se ajusta.
        """
        if self.pila:
            return
        self.update_idletasks()

        topes = [
            (self.panel_origen, FILAS_MAX_ORIGEN),
            (self.panel_favoritos, FILAS_MAX_FAVORITOS),
            (self.panel_recientes, self.config_app.max_recientes),
        ]
        for panel, filas_max in topes:
            tope = panel.alto_fila() * max(filas_max, 1) + 4
            panel.fijar_alto(max(min(panel.alto_contenido() + 2, tope),
                                 ALTO_MINIMO_PANEL))

        self.update_idletasks()
        alto_max = int(self.winfo_screenheight() * FRACCION_ALTO_MAX)
        alto_pedido = self.winfo_reqheight()

        if alto_pedido > alto_max:
            exceso = alto_pedido - alto_max
            izq = self.columna_izquierda.winfo_reqheight()
            der = self.columna_derecha.winfo_reqheight()
            objetivo = max(izq, der) - exceso

            # Primera pasada: nadie baja de 2 filas. Solo si con eso no basta,
            # segunda pasada hasta el minimo absoluto.
            for suelo_filas in (2, 0):
                if izq > objetivo:
                    falta = izq - objetivo
                    resto = self._recortar(self.panel_recientes, falta, suelo_filas)
                    resto = self._recortar(self.panel_origen, resto, suelo_filas)
                    izq -= falta - resto
                if der > objetivo:
                    falta = der - objetivo
                    resto = self._recortar(self.panel_favoritos, falta, suelo_filas)
                    der -= falta - resto

            self.update_idletasks()
            alto_pedido = self.winfo_reqheight()

        alto = max(min(alto_pedido, alto_max), ALTO_MINIMO)
        # El ancho solo se impone la primera vez (el de la ultima sesion) y al
        # volver de otra pantalla; despues se respeta el que haya dejado el
        # usuario al redimensionar.
        if not self._ancho_fijado:
            ancho = self.config_app.interfaz["tamanos"].get(
                "principal", (ANCHO_INICIAL, 0))[0]
            ancho = max(min(ancho, int(self.winfo_screenwidth() * 0.95)), ANCHO_MINIMO)
            self._ancho_fijado = True
        elif self._ancho_principal:
            ancho = self._ancho_principal
            self._ancho_principal = None
        else:
            ancho = max(self.winfo_width(), ANCHO_MINIMO)
        self._fijar_tamano(ancho, alto)

        for panel, _ in topes:
            panel.programar_revision()

    @staticmethod
    def _recortar(panel, cuanto, suelo_filas=0):
        """Quita hasta 'cuanto' pixeles a un panel sin bajar de 'suelo_filas'
        filas (ni del minimo absoluto). Devuelve lo que no ha podido quitar."""
        if cuanto <= 0:
            return 0
        actual = panel.alto_fijado()
        suelo = max(ALTO_MINIMO_PANEL,
                    min(panel.alto_contenido(), panel.alto_fila() * suelo_filas))
        nuevo = max(actual - cuanto, suelo)
        if nuevo >= actual:
            return cuanto
        panel.fijar_alto(nuevo)
        return cuanto - (actual - nuevo)

    # -- lineas de origen ---------------------------------------------------

    def _anadir_linea(self, ruta="", extensiones=None, filtros=None, subcarpetas=True):
        """Anade una tarjeta de origen. Devuelve el dict de la linea."""
        var_ruta = tk.StringVar(value=ruta)
        var_ext = tk.StringVar(value=formatear_extensiones(extensiones or []))
        var_sub = tk.BooleanVar(value=bool(subcarpetas))

        tarjeta = ttk.Frame(self.panel_origen.interior, style="Tarjeta.TFrame",
                            padding=(10, 7, 8, 6))
        tarjeta.pack(fill="x", pady=PAD_FILA, padx=(0, 2))
        tarjeta.columnconfigure(1, weight=1)

        numero = ttk.Label(tarjeta, text="", width=2, anchor="e",
                           style="TarjetaNumero.TLabel")
        numero.grid(row=0, column=0, rowspan=2, sticky="n", padx=(0, 8), pady=(3, 0))

        entrada_ruta = ttk.Entry(tarjeta, textvariable=var_ruta)
        entrada_ruta.grid(row=0, column=1, sticky="ew")
        # Si el campo cambia de ancho (aparece la barra, se redimensiona la
        # ventana) se vuelve a ensenar el final, salvo que se este escribiendo.
        entrada_ruta.bind(
            "<Configure>",
            lambda _e, w=entrada_ruta: None if self.focus_get() is w else w.xview_moveto(1.0),
            add="+")
        ttk.Entry(tarjeta, textvariable=var_ext, width=13).grid(row=0, column=2,
                                                                padx=(6, 0))

        linea = {"marco": tarjeta, "ruta": var_ruta, "extensiones": var_ext,
                 "subcarpetas": var_sub,
                 "filtros": normalizar_filtros(filtros), "numero": numero,
                 "entrada_ruta": entrada_ruta}

        ttk.Button(tarjeta, text="Filtros...", style="Pequeno.TButton",
                   command=lambda l=linea: self._editar_filtros(l)).grid(
                       row=0, column=3, padx=(6, 0))
        ttk.Button(tarjeta, text="...", style="Pequeno.TButton",
                   command=lambda l=linea: self._elegir_origen(l)).grid(
                       row=0, column=4, padx=(4, 0))
        ttk.Button(tarjeta, text="\u00d7", style="Pequeno.TButton",
                   command=lambda l=linea: self._quitar_linea(l)).grid(
                       row=0, column=5, padx=(4, 0))

        linea["resumen"] = ttk.Label(tarjeta, text="", style="TarjetaVacia.TLabel")
        linea["resumen"].grid(row=1, column=1, sticky="w", pady=(4, 0))
        # Marcada = como siempre: baja por todas las subcarpetas. Desmarcada,
        # solo los ficheros que cuelgan directamente de la carpeta.
        ttk.Checkbutton(tarjeta, text="Incluir subcarpetas", variable=var_sub,
                        style="Tarjeta.TCheckbutton",
                        command=self._refrescar_estrella).grid(
                            row=1, column=2, columnspan=4, sticky="e", pady=(4, 0))
        self._pintar_resumen_linea(linea)

        var_ruta.trace_add("write", lambda *_: self._refrescar_estrella())
        var_ext.trace_add("write", lambda *_, l=linea: (self._pintar_resumen_linea(l),
                                                       self._refrescar_estrella()))

        self.lineas.append(linea)
        self._renumerar_lineas()
        self._refrescar_estrella()
        self._ajustar_altura()
        self._mostrar_final_ruta(linea)
        return linea

    def _mostrar_final_ruta(self, linea):
        """Las rutas largas no caben: se ensena el final, que es donde esta el
        nombre de la carpeta que importa. Solo al cargar, no mientras se escribe."""
        entrada = linea["entrada_ruta"]
        self.after_idle(lambda: entrada.winfo_exists() and entrada.xview_moveto(1.0))

    def _pintar_resumen_linea(self, linea):
        """Linea gris bajo la ruta: si extrae todos los tipos y sus filtros.

        Decir 'Todos los tipos' cuando el campo esta vacio evita que parezca
        un olvido: vacio es una opcion, no un error.
        """
        if "resumen" not in linea:
            return
        filtros = resumen_filtros(linea["filtros"])
        validas, invalidas = parsear_extensiones(linea["extensiones"].get())
        todos = not validas and not invalidas

        piezas = []
        if todos:
            piezas.append("Todos los tipos")
        piezas.append(("Filtros: " + filtros) if filtros else "Sin filtros")
        linea["resumen"].config(
            text="   \u00b7   ".join(piezas),
            style="TarjetaFiltro.TLabel" if filtros else "TarjetaVacia.TLabel")

    def _renumerar_lineas(self):
        """El numero de cada tarjeta es el que citan los avisos de error."""
        for numero, linea in enumerate(self.lineas, start=1):
            linea["numero"].config(text=str(numero))
        total = len(self.lineas)
        self.etiqueta_num_lineas.config(text="(%d)" % total if total > 1 else "")

    def _editar_filtros(self, linea):
        dialogo = VentanaFiltros(self, linea["ruta"].get().strip(), linea["filtros"])
        self.wait_window(dialogo)
        if dialogo.resultado is None:
            return
        linea["filtros"] = dialogo.resultado
        self._pintar_resumen_linea(linea)
        self._refrescar_estrella()

    def _quitar_linea(self, linea):
        if linea not in self.lineas:
            return
        self.lineas.remove(linea)
        linea["marco"].destroy()
        if not self.lineas:              # siempre queda al menos una linea
            self._anadir_linea()
        else:
            self._renumerar_lineas()
            self._refrescar_estrella()
            self._ajustar_altura()

    def _limpiar_lineas(self):
        for linea in list(self.lineas):
            linea["marco"].destroy()
        self.lineas = []
        self.var_nombre_carpeta.set("")
        self._anadir_linea()

    def _lineas_vacias(self):
        """True si no hay nada escrito en ninguna linea."""
        return all(not linea["ruta"].get().strip() for linea in self.lineas)

    def _cargar_grupo(self, grupo):
        """Vuelca un favorito o reciente en las lineas de origen.

        Con el interruptor en 'sustituir' se borra lo que haya. En modo anadir
        (el de fabrica) se agregan las rutas que falten; si una ruta ya esta en
        pantalla se le actualizan extensiones y filtros en vez de duplicarla.

        Un grupo puede traer la MISMA carpeta varias veces con filtros
        distintos (dos pasadas: 10 al azar y todo lo pequeno, por ejemplo).
        Por eso la gemela solo se busca entre las lineas que ya estaban antes
        de cargar, y cada una se usa una sola vez. Si se buscara tambien entre
        las recien creadas, la segunda entrada de esa carpeta pisaria a la
        primera y el grupo se cargaria con lineas de menos.
        """
        carpeta = grupo.get("nombre_carpeta") or ""
        if self.var_sustituir.get() or self._lineas_vacias():
            for linea in list(self.lineas):
                linea["marco"].destroy()
            self.lineas = []
            self.var_nombre_carpeta.set(carpeta)
        elif carpeta:
            # Anadiendo a lo que hay, un grupo sin nombre propio no borra el
            # que ya este escrito.
            self.var_nombre_carpeta.set(carpeta)

        previas = list(self.lineas)      # las que habia antes de cargar
        for entrada in grupo.get("rutas", []):
            ruta = entrada.get("ruta", "")
            exts = list(entrada.get("extensiones", []))
            filtros = normalizar_filtros(entrada.get("filtros"))
            gemela = next(
                (l for l in previas
                 if l["ruta"].get().strip()
                 and normalizar_ruta(l["ruta"].get().strip()) == normalizar_ruta(ruta)),
                None)
            subcarpetas = bool(entrada.get("subcarpetas", True))
            if gemela is None:
                self._anadir_linea(ruta, exts, filtros, subcarpetas)
            else:
                previas.remove(gemela)   # ya emparejada: no vale para otra
                gemela["extensiones"].set(formatear_extensiones(exts))
                gemela["subcarpetas"].set(subcarpetas)
                gemela["filtros"] = filtros
                self._pintar_resumen_linea(gemela)

        if not self.lineas:
            self._anadir_linea()

        self._renumerar_lineas()
        self._refrescar_estrella()
        self._ajustar_altura()

    def _rutas_actuales(self):
        """Las lineas escritas, como lista {ruta, extensiones, filtros}.

        Las extensiones invalidas se ignoran aqui: esto solo alimenta la
        estrella y el nombre del destino. La validacion de verdad, con su
        aviso, se hace al extraer.
        """
        rutas = []
        for linea in self.lineas:
            ruta = linea["ruta"].get().strip().strip('"')
            if not ruta:
                continue
            validas, _ = parsear_extensiones(linea["extensiones"].get())
            rutas.append({"ruta": os.path.normpath(ruta),
                          "extensiones": validas,
                          "filtros": normalizar_filtros(linea["filtros"]),
                          "subcarpetas": bool(linea["subcarpetas"].get())})
        return rutas

    def _programar_global(self):
        """Cada tecla en la global reprograma su aplicacion. Aunque el valor
        final sea el mismo que antes (escribir una letra y borrarla), cuenta
        como modificacion y se aplica: es la forma de repartirla de nuevo."""
        if self._tarea_global is not None:
            try:
                self.after_cancel(self._tarea_global)
            except tk.TclError:
                pass
        self._tarea_global = self.after(MS_APLICAR_GLOBAL, self._aplicar_global)

    def _aplicar_global(self):
        """Escribe la extension global en todas las lineas.

        En cada linea se quita lo que puso la global anterior y se anade lo de
        la nueva; lo que la linea tenga suyo se respeta. Solo se escriben las
        extensiones validas de la global: si tiene alguna invalida, el aviso
        sale al extraer.
        """
        self._tarea_global = None
        nuevas, _ = parsear_extensiones(self.var_extension.get())
        for linea in self.lineas:
            actual = linea["extensiones"].get()
            nuevo = sustituir_global(actual, self._global_aplicada, nuevas)
            if nuevo != actual:
                linea["extensiones"].set(nuevo)
        self._global_aplicada = nuevas
        self._refrescar_estrella()

    # -- favoritos ----------------------------------------------------------

    def _refrescar_estrella(self):
        """La estrella solo se enciende si rutas, extensiones, filtros y nombre
        de carpeta coinciden exactamente con un favorito guardado."""
        rutas = self._rutas_actuales()
        if rutas and self.config_app.es_favorito_exacto(rutas, self._carpeta_escrita()):
            self.boton_favorito.config(text="\u2605 En favoritos")
        else:
            self.boton_favorito.config(text="\u2606 Guardar favorito")
        self._refrescar_destino_final()

    def _alternar_favorito_actual(self):
        rutas = self._rutas_actuales()
        if not rutas:
            messagebox.showinfo(TITULO, "Escribe o elige primero alguna carpeta de origen.")
            return
        carpeta = self._carpeta_escrita()
        if self.config_app.es_favorito_exacto(rutas, carpeta):
            self.config_app.quitar_favorito(rutas)
            self.config_app.guardar()
            self._tras_cambiar_favoritos()
            return
        error = error_nombre_carpeta(nombre_carpeta_destino(rutas, carpeta))
        if error:
            messagebox.showerror(TITULO, error + ".")
            return
        self._guardar_como_favorito(rutas, carpeta)

    def _guardar_como_favorito(self, rutas, carpeta=""):
        """Alta o sobrescritura segun el conjunto de rutas.

        Si esas mismas rutas ya son favoritas, el viejo se elimina entero y el
        nuevo se queda con las extensiones y filtros actuales. El nombre viejo
        se ofrece como valor inicial, pero se puede cambiar.
        """
        for entrada in rutas:
            if not os.path.isdir(entrada["ruta"]):
                messagebox.showerror(TITULO,
                                     "Esta carpeta no existe:\n%s" % entrada["ruta"])
                return

        existente = self.config_app.buscar_favorito(rutas)
        if existente is not None:
            inicial = existente.get("nombre") or resumen_rutas(rutas)
            mensaje = ("Ya hay un favorito con esas mismas carpetas.\n"
                       "Se va a sustituir por el actual.\n\nNombre:")
        else:
            inicial = nombre_carpeta(rutas[0]["ruta"])
            if len(rutas) > 1:
                inicial += " (+%d)" % (len(rutas) - 1)
            mensaje = "Nombre para este favorito:"

        nombre = simpledialog.askstring(TITULO, mensaje, initialvalue=inicial,
                                        parent=self)
        if nombre is None:
            return

        self.config_app.guardar_favorito(rutas, nombre.strip() or inicial, carpeta)
        self.config_app.guardar()
        self._tras_cambiar_favoritos()

    def _tras_cambiar_favoritos(self):
        self._refrescar_favoritos()
        self._refrescar_recientes()
        self._refrescar_estrella()

    def _refrescar_favoritos(self):
        self.panel_favoritos.vaciar()

        total = len(self.config_app.favoritos)
        busqueda = self.var_busqueda_fav.get().strip().lower()
        visibles = [g for g in self.config_app.favoritos
                    if not busqueda or busqueda in (g.get("nombre", "").lower())]

        if busqueda and total:
            self.etiqueta_num_favoritos.config(text="(%d de %d)" % (len(visibles), total))
        else:
            self.etiqueta_num_favoritos.config(text="(%d)" % total if total else "")

        if not visibles:
            texto = ("Ningun favorito coincide con la busqueda."
                     if busqueda else "Todavia no hay favoritos.")
            ttk.Label(self.panel_favoritos.interior, text=texto,
                      style="Suave.TLabel").pack(anchor="w", pady=6)
        else:
            for grupo in visibles:
                self._tarjeta_favorito(grupo)

        self._ajustar_altura()

    def _tarjeta_favorito(self, grupo):
        rutas = grupo["rutas"]

        tarjeta = ttk.Frame(self.panel_favoritos.interior, style="Tarjeta.TFrame",
                            padding=(8, 6, 8, 6))
        tarjeta.pack(fill="x", pady=PAD_FILA, padx=(0, 2))
        tarjeta.columnconfigure(0, weight=1)

        ttk.Button(tarjeta, text=grupo.get("nombre") or resumen_rutas(rutas),
                   style="Nombre.TButton",
                   command=lambda g=grupo: self._cargar_grupo(g)).grid(
                       row=0, column=0, sticky="ew")
        ttk.Button(tarjeta, text="Renombrar", style="Pequeno.TButton",
                   command=lambda g=grupo: self._renombrar_favorito(g)).grid(
                       row=0, column=1, padx=(6, 0))
        ttk.Button(tarjeta, text="Quitar", style="Pequeno.TButton",
                   command=lambda g=grupo: self._quitar_favorito(g)).grid(
                       row=0, column=2, padx=(4, 0))

        info = self._texto_info_grupo(rutas, grupo.get("nombre_carpeta"))
        etiqueta = ttk.Label(tarjeta, text=info, style="TarjetaSuave.TLabel")
        etiqueta.grid(row=1, column=0, columnspan=3, sticky="w", padx=(2, 0),
                      pady=(5, 0))

        ayuda = AyudaEmergente(self, tarjeta,
                               detalle_grupo(rutas, grupo.get("nombre_carpeta")))
        ayuda.vincular(tarjeta, etiqueta)

    @staticmethod
    def _texto_info_grupo(rutas, carpeta=""):
        """'.java .jsp  ·  3 carpetas  ·  con filtros' en gris bajo el nombre."""
        piezas = [resumen_extensiones(rutas)]
        if len(rutas) == 1:
            piezas.append(acortar(rutas[0]["ruta"], 46))
        else:
            piezas.append("%d carpetas" % len(rutas))
        if any(filtros_activos(r.get("filtros")) for r in rutas):
            piezas.append("con filtros")
        if any(not r.get("subcarpetas", True) for r in rutas):
            piezas.append("sin subcarpetas")
        if carpeta:
            piezas.append("en " + nombre_carpeta_destino(rutas, carpeta))
        return "   \u00b7   ".join(piezas)

    def _renombrar_favorito(self, grupo):
        nombre = simpledialog.askstring(
            TITULO, "Nuevo nombre para este favorito:",
            initialvalue=grupo.get("nombre") or resumen_rutas(grupo["rutas"]),
            parent=self)
        if nombre is None:
            return
        self.config_app.renombrar_favorito(grupo["rutas"], nombre.strip())
        self.config_app.guardar()
        self._refrescar_favoritos()

    def _quitar_favorito(self, grupo):
        self.config_app.quitar_favorito(grupo["rutas"])
        self.config_app.guardar()
        self._tras_cambiar_favoritos()

    # -- recientes ----------------------------------------------------------

    # -- cambios sin devolver en Recientes -----------------------------------

    def _carpeta_de_reciente(self, grupo):
        """La carpeta de copias de una fila de Recientes, o ''. Los recientes de
        antes de la 3.0 no la llevan apuntada: se busca en el historial."""
        if grupo.get("tipo") == "actualizacion":
            return grupo["rutas"][0]["ruta"]
        if grupo.get("destino"):
            return grupo["destino"]
        buscadas = {normalizar_ruta(r["ruta"]) for r in grupo["rutas"]}
        for entrada in self.config_app.historial:
            if (tipo_historial(entrada) == "extraccion" and buscadas ==
                    {normalizar_ruta(str(o)) for o in entrada.get("origenes") or []}):
                return entrada.get("destino", "")
        return ""

    def _poner_marca(self, tarjeta, grupo):
        """Prepara el boton de cambios sin devolver de una tarjeta. Solo se ve si
        hay alguno. Si varios recientes comparten carpeta, lo lleva el primero:
        es el que dejo lo que hay ahora en ella."""
        carpeta = self._carpeta_de_reciente(grupo)
        if not carpeta or normalizar_ruta(carpeta) in {normalizar_ruta(c)
                                                       for c, _, _ in self._marcas}:
            return
        boton = ttk.Button(tarjeta, style="Marca.TButton",
                           command=lambda: self._abrir_devolver([carpeta]))
        ayuda = AyudaEmergente(self, boton, "")
        ayuda.vincular(boton)
        self._marcas.append((carpeta, boton, ayuda))

    def _pintar_marcas(self):
        for carpeta, boton, ayuda in self._marcas:
            cuantos = self._cambios.get(normalizar_ruta(carpeta), (None, 0))[1]
            if not cuantos:
                boton.grid_remove()
                continue
            boton.config(text="\u270e %d" % cuantos)
            ayuda.texto = "%s sin devolver en %s" % (
                "1 fichero cambiado" if cuantos == 1 else "%d ficheros cambiados" % cuantos,
                nombre_carpeta(carpeta))
            boton.grid(row=0, column=2, padx=(6, 0))

    def _programar_revision(self, ms=300):
        if self._tarea_revision is not None:
            self.after_cancel(self._tarea_revision)
        self._tarea_revision = self.after(ms, self._revisar_cambios)

    def _revisar_cambios(self):
        """Lanza el hilo que cuenta los cambios. Solo con la pantalla principal a
        la vista: en las demas se escribe en esas mismas carpetas."""
        self._tarea_revision = None
        if self.pila or self._extrayendo:
            return                       # se vuelve a programar al volver
        self._parar_revision()
        carpetas = [c for c, _, _ in self._marcas]
        if not carpetas:
            return
        evento, cola, conocidas = threading.Event(), queue.Queue(), dict(self._cambios)

        def hilo():
            try:
                for carpeta in carpetas:
                    clave = normalizar_ruta(carpeta)
                    firma = firma_carpeta(carpeta)
                    if firma is None:
                        dato = (None, 0)
                    elif conocidas.get(clave, (None, 0))[0] == firma:
                        dato = conocidas[clave]
                    else:
                        dato = (firma, cambios_sin_devolver(carpeta, evento.is_set)[0])
                    cola.put((clave, dato))
            except Exception:            # cancelada, o una carpeta rara: sin marca
                pass
            cola.put(None)

        trabajo = threading.Thread(target=hilo, daemon=True)
        self._revision = (trabajo, evento, cola)
        trabajo.start()
        self.after(60, lambda: self._leer_revision(evento, cola))

    def _leer_revision(self, evento, cola):
        if evento.is_set():
            return
        try:
            while True:
                mensaje = cola.get_nowait()
                if mensaje is None:
                    self._revision = None
                    return
                self._cambios[mensaje[0]] = mensaje[1]
                self._pintar_marcas()
        except queue.Empty:
            pass
        self.after(60, lambda: self._leer_revision(evento, cola))

    def _parar_revision(self):
        """Corta la revision y espera a que suelte los ficheros: en Windows no se
        puede borrar ni renombrar encima de uno que esta abierto."""
        if self._revision is not None:
            trabajo, evento, _ = self._revision
            self._revision = None
            evento.set()
            trabajo.join(2)

    def _refrescar_recientes(self):
        self._marcas = []
        self.panel_recientes.vaciar()

        if not self.config_app.recientes:
            ttk.Label(self.panel_recientes.interior,
                      text="Todavia no hay extracciones recientes.",
                      style="Suave.TLabel").pack(anchor="w", pady=6)
        else:
            for grupo in self.config_app.recientes:
                self._tarjeta_reciente(grupo)
        self._pintar_marcas()
        self._programar_revision()

        self._ajustar_altura()

    def _tarjeta_reciente(self, grupo):
        if grupo.get("tipo") == "actualizacion":
            self._tarjeta_actualizacion(grupo)
            return
        rutas = grupo["rutas"]
        marcado = self.config_app.es_favorito_exacto(rutas, grupo.get("nombre_carpeta"))

        tarjeta = ttk.Frame(self.panel_recientes.interior, style="Tarjeta.TFrame",
                            padding=(6, 5, 8, 5))
        tarjeta.pack(fill="x", pady=PAD_FILA, padx=(0, 2))
        tarjeta.columnconfigure(1, weight=1)

        tk.Button(
            tarjeta,
            text="\u2605" if marcado else "\u2606",
            fg=P["estrella_on"] if marcado else P["estrella_off"],
            font=(FUENTE, 13),
            relief="flat", bd=0, cursor="hand2", padx=4, highlightthickness=0,
            bg=P["tarjeta"], activebackground=P["tarjeta"],
            activeforeground=P["estrella_on"],
            command=lambda g=grupo: self._alternar_estrella_reciente(g),
        ).grid(row=0, column=0, rowspan=2, sticky="n", padx=(0, 6))

        texto_boton = nombre_carpeta(rutas[0]["ruta"])
        if len(rutas) > 1:
            texto_boton += "  (+%d)" % (len(rutas) - 1)
        ttk.Button(tarjeta, text=texto_boton, style="Ruta.TButton",
                   command=lambda g=grupo: self._cargar_grupo(g)).grid(
                       row=0, column=1, sticky="ew")

        guardado = grupo.get("guardado")
        if guardado:
            ttk.Button(tarjeta, text="Ver ficheros (%d)" % guardado.get("total", 0),
                       style="Pequeno.TButton",
                       command=lambda g=grupo: self._ver_guardado(g)).grid(
                           row=0, column=3, padx=(6, 0))
        self._poner_marca(tarjeta, grupo)

        info = self._texto_info_grupo(rutas, grupo.get("nombre_carpeta"))
        if guardado and guardado.get("fecha"):
            info += "   \u00b7   guardado " + guardado["fecha"]
        etiqueta = ttk.Label(tarjeta, text=info, style="TarjetaSuave.TLabel")
        etiqueta.grid(row=1, column=1, columnspan=3, sticky="w", padx=(2, 0), pady=(4, 0))

        ayuda = AyudaEmergente(self, tarjeta,
                               detalle_grupo(rutas, grupo.get("nombre_carpeta")))
        ayuda.vincular(tarjeta, etiqueta)

    def _tarjeta_actualizacion(self, grupo):
        """Fila de Recientes de una actualizacion. No lleva estrella: los
        favoritos son grupos de extraccion. Pulsarla reabre la actualizacion
        de esa carpeta."""
        carpeta = grupo["rutas"][0]["ruta"]
        guardado = grupo.get("guardado")

        tarjeta = ttk.Frame(self.panel_recientes.interior, style="Tarjeta.TFrame",
                            padding=(6, 5, 8, 5))
        tarjeta.pack(fill="x", pady=PAD_FILA, padx=(0, 2))
        tarjeta.columnconfigure(1, weight=1)

        ttk.Label(tarjeta, text="\u21bb", style="TarjetaFiltro.TLabel",
                  font=(FUENTE, 13), width=2, anchor="center").grid(
                      row=0, column=0, rowspan=2, sticky="n", padx=(2, 6))
        ttk.Button(tarjeta, text="Actualizacion de " + nombre_carpeta(carpeta),
                   style="Ruta.TButton",
                   command=lambda c=carpeta: self._abrir_actualizar(c)).grid(
                       row=0, column=1, sticky="ew")
        if guardado:
            ttk.Button(tarjeta, text="Versiones viejas (%d)" % guardado.get("total", 0),
                       style="Pequeno.TButton",
                       command=lambda g=grupo: self._ver_guardado(g)).grid(
                           row=0, column=3, padx=(6, 0))
        self._poner_marca(tarjeta, grupo)

        info = acortar(carpeta, 60)
        if guardado and guardado.get("fecha"):
            info += "   \u00b7   guardado " + guardado["fecha"]
        etiqueta = ttk.Label(tarjeta, text=info, style="TarjetaSuave.TLabel")
        etiqueta.grid(row=1, column=1, columnspan=3, sticky="w", padx=(2, 0), pady=(4, 0))

        ayuda = AyudaEmergente(self, tarjeta, "Actualizacion de:\n" + carpeta)
        ayuda.vincular(tarjeta, etiqueta)

    def _alternar_estrella_reciente(self, grupo):
        rutas, carpeta = grupo["rutas"], grupo.get("nombre_carpeta") or ""
        if self.config_app.es_favorito_exacto(rutas, carpeta):
            self.config_app.quitar_favorito(rutas)
            self.config_app.guardar()
            self._tras_cambiar_favoritos()
        else:
            self._guardar_como_favorito(rutas, carpeta)

    def _cambiar_max_recientes(self):
        try:
            valor = int(self.var_max_recientes.get())
        except (TypeError, ValueError):
            return
        self.config_app.max_recientes = max(1, min(valor, TOPE_RECIENTES))
        self.config_app.recortar_recientes()
        # Guardar nunca puede pasar de Recordar: si se ha bajado Recordar por
        # debajo, el otro contador baja con el (y se borran las copias que
        # sobren).
        self.var_max_guardados.set(str(self.config_app.max_guardados))
        self.config_app.guardar()
        self._refrescar_recientes()

    def _cambiar_max_guardados(self):
        try:
            valor = int(self.var_max_guardados.get())
        except (TypeError, ValueError):
            return
        self.config_app.cambiar_max_guardados(valor)
        self.var_max_guardados.set(str(self.config_app.max_guardados))
        self.config_app.guardar()
        self._pintar_almacen()
        self._refrescar_recientes()

    def _pintar_almacen(self):
        if self.config_app.max_guardados == 0:
            texto = "No se guardan ficheros de las extracciones"
        else:
            texto = "Copias en: " + acortar(self.config_app.almacen(), 58)
        self.etiqueta_almacen.config(text=texto)

    def _elegir_almacen(self):
        ruta = filedialog.askdirectory(
            title="Carpeta donde guardar los ficheros de las ultimas extracciones",
            initialdir=self.config_app.almacen()
            if os.path.isdir(self.config_app.almacen()) else directorio_programa())
        if not ruta:
            return
        ruta = os.path.normpath(ruta)
        # Elegir la de por defecto la deja como "por defecto", para que siga
        # al programa si algun dia se cambia de sitio.
        if normalizar_ruta(ruta) == normalizar_ruta(almacen_por_defecto()):
            ruta = ""
        self.config_app.carpeta_guardados = ruta
        self.config_app.guardar()
        self._pintar_almacen()

    def _ver_guardado(self, grupo):
        guardado = grupo.get("guardado") or {}
        carpeta = guardado.get("carpeta", "")
        datos = leer_contenido_guardado(carpeta) if carpeta else None
        if datos is None:
            messagebox.showinfo(
                TITULO,
                "La copia guardada de esta extraccion ya no esta en el disco:\n\n%s"
                % (carpeta or "(sin ruta)"))
            self.config_app.olvidar_guardado(grupo)
            self.config_app.guardar()
            self._refrescar_recientes()
            return
        self._abrir_contenido(carpeta, datos)

    def _abrir_contenido(self, carpeta, datos):
        self.mostrar_pantalla(PantallaContenido,
                              lambda: PantallaContenido(self, carpeta, datos),
                              lambda p: p.cargar(carpeta, datos))

    # -- preferencias sueltas ----------------------------------------------

    def _cambiar_abrir(self):
        self.config_app.abrir_al_terminar = bool(self.var_abrir.get())
        self.config_app.guardar()

    def _cambiar_modo_carga(self):
        self.config_app.sustituir_al_cargar = bool(self.var_sustituir.get())
        self.config_app.guardar()

    def _modo_filtro_actual(self):
        texto = self.var_modo_filtro.get()
        for clave, etiqueta in MODOS_FILTRO:
            if etiqueta == texto:
                return clave
        return "contiene"

    # -- seleccion de carpetas ---------------------------------------------

    def _elegir_origen(self, linea):
        inicial = linea["ruta"].get().strip() or directorio_programa()
        ruta = filedialog.askdirectory(title="Selecciona la carpeta de origen",
                                       initialdir=inicial)
        if ruta:
            linea["ruta"].set(os.path.normpath(ruta))
            self._mostrar_final_ruta(linea)

    def _elegir_destino(self):
        inicial = self.var_destino.get().strip() or directorio_programa()
        ruta = filedialog.askdirectory(title="Selecciona la carpeta de destino",
                                       initialdir=inicial)
        if ruta:
            self.var_destino.set(os.path.normpath(ruta))
            self.config_app.destino = os.path.normpath(ruta)
            self.config_app.guardar()

    def _carpeta_escrita(self):
        """El nombre de carpeta tal como se guarda: '' si es el automatico."""
        return self.var_nombre_carpeta.get().lstrip()

    def _refrescar_destino_final(self):
        rutas = self._rutas_actuales()
        escrito = self._carpeta_escrita()
        if self.var_nombre_carpeta.get():
            self.fantasma_nombre.place_forget()
        else:
            self.fantasma_nombre.config(
                text="%s (automatico)" % nombre_carpeta_destino(rutas) if rutas
                else "(automatico)")
            self.fantasma_nombre.place(x=8, rely=0.5, anchor="w")

        nombre = nombre_carpeta_destino(rutas, escrito)
        error = error_nombre_carpeta(nombre)
        if error:
            self.etiqueta_destino_final.config(text=error, style="Error.TLabel")
            return
        self.etiqueta_destino_final.config(style="Suave.TLabel")
        if not rutas:
            self.etiqueta_destino_final.config(text="")
            return
        base = self.var_destino.get().strip().strip('"') or directorio_programa()
        carpeta = os.path.join(base, nombre)
        self.etiqueta_destino_final.config(
            text="%s %s" % (self._aviso_destino(carpeta), acortar(carpeta, 72)))

    def _se_extrae_encima(self, carpeta):
        """es_preexistente con memoria: se pregunta con cada tecla y el registro
        de una carpeta grande pesa."""
        registro = os.path.join(carpeta, REGISTRO_ORIGENES)
        clave = (normalizar_ruta(carpeta), firma_fichero(registro))
        if self._propiedad_vista[0] != clave:
            self._propiedad_vista = (clave, es_preexistente(carpeta))
        return self._propiedad_vista[1]

    def _aviso_destino(self, carpeta):
        if not os.path.isdir(carpeta):
            return "Se creara:"
        if self._se_extrae_encima(carpeta):
            return "Ya existe: se copiara encima, sin borrar nada:"
        return "Ya existe y se vaciara antes de copiar:"

    def _abrir_historial(self):
        self.mostrar_pantalla(PantallaHistorial, lambda: PantallaHistorial(self),
                              lambda p: p.rellenar())

    def ultima_extraccion(self):
        """Carpeta destino de la extraccion mas reciente que siga en el disco."""
        for entrada in self.config_app.historial:
            if tipo_historial(entrada) != "extraccion":
                continue
            destino = entrada.get("destino", "")
            if destino and os.path.isdir(destino):
                return destino
        return ""

    def _abrir_devolver(self, carpetas=None):
        """Sin carpetas, se abre con la de la ultima extraccion ya puesta (sin
        analizar: que se vea primero)."""
        def crear():
            ultima = "" if carpetas else self.ultima_extraccion()
            return PantallaDevolver(self, carpetas or ([ultima] if ultima else []),
                                    analizar=bool(carpetas))
        self.mostrar_pantalla(PantallaDevolver, crear, lambda p: p.recibir(carpetas))

    def _abrir_actualizar(self, carpeta=None):
        """Desde un reciente llega con su carpeta y analiza directamente."""
        self.mostrar_pantalla(
            PantallaActualizar,
            lambda: PantallaActualizar(self, carpeta, analizar=bool(carpeta)),
            lambda p: p.recibir(carpeta))

    # -- extraccion ---------------------------------------------------------

    def _recoger_lineas(self):
        """Valida las lineas y devuelve (rutas, error).

        Si error no es None, no se toca nada: se aborta la extraccion entera
        sin copiar un solo fichero, diciendo que linea y que texto falla.
        """
        global_ext = self.var_extension.get().strip()
        if global_ext:
            _, malas_globales = parsear_extensiones(global_ext)
            if malas_globales:
                return None, ("La extension global tiene un formato no valido: %s\n\n"
                              "Escribe extensiones conocidas, por ejemplo: .java .jsp"
                              % " ".join(malas_globales))

        recogidas = []
        for numero, linea in enumerate(self.lineas, start=1):
            ruta = linea["ruta"].get().strip().strip('"')
            texto_ext = linea["extensiones"].get().strip()

            if not ruta and not texto_ext:
                continue                          # linea vacia: se ignora
            if not ruta:
                return None, "La linea %d tiene extensiones pero no carpeta." % numero
            if not os.path.isdir(ruta):
                return None, "La carpeta de la linea %d no existe:\n%s" % (numero, ruta)

            validas, invalidas = parsear_extensiones(texto_ext)
            if invalidas:
                return None, ("Formato de extension no valido en la linea %d: %s\n\n"
                              "Separalas por espacios y usa extensiones conocidas, "
                              "por ejemplo: .java .jsp .css"
                              % (numero, " ".join(invalidas)))

            # Sin extensiones = todos los tipos. No es un error.
            recogidas.append({"ruta": os.path.normpath(ruta),
                              "extensiones": validas,
                              "filtros": normalizar_filtros(linea["filtros"]),
                              "subcarpetas": bool(linea["subcarpetas"].get())})

        if not recogidas:
            return None, "Indica al menos una carpeta de origen."

        # Misma carpeta en dos lineas CON LOS MISMOS FILTROS (y la misma
        # casilla de subcarpetas): se fusionan
        # sumando extensiones; si una de las dos es de todos los tipos, gana
        # esa. Si los filtros difieren se dejan como dos pasadas distintas (por
        # ejemplo, 10 al azar de una y todo lo pequeno de otra) y los ficheros
        # repetidos se descartan al buscar.
        fusionadas = []
        indice = {}
        for entrada in recogidas:
            clave = (normalizar_ruta(entrada["ruta"]), clave_filtros(entrada["filtros"]),
                     entrada["subcarpetas"])
            if clave in indice:
                destino = indice[clave]
                if not destino["extensiones"] or not entrada["extensiones"]:
                    destino["extensiones"] = []
                    continue
                for ext in entrada["extensiones"]:
                    if ext not in destino["extensiones"]:
                        destino["extensiones"].append(ext)
            else:
                indice[clave] = entrada
                fusionadas.append(entrada)

        return fusionadas, None

    def _iniciar_extraccion(self):
        if self._extrayendo or self.pila:
            return

        rutas, error = self._recoger_lineas()
        if error:
            self.var_estado.set("Revisa los datos.")
            messagebox.showerror(TITULO, error)
            return

        base_destino = self.var_destino.get().strip().strip('"') or directorio_programa()
        if not os.path.isdir(base_destino):
            messagebox.showerror(TITULO,
                                 "La carpeta de destino no existe:\n%s" % base_destino)
            return

        base_destino = os.path.normpath(base_destino)
        carpeta_escrita = self._carpeta_escrita()
        nombre = nombre_carpeta_destino(rutas, carpeta_escrita)
        error = error_nombre_carpeta(nombre)
        if error:
            self.var_estado.set("Revisa los datos.")
            messagebox.showerror(TITULO, error + ".")
            self.entrada_nombre.focus_set()
            return
        destino = os.path.join(base_destino, nombre)
        self._carpeta_en_curso = carpeta_escrita

        error = self._error_destino(destino, rutas)
        if error:
            messagebox.showerror(TITULO, error)
            return

        almacen = self.config_app.almacen() if self.config_app.max_guardados else None
        if almacen and not self._almacen_valido(rutas):
            return

        inclusion = self.var_incluir.get().strip().lower()
        exclusion = self.var_excluir.get().strip().lower()
        modo = self._modo_filtro_actual()

        self.var_estado.set("Buscando ficheros...")
        self.update_idletasks()

        ficheros, muestras = self._buscar(rutas, inclusion, modo, exclusion)
        if not ficheros:
            self.var_estado.set("Listo.")
            detalle = "\n".join("- " + acortar(e["ruta"], 60) for e in rutas)
            aviso = "No se ha encontrado ningun fichero en:\n%s" % detalle
            if inclusion or exclusion or any(filtros_activos(e["filtros"]) for e in rutas):
                aviso += "\n\nQuiza algun filtro es demasiado estricto."
            messagebox.showwarning(TITULO, aviso)
            return

        # Tres casos: la carpeta no existe, la creo ExtractJ (se vacia) o ya
        # existia (se copia encima, sin borrar nada).
        plan = None
        existe = os.path.isdir(destino)
        if existe and es_preexistente(destino):
            plan = self._preparar_encima(ficheros, destino, rutas)
            if plan is None:
                self.var_estado.set("Cancelado.")
                return
        elif existe and not self._confirmar_borrar_destino(destino):
            self.var_estado.set("Cancelado.")
            return

        self.config_app.extension = normalizar_extension(self.var_extension.get())
        self.config_app.destino = base_destino
        self.config_app.filtro_modo = modo
        self.config_app.guardar()

        # El boton de extraer pasa a ser el de cancelar mientras dura la copia.
        self._parar_revision()
        self._evento_cancelar.clear()
        self._extrayendo = True
        for boton in self.botones_navegar:
            boton.state(["disabled"])
        self.boton_extraer.config(text="Cancelar extraccion",
                                  command=self._cancelar_extraccion)
        self.ayuda_extraer.texto = "Parar sin dejar ficheros a medias"
        self.barra.config(maximum=len(ficheros), value=0)
        self.var_contador.set("0/%d" % len(ficheros))

        if plan is None:
            trabajo = (self._trabajo_copia,
                       (ficheros, destino, rutas, muestras, almacen, existe))
        else:
            trabajo = (self._trabajo_encima, (plan, destino, rutas, muestras, almacen))
        self.hilo = threading.Thread(target=self._trabajo_seguro, args=trabajo, daemon=True)
        self.hilo.start()
        self.after(60, self._procesar_cola)

    def _error_destino(self, destino, rutas):
        """Por que no se puede extraer en 'destino', o '' si se puede."""
        if os.path.lexists(destino) and not os.path.isdir(destino):
            return "Ya hay un fichero con el nombre de la carpeta de destino:\n\n%s" % destino
        for entrada in rutas:
            if esta_dentro(destino, entrada["ruta"]):
                return ("La carpeta de destino es una de las de origen, o esta dentro de "
                        "ella:\n\n%s\n\nElige otra ubicacion para evitar copiar sobre lo "
                        "copiado." % entrada["ruta"])
            if esta_dentro(entrada["ruta"], destino):
                return ("Una de las carpetas de origen esta dentro de la de destino:\n\n%s"
                        "\n\nElige otra ubicacion u otro nombre de carpeta."
                        % entrada["ruta"])
        if esta_dentro(self.config_app.almacen(), destino):
            return ("La carpeta de destino contiene las copias guardadas de ExtractJ:\n\n%s"
                    "\n\nElige otra ubicacion u otro nombre de carpeta."
                    % self.config_app.almacen())
        return ""

    def _almacen_valido(self, rutas):
        """Si el almacen de copias estuviera dentro de un origen, la siguiente
        extraccion de ese origen se llevaria tambien las copias."""
        for entrada in rutas:
            if esta_dentro(self.config_app.almacen(), entrada["ruta"]):
                messagebox.showerror(
                    TITULO,
                    "La carpeta donde se guardan las copias esta dentro de una "
                    "de origen:\n\n%s\n\nCambiala en Recientes > Cambiar..."
                    % entrada["ruta"])
                return False
        return True

    def _preparar_encima(self, ficheros, destino, rutas):
        """El plan para extraer encima, con todas las colisiones decididas, o
        None si se cancela. Se hace aqui, antes de lanzar el hilo, porque los
        dialogos tienen que ir en el hilo de la interfaz."""
        self.var_estado.set("Comparando con lo que ya hay...")
        self.update_idletasks()
        cambiados, _ = cambios_sin_devolver(destino)
        if cambiados:
            eleccion = preguntar_opciones(
                self, "Cambios sin devolver",
                "La carpeta de destino ya existia, asi que no se borra nada:\n%s\n\n"
                "Pero tiene %d fichero(s) modificados que todavia no se han devuelto al "
                "origen. Si alguno coincide con lo que vas a extraer, se te preguntara "
                "que hacer con el." % (destino, cambiados),
                [("devolver", "Devolver primero..."), ("extraer", "Extraer igualmente"),
                 ("cancelar", "Cancelar")], por_defecto="devolver")
            if eleccion == "devolver":
                self._abrir_devolver([destino])
            if eleccion != "extraer":
                return None
        try:
            plan = planificar_encima(ficheros, destino)
        except OSError as error:
            messagebox.showerror(TITULO, "No se ha podido leer la carpeta de destino:\n%s"
                                 % error)
            return None
        if not self._resolver_colisiones(plan, destino):
            return None
        if any(i["accion"] == "sustituir" for i in plan) and not self._almacen_valido(rutas):
            return None
        return plan

    def _resolver_colisiones(self, plan, destino):
        """Pregunta por cada nombre que coincide. False si se cancela."""
        colisiones = [i for i in plan if i["accion"] == "colision"]
        for indice, item in enumerate(colisiones):
            dialogo = DialogoColision(self, item, destino, len(colisiones) - indice - 1)
            self.wait_window(dialogo)
            if dialogo.resultado is None:
                return False
            for afectado in colisiones[indice:] if dialogo.para_todos else [item]:
                afectado["accion"] = dialogo.resultado
            if dialogo.para_todos:
                break
        return True

    def _confirmar_borrar_destino(self, destino):
        """La carpeta destino se borra entera antes de copiar. Si tiene
        cambios sin devolver al origen, se ofrece devolverlos primero."""
        self.var_estado.set("Revisando la carpeta de destino...")
        self.update_idletasks()
        cambiados, nuevos = cambios_sin_devolver(destino)
        self.var_estado.set("Listo.")
        if not cambiados and not nuevos:
            return messagebox.askyesno(
                TITULO,
                "La carpeta de destino ya existe y se va a borrar por completo "
                "antes de copiar:\n\n%s\n\nContinuar?" % destino)

        piezas = []
        if cambiados:
            piezas.append("%d fichero(s) modificados que todavia no se han devuelto "
                          "al origen" % cambiados)
        if nuevos:
            piezas.append("%d fichero(s) que no vienen de la extraccion "
                          "(nuevos o renombrados)" % nuevos)
        texto = ("La carpeta de destino se va a borrar por completo antes de copiar:"
                 "\n%s\n\nY tiene %s.\n\nSi extraes ahora, se pierden."
                 % (destino, " y ".join(piezas)))
        opciones = [("extraer", "Extraer igualmente"), ("cancelar", "Cancelar")]
        if cambiados:
            opciones.insert(0, ("devolver", "Devolver primero..."))
        eleccion = preguntar_opciones(self, "Cambios sin devolver", texto, opciones,
                                      por_defecto=opciones[0][0])
        if eleccion == "devolver":
            self._abrir_devolver([destino])
            return False
        return eleccion == "extraer"

    def _cancelar_extraccion(self):
        if self._extrayendo:
            self._evento_cancelar.set()
            self.boton_extraer.state(["disabled"])
            self.var_estado.set("Cancelando...")

    def _restaurar_boton_extraer(self):
        self._extrayendo = False
        self._programar_revision()
        for boton in self.botones_navegar:
            boton.state(["!disabled"])
        self.boton_extraer.config(text="Extraer ficheros",
                                  command=self._iniciar_extraccion)
        self.ayuda_extraer.texto = "Copiar los ficheros al destino (Ctrl+Enter)"
        self.boton_extraer.state(["!disabled"])

    @staticmethod
    def _buscar(rutas, inclusion, modo, exclusion):
        """Recorre cada origen con SUS extensiones y SUS filtros.

        Orden por fichero: extension, filtro global de nombre, filtros de la
        carpeta (texto y tamano). La muestra aleatoria se aplica al final, por
        carpeta, sobre lo que haya sobrevivido. Devuelve (ficheros, muestras),
        donde muestras lista (ruta, elegidos, candidatos) de las carpetas en
        las que se ha sacado muestra.
        """
        encontrados = []
        vistos = set()
        muestras = []

        for entrada in rutas:
            extensiones = set(entrada["extensiones"])   # vacio = todos los tipos
            filtros = normalizar_filtros(entrada.get("filtros"))
            candidatos = []

            for carpeta, nombre in recorrer_ficheros(entrada["ruta"],
                                                     entrada.get("subcarpetas", True)):
                # Si el origen es a su vez una carpeta de copias, su registro y
                # su base no son ficheros del usuario.
                if nombre.lower() in FICHEROS_PROPIOS:
                    continue
                if (extensiones
                        and os.path.splitext(nombre)[1].lower() not in extensiones):
                    continue
                if not coincide_filtro(nombre, inclusion, modo, exclusion):
                    continue
                completa = os.path.join(carpeta, nombre)
                if not pasa_filtros_carpeta(completa, nombre, filtros):
                    continue
                candidatos.append(completa)

            elegidos = aplicar_muestra(candidatos, filtros)
            if filtros["azar_modo"] and candidatos:
                muestras.append((entrada["ruta"], len(elegidos), len(candidatos)))

            for completa in elegidos:
                clave = normalizar_ruta(completa)
                if clave in vistos:
                    continue
                vistos.add(clave)
                encontrados.append(completa)

        return encontrados, muestras

    def _trabajo_seguro(self, trabajo, argumentos):
        """Se ejecuta en un hilo aparte. Pase lo que pase, la interfaz recibe un
        final: si no, se quedaria esperando con los botones apagados."""
        try:
            trabajo(*argumentos)
        except Exception as error:
            self.cola.put(("error", "La extraccion ha fallado:\n%s"
                           % (str(error) or error.__class__.__name__)))

    def _trabajo_copia(self, ficheros, destino, rutas, muestras, almacen, vaciar):
        """Extraccion en una carpeta de ExtractJ, nueva o vaciada antes."""
        try:
            if vaciar:
                shutil.rmtree(destino)
            os.makedirs(destino)         # si ha aparecido entretanto, no es nuestra
        except OSError as error:
            self.cola.put(("error",
                           "No se ha podido preparar la carpeta de destino:\n%s" % error))
            return

        copiados = 0
        fallidos = []
        contenido = []          # para el marcador de la copia guardada
        origenes, huellas, ramas = {}, {}, {}   # registro para Devolver al origen
        cache_ramas = {}

        for indice, (ruta, nombre) in enumerate(nombres_de_extraccion(ficheros), start=1):
            if self._evento_cancelar.is_set():
                break
            try:
                huellas[nombre] = copiar_con_huella(ruta, os.path.join(destino, nombre))
                origenes[nombre] = ruta
                ramas[nombre] = rama_git(os.path.dirname(ruta), cache_ramas)
                copiados += 1
                contenido.append(self._ficha(nombre, ruta))
            except OSError:
                fallidos.append(nombre)
            self.cola.put(("avance", indice, len(ficheros), nombre))

        if self._evento_cancelar.is_set():
            # Cancelada: lo copiado a medias no sirve. Se borra la carpeta, que
            # acaba de crear este mismo metodo.
            shutil.rmtree(destino, ignore_errors=True)
            self.cola.put(("cancelado", copiados, len(ficheros),
                           "Se ha borrado la carpeta de destino para no dejar nada a "
                           "medias:\n%s" % destino))
            return

        # El registro va ANTES de la copia guardada, para que esta lo lleve
        # tambien y se pueda devolver al origen desde ella.
        error_registro = None
        self.cola.put(("estado", "Guardando el registro..."))
        try:
            escribir_registro_origenes(destino, origenes, huellas, ramas, preexistente=False)
            actualizar_base(destino, {n: os.path.join(destino, n) for n in origenes},
                            conservar=False)
        except OSError as error:
            error_registro = str(error)

        guardado, error_guardado = None, None
        if almacen and copiados:
            self.cola.put(("estado", "Guardando copia de la extraccion..."))
            guardado, error_guardado = self._guardar_copia(destino, almacen, rutas, contenido)

        self.cola.put(("fin", {
            "copiados": copiados, "fallidos": fallidos, "destino": destino,
            "rutas": rutas, "muestras": muestras, "guardado": guardado,
            "error_guardado": error_guardado, "error_registro": error_registro,
            "ramas": sorted({r for r in ramas.values() if r})}))

    def _trabajo_encima(self, plan, destino, rutas, muestras, almacen):
        """Extraccion encima de una carpeta que ya existia."""
        total = len(plan)
        hecho = extraer_encima(
            plan, destino, self.config_app.almacen(), self._evento_cancelar.is_set,
            lambda indice, nombre: self.cola.put(("avance", indice, total, nombre)))
        copiados = len(hecho["nuevos"]) + len(hecho["sustituidos"])
        if hecho["cancelado"]:
            if hecho["sin_restaurar"]:
                texto = ("La carpeta ya existia y no se ha podido dejar como estaba. "
                         "Revisa estos ficheros de %s:\n%s" % (
                             destino, "\n".join(hecho["sin_restaurar"][:10])))
                if hecho["copia"]:
                    texto += "\n\nLo sustituido esta en:\n%s" % hecho["copia"]
            else:
                texto = ("La carpeta de destino ya existia y se ha dejado como estaba:\n%s"
                         % destino)
            self.cola.put(("cancelado", copiados, total, texto))
            return

        # La copia guardada lleva solo lo de esta extraccion, no toda la carpeta.
        guardado, error_guardado = None, None
        presentes = hecho["nuevos"] + hecho["sustituidos"] + hecho["identicos"]
        if almacen and presentes:
            self.cola.put(("estado", "Guardando copia de la extraccion..."))
            guardado, error_guardado = self._guardar_copia(
                destino, almacen, rutas,
                [self._ficha(i["nombre"], i["origen"]) for i in presentes], presentes)

        self.cola.put(("fin", {
            "copiados": copiados, "fallidos": [i["nombre"] for i in hecho["fallidos"]],
            "destino": destino, "rutas": rutas, "muestras": muestras,
            "guardado": guardado, "error_guardado": error_guardado,
            "error_registro": hecho["error_registro"], "encima": hecho,
            "ramas": sorted({i["rama"] for i in presentes if i["rama"]})}))

    @staticmethod
    def _ficha(nombre, origen):
        """Un fichero en el marcador de una copia guardada."""
        try:
            octetos = os.path.getsize(origen)
        except OSError:
            octetos = 0
        return {"nombre": nombre, "origen": origen, "bytes": octetos}

    @staticmethod
    def _guardar_copia(destino, almacen, rutas, contenido, items=None):
        """Copia el resultado al almacen con su marcador. Devuelve (info, error).
        Con 'items' (al extraer encima) solo van esos ficheros, con su registro.

        Se copia desde la carpeta destino recien llenada, no otra vez desde los
        origenes: asi la copia es exactamente lo que se extrajo, con los
        nombres _1, _2 ya resueltos y la misma muestra aleatoria.
        """
        ahora = datetime.now()
        nombre = ahora.strftime("%Y-%m-%d_%H-%M-%S") + "_" + os.path.basename(destino)
        carpeta = os.path.join(almacen, nombre)
        sufijo = 2
        while os.path.exists(carpeta):
            carpeta = os.path.join(almacen, "%s_%d" % (nombre, sufijo))
            sufijo += 1
        try:
            os.makedirs(almacen, exist_ok=True)
            if items is None:
                shutil.copytree(destino, carpeta)
            else:
                os.makedirs(carpeta)
                for item in items:
                    shutil.copy2(os.path.join(destino, item["nombre"]),
                                 os.path.join(carpeta, item["nombre"]))
                escribir_registro_origenes(
                    carpeta, {i["nombre"]: i["origen"] for i in items},
                    {i["nombre"]: i["huella"] for i in items},
                    {i["nombre"]: i["rama"] for i in items}, preexistente=False)
                actualizar_base(carpeta, {i["nombre"]: os.path.join(carpeta, i["nombre"])
                                          for i in items}, conservar=False)
            with open(os.path.join(carpeta, MARCADOR_GUARDADO), "w", encoding="utf-8") as f:
                json.dump({
                    "programa": FIRMA_PROGRAMA,
                    "version": 1,
                    "fecha": ahora.strftime("%d/%m/%Y %H:%M:%S"),
                    "destino": destino,
                    "rutas": [copiar_entrada(r) for r in rutas],
                    "ficheros": contenido,
                }, f, indent=2, ensure_ascii=False)
        except OSError as error:
            # A medio copiar no sirve: se limpia. Aqui si se puede borrar sin
            # marcador porque la carpeta la acaba de crear este mismo metodo.
            if os.path.isdir(carpeta):
                shutil.rmtree(carpeta, ignore_errors=True)
            return None, str(error)
        return {"carpeta": carpeta, "fecha": ahora.strftime("%d/%m/%Y %H:%M"),
                "total": len(contenido)}, None

    def _procesar_cola(self):
        try:
            while True:
                mensaje = self.cola.get_nowait()
                tipo = mensaje[0]

                if self._cerrar_al_terminar and tipo in ("error", "cancelado", "fin"):
                    # Se pidio salir a media copia: el hilo ya ha dejado todo en
                    # su sitio, asi que ahora si.
                    if tipo == "fin":
                        self._apuntar_extraccion(mensaje[1])
                    self._extrayendo = False
                    self._cerrar()
                    return

                if tipo == "avance":
                    _, indice, total, nombre = mensaje
                    self.barra.config(value=indice)
                    self.var_contador.set("%d/%d" % (indice, total))
                    self.var_estado.set("Copiando: " + acortar(nombre, 40))

                elif tipo == "estado":
                    self.var_estado.set(mensaje[1])

                elif tipo == "error":
                    self._restaurar_boton_extraer()
                    self.var_estado.set("Error.")
                    self._refrescar_destino_final()
                    messagebox.showerror(TITULO, mensaje[1])
                    return

                elif tipo == "cancelado":
                    _, copiados, total, detalle = mensaje
                    self._restaurar_boton_extraer()
                    self.barra.config(value=0)
                    self.var_contador.set("")
                    self.var_estado.set("Extraccion cancelada (%d de %d)." % (copiados, total))
                    self._refrescar_destino_final()
                    messagebox.showinfo(
                        TITULO,
                        "Extraccion cancelada tras copiar %d de %d ficheros.\n\n%s\n\n"
                        "No se ha anadido a Recientes ni al historial."
                        % (copiados, total, detalle))
                    return

                elif tipo == "fin":
                    self._finalizar(mensaje[1])
                    return
        except queue.Empty:
            pass

        self.after(60, self._procesar_cola)

    def _apuntar_extraccion(self, r):
        """Recientes se apunta al TERMINAR: una extraccion cancelada no cuenta."""
        cfg = self.config_app
        copia = (r.get("encima") or {}).get("copia", "")
        cfg.anadir_reciente(r["rutas"], carpeta=self._carpeta_en_curso,
                            destino=r["destino"])
        cfg.anadir_historial(r["copiados"], r["rutas"], r["destino"], copia, r["ramas"])
        if r["guardado"]:
            cfg.asignar_guardado(r["rutas"], r["guardado"])
        cfg.guardar()
        if copia:
            limpiar_devoluciones(cfg.almacen(), cfg.devoluciones_dias, cfg.devoluciones_max)

    @staticmethod
    def _resumen_encima(hecho):
        lineas = []
        for clave, uno, varios in (
                ("nuevos", "1 nuevo", "%d nuevos"),
                ("sustituidos", "1 sustituido", "%d sustituidos"),
                ("identicos", "1 que ya era igual", "%d que ya eran iguales"),
                ("mantenidos", "1 que se ha mantenido como estaba",
                 "%d que se han mantenido como estaban")):
            cuantos = len(hecho[clave])
            if cuantos:
                lineas.append("- " + (uno if cuantos == 1 else varios % cuantos))
        texto = "\n\nLa carpeta ya existia y no se ha borrado nada:\n" + "\n".join(lineas) \
            if lineas else ""
        if hecho["copia"]:
            texto += "\n\nVersiones sustituidas guardadas en:\n%s" % hecho["copia"]
        return texto

    def _finalizar(self, r):
        """r es el dict que manda el hilo al terminar."""
        copiados, destino, rutas = r["copiados"], r["destino"], r["rutas"]
        fallidos, muestras, guardado = r["fallidos"], r["muestras"], r["guardado"]
        error_guardado, error_registro = r["error_guardado"], r["error_registro"]
        self._restaurar_boton_extraer()
        self.var_estado.set("Hecho. %d ficheros copiados." % copiados)
        self._apuntar_extraccion(r)
        self._refrescar_recientes()
        self._refrescar_estrella()
        self._refrescar_destino_final()

        tipos = resumen_extensiones(rutas)
        resumen = ("Se han copiado %d ficheros (%s) desde %d carpeta(s).\n\nDestino:\n%s"
                   % (copiados, tipos, len(rutas), destino))
        if r.get("encima"):
            resumen += self._resumen_encima(r["encima"])
        if muestras:
            resumen += "\n\nMuestra aleatoria:"
            for ruta, elegidos, candidatos in muestras:
                resumen += "\n- %s: %d de %d" % (acortar(ruta, 46), elegidos, candidatos)
        if guardado:
            resumen += "\n\nCopia guardada en:\n%s" % guardado["carpeta"]
        elif error_guardado:
            resumen += ("\n\nLa extraccion es correcta, pero no se ha podido guardar "
                        "la copia:\n%s" % error_guardado)
        if fallidos:
            resumen += "\n\nNo se han podido copiar %d ficheros:\n%s" % (
                len(fallidos), "\n".join(fallidos[:10]))
        if error_registro:
            resumen += ("\n\nNo se ha podido guardar el registro de origenes, asi que "
                        "Devolver al origen no sabra si un original ha cambiado:\n%s"
                        % error_registro)
        if fallidos or error_guardado or error_registro:
            messagebox.showwarning(TITULO, resumen)
        else:
            messagebox.showinfo(TITULO, resumen)

        # Se abre despues del aviso para que no quede el explorador tapado por
        # el dialogo modal. Solo si se ha copiado algo.
        if self.var_abrir.get() and copiados > 0:
            if not abrir_carpeta(destino):
                self.var_estado.set(
                    "Hecho. %d ficheros copiados. No se ha podido abrir la carpeta."
                    % copiados)

    # -- cierre --------------------------------------------------------------

    def _cerrar(self):
        if self._extrayendo:
            # Cortar el hilo en seco dejaria la carpeta a medias: se cancela
            # bien y la ventana se cierra cuando haya terminado de recoger.
            if not self._cerrar_al_terminar and messagebox.askyesno(
                    TITULO, "Hay una extraccion en marcha.\n\nCancelarla y salir?"):
                if self._extrayendo:
                    self._cerrar_al_terminar = True
                    self._cancelar_extraccion()
                else:
                    self._cerrar()       # ha terminado mientras se preguntaba
            return
        self._guardar_tamano()
        for pantalla in reversed(self.pila):
            pantalla.al_salir()
        self.config_app.extension = normalizar_extension(self.var_extension.get())
        destino = self.var_destino.get().strip()
        if destino:
            self.config_app.destino = os.path.normpath(destino)
        self.config_app.filtro_modo = self._modo_filtro_actual()
        self.config_app.guardar()
        self.destroy()


def main():
    Aplicacion().mainloop()


if __name__ == "__main__":
    main()
