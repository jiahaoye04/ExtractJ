"""Lo que ExtractJ deja en cada carpeta: registro de orígenes, huellas, texto base y marcador de las copias guardadas."""

import codecs
import contextlib
import hashlib
import json
import os
import re
import shutil
import stat
import string
import zipfile
import zlib
from datetime import datetime

from extractj.git import hay_workspace, raiz_de_original
from extractj.nombres import es_nombre_automatico
from extractj.rutas import esta_dentro, nombre_carpeta
from extractj.textos import tx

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

# Ficheros de la carpeta que nunca se intentan actualizar.
FICHEROS_PROPIOS = {REGISTRO_ORIGENES.lower(), MARCADOR_GUARDADO.lower(),
                    FICHERO_BASE.lower()}
FICHEROS_IGNORADOS = FICHEROS_PROPIOS | {"desktop.ini", "thumbs.db", ".ds_store"}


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


def borrar_carpeta(carpeta, ignore_errors=False):
    """shutil.rmtree que tambien puede con los ficheros de solo lectura: las copias
    heredan ese atributo del original y Windows no deja borrarlos."""
    for raiz, _, ficheros in os.walk(carpeta):
        for nombre in ficheros:
            ruta = os.path.join(raiz, nombre)
            if not os.access(ruta, os.W_OK):
                with contextlib.suppress(OSError):
                    os.chmod(ruta, stat.S_IWRITE)
    shutil.rmtree(carpeta, ignore_errors=ignore_errors)


def borrar_carpeta_guardada(carpeta):
    """Borra una copia guardada SOLO si lleva el marcador de ExtractJ.

    Es la unica funcion que borra copias. La comprobacion del marcador es la
    red de seguridad: un config editado a mano, o una ruta que apunte a otra
    cosa, nunca acaba en un rmtree de algo que no haya creado el programa.
    """
    if not carpeta or leer_contenido_guardado(carpeta) is None:
        return False
    borrar_carpeta(carpeta, ignore_errors=True)
    return True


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
    raices       = {nombre del fichero: raiz del repositorio o worktree del original}.
                   Hasta el formato 3 no va: raices_de_registro la deduce.
    no_elegidas  = {nombre del fichero: {"huella", "original"}} de las copias que se
                   descartaron al devolver otra al mismo original. Solo vale mientras la
                   copia siga con esa huella. Hasta el formato 4 no va: ninguna.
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
    for clave in ("origenes", "huellas", "ramas", "raices"):
        bruto = datos.get(clave)
        registro[clave] = {str(k): str(v) for k, v in bruto.items() if k and v} \
            if isinstance(bruto, dict) else {}
    bruto = datos.get("no_elegidas")
    registro["no_elegidas"] = {
        str(k): {"huella": v["huella"], "original": v["original"]} for k, v in bruto.items()
        if isinstance(v, dict) and all(v.get(c) and isinstance(v[c], str)
                                       for c in ("huella", "original"))} \
        if isinstance(bruto, dict) else {}
    preexistente = datos.get("carpeta_preexistente")
    registro["preexistente"] = preexistente if isinstance(preexistente, bool) else None
    return registro


def registro_vacio():
    return {"origenes": {}, "huellas": {}, "ramas": {}, "raices": {}, "no_elegidas": {},
            "preexistente": None}


def raices_de_registro(registro, borradas=()):
    """{nombre: raiz} de los que vienen de un repositorio. Lo que no este apuntado se
    deduce subiendo desde el original.

    'borradas' son las raices conocidas que ya no estan en el disco. Subiendo no se dan
    con ellas: si el worktree estaba dentro de otro repositorio saldria ese, y se
    ofreceria recrear sus carpetas alli."""
    cache, raices, hallada = {}, {}, {}
    borradas = sorted(borradas, key=len)         # de fuera hacia dentro: gana la mas cercana
    for nombre, original in registro["origenes"].items():
        raiz = registro["raices"].get(nombre)
        if not raiz or not esta_dentro(original, raiz):
            raiz = raiz_de_original(original, registro["ramas"].get(nombre, ""), cache)
            clave = os.path.dirname(original), raiz
            if clave not in hallada:
                for borrada in borradas:
                    if esta_dentro(original, borrada) and (
                            not hay_workspace(raiz) or esta_dentro(borrada, raiz)):
                        raiz = borrada
                hallada[clave] = raiz
            raiz = hallada[clave]
        if raiz:
            raices[nombre] = raiz
    return raices


