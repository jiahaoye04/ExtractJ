# Plan de trabajo · ExtractJ 3.0.0

> Documento de trabajo para **Claude Code**. Contiene el contexto, las reglas
> de trabajo y la especificación completa de la versión 3.0.0, acordada con
> Jiahao el 4 de diciembre de 2026. Léelo entero antes de tocar código.
>
> Al terminar, este fichero **no** va a `main`: su contenido técnico se pasa a
> `docs/NOTAS_TECNICAS.md` y el fichero se borra (ver §9).

---

## 0. Resumen en una línea

ExtractJ pasa a ser **una sola ventana con pantallas y «Volver»**, las vistas
previas de *Devolver al origen* y *Actualizar carpeta* se vuelven **ordenables,
con pestañas y con diferencias línea a línea**, la carpeta de extracción
**se puede llamar como quieras** (y si ya existía, **no se vacía**), y se añaden
**rama de git, avisos en Recientes, menú contextual y atajos**.

---

## 1. Contexto

### El programa

- `ExtraerFicheros.py` (un solo fichero, ~5 500 líneas) + `ExtraerFicheros.bat`
  como lanzador. Python 3.8+, **solo biblioteca estándar** (tkinter, ttk,
  difflib, zipfile, json, hashlib, threading, queue, ctypes, winreg…).
- Uso real: Jiahao es desarrollador Java/JSP en Windows 11. Extrae `.java` (y
  `.jsp`, `.css`, `.js`) de un repo git grande (Eclipse, ruta tipo
  `C:\git\quantumrepo\quantum\src`) a carpetas planas (`CopiaJAVA`…), los
  retoca allí y los devuelve con *Devolver al origen*. Tiene además una carpeta
  **Constante** (por defecto `ConstanteJAVA`) con ficheros de referencia
  copiados a mano que se queda vieja tras cada merge con master; la pone al día
  con *Actualizar carpeta*.
- Se trata como un producto con usuarios reales: versionado semántico,
  CHANGELOG, notas de versión con título, README de producto, todo en
  castellano de España **y** en inglés (salvo CHANGELOG y NOTAS_TECNICAS, solo
  en castellano).

### Mapa del código (versión 2.2.0)

| Zona | Dónde |
|---|---|
| Constantes, estados (`ESTADOS`, `ESTADOS_DEVOLVER`, `MARCABLES_DEVOLVER`, `EXPLICACION_DEVOLVER`) | líneas ~40–160 |
| `nombre_carpeta_destino()` (CopiaJAVA / CopiaMIXTO / CopiaTODO) | ~359 |
| Registro de orígenes y huellas: `leer_registro`, `escribir_registro_origenes`, `huella_fichero`, `copiar_con_huella` | ~523–600 |
| Análisis: `analizar_carpeta` (actualizar), `analizar_devolucion`, `estado_devolucion`, `cambios_sin_devolver` | ~678–915 |
| `Configuracion` (carga, migración, `guardar`, `VERSION_CONFIG = 4`) | ~1233 |
| Diálogos pequeños: `VentanaFiltros`, `VentanaElegirOrigen`, `DialogoOpciones` / `preguntar_opciones`, `AyudaEmergente` | ~1778–2730 |
| Ventanas grandes (hoy `tk.Toplevel`): `VentanaContenido` (Ver ficheros), `VentanaActualizar`, `VentanaDevolver`, `VentanaHistorial` | ~2022, 2146, 2731, 3459 |
| `Aplicacion(tk.Tk)`: pantalla principal, `_abrir_historial`, `_abrir_devolver`, `_abrir_actualizar`, `ultima_extraccion`, extracción en hilo (`_trabajo_copia`, `_cancelar_extraccion`) | ~3720–5460 |

Los números de línea son orientativos; búscalo por nombre.

### Lecciones técnicas ya aprendidas en este proyecto

- **Estabilidad del layout:** empaqueta los elementos fijos (sobre todo los
  botones de acción) *antes* que los bloques desplazables, para que nunca
  queden fuera de la ventana.
