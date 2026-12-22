# Plan de trabajo · ExtractJ 4.2.0 «Cada rama, su sitio»

> Documento de trabajo para **Claude Code**, acordado con el autor el 22 de
> diciembre de 2026. Léelo entero, con `CLAUDE.md`, antes de tocar código. Manda
> sobre `CLAUDE.md` en lo que lo contradiga.
>
> Al terminar, lo que siga siendo útil pasa a `docs/NOTAS_TECNICAS.md` y este
> fichero se borra. Después toca `docs/PLAN_4.3.md`, en el mismo hilo.

---

## 0. En una línea

ExtractJ entiende que trabajas en **varias ramas a la vez, cada una en su carpeta**
(workspaces); deja elegir si la extracción va **dentro de una carpeta nueva o en la
elegida**; al devolver **respeta la codificación y los saltos de línea** del
original; y estrena **logo propio** en la barra de tareas.

## 1. Forma de trabajo

1. **Autonomía total**: sin preguntas ni permisos. Lo ambiguo se decide, se apunta
   como supuesto y se sigue. Un solo mensaje, al terminar la 4.3.0.
2. **Antes de empezar, publica la 4.1.0**, que está fusionada en `main` sin
   etiqueta: `gh release create v4.1.0 --target c771e01`, con el título y el texto
   en el estilo de las anteriores (mira `gh release view v4.0.0`). La Action compila
   y adjunta el `.zip`: espera a que acabe y comprueba que está.
3. Rama `release/4.2.0` (ya existe, con este plan y los logos). Un commit por
   bloque, con sus pruebas pasando.
4. **Nunca** se tocan el `config.json`, los repositorios ni las carpetas de copias
   del autor: todo se prueba en carpetas temporales, con repositorios de git de
   mentira creados para la prueba.
5. Pruebas con ventana, según `CLAUDE.md` (`EXTRACTJ_MONITOR=secundario`).

## 2. Orden

1. **D** (logo) · 2. **C** (formato) · 3. **B** (carpeta de destino) ·
4. **A** (workspaces) · 5. documentación y publicación.

`A` va al final porque se apoya en `B` y en `C`.

---

## A. Workspaces

### Qué problema resuelve

El autor trabaja en varias ramas a la vez, cada una en su ruta local. Cambiar de
rama es cambiar de carpeta: `C:\git\proyecto` → `C:\git\proyecto-feature`. Hoy cada
favorito lleva la ruta completa, así que solo sirve para una de ellas.

### Modelo

- **Workspace**: `{id, nombre, raiz, manual}`. La raíz es la carpeta que contiene
  `.git`.
- **Proyecto**: los workspaces de un mismo repositorio. El workspace activo es **por
  proyecto**: cambiarlo no toca los favoritos de otros repositorios.
- `config.json` pasa al **formato 8**: `workspaces` y `workspaces_activos`.

### Detección automática

Sin ejecutar git, ampliando `extractj/git.py`:

- Desde cada ruta conocida (favoritos, recientes, raíces de búsqueda, orígenes de
  los registros) se sube hasta `.git`.
- Si `.git` es un fichero, es un worktree: `gitdir:` lleva a
  `<común>/worktrees/<id>`, y su `commondir`, a la carpeta común.
- Desde la común salen todos: el principal (la carpeta que contiene `.git`) y uno
  por cada `<común>/worktrees/*/gitdir`, que apunta al `.git` de ese worktree.
- **Ojo:** desde git 2.48 esas rutas pueden ser **relativas**; se resuelven respecto
  a la carpeta del fichero que las contiene.
- Los que ya no existen en disco no se ofrecen. Un submódulo no es un workspace.
- Se repasa al abrir, al volver el foco a la ventana y al desplegar el selector. En
  un hilo, sin bloquear nada.
- **Clones aparte** (no worktrees): «Añadir workspace…» en Ajustes. Se elige
  cualquier carpeta de dentro y ExtractJ sube hasta la raíz. Se añade al proyecto que
  diga el usuario.
- Nombre por defecto: el de la carpeta raíz. Se puede cambiar en Ajustes.

### Selector

- Arriba del menú lateral, visible en todas las secciones: nombre del workspace y,
  debajo, su rama. Al pulsarlo, la lista, agrupada por proyecto si hay más de uno.