def leer_registro(carpeta):
    """(origenes, huellas) del registro de la carpeta, o None si no hay."""
    registro = leer_registro_completo(carpeta)
    return (registro["origenes"], registro["huellas"]) if registro else None


def leer_registro_origenes(carpeta):
    """{nombre del fichero: ruta original} guardado en la carpeta. {} si no hay."""
    registro = leer_registro(carpeta)
    return registro[0] if registro else {}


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
                               preexistente=None, raices=None, no_elegidas=None):
    """Escribe el registro. Lo que no se indica se conserva: las huellas, las ramas
    y las raices de los ficheros que siguen en 'origenes', las copias no elegidas y de
    quien es la carpeta."""
    if preexistente is None:
        preexistente = es_preexistente(carpeta)
    if None in (huellas, ramas, raices, no_elegidas):
        previo = leer_registro_completo(carpeta) or registro_vacio()
        huellas = previo["huellas"] if huellas is None else huellas
        ramas = previo["ramas"] if ramas is None else ramas
        raices = previo["raices"] if raices is None else raices
        no_elegidas = previo["no_elegidas"] if no_elegidas is None else no_elegidas

    def ordenado(valores):
        return dict(sorted(((k, v) for k, v in valores.items() if k in origenes and v),
                           key=lambda par: par[0].lower()))

    datos = json.dumps({
        "programa": FIRMA_PROGRAMA,
        "version": 5,
        "actualizado": datetime.now().strftime("%d/%m/%Y %H:%M:%S"),
        "carpeta_preexistente": bool(preexistente),
        "origenes": ordenado(origenes),
        "huellas": ordenado(huellas),
        "ramas": ordenado(ramas),
        "raices": ordenado(raices),
        "no_elegidas": dict(sorted(no_elegidas.items(), key=lambda par: par[0].lower())),
    }, indent=2, ensure_ascii=False)
    with escritura_atomica(os.path.join(carpeta, REGISTRO_ORIGENES)) as f:
        f.write(datos.encode("utf-8"))


def registro_para_cambiar(carpeta):
    """El registro de la carpeta, o uno vacio si no tiene. Lanza OSError si lo hay y no se
    puede leer: escribir encima perderia lo que dice de los demas ficheros."""
    registro = leer_registro_completo(carpeta)
    if registro is None and os.path.lexists(os.path.join(carpeta, REGISTRO_ORIGENES)):
        raise OSError(tx("registro.ilegible"))
    return registro or registro_vacio()


def apuntar_no_elegidas(carpeta, cambios):
    """Pone en el registro de la carpeta las copias no elegidas, {nombre: {"huella",
    "original"}}, o las quita, {nombre: None}. Lo demas se queda igual, salvo que en una
    extraccion se apunta el original del que no lo tuviera: si no, no se sabria de cual se
    descarto. Sin registro se crea uno, que no dice nada de los originales. Lanza OSError."""
    registro = registro_para_cambiar(carpeta)
    origenes = registro["origenes"]
    nuevas = {n: v for n, v in {**registro["no_elegidas"], **cambios}.items() if v}
    if nuevas == registro["no_elegidas"]:
        return
    if origenes:
        origenes = {**{n: v["original"] for n, v in nuevas.items()}, **origenes}
    escribir_registro_origenes(carpeta, origenes, no_elegidas=nuevas)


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


def _codificacion(datos):
    """'utf-8', 'cp1252' o '' si es todo ASCII sin BOM y no se puede saber. Solo para
    lo que decodificar_texto da por texto."""
    if datos.startswith(codecs.BOM_UTF8):
        return "utf-8"
    if datos.isascii():
        return ""
    try:
        datos.decode("utf-8")
        return "utf-8"
    except UnicodeDecodeError:
        return "cp1252"


