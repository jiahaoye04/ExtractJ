**Español** · [English](README.en.md)

<img src="docs/img/logo.png" alt="" width="128" height="128">

# ExtractJ

![Versión](https://img.shields.io/badge/versi%C3%B3n-4.4.0-2f7fd1)
![Python](https://img.shields.io/badge/python-3.11%2B-3776ab)
![Plataforma](https://img.shields.io/badge/plataforma-Windows%2011-555555)
![Dependencias](https://img.shields.io/badge/dependencias-pywebview-2e8b57)

**Reúne en una sola carpeta los ficheros que necesitas de cualquier proyecto,
mantenlos al día y devuelve tus cambios a su sitio.**

ExtractJ (antes *Extraer Ficheros*) recorre una o varias carpetas, con sus
subcarpetas o sin ellas, y copia en un único sitio los ficheros que te interesan.
Puedes elegir los tipos de cada carpeta, filtrar por nombre y por tamaño, o sacar
solo una muestra al azar. Si guardas copias de ficheros para consultarlos, ExtractJ
las pone al día cuando cambian los originales. Y si los cambias en la copia, los
devuelve a su sitio original sin pisar el trabajo de nadie.

- Junta de golpe todos los `.java` de un proyecto.
- Saca los `.jsp` y `.css` que contengan `cocina` de tres carpetas distintas.
- Coge veinte ficheros al azar de un directorio enorme para echarles un
  vistazo.
- Pon al día tu carpeta de clases de referencia después de un merge.
- Retoca los ficheros en `CopiaJAVA` y devuélvelos a su paquete con un botón.

![La sección Extraer, con dos carpetas de origen, los favoritos y las extracciones recientes](docs/capturas/extraer.png)

> ### 🆕 Novedades de la 4.4 · «A dos columnas»
>
> *Devolver* y *Actualizar* se reparten en dos columnas: [**la lista a la izquierda y las
> diferencias a la derecha**](#diferencias-línea-a-línea), a toda la altura y en un solo
> texto. Si has editado el mismo fichero en dos carpetas, [**eliges cuál se
> devuelve**](#varias-copias-del-mismo-fichero) en la propia lista, y la otra se queda como
> estaba. Y lo que se crea al devolver ya dice **Creado**.
>
> [Leer las notas de la versión →](docs/notas-de-version/4.4.0.md) ·
> [Novedades de la 4.3 →](docs/notas-de-version/4.3.0.md)

---

## Índice

- [Requisitos](#requisitos)
- [Instalación](#instalación)
- [Primeros pasos](#primeros-pasos)
- [La ventana](#la-ventana)
- [Extraer](#extraer)
- [Extensiones](#extensiones)
- [Filtros](#filtros)
- [Favoritos](#favoritos)
- [Workspaces](#workspaces)
- [Recientes y copias guardadas](#recientes-y-copias-guardadas)
- [Actualizar carpeta](#actualizar-carpeta)
- [Devolver al origen](#devolver-al-origen)
- [Diferencias línea a línea](#diferencias-línea-a-línea)
- [Historial](#historial)
- [Atajos de teclado](#atajos-de-teclado)
- [Temas](#temas)
- [Ajustes](#ajustes)
- [Preguntas frecuentes](#preguntas-frecuentes)
- [Si algo falla](#si-algo-falla)
- [Tus datos](#tus-datos)
- [Versiones](#versiones)

---

## Requisitos

**Windows 11.** Nada más, si usas `ExtractJ.exe`.

La ventana usa Microsoft Edge WebView2, que viene con Windows 11. En Windows 10
puede que haya que
[instalarlo](https://developer.microsoft.com/microsoft-edge/webview2/); ahí
ExtractJ no se prueba.

Para ejecutarlo desde el código hace falta también **Python 3.11 o superior**, del
instalador oficial de [python.org](https://www.python.org/downloads/), y una
librería:

```
python -m pip install pywebview
```

---

## Instalación

1. Descarga `ExtractJ-X.Y.Z-windows.zip` de la
   [última versión](https://github.com/jiahaoye04/ExtractJ/releases/latest).
2. Descomprímelo donde vaya a quedarse, en una carpeta en la que puedas escribir:
   ahí se guardan también tus datos. `ExtractJ.exe` necesita la carpeta `_internal`
   que tiene al lado.
3. Haz doble clic en `ExtractJ.exe`.

> **«Windows protegió su PC».** Puede salir la primera vez, porque el ejecutable no
> está firmado. Pulsa **Más información → Ejecutar de todas formas**.

### Desde el código

1. Descarga el repositorio: botón **Code → Download ZIP**, o
   `git clone https://github.com/jiahaoye04/ExtractJ.git`.
2. Deja juntos `ExtractJ.bat`, `ExtractJ.pyw` y la carpeta `extractj`.
3. Haz doble clic en `ExtractJ.bat`.

**Si al abrirlo no pasa nada**, mira [Si algo falla](#si-algo-falla).

### Actualizar a una versión nueva

Tus datos están junto al programa, en `config.json` y `Extracciones guardadas`.
Cierra ExtractJ y:

- **Con `ExtractJ.exe`:** sustituye `ExtractJ.exe` y la carpeta `_internal` por los
  nuevos.
- **Desde el código:** `git pull`, o sustituye `ExtractJ.bat`, `ExtractJ.pyw` y la
  carpeta `extractj`.
- **Si vienes de la 3.0 o anterior** y pones la 4.0 en otra carpeta, copia en ella tu
  `config.json` (y `Extracciones guardadas`, si está junto al programa). Ya no hacen
  falta `ExtraerFicheros.py` ni `ExtraerFicheros.bat`: los accesos directos tienen
  que apuntar a `ExtractJ.bat` o a `ExtractJ.exe`.

La configuración de versiones anteriores se convierte sola al abrir. La versión
instalada se ve abajo a la izquierda.

---

## Primeros pasos

Tu primera extracción, en cuatro pasos:

1. En **Carpetas de origen**, elige una carpeta con el botón de la carpeta.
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

A la izquierda, el menú con las secciones: **Extraer**, **Devolver al origen**,
**Actualizar carpeta**, **Historial** y, abajo, **Ajustes**. Si la ventana es
estrecha, se queda en los iconos.

- Cada sección se queda **como la dejaste** al pasar a otra.
- Cuando una sección te lleva a otra (por ejemplo, la marca de un reciente a
  *Devolver al origen*), arriba aparece **← Volver**. También con `Esc` o `Alt+←`.
- Si sales de una sección mientras analiza, el análisis se cancela. Mientras se
  extrae no se puede cambiar de sección.
- ExtractJ recuerda el tamaño y el sitio de la ventana.

---

## Extraer

- **Arriba:** la extensión global y el filtro global de nombre.
- **En el centro:** las carpetas de origen y, debajo, *Recientes*.
- **A la derecha:** los favoritos.
- **Abajo:** el destino, el progreso y el botón **Extraer ficheros**, siempre a la
  vista.

### Carpetas de origen

- Cada línea es una carpeta con sus extensiones.
- **Incluir subcarpetas**, marcada de fábrica, baja por todas las subcarpetas.
  Desmárcala para extraer solo los ficheros que están directamente en esa
  carpeta.
- **Añadir carpeta** añade una línea; la `×` quita una y **Limpiar** las vacía
  todas.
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
por `JAVA`, `MIXTO` o `TODO`: con `Constante{EXT}` sale `ConstanteJAVA`. `{WS}`, por el
[workspace](#workspaces). Vacío, se usa el automático de la tabla.

Junto a *Destino* eliges dónde van los ficheros:

- **Crear carpeta dentro** (de fábrica): a una carpeta nueva, dentro de la elegida. Si
  la elegida ya se llama como la que se iba a crear, se usa esa: nunca sale `abc\abc`.
- **Usar esta carpeta**: a la propia carpeta elegida. Cuenta como tuya: no se vacía
  nunca, salvo que ya la hubiera creado ExtractJ en otra extracción.

Debajo se ve siempre la ruta final. Si la carpeta de destino no existe pero la de
encima sí, ExtractJ te ofrece crearla.

Con **Abrir la carpeta al terminar** encendido, se abre en el explorador en
cuanto cierras el aviso de resumen.

### Si la carpeta ya existe

Debajo del destino se ve lo que va a pasar:

- **La creó ExtractJ:** se vacía antes de copiar, con confirmación.
- **Ya existía:** se copia encima y **no se borra nada**. Los ficheros iguales se
  saltan. Si un nombre coincide con un fichero distinto, ExtractJ te enseña la
  fecha y el tamaño de los dos y eliges: *Sustituir*, *Mantener el existente* o
  *Cancelar extracción*, para ese o para todos los que quedan.

Lo sustituido se guarda en `Extracciones guardadas\_sustituidos`. Para verlo:
**Historial** → clic derecho en la extracción → **Ver las versiones sustituidas**.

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

El resumen aparece resaltado bajo la ruta.

Si pones **la misma carpeta en dos líneas con filtros distintos**, se hacen
dos pasadas y no se repiten ficheros. Así puedes sacar, por ejemplo, 10 al
azar y además todos los de menos de 3 KB.

---

## Favoritos

Un favorito es un **grupo entero**: un nombre y todas sus carpetas, con sus
extensiones, filtros y la casilla de subcarpetas, más el nombre de la carpeta de
destino. Al pulsarlo se carga todo de golpe. Con *Usar esta carpeta*, guarda también
cuál.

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

## Workspaces

*Nuevo en la 4.2.* Para cuando trabajas en varias ramas a la vez, cada una en su
carpeta. Un **workspace** es cada una de esas carpetas. Con git se crean así:

```
cd C:\Proyectos\tienda
git worktree add ..\tienda-cupones cupones
```

No hay que configurar nada: en cuanto un favorito, un reciente o una carpeta de
búsqueda está en ese repositorio, ExtractJ encuentra sus worktrees. Con dos o más,
arriba del menú aparece el **selector**, con el nombre y la rama del activo. ExtractJ no
ejecuta git: solo lee sus ficheros.

Al cambiar de workspace:

- **Los favoritos sirven para todos.** Se cargan con las carpetas del activo.
- **Lo escrito en *Extraer* pasa a él**, con sus extensiones y filtros. Si una carpeta
  no existe allí, la línea se queda y lo dice: «No existe en tienda-cupones».
- ***Actualizar carpeta* busca los originales en él.**

El activo es de cada proyecto: cambiarlo no toca los demás repositorios. Si escribes a
mano una carpeta de otro workspace, se extrae esa, con una nota que lo avisa.

### Una carpeta de copias para cada uno

El principal usa los nombres de siempre. En los demás, la carpeta automática lleva el
nombre detrás: `CopiaJAVA` y `CopiaJAVA-tienda-cupones`. En un nombre propio, pon la
marca `{WS}`: `Revision{EXT}-{WS}` da `RevisionJAVA-tienda-cupones`, y `RevisionJAVA` en
el principal.

Si la carpeta de destino tiene copias de otro workspace, ExtractJ te propone otra antes
de tocar nada.

### Devolver con workspaces

**Cada copia vuelve al workspace del que salió**, sea cual sea el activo. Si hay copias
de otro, sale el interruptor **Devolver a**: *su workspace* o *el activo*. Con el
activo, se compara todo de nuevo contra esa rama; lo que allí sea distinto sale como
*Conflicto* y no se marca solo. Lo devuelto pasa a ser del activo, y *Deshacer* lo deja
como estaba.

Si has borrado el worktree, sus copias salen como **Su workspace ya no existe**. No se
crea ninguna carpeta en su antigua ruta: puedes devolverlas al activo.

### Clones aparte y nombres

En **Ajustes → Workspaces**, **Añadir workspace…** suma un clon que no es un worktree.
Ahí también se cambia el nombre de cada uno, que de fábrica es el de su carpeta.

---

## Recientes y copias guardadas

*Recientes* muestra tus últimas operaciones:

- **Extracciones**, con estrella para guardarlas como favorito. Pulsarlas
  carga sus carpetas.
- **Actualizaciones**, que vuelven a abrir *Actualizar carpeta* con esa
  carpeta.

Hay una fila por conjunto de carpetas: repetir una operación sube su fila
arriba, sin duplicarla.

La marca del lápiz con un **3** indica que en la carpeta de esa fila hay tres
ficheros cambiados sin devolver. Púlsala para abrir *Devolver al origen* con ella.

### Copias guardadas

ExtractJ puede **conservar una copia de los ficheros** de tus últimas
operaciones:

| En *Ajustes*                              | Qué hace                                                                  |
|-------------------------------------------|---------------------------------------------------------------------------|
| **Extracciones recientes** (1–10)         | Cuántas filas tiene *Recientes*                                           |
| **Guardar los ficheros de las últimas** (0–10) | De cuántas se guarda copia. Nunca más que recientes; con 0, ninguna  |
| **Carpeta de las copias**                 | Dónde se guardan. Por defecto, `Extracciones guardadas` junto al programa |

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

1. En **Ajustes → Búsqueda de originales**, añade dónde están los originales. Para
   un proyecto Java, la carpeta `src`; para JSP, CSS o JS, también la carpeta web.
   Solo hace falta la primera vez.
2. En **Actualizar carpeta**, la lista empieza con tu carpeta Constante
   (`ConstanteJAVA` dentro del destino, o la que pongas en *Ajustes*). Con **Añadir**
   sumas otras.
3. Pulsa **Analizar**, revisa la vista previa y pulsa **Actualizar marcados**.

Cada carpeta de la lista tiene una **casilla**: solo se analizan y se actualizan las
marcadas, y las desmarcadas se quedan en la lista para otra vez. La lista se guarda.
Con varias carpetas, la tabla dice de cuál es cada fichero.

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
| **No encontrado**     | No está en las carpetas de búsqueda   | Doble clic y lo indicas a mano, o lo ignoras |
| **Ignorado**          | Un problema que has decidido ignorar  | Nada                                 |

Se compara **el contenido**, no la fecha. Nada se modifica hasta que pulsas
*Actualizar marcados*, y los ficheros no encontrados no se tocan nunca.

*Cambiado* puede ser también una copia que has editado y no has devuelto. Si marcas
alguna, ExtractJ te lo dice antes de sustituirla.

Al actualizar, la carpeta guarda en `_origenes_extractj.json` el original de
cada fichero, también los que elegiste a mano: la siguiente vez se resuelve
todo al instante. Si todas las carpetas marcadas tienen ese registro, no hace falta
decir dónde buscar.

Solo se revisan los ficheros que están directamente en la carpeta, no los de
sus subcarpetas.

### Ignorar al actualizar

*Nuevo en la 4.3.* Lo que salga en *Problemas* y no quieras volver a ver se ignora con
**clic derecho → Ignorar** o con el botón **Ignorar**, uno o varios a la vez. Se recuerda
para la próxima vez.

Cada pantalla tiene su lista: ignorar un fichero aquí no lo esconde en *Devolver al
origen*, ni al revés.

### Aviso de Constante desactualizada

*Nuevo en la 4.3.* Al abrir, ExtractJ mira si han cambiado los originales de tu carpeta
Constante. Si es así, en *Extraer* sale una franja: «5 ficheros de ConstanteJAVA han
cambiado en el origen». **Actualizar** te lleva a la vista previa, ya analizada.

- Con [workspaces](#workspaces), se miran los originales del activo.
- Se repasa al cambiar de workspace, al extraer, devolver o actualizar, y al volver a la
  ventana, como mucho cada 5 minutos.
- Si cierras la franja, no vuelve hasta que cambie algo más.
- Un original que ya no existe no cuenta. Tampoco lo que tu copia ya tiene igual.

---

## Devolver al origen

*Nuevo en la 2.2.* Para cuando retocas los ficheros en la carpeta de copias y
quieres llevar los cambios a su sitio.

1. Entra en **Devolver al origen**. La primera vez se abre con la carpeta de tu
   última extracción. Con **Añadir** sumas otras: la *Última extracción*, tu *Carpeta
   Constante* o la que elijas.
2. Pulsa **Analizar** y revisa la vista previa.
3. Pulsa **Devolver marcados**.

La lista de carpetas se guarda, y cada una tiene una **casilla**: las desmarcadas se
quedan apuntadas pero no se analizan ni se devuelven. Al entrar desde un reciente,
esa carpeta queda como la única marcada.

![Devolver al origen, con la tabla de ficheros y las diferencias de uno de ellos](docs/capturas/devolver.png)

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
| **No está en el origen** | No existe en el origen, pero se sabe dónde iría | Desmarcado; si lo marcas, se crea (ver abajo) |
| **No registrado**      | Fichero nuevo o renombrado que no se sabe adónde va | Doble clic para elegir su carpeta, o ignorarlo |
| **No encontrado**      | No se encuentra el original                 | Doble clic para indicarlo a mano         |
| **Ignorado**           | Un problema que has decidido ignorar        | Nada                                     |
| **Solo cambia el formato** | El texto es el mismo; cambian la codificación o los saltos de línea | Nada     |
| **Su workspace ya no existe** | Su worktree se ha borrado            | Pasar a *el activo* o elegir el original a mano |
| **No elegida**         | Se devolvió otra copia del mismo fichero    | Nada (ver abajo)                         |
| **Devuelto**           | Se acaba de devolver                        | Ver qué ha cambiado, o deshacerlo        |
| **Creado**             | No estaba en el origen y se acaba de crear  | Lo mismo                                 |

*Marcar cambiados* solo marca los *Cambiado*: los conflictos y lo que se va a
crear se marcan uno a uno. Justo antes de escribir se comprueba que nada haya
cambiado desde el análisis.

### Varias copias del mismo fichero

*Nuevo en la 4.4.* Si has editado el mismo fichero en dos carpetas de copias, solo una cabe
en el original. Salen juntas, «Cupon.java · 2 copias, elige una», cada una con su carpeta y
la fecha en que la editaste. Vale también para tres o más.

- **De entrada no hay ninguna elegida.** Elegir una quita las demás; al pulsarla otra vez,
  vuelves a ninguna. *Marcar cambiados* no elige por ti.
- Con una seleccionada, encima de las diferencias se elige si se compara **con el original** o
  **con la otra copia**.
- Si devuelves sin haber elegido, va todo lo demás, y el resumen te dice qué queda pendiente.
- Si las copias son iguales, o dejarían igual el original, no hay nada que elegir.

Al devolver la elegida, las otras quedan como **No elegida**, en *Sin cambios*, y dejan de
avisar. ExtractJ **no las toca ni las borra**: ese trabajo no está en el origen, así que te
sigue avisando antes de vaciar su carpeta o de sustituirlas. Si las editas, vuelven a contar.
También con clic derecho → **Volver a tener en cuenta**, o al deshacer la devolución.

### Codificación y saltos de línea

*Nuevo en la 4.2.* Tu editor puede guardar la copia en UTF-8 o con otros saltos de
línea. Al devolver, el original **conserva los suyos**, y la copia queda igual que él:

| El original                              | Qué se escribe                                          |
|------------------------------------------|---------------------------------------------------------|
| UTF-8, con BOM o sin él                  | UTF-8, igual que estaba                                 |
| Windows-1252                             | Windows-1252                                            |
| Windows-1252, y la copia tiene un carácter que no cabe (`→`) | Se te enseña y eliges: devolverlo en UTF-8 o saltarlo |
| Solo caracteres sin tildes ni eñes (ASCII) | La que declara el fichero; si no dice ninguna, la de la copia |
| Todos los saltos CRLF, o todos LF        | Los del original                                        |
| Saltos mezclados, o ninguno              | Los de la copia                                         |
| Binario o de más de 2 MB                 | La copia, tal cual                                      |

Si en la copia cambias la codificación que **declara el propio fichero** (el `encoding`
de un XML, el `pageEncoding` de un JSP, el `charset` de un HTML o el `@charset` de un
CSS), se entiende que quieres cambiarla: el original se escribe en la nueva, aunque tu
editor haya guardado la copia en otra.

Se apaga en **Ajustes → Devolver al origen**; entonces se copia tal cual.

### Lo que no está en el origen

*Nuevo en la 4.1.* Un fichero de la copia sale como **No está en el origen**
cuando no existe en el origen pero se sabe dónde iría: donde estaba, si venía de
la extracción y alguien lo ha borrado; su carpeta de búsqueda más su `package`, si
es un `.java` nuevo; o la carpeta que elijas con **Elegir carpeta…**. Si lo marcas,
al devolver se crea allí.

Con **varios seleccionados**, el botón pasa a ser **Elegir carpeta para 5…** y la eliges
una sola vez. El que ya exista en ella se compara; los demás salen como *No está en el
origen*. No se crea nada hasta que devuelvas. Los que ya tienen original, o varios entre
los que elegir, se saltan, y ExtractJ te dice cuáles.

Si para que la ruta coincida hay que crear carpetas, ExtractJ te las enseña antes y
no crea nada sin tu permiso. Puedes devolver solo lo demás. Al deshacer, el fichero
creado se borra, y sus carpetas también si han quedado vacías.

### Ignorar

Lo que salga en *Problemas* y no quieras devolver se ignora con **clic derecho →
Ignorar** o con el botón **Ignorar**. Pasa a *Sin cambios* y **se recuerda en las
próximas extracciones**. Se deja de ignorar con clic derecho, eligiéndole un original o
una carpeta, o en **Ajustes → Ficheros ignorados**.

Las carpetas de antes de la 2.2 no tienen registro: los originales se buscan
como en *Actualizar carpeta* y todo lo distinto sale *Sin referencia*.

### Rama de git

Al extraer se apunta la rama en la que está el repositorio. Si al devolver está en
otra, una franja te lo dice («Extrajiste en «feature/x» y ahora el repo está en
«master»») y se te pide confirmación antes de escribir. ExtractJ no ejecuta git:
solo lee en qué rama estás.

### Ver lo que has devuelto

*Nuevo en la 4.3.* Al terminar de devolver, la tabla pasa sola a la pestaña *Devueltos*,
con el primer fichero seleccionado. El panel compara **el original de antes** con **el de
ahora**.

- Solo se ven las líneas cambiadas y tres alrededor. Lo demás se pliega en una línea,
  «··· 124 líneas iguales ···», que se despliega al pulsarla.
- Un fichero que se ha creado al devolver sale como **Creado**, y se enseña entero, como
  nuevo.
- «Antes» sale de la copia de seguridad. Si ya se ha borrado, ExtractJ te lo dice.

### Deshacer

Antes de sobrescribir, los originales se guardan en
`Extracciones guardadas\_devoluciones`. Para deshacer: **Historial** →
selecciona la devolución → **Deshacer devolución**. Si un original se ha
vuelto a tocar después, se te pregunta qué hacer.

Las copias se conservan **los días y el número** que elijas en **Ajustes → Copias
de seguridad** (de fábrica, 7 días y 10 devoluciones, lo que llegue antes). El
mismo límite vale para lo sustituido al extraer encima de una carpeta.

### Antes de volver a extraer

Las carpetas creadas por ExtractJ se vacían en cada extracción. Si tienen cambios
sin devolver, copias no elegidas o ficheros que no vienen de la extracción, ExtractJ te
avisa y te ofrece **Devolver primero…**.

---

## Diferencias línea a línea

En *Devolver al origen* y en *Actualizar carpeta*, selecciona un fichero de la lista y a su
derecha verás qué cambia, resaltado también dentro de cada línea.

- **En línea** (de fábrica) es un solo texto: lo que se quita, en rojo y con un `−`; debajo,
  lo que entra, en verde y con un `+`. **Lado a lado** pone el original a la izquierda y tu
  copia a la derecha. Se recuerda la última, y es la misma en las dos pantallas.
- **Ignorar espacios** viene marcada: tampoco cuentan los finales de línea. Si no cambia nada
  más, el panel te lo dice.
- En un **conflicto** eliges qué comparar: la copia con el original actual, *lo
  que cambiaste tú* o *lo que cambió el original*. Las dos últimas necesitan el
  texto de partida, que guardan las extracciones desde la 3.0.
- `Alt+↓` y `Alt+↑` van al cambio siguiente y al anterior.
- **La barra entre la lista y las diferencias se arrastra**, también con las flechas del
  teclado. Con doble clic vuelve a su sitio. **Diferencias** pliega el panel y deja todo el
  ancho para la lista.
- En una ventana estrecha, las diferencias pasan debajo de la lista.
- Se puede seleccionar y copiar texto: sin números ni signos y, lado a lado, sin mezclar uno
  con otro.
- Los ficheros binarios no se comparan, y los de más de 2 MB solo si pulsas
  *Comparar igualmente*.

### La lista

- **Cada fichero, en dos renglones**: el nombre y el estado; debajo, la carpeta de su original
  y, si hay copias de varias, la suya. Al pasar el ratón por encima se ven las rutas enteras.
  Si ensanchas la lista lo bastante, vuelven las columnas.
- **Para ordenar**, pulsa **Por estado** y elige; elegir lo mismo otra vez lo invierte. Con
  columnas, pulsa su cabecera. *Estado* se ordena por importancia: los conflictos, primero.
- **Pestañas:** *Todos*, *Marcados*, *Para devolver* (o *Para actualizar*),
  *Devueltos* (o *Actualizados*), *Sin cambios* y *Problemas*.
- *Marcar cambiados* y *Ninguno* actúan sobre lo que se ve. *Devolver marcados* y
  *Actualizar marcados*, sobre todos los marcados, se vean o no.
- **Clic derecho** en una fila: abrir la copia o el original, mostrarlos en su
  carpeta o copiar su ruta. También en *Ver ficheros* y en *Historial*. *Abrir*
  nunca ejecuta un script ni un programa. En *Devolver* y *Actualizar*, además,
  **Ignorar** y **Dejar de ignorar**.
- **Selección múltiple**: `Ctrl`+clic, `Mayús`+clic, `Mayús`+flechas y `Ctrl+A`. Sirve
  para ignorar varios a la vez y, en *Devolver*, para elegirles la misma carpeta. No
  marca nada para devolver ni para actualizar.

---

## Historial

La sección **Historial** lista tus extracciones, actualizaciones y
devoluciones: fecha, hora, tipo, número de ficheros, rama de git, origen y
destino. Se guardan las 200 últimas.

- **Buscar**, **Tipo** y **Desde / Hasta** (fechas como `03/12/2026`) filtran
  la lista. Se busca sin distinguir mayúsculas ni tildes.
- **Exportar CSV…** guarda lo que se ve, listo para abrir en Excel.
- **Deshacer devolución**, con una devolución seleccionada.

---

## Atajos de teclado

| Atajo            | Qué hace                     | Dónde                         |
|------------------|------------------------------|-------------------------------|
| `Ctrl+Enter`     | Extraer                      | Extraer                       |
| `Ctrl+H`         | Historial                    | En todas                      |
| `Ctrl+D`         | Devolver al origen           | En todas                      |
| `Ctrl+U`         | Actualizar carpeta           | En todas                      |
| `Esc`, `Alt+←`   | Volver                       | Donde salga **← Volver**      |
| `Alt+↓`, `Alt+↑` | Cambio siguiente o anterior  | Devolver y Actualizar         |
| `Espacio`        | Marcar, desmarcar o elegir la copia | Devolver y Actualizar         |
| `Enter`          | Elegir el original           | Devolver y Actualizar         |

Con un aviso abierto o mientras se extrae, los atajos no hacen nada.

---

## Temas

En **Ajustes → Apariencia**:

- **Sistema** (de fábrica): claro u oscuro, según Windows, también si lo cambias con
  el programa abierto.
- **Claro**, **Oscuro**, **Medianoche**, **Sakura**, **Bosque**, **Terminal**,
  **Café** y **Alto contraste**.
- **Mi tema**: elige un color, usa el de Windows (**Desde Windows**) o pulsa
  **Sorpréndeme**. El resto de los colores se calcula para que todo se lea bien.

![Los temas Sakura, Bosque, Café y Terminal](docs/capturas/temas.png)

El cambio es inmediato, con la barra de título incluida. Los diálogos para elegir
carpetas y ficheros son de Windows y siguen su tema.

---

## Ajustes

Todo lo que se configura una vez está aquí, y cada cambio se guarda al momento:

- **Tema.**
- **Recientes y copias guardadas:** cuántas y dónde.
- **Copias de seguridad:** cuánto se conserva lo que se sobrescribe al devolver o al
  extraer encima.
- **Devolver al origen:** respetar la codificación y los saltos de línea del original.
- **Workspaces:** nombres y clones aparte.
- **Ficheros ignorados:** los que no salen en *Problemas* al devolver o al actualizar, y
  de qué pantalla es cada uno. Se dejan de ignorar de uno en uno o todos.
- **Búsqueda de originales:** las carpetas en las que busca *Actualizar carpeta*.
- **Carpeta Constante:** la que propone *Actualizar carpeta*.

Si bajar un límite borra copias guardadas, ExtractJ te pregunta antes.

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

**Actualizar carpeta dice que no hay dónde buscar los originales.**
Añade al menos una carpeta en **Ajustes → Búsqueda de originales**. Para Java, la
carpeta `src` del proyecto.

**¿Funciona fuera de Windows?**
No: la ventana y varias acciones son de Windows.

---

## Si algo falla

- **Al abrir `ExtractJ.bat` no pasa nada.** No encuentra Python. Edita el `.bat` con
  el Bloc de notas y pon en la línea `set "PYTHONW=..."` la ruta completa a tu
  `pythonw.exe`.
- **«Falta la librería pywebview».** Instálala con
  `python -m pip install pywebview`, con el mismo Python que usa el `.bat`.
- **«ExtractJ necesita Microsoft Edge WebView2».** Instálalo desde
  [la página de Microsoft](https://developer.microsoft.com/microsoft-edge/webview2/).
- **Para ver el error completo**, ejecuta `python ExtractJ.pyw` en una consola,
  desde la carpeta del programa.
- **Si `config.json` no se puede leer**, ExtractJ lo aparta como
  `config.estropeado.json` y empieza de cero, sin borrarlo.

---

## Tus datos

Todo se queda en tu equipo. ExtractJ no se conecta a internet.

| Fichero                       | Dónde                         | Qué guarda                                                                                         |
|-------------------------------|-------------------------------|----------------------------------------------------------------------------------------------------|
| `config.json`                 | Junto al programa             | Preferencias, favoritos, recientes, historial y carpetas de búsqueda                               |
| `Extracciones guardadas/`     | Junto al programa, o donde elijas | Copias de tus últimas operaciones                                                             |
| `_contenido_extractj.json`    | Dentro de cada copia guardada | Lista de ficheros y su origen; autoriza el borrado automático                                      |
| `_origenes_extractj.json`     | En cada carpeta extraída o actualizada | El original de cada fichero, su huella, su rama de git y su workspace, y las copias no elegidas |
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
| **4.4.0** | 2026-12-24 | Dos columnas, diferencias en línea, elegir entre varias copias y estado *Creado* · [notas](docs/notas-de-version/4.4.0.md) |
| 4.3.0   | 2026-12-22  | Qué ha cambiado al devolver, aviso de Constante vieja, ignorar al actualizar y carpeta para varios · [notas](docs/notas-de-version/4.3.0.md) |
| 4.2.0   | 2026-12-22  | Workspaces, respetar el formato al devolver, usar la carpeta elegida y logo · [notas](docs/notas-de-version/4.2.0.md) |
| 4.1.0   | 2026-12-15  | Crear en el origen, ignorar, selección múltiple y varias carpetas · [notas](docs/notas-de-version/4.1.0.md) |
| 4.0.0   | 2026-12-07  | Interfaz nueva, temas, ajustes en un solo sitio y `ExtractJ.exe` · [notas](docs/notas-de-version/4.0.0.md) |
| 3.0.0   | 2026-12-07  | Una sola ventana, diferencias línea a línea, nombre de carpeta, extraer sin vaciar · [notas](docs/notas-de-version/3.0.0.md) |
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