- **Con un solo workspace no aparece**: quien no los use no nota nada.
- Desactivado mientras se extrae, devuelve o actualiza.

### Favoritos y recientes

- Cada ruta de un grupo gana `relativa` (lo que va detrás de la raíz) y `proyecto`.
  La ruta completa **se conserva** como última conocida: así un `config.json` nuevo
  sigue abriéndose en la 4.1, y una ruta fuera de cualquier repositorio funciona como
  siempre.
- Al cargar un favorito o un reciente, cada ruta se resuelve con el workspace activo
  de su proyecto.
- Al cambiar de workspace, las líneas ya escritas en Extraer pasan a la nueva raíz.
  Se conservan extensiones, filtros y casillas.
- Si en el workspace activo esa carpeta no existe, la línea **se queda** y lo dice:
  «No existe en feature». Nunca se quita ni se cambia a otro workspace en silencio.
- **Identidad**: `clave_rutas()` y `clave_completa()` usan proyecto + relativa cuando
  los hay. Así la estrella está encendida en cualquier workspace.
- **Migración sin pérdidas**: si dos favoritos guardados eran el mismo en dos
  workspaces, al convertirlos coinciden. **No se fusionan solos**: se conservan los
  dos con su nombre. Cuidado con `_fusionar_favoritos_repetidos()` y con
  `identificador()`, que tiene que seguir siendo único en la página.
- Los recientes enseñan de qué workspace salieron.

### Una carpeta de copias por workspace

Hoy los dos usarían `CopiaJAVA`, y extraer en uno vaciaría lo del otro.

- Workspace principal: el nombre de siempre. En los demás, el automático lleva el
  nombre detrás: `CopiaJAVA-feature`.
- Marca nueva `{WS}` para los nombres propios, igual que `{EXT}`. En el principal se
  queda vacía, y se quitan los separadores sobrantes (`-`, `_` o espacio).
- **Red de seguridad**, valga el nombre que valga: si la carpeta de destino tiene
  copias de **otro** workspace, no se vacía ni se copia encima sin más. Diálogo:
  *Usar «CopiaJAVA-feature»* (de serie) / *Usar esta de todos modos* / *Cancelar*.
  *De todos modos* sigue por el camino de hoy, con su aviso de cambios sin devolver.

### Extraer, Actualizar y las raíces

- Extraer y Actualizar usan **siempre el workspace activo**.
- Las raíces de búsqueda y los originales del registro se resuelven con el activo
  igual que los favoritos: la Constante se pone al día desde la rama en la que estás.
- Si una carpeta de *Actualizar* salió de otro workspace, franja informativa: «Estas
  copias salieron de main; se actualizarán desde feature».
- Después de actualizar, el registro apunta al workspace usado.

### Devolver

**Por defecto, cada copia vuelve al workspace del que salió**, aunque el activo sea
otro. Un despiste no puede meter cambios en la rama equivocada.

**Interruptor**, para cuando se ha editado sin querer en las copias del antiguo:

- Solo sale si hay copias cargadas que no son del activo:
  «Devolver a: **su workspace (main)** | el activo (feature)».
- Al cambiarlo **se vuelve a analizar todo contra el otro** antes de poder escribir.
  El destino es la raíz del activo + la misma ruta relativa.
- La lógica de huellas ya lo protege: si el fichero es distinto en el otro workspace,
  `estado_devolucion()` da `conflicto` y no se marca solo. Está comprobado con dos
  worktrees reales. Si no existe allí, es `crear`, con su permiso de siempre.
- El botón y la confirmación dicen el destino: «Devolver 3 a feature». Aquí no sale
  además el aviso de «otra rama» (`en_otra_rama`): cambiar es justo lo que se ha
  pedido.
- **No se recuerda**: al salir de la pantalla o volver a analizar desde cero, vuelve
  a su posición de serie.
- **Lo devuelto pasa a ser del activo**: en el registro de la carpeta cambian su
  origen, huella, rama, raíz y texto base. Lo no devuelto sigue siendo del antiguo;
  una carpeta puede tener ficheros de los dos.