- **Bucles de `<Configure>`:** mostrar u ocultar una scrollbar dentro de un
  callback de `<Configure>` provoca bucles infinitos. Separa la actualización
  síncrona del `scrollregion` de la visibilidad de la scrollbar, que va
  diferida con `after()` y cancelando la tarea anterior.
- El tema oscuro pinta la barra de título con `ctypes` (`pintar_barra_titulo`)
  y lee el tema de Windows con `winreg` (`tema_de_windows`). Todo lo nuevo
  tiene que repintarse al cambiar de tema en caliente.
- Las rutas se comparan siempre con `normalizar_ruta()`.

---

## 2. Reglas de trabajo para Claude Code

1. **Autonomía total.** Jiahao no quiere que le preguntes durante el trabajo.
   Si algo de este plan es ambiguo, elige lo más razonable y coherente con el
   resto, **apúntalo como supuesto** y sigue. Solo se le pregunta una vez, al
   final (§9).
   - Excepción: cualquier acción que pueda borrar o sobrescribir ficheros
     suyos **fuera del repo** (sus proyectos, su `config.json`, su carpeta
     Constante). Eso no se hace nunca durante las pruebas: usa carpetas
     temporales.
2. **Rama:** trabaja en `release/3.0.0` (ya existe y contiene este plan).
3. **Commits:** un commit por bloque o subbloque con sentido propio, con
   mensajes en castellano y en el estilo del repo, por ejemplo
   `3.0.0 · Una sola ventana: pantallas con Volver`.
   - **Autor obligatorio:** `jiahaoye04 <jiahaoye0427@gmail.com>`. Configúralo
     en el repo local (`git config user.name` / `user.email`) antes del primer
     commit y comprueba con `git log` que sale así.
   - No añadas líneas `Co-Authored-By`.
   - **Nunca** subas `config.json`, `Extracciones guardadas/`, ficheros de
     registro, ni el `ExtraerFicheros.bat` con la ruta real de su Python (en el
     repo debe seguir el marcador `{your_location}`). Si el `.bat` local está
     modificado, déjalo sin commitear.
4. **Sin push hasta el final.** Todo queda en local hasta que Jiahao dé el
   «ok» final (§9).
5. **Sin dependencias nuevas.** Solo biblioteca estándar y compatible con
   Python 3.8.
6. **Estilo del código:** el que ya hay. Identificadores y comentarios en
   castellano. Los textos de la interfaz dentro del `.py` van **sin tildes ni
   ñ** («Ultima extraccion», «Anadir carpeta»), porque así está todo el fichero;
   mantén la coherencia. La documentación `.md` sí va con ortografía correcta.
7. **Un solo fichero `.py`.** No lo partas en módulos: la portabilidad (copiar
   un `.py` y un `.bat`) es una característica del producto.

---

## 3. Alcance de la 3.0.0

Es versión **mayor** según la definición del propio CHANGELOG («cambios que
alteran cómo funciona algo que ya existía»): las ventanas pasan a ser
pantallas, y extraer en una carpeta que ya existía deja de vaciarla.

| Bloque | Contenido |
|---|---|
| A | Una sola ventana: pantallas con «Volver» |
| B | Tabla de revisión común: orden por columnas y pestañas por grupos |
| C | Panel de diferencias lado a lado |
| D | Texto base de la extracción (para distinguir conflictos) |
| E | Nombre de la carpeta de extracción personalizable |
| F | Extraer encima de una carpeta que ya existía, sin vaciarla |
| G | Rama de git del origen |
| H | Recientes con cambios sin devolver |
| I | Menú contextual en las tablas |
| J | Atajos de teclado |
| K | Configuración v5 y migración |

Los supuestos que ya aceptó Jiahao van marcados **(acordado)**. El resto lo
decides tú y lo listas al final.

---

## 4. Especificación

### A. Una sola ventana con «Volver»

**Problema que resuelve:** con dos ventanas abiertas, al pinchar ExtractJ en la
barra de tareas Windows obliga a elegir cuál mostrar. Jiahao quiere **una
única ventana** en la barra de tareas y que un clic la abra directamente.

