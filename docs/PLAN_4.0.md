# Plan de trabajo · ExtractJ 4.0.0 «Interfaz nueva»

> Documento de trabajo para **Claude Code**. Contiene el contexto, las reglas
> de trabajo y la especificación de la 4.0.0, acordada con el autor el 7 de
> diciembre de 2026. Léelo entero, junto con `CLAUDE.md`, antes de tocar
> código. Este plan manda sobre `CLAUDE.md` en lo que se contradigan.
>
> Al terminar, este fichero **no** va a `main`: lo que siga siendo útil pasa a
> `docs/NOTAS_TECNICAS.md` y el fichero se borra (ver §10).

---

## 0. Resumen en una línea

ExtractJ deja tkinter: **toda la interfaz pasa a HTML/CSS con pywebview**, con
el mismo diseño que los ajustes de BarraJ 4.0 (menú lateral, tarjetas,
tipografía Segoe UI Variable, temas como variables CSS), **los 8 temas de
BarraJ más «Mi tema» y «Sorpréndeme»**, el código se reparte en un paquete
`extractj/` y se publica también como `ExtractJ.exe`. **Mismas funciones que la
3.0.0**: lo nuevo de verdad es la cara.

---

## 1. Contexto

### Punto de partida

- `main` está en la **3.0.0 «Todo a la vista»**: `ExtraerFicheros.py` (un solo
  fichero, ~8 000 líneas, solo biblioteca estándar, Python 3.8+) y
  `ExtraerFicheros.bat`. Pruebas en `tests/`. El cuaderno técnico
  (`docs/NOTAS_TECNICAS.md`) explica cada decisión de la 3.0: léelo, sobre todo
  la entrada 3.0.0.
- El código ya está bastante separado: hasta la línea ~2 320 casi todo son
  funciones sin Tk (rutas, registro, huellas, base `_base_extractj.zip`, rama
  de git, análisis de Actualizar y Devolver, orden y grupos, construcción del
  diff lado a lado, extracción encima, historial, filtros). De ahí en adelante
  están `Configuracion` y la interfaz en tkinter (`Pantalla`,
  `PanelDiferencias`, `TablaRevision`, `PantallaDevolver`, `PantallaActualizar`,
  `PantallaHistorial`, `PantallaContenido`, diálogos y `Aplicacion`).

### La referencia visual: BarraJ 4.0.0

El autor tiene BarraJ clonado **en la carpeta de al lado** (`../BarraJ`). Si no
estuviera, clónalo en una carpeta temporal
(`https://github.com/jiahaoye04/BarraJ`), en solo lectura: no se toca. Es la
referencia de diseño y de técnica. Léete al menos:

| De BarraJ | Para qué |
|---|---|
| `barraj/web/index.html`, `estilo.css`, `pagina.js` | Estructura de la página, estilo, componentes (menú lateral, tarjetas, filas, botones, campos, segmentos, selector de color) y cómo se pintan los textos |
| `barraj/ventana.py` | Ventana pywebview: HTML incrustado con `html=`, CSP, `Puente` (`js_api`), ventana oculta hasta que la página está pintada, comprobación de WebView2, barra de título oscura, `os._exit` al cerrar |
| `barraj/color.py`, `barraj/generador.py`, `barraj/temas.py`, `barraj/temas/*.json` | Temas como datos, generación de tokens en OKLCH con contraste WCAG AA, «Mi tema» desde un color, desde el acento de Windows y al azar |
| `barraj/winapi.py` | Tema de Windows, color de acento, barra de título oscura, DPI, traer al frente |
| `barraj/textos.py` | Textos centralizados |
| `empaquetado/`, `.github/workflows/release.yml`, `BarraJ.pyw` | Compilar el `.exe` con PyInstaller y adjuntarlo a la release |
| `docs/NOTAS_TECNICAS.md`, entrada 4.0.0 | Lecciones de pywebview ya aprendidas (ver §2) |

