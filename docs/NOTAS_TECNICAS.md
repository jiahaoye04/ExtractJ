# Notas técnicas de desarrollo

El porqué de las decisiones de diseño, los fallos encontrados por el camino y
lo que queda pendiente. Es el cuaderno de desarrollo, no documentación de
usuario: los cambios visibles están en [`CHANGELOG.md`](../CHANGELOG.md) y en
las [notas de versión](notas-de-version/).

---

## Antes — `ExtrarFicheros.bat`

Script `.bat` de un solo uso. Lo que hacía y por qué se ha reescrito:

- Extensión `.java` fija, escrita a fuego en el bucle `for /r`.
- Destino fijo en `C:\Users\<usuario>\Desktop\CopiaJava`, borrado sin preguntar.
- Origen pedido por `set /p` en la consola, sin validación más allá de
  comprobar que la carpeta existía.
- Sin persistencia de ningún tipo, sin historial, sin progreso real: el eco por
  fichero copiado hacía las veces de barra.
- **Bug latente:** la etiqueta `:buscar` para resolver colisiones estaba dentro
  de un bloque `for`. En `cmd` una etiqueta dentro de un bloque parenteado
  rompe el análisis del bloque; funcionaba de milagro según el contenido.

---

## 1.0.0 · 2026-07-20 — Reescritura en Python

Migrado a Python 3 + `tkinter`. Sin dependencias externas, todo biblioteca
estándar (`tkinter`, `ttk`, `json`, `shutil`, `os`, `threading`, `queue`).
Un único fichero, `ExtraerFicheros.py`, más un `.bat` lanzador que apunta a
`pythonw.exe` por ruta absoluta (el alias de la Microsoft Store ensombrece el
PATH en esta máquina; mismo problema que en la barra de jornada).

### Modelo de datos

- `config.json` junto al ejecutable, no en `%APPDATA%`. Decisión deliberada:
  el programa es portable y se lleva a otros equipos con la carpeta entera.
  `directorio_programa()` contempla `sys.frozen` por si algún día se empaqueta
  con PyInstaller.
- Un solo fichero de configuración, no dos. A diferencia de la barra de
  jornada, aquí no hay estado efímero que separar de las preferencias.