- `VentanaHistorial`, `VentanaActualizar`, `VentanaDevolver` y
  `VentanaContenido` (Ver ficheros) dejan de ser `tk.Toplevel` y pasan a ser
  **pantallas** (`ttk.Frame`) dentro de `Aplicacion`.
- **Navegación en pila:** abrir una pantalla la apila encima de la actual.
  **← Volver** (arriba a la izquierda, junto al título de la pantalla) cierra
  la actual, la destruye y vuelve a la anterior tal como estaba.
  - También se vuelve con `Esc` y `Alt+←` **(acordado)**.
  - Si se pide abrir una pantalla que ya está en la pila, no se duplica: se
    vuelve a esa (y se le pasan los parámetros nuevos, como hoy hace
    `_abrir_devolver` con una ventana ya abierta).
  - La pantalla principal no se destruye nunca: solo se oculta. Su estado
    (líneas, favoritos, scroll) sigue igual al volver.
- **Tamaño:** cada pantalla recuerda su tamaño (en `config.json`) y la ventana
  se ajusta al entrar. La principal recupera su altura dinámica al volver
  **(acordado)**. Respeta los `minsize` actuales de cada ventana.
- **Trabajo en curso:**
  - Si sales de una pantalla mientras analiza, el análisis se cancela y sus
    resultados se descartan sin errores (el hilo comprueba un flag y la cola
    deja de leerse) **(acordado)**.
  - Mientras se extrae, la navegación está desactivada **(acordado)**.
- **Siguen siendo ventanitas modales** (`transient` + `grab_set`, sin entrada
  en la barra de tareas): `VentanaFiltros`, `VentanaElegirOrigen`,
  `DialogoOpciones`, el diálogo de nombre de favorito, los `messagebox` y el
  diálogo nuevo de colisiones del bloque F **(acordado)**.
- Todos los accesos actuales siguen funcionando, ahora apilando pantallas:
  botones de la cabecera, «↻» de Recientes → Actualizar, «Deshacer
  devolución» desde Historial, aviso «Devolver primero…» antes de extraer.
- El título de la ventana refleja la pantalla («Extraer Ficheros - Devolver al
  origen»).
- **Criterio de aceptación:** en ningún flujo aparece una segunda entrada de
  ExtractJ en la barra de tareas.

### B. Tabla de revisión común (Devolver y Actualizar)

Las dos pantallas tienen hoy tablas casi iguales. Extrae un componente común
(p. ej. `TablaRevision`) que usen las dos y que integre B, C, I.

**Orden por columnas**
- Clic en la cabecera: ordena; otro clic: invierte. Una flecha `▲`/`▼` en la
  cabecera indica la columna activa.
- Columnas ordenables: Devolver → Fichero, Carpeta, Estado, Original.
  Actualizar → Fichero, Estado, Encontrado por, Original. La columna de la
  casilla no se ordena.
- **Estado se ordena por importancia, no alfabéticamente (acordado):**
  Conflicto → Cambiado → Sin referencia → Varios candidatos → No encontrado →
  Error al leer → Devuelto/Actualizado → Cambió el original → No registrado →
  Igual. Desempate: por fichero.
- El texto se ordena sin distinguir mayúsculas ni tildes.
- El orden se mantiene al cambiar de pestaña y al volver a analizar, y se
  guarda en `config.json` por pantalla **(acordado)**.

**Pestañas por grupos (acordado)**, cada una con su contador; las vacías se ven
con 0 en gris, pero no se ocultan:

| Devolver | Estados |
|---|---|
| Todos | todos |
| Marcados | los que tienen la casilla marcada |
| Para devolver | Cambiado, Conflicto, Sin referencia |
| Devueltos | Devuelto |
| Sin cambios | Igual, Cambió el original, No registrado |
| Problemas | Varios candidatos, No encontrado, Error al leer |

| Actualizar | Estados |
|---|---|
| Todos | todos |
| Marcados | marcados |
| Para actualizar | Cambiado |
| Actualizados | Actualizado |
| Sin cambios | Igual |
| Problemas | Varios candidatos, No encontrado, Error al leer |

