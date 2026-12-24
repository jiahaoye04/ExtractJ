/* Listas largas, tablas y menú contextual. */

/* Pinta solo los renglones que se ven, todos del mismo alto: con miles va igual de
   fluida que con diez. `pintar(i)` crea el renglón i. */
function listaVirtual(caja, alto, pintar) {
  const suelo = h("div", { className: "suelo", role: "presentation" }), vivos = new Map();
  let total = 0;
  const haySeleccion = () => { const s = getSelection(); return !s.isCollapsed && suelo.contains(s.anchorNode); };
  function repasar() {
    let desde = Math.max(0, Math.floor(caja.scrollTop / alto) - 8);
    let hasta = Math.min(total, Math.ceil((caja.scrollTop + caja.clientHeight) / alto) + 8);
    if (vivos.size && haySeleccion()) {   // sin soltar el texto que se está seleccionando
      const a = Math.min(desde, ...vivos.keys()), b = Math.max(hasta - 1, ...vivos.keys()) + 1;
      if (b - a < 5000) [desde, hasta] = [a, b];
    }
    for (const [i, e] of vivos) if (i < desde || i >= hasta) { e.remove(); vivos.delete(i); }
    let siguiente = null;
    for (let i = hasta - 1; i >= desde; i--) {
      let e = vivos.get(i);
      if (!e) {
        e = pintar(i);
        e.style.top = i * alto + "px";
        e.style.height = alto + "px";
        vivos.set(i, e);
        suelo.insertBefore(e, siguiente);
      }
      siguiente = e;
    }
  }
  caja.append(suelo);
  caja.addEventListener("scroll", repasar, { passive: true });
  new ResizeObserver(repasar).observe(caja);
  return {
    suelo, vivos,
    poner(n, otroAlto = alto) {
      total = n;
      alto = otroAlto;
      suelo.style.height = n * alto + "px";
      suelo.replaceChildren();
      vivos.clear();
      repasar();
    },
  };
}

/* ---------------------------------------------------------- menú contextual */
/* `opciones` es [[contenido, acción o null si no se puede, props]], con null de separador
   y un texto suelto de rótulo. */
function abrirMenu(opciones, x, y) {
  const antes = document.activeElement;
  const menu = h("div", {
    className: "contextual", role: "menu", popover: "auto",
    ontoggle: (e) => { if (e.newState === "closed") menu.remove(); },
    onkeydown: (e) => {
      e.stopPropagation();
      const vivas = [...menu.querySelectorAll("button:enabled")], i = vivas.indexOf(document.activeElement);
      const a = { ArrowDown: i + 1, ArrowUp: i - 1, Home: 0, End: -1 }[e.key];
      if (e.key === "Escape" || e.key === "Tab") cerrar();
      else if (a != null) vivas.at(a % vivas.length)?.focus();
      else if (e.key === "Enter" || e.key === " ") return;      // pulsa el botón
      e.preventDefault();
    },
  }, opciones.map((o) => (!o ? h("hr") : typeof o === "string" ? h("div", { className: "rotulo pista" }, o)
    : h("button", { role: "menuitem", disabled: !o[1], onclick: () => { cerrar(); o[1](); }, ...o[2] }, o[0]))));
  const cerrar = () => { menu.hidePopover(); antes?.focus(); };
  document.body.append(menu);
  menu.showPopover();
  const b = menu.getBoundingClientRect();
  menu.style.left = Math.max(4, Math.min(x, innerWidth - b.width - 4)) + "px";
  menu.style.top = Math.max(4, y + b.height > innerHeight - 4 ? y - b.height : y) + "px";
  (menu.querySelector("button:enabled") ?? menu).focus({ focusVisible: false });
}

/* Lo que se puede hacer con una copia y su original. Lo que ya no existe, desactivado. */
async function opcionesRutas(copia, original) {
  const [hayCopia, hayOriginal] = await pedir("existen", [copia, original]);
  return ["abrir", "mostrar", "copiar"].flatMap((como, i) => [
    ...(i ? [null] : []),
    [t("menu." + como + "_copia"), hayCopia && (() => abrirRuta(copia, como))],
    [t("menu." + como + "_original"), hayOriginal && (() => abrirRuta(original, como))],
  ]);
}

