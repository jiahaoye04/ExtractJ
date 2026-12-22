/* Panel de diferencias: dos ficheros lado a lado, con las líneas alineadas. Con
   `compacto()`, lo que no ha cambiado se pliega en una línea que se despliega al pulsarla. */

const MODOS_DIFERENCIAS = ["actual", "tuyo", "original"], ALTO_LINEA = 20, TABULADOR = 4;

async function ponerInterfaz(cambios) {
  Object.assign(D.interfaz, cambios);
  D.interfaz = await pedir("guardar_interfaz", cambios);
}

/* Cuántas columnas ocupa un texto: un tabulador salta a la siguiente parada y un
   carácter chino o un emoji ocupan dos. */
function columnasDe(texto) {
  if (!texto) return 0;
  if (/^[\x20-\x7e]*$/.test(texto)) return texto.length;
  let n = 0;
  for (const c of texto) n += c === "\t" ? TABULADOR - n % TABULADOR : c.codePointAt(0) > 0x10ff ? 2 : 1;
  return n;
}

function panelDiferencias(seccion, alPlegar, compacto = () => false) {
  let fila = null, modo = "actual", clave = "", tarea = null, espera = 0, R = null, bloque = -1, largo = 1;

  /* ------------------------------------------------------------- lo que se ve */
  const plegar = h("button", { className: "boton fino plegar", onclick: () => alPlegar(!D.interfaz.diferencias_abierto) }, h("span", { className: "icono", "aria-hidden": "true" }), t("dif.titulo"));
  const resumen = h("span", { className: "pista resumen", role: "status" });
  const anterior = botonIcono("arriba", t("dif.anterior"), () => irABloque(-1), "fino"), siguiente = botonIcono("abajo", t("dif.siguiente"), () => irABloque(1), "fino");
  const ignorar = casilla(t("dif.ignorar"), D.interfaz.ignorar_espacios, async (v) => { await ponerInterfaz({ ignorar_espacios: v }); otros.forEach((p) => p.repasarIgnorar()); preparar(); });
  const herramientas = h("div", { className: "control" }, ignorar, anterior, siguiente);

  const botonesModo = MODOS_DIFERENCIAS.map((m) => [h("button", {}, t("dif_modo." + m)), m]);
  const modos = grupo(h("div", { className: "segmentos", "aria-label": t("dif.que_comparar"), hidden: true }, botonesModo.map(([b]) => b)), botonesModo,
    () => modo, (m) => { if (m === "actual" || R?.modos?.base) { modo = m; modos.repasar(); preparar(); } });

  const titulos = [h("span"), h("span")], barra = h("div", { className: "barra_x", tabIndex: -1 }, h("div"));
  const caja = h("div", { className: "lineas", tabIndex: 0, role: "group", "aria-label": t("dif.titulo") });
  const lista = listaVirtual(caja, ALTO_LINEA, pintarRenglon);
  const zona = h("div", { className: "comparacion", hidden: true }, h("div", { className: "titulos_dif pista" }, titulos), caja, barra);
  const mensaje = h("div", { className: "sin_filas" });
  const contenido = h("div", { className: "contenido_dif" }, modos, zona, mensaje);
  const raiz = h("section", { className: "diferencias", "aria-label": t("dif.titulo") }, h("div", { className: "cabecera" }, plegar, resumen, herramientas), contenido);

  /* Lo que se ve: la posición de cada renglón o, donde se ha plegado, [desde, hasta]. */
  let ver = [];
  function componer() {
    ver = [];
    let i = 0;
    for (const p of R.pliegues) {
      while (i < p[0]) ver.push(i++);
      ver.push(p);
      i = p[1];
    }
    while (i < R.renglones.length) ver.push(i++);
  }
  function desplegar(pliegue) {
    R.pliegues = R.pliegues.filter((p) => p !== pliegue);
    componer();
    lista.poner(ver.length);              // lo de encima no se mueve: se abre donde estaba
    ajustarBarra();
    caja.focus({ preventScroll: true });
  }

  function pintarRenglon(v) {
    const i = ver[v];
    if (Array.isArray(i)) return h("button", { className: "pliegue", ayuda: t("dif.pliegue_ayuda"), onclick: () => desplegar(i) }, t("dif.pliegue", { n: i[1] - i[0] }));
    const [nIzq, nDer, izq, der = izq, tipo = "igual", trozosIzq = [], trozosDer = []] = R.renglones[i];
    const clase = R.entra_izquierda ? { borrada: "anadida", anadida: "borrada" }[tipo] ?? tipo : tipo;
    const lado = (n, texto, trozos, cual) => {
      const color = n == null ? "hueco" : clase, linea = h("span");
      let previo = 0;
      for (const [a, b] of trozos) { linea.append(texto.slice(previo, a), h("mark", {}, texto.slice(a, b))); previo = b; }
      linea.append((texto ?? "").slice(previo));
      return [h("span", { className: "numero " + color }, n ?? ""), h("span", { className: `linea ${cual} ${color}` }, linea)];
    };
    return h("div", { className: "renglon_dif", "data-i": i }, lado(nIzq, izq, trozosIzq, "izq"), lado(nDer, der, trozosDer, "der"));
  }

  function pintar() {
    largo = 1;
    for (const r of R.renglones) largo = Math.max(largo, columnasDe(r[2]), columnasDe(r[3]));
    caja.style.setProperty("--cifras", String(R.renglones.length).length + "ch");
    titulos.forEach((e, i) => { e.textContent = R.titulos[i]; });
    zona.hidden = false;
    mensaje.hidden = true;
    caja.scrollTop = 0;
    componer();
    lista.poner(ver.length);
    ajustarBarra();
    barra.scrollLeft = 0;
    bloque = -1;
    irABloque(1);
  }

  /* Las dos mitades se mueven a la vez, con una sola barra. */
  function ajustarBarra() {
    const linea = caja.querySelector(".linea");
    if (!linea) { barra.hidden = true; return; }
    const ancho = anchoLetra() * largo + 16, sobra = Math.max(0, ancho - linea.clientWidth);
    barra.firstChild.style.width = `calc(100% + ${sobra}px)`;
    barra.hidden = !sobra;
  }
  const anchoLetra = () => {
    const regla = h("span", { className: "linea", style: { position: "absolute" } }, "0".repeat(100));
    caja.append(regla);
    const ancho = regla.getBoundingClientRect().width / 100;
    regla.remove();
    return ancho;
  };
  barra.addEventListener("scroll", () => caja.style.setProperty("--x", -barra.scrollLeft + "px"));
  new ResizeObserver(ajustarBarra).observe(caja);
  caja.addEventListener("wheel", (e) => {
    const x = e.shiftKey ? e.deltaY || e.deltaX : e.deltaX;
    if (x) { barra.scrollLeft += x; if (e.shiftKey) e.preventDefault(); }
  }, { passive: false });
  caja.addEventListener("keydown", (e) => {
    const x = { ArrowLeft: -40, ArrowRight: 40 }[e.key];
    if (x && !e.altKey && !e.ctrlKey && !e.shiftKey) { barra.scrollLeft += x; e.preventDefault(); }
  });

  /* Se selecciona en un lado o en el otro, y se copia solo el texto de ese lado. */
  caja.addEventListener("mousedown", (e) => { caja.dataset.lado = e.target.closest(".linea")?.classList.contains("der") ? "der" : "izq"; });
  caja.addEventListener("copy", (e) => {
    const s = getSelection();
    if (s.isCollapsed) return;
    const r = s.getRangeAt(0), lineas = [];
    for (const renglon of lista.suelo.children) {
      const texto = renglon.querySelector(".linea." + caja.dataset.lado);
      if (!texto) { if (r.intersectsNode(renglon)) lineas.push(renglon.textContent); continue; }   // que se note que falta algo
      if (!r.intersectsNode(texto) || texto.classList.contains("hueco")) continue;
      const parte = document.createRange();
      parte.selectNodeContents(texto);
      if (parte.comparePoint(r.startContainer, r.startOffset) === 0) parte.setStart(r.startContainer, r.startOffset);
      if (parte.comparePoint(r.endContainer, r.endOffset) === 0) parte.setEnd(r.endContainer, r.endOffset);
      lineas.push(parte.toString());
    }
    e.clipboardData.setData("text/plain", lineas.join("\r\n"));
    e.preventDefault();
  });

  function decir(texto, forzar = false) {
    lista.poner(0);
    R = null;
    zona.hidden = true;
    mensaje.hidden = false;
    mensaje.replaceChildren(h("p", { className: "mensaje" }, texto), ...(forzar ? [boton(t("dif.forzar"), () => comparar(true))] : []));
    resumen.textContent = "";
    repasarBotones();
  }
  const repasarBotones = () => { anterior.disabled = siguiente.disabled = !R?.bloques.length; };

  /* Al cambio siguiente (1) o anterior (-1), dejando dos líneas de contexto. */
  function irABloque(paso) {
    repasarBotones();
    if (!R?.bloques.length || !D.interfaz.diferencias_abierto) return;
    bloque = Math.max(0, Math.min(bloque + paso, R.bloques.length - 1));
    caja.scrollTop = Math.max(0, ver.indexOf(R.bloques[bloque]) - 2) * ALTO_LINEA;
  }

  /* ----------------------------------------------------------------- comparar */
  function anular() {
    clearTimeout(espera);
    tarea?.soltar();
    tarea = null;
  }

  /* Recorrer la tabla con las flechas no lanza una comparación por fila. */
  function preparar() {
    anular();
    if (!D.interfaz.diferencias_abierto) { clave = ""; return; }
    if (!fila) { clave = ""; modos.hidden = true; return decir(t("dif.ninguno")); }
    espera = setTimeout(comparar, 120);
  }

  async function comparar(forzar = false) {
    anular();
    const lento = setTimeout(() => { resumen.textContent = t("dif.comparando"); }, 150);
    const mia = tarea = lanzar("diferencias", [seccion, fila.id, modo, forzar === true, clave, compacto()]), r = await mia.fin;
    clearTimeout(lento);
    if (tarea !== mia) return;            // ya se ha elegido otra cosa
    tarea = null;
    if (r?.igual) { resumen.textContent = R?.resumen ?? ""; return; }
    clave = r?.clave ?? "";
    if (!r?.renglones) {
      modos.hidden = !r?.modos;
      return decir(r?.mensaje ?? "", r?.forzar);
    }
    R = r;
    modo = r.modo;
    modos.hidden = !r.modos;
    modos.repasar();
    botonesModo.forEach(([b, m]) => {
      const vale = m === "actual" || !!r.modos?.base;
      b.setAttribute("aria-disabled", !vale);
      ponerAyuda(b, t(vale ? "dif_modo_ayuda." + m : "dif.sin_base"));
    });
    pintar();
    resumen.textContent = r.resumen;
  }

  const panel = {
    raiz, irABloque, parar: anular,
    mostrar(otra) {
      if (otra?.id !== fila?.id) modo = "actual";
      fila = otra;
      preparar();
    },
    repasar() {
      const abierto = D.interfaz.diferencias_abierto;
      raiz.classList.toggle("plegado", !abierto);
      contenido.hidden = herramientas.hidden = resumen.hidden = !abierto;
      plegar.setAttribute("aria-expanded", abierto);
      ponerAyuda(plegar, t(abierto ? "dif.plegar" : "dif.desplegar"));
      panel.repasarIgnorar();
      preparar();
    },
    repasarIgnorar() { ignorar.querySelector("input").checked = D.interfaz.ignorar_espacios; },
  };
  const otros = panelDiferencias.todos ??= [];      // «Ignorar espacios» es el mismo en las dos secciones
  otros.push(panel);
  decir(t("dif.ninguno"));
  return panel;
}