- *Marcar cambiados* y *Ninguno* actúan solo sobre lo visible en la pestaña.
  *Devolver marcados* / *Actualizar marcados* actúan sobre **todos** los
  marcados, se vean o no; la pestaña *Marcados* sirve para revisarlos
  **(acordado)**.
- Los contadores se actualizan al marcar o desmarcar y después de aplicar.

### C. Panel de diferencias

- **Debajo de la tabla, en la misma pantalla, plegable** (estado plegado o
  desplegado guardado en config) **(acordado)**. El reparto de alto entre
  tabla y panel se puede ajustar (p. ej. `ttk.PanedWindow` vertical).
- Al seleccionar un fichero se muestra **lado a lado (acordado)**: original a
  la izquierda y copia a la derecha, en dos `tk.Text` de solo lectura con
  fuente monoespaciada.
  - Números de línea en cada lado.
  - Líneas borradas en rojo suave, añadidas en verde suave y cambiadas en
    ámbar. Huecos (líneas que solo existen en un lado) en gris.
  - **Dentro de una línea cambiada se resaltan los trozos que cambian
    (acordado)**, con un segundo nivel de color.
  - Colores para tema claro y oscuro, que se repintan en caliente.
  - **Scroll sincronizado** vertical y horizontal entre los dos lados.
  - Cabecera del panel con el resumen: «+12 −4 · 3 bloques».
  - `Alt+↓` / `Alt+↑`: siguiente o anterior bloque de cambios **(acordado)**.
- Usa `difflib.SequenceMatcher` para alinear las líneas (y `get_opcodes()`
  para construir las filas lado a lado). Para el detalle dentro de la línea,
  `SequenceMatcher` a nivel de carácter o de palabra en las parejas
  `replace`.
- Casilla **«Ignorar espacios y finales de línea»**, marcada por defecto
  **(acordado)**. Normaliza CRLF/LF, espacios finales y espacios repetidos
  antes de comparar.
  - Si con la casilla marcada no queda ninguna diferencia, el panel lo dice
    claramente: «Solo cambian espacios o finales de línea» (habitual en
    Windows con ficheros que salen como *Cambiado*).
- Lectura: primero UTF-8 (con o sin BOM) y, si falla, cp1252 **(acordado)**.
- Binario (hay bytes NUL en los primeros 8 KB o no se puede decodificar):
  «Fichero binario: no se puede comparar».
- Más de 2 MB: no compara automáticamente y muestra el botón *Comparar
  igualmente* **(acordado)**. Calcula las diferencias en un hilo para no
  congelar la interfaz y descarta el resultado si entretanto se ha
  seleccionado otro fichero.
- **Selector de comparación para Conflicto (acordado):**
  1. *Copia vs original actual* (por defecto).
  2. *Lo que cambiaste tú*: base → copia.
  3. *Lo que cambió el original*: base → original.
  Sin texto base (bloque D) solo está disponible la 1; las otras dos aparecen
  desactivadas, con un tooltip que explica por qué.
- En los estados sin original (No encontrado, No registrado) el panel muestra
  el motivo, no un diff vacío.
- En Actualizar, la izquierda es el original (lo que va a entrar) y la derecha
  la copia (lo que se va a sobrescribir).

### D. Texto base de la extracción

- Al extraer se guarda, en la carpeta de extracción, `_base_extractj.zip`
  (`zipfile`, `ZIP_DEFLATED`) con el contenido de cada fichero de **texto**
  tal como se extrajo. La clave de cada entrada es su nombre en la carpeta de
  copias **(acordado)**.
  - Ni binarios ni ficheros de más de 2 MB.
  - Se escribe de forma atómica (a un temporal y luego se renombra).
- Se actualiza cuando cambia la referencia:
  - Después de **Devolver**: base = contenido devuelto.
  - Después de **Actualizar**: base = nuevo contenido del original.
  - Al **extraer encima** (bloque F): se fusionan las entradas y se conservan
    las de los ficheros no tocados.