/* Una ruta que, si no cabe, pierde el principio: el final es lo que la distingue. */
const rutaPorElFinal = (ruta) => h("span", { className: "por_el_final" }, h("bdi", { dir: "ltr" }, ruta));

/* Una ruta que, si no cabe, se recorta por el medio: lo que distingue a una de otra
   suele estar al final. */
function rutaRecortada(ruta) {
  const corte = ruta.lastIndexOf("\\", ruta.lastIndexOf("\\") - 1);
  return corte <= 0 ? ruta : h("span", { className: "ruta_recortada" }, h("span", {}, ruta.slice(0, corte)), h("span", {}, ruta.slice(corte)));
}
const noCabe = (e) => [e, ...e.querySelectorAll("span")].some((x) => x.scrollWidth > x.clientWidth && x.clientWidth);

/* -------------------------------------------------------------------- tabla */
/* columnas: [{clave, ancho, titulo, ordena, clase, entera}]; la última se estira y, si
   no caben, encogen las que no son `entera`.
   celda(fila, clave) da el contenido; las filas llevan un `id`. Avisos: alElegir(),
   alAbrir(fila) con doble clic o Enter, alMarcar(fila, valor) y menu(fila, seleccionadas).
   Con `multiple`, se eligen varias como en el Explorador: Ctrl+clic, Mayús+clic,
   Mayús+flechas y Ctrl+A. La elegida es la última tocada; `seleccionadas()`, todas.
   Con `estrecha(fila)`, si no llega a `anchoColumnas()` cada fila va en dos renglones, con
   lo que esa devuelva, `ayuda(fila)` al pasar por encima y el orden en un menú.
   Una fila con `titulo` (lo que se ve lo da `titulo(fila, en dos renglones)`) encabeza a las de debajo: ni se elige ni se marca. */