**Se copia y se adapta, no se comparte**: cada repo es independiente. Al
copiar, quita todo lo que sea solo de la barra (paletas de trabajo y descanso,
burbujas, `barra_fondo`, vista previa, canal entre procesos). Indica en el
comentario de cabecera de cada fichero copiado que viene de BarraJ.

---

## 2. Lecciones ya aprendidas (en BarraJ 4.0 y en ExtractJ 3.0)

- Todo va en **un solo HTML** pasado con `html=`: sin eso, pywebview levanta un
  servidor local. Una `Content-Security-Policy` que no deje pedir nada fuera.
- Los datos van en un `<script type="application/json">` con `<` escapado, y
  los textos se ponen como nodos (`textContent`), **nunca** como HTML: nombres
  de fichero y rutas vienen del disco.
- La ventana se crea **oculta** y se enseña cuando la página está pintada: sin
  destello en blanco. `requestAnimationFrame` no corre en una ventana oculta:
  usa `setTimeout`.
- Sin WebView2, pywebview abre Internet Explorer sin avisar aunque se le pida
  `edgechromium`. Se comprueba `webview.renderer` al arrancar y se avisa.
- `* { box-sizing }` no alcanza a `::before` ni a `::after`.
- Al cerrar, los hilos de .NET a veces no acaban solos: `os._exit(0)`.
- `<input type="month">` y parecidos salen en el idioma de Windows: si hace
  falta un control así, se hace propio.
- Aquí **no hay tkinter**, así que, a diferencia de BarraJ, basta **un solo
  proceso**: pywebview tiene el hilo principal y no hace falta canal.
- Los métodos del `Puente` que llama la página se ejecutan en hilos de
  pywebview, no en el principal. El estado compartido (configuración, análisis
  en curso) va protegido con un cerrojo.
- De ExtractJ 3.0 sigue valiendo todo lo de la lógica: rutas con
  `normalizar_ruta()`, escritura atómica, cancelación por flag que el hilo
  comprueba, descartar resultados de un análisis que ya no se mira.

---

## 3. Reglas de trabajo para esta versión

1. **Autonomía total, de principio a fin.** El autor no va a responder
   durante el trabajo: no le preguntes ni le pidas permiso para nada, tampoco
   para subir, fusionar o publicar. Tienes todos los permisos sobre el repo
   para terminar la versión. Si algo es ambiguo, decide lo más razonable y
   coherente con el resto, **apúntalo como supuesto** y sigue.
   - Excepción: nada que pueda borrar o sobrescribir ficheros del autor fuera
     del repo. Para probar, carpetas temporales.
2. **Rama:** `release/4.0.0` (ya existe y contiene este plan y `CLAUDE.md`).
3. **Commits:** uno por paso con sentido propio, en castellano, con el estilo
   `4.0.0 · Qué cambia`. Autor `jiahaoye04 <jiahaoye0427@gmail.com>`
   configurado en el repo local; compruébalo con `git log`. Sin
   `Co-Authored-By`.
4. **Push solo al final** (§10), cuando todo esté probado.
5. **Dependencias:** solo `pywebview` en la app. `pyinstaller` y `pillow`, solo
   para compilar.
6. **Estilo del código:** identificadores y comentarios en castellano, como
   hasta ahora. Los textos de la interfaz pasan a tener **ortografía correcta**
   («Última extracción», «Añadir carpeta»): la regla de la 3.0 de escribirlos
   sin tildes era solo por coherencia dentro del `.py` viejo.
7. **Paridad primero.** Esta versión no añade funciones. Si ves una mejora
   clara, apúntala en «Pendiente / posibles mejoras» de NOTAS_TECNICAS y en tu
   mensaje final; no la implementes, salvo que sea necesaria para que la
   pantalla nueva funcione bien.

---

## 4. Alcance de la 4.0.0

Es versión **mayor**: cambian la interfaz entera, los ficheros del programa,
el lanzador y el requisito de Python (3.11+ y pywebview).