- Las **copias guardadas** también lo llevan.
- Añádelo a `.gitignore` junto a los otros ficheros de registro.
- Las carpetas de antes de la 3.0 y la Constante sin extracción no tienen base:
  todo funciona igual, salvo el selector de C, que queda limitado.

### E. Nombre de la carpeta de extracción personalizable

**Problema que resuelve:** hoy el nombre es fijo (`CopiaJAVA`, `CopiaMIXTO`,
`CopiaTODO`). Si Jiahao elige como destino su `ConstanteJAVA`, le sale
`ConstanteJAVA\CopiaJAVA`, y él quiere extraer directamente en `ConstanteJAVA`.

- Campo nuevo **«Nombre de carpeta»** junto a *Destino* **(acordado)**.
  - Vacío = automático, como ahora. Dentro del campo vacío se ve en gris el
    nombre automático que saldría: `CopiaJAVA (automatico)`.
  - Acepta `{EXT}`, que se sustituye por lo mismo que hoy va detrás de «Copia»
    (`JAVA`, `MIXTO`, `TODO`). Ejemplo: `Constante{EXT}` → `ConstanteJAVA`
    **(acordado)**.
  - Validación: sin caracteres prohibidos de Windows (`\ / : * ? " < > |`), sin
    subrutas, sin `.`/`..`, sin nombres reservados (`CON`, `NUL`, `COM1`…), sin
    espacios ni puntos al final. El error se muestra en línea, no con un
    `messagebox` al escribir.
- La etiqueta «Se creara: …» (`_refrescar_destino_final`) refleja el nombre
  real y dice si la carpeta **ya existe** (y si se va a vaciar o a copiar
  encima, según F).
- **Se guarda en favoritos y recientes** y cuenta para encender la estrella
  (forma parte de la identidad completa, como los filtros) **(acordado)**.
  Cargar un favorito rellena el campo.
- Todo lo que calcula «la carpeta de la extracción» debe usar el nombre real:
  `ultima_extraccion`, Recientes, historial, aviso de cambios sin devolver,
  bloque H…

### F. Extraer encima de una carpeta que ya existía

**Hoy:** la carpeta destino se vacía entera (`rmtree`) antes de copiar. Con E
eso sería peligroso, porque podría borrar la Constante hecha a mano.

**Regla nueva:**
- **Carpeta creada por ExtractJ** → se vacía como hoy.
- **Carpeta que ya existía** → **no se borra nada (acordado):**
  - Los ficheros nuevos se copian sin más.
  - Lo que ya había y no viene en la extracción se queda.
  - Para los **nombres que coinciden**, se pregunta antes de copiar con un
    diálogo modal: *Sustituir / Mantener el existente / Cancelar extracción*,
    más la casilla **«Aplicar a los N restantes»**. El diálogo muestra el
    nombre, la fecha y el tamaño de los dos ficheros **(acordado)**.
  - Si el fichero es idéntico (misma huella), se salta sin preguntar y se
    cuenta en el resumen.
  - La versión sustituida se guarda en copias guardadas (almacén, con el
    marcador de seguridad, como hace Actualizar), así que se puede recuperar.
- **Cómo se sabe si la creó ExtractJ (acordado; es importante):** después de
  extraer encima de `ConstanteJAVA`, la carpeta ya tiene registro. Si solo se
  mirara eso, la siguiente extracción la vaciaría. Por eso el registro
  `_origenes_extractj.json` guarda un campo nuevo, por ejemplo
  `"carpeta_preexistente": true`, que se fija en la **primera** extracción
  sobre una carpeta que ya existía y no se quita nunca.
  - Carpeta existente sin registro → preexistente.
  - Registro antiguo sin el campo → creada por ExtractJ. Hasta la 2.2 toda
    carpeta con registro había sido vaciada y creada por el programa.
- **Las colisiones se detectan antes de lanzar el hilo de copia**, porque los
  diálogos tienen que ir en el hilo de la interfaz. El hilo recibe un plan ya
  decidido (copiar, sustituir u omitir cada fichero).
