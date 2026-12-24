"""Configuración del usuario, en config.json junto al programa."""

import json
import os
import shutil
from datetime import datetime

from extractj.filtros import MODOS_FILTRO, filtros_vacios, normalizar_filtros
from extractj.grupos import (
    AQUI, DENTRO, clave_absoluta, clave_completa, clave_reciente, clave_rutas, copiar_entrada,
    donde_de, modo_destino, resumen_extensiones, resumen_originales, resumen_rutas, sitio_de,
)
from extractj.nombres import formatear_extensiones, normalizar_extension, parsear_extensiones
from extractj.registro import borrar_carpeta_guardada, escritura_atomica
from extractj.revision import PREFIJO_CONSTANTE
from extractj.rutas import FICHERO_CONFIG, almacen_por_defecto, directorio_programa, normalizar_ruta
from extractj.temas import TEMAS_APP, normalizar_semillas
from extractj.workspaces import normalizar_activos, normalizar_workspaces

VERSION_CONFIG = 10
MAX_HISTORIAL = 200
MAX_AVISOS_VISTOS = 5000     # cambios de la Constante de los que ya no se avisa
TOPE_RECIENTES = 10          # maximo que admite el contador de la interfaz
RECIENTES_POR_DEFECTO = 3
GUARDADOS_POR_DEFECTO = 3    # nunca mas que recientes
NOMBRE_CONSTANTE_DEFECTO = PREFIJO_CONSTANTE + "JAVA"
DIAS_DEVOLUCION_DEFECTO = 7
MAX_DEVOLUCIONES_DEFECTO = 10
TOPE_DIAS_DEVOLUCION = 365
TOPE_DEVOLUCIONES = 100

# Columnas por las que se puede ordenar cada tabla de revision.
COLUMNAS_ORDENABLES = {
    "devolver": ("fichero", "carpeta", "estado", "origen"),
    "actualizar": ("fichero", "carpeta", "estado", "via", "origen"),
}
VISTAS_DIFERENCIAS = ("linea", "lados")      # en linea o lado a lado


def normalizar_carpetas(bruto):
    """Lista de carpetas de Devolver o Actualizar: [{"ruta", "activa"}], sin
    repetidas. None si no hay lista (config anterior al formato 7)."""
    if not isinstance(bruto, list):
        return None
    limpias, vistas = [], set()
    for elemento in bruto:
        if not isinstance(elemento, dict) or not isinstance(elemento.get("ruta"), str):
            continue
        ruta = elemento["ruta"].strip()
        if ruta and normalizar_ruta(ruta) not in vistas:
            vistas.add(normalizar_ruta(ruta))
            limpias.append({"ruta": ruta, "activa": bool(elemento.get("activa", True))})
    return limpias


def normalizar_ignorados(bruto):
    """Ficheros ignorados: [{"en", "nombre", "ruta", "fecha"}]. Hasta el formato 8 no
    llevan "en": son todos de Devolver."""
    limpios = []
    for elemento in bruto if isinstance(bruto, list) else []:
        if isinstance(elemento, dict) and isinstance(elemento.get("nombre"), str) \
                and elemento["nombre"].strip():
            en = elemento.get("en")
            limpios.append({"en": en if en in COLUMNAS_ORDENABLES else "devolver",
                            "nombre": elemento["nombre"].strip(),
                            "ruta": str(elemento.get("ruta") or ""),
                            "fecha": str(elemento.get("fecha") or "")})
    return limpios