- **Deshacer** lo deja todo como estaba, también el registro: el fichero vuelve a ser
  del antiguo, con su referencia de antes. Para eso, el marcador de la copia de
  seguridad guarda el origen, la huella, la rama y la raíz previos, y el texto base
  previo se guarda con ella. Si falta el texto base, el fichero se queda sin él (solo
  «copia frente a original»), nunca con uno equivocado (`leer_base` ya lo comprueba).

**Workspace borrado** (`git worktree remove` tras fusionar; será habitual): hoy sus
copias saldrían como `crear` y ExtractJ ofrecería **recrear carpetas en una ruta
muerta**. En su lugar: estado de problema «Su workspace ya no existe», franja con el
nombre y botón para pasar el interruptor al activo. Nunca se crean carpetas fuera de
una raíz existente.

El registro (`_origenes_extractj.json`) pasa a la versión 4, con `raices`
`{fichero: raíz}`. En los antiguos se deduce subiendo desde el original.

### Pruebas

- Detección: principal, worktrees, rutas relativas de git 2.48, worktree borrado,
  submódulo, clon manual y carpeta sin git.
- Favorito guardado en uno y cargado en otro; carpeta que no existe; ruta fuera de git.
- Migración 7 → 8 con favoritos gemelos: no se pierde ninguno.
- Extraer en dos workspaces seguidos: la copia del primero, intacta.
- Devolver al suyo, al activo, con conflicto, creando, y deshacer: registro idéntico
  al de antes.
- Workspace borrado: no se crea ninguna carpeta.
- Mayúsculas y minúsculas en las raíces, y una raíz que es prefijo de otra
  (`proyecto` y `proyecto-feature`): se compara por carpetas, no por texto.

---

## B. Carpeta de destino

### Qué problema resuelve