- **Cancelar a medias en modo «encima»:** no se puede borrar la carpeta.
  Se borran solo los ficheros creados en esta extracción, se restauran los
  sustituidos desde su copia de seguridad, y el registro y la base vuelven a
  como estaban. Pruébalo.
- El registro y la base se **fusionan**: se conservan las entradas de los
  ficheros que no se han tocado.
- El aviso de 2.2 «hay cambios sin devolver: Devolver primero / Extraer
  igualmente / Cancelar» sigue funcionando en los dos modos.
- La colisión de nombres dentro de una misma extracción (`nombre_unico`) se
  mantiene como está.
- Efecto buscado: si Jiahao extrae en `ConstanteJAVA`, su Constante gana
  registro, base y rama, y *Devolver al origen* funciona con ella al completo.

### G. Rama de git del origen

- **Sin dependencias:** desde la raíz de cada origen, sube por los directorios
  hasta encontrar `.git`.
  - Si es una carpeta, se lee `.git/HEAD`.
  - Si es un fichero (worktrees y submódulos), se lee `gitdir: …` y luego su
    `HEAD`.
  - `ref: refs/heads/<rama>` → `<rama>`. HEAD separado → SHA corto
    («separado en 1a2b3c4»).
  - Sin repo → no hay rama, y no se muestra nada.
  - Cachea el resultado por raíz durante cada operación.
- **Al extraer**, se guarda en el registro la rama de cada raíz de origen, y
  también en la entrada del historial.
- **En Devolver:**
  - Para cada fichero con rama registrada, si la rama actual del repo de su
    original es distinta, aparece una **franja de aviso** sobre la tabla:
    «Extrajiste en `feature/x` y ahora el repo está en `master`».
  - La línea de explicación del fichero seleccionado también lo dice.
  - Al pulsar *Devolver marcados* con algún marcado en otra rama, sale una
    confirmación explícita antes de sobrescribir nada.
- **En Actualizar:** la misma franja, solo informativa.
- La rama se muestra en la entrada del historial de extracciones.

### H. Recientes con cambios sin devolver

- En cada reciente cuya carpeta de extracción tenga cambios sin devolver
  aparece una marca **`✎ N`**, donde N son los ficheros cambiados. Usa la
  función que ya existe, `cambios_sin_devolver()`.
- **Clic en la marca** → pantalla Devolver con esa carpeta, que se analiza
  directamente.
- Se calcula en un hilo en segundo plano:
  - Al arrancar.
  - Al volver a la pantalla principal desde Devolver o Actualizar.
  - Después de extraer.
  - Nunca bloquea la interfaz.
  - Cachea por carpeta usando la fecha de modificación más reciente de sus
    ficheros.
- Sin registro con huellas → sin marca.
- Tooltip: «3 ficheros cambiados sin devolver en CopiaJAVA».

### I. Menú contextual

Clic derecho sobre una fila (primero la selecciona) en las tablas de Devolver,
Actualizar, Ver ficheros e Historial (donde tenga sentido):

- *Abrir copia*
- *Abrir original*
- *Mostrar copia en la carpeta*
- *Mostrar original en la carpeta*: `explorer /select,"ruta"` mediante
  `subprocess`, con `abrir_carpeta()` como alternativa
- *Copiar ruta de la copia*
- *Copiar ruta del original*

Las opciones que no aplican (fila sin original, fichero que ya no existe) salen
desactivadas, no ocultas. El menú respeta el tema claro u oscuro.

### J. Atajos de teclado

| Atajo | Acción | Dónde |
|---|---|---|
| `Ctrl+Enter` | Extraer | pantalla principal |
| `Ctrl+H` | Historial | global |
| `Ctrl+D` | Devolver al origen | global |
| `Ctrl+U` | Actualizar carpeta | global |
| `Esc`, `Alt+←` | Volver | cualquier pantalla menos la principal |
| `Alt+↓` / `Alt+↑` | Cambio siguiente o anterior | panel de diferencias |
| `Espacio` | Marcar o desmarcar la fila | tablas (ya existe) |