| Bloque | Contenido |
|---|---|
| A | Paquete `extractj/` y nombre unificado ExtractJ |
| B | Ventana pywebview y puente con Python |
| C | Diseño: estilo de BarraJ, menú lateral y navegación |
| D | Temas: los de BarraJ, «Sistema», «Mi tema» y «Sorpréndeme» |
| E | Pantallas: Extraer, Devolver, Actualizar, Historial, Ver ficheros, Ajustes |
| F | Diálogos dentro de la página |
| G | Atajos, menú contextual y acciones de Windows |
| H | Configuración v6 y datos del usuario |
| I | Ejecutable y GitHub Action |

---

## 5. Especificación

### A. Paquete y nombre

- El `.py` único se reparte en un paquete `extractj/`. Estructura orientativa
  (ajústala si ves algo mejor y apúntalo):

  | Módulo | Contenido |
  |---|---|
  | `__main__.py` | Arranque (`python -m extractj` y lanzadores) |
  | `version.py` | `NOMBRE_APP = "ExtractJ"`, `VERSION = "4.0.0"` |
  | `rutas.py` | Carpeta del programa y de los datos, `normalizar_ruta`, `esta_dentro` |
  | `config.py` | `Configuracion` sin Tk, migraciones (v6, ver H) |
  | `nombres.py` | Extensiones, nombre de la carpeta de extracción, `{EXT}`, validación |
  | `registro.py` | Registro de orígenes, huellas, escritura atómica, base `_base_extractj.zip` |
  | `git.py` | Rama del origen |
  | `filtros.py` | Filtros y búsqueda de ficheros |
  | `extraccion.py` | Extraer, extraer encima, colisiones, deshacer, cancelar |
  | `revision.py` | Análisis de Devolver y Actualizar, estados, orden, grupos, devolver, deshacer devolución, copias de seguridad |
  | `diferencias.py` | Filas lado a lado, trozos dentro de la línea, lectura UTF-8/cp1252, binarios |
  | `historial.py` | Historial y exportación CSV |
  | `color.py`, `generador.py`, `temas.py`, `temas/*.json` | Temas (bloque D) |
  | `winapi.py` | `ctypes`: tema y acento de Windows, barra de título, portapapeles, «mostrar en la carpeta» |
  | `textos.py` | Todos los textos de la interfaz |
  | `puente.py` | Lo que la página puede pedir (bloque B) |
  | `ventana.py` | Crear la ventana y montar el HTML |
  | `web/` | `index.html`, `estilo.css` y el JavaScript, que puede ir en varios ficheros (por pantalla) que se incrustan en orden |

- **La lógica se mueve, no se reescribe.** Primero se traslada tal cual y las
  pruebas de lógica siguen pasando; después se adapta lo que haga falta.
- **Nombre unificado ExtractJ** (como hizo BarraJ en su 3.0): ventana,
  textos, documentación y lanzadores. `ExtraerFicheros.py` y
  `ExtraerFicheros.bat` desaparecen; entran `ExtractJ.pyw`, `ExtractJ.bat`
  (con el marcador `{your_location}`) y `ExtractJ.exe`. Los ficheros de datos
  que ya se llaman `_origenes_extractj.json` y `_base_extractj.zip` no cambian.
  *(Propuesta de Claude, ya aceptada como supuesto: se destaca en el mensaje
  final por si el autor quiere cambiarla después.)*
- `README` y notas: «ExtractJ (antes Extraer Ficheros)» la primera vez.

### B. Ventana y puente

- Una sola ventana, como en la 3.0: una sola entrada en la barra de tareas.
- `ventana.py` sigue el patrón de BarraJ (§2): HTML incrustado, CSP, oculta
  hasta pintar, comprobación de WebView2, barra de título oscura según el
  tema, DPI por monitor.
- **Tamaño y posición** de la ventana se recuerdan en la configuración (ya no
  hay un tamaño por pantalla). Si la posición guardada cae fuera de los
  monitores actuales, se centra en el principal.