- Todas las comparaciones de rutas pasan por `_normalizar()`
  (`normcase` + `normpath`). En Windows hace falta para que
  `C:\Proyecto` y `c:\proyecto\` sean la misma entrada de favoritos.
- Recientes y favoritos son listas independientes. Un favorito puede estar a la
  vez en recientes; la estrella se pinta consultando `es_favorito()`, no la
  lista en la que vive la fila.

### Validación de extensión

Dos comprobaciones que son **casos distintos** y dan mensajes distintos:

1. La extensión no está en `EXTENSIONES_VALIDAS` → error, no se ejecuta nada.
   Lista blanca de ~130 extensiones, ampliable en una línea.
2. La extensión es válida pero `os.walk` no encuentra coincidencias → aviso de
   "no se han encontrado ficheros", sin tocar el destino.

La segunda se evalúa **antes** de borrar la carpeta destino. Importante: si se
hiciera después, una extracción fallida destruiría la copia anterior.

`normalizar_extension()` acepta `java`, `.java`, `.JAVA` y `*.java`.

### Copia

- `os.walk` recoge la lista completa antes de empezar, para poder fijar el
  máximo de la `Progressbar` en modo determinado.
- Colisiones: el conjunto `usados` es **por ejecución**, no contra el disco. Es
  la semántica correcta desde que el destino se borra y se recrea; comprobar
  con `os.path.exists` daría el mismo resultado pero con una llamada al sistema
  por fichero.
- Guarda contra destino dentro de origen. Sin esto, el `os.walk` previo no lo
  ve (aún no existe la carpeta) pero una segunda ejecución copiaría la copia.
- Los fallos de `shutil.copy2` se acumulan en `fallidos` y no abortan el
  proceso; se resumen al final. Un fichero bloqueado no debe tirar la tanda.

### Concurrencia

- La copia va en un `threading.Thread` daemon; el hilo no toca widgets, publica
  tuplas en una `queue.Queue` y el hilo de UI las drena con `after(60, ...)`.
  Tkinter no es seguro desde otros hilos.
- `_procesar_cola` vacía la cola entera en cada pasada. Con miles de ficheros
  pequeños la copia produce mensajes mucho más rápido que los 60 ms de refresco;
  procesar uno por pasada dejaría la barra retrasada respecto al trabajo real.
- El botón de extraer se deshabilita mientras el hilo vive, más una guarda
  `is_alive()` al entrar por si acaso.

### Interfaz

- Favoritos y recientes viven en dos `Frame` contenedores que se destruyen y
  reconstruyen enteros en `_refrescar_rutas()`. Es fuerza bruta, pero son 6
  filas como mucho y evita llevar contabilidad de widgets. La cabecera de cada
  sección se crea dentro del mismo método, así una lista vacía no deja ni el
  título ni huecos.
- Las estrellas son `tk.Button` y no `ttk.Button`: `ttk` no deja fijar `fg` de
  forma directa sin pelearse con el tema.
- `trace_add` sobre extensión y destino para actualizar en vivo la etiqueta con
  la carpeta que se va a crear. Es lo que evita la sorpresa de descubrir el
  nombre `FicheroCopiaXXX` después de pulsar.
- Historial en un `ttk.Treeview` aparte, en `Toplevel` transitorio.

### Pendiente / posibles mejoras

- ~~No hay botón de cancelar durante la copia.~~ Resuelto en la 2.2.0.
- ~~El historial no se puede filtrar ni exportar.~~ Resuelto en la 2.2.0.
- ~~La barra de la ventana de historial está posicionada con `place` sobre un
  `relheight` fijo.~~ Desapareció al rehacer el historial con `pack`; la
  ventana de la 2.2.0 no usa `place` en ningún sitio.

---

## 1.1.0 · 2026-07-21 — Favoritos y recientes con extension y nombre

Cambio de formato en `config.json`. Antes favoritos y recientes eran listas de
strings (rutas en crudo). Ahora son listas de diccionarios:

    {"nombre": str, "ruta": str, "extension": str}   # favoritos
    {"ruta": str, "extension": str}                  # recientes (sin nombre)

- **Identidad = ruta + extension.** La misma carpeta con `.py` y con `.java`
  son ahora dos entradas independientes. Todas las comprobaciones pasan por
  `_clave()`, que combina `_normalizar(ruta)` con la extension en minusculas.
- **Migracion automatica.** `_normalizar_lista()` acepta tanto strings del
  formato viejo como dicts del nuevo. A una entrada antigua se le asigna como
  extension la que hubiera configurada al cargar y como nombre la propia ruta.
  No hace falta borrar el `config.json` existente.
- **Al pulsar un favorito o reciente** se rellenan origen y extension a la vez
  (`_usar_ruta`).
- **Nombre editable.** Se pide con `simpledialog.askstring` al crear el
  favorito (por la estrella o por el boton `+`), con el nombre de la carpeta
  como valor inicial. Boton *Renombrar* en cada fila de favorito.
- La estrella de un reciente ahora abre el dialogo de nombre en vez de anadir
  en silencio; `_alternar_estrella` decide entre crear o quitar.
- Cada fila muestra una etiqueta con la extension en mayusculas a la izquierda
  del texto. Los favoritos muestran el nombre; los recientes, la ruta acortada.
- El boton `+` exige que haya extension escrita, no solo ruta.

`simpledialog` es biblioteca estandar, no anade dependencias.

---

## 1.2.0 · 2026-09-02 — Altura dinamica, favoritos sin tope y apertura del destino

Tres cambios pedidos: el boton *Extraer* quedaba tapado al acumular favoritos,
los favoritos estaban topados a tres, y habia que abrir el destino a mano.

### Reestructuracion del layout

La ventana estaba montada como un solo `grid` de 14 filas dentro de un marco
raiz. Con muchos favoritos el contenido crecia hacia abajo y el boton se salia
del alto fijo (`640x560`), que no se ajustaba nunca.

Ahora son tres bloques dentro del marco raiz:

- `superior` — cabecera, extension y carpeta de origen. `pack(side="top")`.
- `inferior` — destino, casilla, progreso, estado y boton *Extraer*.
  `pack(side="bottom")`.
- `medio` — favoritos y recientes, dentro de un `Canvas` desplazable.
  `pack(side="top", expand=True)`.

**El `inferior` se empaqueta antes que el `medio`.** Ese orden es lo que
garantiza que el boton nunca se tape: `pack` reserva primero el espacio de
arriba y de abajo, y lo que sobra va al bloque expansible del medio.

### Ajuste automatico de altura

`_ajustar_altura()`, llamado desde `_refrescar_rutas()`:

1. Fija el alto pedido del lienzo al alto real de su contenido.
2. Mide `winfo_reqheight()` de la ventana entera.
3. Si pasa del tope (`FRACCION_ALTO_MAX`, 80% del alto de pantalla), le recorta
   al lienzo exactamente lo que sobra, con suelo `ALTO_MINIMO_RUTAS`.
4. Aplica `geometry()`. El ancho se respeta si la ventana ya esta mapeada.

Se ha quitado la geometria inicial fija; queda `minsize(600, ALTO_MINIMO)`.

### Bucle infinito de `<Configure>` (importante)

Primer intento: los manejadores `<Configure>` del lienzo y del marco interior
llamaban directamente a la funcion que muestra u oculta la barra. Resultado:
cuelgue duro dentro de `update_idletasks()`. Empaquetar o desempaquetar la
barra cambia el ancho del lienzo → dispara `<Configure>` → vuelve a evaluar →
vuelve a empaquetar. Realimentacion sin fondo.

Solucion, separando responsabilidades:

- `_region_scroll()` — solo recalcula `scrollregion`. Es lo unico que corre
  dentro de un `<Configure>`. No toca el empaquetado.
- `_actualizar_scroll()` — decide si la barra se ve. Nunca se llama de forma
  sincrona desde un evento.
- `_programar_scroll()` — `after(120, ...)` con cancelacion de la tarea
  anterior. El retardo **real** (no `after_idle`) es lo que rompe el ciclo: el
  `<Configure>` que genera el propio cambio de barra programa otra revision,
  pero para entonces el estado ya es estable y no cambia nada.

Margen de 2 px en la comparacion como histeresis, para no oscilar en el limite.

Rueda del raton vinculada con `bind_all` al entrar en el lienzo y liberada al
salir, para no secuestrarla en el resto de la ventana.

### Favoritos sin limite

Fuera `MAX_FAVORITOS`. Afecta a: el recorte al cargar `config.json`, la
comprobacion en `anadir_favorito()`, el aviso en `_crear_favorito()` y
`_refrescar_boton_anadir()`, que desaparece (el boton `+` ya no se desactiva).
`MAX_RECIENTES` sigue en 3.

### Abrir la carpeta al terminar

- Nueva clave `abrir_al_terminar` en `config.json`, por defecto `True`. Si no
  existe se crea sola; las configuraciones antiguas siguen valiendo.
- Casilla en el bloque inferior. Se guarda al pulsarla, no solo al cerrar.
- `abrir_carpeta()` usa `os.startfile()` en Windows. Hay ramas `open` y
  `xdg-open` por si esto acaba corriendo fuera de Windows; `subprocess` es la
  unica importacion nueva y es de la biblioteca estandar.
- Se abre **despues** del aviso de resumen, para que el explorador no quede
  detras del dialogo modal, y solo si se ha copiado al menos un fichero. Si
  falla la apertura no se muestra otro dialogo: se refleja en la barra de
  estado.

### Detalle menor

Los botones de estrella usaban `self.cget("bg")` (el `COLOR_FONDO` del
`Toplevel`), que no coincide con el fondo real de los marcos `ttk` con el tema
`clam`. Ahora usan `estilo.lookup("TFrame", "background")`, igual que el
lienzo, y no se nota el recuadro.

---

## 1.3.0 · 2026-09-18 — Multi-ruta, filtro por nombre y favoritos de grupo

Cambio grande: la extraccion deja de ser "una carpeta, una extension" y pasa a
ser "varias carpetas, cada una con sus extensiones, filtradas por nombre".
Arrastra un cambio de formato en `config.json` y una reescritura del modelo de
favoritos.

### Formato de configuracion

`config.json` sube a `version: 2`. Favoritos y recientes pasan a ser **grupos**:

```json
{"nombre": "JAVAs", "rutas": [{"ruta": "C:\\...", "extensiones": [".java"]}]}
```

`_migrar_grupos()` acepta los tres formatos historicos y los normaliza al
cargar: cadena suelta con la ruta, dict de ruta + extension (formato 1), y el
grupo actual. Despues, `_fusionar_favoritos_repetidos()` une los favoritos que
comparten conjunto de rutas, que es lo que produce migrar del formato 1 cuando
la misma carpeta estaba guardada dos veces con extensiones distintas.

Claves nuevas: `version`, `sustituir_al_cargar`, `max_recientes`,
`filtro_modo`. Todas se crean solas si no existen.

### Identidad de un favorito

Dos niveles, y conviene no mezclarlos:

- `clave_rutas()` — solo el conjunto de rutas, ignorando extensiones. Decide si
  guardar es **alta o sobrescritura**. Mismo conjunto, aunque cambien las
  extensiones, es la misma entrada. Una ruta de mas o de menos ya es otra.
- `clave_completa()` — rutas **y** extensiones. Decide si la **estrella
  brilla**. Un favorito con las mismas carpetas pero otras extensiones no
  enciende nada.

La sobrescritura no acumula: el favorito viejo se sustituye entero por el
nuevo, con las extensiones que haya en pantalla en ese momento. El nombre viejo
se ofrece como valor inicial del dialogo y se puede cambiar.

### Extensiones por linea

Cada linea de origen lleva su propio campo de texto (`.java .jsp .css`,
separadas por espacios, comas o puntos y comas). `parsear_extensiones()`
devuelve dos listas, validas e invalidas, y la invalida conserva el texto tal
cual lo escribio el usuario para poder decirle exactamente que pieza falla.

La **extension global** de la cabecera es **aditiva**: se suma a las de cada
linea sin sustituirlas. Vacia, no aporta nada. Entra en el calculo de la
estrella, no solo en el del nombre del destino: cambiarla cambia las
extensiones efectivas de todas las lineas y por tanto puede apagar la estrella.

Si una linea tiene una extension con formato invalido, se aborta la extraccion
**entera** sin copiar un solo fichero, diciendo numero de linea y texto exacto.

### Filtro por nombre

Campo de inclusion con modo (contiene / empieza por / termina por) y campo de
exclusion aparte, combinables. Se comparan contra el nombre **sin extension**,
que es lo que hace util el modo "termina por": `holacocina.java` termina por
`cocina`. Todo en minusculas.

### Tres paneles desplazables

`PanelDesplazable` encapsula lienzo + marco interior + barra automatica, y se
usa tres veces: lineas de origen, favoritos y recientes. Cada uno con su tope
de filas visibles (6, 8, y el que marque el contador de recientes).

Se mantiene la leccion de la version anterior, ahora dentro de la clase: los
manejadores de `<Configure>` **solo** recalculan `scrollregion`. La visibilidad
de la barra se decide siempre con `after(120)` cancelando la tarea anterior,
porque empaquetar la barra cambia el ancho del lienzo y eso dispara otro
`<Configure>`. Con `after_idle` el bucle se reproduce igual: hace falta un
retardo real.

`_ajustar_altura()` reparte: cada panel pide su contenido limitado por su tope
de filas, y si la ventana entera se pasa del 80% de pantalla va recortando en
orden — favoritos, recientes y por ultimo origen, que es lo que el usuario esta
editando.

### Carga de grupos

Por defecto **anade** al pulsar un favorito o reciente; si la ruta ya esta en
pantalla se actualizan sus extensiones en vez de duplicar la linea. El
interruptor *Sustituir las lineas al cargar* cambia el comportamiento y es
persistente. El boton *Limpiar* vacia todas las lineas. Si las lineas estan
vacias, anadir y sustituir hacen lo mismo.

### Extraccion

`_buscar()` recorre cada origen con **sus** extensiones y aplica el filtro,
deduplicando por ruta normalizada. Rutas repetidas entre lineas se fusionan
antes de empezar en vez de recorrerse dos veces.

Destino: `CopiaJAVA` si todas las extensiones coinciden, `CopiaMIXTO` si hay
varias. El filtro no influye en el nombre. La comprobacion de "el destino no
puede estar dentro del origen" ahora se hace contra **todos** los origenes.

El historial guarda `origenes` (lista completa) ademas de `origen` (el primero,
por compatibilidad con las filas viejas) y muestra la primera ruta recortada
mas `(+N)`. Los recientes guardan una fila por extraccion, con contador de 1 a
10 en la interfaz.

### Probado

Migracion del `config.json` real; extraccion de dos carpetas con extensiones
distintas y filtro (5 ficheros de 10); extension invalida abortando limpiamente;
extension global sumando y apagando la estrella; sobrescritura de favorito por
conjunto de rutas; alta al anadir una ruta mas; los dos modos de carga; busqueda
de favoritos; 20 favoritos y 11 lineas con los tres scrolls activos y el boton
*Extraer* dentro de la ventana; arranque sin `config.json`; estrella de
recientes sincronizada; persistencia de todas las claves nuevas.

---

## 2.0.0 · 2026-10-29 — Filtros por carpeta, dos columnas, modo oscuro y copias guardadas

Sesión larga, con cuatro cambios grandes y una corrección. Todo sigue en
biblioteca estándar; las importaciones nuevas son `math`, `random`, `re`,
`ctypes` y `winreg` (estas dos solo se usan en Windows y siempre dentro de un
`try`).

### Formato de configuración (version 3)

- Cada ruta de un grupo lleva ahora `"filtros"`. Un reciente puede llevar además
  `"guardado"` (carpeta, fecha y total de su copia guardada).
- Claves nuevas: `tema`, `max_guardados`, `carpeta_guardados`.
- `_migrar_grupos()` sigue aceptando los cuatro formatos (cadena suelta,
  formato 1, 2 y 3). A lo que viene sin filtros se le ponen filtros vacíos, y
  en los recientes conserva `"guardado"`, que antes se habría perdido al cargar.
- `normalizar_filtros()` es la **única puerta** de entrada de los filtros,
  venga del config, de la ventana o de un favorito: cualquier valor raro se
  descarta en silencio en vez de romper el arranque. Acepta coma decimal.

### Recientes: uno por conjunto de carpetas

La deduplicación pasa de `clave_completa()` (rutas + extensiones) a
`clave_rutas()` (solo rutas). Extraer path1 con `.java` y luego con `.jsp` ya
no ocupa dos filas: queda una con lo último. Al cargar, `_deduplicar_recientes()`
limpia los configs viejos que tuvieran la misma carpeta dos veces.

**Malentendido apuntado para no repetirlo:** cuando se pidió "guardar las
últimas extracciones" con el ejemplo path3, path1, path2, path1, path1, path2,
lo leí como una regla de deduplicación de la lista y no como lo que era:
conservar los **ficheros** copiados. Lo segundo está más abajo, en *Ficheros de
las últimas extracciones*.

### Filtros por carpeta y muestra aleatoria

- Ventana modal `VentanaFiltros` por línea: tamaño mínimo y máximo en KB,
  texto que debe contener el nombre, y muestra aleatoria por número fijo o por
  porcentaje. Valida al aceptar (número, no negativo, mín ≤ máx, entero, 1–100).
- Orden por fichero en `_buscar()`: extensión → filtro global de nombre →
  texto de la carpeta → tamaño. El `getsize` va el último porque es el único
  que toca el disco.
- La muestra aleatoria se aplica **por carpeta y al final**, sobre lo que haya
  sobrevivido. `random.sample` es uniforme. El porcentaje redondea hacia arriba
  (`ceil`): un 10 % de 3 ficheros saca 1, no 0.
- `clave_completa()` incluye ahora los filtros, así que la estrella solo brilla
  si coinciden rutas, extensiones **y** filtros. Si no, diría "guardado" cuando
  volver a guardar cambiaría algo.
- Misma carpeta en dos líneas: solo se fusionan si tienen los mismos filtros.
  Con filtros distintos son dos pasadas y los repetidos se descartan por ruta
  normalizada (`vistos`), así que se puede pedir "10 al azar" y además "todo lo
  de menos de 3 KB" de la misma carpeta.

### Corrección: líneas sin extensión y extensión global sincronizada

Antes una línea sin extensiones daba error ("no tiene ninguna extensión") y la
global se sumaba por detrás, sin verse. Ahora:

- **Línea vacía = todos los tipos**, incluidos ficheros sin extensión
  (`Makefile`, `LICENSE`). La tarjeta lo dice ("Todos los tipos") para que no
  parezca un olvido.
- **La global solo actúa al modificar su campo.** Entonces se escribe de verdad
  en cada línea: `sustituir_global()` quita lo que puso la global anterior
  (`_global_aplicada`) y añade lo de la nueva, respetando lo que la línea tenga
  suyo, incluidas piezas inválidas para que el aviso al extraer las siga viendo.
  Cargar un favorito o reciente, añadir una línea o arrancar con una global
  guardada **no** la aplican; `_global_aplicada` empieza vacía.
- Se aplica con **500 ms de retardo** desde la última tecla (`MS_APLICAR_GLOBAL`).
  Letra a letra, escribir `.cs` pasaría por `.c`, que es válida, y se llevaría
  un `.c` escrito a mano en una línea. Escribir y borrar una letra cuenta como
  modificación y la vuelve a repartir aunque el valor final no cambie.
- Al extraer cuenta solo lo que hay escrito en cada línea. Una global con una
  pieza inválida no se escribe en ninguna línea, pero sigue bloqueando la
  extracción con su aviso.
- `nombre_carpeta_destino()` recibe ahora las líneas, no una lista plana de
  extensiones: `CopiaTODO` si todas son de todos los tipos, `CopiaMIXTO` si se
  mezclan, `CopiaJAVA` y similares si todo es una sola extensión.
- Al fusionar la misma carpeta con los mismos filtros, gana *todos los tipos*.

### Interfaz a dos columnas

- Izquierda: líneas de origen y, debajo, recientes. Derecha: favoritos con todo
  el alto. Primera versión con recientes a la derecha: favoritos enseñaba 3 de
  6 mientras a la izquierda sobraba hueco. Recientes encaja bajo origen porque
  es lo que se extrajo antes.
- `_ajustar_altura()` trabaja por columnas: el alto de la ventana lo marca la
  más alta, y si se pasa del tope se recortan las dos hasta el mismo objetivo
  (izquierda: recientes y luego origen; derecha: favoritos). Dos pasadas: en la
  primera nadie baja de 2 filas, y solo si no basta se baja al mínimo absoluto.
- El ancho inicial (1120) solo se impone la primera vez; después se respeta el
  que deje el usuario.
- Tarjetas (`Tarjeta.TFrame`): fondo propio con borde fino para cada línea,
  favorito y reciente. Es lo que quita la sensación de "todo pegado".
- **`clam` impone a `TButton` un ancho mínimo de 11 caracteres.** En los
  botones pequeños eso los volvía enormes y estrujaba las rutas. Los estilos
  `Pequeno`, `Barra`, `Nombre` y `Ruta` llevan `width=0`.
- `AyudaEmergente`: al dejar el ratón quieto sobre un favorito o reciente,
  recuadro con todas sus carpetas, extensiones y filtros. El `Toplevel` cuelga
  de la tarjeta, así que muere con ella cuando se reconstruye la lista.
- Las rutas largas enseñan el final (`xview_moveto(1.0)`), que es donde está el
  nombre de la carpeta. Se repite en cada `<Configure>` del campo salvo que
  tenga el foco, para no mover el cursor mientras se escribe.
- `nombre_carpeta()` corta por `/` y por `\` en cualquier sistema;
  `os.path.basename` no corta por `\` fuera de Windows.

### Rueda del ratón (bug desde septiembre)

Cada panel enlazaba la rueda al `<Enter>` de su lienzo y la soltaba en el
`<Leave>`. Pero Tk también genera `<Leave>` (con detalle `NotifyInferior`) al
pasar del lienzo a uno de sus hijos, así que sobre las filas la rueda dejaba de
responder: solo funcionaba en los huecos vacíos. Ahora hay un único manejador
global, `_rueda_global()`, que mira con `winfo_containing()` qué hay bajo el
puntero y sube por los padres hasta encontrar un `PanelDesplazable`. Atiende
`<MouseWheel>` (Windows) y `<Button-4>`/`<Button-5>` (Linux).

### Historial

La barra de scroll pasa de `place` con `relheight` fijo a `pack`. Resuelve el
pendiente de julio: ya no hay que ajustarla al cambiar la altura del pie.

### Modo oscuro

- Dos paletas en `PALETAS`. `P` es la **activa** y se modifica en sitio al
  cambiar de tema, así que todo lo que lee de `P` al crearse nace ya con los
  colores buenos. Gris carbón, no negro puro: el negro absoluto cansa y hace
  que los bordes de las tarjetas se pierdan.
- Los widgets `ttk` se repintan solos al reconfigurar sus estilos
  (`_configurar_estilos()` se puede llamar las veces que haga falta). Lo que
  **no** es ttk se toca a mano en `_aplicar_tema()`: la raíz, los lienzos de
  los paneles (`PanelDesplazable.instancias`), las estrellas de recientes, que
  son `tk.Button`, y los `Toplevel` abiertos.
- `option_add` para los widgets tk clásicos que tkinter crea por su cuenta: el
  diálogo de `simpledialog` y la lista desplegable de los `Combobox`. Solo
  afecta a los que se crean después, que es justo lo que hace falta.
- El tema se aplica **antes** de construir la interfaz, para que no haya un
  parpadeo en claro al arrancar.
- *Sistema* lee `AppsUseLightTheme` de
  `HKCU\Software\Microsoft\Windows\CurrentVersion\Themes\Personalize` con
  `winreg`, y lo sondea cada 3 s (Windows no avisa a Tk del cambio).
- Barra de título: `DwmSetWindowAttribute` con el atributo 20 (Windows 11 y
  10 desde 20H1) o el 19 (builds anteriores), y después `SetWindowPos` con
  `SWP_FRAMECHANGED`, o el cambio no se ve hasta que la ventana pierde el
  foco. `bind_class("Toplevel", "<Map>")` lo aplica a cualquier ventana que se
  abra.
- Límite: `messagebox` y `filedialog` son nativos y siguen el tema de Windows,
  no el de ExtractJ.
- El botón *Extraer ficheros* pasa a color de acento en los dos temas.

### Ficheros de las últimas extracciones

- Tras copiar, el resultado se copia también a un almacén
  (`carpeta_guardados`, vacío = `Extracciones guardadas` junto al programa), en
  una subcarpeta `AAAA-MM-DD_HH-MM-SS_CopiaXXX`. Se copia **desde la carpeta
  destino recién llenada**, no otra vez desde los orígenes: así la copia es
  exactamente lo extraído, con los `_1`, `_2` resueltos y la misma muestra
  aleatoria.
- Dentro de cada copia va `_contenido_extractj.json` con la firma
  `"programa": "ExtractJ"`, las rutas y la lista de ficheros con su origen y
  tamaño. `VentanaContenido` lo lee para mostrar la lista.
- **El marcador es la red de seguridad del borrado.** `borrar_carpeta_guardada()`
  es la única función que borra copias y solo hace `rmtree` si encuentra la
  firma. Un config editado a mano o una ruta que apunte a otra cosa nunca acaba
  borrando algo que no haya creado el programa. Probado con una carpeta ajena
  referenciada en el config: sobrevive.
- Modelo: cada copia cuelga de su reciente (`"guardado"`). Solo la conservan
  los `max_guardados` recientes más nuevos, y `max_guardados ≤ max_recientes`
  siempre. Toda copia que deja de estar referenciada se borra en
  `_podar_guardados(antes)`, que compara el conjunto de carpetas antes y
  después de cada cambio. Así se cubren de una vez los cuatro casos: repetir
  las mismas carpetas, que una extracción nueva empuje fuera a otra, bajar el
  contador y bajar *Recordar*.
- `anadir_reciente()` **hereda** la copia de la fila vieja de las mismas
  carpetas hasta que la extracción nueva guarde la suya. Si la nueva falla o no
  copia nada, no se pierde la copia anterior.
- El almacén no puede estar dentro de un origen (la siguiente extracción se
  llevaría las copias); se comprueba al extraer, como con el destino.
- Si el guardado falla, la extracción vale igual: se limpia la copia a medias y
  se avisa como advertencia. Si la carpeta de una copia se borra a mano,
  *Ver ficheros* lo detecta y quita la referencia.

### Probado (Xvfb, Python 3.12)

Migración del `config.json` real (formato 1 → 3, 44 entradas de historial);
filtros de tamaño y texto; muestra de 7 al azar y del 50 %; el ejemplo
path3, path1, path2, path1, path1, path2 guardando 3 (quedan exactamente 3
copias en disco, las de la última extracción de cada conjunto); bajar y subir
los dos contadores; tope de guardados por *Recordar*; carpeta ajena sin
marcador intacta; ventana de contenido; copia borrada a mano; almacén dentro
de un origen; almacén imposible de crear; validación de la ventana de filtros;
sincronización de la global en 13 casos, incluido `.c` → `.cs` rápido; línea
vacía extrayendo ficheros sin extensión; 13 líneas y 16 favoritos con los tres
scrolls y *Extraer* visible; rueda sobre una fila; ayuda emergente; cambio de
tema en caliente en las dos direcciones; modo *Sistema* siguiendo a Windows
(simulado) y dejando de seguirlo al forzar un tema; arranque directo en oscuro.

### No probado (hace falta Windows)

`os.startfile`, la lectura real de `winreg`, la barra de título con
`DwmSetWindowAttribute`, la rueda con un ratón físico y el aspecto con la
fuente Segoe UI de verdad.

### Pendiente / posibles mejoras

- Sigue sin haber botón de cancelar durante la copia.
- El historial no se puede filtrar ni exportar.
- `_buscar()` corre en el hilo de la interfaz, antes de lanzar el hilo de
  copia. Con árboles muy grandes la ventana se queda congelada mientras busca.
- Las copias guardadas no se pueden restaurar al destino; solo verlas y abrir
  su carpeta. Se descartó a propósito, pero sería fácil de añadir con el
  marcador que ya existe.

---

## 2.0.1 · 2026-11-05 — Repositorio

- Añadido `.gitignore` para que `config.json` (favoritos, recientes y rutas
  locales) y `_contenido_extractj.json` no se suban al repositorio público.
- `README.md`: corregida la indicación de dónde poner la ruta de `pythonw.exe`
  en el `.bat`; no está en la primera línea.

---

## 2.1.0 · 2026-11-18 — Actualizar carpeta

Caso de uso: una carpeta de referencia con copias sueltas de ficheros del
proyecto (para consultar código sin navegar el IDE) que se queda desfasada
cada vez que alguien toca los originales o se hace merge. Las copias se
hicieron a mano, así que no hay registro de dónde salió cada una.

### Localizar el original sin registro previo

La clave es que un `.java` lleva su ruta dentro: `package com.ejemplo.app;` +
`Clase.java` → `<raíz>\com\ejemplo\app\Clase.java`. Con una raíz configurada
(`src`) la resolución es directa y exacta, sin recorrer nada, y distingue dos
clases con el mismo nombre en paquetes distintos.

`leer_package()` trabaja en bytes sobre los primeros 64 KB (da igual UTF-8 o
Windows-1252), quita comentarios `/* */` y `//` antes de buscar — las cabeceras
de copyright suelen ir justo encima del `package` — y devuelve `''` para el
paquete por defecto y `None` si no puede leer.