- **Ojo:** en Tk, `Ctrl+H` dentro de un `Entry` borra un carácter
  (retroceso). El atajo global debe ganar y devolver `"break"` sin romper la
  escritura normal. Pruébalo con el foco en un campo.
- Mientras hay un diálogo modal abierto o se está extrayendo, los atajos de
  navegación no hacen nada.
- Los atajos se muestran en los tooltips de sus botones (`AyudaEmergente`).

### K. Configuración v5

- `VERSION_CONFIG` pasa de 4 a 5, con una migración automática y silenciosa
  como las anteriores:
  - Las entradas de favoritos y recientes ganan `nombre_carpeta: ""`.
  - Bloque nuevo de preferencias de interfaz: orden de cada tabla, panel de
    diferencias plegado o no, «ignorar espacios», tamaño de cada pantalla.
- Un `config.json` de la 2.x se abre sin errores y sin perder nada. Pruébalo
  con un config v4 de ejemplo.

---

## 5. Orden de implementación recomendado

1. **K** (estructura de config) y **A** (pantallas). Es la base, y todo lo
   demás se construye ya dentro de pantallas.
2. **B** (tabla común), aplicada a Devolver y Actualizar.
3. **D** (base) y después **C** (panel de diferencias).
4. **E** (nombre) y después **F** (extraer encima).
5. **G** (rama), **H** (Recientes), **I** (menú) y **J** (atajos).
6. Pruebas completas, documentación y entrega.

Haz commit al terminar cada paso, con las pruebas del paso pasando.

---

## 6. Pruebas

- **Pruebas automáticas** en `tests/` con `unittest` de la biblioteca
  estándar. Se lanzan con `python -m unittest` desde la raíz. Deben cubrir
  como mínimo:
  - Construcción de las filas lado a lado y del resaltado dentro de la línea,
    con «ignorar espacios» y sin él.
  - Detección de binarios y lectura UTF-8 → cp1252.
  - Claves de orden, incluida la prioridad de estados.
  - Agrupación de las pestañas.
  - Validación del nombre de carpeta y sustitución de `{EXT}`.
  - Plan de extracción encima de una carpeta: colisiones, idénticos y el
    campo `carpeta_preexistente`.
  - Cancelación en modo «encima» con restauración.
  - Lectura de `.git/HEAD`: rama, HEAD separado y `.git` como fichero.
  - Escritura, lectura y fusión de `_base_extractj.zip`.
  - Migración de config v4 → v5.
- **Aislamiento:** `directorio_programa()` es la carpeta del script, así que
  las pruebas **copian el `.py` a un directorio temporal** o redirigen la
  configuración. Nunca deben tocar el `config.json` real de Jiahao ni sus
  carpetas.
- **Prueba de humo de la interfaz:** un script que crea `Aplicacion` con un
  config temporal, recorre todas las pantallas (entrar y volver), abre el
  panel de diferencias con ficheros de ejemplo y cambia de tema en caliente,
  todo con `update()` y sin `mainloop`. Comprueba que no salta ninguna
  excepción y que solo existe una ventana de nivel superior, salvo los
  diálogos modales. Lánzalo con `python`, no con `pythonw`, para ver los
  errores.
- **Python en su Windows:** el alias de Microsoft Store puede tapar a
  `python` en el PATH. Prueba con `py -3` y, si no funciona, busca el
  ejecutable real (normalmente `%LOCALAPPDATA%\Python\bin\python.exe`).
- Compatibilidad con 3.8: nada de `match`, ni de `list[str]` en anotaciones
  evaluadas, ni de `str.removeprefix`, etc.

---

## 7. Documentación de la versión

Sigue al pie de la letra el formato de las versiones anteriores:

- **`ExtraerFicheros.py`:** `VERSION = "3.0.0"`.
- **`CHANGELOG.md`:** entrada `## [3.0.0] — AAAA-MM-DD · «Título»` con
  *Añadido / Cambiado / Corregido*. Marca con ⚠️ los cambios de
  comportamiento: las ventanas pasan a ser pantallas, y extraer encima de una
  carpeta que ya existía ya no la vacía. Añade también los enlaces del final.
