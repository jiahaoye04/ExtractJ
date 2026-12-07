"""
Todos los textos que ve el usuario, por clave.

`tx("extraer.destino")` devuelve el texto; con datos, rellena sus {huecos}. Los
que cambian con un número van de dos en dos (`.uno` y `.varios`) y se piden con
`plural("ficheros", 3)`. La página recibe el mismo diccionario.

Los valores que se guardan en la configuración o en los registros ("contiene",
"devolucion"…) son identificadores: no se traducen. Aquí está su etiqueta.
"""

ES = {
    # ---------------------------------------------------------------- comunes
    "app.titulo": "{nombre} {version}",
    "app.version": "v{version}",
    "comun.aceptar": "Aceptar",
    "comun.cancelar": "Cancelar",
    "comun.cerrar": "Cerrar",
    "comun.continuar": "Continuar",
    "comun.examinar": "Examinar…",
    "comun.quitar": "Quitar",
    "comun.volver": "Volver",
    "comun.volver_ayuda": "Volver (Esc o Alt+←)",
    "comun.abrir_carpeta": "Abrir la carpeta",
    "comun.y_mas": "… y {n} más",
    "comun.y": " y ",
    "comun.sin_ruta": "(sin ruta)",
    "comun.error_inesperado": "Algo ha fallado",
    "comun.error_inesperado_texto": "ExtractJ no ha podido terminar lo que estaba haciendo:\n\n{error}",
    "comun.error_guardar": "No se ha podido guardar la configuración:\n\n{error}",
    "comun.no_se_puede": "No se ha podido",
    "comun.no_se_puede_abrir": "No se ha podido abrir:\n\n{ruta}",
    "comun.ya_no_esta": "Ya no está en el disco:\n\n{ruta}",
    "comun.no_copiado": "No se ha podido copiar la ruta: otro programa está usando el portapapeles.",
    "ficheros.uno": "1 fichero",
    "ficheros.varios": "{n} ficheros",
    "carpetas.uno": "1 carpeta",
    "carpetas.varios": "{n} carpetas",

    # --------------------------------------------------------------- arranque
    "arranque.falta_pywebview": (
        "Falta la librería pywebview.\n\n"
        "Instálala desde una consola con:\npython -m pip install pywebview"
    ),
    "arranque.falta_webview2": (
        "ExtractJ necesita Microsoft Edge WebView2, que viene con Windows 11, y no lo "
        "encuentra.\n\nInstálalo desde:\nhttps://developer.microsoft.com/microsoft-edge/webview2/"
    ),
    "arranque.fallo": "ExtractJ no ha podido abrirse:\n\n{error}",

    # ------------------------------------------------------------------- menú
    "seccion.extraer": "Extraer",
    "seccion.devolver": "Devolver al origen",
    "seccion.actualizar": "Actualizar carpeta",
    "seccion.historial": "Historial",
    "seccion.ajustes": "Ajustes",
    "seccion_ayuda.extraer": "Copiar ficheros de varias carpetas a una sola",
    "seccion_ayuda.devolver": "Llevar a los originales lo cambiado en las copias (Ctrl+D)",
    "seccion_ayuda.actualizar": "Poner al día una carpeta con sus originales (Ctrl+U)",
    "seccion_ayuda.historial": "Todo lo que se ha hecho, con Deshacer (Ctrl+H)",
    "seccion_ayuda.ajustes": "Apariencia, copias guardadas y búsqueda de originales",

    # ---------------------------------------------------- nombres y extensiones
    "nombre.prohibidos": "El nombre de carpeta no puede llevar  {caracteres}",
    "nombre.no_validos": "El nombre de carpeta lleva caracteres no válidos",
    "nombre.no_es": "«{nombre}» no es un nombre de carpeta",
    "nombre.acaba": "El nombre de carpeta no puede acabar en espacio ni en punto",
    "nombre.reservado": "«{nombre}» es un nombre reservado de Windows",
    "nombre.largo": "El nombre de carpeta es demasiado largo",
    "nombre.todos": "todos los tipos",

    # ---------------------------------------------------------------- filtros
    "filtro_modo.contiene": "Contiene",
    "filtro_modo.empieza": "Empieza por",
    "filtro_modo.termina": "Termina por",
    "azar.todos": "Todos los ficheros",
    "azar.numero": "Número fijo al azar",
    "azar.porcentaje": "Porcentaje al azar",
    "azar_unidad.todos": "",
    "azar_unidad.numero": "ficheros",
    "azar_unidad.porcentaje": "%",
    "filtros.titulo": "Filtros de esta carpeta",
    "filtros.sin_carpeta": "(sin carpeta todavía)",
    "filtros.tamano": "Tamaño",
    "filtros.minimo": "Mínimo",
    "filtros.maximo": "Máximo",
    "filtros.kb": "KB",
    "filtros.contiene": "El nombre contiene",
    "filtros.muestra": "Muestra aleatoria",
    "filtros.cantidad": "Cantidad",
    "filtros.pista": (
        "Se aplican después de la extensión y del filtro global de nombre. La muestra "
        "aleatoria va la última, sobre lo que quede."
    ),
    "filtros.quitar": "Quitar filtros",
    "filtros.error_tamano": "El tamaño tiene que ser un número, por ejemplo 500 o 1,5.",
    "filtros.error_negativo": "El tamaño no puede ser negativo.",
    "filtros.error_orden": "El tamaño mínimo no puede ser mayor que el máximo.",
    "filtros.error_entero": "La cantidad de la muestra tiene que ser un número entero.",
    "filtros.error_uno": "Hay que sacar al menos 1 fichero.",
    "filtros.error_porcentaje": "El porcentaje tiene que estar entre 1 y 100.",
    "filtros.entre_kb": "{min}–{max} KB",
    "filtros.desde_kb": "≥ {min} KB",
    "filtros.hasta_kb": "≤ {max} KB",
    "filtros.con_texto": "nombre con «{texto}»",
    "filtros.al_azar": "{n} al azar",
    "filtros.por_ciento": "{n} % al azar",

    # ----------------------------------------------------------------- grupos
    "grupo.sin_rutas": "(sin rutas)",
    "grupo.con_filtros": "con filtros",
    "grupo.sin_subcarpetas": "sin subcarpetas",
    "grupo.solo_nivel": "solo este nivel",
    "grupo.en": "en {carpeta}",
    "grupo.carpeta": "Carpeta de extracción: {carpeta}",

    # ---------------------------------------------------------------- extraer
    "extraer.extension": "Extensión global",
    "extraer.extension_pista": "Al modificarla se escribe en todas las líneas",
    "extraer.filtro": "Filtro global de nombre",
    "extraer.filtro_pista": "Contra el nombre sin extensión, sin distinguir mayúsculas",
    "extraer.texto": "Texto",
    "extraer.filtro_texto": "Texto que debe llevar el nombre",
    "extraer.excluir": "Excluir",
    "extraer.excluir_pista": "Los ficheros con este texto en el nombre no se copian",
    "extraer.origenes": "Carpetas de origen",
    "extraer.anadir": "Añadir carpeta",
    "extraer.limpiar": "Limpiar",
    "extraer.limpiar_ayuda": "Vaciar las líneas y el nombre de carpeta",
    "extraer.favorito_guardar": "Guardar favorito",
    "extraer.favorito_puesto": "En favoritos",
    "extraer.favorito_ayuda": "Guardar estas carpetas, con sus extensiones y filtros, para otra vez",
    "extraer.favorito_puesto_ayuda": "Quitar de favoritos",
    "extraer.ruta": "Carpeta de origen",
    "extraer.extensiones": "Extensiones",
    "extraer.extensiones_vacio": "Todas",
    "extraer.filtros": "Filtros…",
    "extraer.elegir": "Elegir la carpeta",
    "extraer.quitar_linea": "Quitar esta línea",
    "extraer.subcarpetas": "Incluir subcarpetas",
    "extraer.origenes_pista": "Extensiones separadas por espacios: .java .jsp .css · Vacío = todos los tipos",
    "extraer.todos_los_tipos": "Todos los tipos",
    "extraer.con_filtros": "Filtros: {filtros}",
    "extraer.sin_filtros": "Sin filtros",
    "extraer.favoritos": "Favoritos",
    "extraer.favoritos_buscar": "Buscar un favorito",
    "extraer.favoritos_de": "{n} de {total}",
    "extraer.sustituir": "Sustituir al cargar",
    "extraer.sustituir_ayuda": (
        "Encendido, cargar un favorito o un reciente cambia todas las líneas.\n"
        "Apagado, se añade a lo que haya."
    ),
    "extraer.favoritos_vacio": "Todavía no hay favoritos.",
    "extraer.favoritos_vacio_pista": (
        "Rellena las carpetas de origen y pulsa Guardar favorito para tenerlas a mano."
    ),
    "extraer.favoritos_nada": "Ningún favorito coincide con la búsqueda.",
    "extraer.renombrar": "Renombrar",
    "extraer.recientes": "Recientes",
    "extraer.recientes_vacio": "Todavía no hay extracciones recientes.",
    "extraer.recientes_vacio_pista": "Las últimas aparecerán aquí para repetirlas con un clic.",
    "extraer.recientes_ajustes": "Ajustes de recientes y copias",
    "extraer.ver_ficheros": "Ver ficheros ({n})",
    "extraer.ver_viejas": "Versiones viejas ({n})",
    "extraer.guardado": "guardado {fecha}",
    "extraer.actualizacion_de": "Actualización de {carpeta}",
    "extraer.actualizacion_ayuda": "Volver a actualizar:\n{carpeta}",
    "extraer.marca.uno": "1 fichero cambiado sin devolver en {carpeta}",
    "extraer.marca.varios": "{n} ficheros cambiados sin devolver en {carpeta}",
    "extraer.destino": "Destino",
    "extraer.nombre": "Nombre de carpeta",
    "extraer.nombre_ayuda": (
        "Nombre de la carpeta que se crea dentro de Destino.\n"
        "Vacío = automático. {EXT} se cambia por JAVA, MIXTO, TODO…\n"
        "Ejemplo: Constante{EXT} → ConstanteJAVA"
    ),
    "extraer.automatico": "automático",
    "extraer.automatico_es": "{nombre} (automático)",
    "extraer.se_creara": "Se creará:",
    "extraer.encima": "Ya existe: se copiará encima, sin borrar nada:",
    "extraer.se_vaciara": "Ya existe y se vaciará antes de copiar:",
    "extraer.abrir": "Abrir la carpeta al terminar",
    "extraer.boton": "Extraer ficheros",
    "extraer.boton_ayuda": "Copiar los ficheros al destino (Ctrl+Enter)",
    "extraer.parar": "Cancelar extracción",
    "extraer.parar_ayuda": "Parar sin dejar ficheros a medias",
    "extraer.listo": "Listo.",
    "extraer.revisa": "Revisa los datos.",
    "extraer.buscando": "Buscando ficheros…",
    "extraer.comparando": "Comparando con lo que ya hay…",
    "extraer.revisando": "Revisando la carpeta de destino…",
    "extraer.copiando": "Copiando: {nombre}",
    "extraer.guardando_sustituidos": "Guardando lo que se va a sustituir…",
    "extraer.guardando_registro": "Guardando el registro…",
    "extraer.guardando_copia": "Guardando copia de la extracción…",
    "extraer.cancelando": "Cancelando…",
    "extraer.cancelado": "Cancelado.",
    "extraer.error": "Error.",
    "extraer.hecho.uno": "Hecho. 1 fichero copiado.",
    "extraer.hecho.varios": "Hecho. {n} ficheros copiados.",
    "extraer.no_abierta": "No se ha podido abrir la carpeta.",
    "extraer.progreso": "Progreso de la extracción",

    "extraer.no_se_puede": "No se puede extraer",
    "extraer.error_global": (
        "La extensión global tiene un formato no válido: {piezas}\n\n"
        "Escribe extensiones conocidas, por ejemplo: .java .jsp"
    ),
    "extraer.error_sin_carpeta": "La línea {n} tiene extensiones pero no carpeta.",
    "extraer.error_no_existe": "La carpeta de la línea {n} no existe:\n\n{ruta}",
    "extraer.error_extension": (
        "Formato de extensión no válido en la línea {n}: {piezas}\n\n"
        "Sepáralas por espacios y usa extensiones conocidas, por ejemplo: .java .jsp .css"
    ),
    "extraer.error_sin_lineas": "Indica al menos una carpeta de origen.",
    "extraer.error_destino": "La carpeta de destino no existe:\n\n{ruta}",
    "extraer.error_destino_fichero": "Ya hay un fichero con el nombre de la carpeta de destino:\n\n{ruta}",
    "extraer.error_destino_dentro": (
        "La carpeta de destino es una de las de origen, o está dentro de ella:\n\n{ruta}\n\n"
        "Elige otra ubicación para evitar copiar sobre lo copiado."
    ),
    "extraer.error_origen_dentro": (
        "Una de las carpetas de origen está dentro de la de destino:\n\n{ruta}\n\n"
        "Elige otra ubicación u otro nombre de carpeta."
    ),
    "extraer.error_contiene_almacen": (
        "La carpeta de destino contiene las copias guardadas de ExtractJ:\n\n{ruta}\n\n"
        "Elige otra ubicación u otro nombre de carpeta."
    ),
    "extraer.error_almacen_dentro": (
        "La carpeta donde se guardan las copias está dentro de una de origen:\n\n{ruta}\n\n"
        "Cámbiala en Ajustes → Copias guardadas."
    ),
    "extraer.nada": "No se ha encontrado ningún fichero",
    "extraer.nada_en": "No hay ninguno que cumpla lo pedido en:\n{carpetas}",
    "extraer.nada_filtros": "Quizá algún filtro es demasiado estricto.",
    "extraer.error_leer_destino": "No se ha podido leer la carpeta de destino:\n\n{error}",
    "extraer.error_preparar": "No se ha podido preparar la carpeta de destino:\n\n{error}",

    "extraer.sin_devolver": "Hay cambios sin devolver",
    "extraer.encima_cambios": (
        "La carpeta de destino ya existía, así que no se borra nada:\n{destino}\n\n"
        "Pero tiene {cambiados}. Si alguno "
        "coincide con lo que vas a extraer, se te preguntará qué hacer con él."
    ),
    "extraer.vaciar": "¿Vaciar la carpeta de destino?",
    "extraer.vaciar_texto": (
        "La carpeta ya existe y se va a borrar por completo antes de copiar:\n\n{destino}"
    ),
    "extraer.vaciar_boton": "Vaciar y extraer",
    "extraer.vaciar_cambios": (
        "La carpeta de destino se va a borrar por completo antes de copiar:\n{destino}\n\n"
        "Y tiene {piezas}.\n\nSi extraes ahora, se pierden."
    ),
    "extraer.pieza_cambiados.uno": "1 fichero modificado que todavía no se ha devuelto al origen",
    "extraer.pieza_cambiados.varios": "{n} ficheros modificados que todavía no se han devuelto al origen",
    "extraer.pieza_nuevos.uno": "1 fichero que no viene de la extracción (nuevo o renombrado)",
    "extraer.pieza_nuevos.varios": "{n} ficheros que no vienen de la extracción (nuevos o renombrados)",
    "extraer.devolver_primero": "Devolver primero…",
    "extraer.extraer_igualmente": "Extraer igualmente",

    "colision.titulo": "Ya hay un fichero con ese nombre",
    "colision.texto": "En la carpeta de destino ya hay un {nombre}, y es distinto del que vas a extraer.",
    "colision.existente": "El que ya está",
    "colision.nuevo": "El que se va a extraer",
    "colision.fecha": "Fecha",
    "colision.tamano": "Tamaño",
    "colision.ruta": "Está en",
    "colision.fecha_desconocida": "fecha desconocida",
    "colision.tamano_desconocido": "tamaño desconocido",
    "colision.mas_reciente": "más reciente",
    "colision.sustituir": "Sustituir",
    "colision.mantener": "Mantener el existente",
    "colision.cancelar": "Cancelar extracción",
    "colision.resto.uno": "Hacer lo mismo con el que queda",
    "colision.resto.varios": "Aplicar a los {n} restantes",
    "colision.cuenta": "{n} de {total}",
    "colision.pista": "Lo que se sustituye se guarda antes, y se puede ver desde el historial.",

    "extraer.cancelada": "Extracción cancelada",
    "extraer.cancelada_estado": "Extracción cancelada ({n} de {total}).",
    "extraer.cancelada_texto": (
        "Se habían copiado {n} de {total} ficheros.\n\n{detalle}\n\n"
        "No se ha añadido a Recientes ni al historial."
    ),
    "extraer.cancelada_borrada": (
        "Se ha borrado la carpeta de destino para no dejar nada a medias:\n{destino}"
    ),
    "extraer.cancelada_como_estaba": (
        "La carpeta de destino ya existía y se ha dejado como estaba:\n{destino}"
    ),
    "extraer.cancelada_mal": (
        "La carpeta ya existía y no se ha podido dejar como estaba. Revisa estos ficheros "
        "de {destino}:\n{ficheros}"
    ),
    "extraer.sustituido_en": "Lo sustituido está en:\n{carpeta}",
    "extraer.fallo": "La extracción ha fallado",
    "extraer.sin_restaurar": (
        "{error}\n\nAdemás, no se ha podido dejar como estaba: {ficheros}.\nLa versión anterior "
        "de lo sustituido está en:\n{carpeta}"
    ),
    "extraer.nada_sustituido": "(no se había sustituido nada)",

    "resumen.titulo.uno": "1 fichero copiado",
    "resumen.titulo.varios": "{n} ficheros copiados",
    "resumen.desde": "Tipos: {tipos}. Desde {carpetas}.\n\nDestino:\n{destino}",
    "resumen.encima": "La carpeta ya existía y no se ha borrado nada:",
    "resumen.nuevos.uno": "1 nuevo",
    "resumen.nuevos.varios": "{n} nuevos",
    "resumen.sustituidos.uno": "1 sustituido",
    "resumen.sustituidos.varios": "{n} sustituidos",
    "resumen.identicos.uno": "1 que ya era igual",
    "resumen.identicos.varios": "{n} que ya eran iguales",
    "resumen.mantenidos.uno": "1 que se ha mantenido como estaba",
    "resumen.mantenidos.varios": "{n} que se han mantenido como estaban",
    "resumen.sustituidas_en": "Versiones sustituidas guardadas en:\n{carpeta}",
    "resumen.muestra": "Muestra aleatoria:",
    "resumen.muestra_linea": "{ruta}: {n} de {total}",
    "resumen.copia": "Copia guardada en:\n{carpeta}",
    "resumen.error_copia": "La extracción es correcta, pero no se ha podido guardar la copia:\n{error}",
    "resumen.fallidos.uno": "No se ha podido copiar 1 fichero:\n{ficheros}",
    "resumen.fallidos.varios": "No se han podido copiar {n} ficheros:\n{ficheros}",
    "resumen.error_registro": (
        "No se ha podido guardar el registro de orígenes, así que Devolver al origen no "
        "sabrá si un original ha cambiado:\n{error}"
    ),

    "favorito.titulo": "Guardar favorito",
    "favorito.nombre": "Nombre para este favorito",
    "favorito.sustituir": "Ya hay un favorito con esas mismas carpetas. Se va a sustituir por el actual.",
    "favorito.renombrar": "Renombrar favorito",
    "favorito.renombrar_texto": "Nuevo nombre para este favorito",
    "favorito.guardar": "Guardar",
    "favorito.sin_carpetas": "Escribe o elige primero alguna carpeta de origen.",
    "favorito.no_existe": "Esta carpeta no existe:\n\n{ruta}",
    "favorito.no_guardado": "No se puede guardar el favorito",

    "guardado.no_esta": "La copia ya no está",
    "guardado.no_esta_texto": "La copia guardada de esta extracción ya no está en el disco:\n\n{carpeta}",

    "salir.titulo": "Hay una extracción en marcha",
    "salir.texto": "Si sales ahora, se cancela y no queda nada a medias.",
    "salir.boton": "Cancelarla y salir",
    "salir.seguir": "Seguir extrayendo",

    # ---------------------------------------------------------------- ajustes
    "ajustes.apariencia": "Apariencia",
    "ajustes.tema": "Tema",
    "ajustes.crear_tema": "Crear mi tema",
    "ajustes.crear_tema_pista": "Elige un color y el resto se calcula para que todo se lea bien.",
    "ajustes.desde_color": "Desde un color",
    "ajustes.desde_windows": "Desde Windows",
    "ajustes.desde_windows_ayuda": "Con el color de acento de Windows",
    "ajustes.sin_acento": "No se ha podido leer el color de acento de Windows.",
    "ajustes.sorprendeme": "Sorpréndeme",
    "ajustes.general": "General",
    "ajustes.recientes": "Recientes y copias guardadas",
    "ajustes.max_recientes": "Extracciones recientes",
    "ajustes.max_recientes_pista": "Cuántas se recuerdan en la pantalla de Extraer.",
    "ajustes.max_guardados": "Guardar los ficheros de las últimas",
    "ajustes.max_guardados_pista": (
        "De cuántas recientes se guarda una copia. Nunca más que recientes; con 0, ninguna."
    ),
    "ajustes.almacen": "Carpeta de las copias",
    "ajustes.almacen_defecto": "{ruta} (la de siempre, junto al programa)",
    "ajustes.almacen_restaurar": "La de siempre",
    "ajustes.cambiar": "Cambiar…",
    "ajustes.devoluciones": "Copias de seguridad",
    "ajustes.devoluciones_pista": (
        "Antes de devolver o de sustituir algo, ExtractJ guarda lo que había para poder "
        "deshacerlo. Se borra con lo primero que se cumpla."
    ),
    "ajustes.dias": "Días que se conservan",
    "ajustes.maximo": "Máximo que se conserva",
    "ajustes.maximo_pista": "Se cuentan por separado las devoluciones y lo sustituido al extraer.",
    "ajustes.unidad_dias": "días",
    "ajustes.unidad_copias": "copias",
    "ajustes.busqueda": "Búsqueda de originales",
    "ajustes.raices": "Dónde buscar los originales",
    "ajustes.raices_pista": (
        "Las usan Actualizar carpeta y Devolver al origen cuando una carpeta no trae registro. "
        "Para Java, la carpeta src de cada proyecto."
    ),
    "ajustes.raices_vacio": "Ninguna todavía: sin ellas, Actualizar carpeta no puede buscar.",
    "ajustes.raiz_anadir": "Añadir carpeta…",
    "ajustes.raiz_repetida": "Esa carpeta ya está en la lista.",
    "ajustes.constante": "Carpeta Constante",
    "ajustes.constante_pista": (
        "La que Actualizar carpeta propone de entrada. Por defecto, dentro del destino de Extraer."
    ),
    "ajustes.constante_nombre": "Nombre",
    "ajustes.constante_vacia": "Escribe el nombre de la carpeta",
    "ajustes.constante_base": "Dentro de",
    "ajustes.constante_base_defecto": "{ruta} (el destino de Extraer)",
    "ajustes.constante_restaurar": "El destino de Extraer",
    "ajustes.borrar_copias": "¿Borrar copias guardadas?",
    "ajustes.borrar_copias_texto.uno": "Con ese límite sobra 1 copia, que se borrará del disco ahora.",
    "ajustes.borrar_copias_texto.varios": "Con ese límite sobran {n} copias, que se borrarán del disco ahora.",
    "ajustes.borrar_copias_boton": "Borrar las que sobran",
    "tema.sistema": "Sistema",
    "tema.claro": "Claro",
    "tema.oscuro": "Oscuro",
    "tema.medianoche": "Medianoche",
    "tema.sakura": "Sakura",
    "tema.bosque": "Bosque",
    "tema.terminal": "Terminal",
    "tema.cafe": "Café",
    "tema.contraste": "Alto contraste",
    "tema.propio": "Mi tema",

    # ------------------------------------------- Devolver y Actualizar: estados
    "estado.cambiado": "Cambiado",
    "estado.igual": "Igual",
    "estado.actualizado": "Actualizado",
    "estado.devuelto": "Devuelto",
    "estado.conflicto": "Conflicto",
    "estado.sin_referencia": "Sin referencia",
    "estado.origen_nuevo": "Cambió el original",
    "estado.no_registrado": "No registrado",
    "estado.varios": "Varios candidatos",
    "estado.no_encontrado": "No encontrado",
    "estado.error": "Error al leer",
    "explicacion.cambiado": "Solo ha cambiado la copia: se puede devolver sin riesgo.",
    "explicacion.conflicto": (
        "Han cambiado la copia Y el original. Si lo devuelves, se pierde lo del original "
        "(queda en la copia de seguridad)."
    ),
    "explicacion.sin_referencia": (
        "No hay registro de cómo era al extraerlo: no se sabe si el original ha cambiado por su lado."
    ),
    "explicacion.origen_nuevo": "Solo ha cambiado el original: no hay nada que devolver.",
    "explicacion.no_registrado": "No viene de la extracción (nuevo o renombrado): se ignora.",
    "explicacion.igual": "La copia y el original son iguales: no hay nada que devolver.",
    "explicacion.devuelto": "Devuelto en esta sesión. Se puede deshacer desde el historial.",
    "explicacion.varios": "Hay varios originales posibles: doble clic para elegir el bueno.",
    "explicacion.no_encontrado": "No se encuentra el original: doble clic para indicarlo a mano.",
    "explicacion.error": "No se ha podido leer la copia o el original.",
    "via.registro": "Registro",
    "via.package": "Package",
    "via.nombre": "Nombre",
    "via.elegido": "Elegido a mano",
    "rama.aviso": "Extrajiste en «{antes}» y ahora el repo está en «{ahora}»",
    "rama.aviso_parte": "{aviso}  ({n} de {total} ficheros)",
    "rama.aviso_mas": "… y {n} cambios de rama más",
    "analisis.buscando": "Buscando por nombre en {ruta}…",
    "analisis.comparando": "Comparando contenidos…",

    # ------------------------------------------------------------ diferencias
    "dif.solo_espacios": "Solo cambian espacios o finales de línea",
    "dif.solo_codificacion": "El texto es el mismo: solo cambia la codificación del fichero",
    "dif.identicos": "Son iguales",
    "dif.binario": "Fichero binario: no se puede comparar",
    "dif.grande": "Fichero grande ({tamano}): no se compara solo",
    "dif.no_leido": "No se ha podido leer: {error}",
    "dif.sin_salto": "sin salto final",
}


def tx(clave: str, **datos) -> str:
    """Texto de la interfaz. Sin datos, los {huecos} se dejan tal cual."""
    texto = ES[clave]
    return texto.format(**datos) if datos else texto


def plural(clave: str, n: int, **datos) -> str:
    """`clave.uno` o `clave.varios`, según n."""
    return tx(clave + (".uno" if n == 1 else ".varios"), n=n, **datos)