Orden de búsqueda en `analizar_carpeta()`:

1. `_origenes_extractj.json` de la propia carpeta, si el original sigue
   existiendo.
2. `.java`: raíz + package + nombre, en cada raíz.
3. Por nombre: `indexar_por_nombre()` recorre las raíces **una sola vez** y
   solo apunta los nombres buscados, así que el índice es pequeño aunque
   `WebContent` tenga miles de ficheros. Si un Java se ha movido de paquete,
   cae aquí y se encuentra igual.

`DIRS_IGNORADOS` poda `build`, `bin`, `target`, `.git`, etc. en el `os.walk`.
Sin eso, `build/classes` de Eclipse duplica `.properties` y `.xml` y todo
saldría como "varios candidatos". Se excluyen también la carpeta que se
actualiza y el almacén de copias, por si cuelgan de una raíz.

### Comparación y estados

`filecmp.cmp(shallow=False)`: por contenido, no por fecha. Después de un merge
las fechas no dicen nada. Estados: `cambiado`, `igual`, `actualizado`,
`varios`, `no_encontrado`, `error`. Solo `cambiado` es marcable.

El análisis corre en un hilo y habla con la ventana por `queue.Queue`, igual
que la copia. Aplicar se hace en el hilo de la interfaz: son pocos ficheros.

### Aplicar

1. Versiones viejas al almacén, con el mismo marcador
   `_contenido_extractj.json` que las extracciones (`"tipo": "actualizacion"`),
   así el borrado automático y su red de seguridad sirven tal cual. Si falla,
   se pregunta antes de sobrescribir sin copia.
2. `shutil.copy2` de cada marcado.
3. Registro de orígenes: se **fusiona** con el anterior. Lo resuelto ahora
   pisa; lo que no se ha podido localizar esta vez se conserva, por si es algo
   temporal (otra rama, una raíz desconectada).
4. Reciente, copia e historial.

Pulsar *Actualizar* sin nada marcado es válido: es como se guardan en el
registro los originales elegidos a mano.

### Recientes con dos tipos de fila

`clave_reciente()` = `(tipo, clave_rutas)`. Antes la identidad era solo
`clave_rutas`, y una extracción y una actualización de la misma carpeta se
habrían pisado. `_migrar_grupos()` conserva `"tipo"`; `anadir_reciente()` y
`asignar_guardado()` reciben el tipo. El contador de copias es único y
compartido: `_podar_guardados()` no distingue tipos, solo posición.

Volver a la 2.0 con un config de la 2.1 es seguro: la 2.0 ignora `"tipo"` y
vería la fila como una extracción de esa carpeta con todos los tipos.

### Tema

- `VentanaActualizar.repintar_tema()`: los colores de estado van en etiquetas
  del `Treeview`, que no siguen a los estilos. `_aplicar_tema()` llama a
  `repintar_tema()` en cualquier `Toplevel` que lo tenga.
- Claves `aviso` y `error` en las dos paletas.
- **Botón principal propio por tema** (`principal*`). En oscuro el azul de
  acento llamaba mucho más la atención que en claro, con el mismo valor. Ahora
  en oscuro es `#2b4a6b` con texto `#dce7f3`; en claro sigue siendo el acento.
  El resto de usos del acento (foco, progreso) no cambia.

### Otros

- `VERSION` en el código y visible en la cabecera.
- Ejemplos de rutas y paquetes en el código, genéricos: el repo es público.
- `.gitignore`: `Extracciones guardadas/` (el almacén por defecto está junto
  al programa, es decir, dentro del clon si se ejecuta desde ahí) y
  `_origenes_extractj.json`.

### Probado (Xvfb, Python 3.12)

Repositorio de prueba con seis clases reales en sus paquetes, JSP, CSS, JS,
un `.properties` duplicado en `build/classes`, un `Page.java` repetido en otro
paquete, un Java movido de paquete y un fichero sin original. Sin raíces y con
una raíz inexistente; análisis completo; elección manual entre candidatos;
desmarcar; aplicar; contenido de las versiones viejas; registro; segundo
análisis íntegro por registro; contador de copias compartido; extracción y
actualización de la misma carpeta como filas distintas; reabrir desde
Recientes; rechazo del propio fichero como original; persistencia del tipo;
tema en caliente con la ventana abierta; regresión completa de la 2.0.