def _salto(datos):
    """b"\\r\\n" o b"\\n" si todos los saltos son ese; None si se mezclan o no hay."""
    crlf = datos.count(b"\r\n")
    lf, cr = datos.count(b"\n") - crlf, datos.count(b"\r") - crlf
    if cr or bool(crlf) == bool(lf):
        return None
    return b"\r\n" if crlf else b"\n"


def _lineas_raras(datos):
    """Las lineas con algo que no es ASCII."""
    return {linea for linea in re.split(rb"[\r\n]+", datos) if not linea.isascii()}


def _codificacion_declarada(datos, con_meta):
    """La que el propio fichero dice que usa (XML, JSP, HTML o CSS), o ''. Solo se mira
    donde es una declaracion: el mismo texto dentro de un .java no significa nada. Con
    'con_meta', el <meta> cuenta aunque haya etiquetas de JSP."""
    cabeza = _cabeza(datos)
    if cabeza.startswith(b"<?xml"):
        patrones = [rb"<\?xml[^>]*?\sencoding\s*=\s*[\"']([\w.:-]+)"]
    elif cabeza.startswith(b"@charset"):
        patrones = [rb"@charset\s+[\"']([\w.:-]+)"]
    elif cabeza.startswith(b"<"):
        patrones = [rb"<%@[^%]*?\bpageEncoding\s*=\s*[\"']([\w.:-]+)",
                    rb"<%@[^%]*?\bcontentType\s*=\s*[\"'][^\"']*?charset\s*=\s*([\w.:-]+)"]
        if con_meta:
            patrones.append(rb"<meta\b[^>]*?\bcharset\s*=\s*[\"']?([\w.:-]+)")
    else:
        return ""
    for patron in patrones:
        dicha = re.search(patron, cabeza, re.I)
        if dicha:
            nombre = dicha.group(1).decode("ascii", "replace").lower()
            try:
                return codecs.lookup(nombre).name
            except LookupError:
                return nombre
    return ""


def _cabeza(datos):
    return datos.removeprefix(codecs.BOM_UTF8)[:8192].lstrip()


def _codificacion_de_destino(original, copia):
    """Con cual se escribe el original: 'utf-8', 'cp1252', otra que declare la copia, o ''
    si no se puede saber y se deja la de la copia.

    Es la del original, salvo que la copia declare otra: ese cambio es a proposito, y con
    la del original el fichero diria una y llevaria otra."""
    suya = _codificacion(original)
    # En un JSP, <meta> habla de la respuesta. Pero si solo uno de los dos tiene <%, hay que
    # mirar lo mismo en ambos: si no, anadir una etiqueta pareceria cambiar la declaracion.
    con_meta = not all(b"<%" in _cabeza(datos) for datos in (original, copia))
    antes, ahora = (_codificacion_declarada(datos, con_meta) for datos in (original, copia))
    if suya and antes == ahora:
        return suya
    if not ahora:
        # Un XML que deja de decirla esta en UTF-8; en lo demas, quitarla no cambia nada
        return "utf-8" if antes and _cabeza(original).startswith(b"<?xml") else suya
    if ahora in ("cp1252", "iso8859-1"):     # Windows-1252 es ISO-8859-1 y algo mas
        return "cp1252"
    en_utf8 = _codificacion(copia) != "cp1252"
    if ahora == "utf-8":
        # Si la copia no esta en UTF-8, solo se sabe leer si el original era cp1252
        return ahora if en_utf8 or antes in ("", "cp1252", "iso8859-1", "utf-8") else ""
    return ahora if en_utf8 and _admite_ascii(ahora) else ""


def _admite_ascii(codificacion):
    """Si es una codificacion conocida, de las que escriben el ASCII tal cual y tienen
    algo mas."""
    try:
        return codificacion != "ascii" and \
            string.printable.encode(codificacion) == string.printable.encode("ascii")
    except (LookupError, ValueError):
        return False