Si eliges tu carpeta final, ExtractJ crea otra dentro. El autor quiere poder decir
«aquí mismo», y que nunca salga `abc\abc\`.

### Qué hace

- Junto a *Destino*, un selector: **Crear carpeta dentro** (como hasta ahora) |
  **Usar esta carpeta**. Con el segundo, el campo del nombre se esconde.
- **Si la elegida ya se llama como la que se iba a crear, se usa la elegida**, sin
  distinguir mayúsculas y con el nombre automático o el propio: `abc` + `abc` =
  `abc\`.
- La línea de debajo enseña siempre la **ruta final** y qué va a pasar: se creará, se
  copiará encima o se vaciará.
- Toda la app calcula la ruta final con **una sola función**. Hoy se monta por
  separado en `_ver_destino()` y en `_extraer()`.
- Las reglas de seguridad no cambian: solo se vacía, con permiso, lo que creó
  ExtractJ. Lo que ya era del usuario se copia encima y se pregunta por los nombres
  repetidos (`es_preexistente`).
- Una carpeta usada con «Usar esta carpeta» que no tenía registro cuenta como del
  usuario **aunque estuviera vacía o la haya creado ExtractJ en ese momento**.
- Si la ruta escrita no existe pero la de encima sí, se ofrece crearla.

### Favoritos

- Guardan el modo. Con «Usar esta carpeta» guardan también **la ruta**: sin ella, el
  favorito extraería en la que hubiera puesta en ese momento.
- El modo (y la ruta, si la lleva) cuentan para encender la estrella.
- Los de antes: «Crear carpeta dentro».
- Con workspaces: si la ruta guardada está dentro de un workspace, `error_destino`
  sigue mandando (no se extrae dentro del origen).

### Comprobar en Windows

El autor dice que el selector «coge siempre la carpeta anterior a la elegida».
Compruébalo con el diálogo de verdad: que `create_file_dialog(FOLDER)` devuelve la
carpeta **en la que estás** y no la de encima, entrando en ella y también solo
seleccionándola. Si falla, arréglalo y apúntalo en «Corregido».

---

## C. Devolver sin cambiar el formato

### Qué problema resuelve

*Devolver* copia los bytes tal cual. Si el editor guardó la copia en UTF-8 o con LF,
el original cambia de formato. Comprobado: un original en cp1252 con «año», devuelto
desde una copia en UTF-8, acaba en UTF-8, y con otros cambios el panel no lo avisa.
En un proyecto antiguo eso rompe las tildes, y en git sale cambiado el fichero entero.

### Qué hace

- Al devolver, el texto de la copia se escribe con **la codificación, el BOM y los
  saltos de línea del original**.
- Después, la copia queda **con los mismos bytes** que el original. Es la regla que ya
  sigue todo el programa (tras devolver, copia = original = referencia) y evita que
  salga cambiada otra vez. Los bytes previos de la copia van a la copia de seguridad,
  y *Deshacer* los restaura.
- **Si solo cambia el formato**, no hay nada que devolver: estado nuevo «Solo cambia
  el formato», en *Sin cambios* y sin marcar.
- Interruptor en Ajustes, encendido de serie: «Respetar la codificación y los saltos
  de línea del original».

### Reglas

| Original | Qué se hace |
|---|---|
| UTF-8, con o sin BOM | UTF-8, con el mismo BOM |
| cp1252 | Se convierte a cp1252 |
| cp1252, y la copia tiene un carácter que no cabe (`→`, `中`) | **No se convierte a medias ni se pone «?»**. Se avisa con el carácter y la línea, y se elige: devolverlo en UTF-8 o saltarlo |
| Solo ASCII | No se puede saber: se deja la codificación de la copia |
| Todo CRLF o todo LF | Los saltos del original |
| Saltos mezclados, o sin ninguno | No se tocan |
| Binario, o más de 2 MB | Bytes tal cual, como hoy |

- El salto final (que exista o no) es contenido, no formato: manda la copia.
- Función pura, sin ventana, junto a `decodificar_texto()`.
- **Ojo con las huellas**: `h_local`, la huella nueva del marcador y la base salen de
  los bytes **escritos**, no de la copia de antes. Afecta a `separar_movidas`,
  `_ficha_devuelta`, `registrar_devolucion` y `separar_tocados`.
- La escritura en el original sigue conservando fechas y permisos como hasta ahora.
- *Actualizar* y *Crear* no cambian: ahí no hay formato que respetar.

### Pruebas

Cada fila de la tabla, ida y vuelta con *Deshacer*, y que con el interruptor apagado
los bytes son los de la copia.

---

## D. Logo e icono propios

Los dibujos ya están hechos y elegidos por el autor: **un documento doblado en barco
de papel**. Están en `extractj/recursos/`:

- `logo_32.png` y `logo_16.png`: los originales, píxel a píxel. El de 16 está dibujado
  aparte, no es una reducción.
- `extractj.ico`: 16, 32, 64 y 256 px. Los grandes, por **vecino más cercano**. Si
  hay que rehacerlo: `python empaquetado/icono.py`.

**No los redibujes, suavices ni retoques.**

- La ventana usa el icono también desde el código, no solo en el `.exe` (estaba en
  pendientes: «el icono es el de Python»).
- **Botón propio en la barra de tareas**: Windows agrupa por AppUserModelID, no por
  icono. `SetCurrentProcessExplicitAppUserModelID("jiahaoye04.ExtractJ")` con
  `ctypes`, **antes de crear ninguna ventana**.
- pywebview documenta `icon=` solo para otras plataformas. En Windows, ponlo en la
  ventana nativa (`forma.Icon`, en su hilo, como ya se hace con `MinimumSize`) y
  comprueba el botón de la barra, `Alt+Tab` y la barra de título.
- `compilar.py`: fuera `crear_icono()`; usa el `.ico` del paquete, e incluye
  `extractj/recursos/` en el ejecutable.
- El logo, también en la cabecera del README, ampliado sin suavizar
  (`docs/img/` o similar), y en la app donde quede bien (Ajustes → versión).

---

## 3. Documentación y publicación

Lo que pide `CLAUDE.md`, y además:

- Capturas nuevas de Extraer y Devolver, con datos inventados.
- README: sección de workspaces con un ejemplo de `git worktree`, y la tabla de
  formatos.
- ⚠️ en el CHANGELOG para lo que cambia de comportamiento: la carpeta con el mismo
  nombre ya no se anida, y al devolver se respeta el formato del original.
- Título de la versión: «Cada rama, su sitio». Si encuentras uno mejor, cámbialo.

Publicar: pruebas en verde → este plan se borra en el último commit → push → PR →
fusión en `main` → `gh release create v4.2.0` → comprobar que la Action adjunta el
`.zip` y que los enlaces del CHANGELOG responden.

Luego, rama `release/4.3.0` desde `main` y a por `docs/PLAN_4.3.md`.