- **Puente (`js_api`):** métodos pequeños que reciben y devuelven JSON:
  cargar datos, validar un campo, analizar, extraer, devolver, actualizar,
  pedir el diff de un fichero, abrir o mostrar rutas, elegir carpeta, guardar
  ajustes… Toda validación y todo cálculo están en Python y se prueban sin
  ventana. La página no decide nada que importe.
- **Trabajo largo** (análisis, extracción, Recientes con cambios, diff de
  ficheros grandes): un hilo por tarea con su identificador. El progreso y el
  resultado llegan a la página con `evaluate_js`, a través de una única
  función de entrada (por ejemplo `recibir(evento)`), con JSON escapado. Si la
  página ya no espera esa tarea (se ha cambiado de pantalla o de fichero), el
  resultado se descarta, como en la 3.0.
- Un error inesperado en Python no deja la página colgada: llega como evento
  de error y se ve un mensaje.
- Faltan `pywebview` o WebView2: mensaje claro con `MessageBoxW` (como
  BarraJ, `winapi.mensaje_error`) con cómo instalarlo, y salir. **No hay
  interfaz de reserva en tkinter.**

### C. Diseño y navegación

- **Mismo aspecto que los ajustes de BarraJ 4.0**: misma rejilla (menú lateral
  a la izquierda y página a la derecha), tarjetas, filas, botones, campos,
  segmentos, tipografía, iconos de Segoe Fluent Icons, foco visible,
  transiciones suaves. Copia `estilo.css` y amplíalo con lo que ExtractJ
  necesita (tablas, pestañas, panel de diferencias, barra de progreso,
  franjas de aviso, diálogos).
- **Menú lateral** con las secciones: **Extraer** (la pantalla principal),
  **Devolver al origen**, **Actualizar carpeta**, **Historial** y, abajo,
  **Ajustes**, con la versión al pie como en BarraJ.
- **«← Volver»** queda solo para entrar en un detalle desde una sección: Ver
  ficheros de una extracción, la carpeta de un reciente, etc. Con `Esc` y
  `Alt+←`, como en la 3.0.
- Cambiar de sección **no destruye** el estado de las demás: si vuelves a
  Devolver, la tabla, la pestaña, el orden y la selección siguen como estaban.
  Un análisis en curso de una sección que se abandona se cancela, como en la
  3.0.
- Mientras se extrae, la navegación está desactivada, como en la 3.0.
- Las tablas con muchas filas deben ir fluidas. Mide con varios miles de filas
  (Ver ficheros de un árbol grande); si va lento, pinta solo las filas
  visibles (lista virtual).
- Iconos y emojis con mesura: el aspecto es el de una app de Windows 11
  cuidada, no el de una web de marketing.

### D. Temas

- Opciones de **Tema** en Ajustes → Apariencia, cada una con su muestra, como
  en BarraJ: **Sistema** (sigue al modo de apps de Windows, en caliente),
  **Claro, Oscuro, Medianoche, Sakura, Bosque, Terminal, Café, Alto contraste**
  y **Mi tema**.
- **Crear mi tema**, igual que en BarraJ: **desde un color** (selector),
  **desde el acento de Windows** y **Sorpréndeme** (semillas al azar). Al
  crear uno se aplica al momento como «Mi tema»; se guardan sus **semillas**
  en la configuración, no los colores.
- Todo el color sale de los **tokens** del tema, que la página pone como
  variables CSS: cambiar de tema es cambiar variables y se ve al instante, sin
  recargar.
- **Tokens nuevos que necesita ExtractJ**, generados también por
  `generador.py` a partir de las semillas y con el contraste comprobado por
  código, para todos los temas (también los de fichero) y para «Mi tema»:
  - Diferencias: línea borrada, añadida, cambiada, hueco, y el segundo nivel
    para los trozos que cambian dentro de una línea. El texto debe leerse en
    AA sobre todos ellos.
  - Estados de la tabla (Conflicto, Cambiado, Problema, Hecho…) y la franja de
    aviso (rama distinta, avisos de extraer).
  - Los colores de diferencias son de la familia habitual (rojo, verde, ámbar)
    en todos los temas, ajustados a su luminosidad, para que no haya que
    aprenderlos de nuevo en cada tema. En «Alto contraste», más marcados.