let numeroTabla = 0;
function tabla({ nombre, columnas, celda, clase, alElegir, alAbrir, alMarcar, menu, orden, alOrdenar, alVacio, estrecha, titulo, ayuda, anchoColumnas, multiple = false }) {
  const yo = "tabla" + ++numeroTabla, anchos = columnas.map((c) => c.ancho);
  let enDos = false, ALTO = 32;
  const minimo = (c) => (c.titulo && !c.entera ? Math.round(c.ancho * 0.62) : c.ancho), minimos = columnas.map(minimo);
  let filas = [], elegido = null, seleccion = new Set(), ancla = null;
  const cabezas = columnas.map((c, i) => h("div", { className: "cabeza_columna " + (c.clase ?? ""), role: "columnheader" },
    c.ordena ? h("button", { onclick: () => alOrdenar(c.clave), ayuda: t("columna.ordenar", { columna: c.titulo.toLowerCase() }) }, h("span", {}, c.titulo), h("span", { className: "flecha", "aria-hidden": "true" })) : h("span", {}, c.titulo),
    i < columnas.length - 1 && c.titulo && tirador(i)));
  const aviso = h("div", { className: "sin_filas" });
  const ordenarPor = estrecha && h("button", { ayuda: t("columna.ordenar_ayuda"), onclick: (e) => {
    const r = e.currentTarget.getBoundingClientRect(), o = orden();
    abrirMenu(columnas.filter((c) => c.ordena).map((c) => [c.titulo, () => alOrdenar(c.clave), { role: "menuitemradio", "aria-checked": c.clave === o.columna }]), r.left, r.bottom);
  } }, h("span"), h("span", { className: "flecha", "aria-hidden": "true" }));
  const cabezaEstrecha = estrecha && h("div", { className: "cabeza_columna", role: "columnheader" }, ordenarPor);
  const cabeza = h("div", { className: "cabeza_tabla", role: "row" }, cabezas);
  const caja = h("div", { className: "filas", role: "grid", tabIndex: 0, "aria-label": nombre }, cabeza);
  const lista = listaVirtual(caja, 32, pintarFila);
  const raiz = h("div", { className: "tabla" }, caja, aviso);
  if (multiple) caja.setAttribute("aria-multiselectable", "true");

  function pintarFila(i) {
    const f = filas[i];
    if (f.titulo) return h("div", { className: "renglon titulo_grupo", role: "row", "aria-rowindex": i + 2 }, h("div", { className: enDos ? "celda en_dos" : "celda", role: "gridcell" }, titulo(f, enDos)));
    const de = enDos ? columnas.filter((c) => c.clave === "marcado") : columnas;
    return h("div", { className: "renglon " + (clase?.(f) ?? ""), role: "row", id: yo + "_" + f.id, "aria-selected": seleccion.has(f.id), "aria-rowindex": i + 2, "data-i": i },
      de.map((c) => {
        const x = celda(f, c.clave);
        return h("div", { className: "celda " + (c.clase ?? ""), role: "gridcell" }, c.clave === "marcado" ? x != null && marca(f, x) : x);
      }), enDos && h("div", { className: "celda en_dos", role: "gridcell" }, estrecha(f)));
  }
  /* La casilla o, si de varias solo vale una, una opción que se puede volver a quitar. */
  function marca(f, puesta) {
    const comun = { checked: puesta, tabIndex: -1, "aria-label": t("revision.marcado") };
    return f.grupo ? h("input", { type: "radio", ...comun, onclick: (e) => { e.preventDefault(); alMarcar(f, !puesta); } })
      : h("input", { type: "checkbox", ...comun, onchange: (e) => alMarcar(f, e.target.checked) });
  }
  /* La ayuda de una celda solo hace falta si no cabe. En dos renglones, siempre: no se ve todo. */
  caja.addEventListener("pointerover", (e) => {
    const c = e.target.closest(".celda"), r = c?.closest("[data-i]");
    if (c?.textContent) ponerAyuda(c, enDos && r ? !c.classList.contains("casilla_fila") && ayuda(filas[r.dataset.i]) : noCabe(c) ? c.textContent : "");
  });

  /* Cambiar el ancho de una columna arrastrando su borde. */
  function tirador(i) {
    const mover = (e) => { anchos[i] = minimos[i] = Math.max(60, anchos[i] + e.movementX); ponerAnchos(); };
    return h("span", {
      className: "tirador",
      onpointerdown: (e) => { anchos[i] = cabezas[i].offsetWidth; e.target.setPointerCapture(e.pointerId); e.target.addEventListener("pointermove", mover); },
      onlostpointercapture: (e) => e.target.removeEventListener("pointermove", mover),
      ondblclick: () => { anchos[i] = columnas[i].ancho; minimos[i] = minimo(columnas[i]); ponerAnchos(); },
    });
  }
  function ponerAnchos() {
    caja.style.setProperty("--columnas", anchos.map((a, i) => `minmax(${minimos[i]}px, ${i < anchos.length - 1 ? a + "px" : "1fr"})`).join(" "));
    caja.style.setProperty("--ancho", minimos.reduce((a, b) => a + b) + "px");
  }
  ponerAnchos();

  /* De columnas a dos renglones, y al revés, sin perder el sitio. */
  function repasarAncho() {
    const ahora = !!raiz.clientWidth && raiz.clientWidth < anchoColumnas();
    if (!raiz.clientWidth || ahora === enDos) return;
    const primera = caja.scrollTop / ALTO;
    enDos = ahora;
    ALTO = enDos ? 44 : 32;
    raiz.classList.toggle("estrecha", enDos);
    cabeza.replaceChildren(...(enDos ? [cabezaEstrecha] : cabezas));
    lista.poner(filas.length, ALTO);
    caja.scrollTop = primera * ALTO;
    if (indice() >= 0) aLaVista(indice());
  }
  if (estrecha) new ResizeObserver(repasarAncho).observe(raiz);

  /* Desde `i`, la primera fila que no sea un título, hacia ese lado. */
  function saltarTitulos(i, hacia = 1) {
    while (filas[i]?.titulo) i += hacia;
    return i;
  }
  const deVerdad = () => filas.filter((f) => !f.titulo);
  const indice = () => filas.findIndex((f) => f.id === elegido);
  /* `como`: "sola" deja solo esa; "suma" la pone o la quita (Ctrl); "rango", de la
     ancla hasta ella (Mayús). Sin `multiple`, siempre "sola". */
  function elegir(i, centrar = true, como = "sola") {
    const f = filas[i];
    if (!f || f.titulo) return;
    const antes = [...seleccion].join(), cambia = f.id !== elegido;   // (si se quita con Ctrl, la elegida pasa a otra)
    if (!multiple || como === "sola" || ancla == null && como === "rango") { seleccion = new Set([f.id]); ancla = f.id; }
    else if (como === "suma") { if (seleccion.has(f.id) && seleccion.size > 1) seleccion.delete(f.id); else seleccion.add(f.id); ancla = f.id; }
    else {
      const a = Math.max(0, filas.findIndex((x) => x.id === ancla));
      seleccion = new Set(filas.slice(Math.min(a, i), Math.max(a, i) + 1).filter((x) => !x.titulo).map((x) => x.id));
    }
    elegido = seleccion.has(f.id) ? f.id : [...seleccion].at(-1);
    marcarElegida();
    if (centrar) aLaVista(i);
    if (cambia || antes !== [...seleccion].join()) alElegir?.();
  }
  function marcarElegida() {
    for (const [i, e] of lista.vivos) if (!filas[i].titulo) e.setAttribute("aria-selected", seleccion.has(filas[i].id));
    if (indice() >= 0) caja.setAttribute("aria-activedescendant", yo + "_" + elegido); else caja.removeAttribute("aria-activedescendant");
  }
  function aLaVista(i) {
    const hueco = caja.clientHeight - caja.firstChild.offsetHeight, arriba = i * ALTO;
    if (arriba < caja.scrollTop) caja.scrollTop = arriba;
    else if (arriba + ALTO > caja.scrollTop + hueco) caja.scrollTop = arriba + ALTO - hueco;
  }

  const renglonDe = (e) => e.target.closest(".renglon[data-i]");
  const enCasilla = (e) => e.target.closest(".celda")?.classList.contains("casilla_fila");
  caja.addEventListener("mousedown", (e) => {
    const r = renglonDe(e);
    if (!r || e.button !== 0 && seleccion.has(filas[r.dataset.i].id)) return;   // el clic derecho no deshace la selección
    if (e.shiftKey && multiple) e.preventDefault();                               // sin seleccionar texto
    elegir(+r.dataset.i, false, e.ctrlKey || e.metaKey ? "suma" : e.shiftKey ? "rango" : "sola");
  });
  caja.addEventListener("dblclick", (e) => { const r = renglonDe(e); if (r && !enCasilla(e)) alAbrir?.(filas[r.dataset.i]); });
  caja.addEventListener("contextmenu", async (e) => {
    const i = renglonDe(e) ? +renglonDe(e).dataset.i : e.target.closest(".cabeza_tabla") ? -1 : indice();
    if (i < 0 || !menu) return;
    let { clientX: x, clientY: y } = e;
    if (!renglonDe(e)) {                  // con el teclado: junto a la fila elegida
      aLaVista(i);
      const r = caja.getBoundingClientRect();
      [x, y] = [r.left + 60, r.top + caja.firstChild.offsetHeight + (i + 1) * ALTO - caja.scrollTop];
    }
    if (!seleccion.has(filas[i].id)) elegir(i);
    else { elegido = filas[i].id; marcarElegida(); }
    abrirMenu(await menu(filas[i], seleccionadas()), x, y);
  });
  caja.addEventListener("keydown", (e) => {
    if (e.target !== caja && !e.target.closest(".renglon")) return;
    if (multiple && (e.ctrlKey || e.metaKey) && !e.altKey && e.key.toLowerCase() === "a" && filas.length) {
      e.preventDefault();
      seleccion = new Set(deVerdad().map((f) => f.id));
      if (indice() < 0) elegido = deVerdad()[0].id;
      marcarElegida();
      alElegir?.();
      return;
    }
    if (e.altKey || e.ctrlKey) return;
    const i = indice(), pagina = Math.max(1, Math.floor(caja.clientHeight / ALTO) - 2);
    const a = { ArrowDown: i + 1, ArrowUp: i < 0 ? 0 : i - 1, PageDown: i + pagina, PageUp: i - pagina, Home: 0, End: filas.length - 1 }[e.key];
    if (a != null) {
      const sube = e.key === "ArrowUp" || e.key === "PageUp", meta = saltarTitulos(Math.max(0, Math.min(a, filas.length - 1)), sube ? -1 : 1);
      elegir(meta < 0 ? saltarTitulos(0) : meta, true, e.shiftKey ? "rango" : "sola");
      if (meta < 0) caja.scrollTop = 0;     // que se vea el título de encima
    }
    else if (e.key === " " && i >= 0) { if (alMarcar && celda(filas[i], "marcado") != null) alMarcar(filas[i], !celda(filas[i], "marcado")); }
    else if (e.key === "Enter" && i >= 0) alAbrir?.(filas[i]);
    else if (e.key !== " ") return;
    e.preventDefault();
  });

  function seleccionadas() { return filas.filter((f) => seleccion.has(f.id)); }

  return {
    raiz, caja, seleccionadas, repasarAncho,
    elegida: () => filas[indice()] ?? null,
    elegir: (id) => elegir(filas.findIndex((f) => f.id === id)),
    /* `nuevas`: son otras filas, así que se empieza de cero. Si no, se conservan la
       elegida y el sitio; con `seguir`, si la elegida se va, se elige la que ocupa su lugar.
       `primera(fila)`: se elige, sola, la primera que lo cumpla. */
    poner(otras, { nuevas = false, seguir = false, primera = null } = {}) {
      const i = indice();
      filas = otras;
      if (nuevas) { elegido = null; caja.scrollTop = 0; }
      else if (seguir && i >= 0 && indice() < 0 && filas.length) elegido = filas[saltarTitulos(Math.min(i, filas.length - 1))].id;
      const buscada = primera && filas.find(primera);
      if (buscada) { elegido = ancla = buscada.id; seleccion.clear(); }
      const vivas = new Set(filas.map((f) => f.id));
      seleccion = new Set([...seleccion].filter((id) => vivas.has(id) && !nuevas));
      if (indice() >= 0) seleccion.add(elegido);
      if (!vivas.has(ancla)) ancla = indice() >= 0 ? elegido : null;
      caja.setAttribute("aria-rowcount", filas.length + 1);
      if (estrecha) repasarAncho();
      lista.poner(filas.length);
      marcarElegida();
      if (indice() >= 0) aLaVista(indice());
      aviso.hidden = !!filas.length;
      if (!filas.length) aviso.replaceChildren(alVacio());
      if (orden) columnas.forEach((c, k) => {
        const o = orden(), es = c.ordena && c.clave === o.columna;
        if (es) cabezas[k].setAttribute("aria-sort", o.inverso ? "descending" : "ascending"); else cabezas[k].removeAttribute("aria-sort");
      });
      if (ordenarPor) {
        const o = orden();
        ordenarPor.firstChild.textContent = t("columna.ordenado_por", { columna: columnas.find((c) => c.clave === o.columna).titulo.toLowerCase() });
        cabezaEstrecha.setAttribute("aria-sort", o.inverso ? "descending" : "ascending");
      }
      alElegir?.();
    },
    filas: () => filas,
    repintar(f) {
      const i = filas.indexOf(f), e = lista.vivos.get(i);
      if (!e) return;
      const nuevo = pintarFila(i);
      nuevo.style.cssText = e.style.cssText;
      e.replaceWith(nuevo);
      lista.vivos.set(i, nuevo);
    },
  };
}