def con_formato_de(original, copia):
    """(bytes, no_caben): el texto de 'copia' con la codificacion, el BOM y los saltos
    de linea de 'original'. Los dos son bytes. Lo que no es texto vuelve tal cual.

    'no_caben' son los caracteres que no existen en la codificacion en que hay que
    escribir, [(caracter, linea)] con la primera linea de cada uno. Si hay alguno, los
    bytes van en UTF-8: nunca se convierte a medias. Quien llama decide si los usa.

    Lo que no se puede saber del original se deja como venga en la copia: la
    codificacion si es todo ASCII y no la declara, y los saltos si se mezclan o no hay.
    El salto final es contenido: manda la copia.

    Si la copia declara otra codificacion que el original (encoding="..." en un XML,
    pageEncoding en un JSP...), el texto se escribe en esa, la haya usado o no el editor.
    """
    texto = decodificar_texto(copia)
    if not original or texto is None or decodificar_texto(original) is None:
        return copia, []
    codificacion, no_caben = _codificacion_de_destino(original, copia), {}
    if codificacion != "utf-8" and _codificacion(original) == "cp1252" \
            and _lineas_raras(copia) & _lineas_raras(original):
        # Un cp1252 puede parecer UTF-8 por casualidad ("Ã±"). Si comparten una linea
        # con tildes byte a byte, la copia no ha cambiado de codificacion.
        with contextlib.suppress(UnicodeDecodeError):
            texto = copia.decode("cp1252")
    if not codificacion:
        datos = copia.removeprefix(codecs.BOM_UTF8)
    else:
        try:
            datos = texto.encode(codificacion)
        except UnicodeEncodeError:
            datos = texto.encode("utf-8")
            for numero, linea in enumerate(re.split(r"\r\n|\r|\n", texto), start=1):
                for caracter in linea:
                    if not caracter.isascii() and caracter not in no_caben:
                        try:
                            caracter.encode(codificacion)
                        except UnicodeEncodeError:
                            no_caben[caracter] = numero
        if original.startswith(codecs.BOM_UTF8) and (codificacion == "utf-8" or no_caben):
            datos = codecs.BOM_UTF8 + datos
    salto = _salto(original)
    if salto:
        datos = datos.replace(b"\r\n", b"\n").replace(b"\n", salto)
    return datos, list(no_caben.items())


def leer_con_formato(copia, original):
    """con_formato_de con dos rutas: (bytes, no_caben), o (None, []) si alguno no se
    puede leer, es binario o es demasiado grande. Entonces se copia tal cual."""
    bytes_copia, bytes_original = leer_texto_pequeno(copia), leer_texto_pequeno(original)
    if bytes_copia is None or bytes_original is None:
        return None, []
    return con_formato_de(bytes_original, bytes_copia)


def solo_cambia_el_formato(copia, original):
    """True si devolver la copia, respetando el formato, dejaria el original igual."""
    datos = leer_con_formato(copia, original)[0]
    return datos is not None and hashlib.sha1(datos).hexdigest() == huella_fichero(original)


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


def abrir_bases(carpeta):
    """El fichero de textos base, para leer muchos con leer_base sin abrirlo cada vez, o
    None. Hay que cerrarlo."""
    try:
        return zipfile.ZipFile(os.path.join(carpeta, FICHERO_BASE))
    except (OSError, zipfile.BadZipFile):
        return None


def leer_base(carpeta, nombre, huella, abiertas=None):
    """Los bytes del texto base de un fichero, o None si no hay.

    Solo vale si coincide con la huella del registro: si la carpeta la ha
    tocado despues una version anterior a la 3.0, el registro avanza y la base
    no, y comparar con una base vieja enganaria."""
    bases = abiertas or abrir_bases(carpeta)
    if bases is None:
        return None
    try:
        datos = bases.read(nombre)
    except (OSError, KeyError, zipfile.BadZipFile, zlib.error, RuntimeError,
            NotImplementedError, EOFError):
        return None
    finally:
        if not abiertas:
            bases.close()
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


def firma_fichero(ruta):
    """(fecha, tamano), para saber si hay que volver a comparar."""
    try:
        datos = os.stat(ruta)
        return datos.st_mtime_ns, datos.st_size
    except (OSError, TypeError, ValueError):
        return None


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