- La barra de título de Windows se pone clara u oscura según la base del tema.

### E. Pantallas

Paridad con la 3.0: **todo lo que hoy se puede hacer se sigue pudiendo hacer**,
con los mismos textos de ayuda (reescritos con tildes) y las mismas reglas.
Usa las pantallas de la 3.0 como especificación funcional y
`docs/NOTAS_TECNICAS.md` y el README como descripción del comportamiento.

- **Extraer:** orígenes (varias rutas, añadir y quitar), extensión, filtros,
  subcarpetas, destino, **nombre de carpeta** con `{EXT}`, el automático en
  gris y la validación en línea, la línea «Se creará: …» con si ya existe y
  qué se hará, favoritos (guardar, renombrar, quitar, estrella encendida si la
  identidad coincide), recientes con la marca **`✎ N`** y su tooltip, número
  de recientes, «Abrir la carpeta al terminar», **Extraer** con barra de
  progreso y **Cancelar**, aviso de cambios sin devolver antes de extraer,
  «Última extracción».
- **Devolver al origen** y **Actualizar carpeta:** la tabla común de la 3.0
  (casillas, orden por columnas con flecha, Estado por importancia, pestañas
  por grupos con contador, *Marcar cambiados* / *Ninguno* sobre lo visible),
  explicación del fichero seleccionado, franja de rama distinta y
  confirmación antes de devolver en otra rama, **panel de diferencias** plegable
  y con reparto de alto ajustable, lado a lado con números de línea, scroll
  sincronizado (en HTML puede ser una sola tabla de dos columnas), resumen
  «+12 −4 · 3 bloques», `Alt+↓`/`Alt+↑`, «Ignorar espacios y finales de
  línea», selector de comparación para Conflicto con los tooltips de por qué
  está desactivado, binarios, «Comparar igualmente» por encima de 2 MB.
  Actualizar con sus raíces de búsqueda y «Elegir original…»; Devolver con sus
  copias de seguridad, versiones viejas y retención.
- **Historial:** lista, filtro, exportar CSV, rama de cada extracción, vaciar,
  **Deshacer devolución**, Ver ficheros.
- **Ver ficheros** (detalle con Volver): la lista de una extracción, con su
  menú contextual.
- **Ajustes** (nueva como sección):
  - **Apariencia:** tema y «Crear mi tema» (bloque D).
  - **General:** lo que hoy está repartido por las pantallas y es de
    configuración, no de una operación concreta: carpeta de copias guardadas,
    número de recientes, retención de devoluciones (días y máximo), raíces de
    búsqueda de Actualizar, carpeta Constante por defecto.
  - Donde estos ajustes se usan (por ejemplo, Actualizar sin raíces de
    búsqueda), un enlace lleva a su sitio en Ajustes. *(Supuesto propuesto: si
    al probar resulta más cómodo dejar alguno también en su pantalla, se
    deja.)*
- Estados vacíos cuidados: sin favoritos, sin recientes, sin historial, nada
  que devolver… con una frase que diga qué hacer.

### F. Diálogos dentro de la página

- Ya no hay `Toplevel` ni `messagebox`: todos los diálogos son **modales dentro
  de la página** (`<dialog>` o equivalente), con foco atrapado, `Esc` para
  cancelar y el botón por defecto marcado: filtros, elegir original,
  confirmaciones, renombrar favorito, mensajes y el diálogo de **colisiones**
  de extraer encima (Sustituir / Mantener el existente / Cancelar extracción,
  «Aplicar a los N restantes», nombre, fecha y tamaño de los dos).
