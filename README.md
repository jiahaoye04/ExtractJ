**Español** · [English](README.en.md)

# ExtractJ

![Versión](https://img.shields.io/badge/versi%C3%B3n-3.0.0-2f7fd1)
![Python](https://img.shields.io/badge/python-3.8%2B-3776ab)
![Plataforma](https://img.shields.io/badge/plataforma-Windows%2010%20%7C%2011-555555)
![Dependencias](https://img.shields.io/badge/dependencias-ninguna-2e8b57)

**Reúne en una sola carpeta los ficheros que necesitas de cualquier proyecto,
mantenlos al día y devuelve tus cambios a su sitio.**

ExtractJ (en la ventana, *Extraer Ficheros*) recorre una o varias carpetas, con
sus subcarpetas o sin ellas, y copia en un único sitio los ficheros que te
interesan. Puedes elegir los tipos de cada carpeta, filtrar por nombre y por
tamaño, o sacar solo una muestra al azar. Si guardas copias de ficheros para
consultarlos, ExtractJ las pone al día cuando cambian los originales. Y si los
cambias en la copia, los devuelve a su sitio original sin pisar el trabajo de
nadie.

- Junta de golpe todos los `.java` de un proyecto.
- Saca los `.jsp` y `.css` que contengan `cocina` de tres carpetas distintas.
- Coge veinte ficheros al azar de un directorio enorme para echarles un
  vistazo.
- Pon al día tu carpeta de clases de referencia después de un merge.
- Retoca los ficheros en `CopiaJAVA` y devuélvelos a su paquete con un botón.

> ### 🆕 Novedades de la 3.0 · «Todo a la vista»
>
> **Una sola ventana**, con pantallas y *Volver*. **Diferencias línea a línea**
> antes de devolver o actualizar, también para entender los conflictos. La
> carpeta de extracción **se llama como quieras** y, si ya existía, **no se
> vacía**. Además: tablas con orden y pestañas, **rama de git**, aviso en
> *Recientes* de los cambios sin devolver, menú contextual y
> [atajos de teclado](#atajos-de-teclado).
>
> [Leer las notas de la versión →](docs/notas-de-version/3.0.0.md)

---

## Índice

- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Primeros pasos](#primeros-pasos)
- [La ventana](#la-ventana)
- [Extensiones](#extensiones)
- [Filtros](#filtros)
- [Favoritos](#favoritos)
- [Recientes y copias guardadas](#recientes-y-copias-guardadas)
- [Actualizar carpeta](#actualizar-carpeta)
- [Devolver al origen](#devolver-al-origen)
- [Diferencias línea a línea](#diferencias-línea-a-línea)
- [Historial](#historial)
- [Atajos de teclado](#atajos-de-teclado)
- [Tema claro y oscuro](#tema-claro-y-oscuro)
- [Preguntas frecuentes](#preguntas-frecuentes)
- [Tus datos](#tus-datos)
- [Versiones](#versiones)

---

## Requisitos

- **Windows 10 u 11.**
- **Python 3.8 o superior**, con `tkinter`, que viene incluido en el
  instalador oficial de [python.org](https://www.python.org/downloads/).

Nada más: ExtractJ solo usa la biblioteca estándar de Python.

---

## Instalación

1. Descarga el repositorio: botón **Code → Download ZIP**, o
   `git clone https://github.com/jiahaoye04/ExtractJ.git`.
2. Deja juntos en la misma carpeta:
   - `ExtraerFicheros.py`
   - `ExtraerFicheros.bat`
3. Haz doble clic en `ExtraerFicheros.bat`.

La primera vez se crea `config.json` junto al programa, con tus preferencias.

**Si al abrirlo no pasa nada**, edita el `.bat` con el Bloc de notas y pon en
la línea `set "PYTHONW=..."` la ruta completa a tu `pythonw.exe`.

### Actualizar a una versión nueva

Sustituye `ExtraerFicheros.py` por el nuevo. Tu `config.json` se conserva, y
si viene de una versión antigua se convierte solo al arrancar. En la cabecera
verás el número de la versión instalada.

---

## Primeros pasos

Tu primera extracción, en cuatro pasos:

1. En **Carpetas de origen**, elige una carpeta con el botón `...`.
2. En el campo de al lado, escribe las extensiones: `.java`. Vacío extrae
   todos los tipos.
3. Revisa el **Destino**. Debajo verás la carpeta que se va a crear, por
   ejemplo `CopiaJAVA`.
4. Pulsa **Extraer ficheros**.

Al terminar se abre la carpeta con todo lo copiado (opción *Abrir la carpeta al
terminar*, activada de fábrica).

Mientras copia, el botón pasa a ser **Cancelar extracción**. Si lo pulsas, la
copia se detiene y la carpeta de destino se borra, para no dejar nada a medias.
Si la carpeta ya existía antes, no se borra: queda como estaba.

---

## La ventana

- **Cabecera:** versión instalada, tema, **Actualizar carpeta**,
  **Devolver al origen** e **Historial**. Debajo, la extensión global y el
  filtro global de nombre.
- **Columna izquierda:** las carpetas de origen y, debajo, *Recientes*.
- **Columna derecha:** los favoritos.
- **Abajo:** el destino, el progreso y el botón **Extraer ficheros**, que
  siempre queda a la vista.

La ventana crece sola hasta ocupar como mucho el 80 % del alto de la
pantalla. A partir de ahí, cada sección tiene su propia barra de
desplazamiento, y la rueda del ratón mueve la que tengas debajo.

### Pantallas y Volver

ExtractJ es **una sola ventana**. *Actualizar carpeta*, *Devolver al origen*,
*Historial* y *Ver ficheros* se abren encima de la pantalla principal, y con
**← Volver**, `Esc` o `Alt+←` vuelves a la anterior tal como estaba. Cada
pantalla recuerda su tamaño.

Si sales de una pantalla mientras analiza, el análisis se cancela. Mientras se
extrae no se puede cambiar de pantalla.

### Carpetas de origen

- Cada línea es una carpeta con sus extensiones.
- **Incluir subcarpetas**, marcada de fábrica, baja por todas las subcarpetas.
  Desmárcala para extraer solo los ficheros que están directamente en esa
  carpeta.
- **+ Añadir carpeta** añade una línea; la `×` quita una y **Limpiar** las
  vacía todas.
- Las rutas largas se ven por el final, que es donde está el nombre de la
  carpeta.

### Carpeta de destino

| Lo que extraes                                   | Carpeta que se crea |
|--------------------------------------------------|---------------------|
| Una sola extensión en todas las líneas           | `CopiaJAVA`         |
| Varias extensiones                               | `CopiaMIXTO`        |
| Todas las líneas sin extensión (todos los tipos) | `CopiaTODO`         |
| Mezcla de líneas con y sin extensión             | `CopiaMIXTO`        |

Si prefieres otro nombre, escríbelo en **Nombre de carpeta**. `{EXT}` se cambia
por `JAVA`, `MIXTO` o `TODO`: con `Constante{EXT}` sale `ConstanteJAVA`. Vacío,
se usa el automático de la tabla.

Con **Abrir la carpeta al terminar** marcada, se abre en el explorador en
cuanto cierras el aviso de resumen.

### Si la carpeta ya existe

Debajo del destino se ve lo que va a pasar:

- **La creó ExtractJ:** se vacía antes de copiar, con confirmación.
- **Ya existía:** se copia encima y **no se borra nada**. Los ficheros iguales se
  saltan. Si un nombre coincide con un fichero distinto, ExtractJ te enseña la
  fecha y el tamaño de los dos y eliges: *Sustituir*, *Mantener el existente* o
  *Cancelar extracción*, para ese o para todos los que quedan.

Lo sustituido se guarda en `Extracciones guardadas\_sustituidos`. Para verlo:
**Historial** → clic derecho en la extracción → **Ver versiones sustituidas**.

---

## Extensiones

- Se escriben separadas por espacios: `.java .jsp .css`.
- **Una línea vacía extrae todos los tipos**, incluidos los ficheros sin
  extensión (`Makefile`, `LICENSE`).
- **Extensión global:** lo que escribas arriba se escribe en todas las líneas
  al modificarlo. Al cambiarla, cada línea pierde la extensión global anterior,
  recibe la nueva y conserva lo suyo. Con la global en `.java` y una línea en
  `.jsp .java`, cambiar la global a `.css` deja esa línea en `.jsp .css`.
- La global **solo se aplica cuando la modificas**. Al cargar un favorito,
  añadir una línea o abrir el programa, no se aplica. Para repartirla otra vez,
  escribe una letra y bórrala.
- Cambiar una línea a mano nunca cambia la global.
- Si escribes una extensión desconocida, la extracción no empieza y se te
  indica en qué línea está el fallo.

---

## Filtros

### Filtro global de nombre

Arriba, para todas las líneas a la vez:

- **Inclusión** con su modo: *Contiene*, *Empieza por* o *Termina por*.
- **Excluir:** descarta lo que contenga esa palabra.

Se compara con el **nombre sin la extensión** y sin distinguir mayúsculas:
`holacocina.java` sí pasa *Termina por* `cocina`.

### Filtros de cada carpeta

El botón **Filtros…** de cada línea permite:

- **Tamaño mínimo y máximo**, en KB, con decimales (`1,5`).
- **El nombre contiene**, solo para esa carpeta.
- **Muestra aleatoria:** un número fijo de ficheros o un porcentaje, elegidos
  al azar entre los que pasan los demás filtros.

El resumen aparece en azul bajo la ruta, por ejemplo
`Filtros: <= 40 KB · 15 al azar`.

Si pones **la misma carpeta en dos líneas con filtros distintos**, se hacen
dos pasadas y no se repiten ficheros. Así puedes sacar, por ejemplo, 10 al
azar y además todos los de menos de 3 KB.

---

## Favoritos

Un favorito es un **grupo entero**: un nombre y todas sus carpetas, con sus
extensiones, filtros y la casilla de subcarpetas, más el nombre de la carpeta de
destino. Al pulsarlo se carga todo de golpe.

- **☆ Guardar favorito** guarda las líneas actuales. Se convierte en
  **★ En favoritos** cuando lo que ves coincide exactamente con uno guardado;
  pulsándolo entonces, lo quitas.
- La estrella solo brilla si coinciden **carpetas, extensiones, filtros,
  subcarpetas y nombre de carpeta**.
- **Guardar las mismas carpetas otra vez sobrescribe** ese favorito, y se te
  ofrece el nombre anterior. Con una carpeta de más o de menos, es un
  favorito nuevo.
- **Buscar** filtra los favoritos por nombre.
- **Sustituir al cargar:** apagado, pulsar un favorito **añade** sus carpetas
  a las que ya tienes, para combinar varios. Encendido, sustituye lo que haya.
- Si dejas el ratón quieto sobre un favorito, ves todas sus carpetas.

---

## Recientes y copias guardadas

*Recientes* muestra tus últimas operaciones:

- **Extracciones**, con estrella para guardarlas como favorito. Pulsarlas
  carga sus carpetas.
- **↻ Actualizaciones**, que vuelven a abrir *Actualizar carpeta* con esa
  carpeta.

Hay una fila por conjunto de carpetas: repetir una operación sube su fila
arriba, sin duplicarla.

La marca **✎ 3** indica que en la carpeta de esa fila hay tres ficheros cambiados
sin devolver. Púlsala para abrir *Devolver al origen* con ella.

### Copias guardadas

ExtractJ puede **conservar una copia de los ficheros** de tus últimas
operaciones:

| Ajuste                          | Qué hace                                                                                       |
|---------------------------------|------------------------------------------------------------------------------------------------|
| **Recordar** (1–10)             | Cuántas filas tiene *Recientes*                                                                |
| **Guardar ficheros de** (0–10)  | De cuántas se guarda copia. Nunca más que *Recordar*; a 0 no se guarda nada                    |
| **Copias en… / Cambiar…**       | Dónde se guardan. Por defecto, `Extracciones guardadas` junto al programa                      |

- En una **extracción** se guardan los ficheros copiados. Botón
  **Ver ficheros (N)**.
- En una **actualización** se guardan las versiones que se sustituyeron.
  Botón **Versiones viejas (N)**.

Las copias que sobran **se borran solas**. Por seguridad, ExtractJ solo borra
carpetas que llevan dentro su fichero `_contenido_extractj.json`: nunca toca
una carpeta que no haya creado él.

---

## Actualizar carpeta

*Nuevo en la 2.1.* Para cuando guardas copias de ficheros del proyecto y se
quedan desfasadas.

1. Pulsa **Actualizar carpeta** en la cabecera.
2. En **Rutas de búsqueda**, añade dónde están los originales. Para un
   proyecto Java, la carpeta `src`; para JSP, CSS o JS, también la carpeta
   web.
3. En **Carpeta a actualizar**, elige tu carpeta con *Examinar…*. Por defecto
   propone `ConstanteJAVA` dentro del destino.
4. Pulsa **Analizar**, revisa la vista previa y pulsa
   **Actualizar marcados**.

### Cómo encuentra los originales

1. **Registro de la carpeta:** si ya se actualizó antes, va directo.
2. **`.java`, por su `package`:** `package com.ejemplo.app;` en `Clase.java`
   → `src\com\ejemplo\app\Clase.java`. Es exacto aunque haya clases con el
   mismo nombre en otros paquetes.
3. **Por nombre**, para todo lo demás y para los Java que se hayan cambiado
   de paquete. Se saltan `build`, `bin`, `target`, `.git` y similares.

### Vista previa

| Estado                | Qué significa                         | Qué puedes hacer                     |
|-----------------------|---------------------------------------|--------------------------------------|
| **Cambiado**          | El original es distinto de tu copia   | Viene marcado; clic en la casilla para desmarcarlo |
| **Igual**             | Ya está al día                        | Nada                                 |
| **Varios candidatos** | Hay varios ficheros con ese nombre    | Doble clic y eliges el original      |
| **No encontrado**     | No está en las rutas de búsqueda      | Doble clic y lo indicas a mano       |

Se compara **el contenido**, no la fecha. Nada se modifica hasta que pulsas
*Actualizar marcados*, y los ficheros no encontrados no se tocan nunca.

Al actualizar, la carpeta guarda en `_origenes_extractj.json` el original de
cada fichero, también los que elegiste a mano: la siguiente vez se resuelve
todo al instante.

Solo se revisan los ficheros que están directamente en la carpeta, no los de
sus subcarpetas.

---

## Devolver al origen

*Nuevo en la 2.2.* Para cuando retocas los ficheros en la carpeta de copias y
quieres llevar los cambios a su sitio.

1. Pulsa **Devolver al origen** en la cabecera. Se abre con la carpeta de tu
   última extracción ya puesta; puedes añadir más (*+ Añadir carpeta*,
   *Última extracción*, *Carpeta Constante*).
2. Pulsa **Analizar** y revisa la vista previa.
3. Pulsa **Devolver marcados**.

### Cómo sabe qué ha cambiado

Cada extracción deja en la carpeta de copias un registro
(`_origenes_extractj.json`) con el original de cada fichero y su **huella**:
cómo era el contenido al copiarlo. Comparando la copia, el original y esa
huella, ExtractJ sabe quién ha cambiado.

| Estado                 | Qué ha pasado                               | Qué se hace                              |
|------------------------|---------------------------------------------|------------------------------------------|
| **Cambiado**           | Solo has tocado la copia                    | Viene marcado                            |
| **Conflicto**          | Han cambiado la copia y el original         | Desmarcado; solo se devuelve si lo marcas tú |
| **Sin referencia**     | No se sabe cómo era al extraerlo            | Desmarcado; lo decides tú                |
| **Cambió el original** | Solo ha cambiado el original                | Nada                                     |
| **Igual**              | Copia y original coinciden                  | Nada                                     |
| **No registrado**      | Fichero nuevo o renombrado en la copia      | Se ignora                                |
| **No encontrado**      | El original ya no está donde estaba         | Doble clic para indicarlo a mano         |

*Marcar cambiados* solo marca los *Cambiado*: los conflictos se marcan uno a
uno. Justo antes de escribir se comprueba que nada haya cambiado desde el
análisis.

Las carpetas de antes de la 2.2 no tienen registro: los originales se buscan
como en *Actualizar carpeta* y todo lo distinto sale *Sin referencia*.

### Rama de git

Al extraer se apunta la rama en la que está el repositorio. Si al devolver está en
otra, una franja te lo dice («Extrajiste en 'feature/x' y ahora el repo está en
'master'») y se te pide confirmación antes de escribir. ExtractJ no ejecuta git:
solo lee en qué rama estás.

### Deshacer

Antes de sobrescribir, los originales se guardan en
`Extracciones guardadas\_devoluciones`. Para deshacer: **Historial** →
selecciona la devolución → **Deshacer devolución**. Si un original se ha
vuelto a tocar después, se te pregunta qué hacer.

Las copias se conservan **los días y el número** que elijas en esa pantalla (de
fábrica, 7 días y 10 devoluciones, lo que llegue antes). El mismo límite vale
para lo sustituido al extraer encima de una carpeta.

### Antes de volver a extraer

Las carpetas creadas por ExtractJ se vacían en cada extracción. Si tienen cambios
sin devolver o ficheros que no vienen de la extracción, ExtractJ te avisa y te
ofrece **Devolver primero…**.

---

## Diferencias línea a línea

*Nuevo en la 3.0.* En *Devolver al origen* y en *Actualizar carpeta*, selecciona
un fichero y debajo de la tabla verás el original a la izquierda y tu copia a la
derecha, con los cambios resaltados.

- **Ignorar espacios y finales de línea** viene marcada. Si no cambia nada más,
  el panel te lo dice.
- En un **conflicto** eliges qué comparar: la copia con el original actual, *lo
  que cambiaste tú* o *lo que cambió el original*. Las dos últimas necesitan el
  texto de partida, que guardan las extracciones desde la 3.0.
- `Alt+↓` y `Alt+↑` van al cambio siguiente y al anterior.
- **Diferencias** pliega el panel; la barra que lo separa de la tabla se arrastra.
- Los ficheros binarios no se comparan, y los de más de 2 MB solo si pulsas
  *Comparar igualmente*.

### La tabla

- **Pulsa una cabecera** para ordenar y otra vez para invertir. *Estado* se ordena
  por importancia: los conflictos, primero.
- **Pestañas:** *Todos*, *Marcados*, *Para devolver* (o *Para actualizar*),
  *Devueltos* (o *Actualizados*), *Sin cambios* y *Problemas*.
- *Marcar cambiados* y *Ninguno* actúan sobre lo que se ve. *Devolver marcados* y
  *Actualizar marcados*, sobre todos los marcados, se vean o no.
- **Clic derecho** en una fila: abrir la copia o el original, mostrarlos en su
  carpeta o copiar su ruta. También en *Ver ficheros* y en *Historial*. *Abrir*
  nunca ejecuta un script ni un programa.

---

## Historial

El botón **Historial** lista tus extracciones, actualizaciones y
devoluciones: fecha, hora, tipo, número de ficheros, rama de git, origen y
destino. Se guardan las 200 últimas.

- **Buscar**, **Tipo** y **Desde / Hasta** (fechas como `03/12/2026`) filtran
  la lista.
- **Exportar CSV…** guarda lo que se ve, listo para abrir en Excel.
- **Deshacer devolución**, con una devolución seleccionada.

---

## Atajos de teclado

| Atajo            | Qué hace                     | Dónde                         |
|------------------|------------------------------|-------------------------------|
| `Ctrl+Enter`     | Extraer                      | Pantalla principal            |
| `Ctrl+H`         | Historial                    | En todas                      |
| `Ctrl+D`         | Devolver al origen           | En todas                      |
| `Ctrl+U`         | Actualizar carpeta           | En todas                      |
| `Esc`, `Alt+←`   | Volver                       | Todas menos la principal      |
| `Alt+↓`, `Alt+↑` | Cambio siguiente o anterior  | Devolver y Actualizar         |
| `Espacio`        | Marcar o desmarcar la fila   | Devolver y Actualizar         |

Con un aviso abierto o mientras se extrae, los atajos no hacen nada.

---

## Tema claro y oscuro

El selector **Tema** de la cabecera tiene tres opciones:

- **Sistema** (de fábrica): sigue a Windows, también si lo cambias con el
  programa abierto.
- **Claro** y **Oscuro**: fuerzan uno.

El cambio es inmediato en todas las pantallas, incluida la barra de título en
Windows 10 y 11. Los avisos y el selector de carpetas son del sistema y siguen
el tema de Windows.

---

## Preguntas frecuentes

**¿ExtractJ modifica mis ficheros originales?**
Solo si se lo pides con *Devolver al origen*, y únicamente los ficheros que
marcas, guardando antes una copia para poder deshacer. Extraer es copiar, nunca
mover, y *Actualizar carpeta* solo escribe en la carpeta que tú eliges.

**¿Qué pasa con la carpeta de destino si ya existía?**
Si la creó ExtractJ, se vacía antes de cada extracción, con confirmación. Si tiene
cambios sin devolver al origen, el aviso te lo dice y te deja devolverlos
primero. Si la habías hecho tú, no se borra nada: se copia encima y se te pregunta
por los nombres que coincidan.

**¿Puedo extraer directamente en mi `ConstanteJAVA`?**
Sí. Elige como *Destino* la carpeta que la contiene y escribe `ConstanteJAVA` (o
`Constante{EXT}`) en *Nombre de carpeta*. No se vaciará, ni esta vez ni las
siguientes.

**¿Y si dos ficheros se llaman igual?**
La copia es plana, sin subcarpetas: el segundo se guarda como
`Nombre_1.java`, el tercero como `Nombre_2.java`, etc.

**Mi extensión no es válida.**
ExtractJ acepta una lista amplia de tipos conocidos (código, documentos,
imágenes, audio, vídeo, comprimidos…). Si echas en falta alguno, abre una
*issue*.

**No encuentra ningún fichero.**
Revisa los filtros: el aviso te sugiere si alguno puede ser demasiado
estricto.

**Actualizar carpeta dice que no hay rutas de búsqueda.**
Añade al menos una con *+ Añadir ruta*. Para Java, la carpeta `src` del
proyecto.

**¿Funciona fuera de Windows?**
Está pensado para Windows. Al ser Python con `tkinter` puede arrancar en otros
sistemas, pero no se prueba en ellos, y el tema del sistema y la barra de
título oscura solo funcionan en Windows.

---

## Tus datos

Todo se queda en tu equipo. ExtractJ no se conecta a internet.

| Fichero                       | Dónde                         | Qué guarda                                                                                         |
|-------------------------------|-------------------------------|----------------------------------------------------------------------------------------------------|
| `config.json`                 | Junto al programa             | Preferencias, favoritos, recientes, historial y rutas de búsqueda                                  |
| `Extracciones guardadas/`     | Junto al programa, o donde elijas | Copias de tus últimas operaciones                                                             |
| `_contenido_extractj.json`    | Dentro de cada copia guardada | Lista de ficheros y su origen; autoriza el borrado automático                                      |
| `_origenes_extractj.json`     | En cada carpeta extraída o actualizada | El original de cada fichero, su huella y su rama de git                                    |
| `_base_extractj.zip`          | En cada carpeta extraída o actualizada | El texto de cada fichero al extraerlo, para separar los cambios en un conflicto            |
| `_devoluciones/`              | Dentro de `Extracciones guardadas` | Los originales sobrescritos al devolver, para poder deshacer                                  |
| `_sustituidos/`               | Dentro de `Extracciones guardadas` | Lo que se sustituye al extraer encima de una carpeta que ya existía                           |

Si borras `config.json`, ExtractJ vuelve a su estado de fábrica; las copias
guardadas siguen en su carpeta hasta que las borres tú. Ninguno de estos
ficheros se sube al repositorio: están en el `.gitignore`.

---

## Versiones

| Versión | Fecha       | Lo principal                                                      |
|---------|-------------|-------------------------------------------------------------------|
| **3.0.0** | 2026-12-07 | Una sola ventana, diferencias línea a línea, nombre de carpeta, extraer sin vaciar · [notas](docs/notas-de-version/3.0.0.md) |
| 2.2.0   | 2026-12-03  | Devolver al origen, subcarpetas, cancelar, historial con filtros · [notas](docs/notas-de-version/2.2.0.md) |
| 2.1.1   | 2026-11-23  | Favoritos con la misma carpeta repetida · [notas](docs/notas-de-version/2.1.1.md) |
| 2.1.0   | 2026-11-18  | Actualizar carpeta · [notas](docs/notas-de-version/2.1.0.md)       |
| 2.0.1   | 2026-11-05  | Correcciones del repositorio y del README                         |
| 2.0.0   | 2026-10-29  | Filtros por carpeta, copias guardadas, modo oscuro, dos columnas  |
| 1.3.0   | 2026-09-18  | Varias carpetas a la vez, filtro de nombre, favoritos de grupo    |
| 1.2.0   | 2026-09-02  | Ventana ajustable, favoritos ilimitados, abrir al terminar        |
| 1.1.0   | 2026-07-21  | Favoritos con nombre y extensión                                  |
| 1.0.0   | 2026-07-20  | Primera versión en Python                                         |

- [Registro de cambios completo](CHANGELOG.md)
- [Notas de versión](docs/notas-de-version/)
- [Notas técnicas de desarrollo](docs/NOTAS_TECNICAS.md)