def interfaz_por_defecto():
    return {
        "orden": {clave: {"columna": "estado", "inverso": False}
                  for clave in COLUMNAS_ORDENABLES},
        "diferencias_abierto": True,
        "ignorar_espacios": True,
        "diferencias_vista": "linea",
        "reparto": {},           # {pantalla: fraccion del alto para la lista, encima}
        "reparto_ancho": {},     # {pantalla: fraccion del ancho para la lista, al lado}
        "ventana": None,         # [x, y, ancho, alto] en píxeles físicos
        "maximizada": False,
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

    for clave in ("diferencias_abierto", "ignorar_espacios", "maximizada"):
        if isinstance(bruto.get(clave), bool):
            limpio[clave] = bruto[clave]

    if bruto.get("diferencias_vista") in VISTAS_DIFERENCIAS:
        limpio["diferencias_vista"] = bruto["diferencias_vista"]

    for cual in ("reparto", "reparto_ancho"):
        reparto = bruto.get(cual)
        for clave in COLUMNAS_ORDENABLES if isinstance(reparto, dict) else ():
            valor = reparto.get(clave)
            if isinstance(valor, (int, float)) and 0.1 <= valor <= 0.9:
                limpio[cual][clave] = round(float(valor), 3)

    ventana = bruto.get("ventana")
    if (isinstance(ventana, list) and len(ventana) == 4
            and all(type(v) is int and abs(v) <= 100000 for v in ventana)
            and min(ventana[2:]) >= 100):
        limpio["ventana"] = list(ventana)
    return limpio


class Configuracion:
    """Lectura y escritura del config.json situado junto al programa.

    Formato 6: favoritos y recientes son GRUPOS; cada ruta lleva filtros y
    si baja o no a subcarpetas, y cada grupo, el nombre de la carpeta de
    extraccion ("" = automatico).
        favorito = {"nombre": str, "nombre_carpeta": str,
                    "rutas": [{"ruta": str, "extensiones": [], "filtros": {},
                               "subcarpetas": bool}]}
        reciente = {"rutas": [...], "nombre_carpeta": str}
    Ademas, "tema_propio" son las semillas de Mi tema (los colores se calculan) e
    "interfaz" guarda el orden de las tablas, el panel de diferencias y el sitio
    de la ventana. Hasta el 5 guardaba un tamano por pantalla, que ya no se usa.
    Los formatos 1 a 5 se migran al cargar (sin 'subcarpetas' = True y sin
    'nombre_carpeta' = "", que es como funcionaba antes).

    Formato 7: "carpetas_devolver" y "carpetas_actualizar" son las listas de
    carpetas de esas pantallas, cada una con su casilla ({"ruta", "activa"}), e
    "ignorados", los ficheros que no se quieren ver mas en Problemas al devolver.
    El 6 no las trae: Devolver empieza vacia, Actualizar con la Constante
    (None hasta que se entra) e ignorados, vacia.

    Desde la 4.2, un favorito o reciente que extrae con «Usar esta carpeta» lleva
    "modo_destino": "aqui" y la ruta en "destino". Sin "modo_destino", es «Crear carpeta
    dentro», como todos los de antes. En la raiz, "modo_destino" y "destino_aqui" son los
    de la ultima vez; "destino" sigue siendo el ultimo de «Crear carpeta dentro», del que
    cuelga la Constante.

    Formato 8: "workspaces" y "workspaces_activos" (ver workspaces.py), y en cada ruta de
    un grupo que este en uno, "proyecto" y "relativa". La "ruta" se conserva como ultima
    conocida: con ella abre el config una version anterior. El 7 no los trae: se ponen al
    detectar los workspaces, y dos favoritos que resulten ser el mismo se quedan los dos.

    Formato 9: cada uno de los "ignorados" dice en que pantalla ("en": "devolver" o
    "actualizar"). Los de antes son de Devolver. Y "constante_vistos" recuerda los cambios
    de los originales de la Constante cuyo aviso se ha cerrado.

    Formato 10: en "interfaz", "diferencias_vista" y "reparto_ancho", lo que ocupa la lista
    con las diferencias al lado. "reparto" sigue siendo del alto, para cuando van debajo. El 9
    no los trae: en linea y con el reparto de serie. Y en el historial, "creados" en cada
    devolucion que cree alguno.
    """

    def __init__(self):
        self.ruta = os.path.join(directorio_programa(), FICHERO_CONFIG)
        self.extension = ""
        self.destino = directorio_programa()
        self.modo_destino = DENTRO
        self.destino_aqui = ""
        self.abrir_al_terminar = True
        self.max_recientes = RECIENTES_POR_DEFECTO
        self.max_guardados = GUARDADOS_POR_DEFECTO
        self.carpeta_guardados = ""          # vacio = junto al programa
        self.sustituir_al_cargar = False     # False = anadir por encima
        self.respetar_formato = True         # al devolver, el del original
        self.filtro_modo = "contiene"
        self.tema = "sistema"
        self.tema_propio = normalizar_semillas(None)
        self.raices_busqueda = []            # vacio = Actualizar no funciona
        self.constante_base = ""             # vacio = carpeta de destino
        self.constante_nombre = NOMBRE_CONSTANTE_DEFECTO
        self.devoluciones_dias = DIAS_DEVOLUCION_DEFECTO
        self.devoluciones_max = MAX_DEVOLUCIONES_DEFECTO
        self.interfaz = interfaz_por_defecto()
        self.carpetas_devolver = []
        self.carpetas_actualizar = None      # None = aun no se ha entrado: la Constante
        self.ignorados = []
        self.constante_vistos = []
        self.workspaces = []
        self.workspaces_activos = {}
        self.favoritos = []
        self.recientes = []
        self.historial = []
        self.cargar()

    # -- persistencia -------------------------------------------------------

    def cargar(self):
        try:
            with open(self.ruta, "r", encoding="utf-8") as fichero:
                datos = json.load(fichero)
        except OSError:
            return
        except ValueError:
            datos = None
        if not isinstance(datos, dict):
            self._apartar_estropeado()
            return

        self.extension = normalizar_extension(datos.get("extension", ""))
        self.destino = datos.get("destino", self.destino) or self.destino
        aqui = datos.get("destino_aqui")
        self.destino_aqui = aqui if isinstance(aqui, str) else ""
        self.modo_destino = modo_destino(datos) if self.destino_aqui else DENTRO
        self.abrir_al_terminar = bool(datos.get("abrir_al_terminar", True))
        self.sustituir_al_cargar = bool(datos.get("sustituir_al_cargar", False))
        self.respetar_formato = bool(datos.get("respetar_formato", True))

        modo = datos.get("filtro_modo", "contiene")
        if modo in MODOS_FILTRO:
            self.filtro_modo = modo

        tema = datos.get("tema", "sistema")
        if tema in TEMAS_APP:
            self.tema = tema
        self.tema_propio = normalizar_semillas(datos.get("tema_propio"))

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
        self.carpetas_devolver = normalizar_carpetas(datos.get("carpetas_devolver")) or []
        self.carpetas_actualizar = normalizar_carpetas(datos.get("carpetas_actualizar"))
        self.ignorados = normalizar_ignorados(datos.get("ignorados"))
        vistos = datos.get("constante_vistos")
        self.constante_vistos = [v for v in vistos if isinstance(v, str)][:MAX_AVISOS_VISTOS] \
            if isinstance(vistos, list) else []
        self.workspaces = normalizar_workspaces(datos.get("workspaces"))
        self.workspaces_activos = normalizar_activos(datos.get("workspaces_activos"))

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

    def _apartar_estropeado(self):
        """Un config ilegible se sustituye al guardar: antes, se deja una copia."""
        try:
            shutil.copy2(self.ruta, os.path.splitext(self.ruta)[0] + ".estropeado.json")
        except OSError:
            pass

    def guardar(self):
        """Devuelve '' o por que no se ha podido guardar."""
        datos = {
            "version": VERSION_CONFIG,
            "extension": self.extension,
            "destino": self.destino,
            "modo_destino": self.modo_destino,
            "destino_aqui": self.destino_aqui,
            "abrir_al_terminar": self.abrir_al_terminar,
            "sustituir_al_cargar": self.sustituir_al_cargar,
            "respetar_formato": self.respetar_formato,
            "max_recientes": self.max_recientes,
            "max_guardados": self.max_guardados,
            "carpeta_guardados": self.carpeta_guardados,
            "filtro_modo": self.filtro_modo,
            "tema": self.tema,
            "tema_propio": self.tema_propio,
            "raices_busqueda": self.raices_busqueda,
            "constante_base": self.constante_base,
            "constante_nombre": self.constante_nombre,
            "devoluciones_dias": self.devoluciones_dias,
            "devoluciones_max": self.devoluciones_max,
            "interfaz": self.interfaz,
            "carpetas_devolver": self.carpetas_devolver,
            "carpetas_actualizar": self.carpetas_actualizar,
            "ignorados": self.ignorados,
            "constante_vistos": self.constante_vistos,
            "workspaces": self.workspaces,
            "workspaces_activos": self.workspaces_activos,
            "favoritos": self.favoritos,
            "recientes": self.recientes,
            "historial": self.historial,
        }
        try:
            with escritura_atomica(self.ruta) as fichero:
                fichero.write(json.dumps(datos, indent=2, ensure_ascii=False).encode("utf-8"))
        except OSError as error:
            return str(error)
        return ""

    # -- migracion de formatos ---------------------------------------------

    @staticmethod
    def _migrar_grupos(bruto, extension_defecto, con_nombre):
        """Acepta todos los formatos historicos y los deja como grupos.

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
                                  "subcarpetas": bool(entrada.get("subcarpetas", True)),
                                  **sitio_de(entrada)})
                if not rutas:
                    continue
                carpeta = elemento.get("nombre_carpeta")
                grupo = {"rutas": rutas,
                         "nombre_carpeta": carpeta if isinstance(carpeta, str) else ""}
                destino = elemento.get("destino")
                destino = destino if isinstance(destino, str) else ""
                if destino and modo_destino(elemento) == AQUI:
                    grupo.update(nombre_carpeta="", modo_destino=AQUI, destino=destino)
                if con_nombre:
                    grupo["nombre"] = elemento.get("nombre") or resumen_rutas(rutas)
                else:
                    if elemento.get("tipo") == "actualizacion":
                        grupo["tipo"] = "actualizacion"
                    if destino:
                        grupo["destino"] = destino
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
        conservando el nombre y los filtros del primero. Se miran las rutas completas:
        la misma carpeta en dos workspaces son dos favoritos, y no se pierde ninguno."""
        fusionados = []
        indice = {}
        for grupo in self.favoritos:
            clave = clave_absoluta(grupo["rutas"])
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
    # La identidad de un favorito es el CONJUNTO DE RUTAS, y la misma carpeta en
    # otro workspace es la misma. Guardar un grupo cuyas rutas ya existen
    # sobrescribe el viejo por completo: extensiones y filtros pasan a ser los
    # nuevos, no se acumulan. Una ruta de mas o de menos ya es otro favorito
    # distinto. Un config anterior al 8 puede traer el mismo de dos workspaces:
    # entonces, el que se haya cargado ('cargado') o, si no, el que tenga las mismas rutas
    # completas.

    @staticmethod
    def _el_mas_parecido(iguales, rutas, cargado=None):
        if any(g is cargado for g in iguales):
            return cargado
        clave = clave_absoluta(rutas)
        return next((g for g in iguales if clave_absoluta(g["rutas"]) == clave),
                    iguales[0] if iguales else None)

    def favoritos_iguales(self, rutas):
        clave = clave_rutas(rutas)
        return [g for g in self.favoritos if clave_rutas(g["rutas"]) == clave]

    def buscar_favorito(self, rutas, cargado=None):
        return self._el_mas_parecido(self.favoritos_iguales(rutas), rutas, cargado)

    def favorito_exacto(self, grupo, cargado=None):
        """El favorito en el que coinciden rutas, extensiones, filtros y donde se
        extrae, o None."""
        clave = clave_completa(grupo)
        if not clave:
            return None
        return self._el_mas_parecido(
            [g for g in self.favoritos if clave_completa(g) == clave], grupo["rutas"], cargado)

    def guardar_favorito(self, grupo, nombre, cargado=None):
        """Alta o sobrescritura. Devuelve el grupo guardado."""
        viejo = self.buscar_favorito(grupo["rutas"], cargado)
        nuevo = {"nombre": nombre, **donde_de(grupo),
                 "rutas": [copiar_entrada(r) for r in grupo["rutas"]]}
        if viejo and any(g is not viejo and clave_absoluta(g["rutas"]) == clave_absoluta(
                nuevo["rutas"]) for g in self.favoritos):
            # Hay otro igual en el workspace activo: con sus mismas rutas completas, al
            # volver a abrir se fusionarian y se perderia uno. Se queda con las que tenia.
            suyas = {clave_rutas([r]): r["ruta"] for r in viejo["rutas"]}
            for entrada in nuevo["rutas"]:
                entrada["ruta"] = suyas[clave_rutas([entrada])]
        if viejo is None:
            self.favoritos.append(nuevo)
        else:                                # el viejo desaparece entero
            self.favoritos = [nuevo if g is viejo else g for g in self.favoritos]
        return nuevo

    def quitar_favorito(self, favorito):
        """Solo ese, por identidad."""
        self.favoritos = [g for g in self.favoritos if g is not favorito]

    def anotar_grupos(self, anotar):
        """Pone al dia el proyecto y la relativa de cada ruta, con Workspaces.anotar. True
        si cambia algo. La carpeta de una actualizacion es de copias, no de origen."""
        cambia = False
        for grupo in self.favoritos + self.recientes:
            if grupo.get("tipo") != "actualizacion":
                anotadas = anotar(grupo["rutas"])
                cambia = cambia or anotadas != grupo["rutas"]
                grupo["rutas"] = anotadas
        return cambia

    # -- recientes ----------------------------------------------------------

    def anadir_reciente(self, rutas, tipo="extraccion", carpeta="", destino="", modo=DENTRO):
        """Una fila por CONJUNTO DE CARPETAS, aunque cambien las extensiones o
        los filtros. Repetir una extraccion sube su fila arriba con lo ultimo
        que se uso; no crea otra.

        Si la fila vieja tenia ficheros guardados, se los queda la nueva hasta
        que esta extraccion guarde los suyos. Asi, si falla o no copia nada, no
        se pierde la copia anterior de esas mismas carpetas.

        'carpeta' es el nombre escrito (con {EXT} si lo lleva) y 'destino', la
        ruta real donde se extrajo. 'modo', si fue con «Usar esta carpeta».
        """
        nuevo = {"rutas": [copiar_entrada(r) for r in rutas], "nombre_carpeta": carpeta}
        if destino:
            nuevo["destino"] = destino
            if modo == AQUI:
                nuevo.update(nombre_carpeta="", modo_destino=AQUI)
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
        clave = (tipo, clave_absoluta(rutas))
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

    def ver_constante(self, cambios):
        """Se ha cerrado el aviso de esos cambios. Los demas que hubiera se conservan: son
        los de otro workspace."""
        nuevos = set(cambios)
        self.constante_vistos = [*cambios, *(
            v for v in self.constante_vistos if v not in nuevos)][:MAX_AVISOS_VISTOS]

    # -- ignorados al devolver y al actualizar ----------------------------------

    def ignorar(self, en, entradas):
        """Anade {"nombre", "ruta"} a los de la pantalla 'en', sin repetir. Devuelve
        cuantas."""
        def clave(e):
            return e["nombre"].lower(), normalizar_ruta(e["ruta"]) if e["ruta"] else ""
        nuevas = 0
        fecha = datetime.now().strftime("%d/%m/%Y")
        ya = {clave(e) for e in self.ignorados if e["en"] == en}
        for entrada in entradas:
            if clave(entrada) in ya:
                continue
            ya.add(clave(entrada))
            self.ignorados.append({"en": en, "nombre": entrada["nombre"],
                                   "ruta": entrada["ruta"], "fecha": fecha})
            nuevas += 1
        return nuevas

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

    def anadir_historial_devolucion(self, carpetas, ficheros, copia, creados=0):
        """ficheros = [(original, nombre en la copia)]. 'copia' es la carpeta
        con los originales sobrescritos: la que usa Deshacer. 'creados', cuantos no
        estaban en el origen."""
        ahora = datetime.now()
        originales = [o for o, _ in ficheros]
        entrada = {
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
        }
        if creados:
            entrada["creados"] = creados
        self.historial.insert(0, entrada)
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