- **Colisiones:** como en la 3.0, se deciden **antes** de lanzar la copia. Python
  planifica (`planificar_encima`) y devuelve las colisiones; la página pregunta;
  Python recibe el plan ya decidido y lanza el hilo.
- Elegir carpeta o fichero: los diálogos nativos de pywebview
  (`create_file_dialog`).

### G. Atajos, menú contextual y acciones de Windows

- **Atajos de la 3.0**, iguales: `Ctrl+Enter` extraer, `Ctrl+H` historial,
  `Ctrl+D` devolver, `Ctrl+U` actualizar, `Esc`/`Alt+←` volver, `Alt+↓`/`Alt+↑`
  cambio siguiente o anterior, `Espacio` marcar fila. Se muestran en los
  tooltips. Con un diálogo abierto o extrayendo, los de navegación no hacen
  nada.
- **Desactiva lo del navegador que no pinta nada en una app**: recargar (`F5`,
  `Ctrl+R`), imprimir, buscar, zoom con `Ctrl`+rueda o `Ctrl+±`, el menú
  contextual del navegador, arrastrar ficheros a la ventana, y la selección de
  texto donde no tenga sentido (rutas y nombres sí se pueden seleccionar).
- **Menú contextual propio** en las tablas, con las mismas opciones de la 3.0
  (abrir copia u original, mostrar en la carpeta, copiar rutas) y las que no
  aplican desactivadas. Respeta el tema.
- «Mostrar en la carpeta» con `explorer /select,"ruta"`; copiar rutas con el
  portapapeles de Windows vía `ctypes` (más fiable que la API del navegador
  con una página cargada con `html=`).

### H. Configuración v6 y datos del usuario

- **Los datos siguen junto al programa**, como hasta ahora: `config.json` y
  `Extracciones guardadas/` en la carpeta del lanzador (la raíz del repo al
  ejecutarlo desde el código, o la carpeta de `ExtractJ.exe`). Quien actualice
  el repo en su sitio conserva todo sin hacer nada.
  - Si alguien pasa al `.exe` en otra carpeta, se le explica en «Cómo
    actualizar» que copie `config.json` (y, si la usa, la carpeta de copias).
- `VERSION_CONFIG` pasa de 5 a 6, con migración automática y silenciosa como
  las anteriores:
  - `tema`: «sistema», «claro» y «oscuro» se conservan; valores nuevos para
    los temas de BarraJ y «propio», más `tema_propio` con las semillas.
  - `interfaz`: el tamaño por pantalla se sustituye por el tamaño y la
    posición de la ventana; se conservan orden de las tablas, panel de
    diferencias abierto, ignorar espacios y reparto de alto.
  - Un `config.json` de la 3.0 (v5) y uno de la 2.x (v4) se abren sin errores
    y sin perder nada. Pruébalo con configs de ejemplo.
- Los registros, la base y las copias guardadas no cambian de formato.

### I. Ejecutable y GitHub Action

- Como en BarraJ: `empaquetado/compilar.py` (PyInstaller **en modo carpeta**,
  no `onefile`: arranque lento y falsos positivos de antivirus), icono propio
  generado con Pillow al compilar, datos de versión de Windows, y
  `ExtractJ-X.Y.Z-windows.zip` en `dist/`.
- `.github/workflows/release.yml`: al publicar una release compila en Windows,
  comprueba que la etiqueta coincide con `VERSION`, pasa las pruebas y adjunta
  el `.zip`. A mano (`workflow_dispatch`) solo compila.
- `ExtractJ.exe` guarda sus datos junto a sí mismo (bloque H).
- Se sigue pudiendo ejecutar desde el código con `ExtractJ.bat`.

---

## 6. Pruebas

