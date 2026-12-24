# Plan de trabajo · ExtractJ 4.4.0 «A dos columnas»

> Documento de trabajo para **Claude Code**, acordado con el autor el 24 de diciembre de
> 2026. Sale de usar la 4.3.0 a diario. *Devolver al origen* es de lo que más usa.
>
> Al terminar, las decisiones y lo aprendido pasan a `docs/NOTAS_TECNICAS.md` y este
> fichero se borra.

---

## 0. En una línea

*Devolver al origen* pasa a **dos columnas**, lo que se crea dice **«Creado»** y, si dos
copias van al mismo original, **eliges cuál** en la propia lista.

## Decisiones

| Problema | Decisión | Por qué |
|---|---|---|
| Un fichero creado al devolver sale como «Devuelto» | Estado propio, «Creado» | Es lo que ha pasado |
| Todo a lo ancho y con muy poca altura | Lista a la izquierda, diferencias a la derecha | La altura es lo que falta |
| En media ventana, dos lados cortan las líneas | «En línea» de serie, con botón a «Lado a lado» | Aceptado por el autor |
| Dos copias distintas al mismo original | Se agrupan y se elige una | Hoy se desmarcan las dos y, si se marcan ambas, no va ninguna |
| La copia no elegida | «No elegida»: deja de avisar y **nunca se borra** | Aceptado por el autor |

## A. Estado «Creado»

- Tras devolver, las filas con `creado` pasan a `estado="creado"`; las demás siguen en
  `"devuelto"`. Hoy `_devolver` pone `"devuelto"` a todas (`puente_revision.py`).
- Tono de hecho, texto y explicación propios. Cuenta en la pestaña de lo hecho junto a los
  devueltos, en el resumen y en el orden de estados.
- Repasa todo lo que compara con `"devuelto"`: diferencias, grupos, vecinas, historial,
  deshacer y pruebas.
- Si se vuelve a editar esa copia y se devuelve otra vez, ya es «Devuelto». Si se deshace,
  vuelve a *No está en el origen*.
- El historial distingue también cuántos se crearon, si ya guarda el dato.

## B. Dos columnas

Vale para *Devolver al origen* y *Actualizar carpeta*, que comparten `revision.js`.

- **Izquierda, la lista** (unos 2/5): pestañas, ficheros y su explicación. **Derecha, las
  diferencias**, a toda la altura. El divisor es vertical, se arrastra, funciona con teclado
  y se recuerda. Las acciones siguen abajo, siempre a la vista.
- **La cabecera cede altura**: las carpetas, en una sola línea de etiquetas con su casilla y
  su ✕, que salta de línea solo si no caben; la nota de la copia de seguridad, a la ayuda
  emergente; título, resumen y *Analizar*, compactos. *Actualizar* tiene además carpetas de
  búsqueda: que tampoco ocupen altura fija.
- **Cada fila, en dos renglones**: nombre y estado arriba; debajo, la carpeta del original,
  recortada por el principio. La ruta entera y «Encontrado por», en la ayuda emergente y en
  la cabecera de las diferencias. Si la lista se ensancha lo bastante, vuelven las columnas.
- **No se pierde nada**: ordenar por cualquiera de las columnas de hoy, selección múltiple,
  menú contextual, atajos, *Devolver a*, franjas y lista virtual con miles de ficheros.
- Diferencias plegadas: la lista ocupa todo el ancho.
- **Ventana estrecha** (mínimo, 760 px): se vuelve a apilar como hoy, sin recortes. El corte
  se calibra mirando capturas.
- El reparto horizontal va en una clave nueva de la configuración: `reparto` es una fracción
  del alto y no debe reinterpretarse.
- **Medida**: con la ventana de serie (1180×800) y 100 % de escala, en *Devolver* se ven al
  menos 9 ficheros y 22 líneas de diferencias a la vez. Mide antes y después y apúntalo.

### Diferencias «En línea»

- Un solo texto: lo borrado y, debajo, lo añadido, con sus dos numeraciones y lo cambiado
  dentro de la línea resaltado, como hasta ahora.
- Botón **En línea / Lado a lado**, recordado, y único para las dos pantallas. De serie, *En
  línea*.
- Todo lo del panel sigue valiendo en los dos modos: pliegues de *Devueltos*, `Alt+↓/↑`,
  modos de conflicto, ignorar espacios y ficheros grandes.
- En *Actualizar* entra lo del original: que «añadido» y «borrado» no salgan al revés.
- Al copiar, sin números ni signos.

## C. Dos copias al mismo original

- Las copias que chocan (`copias_que_chocan`) salen **juntas**, en un grupo: «Cupon.java · 2
  copias, elige una». Cada una con su carpeta, su fecha y un selector de opción única. Vale
  para tres o más.
- De entrada no hay ninguna elegida: decide el usuario. Elegir una la marca y quita las
  demás; se puede volver a ninguna.
- Con una copia del grupo seleccionada, el panel deja comparar **con el original** o **con la
  otra copia**.
- Así nunca hay dos marcadas al mismo sitio desde la pantalla. La comprobación de
  `_confirmar_choques` **se queda** como última defensa.
- «Marcar cambiados» no elige por el usuario. Si queda algún grupo sin elegir, *Devolver*
  sigue con el resto y lo dice en el resumen.
- Copias iguales, o que dejarían igual el original, no chocan: como hoy.

### «No elegida»

- Cuando la elegida **ya se ha devuelto**, las otras del grupo pasan a «No elegida»: tono
  normal, en *Sin cambios*, sin franja ni aviso. Antes de devolver no se apunta nada.
- **Se recuerda** entre análisis y sesiones, con la huella de la copia. Si se vuelve a
  editar, deja de valer y se analiza como cualquier otra.
- Clic derecho → «Volver a tener en cuenta». Al deshacer la devolución, también vuelven.
- **La copia no se toca ni se borra.** Ese trabajo no está en el origen: los avisos previos a
  vaciar o sustituir copias la siguen contando como modificada. La marca de «cambios sin
  devolver» de Recientes, no.
- Si cambia el formato de la configuración o del registro, con migración.

## Pasos y dependencias

1. **A**, pequeño e independiente.
2. **B**, primero el reparto y la cabecera, después «En línea».
3. **C**, sobre la lista de B. La parte de Python (huella, estado, migración) puede ir a la
   vez que B si no se pisan ficheros.
4. Revisión, documentación y entrega.

## Pruebas

- Estados y grupos, crear → editar → devolver otra vez, deshacer, elección entre 2 y 3
  copias, no elegida que se recuerda y que caduca al editarla, y vaciar una carpeta con una
  no elegida dentro.
- La página en un navegador con puente de mentira: 1180×800, 760×520 y maximizada, a 100 %,
  125 % y 150 %, con tema claro y oscuro, 0, 5 y 2.000 ficheros y nombres muy largos. Mira
  las capturas.
- La prueba de humo de Windows pasa por las dos vistas de diferencias.

## Entrega

- Documentación completa según `CLAUDE.md`, con capturas nuevas de *Devolver*: las actuales
  son de la 4.0.0.
- Versión 4.4.0, PR a `main`, fusión y release.

## Solo se puede comprobar en el equipo del autor

La comodidad real con sus ficheros, el escalado de su monitor y mover la ventana entre
monitores.
