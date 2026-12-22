"""Comparar dos ficheros y alinear sus líneas lado a lado. Cálculo puro: corre en un hilo."""

import difflib
import os
import re

from extractj.registro import MAX_BYTES_TEXTO, decodificar_texto
from extractj.rutas import formatear_tamano
from extractj.textos import tx

# Todo esto es calculo puro, sin interfaz: corre en un hilo. El resultado es una
# lista de filas ya alineadas, una por renglon del panel:
#   (tipo, numero izq, texto izq, numero der, texto der, trozos izq, trozos der)
# tipo: 'igual', 'cambiada', 'borrada' (solo a la izquierda) o 'anadida' (solo a
# la derecha). Donde no hay linea, numero y texto son None. Los trozos son
# parejas (inicio, fin) de lo que cambia dentro de la linea.
_PATRON_LINEA = re.compile(r"([^\r\n]*)(\r\n|\r|\n|$)")
_PATRON_PIEZA = re.compile(r"\w+|\s+|[^\w\s]")
_NOMBRE_SALTO = {"\r\n": " [CRLF]", "\n": " [LF]", "\r": " [CR]", "": " [%s]" % tx("dif.sin_salto")}

# Por encima de esto se renuncia a afinar, para no tardar segundos.
MAX_LINEAS_SIN_ATAJOS = 4000         # SequenceMatcher sin autojunk
MAX_PAREJAS_AFINADAS = 600           # emparejar por parecido en un bloque
MAX_LARGO_AFINADO = 4000             # detalle por palabras dentro de una linea
LINEAS_CONTEXTO = 3                  # las que se ven a cada lado de un cambio, con lo demas plegado
TEXTO_SOLO_ESPACIOS = tx("dif.solo_espacios")
TEXTO_SOLO_CODIFICACION = tx("dif.solo_codificacion")
TEXTO_IDENTICOS = tx("dif.identicos")
TEXTO_BINARIO = tx("dif.binario")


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


def pliegues_de_filas(filas, contexto=LINEAS_CONTEXTO):
    """[(desde, hasta)] de las filas iguales que se pueden recoger en una sola linea: las
    que no estan a 'contexto' lineas de un cambio. Una suelta no se pliega: ocuparia lo
    mismo."""
    pliegues, desde = [], 0
    for bloque in [*bloques_de_filas(filas), len(filas)]:
        # Por delante de lo primero y por detras de lo ultimo no hay cambio que rodear
        inicio = desde + contexto if desde else 0
        fin = bloque - contexto if bloque < len(filas) else bloque
        if fin - inicio > 1:
            pliegues.append((inicio, fin))
        desde = bloque
        while desde < len(filas) and filas[desde][0] != "igual":
            desde += 1
    return pliegues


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
                    return {"mensaje": tx("dif.grande", tamano=formatear_tamano(octetos)),
                            "forzar": True}
        bytes_i, bytes_d = _leer_fuente(izquierda), _leer_fuente(derecha)
    except OSError as error:
        return {"mensaje": tx("dif.no_leido", error=error), "forzar": False}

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