- **Notas de versión** `docs/notas-de-version/3.0.0.md` y `3.0.0.en.md`, con
  el mismo esquema que la 2.2.0: tabla de cabecera, «Lo más destacado» con la
  cita inicial, secciones por función y «Cómo actualizar». Actualiza también
  el índice `docs/notas-de-version/README.md` y su versión en inglés.
  - Título: propón uno en la línea de «Siempre al día» y «De vuelta a casa».
    Idea de partida: «Todo a la vista».
- **`README.md` y `README.en.md`:**
  - Badge de versión.
  - Bloque «Novedades de la 3.0».
  - Secciones de uso actualizadas: pantallas y Volver, nombre de carpeta,
    extraer encima, panel de diferencias, rama, atajos (con una tabla).
- **`docs/NOTAS_TECNICAS.md`** (solo en castellano): entrada 3.0.0 con las
  decisiones técnicas y los supuestos que hayas tomado. Pasa aquí lo que siga
  siendo útil de este plan.
- **`.gitignore`:** añade `_base_extractj.zip`.

---

## 8. Lo que NO entra en la 3.0.0 (queda para la 3.1.0)

Ya está acordado, pero va en otra versión para no hinchar esta. **No lo
implementes ahora**; apúntalo en «Pendiente / posibles mejoras» de
NOTAS_TECNICAS:

1. **Aviso de Constante desactualizada:** al abrir, comprobar en segundo plano
   las huellas de la Constante frente a sus originales. Si hay cambios, sale
   una franja «5 ficheros de ConstanteJAVA han cambiado en el original →
   Actualizar».
2. **Exportar cambios como `.patch`:** diff unificado (`difflib.unified_diff`)
   de los ficheros marcados en Devolver, que se pueda aplicar con
   `git apply`.

Ideas que se han **descartado** a propósito: commits, ramas o historial de
versiones propios dentro de ExtractJ. Eso ya lo hace git, y metérselo haría el
programa pesado.

---

## 9. Entrega final (la única vez que se habla con Jiahao)

1. Con todo terminado y las pruebas pasando, prepara la rama:
   - Pasa a NOTAS_TECNICAS lo que siga siendo útil de este plan y **borra
     `docs/PLAN_3.0.md`** en un último commit.
   - Comprueba con `git log` que todos los commits van con el autor correcto.
   - Comprueba con `git status` que no se cuela nada personal.
2. Envíale a Jiahao **un solo mensaje** con:
   - Un resumen de lo que trae la 3.0.0, corto y en su idioma.
   - La lista de **supuestos** que has decidido tú.
   - El resultado de las pruebas.
   - **Cómo probarlo en 3–5 pasos** en su Windows, con un proyecto real,
     empezando por una extracción nueva.
   - La pregunta: «¿Lo subo?».
3. Si responde que sí:
   - `git push -u origin release/3.0.0`.
   - Abre un PR a `main` titulado «3.0.0 «Título»» con un cuerpo de notas de
     versión y fusiónalo (`gh pr create` y `gh pr merge --merge`).
   - **Releases y tags**, con `gh release create`, en este orden para que la
     3.0.0 quede como *Latest*:
     - `v2.1.0` → commit `4d6d65b` · «Siempre al día».
     - `v2.1.1` → commit `af4c19e`.
     - `v2.2.0` → commit `4a7d2fd` · «De vuelta a casa».
     - `v3.0.0` → commit de la fusión en `main`.

     Siguen pendientes desde la 2.1.0 y los enlaces del CHANGELOG dan 404 sin
     ellos. El texto de cada una sale de su sección del CHANGELOG más un
     enlace a sus notas de versión. Si `gh` no tiene permiso para crearlas,
     díselo y déjale los textos preparados en un fichero.
   - Comprueba que `main` tiene `VERSION = "3.0.0"` y que los enlaces del
     CHANGELOG responden.
4. Si pide cambios: arréglalos en la misma rama, vuelve a pasar las pruebas y
   repite el punto 2.