### Pendiente

- Solo ficheros directamente en la carpeta, no subcarpetas.
- ~~Sin vista de diferencias antes de actualizar.~~ Resuelto en la 3.0.0.
- ~~Sigue sin cancelar durante la copia de una extracción.~~ Resuelto en la
  2.2.0.

---

## 2.1.1 · 2026-11-23 — Carga de grupos con carpetas repetidas

### El fallo

`_cargar_grupo()` buscaba la línea "gemela" (misma ruta normalizada) en
`self.lineas`, que incluye las líneas que esa misma carga acababa de crear.
Desde la 2.0 un grupo puede llevar la misma carpeta varias veces con filtros
distintos (dos pasadas), así que la segunda entrada de esa carpeta encontraba
como gemela la línea recién creada para la primera y la sobrescribía. Un
favorito de 9 líneas con 3 de la misma carpeta se cargaba con 7, todas con los
filtros de la última. Como lo cargado ya no coincidía con lo guardado,
`es_favorito_exacto()` daba falso y la estrella no se encendía.

El favorito estaba bien guardado: el fallo era solo de carga.

### La corrección

- La gemela se busca solo en `previas`, la lista de las líneas que había en
  pantalla **antes** de cargar.
- Cada línea previa se empareja **una sola vez**: al usarla se quita de
  `previas`. Si en pantalla hay una `X` y el grupo trae tres `X`, la primera
  actualiza la existente y las otras dos se añaden.
- Recargar el mismo grupo en modo añadir no duplica nada: cada entrada
  encuentra su línea previa.

`clave_rutas()` (identidad por conjunto de carpetas) no cambia: sigue
decidiendo sobrescrituras de favoritos y filas de *Recientes*.

### Probado (Xvfb, Python 3.12)

Favorito de 9 líneas (una carpeta ×3 con filtros de texto, muestra y tamaño,
más 6 carpetas sueltas). Antes / después:

| Caso                                         | 2.1.0      | 2.1.1 |
|----------------------------------------------|------------|-------|
| Carga con las líneas vacías                  | 7          | 9     |
| *Sustituir al cargar* encendido              | 7          | 9     |
| Añadir sobre `X` + otra carpeta ajena        | 8          | 10    |
| Recargar el mismo favorito en modo añadir    | sin cambio | sin cambio |
| Pasadas de `X` al extraer                    | 1          | 3     |
| Estrella encendida tras cargar               | no         | sí    |

---

## 2.2.0 · 2026-12-03 — Devolver al origen, subcarpetas, cancelar e historial

### Registro con huellas

`_origenes_extractj.json` pasa al formato 2:

    {"programa": "ExtractJ", "version": 2, "actualizado": "...",
     "origenes": {nombre: ruta original},
     "huellas":  {nombre: sha1}}

La huella es el sha1 del contenido **la última vez que copia y original fueron
iguales**: al extraer, al actualizar (filas *Igual* o *Actualizado*), al
devolver (filas devueltas o *Igual*) y, al deshacer, la huella previa a la
devolución. `leer_registro()` devuelve `(origenes, huellas)` o `None`; el
formato 1 de la 2.1 se lee con huellas vacías. `escribir_registro_origenes()`
sin `huellas` conserva las existentes, así *Actualizar carpeta* no las borra
aunque no las pase.

Se eligió sha1 de `hashlib` (biblioteca estándar) frente a tamaño + fecha:
tras un merge o un checkout las fechas no significan nada, y el tamaño no
detecta un cambio de una letra. No es por seguridad, solo identidad de
contenido.

En la extracción la huella sale gratis: `copiar_con_huella()` lee el fichero
una vez, escribe y va calculando el sha1 en el mismo bucle; después
`shutil.copystat()` (como hacía `copy2`). El registro se escribe **antes** de
la copia guardada, para que `copytree` se lo lleve y también se pueda devolver
desde una copia guardada.

### Estado de cada fichero

`estado_devolucion(local, origen, base)`, con las tres huellas:

| Condición                         | Estado           |
|-----------------------------------|------------------|
| alguna ilegible                   | `error`          |
| `local == origen`                 | `igual`          |
| sin `base`                        | `sin_referencia` |
| `origen == base`                  | `cambiado`       |
| `local == base`                   | `origen_nuevo`   |
| resto (los tres distintos)        | `conflicto`      |

`igual` va antes que todo: si los dos lados han llegado al mismo contenido, no
hay nada que hacer (y al devolver se actualiza la base a ese contenido).
Solo `cambiado` sale marcado. `conflicto` y `sin_referencia` son
`MARCABLES_DEVOLVER` pero se marcan a mano; *Marcar cambiados* no los toca a
propósito. Al aplicar con alguno marcado hay una confirmación con la lista.

Con registro, **manda el registro**: un fichero que no está es nuevo o
renombrado (`no_registrado`) y no se busca. Es lo que pidió el diseño: cambiar
el nombre no se devuelve. Sin registro (carpetas de antes de la 2.2) se
reutiliza `analizar_carpeta()` de *Actualizar carpeta* y todas las filas quedan
con `base = None`, así que nada distinto sale marcado.

### Aplicar

1. **Revalidación**: se recalculan las dos huellas de cada fila marcada y se
   comparan con las del análisis. Si algo se ha movido (alguien ha guardado en
   el IDE entre medias), esa fila se salta y se informa.
2. **Copia de seguridad** en `<almacén>\_devoluciones\<fecha>_Devolucion`.
   El marcador `_contenido_extractj.json` (con `tipo: devolucion` y
   `marca_tiempo`) se escribe ya aquí, con todo `aplicado: false`: si el
   proceso se corta, la carpeta queda firmada y la limpieza la puede borrar.
   **Si la copia falla, no se escribe nada**: deshacer es parte de la función.
3. `shutil.copy2(local, origen)` fila a fila; el marcador se reescribe con
   `aplicado` real.
4. Registro de cada carpeta y entrada de historial (`tipo: devolucion`,
   `originales`, `copia_seguridad`). Si no se devolvió nada, la copia de
   seguridad se borra.

### Deshacer

`deshacer_devolucion()` lee el marcador de la copia de seguridad. Por cada
fichero aplicado compara la huella actual del original con `huella_nueva`
(la que escribió la devolución). Iguales o el original borrado: seguros. Si
no, alguien lo ha vuelto a tocar y se pregunta (todos / solo seguros /
cancelar) con un `DialogoOpciones`, porque `messagebox` no deja poner textos
propios a los botones.

Antes de restaurar, lo que hay en cada original se copia a
`_antes_de_deshacer` dentro de la misma copia de seguridad: deshacer tampoco
pierde nada. Después, en el registro de la carpeta de copias, la base de cada
fichero restaurado vuelve a `huella_previa`; con eso la copia sale otra vez
como `cambiado` y se puede volver a devolver.

La entrada original queda con `deshecha` y se añade otra `tipo: deshacer`.
No se puede deshacer dos veces.

### Retención

`devoluciones_sobrantes(almacén, días, máximo)` ordena las copias firmadas
por `marca_tiempo` (más nuevas primero) y devuelve las que están en posición
`>= máximo` **o** son más viejas que `días`: lo primero que se cumpla. La
limpieza corre al arrancar (con `after`, para no retrasar la ventana) y tras
cada devolución. Bajar un límite que borraría copias pide confirmación. Como
siempre, solo `borrar_carpeta_guardada()` borra, y solo con marcador.

Las devoluciones tienen su propia retención y **no** cuentan para
*Guardar ficheros de*: son una red de seguridad, no un histórico de
extracciones, y no deben desaparecer porque se hagan tres extracciones
seguidas.

### Protección antes de vaciar el destino

`cambios_sin_devolver(carpeta)` cuenta, con el registro, las copias cuya
huella ya no es la base **y** que tampoco son iguales al original (si lo son,
no se pierde nada), y los ficheros que no están en el registro. Si hay algo,
`_confirmar_borrar_destino()` cambia el `askyesno` de siempre por
*Devolver primero… / Extraer igualmente / Cancelar*. Sin registro con huellas
no se puede saber y se mantiene el aviso de siempre.

### Subcarpetas por línea

Cada entrada de grupo lleva `subcarpetas` (de fábrica `True`). Entra en
`copiar_entrada()`, en `clave_completa()` (la estrella) y en la clave de
fusión de líneas repetidas de `_recoger_lineas()`; **no** en `clave_rutas()`,
que sigue siendo el conjunto de carpetas: guardar la misma carpeta con la
casilla cambiada sobrescribe el favorito, como pasa con extensiones y filtros.
`recorrer_ficheros(raíz, subcarpetas)` sustituye al `os.walk` de `_buscar()`;
sin subcarpetas usa `os.listdir` + `isfile`. Config formato 4; los anteriores
se leen con `True`.

### Cancelar

`threading.Event` que el hilo de copia mira antes de cada fichero y antes de
guardar la copia. Al cancelar, el hilo hace `rmtree` del destino (lo acaba de
crear él mismo) y manda `("cancelado", copiados, total, destino)`. Para que
una extracción cancelada no deje rastro, `anadir_reciente()` se ha movido de
`_iniciar_extraccion()` a `_finalizar()`. El botón de extraer cambia de texto
y de `command` mientras dura la copia; `_restaurar_boton_extraer()` lo deja
como estaba en fin, error y cancelación.

### Historial

Filtro por texto (tipo, origen, destino y originales), tipo
(`tipo_historial()` deduce el de las entradas viejas por `extension`) y fechas
(`leer_fecha()` acepta `dd/mm/aaaa`, `dd-mm-aaaa` y `dd/mm/aa`). Una fecha
mal escrita no filtra y se avisa: vaciar la tabla por una errata confunde más.
El `iid` de cada fila es el índice en `config.historial`, así la selección se
mantiene aunque el filtro oculte filas.

CSV con `csv.writer`, `delimiter=";"` y `utf-8-sig`: el Excel en castellano usa
`;` como separador de lista y necesita el BOM para leer bien los acentos.

### Probado (Xvfb, Python 3.12)

Extracción con nombres repetidos (registro de `A_1.java` a su paquete);
migración de config 3; subcarpetas sí/no en la búsqueda y en la estrella;
protección al reextraer (cancelar no borra); los siete estados con una copia
tocada, un original tocado, los dos, uno igual tocado y uno nuevo; solo
*Cambiado* marcado; *Marcar cambiados* no marca conflictos; devolver con un
conflicto marcado a mano; copia de seguridad firmada con el original previo;
reanálisis en *Igual*; deshacer con un original retocado eligiendo
*solo los seguros*; `_antes_de_deshacer`; tras deshacer vuelve a *Cambiado*;
filtros de tipo, fecha, fecha inválida y texto; CSV; retención por días, por
número y sin tocar carpetas sin firma; cancelar a mitad de 406 ficheros
(destino borrado, sin historial); huellas desde *Actualizar carpeta*; carpeta
sin registro en *Sin referencia*. Capturas en claro y oscuro.

### Pendiente

- Devolver y Actualizar solo miran el primer nivel de la carpeta de copias.
- ~~Sin vista de diferencias.~~ Resuelto en la 3.0.0.
- La búsqueda previa a la copia sigue en el hilo de la interfaz y no se puede
  cancelar; con orígenes enormes la ventana se queda quieta unos segundos.

---

## 3.0.0 · 2026-12-07 — Una ventana, diferencias, nombre de carpeta y extraer encima

Versión mayor por dos cambios de comportamiento: las ventanas pasan a ser
pantallas y extraer en una carpeta que ya existía deja de vaciarla.

### Una sola ventana

`Historial`, `Actualizar`, `Devolver` y `Ver ficheros` eran `Toplevel`; con dos
abiertas, la barra de tareas de Windows obligaba a elegir. Ahora son `Pantalla`
(`ttk.Frame`) en `Aplicacion.pila`:

