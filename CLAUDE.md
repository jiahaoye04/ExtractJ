# Instrucciones para Claude Code · ExtractJ

ExtractJ es una utilidad de escritorio para Windows 11 que extrae ficheros de
un árbol de carpetas (por ejemplo, los `.java` de un repositorio grande) a una
carpeta plana, deja retocarlos allí y los devuelve a su sitio con *Devolver al
origen*. También pone al día carpetas de referencia con *Actualizar carpeta*.
Se desarrolla como un producto real, con versiones, notas de versión y
documentación cuidada.

Si existe un `docs/PLAN_X.Y.md` para la versión en curso, **léelo entero antes
de empezar**: manda sobre este fichero en lo que contradiga.

---

## Forma de trabajar

1. Las ideas del autor son eso, ideas, no reglas cerradas, y los números que
   da son orientativos: se calibran al probar. Si ves un fallo o una mejora en
   algo ya decidido, dilo sin reparos.
2. Se prefieren las soluciones **automáticas**, que no piden nada al usuario,
   frente a atajos de teclado o pasos manuales.
3. Trabaja por partes pequeñas y comprobables, con un commit por parte.
4. Si algo es ambiguo y el plan de la versión no dice que preguntes, decide lo
   más razonable y coherente con el resto, **apúntalo como supuesto** y sigue.
   Los supuestos se listan al entregar.
5. **Nunca** se borran ni se sobrescriben datos del autor fuera del repo (sus
   proyectos, su `config.json`, sus carpetas de copias) para probar: usa
   carpetas temporales.
6. Responde en castellano de España.

## Principios técnicos (desde la 4.0)

- **Interfaz en HTML/CSS con [pywebview](https://pywebview.flowrl.com/)**
  (WebView2 de Windows 11). Toda la lógica vive en Python; la página solo
  pinta y recoge lo que elige el usuario.
- **Pocas dependencias.** Solo `pywebview`. Cualquier otra hay que
  justificarla y pedirla antes. Para compilar el `.exe` se usan además
  `pyinstaller` y `pillow`, solo en `empaquetado/requirements.txt`.
- **Python 3.11 o posterior** (lo exige pythonnet, que usa pywebview).
- **API de Windows con `ctypes`**, sin `pywin32`.
- **Nunca perder datos del usuario.** Todo cambio de formato de la
  configuración o de los registros lleva migración automática desde el
  formato anterior. Los ficheros se escriben de forma atómica: primero a un
  temporal y luego se reemplaza.
- La lógica que no dependa de Windows ni de la ventana no importa `webview`
  ni `ctypes`, para poder probarla en cualquier sistema.
- Las operaciones largas (analizar, extraer, revisar Recientes, comparar
  ficheros grandes) van en hilos y se pueden cancelar. La interfaz nunca se
  queda congelada.
- Las rutas se comparan siempre con `normalizar_ruta()`.
- Los textos de la interfaz están centralizados en `extractj/textos.py`, con
  ortografía correcta (tildes y eñes).

## Probar

- Estás en Windows: **ejecuta la app de verdad** y comprueba lo que cambies.
  Con `pythonw` los errores no se ven: para ver la traza, lánzala con
  `python.exe`. El alias de Microsoft Store puede tapar a `python` en el
  PATH: prueba con `py -3` o busca el ejecutable real (normalmente en
  `%LOCALAPPDATA%\Python\bin\`).
- La lógica lleva pruebas con `unittest` de la biblioteca estándar en
  `tests/`. Se ejecutan con `python -m unittest` desde la raíz y **nunca**
  tocan el `config.json` ni las carpetas reales del autor.
- **El autor sigue usando el equipo mientras pruebas.** Las ventanas de
  prueba se abren en un monitor secundario, nunca en el principal, y sin
  robar el foco. Nada aparece junto al cursor (tooltips, menús, avisos) si el
  cursor está en el monitor principal: no muevas el ratón real ni simules
  clics del sistema; maneja la interfaz desde dentro. Si solo hay un monitor,
  deja las pruebas con ventana para el final y apúntalas como no hechas.
- Al entregar, indica qué se ha probado de verdad y qué no.

## Versiones y Git

- Versionado semántico: **mayor** si cambia cómo funciona algo que ya existía
  (incluye rutas, ficheros o requisitos), **menor** si añade funciones y
  **parche** si corrige.
- La versión vive en `extractj/version.py` (`VERSION`) y se ve en la
  interfaz.
- Rama `release/X.Y.Z`. Mensajes de commit en castellano, en el estilo del
  repo: `X.Y.Z · Qué cambia`.
- **Autor de los commits: `jiahaoye04 <jiahaoye0427@gmail.com>`**,
  configurado en el repo local. Compruébalo con `git log` antes de subir
  nada. Sin líneas `Co-Authored-By`.
- Nada de push hasta que la versión esté terminada y probada, salvo que el
  plan de la versión diga otra cosa.
- **Nunca** se suben `config.json`, `Extracciones guardadas/`, ficheros de
  registro, `build/`, `dist/` ni lanzadores con la ruta real de Python (en el
  repo llevan el marcador `{your_location}`).

## Documentación de cada versión

| Fichero | Contenido |
|---|---|
| `CHANGELOG.md` | Entrada `## [X.Y.Z] — AAAA-MM-DD · «Título»` con Añadido / Cambiado / Corregido / Eliminado. ⚠️ en los cambios de comportamiento. Enlace al pie. |
| `docs/notas-de-version/X.Y.Z.md` y `.en.md` | Notas al estilo de un producto oficial: tabla de cabecera, «Lo más destacado», una sección por novedad, «A tener en cuenta» y «Cómo actualizar» |
| `docs/notas-de-version/README.md` y `.en.md` | Fila nueva en el índice |
| `docs/NOTAS_TECNICAS.md` | Cuaderno de desarrollo: el porqué de cada decisión, los fallos encontrados y «Pendiente / posibles mejoras» |
| `README.md` y `README.en.md` | Insignia de versión, recuadro de novedades y secciones de uso afectadas |

- README y notas de versión en castellano y en inglés; CHANGELOG y notas
  técnicas, solo en castellano.
- **Nada personal en el repo**, que es público: ni rutas del equipo del autor,
  ni nombres de sus proyectos o de su empresa. En los ejemplos, datos
  inventados.
