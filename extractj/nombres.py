"""Extensiones y nombre de la carpeta de extracción."""

import re

PREFIJO_CARPETA = "Copia"
SUFIJO_MIXTO = "MIXTO"
SUFIJO_TODO = "TODO"
MARCA_EXTENSION = "{EXT}"    # en un nombre propio, se cambia por el sufijo
NOMBRES_RESERVADOS = ({"CON", "PRN", "AUX", "NUL", "CONIN$", "CONOUT$"}
                      | {d + n for d in ("COM", "LPT") for n in "123456789\u00b9\u00b2\u00b3"})
TEXTO_TODOS = "todos los tipos"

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


def es_nombre_automatico(nombre):
    """True para CopiaJAVA, CopiaMIXTO, CopiaTODO... Hasta la 2.2, las unicas
    carpetas que creaba una extraccion."""
    nombre = nombre.upper()
    if not nombre.startswith(PREFIJO_CARPETA.upper()):
        return False
    sufijo = nombre[len(PREFIJO_CARPETA):]
    return sufijo in (SUFIJO_MIXTO, SUFIJO_TODO) or "." + sufijo.lower() in EXTENSIONES_VALIDAS