- `mostrar_pantalla(clase, crear, recibir)` apila. Si ya hay una de esa clase, se
  vuelve a ella y `recibir` le pasa lo nuevo: nunca se duplica.
- La principal no se destruye, solo se oculta con `pack_forget()`.
- `Pantalla.programar()` es un `after` que muere con la pantalla. Sin eso, al
  volver quedaban tareas que llamaban a widgets destruidos.
- Cada análisis lleva **su** `Event` y **su** cola. Salir activa el evento y nadie
  vuelve a leer esa cola, así que un análisis abandonado no puede mezclarse con el
  siguiente. `comprobar_cancelado()` corta el hilo por dentro.
- Los diálogos pequeños siguen siendo `Toplevel` con `transient` + `grab_set`, que
  no salen en la barra de tareas.
- El tamaño de cada pantalla va en `interfaz.tamanos`. Con la ventana maximizada
  no se toca ni se apunta.

### Tabla de revisión

`TablaRevision` es común a *Devolver* y *Actualizar*. Las filas siguen siendo los
dicts del análisis; el `iid` es su posición en la lista, así que ordenar o cambiar
de pestaña no altera la selección. `ORDEN_ESTADOS` fija la importancia de cada
estado y `ordenar_filas()` desempata por nombre, sin mayúsculas ni tildes.

### Texto base

`_base_extractj.zip`, junto al registro: el contenido de cada fichero de texto (de
hasta 2 MB) la última vez que copia y original fueron iguales. Se actualiza en los
mismos sitios que la huella.

`leer_base()` solo da por bueno un texto **si su sha1 es la huella del registro**.
Si la carpeta la toca después una 2.2, el registro avanza y la base no; comparar
con una base vieja enseñaría cambios que no son.

Registro y base se escriben con `escritura_atomica()` (temporal + `os.replace`).

### Panel de diferencias

- `SequenceMatcher` por líneas → `construir_filas()`. Dentro de un bloque
  cambiado, `emparejar_bloque()` empareja las líneas por parecido; si no, meter
  una línea al principio del bloque descuadraba todas las demás.
- `trozos_cambiados()` compara por palabras, no por letras: con letras, dos
  identificadores distintos salían moteados.
- Cuatro `Text` de solo lectura con el mismo número de renglones. Cada pareja se
  rellena con espacios hasta el mismo largo: `Text` calcula su recorrido horizontal
  con lo que tiene a la vista y, sin relleno, los dos lados no se desplazaban a la
  par. Al copiar se quita ese relleno.
- La comparación va en un hilo. Cada una lleva un turno y anula las anteriores;
  además se espera un momento, para que recorrer la tabla con las flechas no lance
  una por fila.
- En *Actualizar*, lo que entra es el original, así que verde y `+` son lo que trae
  el original. En *Devolver*, al revés.

### Carpeta creada por ExtractJ o preexistente

Es la decisión más delicada de la versión: de ella depende que una carpeta se vacíe
o no. El registro pasa al formato 3:

    {"programa": "ExtractJ", "version": 3, "actualizado": "...",
     "carpeta_preexistente": bool,
     "origenes": {...}, "huellas": {...},
     "ramas": {nombre: rama de git}}

`es_preexistente(carpeta)`:

| Carpeta                                                  | Se considera     |
|----------------------------------------------------------|------------------|
| Registro con `carpeta_preexistente`                      | Lo que diga      |
| Sin registro, o ilegible                                 | Preexistente     |
| Registro anterior a la 3.0 y nombre automático           | De ExtractJ      |
| Registro anterior a la 3.0 y cualquier otro nombre       | Preexistente     |

**El plan inicial daba por creada por ExtractJ toda carpeta con registro de la
2.x.** No es cierto: *Actualizar carpeta* (desde la 2.1) y *Devolver* (desde la 2.2)
también escriben el registro en carpetas hechas a mano. Con esa regla, la primera
extracción en una `ConstanteJAVA` ya actualizada alguna vez la habría vaciado. Como
hasta la 2.2 las extracciones solo creaban `Copia` + tipo, el nombre sirve para
distinguirlas. Ante la duda, no se borra.

Si `escribir_registro_origenes()` no recibe `preexistente`, conserva lo que haya. Así
*Actualizar* y *Devolver* no pueden cambiarlo sin querer.

### Extraer encima

1. `planificar_encima()` clasifica cada fichero (copiar, idéntico, colisión,
   imposible) **en el hilo de la interfaz**, porque los diálogos tienen que ir ahí.
   Los nombres se comparan sin mayúsculas, como Windows, y se respeta el que ya
   tiene el fichero.
2. `DialogoColision` decide las colisiones. El foco empieza en *Mantener*: pulsar
   Espacio sin mirar no pisa nada.
3. `extraer_encima()` ejecuta el plan en el hilo:
   - Primero guarda **todo** lo que va a sustituir en `<almacén>\_sustituidos`. Si
     no puede, no toca nada.
   - Cada fichero va a un temporal y se renombra.
   - Si entre el plan y la copia un fichero aparece o cambia, no se pisa: cuenta
     como fallido.
   - Al cancelar, o con un error inesperado, borra lo creado y restaura lo
     sustituido. Si algo no se puede restaurar, conserva la copia y dice dónde está.
   - Registro y base se escriben **al final**, fusionados. Hasta entonces no se han
     tocado, así que cancelar no tiene que restaurarlos.

Otras decisiones:

- Lo sustituido se guarda aunque *Guardar ficheros de* esté a 0: es una red de
  seguridad, como las devoluciones, y comparte su límite de días y de número
  (contando cada tipo por separado).
- La copia guardada de una extracción encima lleva solo lo extraído, no toda la
  carpeta.
- Un fichero que se mantiene conserva lo que tuviera en el registro. Si no tenía
  nada, se apunta su original sin huella: sale como *Sin referencia*.
- En una carpeta preexistente, lo que no está en el registro no es «nuevo o
  renombrado»: ya estaba. *Devolver* lo busca como en las carpetas sin registro; si
  no, extraer tres ficheros en la Constante dejaba los demás sin poder devolverse.
- No se extrae en una carpeta que sea un origen, lo contenga o contenga el almacén.

### Rama de git

`rama_git()` sube hasta dar con `.git` y lee `HEAD`, sin ejecutar git. `.git` puede
ser un fichero (`gitdir: …`) en worktrees y submódulos. Con HEAD separado da
«separado en 1a2b3c4». Los repositorios con *reftable* tienen un `HEAD` de relleno
(`refs/heads/.invalid`): sin rama.

Se guarda **por fichero** y no por raíz: con extracciones fusionadas en la misma
carpeta, cada fichero puede venir de una rama. Al devolver, la rama se vuelve a leer
en ese momento, porque puede haber cambiado desde el análisis.

### Marca en Recientes

`cambios_sin_devolver()` en un hilo, con memoria por carpeta según
`firma_carpeta()` (fecha más reciente, número de ficheros y tamaño total). Además de
al arrancar, al volver a la principal y tras extraer, se repasa al **activar la
ventana**: los cambios se hacen en otro programa.

Antes de extraer o de abrir otra pantalla se para el hilo y se espera a que suelte
los ficheros: en Windows no se puede borrar ni renombrar encima de un fichero
abierto, y el `rmtree` del destino fallaba.

Si varios recientes comparten carpeta, solo lleva la marca el más nuevo.

### Menú contextual

`os.startfile()` sobre un `.js` o un `.bat` **los ejecuta**. `abrir_ruta()` usa el
verbo `edit` (o el Bloc de notas) para los scripts y solo muestra en su carpeta los
ejecutables. Si no hay programa asociado, se abre el «Abrir con» de Windows.

`explorer /select,"ruta"` se lanza como texto y no como lista: `subprocess` pone
comillas alrededor del argumento entero y `explorer` no lo entiende.

### Atajos

Tk atiende antes a la clase del widget que a `bind_all`, y en los campos de texto
`Ctrl+H` es borrar un carácter. Los atajos globales se enlazan también en las clases
de campo, donde **siempre** devuelven `"break"`, también cuando no toca atenderlos
(con un diálogo abierto): que no borren letras solo a veces. `Alt+↓` se enlaza en
`TSpinbox` por lo mismo: cambiaba el número.

### Configuración (formato 5)

`interfaz` (orden, panel abierto, ignorar espacios, reparto y tamaños), y
`nombre_carpeta` en favoritos y recientes. Los recientes llevan también `destino`, la
ruta real. El nombre de carpeta **no** se recuerda entre sesiones: arrancar con el de
la última vez metería sin querer otra extracción en esa carpeta.

### Probado (Windows 11, Python 3.14)

Por primera vez hay pruebas automáticas: `python -m unittest` desde la raíz. Copian
el `.py` a una carpeta temporal y lo importan desde allí, así que
`directorio_programa()` nunca es la carpeta real y no tocan ni el `config.json` ni
los datos de nadie. Las de interfaz crean la `Aplicacion` de verdad, sin `mainloop`;
`test_humo.py` recorre todas las pantallas cambiando de tema y comprueba que solo
haya una ventana.

La compatibilidad con Python 3.8 se ha comprobado analizando la sintaxis
(`ast.parse` con `feature_version`), no ejecutándolo en esa versión.

### Pendiente / posibles mejoras

- Devolver y Actualizar solo miran el primer nivel de la carpeta de copias.
- La búsqueda previa a la copia sigue en el hilo de la interfaz y no se puede
  cancelar.

Descartado a propósito: commits, ramas o historial de versiones propios. Eso ya lo
hace git.

---

## 4.0.0 · 2026-12-07 — Interfaz nueva

