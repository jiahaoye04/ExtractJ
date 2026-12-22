# Plan de trabajo · ExtractJ 4.3.0 «Lo que has cambiado»

> Documento de trabajo para **Claude Code**, acordado con el autor el 22 de
> diciembre de 2026. Va **después** de publicar la 4.2.0, en el mismo hilo y con la
> misma forma de trabajo (§1 de `docs/PLAN_4.2.md`, en el historial de git). Si la 4.2.0 ha cambiado algo de
> lo que se da por hecho aquí, manda el código.
>
> Al terminar, lo útil pasa a `docs/NOTAS_TECNICAS.md` y este fichero se borra.

---

## 0. En una línea

Tras devolver, ExtractJ te lleva a **ver qué has cambiado**; *Actualizar* también
deja **ignorar**; se ubican **varios ficheros de golpe**; y avisa cuando la
**Constante se ha quedado vieja**.

## A. Pestaña «Devueltos»

- **Salto automático**: al terminar de devolver, si se ha devuelto algo, la tabla pasa
  sola a *Devueltos* con el primer fichero seleccionado. Si no se ha devuelto nada, se
  queda donde estaba.
- **Qué se compara**: después de devolver, copia y original son iguales, así que hoy
  el panel dice «Son iguales». Hay que comparar **el original de antes**, que está en
  la copia de seguridad (`copia["carpeta"]` + `guardado_como`), con **el de ahora**.
  Títulos: «Antes» y «Ahora».
- Un fichero **creado** no tiene «antes»: se enseña entero como añadido.
- **Diff compacto**: solo las líneas cambiadas y 3 de contexto a cada lado. Lo demás
  se pliega en una línea, «··· 124 líneas iguales ···», que se despliega al pulsarla.
  `Alt+↓` y `Alt+↑` siguen saltando entre cambios.
- El compacto es solo para *Devueltos*. En las otras pestañas se decide qué hacer y
  hace falta el fichero entero.
- Si la copia de seguridad ya no está (retención), se dice; no se enseña un diff vacío.
- El plegado se calcula en Python, sobre las filas que ya da `diferencias.py`: cálculo
  puro y con pruebas. La lista virtual de la página sigue igual.

## B. Ignorar en «Actualizar carpeta»

- Como en *Devolver*: botón, clic derecho, selección múltiple y recuerdo entre
  sesiones. Se ignoran los problemas (*Varios candidatos*, *No encontrado*, *Error al
  leer*).
- **Las dos listas son independientes**: ignorar algo en una pantalla no lo esconde en
  la otra. Cada ignorado gana `en: "devolver" | "actualizar"`; los de antes son de
  *Devolver*.
- En *Ajustes → Ficheros ignorados* se ve de qué pantalla es cada uno.
- La selección múltiple de `tabla()` pasa a estar también en *Actualizar*.

## C. «Elegir carpeta…» para varios

- Con varios ficheros sin original seleccionados, el botón dice «Elegir carpeta para
  5…» y se elige una sola vez. El destino de cada uno es esa carpeta + su nombre.
- El que ya exista allí se compara; el que no, queda como *No está en el origen*, sin
  crear nada hasta devolver.
- Si en la selección hay ficheros que no admiten carpeta (con original, o con varios
  candidatos), se aplica al resto y se dice cuántos se han saltado.

## D. Aviso de Constante desactualizada

- Al abrir, en segundo plano, se comparan los originales de la Constante con las
  huellas de su registro. **Con workspaces, los del activo.**
- Si hay cambios, una franja en *Extraer*: «5 ficheros de ConstanteJAVA han cambiado
  en feature → Actualizar». Lleva a *Actualizar* con esa carpeta ya analizada.
- Barato: primero fecha y tamaño; la huella, solo de lo que haya cambiado. Se puede
  cancelar y no bloquea nada (mira `revisar_recientes`).
- Se repasa al cambiar de workspace, después de actualizar y al volver el foco, como
  mucho cada 5 minutos.
- La franja se puede cerrar y no vuelve hasta que cambie algo más.
- Sin registro, sin originales o sin carpeta: ni franja ni error.
- Un original que ya no existe no cuenta como cambiado.

## Descartado

Exportar los cambios como `.patch`: después de devolver, git ya da ese diff. Quítalo
de «Pendiente» en las notas técnicas y apúntalo como descartado.

## Entrega

Documentación, PR, fusión y release como en la 4.2.0. Después, **un solo mensaje** al
autor, corto y en castellano, con las dos versiones juntas:

1. Qué trae cada una, en pocas líneas, y el enlace a sus releases.
2. Los **supuestos** que has decidido tú.
3. Qué se ha probado de verdad en Windows y qué no.
4. Cómo probarlo en 3-5 pasos con dos workspaces.