- `python -m unittest` desde la raíz.
  - **Se conservan** todas las pruebas de lógica de la 3.0 (base, config,
    diferencias, encima, nombre, rama, recientes, tabla…), adaptadas a los
    módulos nuevos. Deben pasar después del primer paso (A) sin cambiar lo
    que comprueban.
  - **Se sustituyen** las que dependen de tkinter (humo, pantallas, atajos,
    menú) por pruebas del `Puente` sin ventana: que cada método devuelve lo
    esperado con carpetas temporales, que las tareas largas se cancelan y
    descartan bien, y que los errores llegan como evento.
  - **Nuevas:** migración v5 → v6 y v4 → v6; tokens de todos los temas, de
    «Mi tema» y de muchas semillas al azar con contraste AA en todas las
    parejas, incluidas las de diferencias; que todo texto usado en el
    JavaScript existe en `textos.py`.
  - **Aislamiento:** como en la 3.0, nunca se toca el `config.json` real ni las
    carpetas del autor. La carpeta de datos se redirige a una temporal.
- **Reglas para no molestar al autor mientras prueba la app real.** El autor
  sigue trabajando en el equipo mientras tú pruebas:
  - **Nunca abras ventanas de prueba en el monitor principal.** Antes de
    enseñar la ventana, colócala en el área de trabajo de un monitor
    secundario (`EnumDisplayMonitors`/`GetMonitorInfo`; el principal es el
    que tiene `MONITORINFOF_PRIMARY`). Prevé una forma de forzarlo en pruebas
    (por ejemplo, una variable de entorno o un argumento que indique el
    monitor), sin que llegue a la configuración del usuario.
  - **Nada aparece junto al cursor si el cursor está en el monitor
    principal**: tooltips, menús contextuales, avisos o cualquier ventana que
    se coloque en la posición del ratón. Al probar, no muevas el ratón real
    ni simules clics o teclas del sistema: maneja la página desde dentro
    (`evaluate_js`, llamadas al `Puente`) y haz las capturas de la ventana,
    no de la pantalla.
  - No robes el foco: la ventana de prueba se enseña sin activarla si el
    autor está usando otra aplicación.
  - Si en el equipo solo hay un monitor, no abras la app real: deja esas
    pruebas para el final, apúntalas como no hechas y sigue con el resto.
- **Aplicación real en Windows**, lanzada con `python.exe` para ver errores:
  todas las secciones, entrar y volver, cambiar de tema en caliente (también
  «Sistema» cambiando el modo de Windows y «Sorpréndeme» varias veces),
  extraer normal y encima con colisiones y cancelando a medias, devolver,
  actualizar, diff de ficheros con cambios, binarios y de más de 2 MB, atajos
  con el foco en un campo, redimensionar la ventana, monitores con escalados
  distintos si los hay, y sin WebView2 (simulado).
- **`ExtractJ.exe` compilado:** arranca, lee y escribe sus datos junto a sí.

---

## 7. Orden de implementación

| Fase | Contenido | Commit al terminar |
|---|---|---|
| 1 | **A**: paquete `extractj/`, lógica movida sin cambios, `Configuracion` sin Tk, pruebas de lógica pasando | sí |
| 2 | **B, C, D, H** y la sección **Extraer** completa, con **Ajustes** (Apariencia y General) y los diálogos que use Extraer (**F**) | sí → **revisión propia (§8)** |
| 3 | **Devolver** y **Actualizar**: tabla común y panel de diferencias | sí |
| 4 | **Historial** y **Ver ficheros**; deshacer devolución | sí |
| 5 | **G** completo, pulido visual y estados vacíos; se borran `ExtraerFicheros.py` y `.bat` | sí |
| 6 | **I**: ejecutable y Action | sí |
| 7 | Pruebas completas, documentación (§9) y entrega (§10) | sí |

---

## 8. Revisión propia (final de la fase 2)

No se para a preguntar, pero antes de seguir con la fase 3:

1. Abre la app (en un monitor secundario, §6) y revisa con capturas el aspecto
   general, Extraer, Ajustes y todos los temas, incluidos «Mi tema» y varias
   tiradas de «Sorpréndeme». Compáralo con los ajustes de BarraJ: deben
   parecer de la misma familia.
