# Registro de cambios

Todos los cambios relevantes de ExtractJ, de la versión más nueva a la más
antigua.

El formato sigue [Keep a Changelog](https://keepachangelog.com/es-ES/1.1.0/) y
las versiones siguen [Versionado Semántico](https://semver.org/lang/es/):

- **Mayor** (`2.0.0`): cambios que alteran cómo funciona algo que ya existía.
- **Menor** (`2.1.0`): funciones nuevas; lo anterior sigue igual.
- **Parche** (`2.0.1`): correcciones.

Las notas completas de cada versión, con el detalle de cada novedad, están en
[`docs/notas-de-version/`](docs/notas-de-version/).
Las decisiones técnicas, en [`docs/NOTAS_TECNICAS.md`](docs/NOTAS_TECNICAS.md).

---

## [4.4.0] — 2026-12-24 · «A dos columnas»

[Notas de la versión completas →](docs/notas-de-version/4.4.0.md)

### Añadido

- **Diferencias «En línea»**: un solo texto, con lo borrado y, debajo, lo añadido. Con el
  botón **En línea / Lado a lado** se cambia de una vista a otra, y se recuerda.
- **Elegir entre varias copias del mismo fichero**: si van al mismo original, salen juntas
  («Cupon.java · 2 copias, elige una»), cada una con su carpeta y su fecha. Elegir una quita
  las demás, y el panel las compara con el original o entre ellas.
- **Estado *No elegida***: al devolver la elegida, las otras pasan a *Sin cambios* y dejan de
  avisar. **No se tocan ni se borran**, y si las editas vuelven a contar. Se recuperan con
  clic derecho → *Volver a tener en cuenta*, o al deshacer la devolución.
- **Estado *Creado***, para lo que no estaba en el origen y se ha creado al devolver. El
  historial también dice cuántos son.

### Cambiado

- ⚠️ ***Devolver al origen* y *Actualizar carpeta* pasan a dos columnas**: la lista a la
  izquierda y las diferencias a la derecha, a toda la altura. Con la ventana de serie se ven
  10 ficheros y 26 líneas donde antes cabían 4 y 7. En una ventana estrecha siguen una encima
  de la otra.
- ⚠️ **Las diferencias se abren «En línea»**. Lado a lado está a un clic.
- ⚠️ Cada fichero va en dos renglones, sin cabeceras: se ordena desde el menú *Por estado*.
  Las columnas vuelven al ensanchar la lista.
- Las carpetas son etiquetas en una sola línea, y se suman desde el menú **Añadir**.
- *Devolver* sigue adelante aunque quede algún fichero con varias copias sin elegir, y lo
  dice al terminar.
- ⚠️ `config.json` pasa al formato 10 y el registro de cada carpeta de copias, al 5. Los de
  antes se convierten solos. Si vuelves a la 4.3, las copias no elegidas salen otra vez como
  pendientes.

### Corregido

- Al vaciar una carpeta de copias, no se avisaba de un fichero nuevo al que se le había
  elegido original si aún no se había devuelto.
- Al deshacer una devolución desde el *Historial*, dos copias distintas del mismo original
  podían quedar marcadas a la vez en *Devolver al origen*.
- Con la pantalla ampliada (125 %, 150 %…), encima de la cabecera de la tabla asomaba un píxel
  de la fila de debajo.

## [4.3.0] — 2026-12-22 · «Lo que has cambiado»

[Notas de la versión completas →](docs/notas-de-version/4.3.0.md)

### Añadido

- **Qué ha cambiado en cada original**: en *Devueltos*, el panel compara el original de
  antes con el de ahora. Solo se ven las líneas cambiadas y tres alrededor; el resto se
  pliega y se despliega al pulsarlo.
- **Aviso de Constante desactualizada**: si han cambiado los originales de tu carpeta
  Constante, una franja en *Extraer* lo dice y lleva a *Actualizar carpeta* con ella ya
  analizada. Con workspaces, se miran los del activo. Cerrada, no vuelve hasta que cambie
  algo más.
- **Ignorar en *Actualizar carpeta***, con selección múltiple y recuerdo entre sesiones.
  Cada pantalla tiene su lista, y en *Ajustes* se ve de cuál es cada fichero.
- **Elegir carpeta para varios ficheros a la vez** en *Devolver al origen*. El que ya
  exista allí se compara; los demás se crean al devolver.

### Cambiado

- ⚠️ **Al terminar de devolver, la tabla pasa sola a *Devueltos***, con el primer fichero
  seleccionado. Antes se quedaba en la misma pestaña, y ahí se comparaban la copia y el
  original, que ya eran iguales.
- ⚠️ ***Actualizar carpeta* ya no exige carpetas de búsqueda** si todas las marcadas tienen
  registro de una extracción o una actualización. Tampoco se para si alguna de las
  configuradas no existe: busca en las demás.
- ⚠️ El formato de `config.json` pasa al 9. El 8 se convierte solo, y lo que tenías
  ignorado sigue siéndolo en *Devolver*. Si vuelves a la 4.2 y guarda, lo ignorado en
  *Actualizar carpeta* se pierde.
- Al elegir un original o una carpeta para un fichero ignorado, deja de estarlo.

### Corregido

- Si en la copia cambiaba la codificación que declara el fichero, el original quedaba en la
  que hubiera usado el editor, y podía decir una y llevar otra. Ahora se escribe en la que
  declara.
- Añadir una etiqueta de JSP a una página con `<meta charset>` se tomaba por un cambio de
  codificación, y el original pasaba entero a UTF-8.
- Dos copias distintas del mismo original podían quedar marcadas las dos tras elegirles
  carpeta. No se perdía nada: se paraban al devolver.
- *Actualizar* daba por editada una copia borrada después de analizar, y avisaba de que no
  se podía guardar.

## [4.2.0] — 2026-12-22 · «Cada rama, su sitio»

[Notas de la versión completas →](docs/notas-de-version/4.2.0.md)

### Añadido

- **Workspaces**: si trabajas en varias ramas a la vez, cada una en su carpeta,
  ExtractJ las encuentra solo (`git worktree`) y se elige la activa arriba del menú.
  Los favoritos, lo escrito en *Extraer* y las carpetas de búsqueda pasan a ella. Con
  una sola no aparece nada nuevo. Los clones aparte se añaden en **Ajustes →
  Workspaces**, donde también se les cambia el nombre.
- **Una carpeta de copias por workspace** y la marca `{WS}` para los nombres propios.
  Si la carpeta de destino tiene copias de otro workspace, se pregunta antes de
  tocarla.
- **«Devolver a»**: cada copia vuelve al workspace del que salió. Si las hay de otro,
  un interruptor permite llevarlas al activo, comparándolo todo de nuevo.
- Estado **Su workspace ya no existe** para las copias de un worktree borrado. No se
  crean carpetas en su antigua ruta.
- **Usar esta carpeta**: extraer en la propia carpeta de destino, sin crear otra
  dentro. Los favoritos guardan el modo y su carpeta.
- Si la carpeta de destino no existe pero la de encima sí, se ofrece crearla.
- Estado **Solo cambia el formato** y el ajuste **Respetar la codificación y los
  saltos de línea del original**, encendido de serie.
- **Aviso cuando varias copias distintas van al mismo original**: ninguna se marca
  sola ni se devuelve hasta que eliges cuál.
- **Aviso al actualizar copias editadas** que no has devuelto.
- **Logo propio** en la ventana, la barra de tareas, `ExtractJ.exe` y *Ajustes*. La
  aplicación tiene su botón en la barra de tareas, sin juntarse con Python.

### Cambiado

- ⚠️ **Al devolver se respeta el formato del original**: su codificación, su BOM y sus
  saltos de línea. La copia queda con los mismos bytes. Antes se copiaba tal cual, y
  un editor que guardase en UTF-8 cambiaba el fichero entero.
- ⚠️ **Si la carpeta elegida ya se llama como la que se iba a crear, se usa esa.**
  Antes salía `abc\abc`.
- ⚠️ **Fuera del workspace principal, la carpeta automática lleva su nombre detrás**:
  `CopiaJAVA-feature`.
- ⚠️ El formato de `config.json` pasa al 8, y el de `_origenes_extractj.json`, al 4.
  Los anteriores se convierten solos. Si vuelves a la 4.1 y guarda, se pierden los
  nombres de los workspaces, los clones añadidos y cuál era el activo.
- *Deshacer devolución* deja el registro de la carpeta como estaba, y la copia
  recupera los bytes que tenía.

### Corregido

- Dos copias del mismo original, devueltas a la vez, se machacaban: quedaba solo la
  segunda y la primera figuraba como devuelta.
- *Actualizar* daba por buena una copia editada después de analizar. *Devolver* ya no
  la veía como cambiada y la siguiente extracción podía vaciarla sin avisar.
- Los avisos largos se cortaban y salía una barra de desplazamiento.

## [4.1.0] — 2026-12-15 · «Nada se queda fuera»

[Notas de la versión completas →](docs/notas-de-version/4.1.0.md)

### Añadido

- **Devolución forzada**: un fichero que no está en el origen pero cuyo sitio se
  conoce (por el registro, por su `package` o porque eliges la carpeta) sale como
  *No está en el origen*. Si lo marcas, al devolver se crea allí. Si faltan
  carpetas, ExtractJ las enseña y pide permiso antes de crearlas.
- **Deshacer una devolución forzada** borra el fichero creado y las carpetas que
  creó, si han quedado vacías.
- **Ignorar problemas**: con clic derecho o con el botón *Ignorar*, uno o varios a
  la vez. Se recuerdan en las extracciones siguientes y se gestionan en **Ajustes →
  Ficheros ignorados**.
- **Selección múltiple** en la tabla de *Devolver*: `Ctrl`+clic, `Mayús`+clic,
  `Mayús`+flechas y `Ctrl+A`.
- **Carpetas con casilla** en *Devolver* y en *Actualizar*: la lista se guarda y
  las desmarcadas se quedan en ella sin analizarse ni tocarse.
- **Actualizar varias carpetas a la vez**, con la columna *Carpeta* en la tabla.
- Un fichero sin original que no es `.java` se puede ubicar con **Elegir
  carpeta…**.

### Cambiado

- ⚠️ **Lo que no viene de la extracción ya no se ignora solo.** *No registrado*
  pasa de *Sin cambios* a *Problemas*, y un `.java` nuevo se busca por su
  `package`: si existe en el origen, se compara; si no, se puede crear.
- ⚠️ Un original **registrado que ya no existe** pasa de *No encontrado* a *No está
  en el origen*, y se puede volver a crear o elegir dónde está ahora.
- ⚠️ ***Actualizar carpeta* cambia los campos «Dentro de» y «Nombre» por una lista
  de carpetas**, como la de *Devolver*. La Constante se sigue configurando en
  *Ajustes* y es la primera carpeta de la lista.
- Entrar desde un reciente deja esa carpeta como la única marcada. Las demás
  siguen en la lista.
- El formato de `config.json` pasa al 7 (`carpetas_devolver`,
  `carpetas_actualizar` e `ignorados`). El 6 se convierte solo.

## [4.0.0] — 2026-12-07 · «Interfaz nueva»

[Notas de la versión completas →](docs/notas-de-version/4.0.0.md)

### Añadido

- **Temas**: Medianoche, Sakura, Bosque, Terminal, Café y Alto contraste, además
  de Sistema, Claro y Oscuro.
- **Mi tema**, creado desde un color, desde el color de Windows o al azar con
  **Sorpréndeme**. Los textos se leen bien sea cual sea el color.
- **`ExtractJ.exe`**, que no necesita Python. Se adjunta a cada versión en
  `ExtractJ-X.Y.Z-windows.zip`.
- **Sección Ajustes**, con enlaces desde donde se usa cada ajuste.
- La búsqueda de ficheros antes de copiar ya **se puede cancelar** y no bloquea la
  ventana.
- `Enter` en las tablas de *Devolver* y *Actualizar* hace lo mismo que el doble
  clic.
- La ventana recuerda su posición, y también si estaba maximizada.

### Cambiado

- ⚠️ **Interfaz nueva**, con el estilo de Windows 11: un menú lateral lleva a
  *Extraer*, *Devolver al origen*, *Actualizar carpeta*, *Historial* y *Ajustes*.
  Cada sección se queda como la dejaste, y los avisos salen dentro de la ventana.
- ⚠️ **Desde el código hacen falta Python 3.11 o posterior y `pywebview`.** Antes
  bastaba con Python 3.8. La ventana usa Microsoft Edge WebView2, que viene con
  Windows 11.
- ⚠️ **Cambian los ficheros del programa.** `ExtraerFicheros.py` y
  `ExtraerFicheros.bat` pasan a ser `ExtractJ.pyw`, `ExtractJ.bat` y la carpeta
  `extractj`. La ventana se llama **ExtractJ**, y no *Extraer Ficheros*.
- ⚠️ **Los ajustes están reunidos en *Ajustes***: tema, recientes, copias
  guardadas, días y número de copias de seguridad, carpetas de búsqueda y carpeta
  Constante.
- **← Volver** sale solo cuando una sección te lleva a otra, no al usar el menú.
- Las coincidencias de nombre al extraer encima se preguntan todas seguidas, antes
  de copiar nada.
- Bajar el número de recientes o de copias pide confirmación si va a borrar copias
  guardadas.
- El historial se busca sin distinguir tildes.
- El formato de `config.json` pasa al 6. Los anteriores se convierten solos. Los
  registros y las copias guardadas no cambian.

### Corregido

- Las copias guardadas de ficheros de solo lectura no se podían borrar, y la
  limpieza automática se quedaba a medias.
- *Actualizar marcados* escribía en la carpeta que hubiera en el campo, aunque no
  fuera la analizada. Ahora usa siempre la analizada.
- Si una devolución fallaba a medio escribir un fichero, ese fichero no se podía
  deshacer.
- Después de deshacer una devolución, sus ficheros seguían como *Devuelto* en
  *Devolver al origen*. Ahora vuelven a *Cambiado*.
- Un `config.json` ilegible se aparta como `config.estropeado.json`, en vez de
  perderse al guardar.

### Eliminado

- La interfaz en `tkinter`, con `ExtraerFicheros.py` y `ExtraerFicheros.bat`.
- El tamaño de ventana distinto para cada pantalla: ahora hay uno solo.

---

## [3.0.0] — 2026-12-07 · «Todo a la vista»

[Notas de la versión completas →](docs/notas-de-version/3.0.0.md)

### Añadido

- **Panel de diferencias** en *Devolver al origen* y *Actualizar carpeta*:
  original y copia lado a lado, con los cambios resaltados también dentro de
  cada línea, números de línea y desplazamiento a la vez. Se puede plegar.
  - Casilla **Ignorar espacios y finales de línea**, marcada de fábrica.
  - En los conflictos se puede ver por separado **lo que cambiaste tú** y
    **lo que cambió el original**.
- **Texto de partida** de cada extracción, en `_base_extractj.zip`. Es lo que
  permite separar los dos lados de un conflicto.
- **Orden por columnas y pestañas** en las tablas de *Devolver* y *Actualizar*.
  *Estado* se ordena por importancia.
- **Nombre de carpeta** a tu gusto, con `{EXT}` para el tipo:
  `Constante{EXT}` → `ConstanteJAVA`. Se guarda en favoritos y recientes.
- **Extraer encima** de una carpeta que ya existía. Si un nombre coincide con un
  fichero distinto, se pregunta: *Sustituir*, *Mantener el existente* o
  *Cancelar extracción*. Lo sustituido se guarda en
  `Extracciones guardadas\_sustituidos`.
- **Rama de git** de los originales: se apunta al extraer, se ve en el historial
  y avisa si al devolver el repositorio está en otra.
- **Marca ✎ en *Recientes*** con los ficheros cambiados sin devolver. Al
  pulsarla se abre *Devolver al origen* con esa carpeta.
- **Menú contextual** en las tablas: abrir, mostrar en la carpeta y copiar la
  ruta, de la copia y del original.
- **Atajos de teclado**: `Ctrl+Enter`, `Ctrl+H`, `Ctrl+D`, `Ctrl+U`, `Esc`,
  `Alt+←`, `Alt+↓` y `Alt+↑`.
- **Pruebas automáticas** en `tests/`: `python -m unittest`.

### Cambiado

- ⚠️ **Una sola ventana.** *Historial*, *Actualizar carpeta*, *Devolver al
  origen* y *Ver ficheros* dejan de ser ventanas aparte y pasan a ser pantallas
  con **← Volver**. Cada una recuerda su tamaño.
- ⚠️ **Extraer en una carpeta que ya existía ya no la vacía.** Solo se vacían las
  carpetas creadas por ExtractJ. Al cancelar, la carpeta queda como estaba.
- En *Actualizar carpeta*, *Marcar todos* pasa a ser *Marcar cambiados*. Igual
  que *Ninguno*, solo actúa sobre lo que se ve en la pestaña.
- El límite de días y de número de las copias de devoluciones vale también para
  lo sustituido al extraer encima.
- *Devolver al origen* busca también el original de los ficheros sin registro
  cuando la carpeta ya existía antes de extraer en ella.
- El formato de `config.json` pasa al 5 y el del registro
  `_origenes_extractj.json` al 3. Los anteriores se convierten o se leen solos.

### Corregido

- Cerrar ExtractJ a media extracción dejaba la carpeta de destino a medias. Ahora
  pregunta y, si sigues, cancela bien antes de cerrarse.
- Si una carpeta de origen era a su vez una carpeta de copias, se extraían
  también los ficheros de registro de ExtractJ.
- Se podía extraer en una carpeta que contuviera una de las de origen o las
  copias guardadas, y al vaciarla se borraban. Ahora se avisa y no se extrae.

---

## [2.2.0] — 2026-12-03 · «De vuelta a casa»

[Notas de la versión completas →](docs/notas-de-version/2.2.0.md)

### Añadido

- **Devolver al origen.** Nueva ventana para llevar a su sitio original los
  ficheros que has cambiado en una carpeta de copias (`CopiaJAVA`,
  `CopiaMIXTO`…, la carpeta Constante o una copia guardada):
  - Cada extracción deja un **registro** con el original y la **huella** de
    cada fichero, así se sabe si ha cambiado la copia, el original o los dos.
  - Vista previa con estados: *Cambiado* (marcado), *Conflicto* y
    *Sin referencia* (desmarcados, se marcan a mano), *Cambió el original*,
    *Igual*, *No registrado* y *No encontrado*.
  - Varias carpetas a la vez.
  - Los ficheros renombrados o nuevos en la copia se ignoran.
  - Comprobación justo antes de escribir: si algo ha cambiado desde el
    análisis, ese fichero se salta.
- **Deshacer devoluciones** desde el historial. Los originales sobrescritos se
  guardan en `Extracciones guardadas\_devoluciones` y se conservan un número de
  días o de devoluciones configurable (de fábrica, 7 días o 10 devoluciones,
  lo que llegue antes).
- **Aviso antes de vaciar la carpeta de destino** si tiene cambios sin
  devolver o ficheros que no vienen de la extracción, con la opción
  *Devolver primero…*.
- **Incluir subcarpetas**: casilla por carpeta de origen para extraer solo los
  ficheros de su nivel. Se guarda en favoritos y recientes.
- **Cancelar extracción**: el botón *Extraer ficheros* se convierte en
  *Cancelar extracción* mientras copia. Lo copiado a medias se borra.
- **Historial con filtros** (texto, tipo y fechas) y **exportación a CSV**.
- **Documentación en inglés**: `README.en.md` y las notas de versión en
  inglés, con selector de idioma.

### Cambiado

- Una extracción se añade a *Recientes* **al terminar**, no al empezar: así
  una extracción cancelada o fallida no deja fila.
- *Actualizar carpeta* guarda también las huellas en el registro de la
  carpeta, para que *Devolver al origen* detecte conflictos en ella.
- El formato de `config.json` pasa al 4 y el del registro
  `_origenes_extractj.json` al 2. Los anteriores se convierten o se leen
  solos.

---

## [2.1.1] — 2026-11-23

[Notas de la versión completas →](docs/notas-de-version/2.1.1.md)

### Corregido

- Un favorito o reciente con **la misma carpeta en varias líneas** (por
  ejemplo, con filtros distintos) se cargaba con líneas de menos: las
  repetidas se pisaban entre sí y solo quedaba la última. Ahora se cargan
  todas, y la estrella de *Guardar favorito* se enciende como debe.

---

## [2.1.0] — 2026-11-18 · «Siempre al día»

[Notas de la versión completas →](docs/notas-de-version/2.1.0.md)

### Añadido

- **Actualizar carpeta.** Nueva ventana para poner al día una carpeta de
  ficheros copiados del proyecto. ExtractJ localiza el original de cada uno y
  sustituye los que hayan cambiado:
  - Los `.java` se localizan por su `package`, exactos aunque haya clases con
    el mismo nombre en paquetes distintos.
  - El resto de ficheros, por nombre dentro de las rutas de búsqueda.
  - Vista previa antes de tocar nada: *Cambiado*, *Igual*,
    *Varios candidatos* o *No encontrado*, con casilla por fichero.
  - Elección manual del original cuando hay varios o ninguno.
  - Las versiones anteriores se guardan en las copias de ExtractJ.
  - La carpeta recuerda el original de cada fichero: a partir de la segunda
    vez no hace falta buscar nada.
- **Filas de actualización en *Recientes***, con el botón
  *Versiones viejas (N)* para ver lo que se sustituyó.
- **Rutas de búsqueda** y **carpeta a actualizar** configurables, recordadas
  entre sesiones.
- **Número de versión** visible en la cabecera.

### Cambiado

- En el **modo oscuro**, los botones *Extraer ficheros* y
  *Actualizar marcados* usan un azul más apagado, acorde con el fondo. En
  claro no cambian.
- El contador *Guardar ficheros de* lo comparten ahora extracciones y
  actualizaciones.
- Los ejemplos de la interfaz usan rutas genéricas.

---

## [2.0.1] — 2026-11-05

### Corregido

- El README indicaba mal dónde poner la ruta de `pythonw.exe` en el lanzador
  `.bat`.

### Añadido

- `.gitignore` para que la configuración personal no se suba al repositorio.

---

## [2.0.0] — 2026-10-29

### Añadido

- **Filtros por carpeta:** tamaño mínimo y máximo, texto en el nombre y
  **muestra aleatoria** (número fijo o porcentaje).
- **Copias de las últimas extracciones**, con contador propio, carpeta
  configurable, ventana *Ver ficheros* y borrado automático seguro.
- **Modo oscuro:** *Sistema*, *Claro* u *Oscuro*, con cambio al momento y
  barra de título oscura en Windows 10 y 11.
- **Interfaz a dos columnas** con tarjetas, y ayuda emergente con todas las
  carpetas de un favorito o reciente.

### Cambiado

- ⚠️ `config.json` pasa a **formato 3**. Se convierte solo al arrancar, pero
  una versión 1.x ya no puede leerlo.
- ⚠️ La **extensión global** se escribe en las líneas al modificarla, en vez
  de sumarse por detrás sin verse.
- ⚠️ Una línea **sin extensiones extrae todos los tipos** (antes era un
  error). Nueva carpeta destino `CopiaTODO`.
- ⚠️ *Recientes* guarda una fila por conjunto de carpetas.

### Corregido

- La rueda del ratón no respondía encima de las filas de los paneles.
- Botones pequeños demasiado anchos con el tema `clam`.

---

## [1.3.0] — 2026-09-18

### Añadido

- **Varias carpetas de origen** en una misma extracción, cada una con sus
  extensiones.
- **Filtro por nombre**: contiene, empieza por o termina por, más exclusión.
- **Favoritos de grupo**: un favorito guarda todas las carpetas a la vez, con
  buscador por nombre.
- Contador para elegir cuántos recientes mostrar.

### Cambiado

- Destino `CopiaMIXTO` cuando hay varias extensiones.

---

## [1.2.0] — 2026-09-02

### Añadido

- Opción **Abrir la carpeta al terminar**.

### Cambiado

- La ventana **se ajusta sola** al contenido, hasta el 80 % de la pantalla,
  con barra de desplazamiento a partir de ahí.
- **Favoritos sin límite** (antes, tres como máximo).

### Corregido

- Con muchos favoritos, el botón *Extraer* quedaba fuera de la ventana.

---

## [1.1.0] — 2026-07-21

### Añadido

- Los favoritos tienen **nombre** propio y se pueden renombrar.
- Favoritos y recientes recuerdan la **extensión** además de la carpeta.

---

## [1.0.0] — 2026-07-20

Primera versión: reescritura completa en Python del antiguo script `.bat`.

### Añadido

- Interfaz gráfica, sin dependencias externas.
- Extensión libre, validada contra una lista de tipos conocidos.
- Destino configurable y recordado.
- Favoritos y recientes.
- Historial de extracciones.
- Barra de progreso, con la copia en segundo plano.
- Nombres repetidos resueltos como `Nombre_1`, `Nombre_2`…

[4.4.0]: https://github.com/jiahaoye04/ExtractJ/releases/tag/v4.4.0
[4.3.0]: https://github.com/jiahaoye04/ExtractJ/releases/tag/v4.3.0
[4.2.0]: https://github.com/jiahaoye04/ExtractJ/releases/tag/v4.2.0
[4.1.0]: https://github.com/jiahaoye04/ExtractJ/releases/tag/v4.1.0
[4.0.0]: https://github.com/jiahaoye04/ExtractJ/releases/tag/v4.0.0
[3.0.0]: https://github.com/jiahaoye04/ExtractJ/releases/tag/v3.0.0
[2.2.0]: https://github.com/jiahaoye04/ExtractJ/releases/tag/v2.2.0
[2.1.1]: https://github.com/jiahaoye04/ExtractJ/releases/tag/v2.1.1
[2.1.0]: https://github.com/jiahaoye04/ExtractJ/releases/tag/v2.1.0
[2.0.1]: https://github.com/jiahaoye04/ExtractJ/commit/a8f8e76
[2.0.0]: https://github.com/jiahaoye04/ExtractJ/commit/6cacbd6
[1.3.0]: https://github.com/jiahaoye04/ExtractJ/commit/7b23a47
[1.2.0]: https://github.com/jiahaoye04/ExtractJ/commit/065ccec
[1.1.0]: https://github.com/jiahaoye04/ExtractJ/blob/main/docs/NOTAS_TECNICAS.md
[1.0.0]: https://github.com/jiahaoye04/ExtractJ/blob/main/docs/NOTAS_TECNICAS.md
