/* Panel de diferencias: dos ficheros en un solo texto («en línea»: lo borrado y, debajo, lo
   añadido) o lado a lado, con las líneas alineadas. Con `compacto()`, lo que no ha cambiado
   se pliega en una línea que se despliega al pulsarla. */

const MODOS_DIFERENCIAS = ["actual", "tuyo", "original"], VISTAS_DIFERENCIAS = ["linea", "lados"], ALTO_LINEA = 20, TABULADOR = 4;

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
  ponerAyuda(ignorar, t("dif.ignorar_ayuda"));
  const enLinea = () => D.interfaz.diferencias_vista === "linea";
  const botonesVista = VISTAS_DIFERENCIAS.map((v) => [h("button", { ayuda: t("dif_vista_ayuda." + v) }, t("dif_vista." + v)), v]);
  const vista = grupo(h("div", { className: "segmentos juntos", "aria-label": t("dif.como_se_ve") }, botonesVista.map(([b]) => b)), botonesVista,
    () => D.interfaz.diferencias_vista, async (v) => { if (v === D.interfaz.diferencias_vista) return; D.interfaz.diferencias_vista = v; otros.forEach((p) => p.repasarVista()); await ponerInterfaz({ diferencias_vista: v }); });
  const ruta = h("span", { className: "pista ruta_dif" }), herramientas = h("div", { className: "herramientas" }, resumen, vista, ignorar, anterior, siguiente);

  /* Con qué se compara: si han cambiado la copia y el original, cada lado por separado; si va
     más de una copia al mismo original, las otras ([[modo, texto, ayuda]]). */
  let conBase = false;
  const modos = grupo(h("div", { className: "segmentos", "aria-label": t("dif.que_comparar"), hidden: true }), [],
    () => modo, (m) => { if (!m.startsWith("copia") && m !== "actual" && !conBase) return; modo = m; modos.repasar(); preparar(); });
  function ponerModos({ modos: deConflicto, copias = [] }) {
    conBase = !!deConflicto?.base;
    const suyos = deConflicto ? MODOS_DIFERENCIAS : copias.length ? ["actual"] : [];
    const botones = [...suyos.map((m) => {
      const vale = m === "actual" || conBase;
      return [h("button", { "aria-disabled": !vale, ayuda: t(vale ? "dif_modo_ayuda." + m : "dif.sin_base") }, t(m === "actual" && copias.length ? "dif_copia.original" : "dif_modo." + m)), m];
    }), ...copias.map(([m, texto, ayuda]) => [h("button", { ayuda }, texto), m])];
    modos.hidden = !botones.length;
    if (botones.map(([b, m]) => m + b.textContent + b.ariaDisabled).join() === modos.puestos) return modos.repasar();
    const foco = modos.contains(document.activeElement);       // se acaba de pulsar uno: que no lo pierda
    modos.puestos = botones.map(([b, m]) => m + b.textContent + b.ariaDisabled).join();
    modos.cambiar(botones);
    if (foco) modos.querySelector("[aria-checked=true]")?.focus();
  }

  const titulos = h("div", { className: "titulos_dif pista" }), barra = h("div", { className: "barra_x", tabIndex: -1 }, h("div"));
  const caja = h("div", { className: "lineas", tabIndex: 0, role: "group", "aria-label": t("dif.titulo") });
  const lista = listaVirtual(caja, ALTO_LINEA, pintarRenglon);
  const zona = h("div", { className: "comparacion", hidden: true }, titulos, caja, barra);
  const mensaje = h("div", { className: "sin_filas" });
  const contenido = h("div", { className: "contenido_dif" }, modos, zona, mensaje);
  const raiz = h("section", { className: "diferencias", "aria-label": t("dif.titulo") }, h("div", { className: "cabecera" }, plegar, ruta, herramientas), contenido);

  const resumir = (texto) => { resumen.textContent = texto; ponerAyuda(resumen, texto); };

  /* Lo que se ve, línea a línea: {i, lado} es un renglón entero o, en línea, uno de sus dos
     lados (0, el de antes; 1, el de después); {pliegue: [desde, hasta]}, lo recogido.
     `inicios` es dónde empieza cada bloque de cambios. */
  let ver = [], inicios = [];
  const tipoDe = (i) => R.renglones[i][4] ?? "igual";
  function componer() {
    ver = [];
    inicios = [];
    const bloques = new Set(R.bloques), total = R.renglones.length;
    let i = 0;
    for (const p of [...R.pliegues, [total, total]]) {
      while (i < p[0]) {
        if (bloques.has(i)) inicios.push(ver.length);
        if (!enLinea() || tipoDe(i) === "igual") { ver.push({ i: i++ }); continue; }
        let fin = i;
        while (fin < total && tipoDe(fin) !== "igual") fin++;
        for (const lado of [0, 1]) for (let k = i; k < fin; k++) if (numeros(k)[lado] != null) ver.push({ i: k, lado });
        i = fin;
      }
      if (p[1] > p[0]) ver.push({ pliegue: p });
      i = p[1];
    }
  }
  /* [antes, después]. En Actualizar entra lo de la izquierda: antes es la derecha. */
  const deLado = ([izq, der]) => (R.entra_izquierda ? [der, izq] : [izq, der]);
  const numeros = (i) => deLado(R.renglones[i]);
  function desplegar(pliegue) {
    R.pliegues = R.pliegues.filter((p) => p !== pliegue);
    componer();
    lista.poner(ver.length);              // lo de encima no se mueve: se abre donde estaba
    ajustarBarra();
    caja.focus({ preventScroll: true });
  }

  /* El texto de una línea, con lo que cambia resaltado. */
  function conTrozos(texto, trozos) {
    const linea = h("span");
    let previo = 0;
    for (const [a, b] of trozos) { linea.append(texto.slice(previo, a), h("mark", {}, texto.slice(a, b))); previo = b; }
    linea.append((texto ?? "").slice(previo));
    return linea;
  }
  function pintarRenglon(v) {
    const { i, lado: cual, pliegue } = ver[v];
    if (pliegue) return h("button", { className: "pliegue", ayuda: t("dif.pliegue_ayuda"), onclick: () => desplegar(pliegue) }, t("dif.pliegue", { n: pliegue[1] - pliegue[0] }));
    const [nIzq, nDer, izq, der = izq, tipo = "igual", trozosIzq = [], trozosDer = []] = R.renglones[i];
    if (enLinea()) {
      const es = cual ?? 1, clase = cual == null ? "igual" : ["borrada", "anadida"][cual], n = numeros(i);
      return h("div", { className: "renglon_dif unico", "data-i": i },
        [0, 1].map((k) => h("span", { className: "numero " + clase }, cual == null || cual === k ? n[k] : "")),
        h("span", { className: "signo " + clase, "aria-hidden": "true" }, cual == null ? "" : "−+"[cual]),
        h("span", { className: "linea " + clase }, conTrozos(deLado([izq, der])[es], deLado([trozosIzq, trozosDer])[es])));
    }
    const clase = R.entra_izquierda ? { borrada: "anadida", anadida: "borrada" }[tipo] ?? tipo : tipo;
    const lado = (n, texto, trozos, cual) => {
      const color = n == null ? "hueco" : clase;
      return [h("span", { className: "numero " + color }, n ?? ""), h("span", { className: `linea ${cual} ${color}` }, conTrozos(texto, trozos))];
    };
    return h("div", { className: "renglon_dif", "data-i": i }, lado(nIzq, izq, trozosIzq, "izq"), lado(nDer, der, trozosDer, "der"));
  }

  function pintar() {
    largo = 1;
    for (const r of R.renglones) largo = Math.max(largo, columnasDe(r[2]), columnasDe(r[3]));
    caja.style.setProperty("--cifras", String(R.renglones.length).length + "ch");
    zona.hidden = false;
    mensaje.hidden = true;
    caja.scrollTop = 0;
    ordenarLineas();
    barra.scrollLeft = 0;
    bloque = -1;
    irABloque(1);
  }

  function ordenarLineas() {
    zona.classList.toggle("en_linea", enLinea());
    titulos.replaceChildren(...(enLinea() ? deLado(R.titulos).map((x, k) => h("span", {}, h("b", { className: ["borrada", "anadida"][k], "aria-hidden": "true" }, "−+"[k]), x)) : R.titulos.map((x) => h("span", {}, x))));
    componer();
    lista.poner(ver.length);
    ajustarBarra();
  }
  /* De una vista a otra, por donde se iba leyendo. */
  function cambiarVista() {
    vista.repasar();
    if (!R) return;
    const de = (x) => x?.i ?? x?.pliegue[0] ?? 0, arriba = caja.scrollTop / ALTO_LINEA, i = de(ver[Math.floor(arriba)]);
    ordenarLineas();
    caja.scrollTop = (Math.max(0, ver.findIndex((x) => de(x) >= i)) + arriba % 1) * ALTO_LINEA;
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

  /* Se copia solo el texto, sin números ni signos. Lado a lado, el del lado en que se
     selecciona. */
  caja.addEventListener("mousedown", (e) => { caja.dataset.lado = e.target.closest(".linea")?.classList.contains("der") ? "der" : "izq"; });
  caja.addEventListener("copy", (e) => {
    const s = getSelection();
    if (s.isCollapsed) return;
    const r = s.getRangeAt(0), lineas = [];
    for (const renglon of lista.suelo.children) {
      const texto = renglon.querySelector(enLinea() ? ".linea" : ".linea." + caja.dataset.lado);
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
    resumir("");
    repasarBotones();
  }
  const repasarBotones = () => { anterior.disabled = siguiente.disabled = !R?.bloques.length; };

  /* Al cambio siguiente (1) o anterior (-1), dejando dos líneas de contexto. */
  function irABloque(paso) {
    repasarBotones();
    if (!R?.bloques.length || !D.interfaz.diferencias_abierto) return;
    bloque = Math.max(0, Math.min(bloque + paso, R.bloques.length - 1));
    caja.scrollTop = Math.max(0, inicios[bloque] - 2) * ALTO_LINEA;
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
    const lento = setTimeout(() => { resumir(t("dif.comparando")); }, 150);
    const mia = tarea = lanzar("diferencias", [seccion, fila.id, modo, forzar === true, clave, compacto()]), r = await mia.fin;
    clearTimeout(lento);
    if (tarea !== mia) return;            // ya se ha elegido otra cosa
    tarea = null;
    if (r?.igual) { resumir(R?.resumen ?? ""); return; }
    clave = r?.clave ?? "";
    modo = r?.modo ?? modo;
    ponerModos(r ?? {});
    if (!r?.renglones) return decir(r?.mensaje ?? "", r?.forzar);
    R = r;
    pintar();
    resumir(r.resumen);
  }

  const panel = {
    raiz, irABloque, parar: anular,
    mostrar(otra) {
      if (otra?.id !== fila?.id) modo = "actual";
      fila = otra;
      const donde = fila && (fila.original || fila.se_crea || "");
      ruta.replaceChildren(...(donde ? [rutaPorElFinal(donde), fila.via && h("span", { className: "fijo" }, t("revision.encontrado_por", { via: fila.via }))].filter(Boolean) : []));
      ponerAyuda(ruta, donde);
      preparar();
    },
    repasar() {
      const abierto = D.interfaz.diferencias_abierto;
      raiz.classList.toggle("plegado", !abierto);
      contenido.hidden = herramientas.hidden = ruta.hidden = !abierto;
      plegar.setAttribute("aria-expanded", abierto);
      ponerAyuda(plegar, t(abierto ? "dif.plegar" : "dif.desplegar"));
      panel.repasarIgnorar();
      preparar();
    },
    repasarVista: cambiarVista,
    repasarIgnorar() { ignorar.querySelector("input").checked = D.interfaz.ignorar_espacios; },
  };
  const otros = panelDiferencias.todos ??= [];      // la vista e «Ignorar espacios» son los mismos en las dos secciones
  otros.push(panel);
  decir(t("dif.ninguno"));
  return panel;
}
