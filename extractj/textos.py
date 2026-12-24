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
    "dias.uno": "1 día",
    "dias.varios": "{n} días",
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
    "seccion.ficheros": "Ver ficheros",
    "seccion.ajustes": "Ajustes",
    "seccion_ayuda.extraer": "Copiar ficheros de varias carpetas a una sola",
    "seccion_ayuda.devolver": "Llevar a los originales lo cambiado en las copias (Ctrl+D)",
    "seccion_ayuda.actualizar": "Poner al día una carpeta con sus originales (Ctrl+U)",
    "seccion_ayuda.historial": "Todo lo que se ha hecho, con Deshacer (Ctrl+H)",
    "seccion_ayuda.ajustes": "Apariencia, copias guardadas y búsqueda de originales",

    # ------------------------------------------------------------- workspaces
    "workspace.selector": "Workspace",
    "workspace.selector_ayuda": (
        "Workspace activo: {nombre} ({rama})\n{raiz}\n\n"
        "Pulsa para trabajar en otro. Los favoritos y lo escrito en Extraer pasan a él."
    ),
    "workspace.sin_rama": "sin rama",
    "workspace.ajustes": "Ajustes de workspaces…",
    "registro.ilegible": "su registro no se puede leer, y no se ha tocado",
    "workspace.ya_no_existe": "Este workspace ya no está en el disco:\n\n{raiz}",
    "workspace_linea.no_existe": "No existe en {workspace}",
    "workspace_linea.otro": "Es de {workspace}, no del activo",
    "workspace_linea.guardado": "El favorito se guardó en {workspace}; se usa el activo",
    "workspace.mezcla": "La carpeta tiene copias de otro workspace",
    "workspace.mezcla_texto": (
        "En esta carpeta hay copias de {workspaces}:\n{destino}\n\n"
        "Si extraes ahí, se pierden o se mezclan con las de este workspace."
    ),
    "workspace.usar_otra": "Usar «{nombre}»",
    "workspace.usar_esta": "Usar esta de todos modos",
    "workspace.aviso_actualizar": "Estas copias salieron de {antes}; se actualizarán desde {ahora}.",
    "workspace.aviso_borrado": (
        "El workspace «{workspace}» ya no existe: sus copias no tienen adónde volver."
    ),
    "workspace.pasar_al_activo": "Devolver a {workspace}",
    "workspace.devolver_a": "Devolver a:",
    "workspace.al_suyo": "su workspace ({workspace})",
    "workspace.al_activo": "el activo ({workspace})",
    "workspace.devolver_a_ayuda": (
        "Cada copia vuelve al workspace del que salió. Con el activo, se compara todo de nuevo "
        "antes de escribir. No se recuerda para otra vez."
    ),
    "workspace.boton_devolver": "Devolver {n} a {workspace}",
    "workspace.devolver": "¿Devolver a {workspace}?",
    "workspace.devolver_boton": "Devolver a {workspace}",
    "workspace.devolver_texto.uno": (
        "Vas a devolver 1 fichero a {ahora}, aunque salió de {antes}.\n\n"
        "Desde ahora, esa copia será de {ahora}. Se puede deshacer desde el historial."
    ),
    "workspace.devolver_texto.varios": (
        "Vas a devolver {n} ficheros a {ahora}, aunque salieron de {antes}.\n\n"
        "Desde ahora, esas copias serán de {ahora}. Se puede deshacer desde el historial."
    ),
    "workspace.no_es_git": "Esa carpeta no está en ningún repositorio de git:\n\n{ruta}",
    "workspace.repetido": "Ya está en la lista: {workspace}.",
    "workspace.sin_proyecto": (
        "Todavía no se conoce ningún otro proyecto al que añadirlo.\n\nExtractJ los encuentra solo "
        "a partir de los favoritos, los recientes y las carpetas donde se buscan originales."
    ),
    "workspace.a_cual": "¿De qué proyecto es?",
    "workspace.a_cual_texto": "Elige el proyecto al que se añade:\n{raiz}",
    "workspace.nombre_repetido": "Ya hay un workspace de este proyecto que se llama «{nombre}».",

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
    "grupo.workspace": "Workspace: {workspace}",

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
    "constante.cambiados.uno": "1 fichero de {carpeta} ha cambiado en el origen",
    "constante.cambiados.varios": "{n} ficheros de {carpeta} han cambiado en el origen",
    "constante.cambiados_en.uno": "1 fichero de {carpeta} ha cambiado en {workspace}",
    "constante.cambiados_en.varios": "{n} ficheros de {carpeta} han cambiado en {workspace}",
    "constante.actualizar": "Actualizar",
    "constante.actualizar_ayuda": "Ver los cambios en Actualizar carpeta. No se toca nada todavía",
    "constante.cerrar": "Cerrar este aviso. No vuelve a salir hasta que cambie algo más",
    "extraer.destino": "Destino",
    "extraer.modo": "Qué hacer con la carpeta de destino",
    "extraer.modo_ayuda": (
        "Crear carpeta dentro: los ficheros van a una carpeta nueva, dentro de Destino.\n"
        "Usar esta carpeta: van a la propia carpeta de Destino, sin crear otra."
    ),
    "modo_destino.dentro": "Crear carpeta dentro",
    "modo_destino.aqui": "Usar esta carpeta",
    "extraer.nombre": "Nombre de carpeta",
    "extraer.nombre_ayuda": (
        "Nombre de la carpeta que se crea dentro de Destino.\n"
        "Vacío = automático. {EXT} se cambia por JAVA, MIXTO, TODO…\n"
        "{WS} se cambia por el workspace; en el principal se queda vacía.\n"
        "Ejemplo: Revision{EXT}-{WS} → RevisionJAVA-feature\n"
        "Si Destino ya se llama así, se usa Destino y no se crea otra dentro."
    ),
    "extraer.automatico": "automático",
    "extraer.automatico_es": "{nombre} (automático)",
    "extraer.se_creara": "Se creará:",
    "extraer.se_creara_todo": "No existe: se creará, si das permiso:",
    "extraer.encima": "Ya existe: se copiará encima, sin borrar nada:",
    "extraer.se_vaciara": "Ya existe y se vaciará antes de copiar:",
    "extraer.de_otro_workspace": "Tiene copias de otro workspace: se te preguntará:",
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
    "extraer.error_destino_programa": (
        "Esa es la carpeta de ExtractJ, donde están su configuración y sus copias:\n\n{ruta}\n\n"
        "Elige otra carpeta de destino."
    ),
    "extraer.crear_destino": "¿Crear la carpeta de destino?",
    "extraer.crear_destino_texto": "La carpeta de destino no existe. Se creará esta:\n\n{destino}",
    "extraer.crear_destino_boton": "Crear y extraer",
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
    "extraer.pieza_subcarpetas.uno": "1 subcarpeta con ficheros, que tampoco viene de la extracción",
    "extraer.pieza_subcarpetas.varios": (
        "{n} subcarpetas con ficheros, que tampoco vienen de la extracción"
    ),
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
    "favorito.sustituir": "«{nombre}» tiene esas mismas carpetas. Se va a sustituir por el actual.",
    "favorito.renombrar": "Renombrar favorito",
    "favorito.renombrar_texto": "Nuevo nombre para este favorito",
    "favorito.guardar": "Guardar",
    "favorito.sin_carpetas": "Escribe o elige primero alguna carpeta de origen.",
    "favorito.no_existe": "Esta carpeta no existe:\n\n{ruta}",
    "favorito.no_guardado": "No se puede guardar el favorito",

    "guardado.no_esta": "La copia ya no está",
    "guardado.no_esta_texto": "La copia guardada de esta extracción ya no está en el disco:\n\n{carpeta}",
    "guardado.vacia": "En esta copia no hay ficheros.",
    "guardado.donde": "Guardado en",
    "guardado.sustituidos.uno": "1 fichero sustituido en {carpeta}",
    "guardado.sustituidos.varios": "{n} ficheros sustituidos en {carpeta}",
    "guardado.origenes.uno": "1 carpeta de origen",
    "guardado.origenes.varios": "{n} carpetas de origen",
    "guardado_titulo.extraccion": "Extracción del {fecha}",
    "guardado_titulo.actualizacion": "Versiones anteriores · actualización del {fecha}",
    "guardado_titulo.sustitucion": "Versiones anteriores · extracción del {fecha}",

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
    "ajustes.devolver": "Devolver al origen",
    "ajustes.respetar_formato": "Respetar la codificación y los saltos de línea del original",
    "ajustes.respetar_formato_pista": (
        "Aunque el editor haya guardado la copia en UTF-8 o con otros saltos, el original "
        "conserva los suyos."
    ),
    "ajustes.busqueda": "Búsqueda de originales",
    "ajustes.workspaces": "Workspaces",
    "ajustes.workspaces_fila": "Carpetas en las que trabajas con el mismo repositorio",
    "ajustes.workspaces_pista": (
        "Los worktrees de git salen solos. Un clon aparte se añade aquí. Con más de uno, el activo "
        "se elige arriba del menú."
    ),
    "ajustes.workspace_anadir": "Añadir workspace…",
    "ajustes.workspaces_vacio": "Ningún repositorio con más de un workspace.",
    "ajustes.workspace_nombre": "Nombre de {nombre}",
    "ajustes.workspace_nombre_ayuda": (
        "Es el que se lee en el menú y el que lleva detrás su carpeta de copias. Vacío, el de "
        "la carpeta."
    ),
    "ajustes.workspace_quitar": "Quitar de este proyecto",
    "ajustes.ignorados": "Ficheros ignorados",
    "ajustes.ignorados_fila": "Problemas que no quieres volver a ver",
    "ajustes.ignorados_pista": (
        "No salen en Problemas de su pantalla; en la otra, sí. Al devolver se reconocen por el "
        "nombre y por dónde irían en el origen; al actualizar, por la ruta de la copia."
    ),
    "ajustes.ignorados_vacio": (
        "Ninguno: se ignoran desde Devolver al origen o Actualizar carpeta, con clic derecho o el "
        "botón Ignorar."
    ),
    "ajustes.ignorados_vaciar": "Dejar de ignorar todos",
    "ajustes.ignorado_sin_ruta": "en cualquier sitio",
    "ajustes.ignorado_quitar": "Dejar de ignorar",
    "ajustes.raices": "Dónde buscar los originales",
    "ajustes.raices_pista": (
        "Las usan Actualizar carpeta y Devolver al origen cuando una carpeta no trae registro. "
        "Para Java, la carpeta src de cada proyecto. Basta con la de un workspace: se usa la "
        "misma carpeta del activo."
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
    "ajustes.version": "Versión {version}",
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
    "estado.creado": "Creado",
    "estado.conflicto": "Conflicto",
    "estado.sin_referencia": "Sin referencia",
    "estado.origen_nuevo": "Cambió el original",
    "estado.no_registrado": "No registrado",
    "estado.crear": "No está en el origen",
    "estado.ignorado": "Ignorado",
    "estado.no_elegida": "No elegida",
    "estado.solo_formato": "Solo cambia el formato",
    "estado.sin_workspace": "Su workspace ya no existe",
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
    "explicacion.no_registrado": (
        "No viene de la extracción (nuevo o renombrado) y no se sabe adónde va: doble clic para "
        "elegir su carpeta, o ignóralo."
    ),
    "explicacion.crear": (
        "No existe en el origen, pero se sabe dónde va. Si lo marcas, al devolver se crea allí "
        "(con las carpetas que falten, si das permiso). Doble clic para elegir otro sitio."
    ),
    "explicacion.ignorado": "Ignorado: no sale en Problemas. Clic derecho para dejar de ignorarlo.",
    "explicacion.no_elegida": (
        "Se devolvió otra copia de este fichero. Esta sigue aquí, tal como estaba, y si la editas "
        "vuelve a contar. También con clic derecho, «Volver a tener en cuenta»."
    ),
    "explicacion.solo_formato": (
        "El texto es el mismo: solo cambian la codificación o los saltos de línea, y se respetan "
        "los del original. No hay nada que devolver."
    ),
    "explicacion.sin_workspace": (
        "Su worktree se ha borrado, así que no se puede devolver allí. Elige el original con doble "
        "clic o, si se sabe de qué proyecto era, pasa arriba a «el activo»."
    ),
    "explicacion.igual": "La copia y el original son iguales: no hay nada que devolver.",
    "explicacion.devuelto": (
        "Devuelto en esta sesión: las diferencias son lo que ha cambiado en el original. Se puede "
        "deshacer desde el historial."
    ),
    "explicacion.creado": (
        "No estaba en el origen y se ha creado al devolverlo, en esta sesión. Si lo deshaces desde "
        "el historial, se borra de allí."
    ),
    "explicacion.varios": "Hay varios originales posibles: doble clic para elegir el bueno.",
    "explicacion.no_encontrado": "No se encuentra el original: doble clic para indicarlo a mano.",
    "explicacion.error": "No se ha podido leer la copia o el original.",
    "explicacion.choca": (
        "Hay otra copia distinta que va al mismo original: solo se puede devolver una."
    ),
    "grupo.titulo": "{fichero} · {n} copias",
    "grupo.editada": "Editada el {fecha}",
    "grupo.elige": "elige una",
    "grupo.elegida": "se devuelve la de {copia}",
    "explicacion.rama": "Se extrajo en «{antes}» y el repo está en «{ahora}».",
    "origen.varios": "{n} posibles: doble clic para elegir",
    "origen.crear_sin_carpetas": "Se creará: {ruta}",
    "origen.se_crea": "Se creará en",
    "origen.crear.uno": "Se creará (falta 1 carpeta): {ruta}",
    "origen.crear.varios": "Se creará (faltan {n} carpetas): {ruta}",
    "origen.no_registrado": "Sin original: doble clic para elegir su carpeta",
    "origen.sin_workspace": "Su workspace se ha borrado: doble clic para indicarlo a mano",
    "origen.no_encontrado": "Doble clic para indicarlo a mano",
    "via.registro": "Registro",
    "via.package": "Package",
    "via.nombre": "Nombre",
    "via.elegido": "Elegido a mano",
    "rama.aviso": "Extrajiste en «{antes}» y ahora el repo está en «{ahora}»",
    "rama.aviso_parte": "{aviso}  ({n} de {total} ficheros)",
    "rama.aviso_mas": "… y {n} cambios de rama más",
    "analisis.buscando": "Buscando por nombre en {ruta}…",
    "analisis.comparando": "Comparando contenidos…",
    "analisis.carpeta": "Analizando {carpeta}…",
    "analisis.no_se_puede": "No se puede analizar",
    "analisis.vacio": "No hay ficheros",

    # ------------------------------------------------ Devolver y Actualizar: tabla
    "revision.previa": "Vista previa",
    "revision.analizar": "Analizar",
    "revision.analizando": "Analizando…",
    "revision.marcar": "Marcar cambiados",
    "revision.marcar_ayuda": "Marcar los cambiados de esta pestaña. Los demás se marcan uno a uno",
    "revision.ninguno": "Ninguno",
    "revision.ninguno_ayuda": "Quitar la marca a los de esta pestaña",
    "revision.elegir": "Elegir original…",
    "revision.elegir_carpeta": "Elegir carpeta…",
    "revision.elegir_carpeta_para.uno": "Elegir carpeta para 1…",
    "revision.elegir_carpeta_para.varios": "Elegir carpeta para {n}…",
    "revision.elegir_carpeta_para_ayuda": (
        "Indicar de una vez la carpeta del origen de los ficheros seleccionados. No se crea nada "
        "hasta que los devuelvas"
    ),
    "revision.ignorar.uno": "Ignorar",
    "revision.ignorar.varios": "Ignorar ({n})",
    "revision.ignorar_ayuda": (
        "No volver a ver en Problemas los ficheros seleccionados, tampoco la próxima vez que "
        "analices. Selecciona varios con Ctrl o Mayús"
    ),
    "revision.dejar_de_ignorar.uno": "Dejar de ignorar",
    "revision.dejar_de_ignorar.varios": "Dejar de ignorar ({n})",
    "revision.dejar_de_ignorar_ayuda": "Que los ficheros seleccionados vuelvan a salir en Problemas",
    "revision.elegir_ayuda": "Indicar a mano el original del fichero seleccionado (doble clic o Enter)",
    "revision.progreso": "Progreso",
    "revision.pestanas": "Qué ficheros se ven",
    "revision.marcado": "Marcado",
    "revision.nada_en_pestana": "No hay ningún fichero en esta pestaña.",
    "revision.reparto": "Reparto entre la lista y las diferencias",
    "revision.copia_en": "Copia: {ruta}",
    "revision.encontrado_por": "Encontrado por: {via}",
    "columna.marcado": "",
    "columna.fichero": "Fichero",
    "columna.carpeta": "Carpeta",
    "columna.estado": "Estado",
    "columna.via": "Encontrado por",
    "columna.origen": "Original",
    "columna.fecha": "Fecha",
    "columna.hora": "Hora",
    "columna.tipo": "Tipo",
    "columna.total": "Ficheros",
    "columna.rama": "Rama",
    "columna.desde": "Origen",
    "columna.destino": "Destino",
    "columna.tamano": "Tamaño",
    "columna.carpeta_original": "Carpeta del original",
    "columna.ordenar": "Ordenar por {columna}",
    "columna.ordenado_por": "Por {columna}",
    "columna.ordenar_ayuda": "Cambiar el orden. Elegir el mismo otra vez lo invierte",
    "pestana.devolver_todos": "Todos",
    "pestana.devolver_marcados": "Marcados",
    "pestana.devolver_pendientes": "Para devolver",
    "pestana.devolver_hechos": "Devueltos",
    "pestana.devolver_sin_cambios": "Sin cambios",
    "pestana.devolver_problemas": "Problemas",
    "pestana.actualizar_todos": "Todos",
    "pestana.actualizar_marcados": "Marcados",
    "pestana.actualizar_pendientes": "Para actualizar",
    "pestana.actualizar_hechos": "Actualizados",
    "pestana.actualizar_sin_cambios": "Sin cambios",
    "pestana.actualizar_problemas": "Problemas",
    "original.varios": "Hay varios ficheros llamados {nombre}",
    "original.varios_texto": "Elige cuál es el original. La elección se recuerda en la carpeta.",
    "original.destinos_texto": (
        "Este fichero no está en el origen y podría ir en cualquiera de estos sitios. Elige "
        "dónde se creará."
    ),
    "original.es_la_carpeta": "Esa es la carpeta de las copias, no la de sus originales.",
    "original.carpeta_puesta.uno": "Carpeta elegida para 1 fichero",
    "original.carpeta_puesta.varios": "Carpeta elegida para {n} ficheros",
    "original.saltados.uno": (
        "Se ha saltado 1, porque ya tiene original o hay varios entre los que elegir:\n\n{ficheros}"
    ),
    "original.saltados.varios": (
        "Se han saltado {n}, porque ya tienen original o hay varios entre los que elegir:\n\n{ficheros}"
    ),
    "original.es_la_copia": "Ese es el propio fichero de la copia, no su original.",
    "menu.abrir_copia": "Abrir la copia",
    "menu.abrir_original": "Abrir el original",
    "menu.mostrar_copia": "Mostrar la copia en su carpeta",
    "menu.mostrar_original": "Mostrar el original en su carpeta",
    "menu.copiar_copia": "Copiar la ruta de la copia",
    "menu.copiar_original": "Copiar la ruta del original",
    "menu.ignorar.uno": "Ignorar",
    "menu.ignorar.varios": "Ignorar {n} ficheros",
    "menu.tener_en_cuenta.uno": "Volver a tener en cuenta",
    "menu.tener_en_cuenta.varios": "Volver a tener en cuenta {n} copias",
    "menu.dejar_de_ignorar.uno": "Dejar de ignorar",
    "menu.dejar_de_ignorar.varios": "Dejar de ignorar {n} ficheros",

    # ------------------------------------------- Devolver y Actualizar: carpetas
    "carpetas.anadir": "Añadir",
    "carpetas.anadir_ayuda": "Añadir una carpeta a la lista",
    "carpetas.elegir": "Elegir carpeta…",
    "carpetas.quitar": "Quitar {ruta}",
    "carpetas.usar": "Usar {ruta}",
    "carpetas.usar_ayuda": "Desmarcada, la carpeta se queda en la lista pero no se analiza ni se toca",
    "carpetas.ninguna_marcada": "Marca al menos una de las carpetas de la lista.",
    "carpetas.ninguna.devolver": "Añade primero la carpeta donde has hecho los cambios.",
    "carpetas.ninguna.actualizar": "Añade primero la carpeta que quieres poner al día.",
    "carpetas.no_existen": "Estas carpetas marcadas no existen:\n\n{carpetas}",

    # --------------------------------------------------------------- devolver
    "carpetas_lista.devolver": "Carpetas con los cambios",
    "devolver.ultima": "Última extracción",
    "devolver.ultima_ayuda": "Añadir la carpeta de la última extracción",
    "devolver.constante": "Carpeta Constante",
    "devolver.constante_ayuda": "Añadir la carpeta que se pone al día en Actualizar carpeta",
    "devolver.vacio": "Ninguna todavía: añade la carpeta donde has hecho los cambios.",
    "revision_sin_analizar.devolver": "Pulsa Analizar para ver qué ha cambiado.",
    "revision_sin_analizar_pista.devolver": "No se toca nada hasta que pulses Devolver marcados.",
    "devolver.retencion": (
        "Antes de sobrescribir un original se guarda una copia, que se conserva {dias} "
        "(máximo, {n} copias). Se cambia en Ajustes."
    ),
    "revision_boton.devolver": "Devolver marcados",
    "revision_boton_n.devolver": "Devolver marcados ({n})",
    "revision_boton_ayuda.devolver": "Escribir en los originales las copias marcadas",
    "nota_carpeta.no_existe": "no existe",
    "nota_carpeta.con_registro": "con registro de la extracción",
    "nota_carpeta.sin_huellas": "registro sin huellas (de la 2.1)",
    "nota_carpeta.sin_registro": "sin registro: se busca por nombre y nada sale marcado",
    "nota_carpeta.sin_registro_actualizar": "aún sin registro: se busca cada original",
    "devolver.sin_ultima": "No hay ninguna extracción reciente cuya carpeta siga en el disco.",
    "devolver.sin_constante": "La carpeta Constante no existe:\n\n{ruta}",
    "devolver.sin_registro": "Sin registro y sin dónde buscar",
    "devolver.sin_registro_texto": (
        "Estas carpetas no tienen registro de la extracción, y no hay ninguna carpeta donde "
        "buscar los originales, así que no se encontrarán:\n\n{carpetas}\n\n"
        "Se añaden en Ajustes → Búsqueda de originales."
    ),
    "devolver.vacias": "Las carpetas no tienen ficheros.",
    "devolver.otra_rama": "El repositorio está en otra rama",
    "devolver.otra_rama_texto.uno": (
        "Ya no está en la rama de la que extrajiste. Vas a devolver 1 fichero a otra rama:\n\n{ficheros}"
    ),
    "devolver.otra_rama_texto.varios": (
        "Ya no está en la rama de la que extrajiste. Vas a devolver {n} ficheros a otra rama:"
        "\n\n{ficheros}"
    ),
    "devolver.otra_rama_linea": "· {nombre}: de «{antes}» a «{ahora}»",
    "devolver.igualmente": "Devolver igualmente",
    "devolver.arriesgado": "Hay originales que se van a perder",
    "devolver.arriesgado_texto.uno": (
        "Vas a sobrescribir 1 original que también ha cambiado por su lado, o del que no se "
        "sabe:\n\n{ficheros}\n\nLo que tiene ahora se guarda en la copia de seguridad y se "
        "puede deshacer desde el historial."
    ),
    "devolver.arriesgado_texto.varios": (
        "Vas a sobrescribir {n} originales que también han cambiado por su lado, o de los que "
        "no se sabe:\n\n{ficheros}\n\nLo que tienen ahora se guarda en la copia de seguridad y "
        "se puede deshacer desde el historial."
    ),
    "devolver.sobrescribir": "Sobrescribir",
    "devolver.crear_titulo": "Crear ficheros en el origen",
    "devolver.crear_titulo_carpetas": "Crear carpetas y ficheros en el origen",
    "devolver.crear_texto.uno": "Este fichero no existe en el origen y se va a crear:\n\n{ficheros}",
    "devolver.crear_texto.varios": "Estos {n} ficheros no existen en el origen y se van a crear:\n\n{ficheros}",
    "devolver.crear_linea": "· {nombre} → {ruta}",
    "devolver.crear_carpetas.uno": "Para que la ruta coincida, antes hay que crear esta carpeta:\n\n{carpetas}",
    "devolver.crear_carpetas.varios": (
        "Para que las rutas coincidan, antes hay que crear estas {n} carpetas:\n\n{carpetas}"
    ),
    "devolver.crear_boton": "Crear y devolver",
    "devolver.crear_boton_carpetas": "Crear carpetas y devolver",
    "devolver.solo_resto.uno": "Devolver solo el otro",
    "devolver.solo_resto.varios": "Devolver solo los otros {n}",
    "devolver.chocan": "Varias copias van al mismo original",
    "devolver.chocan_texto.uno": (
        "Estas copias son distintas y van al mismo original. Solo cabe una: marca la buena y "
        "desmarca las demás.\n\n{ficheros}"
    ),
    "devolver.chocan_texto.varios": (
        "De {n} ficheros hay varias copias distintas que van al mismo original. Solo cabe una de "
        "cada: marca la buena y desmarca las demás.\n\n{ficheros}"
    ),
    "devolver.chocan_linea": "· {nombre}\n{carpetas}",
    "devolver.chocan_aviso.uno": "Hay varias copias distintas de {fichero}: elige cuál se devuelve.",
    "devolver.chocan_aviso.varios": (
        "Hay varias copias distintas de {n} ficheros: elige cuál se devuelve de cada uno."
    ),
    "devolver.sin_elegir.uno": (
        "De 1 fichero hay varias copias y no has elegido ninguna. Sigue pendiente:\n{ficheros}"
    ),
    "devolver.sin_elegir.varios": (
        "De {n} ficheros hay varias copias y no has elegido ninguna. Siguen pendientes:\n{ficheros}"
    ),
    "devolver.nada": "No se ha devuelto nada",
    "devolver.movidos_todos": "Los ficheros han cambiado desde el análisis. Vuelve a analizar.",
    "devolver.sin_copia": (
        "No se ha podido guardar la copia de seguridad de los originales, y sin ella no se toca "
        "nada:\n\n{error}"
    ),
    "devolver.hecho.uno": "1 fichero devuelto a su sitio",
    "devolver.hecho.varios": "{n} ficheros devueltos a su sitio",
    "devolver.copia_en": "Los originales anteriores están guardados en:\n{carpeta}",
    "devolver.no_caben": "Hay caracteres que no caben en el original",
    "devolver.no_caben_texto.uno": (
        "La copia tiene caracteres que no existen en la codificación que le corresponde al "
        "original (casi siempre, Windows-1252):\n\n{ficheros}\n\nSi lo devuelves en UTF-8, el "
        "original se queda en UTF-8."
    ),
    "devolver.no_caben_texto.varios": (
        "{n} copias tienen caracteres que no existen en la codificación que les corresponde a "
        "sus originales (casi siempre, Windows-1252):\n\n{ficheros}\n\nSi los devuelves en "
        "UTF-8, esos originales se quedan en UTF-8."
    ),
    "devolver.no_caben_linea": "· {nombre}: {donde}",
    "devolver.no_caben_caracter": "«{caracter}» (línea {linea})",
    "devolver.en_utf8": "Devolver en UTF-8",
    "devolver.con_formato.uno": (
        "1 se ha escrito con la codificación y los saltos de línea que le corresponden a su "
        "original, y su copia ha quedado igual."
    ),
    "devolver.con_formato.varios": (
        "{n} se han escrito con la codificación y los saltos de línea que les corresponden a "
        "sus originales, y sus copias han quedado iguales."
    ),
    "devolver.hecho_utf8": "Ahora el original está en UTF-8:\n{ficheros}",
    "devolver.sin_igualar": (
        "Devueltos, pero su copia sigue como estaba porque no se ha podido escribir en ella o "
        "ha cambiado mientras tanto:\n{ficheros}"
    ),
    "devolver.creados.uno": "Se ha creado 1 fichero que no estaba en el origen.",
    "devolver.creados.varios": "Se han creado {n} ficheros que no estaban en el origen.",
    "devolver.carpetas_creadas.uno": "Ha hecho falta 1 carpeta nueva.",
    "devolver.carpetas_creadas.varios": "Han hecho falta {n} carpetas nuevas.",
    "devolver.se_puede_deshacer": (
        "Se puede deshacer desde el historial mientras exista esa copia: {dias} (máximo, {n} copias)."
    ),
    "devolver.movidos": "No se han tocado porque han cambiado desde el análisis:\n{ficheros}",
    "devolver.fallidos": "No se han podido escribir:\n{ficheros}",
    "devolver.error_registro": "No se ha podido actualizar el registro de:\n{carpetas}",

    # ------------------------------------------------------------- actualizar
    "carpetas_lista.actualizar": "Carpetas a actualizar",
    "actualizar.vacio": "Ninguna todavía: añade la carpeta que quieres poner al día.",
    "actualizar.constante_ayuda": "Añadir la carpeta Constante (se configura en Ajustes)",
    "actualizar.raices.uno": "Los originales se buscan en 1 carpeta",
    "actualizar.raices.varios": "Los originales se buscan en {n} carpetas",
    "actualizar.raices_faltan.uno": "(1 no existe)",
    "actualizar.raices_faltan.varios": "({n} no existen)",
    "actualizar.raices_ayuda": (
        "Los .java, por su package dentro de cada carpeta (por ejemplo, la src del proyecto). "
        "El resto, por nombre."
    ),
    "actualizar.raices_vacio": "Falta decir dónde buscar los originales.",
    "actualizar.raices_anadir": "Añadir en Ajustes",
    "actualizar.raices_cambiar": "Cambiar",
    "actualizar.raiz_no_existe": "{ruta} (no existe)",
    "revision_sin_analizar.actualizar": "Pulsa Analizar para comparar las carpetas marcadas con sus originales.",
    "revision_sin_analizar_pista.actualizar": "No se toca nada hasta que pulses Actualizar marcados.",
    "revision_boton.actualizar": "Actualizar marcados",
    "revision_boton_n.actualizar": "Actualizar marcados ({n})",
    "revision_boton_ayuda.actualizar": (
        "Cambiar las copias marcadas por su original.\n"
        "Sin ninguna marcada, solo se apunta cuál es el original de cada una."
    ),
    "actualizar.sin_raices": (
        "No hay ninguna carpeta donde buscar los originales.\n\nAñade al menos una en Ajustes → "
        "Búsqueda de originales, por ejemplo la carpeta src del proyecto: los .java se localizan "
        "a partir de ella con su package."
    ),
    "actualizar.raices_no_existen": "Estas carpetas donde buscar los originales no existen:\n\n{carpetas}",
    "actualizar.ya_no_existe": "Estas carpetas a actualizar ya no existen:\n\n{carpetas}",
    "actualizar.vacia": "Las carpetas marcadas no tienen ficheros que actualizar.",
    "actualizar.guardando": "Guardando las versiones anteriores…",
    "actualizar.sin_copia": "No se han podido guardar las versiones anteriores",
    "actualizar.sin_copia_texto": "{error}\n\n¿Actualizar igualmente, sin copia?",
    "actualizar.sin_copia_boton": "Actualizar sin copia",
    "actualizar.editadas": "Hay copias con cambios sin devolver",
    "actualizar.editadas_texto.uno": (
        "Has editado esta copia y no la has devuelto. Si la actualizas, se sustituye por el "
        "original:\n\n{ficheros}"
    ),
    "actualizar.editadas_texto.varios": (
        "Has editado estas {n} copias y no las has devuelto. Si las actualizas, se sustituyen por "
        "el original:\n\n{ficheros}"
    ),
    "actualizar.editadas_se_guardan": "Antes se guarda una copia, que se puede ver desde Recientes.",
    "actualizar.editadas_se_pierden": (
        "No se guarda copia: en Ajustes, «Guardar los ficheros de las últimas» está a 0."
    ),
    "actualizar.editadas_boton": "Actualizar igualmente",
    "actualizar.solo_resto.uno": "Actualizar solo la otra",
    "actualizar.solo_resto.varios": "Actualizar solo las otras {n}",
    "actualizar.hecho.uno": "1 fichero actualizado",
    "actualizar.hecho.varios": "{n} ficheros actualizados",
    "actualizar.hecho_en": "Carpeta:\n{carpeta}",
    "actualizar.registrado": "Originales apuntados",
    "actualizar.solo_registro": (
        "No había nada marcado. Se ha apuntado cuál es el original de cada fichero de:\n{carpeta}"
    ),
    "actualizar.viejas_en": "Versiones anteriores guardadas en:\n{carpeta}",
    "actualizar.viejas_no": (
        "No se han guardado las versiones anteriores: en Ajustes, «Guardar los ficheros de las "
        "últimas» está a 0."
    ),
    "actualizar.fallidos": "No se han podido actualizar:\n{ficheros}",
    "actualizar.error_registro": "No se ha podido guardar el registro de orígenes:\n{error}",

    # ------------------------------------------------------------ diferencias
    "dif.solo_espacios": "Solo cambian espacios o finales de línea",
    "dif.solo_codificacion": "El texto es el mismo: solo cambia la codificación del fichero",
    "dif.identicos": "Son iguales",
    "dif.binario": "Fichero binario: no se puede comparar",
    "dif.grande": "Fichero grande ({tamano}): no se compara solo",
    "dif.no_leido": "No se ha podido leer: {error}",
    "dif.sin_salto": "sin salto final",
    "dif.titulo": "Diferencias",
    "dif.comparando": "Comparando…",
    "dif.resumen.uno": "+{mas} −{menos} · 1 bloque",
    "dif.resumen.varios": "+{mas} −{menos} · {n} bloques",
    "dif.ninguno": "Selecciona un fichero para ver sus diferencias",
    "dif.varios": "Hay {n} originales posibles. Elige uno con doble clic para ver las diferencias.",
    "dif.no_registrado": (
        "No viene de la extracción (nuevo o renombrado): no tiene original con el que comparar.\n"
        "Elige su carpeta con doble clic para poder crearlo en el origen."
    ),
    "dif.crear": "No existe en el origen: no hay nada con qué comparar. Al devolverlo se creará en:\n{ruta}",
    "dif.crear_carpetas.uno": "Antes hay que crear esta carpeta:\n{carpetas}",
    "dif.crear_carpetas.varios": "Antes hay que crear estas {n} carpetas:\n{carpetas}",
    "dif_ignorado.devolver": "Ignorado: no se compara ni se devuelve.",
    "dif_ignorado.actualizar": "Ignorado: no se compara ni se actualiza.",
    "dif.sin_workspace": (
        "El workspace del que salió ya no existe: no hay original con el que comparar.\n"
        "Elige el original con doble clic o, si se sabe de qué proyecto era, pasa arriba a «el activo»."
    ),
    "dif.sin_respaldo": (
        "La copia de seguridad de esta devolución ya no está: se borró por antigüedad o porque "
        "había demasiadas.\nSin ella no se sabe cómo era el original antes."
    ),
    "dif.creado_vacio": "Fichero nuevo, sin contenido",
    "dif.pliegue": "··· {n} líneas iguales ···",
    "dif.pliegue_ayuda": "Ver estas líneas",
    "dif.no_encontrado": "No se ha encontrado el original. Indícalo con doble clic para ver las diferencias.",
    "dif.forzar": "Comparar igualmente",
    "dif.ignorar": "Ignorar espacios",
    "dif.ignorar_ayuda": "No contar como cambio los espacios repetidos o del final, ni los finales de línea",
    "dif.como_se_ve": "Cómo se ven las diferencias",
    "dif_vista.linea": "En línea",
    "dif_vista.lados": "Lado a lado",
    "dif_vista_ayuda.linea": "Un solo texto: lo borrado y, debajo, lo añadido",
    "dif_vista_ayuda.lados": "Los dos ficheros a la vez, cada uno en su mitad",
    "dif.anterior": "Cambio anterior (Alt+↑)",
    "dif.siguiente": "Cambio siguiente (Alt+↓)",
    "dif.plegar": "Plegar las diferencias",
    "dif.desplegar": "Ver las diferencias",
    "dif.que_comparar": "Qué se compara",
    "dif_copia.original": "Con el original",
    "dif_copia.boton": "Con la otra copia",
    "dif_copia.boton_varias": "Con {carpeta}",
    "dif_copia.ayuda": "De la otra copia a esta. La otra:\n{ruta}",
    "dif_copia.otra": "La copia de {carpeta}",
    "dif_copia.esta": "Esta copia, la de {carpeta}",
    "dif_modo.actual": "Copia y original actual",
    "dif_modo.tuyo": "Lo que cambiaste tú",
    "dif_modo.original": "Lo que cambió el original",
    "dif_modo_ayuda.actual": "Los dos ficheros tal como están ahora",
    "dif_modo_ayuda.tuyo": "De cómo se extrajo a cómo está tu copia",
    "dif_modo_ayuda.original": "De cómo se extrajo a cómo está ahora el original",
    "dif.sin_base": (
        "No disponible: no se guardó el texto de este fichero al extraerlo\n"
        "(carpeta de antes de la 3.0, binario o de más de 2 MB)"
    ),
    "dif_lados.devolver_izq": "Original",
    "dif_lados.devolver_der": "Copia",
    "dif_lados.devuelto_izq": "Antes",
    "dif_lados.devuelto_der": "Ahora",
    "dif_lados.creado_izq": "Antes (no existía)",
    "dif_lados.creado_der": "Ahora",
    "dif_lados.actualizar_izq": "Original (lo que va a entrar)",
    "dif_lados.actualizar_der": "Copia (lo que se va a sobrescribir)",
    "dif_lados.tuyo_izq": "Como se extrajo",
    "dif_lados.tuyo_der": "Tu copia",
    "dif_lados.original_izq": "Como se extrajo",
    "dif_lados.original_der": "Original actual",

    # -------------------------------------------------------------- historial
    "historial.buscar": "Buscar",
    "historial.buscar_pista": "Carpetas, ficheros, ramas o tipos",
    "historial.tipo": "Tipo",
    "historial.desde": "Desde",
    "historial.hasta": "Hasta",
    "historial.fecha_ejemplo": "03/12/2026",
    "historial.fecha_mal": "«{fecha}» no es una fecha, así que no se filtra por fechas. Escríbela como 03/12/2026.",
    "historial.limpiar": "Limpiar",
    "historial.cuenta.uno": "1 entrada",
    "historial.cuenta.varios": "{n} entradas",
    "historial.cuenta_filtro": "{n} de {total} entradas",
    "historial.y_mas": "+{n}",
    "historial.creados.uno": "1 creado",
    "historial.creados.varios": "{n} creados",
    "historial.vacio": "Todavía no hay nada en el historial.",
    "historial.vacio_pista": "Aquí se apunta cada extracción, actualización y devolución, y desde aquí se deshacen las devoluciones.",
    "historial.nada_filtro": "Ninguna entrada coincide con el filtro.",
    "historial.sustituidas": "Ver las versiones sustituidas",
    "historial.deshacer": "Deshacer devolución",
    "historial.deshacer_ayuda": "Vuelve a poner los originales como estaban antes de la devolución elegida",
    "historial.exportar": "Exportar CSV…",
    "historial.exportar_ayuda": "Guarda lo que se ve, con el filtro puesto, para abrirlo con Excel",
    "historial.csv": "Ficheros CSV",
    "historial.nada_exportar": "No hay nada que exportar",
    "historial.nada_exportar_texto": "Con este filtro no se ve ninguna entrada.",
    "historial.no_exportado": "No se ha podido exportar",
    "historial.exportado.uno": "1 entrada exportada",
    "historial.exportado.varios": "{n} entradas exportadas",
    "historial.vaciar": "Vaciar historial",
    "historial.vaciar_titulo": "¿Vaciar el historial?",
    "historial.vaciar_texto": (
        "Se borra entero, también lo que no se ve con el filtro, y no se puede recuperar.\n\n"
        "Las devoluciones dejarán de poder deshacerse desde aquí, aunque sus copias de "
        "seguridad siguen guardadas hasta que les toque borrarse."
    ),
    "historial_tipo.todos": "Todos",
    "historial_tipo.extraccion": "Extracciones",
    "historial_tipo.actualizacion": "Actualizaciones",
    "historial_tipo.devolucion": "Devoluciones",
    "historial_tipo.deshacer": "Deshacer",
    "historial_entrada.actualizacion": "Actualización",
    "historial_entrada.devolucion": "Devolución",
    "historial_entrada.deshecha": "Devolución (deshecha)",
    "historial_entrada.deshacer": "Deshacer devolución",
    "historial_csv.fecha": "Fecha",
    "historial_csv.hora": "Hora",
    "historial_csv.tipo": "Tipo",
    "historial_csv.ficheros": "Ficheros",
    "historial_csv.origen": "Origen",
    "historial_csv.destino": "Destino",
    "historial_csv.originales": "Originales",
    "historial_csv.rama": "Rama",

    "deshacer.titulo": "Deshacer la devolución",
    "deshacer.boton": "Deshacer",
    "deshacer.no_se_puede": "No se puede deshacer",
    "deshacer.sin_copia": (
        "La copia de seguridad de esta devolución ya no existe: se borró por antigüedad o "
        "porque había demasiadas."
    ),
    "deshacer.nada": "En esta devolución no se llegó a cambiar ningún original.",
    "deshacer.confirmar.uno": (
        "Se va a restaurar 1 original tal como estaba antes de la devolución del {fecha} a las {hora}."
    ),
    "deshacer.confirmar.varios": (
        "Se van a restaurar {n} originales tal como estaban antes de la devolución del {fecha} a las {hora}."
    ),
    "deshacer.tocados.uno": (
        "1 original se ha vuelto a modificar después de la devolución:\n\n{ficheros}\n\n"
        "Si lo restauras, lo que tiene ahora se guarda en la copia de seguridad, en «{carpeta}»."
    ),
    "deshacer.tocados.varios": (
        "{n} originales se han vuelto a modificar después de la devolución:\n\n{ficheros}\n\n"
        "Si los restauras, lo que tienen ahora se guarda en la copia de seguridad, en «{carpeta}»."
    ),
    "deshacer.todos": "Restaurar todos",
    "deshacer.solo.uno": "Solo el que no se ha tocado",
    "deshacer.solo.varios": "Solo los {n} sin tocar",
    "deshacer.hecho.uno": "1 original restaurado",
    "deshacer.hecho.varios": "{n} originales restaurados",
    "deshacer.creados.uno": "1 fichero lo creó la devolución: se borrará (y sus carpetas, si quedan vacías).",
    "deshacer.creados.varios": (
        "{n} ficheros los creó la devolución: se borrarán (y sus carpetas, si quedan vacías)."
    ),
    "deshacer.hecho_texto": "En la carpeta de copias siguen tus cambios: los puedes volver a devolver cuando quieras.",
    "deshacer.fallidos": "No se han podido restaurar:\n{ficheros}",
    "deshacer.sin_recuperar": (
        "Estas copias siguen como «No elegida», porque no se ha podido cambiar el registro de su "
        "carpeta. Recupéralas con clic derecho → Volver a tener en cuenta:\n{ficheros}"
    ),
}


def tx(clave: str, **datos) -> str:
    """Texto de la interfaz. Sin datos, los {huecos} se dejan tal cual."""
    texto = ES[clave]
    return texto.format(**datos) if datos else texto


def plural(clave: str, n: int, **datos) -> str:
    """`clave.uno` o `clave.varios`, según n."""
    return tx(clave + (".uno" if n == 1 else ".varios"), n=n, **datos)


def enumerar(piezas: list) -> str:
    """'a', 'a y b' o 'a, b y c'."""
    return tx("comun.y").join(filter(None, [", ".join(piezas[:-1]), *piezas[-1:]]))


def lista_corta(nombres: list) -> str:
    """Uno por línea y, como mucho, diez."""
    resto = len(nombres) - 10
    return "\n".join(nombres[:10] + ([tx("comun.y_mas", n=resto)] if resto > 0 else []))