2. Corrige lo que no esté a la altura antes de construir el resto encima: un
   fallo de diseño visto al final obliga a rehacer todas las pantallas.
3. Apunta los supuestos tomados hasta ahí. Los dos más importantes, el
   **nombre unificado ExtractJ** (bloque A) y el **reparto de Ajustes**
   (bloque E), se aplican tal como dice el plan y se destacan en el mensaje
   final.

---

## 9. Documentación de la versión

Con el mismo formato que la 3.0.0 (ver `CLAUDE.md`):

- `extractj/version.py`: `VERSION = "4.0.0"`.
- `CHANGELOG.md`: entrada `## [4.0.0] — AAAA-MM-DD · «Título»`. Marca con ⚠️:
  interfaz nueva, Python 3.11+ y pywebview obligatorios, cambio de nombre de
  ficheros y lanzador, ajustes reunidos en una sección.
- Notas de versión `docs/notas-de-version/4.0.0.md` y `4.0.0.en.md`, e índices.
  Título: propón uno en la línea de «Todo a la vista» o «De vuelta a casa».
  Idea de partida: «Interfaz nueva» o «Cara nueva».
- `README.md` y `README.en.md`: requisitos e instalación (pywebview,
  WebView2, descargar el `.exe` o ejecutar desde el código), capturas nuevas
  si puedes hacerlas, secciones de uso con la navegación nueva y los temas.
- `docs/NOTAS_TECNICAS.md`: entrada 4.0.0 con las decisiones, los fallos
  encontrados y los supuestos. Pasa aquí lo útil de este plan.
- `.gitignore`: `build/`, `dist/` y lo que genere PyInstaller.

### Pendiente para después de la 4.0 (no se implementa ahora)

Ya acordado en la 3.0; apúntalo en «Pendiente / posibles mejoras»:

1. **Aviso de Constante desactualizada** al abrir, comprobando huellas en
   segundo plano, con franja «N ficheros de … han cambiado en el original →
   Actualizar».
2. **Exportar cambios como `.patch`** (`difflib.unified_diff`) desde Devolver,
   aplicable con `git apply`.

---

## 10. Entrega final

Sin preguntar nada, de principio a fin:

1. Con todo terminado y las pruebas pasando:
   - Pasa a NOTAS_TECNICAS lo útil de este plan y **borra `docs/PLAN_4.0.md`**
     en un último commit. `CLAUDE.md` se queda.
   - Comprueba con `git log` el autor de todos los commits y con `git status`
     que no se cuela nada personal (rutas del equipo, `config.json`, `.bat`
     con la ruta real de Python, `build/`, `dist/`).
2. Publica:
   - `git push origin release/4.0.0`, PR a `main` titulado
     `ExtractJ 4.0.0 · «Título»` con las notas de versión como cuerpo, y
     fusión (`gh pr create`, `gh pr merge --merge`).
   - Release `v4.0.0` sobre el commit de la fusión (`gh release create`), con
     su sección del CHANGELOG y el enlace a sus notas, para que quede como
     *Latest*. Comprueba que la Action compila y adjunta el `.zip`; si falla,
     arréglalo en una rama `fix/…` con su PR y vuelve a lanzarla.
   - Comprueba que `main` tiene `VERSION = "4.0.0"` y que los enlaces del
     CHANGELOG y del README responden.
   - Si `gh` no tiene permiso para algo, termina todo lo demás y deja el texto
     preparado en un fichero fuera del repo, con enlaces absolutos a
     `blob/v4.0.0/…`.
3. Escribe al autor **un solo mensaje** al terminar con: resumen corto de la
   4.0.0, enlaces al PR y a la release, supuestos (destacando el nombre
   unificado y el reparto de Ajustes), resultado de las pruebas (qué se probó
   de verdad y qué no) y cómo probarla en 3–5 pasos en su Windows con un
   proyecto real, empezando por actualizar su copia local.