Fuera `tkinter`: la ventana pasa a HTML y CSS con pywebview (WebView2), con el diseño
y los temas de los ajustes de [BarraJ 4.0](https://github.com/jiahaoye04/BarraJ). Las
funciones son las de la 3.0. El código se copia de BarraJ y se adapta, no se comparte:
cada repositorio es independiente.

### Reparto

Lo que no necesita ventana ni Windows no importa `webview` ni `ctypes`.

| Módulo | Qué lleva |
|---|---|
| `rutas`, `nombres`, `filtros`, `grupos`, `git`, `historial` | Piezas sueltas de la lógica |
| `registro`, `extraccion`, `revision`, `aplicar`, `diferencias` | Registros, copiar, analizar, escribir y comparar |
| `config` | `config.json` y sus migraciones |
| `formulario` | De lo escrito en *Extraer* a datos, y al revés |
| `color`, `generador`, `temas`, `temas/*.json` | Temas |
| `textos` | Todos los textos; la página recibe el mismo diccionario |
| `tareas` | Trabajo en hilos |
| `puente` y `puente_*` | Lo que la página puede pedir, por secciones |
| `winapi`, `ventana` | Windows y pywebview |
| `web/` | La página: pinta y recoge, no decide nada |

### Ventana

- **Un solo proceso.** BarraJ necesita dos porque la barra sigue en tkinter; aquí
  pywebview tiene el hilo principal.
- Todo va en un HTML pasado con `html=`: sin eso, pywebview levanta un servidor local.
  La `Content-Security-Policy` no deja pedir nada fuera. Los nombres y las rutas
  vienen del disco y se ponen como texto, nunca como HTML.
- Se crea oculta y se enseña ya pintada, para que no haya un destello en blanco.
  `requestAnimationFrame` no corre en una ventana oculta: se usa `setTimeout`.
- Sin WebView2, pywebview abre Internet Explorer sin avisar. Se mira
  `webview.renderer` al arrancar, y se avisa con `MessageBoxW`. No hay interfaz de
  reserva.
- Posición y tamaño se guardan en píxeles físicos. Entre monitores con distinta
  escala, la ventana conserva sus píxeles. Si la posición ya no cae en ningún
  monitor, se centra en el principal.
- pywebview calcula el tamaño mínimo con la escala del monitor principal: se corrige
  con la del monitor en el que está la ventana.

### Puente y tareas

- pywebview llama a cada método del `Puente` en un hilo distinto. El estado
  compartido va con cerrojo.
- Todo lo largo es una tarea con identificador, y lo que tiene que decir sale por un
  solo sitio, `emitir(evento)`. Las pruebas le pasan uno propio y no necesitan
  ventana. Un error inesperado también es un evento: la página nunca se queda
  esperando.
- Si la página ya no espera una tarea, su resultado se descarta.
- Las colisiones de *extraer encima* se siguen decidiendo antes de copiar. Como ahora
  la planificación va en el hilo, la búsqueda previa también se puede cancelar: era
  un pendiente de la 3.0.

### Tabla y diferencias

Solo se pintan las filas visibles (lista virtual propia), tanto en las tablas como en
las diferencias. Medido con 6000 ficheros: extraer, 49 s (casi todo es abrir
ficheros); analizar, 13 s; devolver 1999, 7 s; el desplazamiento va fluido.

### Temas

Cada tema son unas semillas, y `generador.py` saca de ellas todos los colores en OKLCH,
con el contraste AA comprobado por código en cada texto. A los de BarraJ se suman los
de las tablas, la franja de aviso y las diferencias, que son rojo, verde y ámbar en
todos los temas, para no tener que aprenderlos en cada uno. De «Mi tema» se guardan las
semillas, no los colores.

### Configuración (formato 6)

- `tema` admite los temas nuevos y `propio`, y `tema_propio` lleva sus semillas.
- En `interfaz`, el tamaño por pantalla se sustituye por `ventana` y `maximizada`. Los
  tamaños de la 3.0 no se aprovechan: eran uno por pantalla y en otra unidad.
- Un `config.json` ilegible se copia a `config.estropeado.json` antes de empezar de
  cero.

Registros, textos base y copias guardadas no cambian de formato.

### Ejecutable

PyInstaller en modo carpeta: con `onefile` arranca más lento y salta más a menudo el
antivirus. `empaquetado/compilar.py` genera también el icono. La Action compila al
publicar una release, comprueba que la etiqueta coincide con `VERSION`, pasa las
pruebas y adjunta el `.zip`; lanzada a mano, solo compila. `ExtractJ.exe` guarda los
datos junto a sí mismo.

### Fallos encontrados

De la 3.0:

- `rmtree` no puede con los ficheros de solo lectura en Windows: las copias de
  originales así no se borraban y la limpieza se quedaba a medias. Ahora
  `borrar_carpeta()` les quita el atributo.
- *Actualizar* aplicaba sobre la carpeta del campo, que podía haber cambiado desde el
  análisis.
- Si fallaba la escritura de un original a medias, no quedaba apuntado como devuelto y
  no se podía deshacer. Ahora cuenta como aplicado si el original ha cambiado.

De la página:

- `Esc` sobre un `<select>` desplegado también volvía atrás.
- Las columnas de la tabla no cabían en ventanas estrechas: ahora encogen, salvo las
  que tienen que verse enteras.

### Supuestos

- El nombre es ExtractJ en todas partes.
- Las carpetas de búsqueda y los límites de las copias de seguridad se cambian solo en
  *Ajustes*. *Actualizar* y *Devolver* los enseñan, con un enlace.
- **← Volver** sale al entrar en una sección desde otra, no desde el menú.
- Entrar en *Devolver* desde un reciente cambia las carpetas que hubiera. La última
  extracción se propone sola mientras no se haya analizado ni tocado nada.
- Bajar el número de recientes o de copias pide confirmación solo si borra copias.
- *Ver ficheros* usa una sola columna «Carpeta del original».

### Probado (Windows 11, Python 3.14)

- 142 pruebas con `python -m unittest`, en carpetas temporales.
- La aplicación real, en un monitor al 100 %: todas las secciones, extraer (normal,
  encima y cancelando), cerrar a media extracción, conflictos, binarios, ficheros de
  más de 2 MB, deshacer con originales tocados, todos los temas y los atajos, con
  eventos de teclado enviados dentro de la página.
- Los diálogos de Windows para elegir carpeta y fichero, y recordar la ventana.
- Sin pywebview y sin WebView2, simulando que faltan.
- `ExtractJ.exe` sacado del `.zip`: abre, convierte un `config.json` de la 3.0 y
  extrae.

Sin probar: la ventana en un monitor con la escala por encima del 100 % y el paso
entre monitores de distinta escala; «Abrir» y «Mostrar en la carpeta» desde la ventana
(las pruebas usan dobles).

### Pendiente / posibles mejoras

- Devolver y Actualizar solo miran el primer nivel de la carpeta de copias.
- Al deshacer solo una parte, la devolución queda como deshecha y el resto no se puede
  restaurar desde el historial. Ya pasaba en la 3.0.
- ~~Al ejecutarlo desde el código, el icono es el de Python.~~ Hecho en la 4.2.
- Al restaurar una ventana abierta maximizada, crece unos píxeles (8×25 en la prueba).
  Parece cosa de WinForms con monitores de distinta escala, sin confirmar.

---

## 4.1.0 · 2026-12-15 — Nada se queda fuera

*Devolver al origen* solo sabía sobrescribir originales que existían. Lo que no
estaba en el origen (un fichero nuevo en la copia, un original borrado) se quedaba
fuera: *No registrado* se pintaba en *Sin cambios* y nadie lo veía. Esta versión lo
lleva a *Problemas* y deja crearlo o ignorarlo. De paso, las carpetas de *Devolver* y
*Actualizar* pasan a ser una lista guardada con casillas.

### Estados nuevos

| Estado | Cuándo | Pestaña |
|---|---|---|
| `crear` | No existe en el origen y hay un único destino conocido | Problemas, marcable |
| `ignorado` | Un problema que está en la lista de ignorados | Sin cambios |

`no_registrado` pasa de *Sin cambios* a *Problemas*. Los cinco estados de
`PROBLEMAS_DEVOLVER` (`crear`, `no_registrado`, `varios`, `no_encontrado`, `error`)
son los que se pueden ignorar.

### De dónde sale el destino

Todo pasa por `evaluar_devolucion()`, que ahora mira una lista `destinos` cuando no
hay `origen`:

- **Origen que ya no existe** (estaba en el registro): el propio origen pasa a
  `destinos`. Se queda `perdido` para saber que estaba registrado (al deshacer, el
  registro conserva la entrada) y para que *Elegir* abra el diálogo de fichero, por
  si lo han movido.
- **`.java` que no viene de la extracción** (`suelto`): `ubicar_por_package()`. Si
  raíz + package + nombre existe, es su original y se compara como *Sin referencia*;
  si no, `destinos_por_package()` se queda con las raíces que ya tienen más carpetas
  del package. Empate → varios destinos → `varios`, y se elige de la lista.
- **Lo demás**: *Elegir carpeta…*. El destino es carpeta + nombre; si ya existe, es
  el original.

Se busca por package también en las carpetas creadas por ExtractJ, no solo en las
preexistentes, pero **no por nombre**: un `.xml` nuevo con el mismo nombre que otro
del repo daría un original falso.

### Crear y deshacer

- `copia_seguridad()` marca `creado` y no copia nada. `devolver_ficheros()` crea las
  carpetas de `carpetas_que_faltan()` con `os.mkdir`, una a una, apuntando cuáles ha
  creado; si la copia falla y el fichero no llegó a existir, las quita.
- `separar_movidas()`: uno que se iba a crear se ha movido si ahora existe. No se
  pisa nunca.
- El marcador de la copia de seguridad guarda, por fichero creado, `creado`,
  `carpetas_creadas`, `registrado` y la huella que tenía el registro.
- `restaurar_originales()`: lo creado se guarda en `_antes_de_deshacer`, se borra
  (también si es de solo lectura) y se quitan sus carpetas de dentro hacia fuera,
  parando en la primera que no esté vacía. El registro de la carpeta de copias
  vuelve a como estaba: sin la entrada si no venía de la extracción.

La confirmación es **una pregunta aparte**, después de la de ramas y la de
sobrescribir, con *Cancelar* de serie y la opción de devolver solo lo demás. Las
carpetas que faltan se recalculan justo antes de preguntar.

### Ignorados

En `config.json`, `{nombre, ruta, fecha}`. La ruta es donde iría el fichero
(`destino` o `perdido`); sin ella, se reconoce por el nombre. Así sobrevive a una
extracción nueva, que crea otra carpeta de copias. `poner_ignorados()` se aplica al
final de cada análisis y al cambiar la lista desde Ajustes; guarda el estado de antes
en `antes` para volver a él.

### Selección múltiple

En `tabla()`, opcional (`multiple`), solo en la tabla de *Devolver*. `seleccion` es
un conjunto de ids aparte de `elegido`, que sigue siendo la fila del panel. El clic
derecho sobre una fila ya seleccionada no deshace la selección. Va separada de las
casillas a propósito: seleccionar no marca nada para devolver.

### Carpetas con casilla

`carpetas_devolver` y `carpetas_actualizar` en `config.json`, `[{ruta, activa}]`. Los
métodos del puente son los mismos para las dos pantallas, con la sección como primer
argumento (`entrar_carpetas`, `sumar_carpeta`, `quitar_carpeta`, `activar_carpeta`).
`carpetas_actualizar` es `None` hasta la primera vez que se entra: entonces se llena
con la Constante. Así un cambio de destino antes de esa primera vez se respeta.

*Actualizar* con varias carpetas guarda primero las versiones anteriores de todas y
solo después escribe: si una copia falla y se cancela, se borran las ya hechas y no
se ha tocado ninguna carpeta.

### Configuración (formato 7)

`carpetas_devolver`, `carpetas_actualizar` e `ignorados`. El 6 se lee con la lista
de *Devolver* vacía (se propone la última extracción, como antes), la de *Actualizar*
sin hacer y ninguno ignorado.

### Supuestos

- Al entrar desde un reciente (o desde *Devolver primero…*), esa carpeta queda como
  la única marcada y las demás se desmarcan, en vez de sustituir la lista: la lista
  es del usuario y ya no se pierde.
- Las carpetas marcadas que no existen siguen siendo un error al analizar: con una
  casilla, basta con desmarcarlas.
- Un ignorado sin ruta (un `.xml` sin carpeta elegida) vale para cualquier fichero con
  ese nombre.
- *Actualizar* pierde los campos «Dentro de» y «Nombre»: la Constante se edita en
  Ajustes, y el botón *Carpeta Constante* la añade a la lista.
- Versión menor aunque cambie dónde sale *No registrado*: no cambian ficheros, rutas
  ni requisitos, y la configuración se migra sola.

### Probado (Linux, Python 3.13, sin Windows)

- 159 pruebas con `python -m unittest` (17 nuevas). Fallan 2, que también fallan en
  `main` fuera de Windows porque usan rutas `C:\`. Como root falla además la de
  «solo lectura», porque root escribe igual.
- La página real en Chromium sin ventana, con el Puente de verdad sobre datos
  inventados: *Problemas*, selección con `Mayús`+clic, menú con «Ignorar 3
  ficheros», confirmación con carpetas, crear, desmarcar una carpeta, *Actualizar*
  con su lista y Ajustes. Sin errores de JavaScript.

Sin probar: la aplicación real en Windows (WebView2, diálogos de Windows, iconos y
casillas con su fuente).

### Pendiente / posibles mejoras

Las dos de esta versión (ignorar en *Actualizar carpeta* y *Elegir carpeta…* para varios
ficheros) están hechas en la 4.3.

---

## 4.2.0 · 2026-12-22 — Cada rama, su sitio

Cambiar de rama es cambiar de carpeta para quien usa `git worktree`, y cada favorito
llevaba la ruta completa: solo servía para una. Esta versión hace que ExtractJ entienda
que varias carpetas son el mismo repositorio. De paso, *Devolver* deja de cambiar el
formato de los originales, la carpeta de destino puede ser la elegida y hay logo.

### Workspaces: el modelo

- **Workspace**: `{id, nombre, raiz, manual}`. La raíz es la carpeta que contiene `.git`,
  y el id sale de su ruta. **Proyecto**: la carpeta común de git. El activo es por
  proyecto.
- `git.py` no ejecuta git: lee `.git` (carpeta o fichero), `commondir` y
  `worktrees/*/gitdir`. Desde git 2.48 esas rutas pueden ser relativas: se resuelven
  respecto a la carpeta del fichero que las contiene. Un submódulo no cuenta.
- `Workspaces.buscar()` lee el disco sin cambiar nada, y puede ir en un hilo; `poner()`
  apunta lo encontrado. Hasta la primera búsqueda (`listo`) no se anota ninguna ruta.
- Las raíces se comparan **por carpetas**, no por texto: `proyecto` es prefijo de
  `proyecto-feature`.
- Cada ruta de un grupo gana `proyecto` y `relativa`, y **conserva `ruta`** como última
  conocida: así la 4.1 abre un `config.json` de la 4.2.
- `clave_rutas()` y `clave_completa()` usan proyecto + relativa, y la estrella se enciende
  en cualquier workspace. `clave_reciente()` sigue con la ruta absoluta: una fila por
  workspace.
- Los borrados se recuerdan (30 como mucho, y siempre los manuales o con nombre propio)
  para saber de quién eran las copias.

**El primer activo.** Con el principal de serie, quien ya tenía favoritos por rama abría la
4.2 y extraía `main` sin querer. `estrenar_activos()` elige el del reciente más nuevo del
proyecto y lo apunta.

### Favoritos gemelos

Dos favoritos que eran el mismo en dos ramas coinciden al convertirlos. No se fusionan. Pero
al cargar uno, su ruta pasa a ser la del activo, y al guardar el desempate por ruta elegía
el otro: se sobrescribía el que no era. El formulario lleva ahora el id del último favorito
cargado, y ese gana. Al guardar un gemelo se conserva su ruta completa: con las dos iguales,
`_fusionar_favoritos_repetidos()` los juntaría al volver a abrir.

### Una carpeta por workspace

El nombre automático lleva el del workspace detrás, salvo en el principal. La red de
seguridad no mira el nombre, sino el **registro**: si en la carpeta hay copias de otra raíz,
no se vacía ni se copia encima sin preguntar.

### Devolver

- El registro (versión 4) guarda `raices` `{fichero: raíz}`. En los antiguos se deducen con
  `raices_de_registro()`: primero, si el original cae en un workspace conocido que ya no
  está; si no, subiendo hasta `.git`. Sin lo primero, un worktree borrado de **dentro** del
  repositorio pasaba por ser del principal, y se ofrecía recrear sus carpetas.
- `Traslado.llevar(original, raiz)` decide a qué workspace va cada copia. Con el
  interruptor en «el activo» se vuelve a analizar todo; las huellas hacen el resto: si allí
  es distinto, sale *Conflicto*.
- `sin_workspace`: la raíz ya no existe. Se comprueba al analizar, en `separar_movidas()` y
  justo antes de escribir. Nunca se crean carpetas fuera de una raíz que exista.
- Una carpeta puede tener copias de dos workspaces. `_que_se_apuntan()` decide cuáles
  cambian de dueño.
- *Deshacer* deja el registro **idéntico**: el marcador guarda `raiz` y `previo` (origen,
  huella, rama, raíz) por fichero, y la carpeta `_bases/`, los textos base. Las
  devoluciones de antes de la 4.2 siguen por el camino antiguo.

### Copias que chocan

`devolver_ficheros()` escribía las marcadas una detrás de otra. Con dos copias distintas del
mismo original quedaba la segunda, y la primera pasaba a *Cambió el original*, que no cuenta
como cambio sin devolver: la extracción siguiente vaciaba su carpeta sin avisar. Ya pasaba
en la 4.1, pero el interruptor lo ponía muy fácil.

`poner_choques()` agrupa por `normalizar_ruta(origen o destino)` después de cada análisis y
**desmarca** las que chocan; no es un estado, porque cada una conserva el suyo.
`_confirmar_choques()` se niega si aun así van dos. Las idénticas, o que solo difieren en el
formato, no chocan. Después de devolver una, las demás se vuelven a evaluar contra el original
nuevo.

### El formato del original

`registro.con_formato_de(original, copia)` es pura y devuelve `(bytes, no_caben)`:

- Un original solo ASCII no dice su codificación: manda la copia, sin el BOM, que sí se sabe
  que no estaba.
- Los saltos mezclados, o con `CR` sueltos, no se tocan. El salto final es contenido.
- Lo que no cabe en cp1252 no se convierte a medias: se pregunta.
- **Si la copia declara otra codificación** (`encoding` de XML, `pageEncoding` o
  `contentType` de JSP, `<meta charset>`, `@charset`), manda la de la copia. Sin esto, pasar
  un XML a UTF-8 a propósito daba una cabecera UTF-8 con bytes de Windows-1252, que ya no se
  puede abrir.

La copia queda con los bytes escritos, para que copia = original = referencia siga siendo
verdad. `h_nueva` es la huella de lo escrito; `h_local`, la de la copia de antes.
`poner_solo_formato()` va aparte, después de `evaluar_devolucion()`: quien reevalúe filas de
*Devolver* tiene que llamarla después, y luego a `poner_choques()`.

### Actualizar

- Las filas *Igual* apuntaban como referencia la huella de la copia **en ese momento**. Si se
  había editado tras analizar, la edición pasaba a ser la referencia y desaparecía de la vista.
  Ahora solo se apunta si copia y original coinciden al escribir.
- `copias_editadas()`: si una marcada tiene cambios sin devolver, se pregunta. Hace falta que
  haya referencia; sin ella no se sabe quién cambió.

### Carpeta de destino

`formulario.carpeta_final()` es la única función que calcula la ruta: antes se montaba por
separado al pintarla y al extraer. Una carpeta estrenada con *Usar esta carpeta* cuenta como
del usuario aunque estuviera vacía o la acabe de crear ExtractJ.

El fallo que se sospechaba del diálogo («coge la carpeta anterior a la elegida») **no se
reproduce** en Windows Server: devuelve la correcta sin tocar nada, seleccionándola y entrando
en ella. No se ha cambiado.

### Logo

- `extractj/recursos/`: `logo_16.png` está dibujado aparte, no es una reducción. Los tamaños
  grandes del `.ico` van por vecino más cercano (`python empaquetado/icono.py`).
- Windows agrupa los botones por AppUserModelID. Se pone con `ctypes` antes de crear ninguna
  ventana, y **no puede cambiar**: lo anclado dejaría de reconocerse.
- pywebview no aplica `icon=` en Windows: se pone `Form.Icon` en su hilo.

### Configuración (formato 8)

`workspaces`, `workspaces_activos`, `modo_destino`, `destino_aqui` y `respetar_formato`. El 8
no se anota al leer el fichero, sino tras la primera detección (`anotar_grupos()`).

### Pruebas en Windows sin un Windows delante

`.github/workflows/pruebas.yml` pasa en cada PR y en cada subida a `release/**`: `unittest`, la
aplicación abierta de verdad (`tests/humo.py`: WebView2 con datos temporales, manejada con
JavaScript), el `.exe` compilado y ese mismo guion sobre él. Las capturas quedan en el artefacto
`capturas` de cada ejecución.

### Supuestos

- Una carpeta escrita a mano de un workspace que no es el activo se extrae tal cual, con una
  nota. El plan decía «siempre el activo»; cambiar en silencio lo recién escrito sería peor.
- Un formulario o un grupo con la misma carpeta de dos workspaces no se mueve: es a propósito.
- La Constante cuelga del último destino de *Crear carpeta dentro*; usar una carpeta suelta no
  la mueve.
- Solo se crea un nivel de carpeta de destino, con permiso y con ficheros ya encontrados.
- Un fichero nuevo, sin registro, va al workspace del que salieron las demás copias de su
  carpeta.
- Repositorio *bare*: el principal es el que ya lo era o el que esté en `main` o `master`.
- Cambiar el nombre de un workspace cambia el de sus próximas carpetas de copias, no el de las
  que ya hay.

### Probado

- **Windows Server (GitHub Actions)**: todas las pruebas, la ventana desde el código y el
  `.exe`, el icono y la identidad, el diálogo de carpeta, y worktrees de `git worktree add`
  (detectarlos, cambiar, extraer y borrar uno).
- **Linux**: 251 pruebas. Fallan 3, que también fallan en `main` por no ser Windows (rutas
  `C:\`, mayúsculas) o por correr como root. La página real en Chromium sin ventana, con el
  Puente de verdad y datos inventados.

Sin probar: Windows 11 con barra de tareas, escalado y varios monitores; rutas de red y
unidades `subst`; repositorios enormes.

### Pendiente / posibles mejoras

- El original no se escribe de forma atómica: con el disco lleno puede quedar cortado. Se avisa
  y *Deshacer* lo recupera. `escritura_atomica()` cambiaría permisos y enlaces: con cuidado.
- Un worktree borrado cuya carpeta sigue ahí sin `.git` (en Windows pasa con ficheros abiertos)
  no se da por borrado: los originales que queden salen *Cambiado*.
- Un worktree de dentro del repositorio borrado **antes** de instalar la 4.2 no se conoce: sus
  copias salen como *No está en el origen*.
- Las capturas de Extraer y Devolver del README son de la 4.0: faltan el logo y el selector.
  Hay que hacerlas en Windows 11, por los iconos.

---

## 4.3.0 · 2026-12-22 — Lo que has cambiado

Después de devolver, el panel decía «Son iguales», que es cierto y no sirve de nada. Esta
versión enseña qué ha cambiado en cada original y cierra tres cosas pendientes: el aviso de
la Constante, ignorar en *Actualizar* y ubicar varios ficheros a la vez.

### Devueltos

- `fila["respaldo"]` es la ruta del original de antes en la copia de seguridad, o `''` si se
  creó. `_comparar()` lo usa con `estado == "devuelto"` en cualquier pestaña; los títulos
  salen de `dif_lados.devuelto_*` y `dif_lados.creado_*`.
- El progreso `hecho` lleva `devueltas`, los ids de esta vez: la página salta al primero de
  esos, no al primero de los devueltos antes en la misma sesión.
- **Pliegues.** `diferencias.pliegues_de_filas()` es pura: `[(desde, hasta)]` de las líneas
  iguales a más de `LINEAS_CONTEXTO` (3) de un cambio. Una sola línea no se pliega: la marca
  ocuparía lo mismo. La página compone la lista que se ve; la lista virtual no cambia. Al
  copiar por encima de un pliegue se copia su marca, no lo escondido.
- Si *Devueltos* se queda vacía (otro análisis, deshacer), se vuelve a la pestaña de antes.

### Ignorados por pantalla

Cada entrada gana `en`. En *Devolver* se siguen reconociendo por el nombre y por dónde irían.
En *Actualizar*, por la ruta de la **copia**: su carpeta es siempre la misma, y en otra puede
haber un fichero distinto con el mismo nombre.

Elegir un original o una carpeta quita la entrada. Sin eso, el fichero volvía a ignorarse solo
en cuanto se repasaba la lista (al ignorar otro), y perdía la marca sin decir nada.

### Carpeta para varios

`_elegir_carpeta_para()` prepara copias de las filas con `_con_original()` y las pone todas de
una vez con `_poner_elegidos()`. El orden importa: `poner_solo_formato()` y luego
`poner_choques()`.

**Lo confirmado no cambia.** Comparar los elegidos puede tardar, y mientras tanto se podía
pulsar *Devolver*: el diálogo decía «se va a crear A» y se acababa sobrescribiendo B, porque
las filas son las mismas. La página se bloquea mientras se elige, y `Revision.aplicando` hace
que `_poner_elegidos()` no toque nada si ya se está devolviendo o actualizando.

### Aviso de la Constante

- `revision.originales_cambiados()`: al copiar se conserva la fecha, así que si el original
  tiene la fecha y el tamaño de su copia no se abre. Las huellas de los demás se recuerdan en
  memoria. 5.000 ficheros sin cambios: 0,03 s en Linux con disco local.
- El identificador de cada cambio sale de la ruta y de las huellas de antes y de ahora. Los que
  se cierran van a `constante_vistos` (5.000 como mucho). La franja vuelve si hay alguno que no
  esté ahí, y entonces los cuenta todos.
- `_de_fondo` guarda la revisión en marcha (esta y la de *Recientes*). Antes de escribir,
  `_parar_revision()` la cancela y espera a que suelte los ficheros: en Windows, uno abierto no
  se puede sustituir.
- *Actualizar* ya no exige carpetas de búsqueda si todas las marcadas tienen registro, ni que
  existan todas. Una que solo está en `main` no existe con otra rama activa, y el botón de la
  franja acababa en un error sin forma de atenderla.

### La codificación que declara el fichero

La 4.2 escribía los bytes de la copia tal cual si las declaraciones no coincidían. Pero un
editor que guarda siempre en UTF-8 no hace caso de la cabecera: el original quedaba en UTF-8
diciendo `windows-1252`. Ahora se decide **en qué codificación se escribe**, no qué bytes
(`_codificacion_de_destino()`):

- Si declaran lo mismo, la del original.
- Si la copia declara otra, esa. ISO-8859-1 se trata como Windows-1252, que la contiene.
- Si la copia deja de declararla, la del original; salvo en un XML, que sin declaración es
  UTF-8.
- Si el original es solo ASCII, la que declare la copia; si no dice ninguna, la que traiga.
- Lo que no se sabe leer o escribir (UTF-16, una desconocida, o una copia que ni es UTF-8 ni
  sale de Windows-1252) se deja como en la copia.

En un JSP, `<meta>` habla de la respuesta y no se mira. Pero si solo uno de los dos lados tiene
`<%`, se mira en ambos: añadir un `taglib` parecía quitar la declaración.

### Configuración (formato 9)

`en` en cada ignorado (los de antes, `"devolver"`) y `constante_vistos`. La 4.2 no conoce `en` y
lo quita al guardar: a la vuelta, los de *Actualizar* pasan por ser de *Devolver*, con la ruta de
la copia. Ahí no esconden nada, porque esa ruta no es la de ningún original.

### Supuestos

- «Ahora» es el original en el disco en ese momento, no como quedó al devolver.
- Si las diferencias están plegadas, no se abren solas al devolver.
- La franja no cuenta lo que la copia ya tiene igual, ni las copias borradas.
- El BOM es el del original también cuando cambia la codificación declarada. Al pasar a
  Windows-1252 se quita.
- Una copia borrada después de analizar en *Actualizar* se vuelve a traer si está marcada.

### Probado

- **Windows Server (GitHub Actions)**: todas las pruebas; la ventana abierta de verdad con la
  franja, devolver, el salto a *Devueltos* y *Actualizar* desde la franja; y el `.exe`.
- **Linux**: todas las pruebas; fallan las mismas 3 que en la 4.2, y por lo mismo. La página
  real en Chromium sin ventana, con el Puente de verdad y datos inventados.

Sin probar: Windows 11, el escalado, varios monitores, carpetas de red, unidades `subst` y el
repaso al volver a la ventana.

### Pendiente / posibles mejoras

- Siguen abiertas la escritura no atómica del original, el worktree borrado que deja restos sin
  `.git` y las capturas del README (ver la 4.2).

**Descartado: exportar los cambios como `.patch`.** Estaba apuntado desde la 3.0. Después de
devolver, `git diff` ya da ese diff.

---

## 4.4.0 · 2026-12-24 — A dos columnas

*Devolver al origen* es de lo que más se usa, y lo ponía todo a lo ancho con muy poca altura.
Pasa a dos columnas, lo creado tiene su estado y, si dos copias van al mismo original, se elige
una en la propia lista.

### Creado

`creado` es un estado de la fila (tono de hecho, en `hechos`), no un matiz de `devuelto`. Todo lo
que comparaba con `"devuelto"` mira los dos. Si se edita y se devuelve otra vez ya es *Devuelto*;
si se deshace, *No está en el origen*. El historial guarda `creados`; las entradas de antes no lo
tienen y salen como siempre.

### Dos columnas

- **Medida**, con ficheros y líneas que se ven enteros en *Devolver*, al 100 %:

  | Página | 4.3 | 4.4 |
  |---|---|---|
  | 1180×800 | 4 y 7 | 10 y 26 |
  | 1164×761 (lo que deja libre la ventana de serie) | 4 y 6 | 9 y 24 |
  | 760×520 (mínima) | 2 y 3 | 2 y 3 |

- **Cuándo se apila**: por debajo de 780 px para las dos (`ANCHO_DOS_COLUMNAS`), o con las
  diferencias plegadas. Se mira el ancho del reparto, no el de la ventana: el menú también se
  encoge.
- **Cuándo vuelven las columnas**: con 760 px de lista. Apilada, con 560, porque ahí lo que
  falta es alto y una fila de columnas ocupa 32 px en vez de 44.
- `reparto_ancho` es una clave nueva. `reparto` es una fracción del **alto** y sigue valiendo
  para cuando está apilado: leerla como ancho habría dejado la lista en un sitio que nadie eligió.
- La lista virtual admite cambiar el alto de los renglones sin perder el sitio: `poner(n, alto)`.

### En línea

- La comparación de Python no cambia: sigue siendo de renglones con sus dos lados. `componer()`
  arma en la página lo que se ve, y por eso cambiar de vista no vuelve a comparar.
- En *Actualizar* entra lo del **original**, que es el lado izquierdo. `deLado()` le da la vuelta
  para que lo que entra vaya en verde y con `+`.
- Los números y los signos no se pueden seleccionar: al copiar no van. Si la selección cruza un cambio, van las líneas de los dos lados, como se ven.

### Varias copias del mismo original

`poner_choques()` ya sabía cuáles eran (4.2). Ahora `fila["choca"]` es el sitio al que van, y sirve
de clave del grupo.

- **Nunca hay dos marcadas desde la pantalla**: `marcar()` quita las demás del grupo.
  `_confirmar_choques()` se queda como última defensa, con sus pruebas (marcan por dentro).
- `juntar_grupos()` pone las del grupo seguidas, donde cae la primera según el orden elegido. En
  *Marcados* solo se ve la elegida, así que va como una fila más.
- La página inserta la fila del título, que no se elige ni se marca: la tabla la salta con las
  flechas, con `Mayús` y con `Ctrl+A`.
- Si las carpetas se llaman igual, se distinguen por su ruta entera.

### No elegida

Es un estado que **se deduce** de una anotación en el registro de la carpeta de la copia:
`no_elegidas = {nombre: {"huella", "original"}}`.

- **Vale solo si coinciden la huella y el original.** Con la huella sola, una copia descartada en
  un workspace habría dejado de avisar también en el suyo, y ahí ese trabajo sigue pendiente.
- **Se apunta después de escribir**, y solo las del grupo de lo que se ha devuelto de verdad. Si
  algo falla antes, no se descarta a nadie.
- **Se compara con la huella del análisis**: si se ha guardado algo entre analizar y devolver, no se
  apunta. Nadie ha visto esos cambios.
- Si el original ya no existe, la copia vuelve a *No está en el origen*: puede ser lo único que
  queda.
- **Deshacer** la recupera: el marcador de la copia de seguridad lleva `otras_copias`. Los de antes
  no lo tienen, y no pasa nada. Solo se quita si sigue descartada por ese mismo original.
- Una anotación ilegible o a medias no cuenta. Ante la duda, la copia sale como pendiente.

**Nada la borra sin avisar.** `cambios_sin_devolver()` la cuenta en los avisos de vaciar y de
extraer encima, y `copias_editadas()` en el de *Actualizar*. La marca de *Recientes* pide lo mismo
con `no_elegidas=False`, porque solo habla de lo pendiente.

### Fallos encontrados

- `cambios_sin_devolver()` se saltaba lo que está en el registro sin huella. Es lo que deja un
  fichero nuevo al que se le elige original y no se devuelve: antes de elegirlo contaba como nuevo
  y después no contaba. Ahora cuenta si la carpeta la creó ExtractJ, que son las que se vacían.
- Con la pantalla ampliada asomaba un píxel de la fila de debajo encima de la cabecera fija.
  Chromium redondea hacia fuera el recorte de la caja que se desplaza; ni una sombra ni subir la
  cabecera lo tapan. Se recorta ese píxel (`clip-path`).

De la revisión, antes de publicar:

- **Dos copias elegidas en un grupo.** Con dos en conflicto por culpa de una tercera, deshacer la
  devolución de esa las volvía a evaluar: pasaban a *Cambiado*, que se marca solo, y como
  conservaban su `choca` la marca pasaba por una elección del usuario. No se perdía nada
  (`_confirmar_choques()` lo paraba), pero la pantalla decía otra cosa. Ahora entran en el grupo
  como si fueran nuevas, y hay que volver a elegir.
- **Una no elegida sin huella y que no se puede leer** no contaba al vaciar: `None == None`. Lo que
  no se puede leer cuenta siempre.
- `apuntar_no_elegidas()` tomaba un registro ilegible por uno que no existe y escribía encima uno
  nuevo. Ahora falla, no lo toca y se dice en el resumen (`registro_para_cambiar()`).
- Si al deshacer no se puede cambiar el registro de una descartada, se dice cuál es y cómo
  recuperarla. Antes se callaba.

### Configuración (formato 10) y registro (formato 5)

`diferencias_vista` (`"linea"`), `reparto_ancho` y, en el registro, `no_elegidas`. Los de antes se
leen igual: lo que falta toma su valor de serie. La 4.3 lee un registro 5 y, si lo escribe, pierde
`no_elegidas`: esas copias salen otra vez como pendientes. Si la 4.3 deshace una devolución de la
4.4, las descartadas siguen como *No elegida* al volver; se recuperan con el clic derecho.

### Supuestos

- «Añadir» junta en un menú los botones de sumar carpetas, y cuánto se guardan las copias de
  seguridad va en la ayuda del botón *Devolver*.
- La carpeta de cada copia solo sale en su fila si hay de más de una.
- La explicación de la fila ocupa tres renglones como mucho; entera, en su ayuda.
- Elegir un original a mano para una copia no elegida es volver a tenerla en cuenta.
- La franja de «elige cuál» se queda mientras falte algún grupo por elegir, y se quita con el
  último.
- Dos copias iguales entre sí y una distinta forman un grupo de tres. Al elegir una de las
  iguales, la otra queda *Igual*.

### Probado

- **Windows Server (GitHub Actions)**: todas las pruebas; la ventana de verdad con las dos vistas,
  elegir entre dos copias, devolver y *No elegida*; y el `.exe`.
- **Linux**: todas las pruebas; fallan las mismas 3 que en la 4.3, y por lo mismo. La página real
  en Chromium sin ventana, con el Puente de verdad y datos inventados: a 760×520, 900, 1020,
  1180×800 y 1920×1040; al 100, 125 y 150 %; en claro y en oscuro; con 0, 5 y 4.000 filas. Con
  4.000, el peor fotograma al desplazarse fue de 21 ms.

Sin probar: Windows 11, la escala de Windows de verdad y mover la ventana entre monitores.

### Pendiente / posibles mejoras

- Con el original borrado, si una de las copias del grupo está como se extrajo, al crear la otra
  queda *Cambió el original* y no *No elegida*, y al vaciar su carpeta no se avisa. No es trabajo
  del usuario, pero sí el contenido del original que se borró.
- Lo que ya coincidió una vez con su original no avisa al vaciar, aunque el original haya cambiado
  después por otra vía (git, o deshacer devoluciones en otro orden). Viene de antes.
- *Actualizar* no avisa de una copia sin huella en una carpeta hecha a mano: la guarda antes de
  sustituirla, pero no lo dice. Viene de antes.
- Siguen abiertas la escritura no atómica del original y el worktree borrado que deja restos sin
  `.git` (ver la 4.2).
- **La captura de *Devolver* del README es de la 4.0** y ya no se parece. Tiene que ser de Windows
  11, por los iconos. La de *Extraer* también es de entonces.
