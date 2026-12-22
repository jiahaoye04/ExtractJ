/* Devolver al origen y Actualizar carpeta: analizar, revisar en la tabla y aplicar.
   Las filas son de Python; aquí se pide la pestaña que se mira. */

const PESTANAS = ["todos", "marcados", "pendientes", "hechos", "sin_cambios", "problemas"], REPARTO = 0.45;

/* `arriba` son los elementos de encima de la tabla; `analizar` devuelve [método, …datos]. */
function revisionDe(seccion, columnas, arriba, analizar) {
  let pestana = "todos", turno = 0, analisis = null, cola = Promise.resolve(), hayFilas = false;
  let alActivo = false;                   // devolver al workspace activo y no al de cada copia
  let deDonde = null;                     // la pestaña que se miraba antes de saltar sola a la de lo hecho

  /* ------------------------------------------------------------------- pintar */
  const resumen = h("span", { className: "pista resumen" }), franja = h("div", { className: "franja", role: "status", hidden: true });
  const bAnalizar = boton(t("revision.analizar"), () => lanzarAnalisis()), bAplicar = h("button", { className: "boton principal grande", ayuda: t("revision_boton_ayuda." + seccion), disabled: true, onclick: aplicar }, t("revision_boton." + seccion));
  const estado = h("span", { className: "estado", role: "status" }), barra = barraProgreso(t("revision.progreso"));
  const explicacion = seccion === "devolver" && h("div", { className: "pista explicacion", role: "status" });
  const bElegir = boton(t("revision.elegir"), () => elegirOriginal());
  /* Con varios seleccionados, los que se pueden mandar juntos a una carpeta. */
  const paraCarpeta = () => {
    const sel = T.seleccionadas();
    return sel.length > 1 ? sel.filter((f) => f.admite_carpeta) : [];
  };
  function repasarElegir() {
    const f = T.elegida(), n = paraCarpeta().length;
    bElegir.disabled = !f;
    bElegir.textContent = n ? plural("revision.elegir_carpeta_para", n) : t(f?.elige === "carpeta" ? "revision.elegir_carpeta" : "revision.elegir");
    ponerAyuda(bElegir, t(n ? "revision.elegir_carpeta_para_ayuda" : "revision.elegir_ayuda"));
  }
  /* Ignorar (o dejar de ignorar) lo seleccionado. */
  const bIgnorar = h("button", { className: "boton", hidden: true, onclick: () => ignorarSeleccion() });
  const queIgnorar = () => {
    const sel = T.seleccionadas(), ign = sel.filter((f) => f.ignorable), des = sel.filter((f) => f.ignorado);
    return pestana === "problemas" || ign.length ? [ign, true] : [des, false];
  };
  function repasarIgnorar() {
    const [filas, valor] = queIgnorar();
    bIgnorar.hidden = pestana !== "problemas" && !filas.length;
    bIgnorar.disabled = !filas.length;
    bIgnorar.textContent = plural(valor ? "revision.ignorar" : "revision.dejar_de_ignorar", Math.max(1, filas.length));
    ponerAyuda(bIgnorar, t(valor ? "revision.ignorar_ayuda" : "revision.dejar_de_ignorar_ayuda"));
  }
  async function ignorar(filas, valor) {
    if (!filas.length) return;
    await cola;
    pintarResumen(await pedir("ignorar", seccion, filas.map((f) => f.id), valor));
    await refrescarTabla({ seguir: true });
  }
  const ignorarSeleccion = () => ignorar(...queIgnorar());

  const botonesPestana = PESTANAS.map((p) => [h("button", {}, t("pestana." + seccion + "_" + p), h("span", { className: "cuenta" })), p]);
  const pestanas = grupo(h("div", { className: "pestanas", "aria-label": t("revision.pestanas") }, botonesPestana.map(([b]) => b)), botonesPestana,
    () => pestana, (p) => { deDonde = null; ponerPestana(p); refrescarTabla(); }, "tab");
  function ponerPestana(p) { pestana = p; pestanas.repasar(); repasarIgnorar(); }

  /* A qué workspace se devuelve: solo si hay copias que no son del activo. */
  const alSuyo = h("button"), alOtro = h("button"), segmentos = h("div", { className: "segmentos", "aria-label": t("workspace.devolver_a") }, alSuyo, alOtro);
  grupo(segmentos, [[alSuyo, false], [alOtro, true]], () => alActivo, (v) => { if (v !== alActivo) lanzarAnalisis(v); });
  const conmutador = h("div", { className: "conmutador", hidden: true, ayuda: t("workspace.devolver_a_ayuda") }, t("workspace.devolver_a"), segmentos);
  function pintarConmutador(i) {
    alSuyo.disabled = alOtro.disabled = !!analisis;
    segmentos.repasar();
    if (analisis) return;                 // mientras se analiza no hay filas, pero sigue ahí
    conmutador.hidden = !i;
    if (!i) return;
    alSuyo.textContent = t("workspace.al_suyo", { workspace: i.suyo });
    alOtro.textContent = t("workspace.al_activo", { workspace: i.activo });
  }

  const T = tabla({
    nombre: t("revision.previa"), columnas, multiple: true,
    celda: (f, c) => (c === "estado" ? t("estado." + f.estado) : c === "origen" ? (f.original ? rutaRecortada(f.original) : f.texto_origen) : f[c]),
    clase: (f) => f.tono + (f.original ? "" : " sin_original"),
    orden: () => D.interfaz.orden[seccion],
    async alOrdenar(columna) {
      const o = D.interfaz.orden[seccion];
      await ponerInterfaz({ orden: { ...D.interfaz.orden, [seccion]: { columna, inverso: o.columna === columna && !o.inverso } } });
      refrescarTabla();
    },
    alMarcar(f, valor) {
      f.marcado = valor;
      T.repintar(f);
      enCola(async () => { pintarResumen(await pedir("marcar", seccion, f.id, valor)); if (pestana === "marcados") await refrescarTabla({ seguir: true }); });
    },
    alElegir() {
      const f = T.elegida();
      repasarElegir();
      if (explicacion) explicacion.textContent = f ? [t("explicacion." + f.estado), f.rama, f.choca].filter(Boolean).join(" ") : "";
      repasarIgnorar();
      panel.mostrar(f);
    },
    alAbrir: () => elegirOriginal(),
    async menu(f, sel) {
      const ign = sel.filter((x) => x.ignorable), des = sel.filter((x) => x.ignorado);
      return [...await opcionesRutas(f.copia, f.original), null,
        [plural("menu.ignorar", Math.max(1, ign.length)), ign.length > 0 && (() => ignorar(ign, true))],
        [plural("menu.dejar_de_ignorar", Math.max(1, des.length)), des.length > 0 && (() => ignorar(des, false))]];
    },
    alVacio: () => (hayFilas ? h("p", { className: "pista" }, t("revision.nada_en_pestana"))
      : analisis ? h("p", { className: "pista" }, t("revision.analizando"))
        : h("div", {}, h("p", {}, t("revision_sin_analizar." + seccion)), h("p", { className: "pista" }, t("revision_sin_analizar_pista." + seccion)))),
  });
  const panel = panelDiferencias(seccion, async (abierto) => { await ponerInterfaz({ diferencias_abierto: abierto }); repasarPanel(); },
    () => seccion === "devolver" && pestana === "hechos");

  function pintarResumen(r) {
    resumen.textContent = r.texto;
    franja.replaceChildren(h("span", {}, r.franja),
      ...(r.borrado && r.interruptor && !alActivo ? [boton(t("workspace.pasar_al_activo", { workspace: r.interruptor.activo }), () => lanzarAnalisis(true), "pequeno")] : []));
    franja.hidden = !r.franja;
    pintarConmutador(r.interruptor);
    botonesPestana.forEach(([b, p]) => { b.lastChild.textContent = r.cuentas[p]; b.classList.toggle("vacia", !r.cuentas[p]); });
    bAplicar.textContent = r.marcados && r.destino ? t("workspace.boton_devolver", { n: r.marcados, workspace: r.destino })
      : r.marcados ? t("revision_boton_n." + seccion, { n: r.marcados }) : t("revision_boton." + seccion);
    bAplicar.disabled = !r.se_puede || !!analisis;
    hayFilas = !!r.cuentas.todos;
    bAnalizar.classList.toggle("principal", !hayFilas);
  }

  async function refrescarTabla(como = {}) {
    const mio = ++turno, r = await pedir("ver_revision", seccion, pestana);
    if (mio !== turno) return;            // ya se ha pedido otra cosa
    if (deDonde && !r.cuentas.hechos) {   // se ha vuelto a analizar o se ha deshecho: aquí ya no hay nada
      ponerPestana(deDonde);
      deDonde = null;
      return refrescarTabla(como);
    }
    pintarResumen(r);
    T.poner(r.filas, como);
  }

  /* Tras devolver, a ver qué ha cambiado: el primero de los que se acaban de devolver. */
  async function verDevueltas(ids) {
    if (pestana !== "hechos") { deDonde = pestana; ponerPestana("hechos"); }
    const esta = new Set(ids);
    await refrescarTabla({ primera: (f) => esta.has(f.id) });
  }

  /* Las marcas se mandan por orden: cada llamada a Python va en su hilo. */
  const enCola = (f) => (cola = cola.then(f, f));
  const marcarVisibles = (valor) => enCola(async () => { await pedir("marcar_visibles", seccion, pestana, valor); await refrescarTabla(); });

  /* ------------------------------------------------------- reparto con el panel */
  const divisor = h("div", { className: "divisor", role: "separator", tabIndex: 0, "aria-orientation": "horizontal", "aria-label": t("revision.reparto") });
  const reparto = h("div", { className: "reparto" }, T.raiz, explicacion, divisor, panel.raiz);
  const fraccion = () => D.interfaz.reparto[seccion] ?? REPARTO;
  function ponerReparto(f, guardar) {
    f = Math.max(0.1, Math.min(0.9, f));
    reparto.style.setProperty("--tabla", f);
    reparto.style.setProperty("--panel", 1 - f);
    divisor.setAttribute("aria-valuenow", Math.round(f * 100));
    D.interfaz.reparto = { ...D.interfaz.reparto, [seccion]: f };
    if (guardar) ponerInterfaz({ reparto: D.interfaz.reparto });
  }
  const mover = (e) => {
    const a = T.raiz.getBoundingClientRect(), b = panel.raiz.getBoundingClientRect();
    ponerReparto((e.clientY - a.top) / (b.bottom - a.top));
  };
  divisor.addEventListener("pointerdown", (e) => { divisor.setPointerCapture(e.pointerId); divisor.addEventListener("pointermove", mover); });
  divisor.addEventListener("lostpointercapture", () => { divisor.removeEventListener("pointermove", mover); ponerReparto(fraccion(), true); });
  divisor.addEventListener("dblclick", () => ponerReparto(REPARTO, true));
  divisor.addEventListener("keydown", (e) => {
    const paso = { ArrowUp: -0.05, ArrowDown: 0.05 }[e.key];
    if (paso && !e.altKey) { e.preventDefault(); ponerReparto(fraccion() + paso, true); }
  });
  function repasarPanel() {
    divisor.hidden = !D.interfaz.diferencias_abierto;
    panel.repasar();
  }
  ponerReparto(fraccion());

  /* ----------------------------------------------------------------- acciones */
  /* Sin decir nada, cada copia contra su workspace: el activo se pide cada vez. */
  async function lanzarAnalisis(contraActivo = false) {
    if (analisis || ocupado) return;
    alActivo = contraActivo;
    const [metodo, ...datos] = analizar(contraActivo);
    bAnalizar.disabled = bAplicar.disabled = true;
    const mio = analisis = lanzar(metodo, datos, (p) => {
      if (p.empieza) { barra.poner(0, 0); refrescarTabla({ nuevas: true }); }
      if (p.texto) estado.textContent = p.texto;
    });
    await mio.fin;
    if (analisis === mio) analisis = null;
    bAnalizar.disabled = false;
    barra.poner(null);
    estado.textContent = "";
    await refrescarTabla();
  }

  async function elegirOriginal() {
    const f = T.elegida();
    if (!f || ocupado) return;
    const foco = document.activeElement;
    let puesto = false;
    bloquear(true, VISTAS[seccion].raiz);          // que no se devuelva a medio comparar
    try {
      puesto = await (paraCarpeta().length
        ? lanzar("elegir_carpeta_para", [T.seleccionadas().map((x) => x.id)], (p) => { if (p.hecho) refrescarTabla(); })
        : lanzar("elegir_original", [seccion, f.id])).fin;
    } finally { bloquear(false, VISTAS[seccion].raiz); }
    foco?.focus();
    if (puesto) refrescarTabla();
  }

  async function aplicar() {
    if (analisis || ocupado) return;
    await cola;
    const foco = document.activeElement;
    bloquear(true, VISTAS[seccion].raiz);
    let r = null, devueltas = [];
    try {
      r = await lanzar("aplicar", [seccion], (p) => {
        if (p.texto) estado.textContent = p.texto;
        if (p.n != null) barra.poner(p.n, p.total);
        if (p.hecho) {
          barra.poner(null);
          estado.textContent = "";
          devueltas = p.devueltas ?? [];
          if (devueltas.length) verDevueltas(devueltas); else refrescarTabla();
        }
      }).fin;
    } finally { bloquear(false, VISTAS[seccion].raiz); }
    if (devueltas.length) T.caja.focus(); else foco?.focus();       // para recorrerlas con las flechas
    barra.poner(null);
    estado.textContent = "";
    ponerGrupos(r?.grupos);
    if (devueltas.length) verDevueltas(devueltas); else refrescarTabla();
    if (r) revisarConstante();            // está al día, o se ha quedado vieja con lo devuelto
  }

  const V = VISTAS[seccion] = {
    analizar: lanzarAnalisis, refrescar: refrescarTabla, hayFilas: () => hayFilas,
    crear() {
      pestanas.repasar();
      repasarPanel();
      return [h("div", { className: "cuerpo revision" }, arriba(),
        h("div", { className: "cabecera" }, h("h2", {}, t("revision.previa")), resumen, bAnalizar), franja, conmutador, pestanas, reparto),
      h("footer", { className: "pie" }, barra, h("div", { className: "linea" },
        boton(t("revision.marcar"), () => marcarVisibles(true), "", t("revision.marcar_ayuda")),
        boton(t("revision.ninguno"), () => marcarVisibles(false), "", t("revision.ninguno_ayuda")), bElegir, bIgnorar, estado, bAplicar))];
    },
    /* Un análisis a medias se deja al salir; la tabla se queda como está. */
    salir() {
      analisis?.soltar();
      panel.parar();
      if (alActivo) { alActivo = false; pedir("salir_de_devolver"); }
    },
    /* Lo analizado contra el workspace anterior ya no vale: se deja y se repite. Devuelve
       lo que hay que hacer después de cambiar. */
    cambiaWorkspace() {
      const repetir = !!analisis || (hayFilas && (seccion === "actualizar" || alActivo));
      analisis?.soltar();
      alActivo = false;
      return async () => { await V.entrar(); if (repetir) lanzarAnalisis(); };
    },
    tecla(e) {
      const paso = { ArrowDown: 1, ArrowUp: -1 }[e.key];
      if (paso && e.altKey) { e.preventDefault(); panel.irABloque(paso); }
    },
  };
  return V;
}

const columna = (clave, ancho, mas) => ({ clave, ancho, titulo: t("columna." + clave), ordena: clave !== "marcado", ...mas });
const CASILLA = columna("marcado", 42, { clase: "casilla_fila" }), ESTADO = { clase: "celda_estado" };

/* Las carpetas de Devolver y Actualizar: una lista guardada en la que cada carpeta
   tiene su casilla. Las desmarcadas se quedan apuntadas, pero no se analizan ni se
   tocan. `botones` son los de añadir, que llaman a `sumar(cual, ruta)`. */
function listaCarpetas(seccion, vacio, V) {
  const lista = h("div", { className: "carpetas" });
  let hayFilas = () => false;
  async function pintar({ carpetas, error }) {
    lista.replaceChildren(...(carpetas.length ? carpetas.map((c) => {
      const usar = h("input", {
        type: "checkbox", checked: c.activa, "aria-label": t("carpetas.usar", { ruta: c.ruta }), ayuda: t("carpetas.usar_ayuda"),
        onchange: async () => {
          pintar(await pedir("activar_carpeta", seccion, c.ruta, usar.checked));
          if (usar.checked && hayFilas()) V.analizar(); else V.refrescar();
        },
      });
      return h("div", { className: "raiz" + (c.activa ? "" : " apagada") }, usar,
        h("span", { className: "ruta" }, c.ruta), h("span", { className: "pista nota" + (c.mal ? " error" : "") }, c.nota),
        botonIcono("quitar", t("comun.quitar"), async () => { pintar(await pedir("quitar_carpeta", seccion, c.ruta)); V.refrescar(); }, "fino"));
    }) : [h("div", { className: "raiz pista" }, vacio)]));
    lista.ultima = carpetas.at(-1)?.ruta;
    if (error) avisar(t("comun.no_se_puede"), error);
  }
  const sumar = async (cual, ruta) => pintar(await pedir("sumar_carpeta", seccion, cual, ruta));
  const anadir = h("button", { className: "boton", onclick: async () => { const elegida = await pedir("elegir_carpeta", lista.ultima ?? F.destino); if (elegida) sumar("ruta", elegida); } }, icono("anadir"), t("carpetas.anadir"));
  return { lista, pintar, sumar, anadir, siHayFilas: (f) => { hayFilas = f; } };
}

/* ------------------------------------------------------------------ Devolver */
{
  const retencion = h("span");
  const C = listaCarpetas("devolver", t("devolver.vacio"), { analizar: () => V.analizar(), refrescar: () => V.refrescar() });
  const V = revisionDe("devolver",
    [CASILLA, columna("fichero", 220), columna("carpeta", 130), columna("estado", 204, ESTADO), columna("origen", 240)],
    () => [
      h("div", { className: "cabecera" }, h("h2", {}, t("devolver.carpetas")),
        boton(t("devolver.ultima"), () => C.sumar("ultima"), "fino", t("devolver.ultima_ayuda")),
        boton(t("devolver.constante"), () => C.sumar("constante"), "fino", t("devolver.constante_ayuda")), C.anadir),
      tarjeta(C.lista, h("div", { className: "raiz pista" }, retencion, enlace(t("devolver.retencion_cambiar"), () => irA("ajustes", { en: "devoluciones" }, true)))),
    ],
    (alActivo) => ["analizar_devolver", alActivo]);
  C.siHayFilas(() => V.hayFilas());
  alRefrescar(() => { retencion.textContent = t("devolver.retencion", { dias: plural("dias", A.devoluciones_dias), n: A.devoluciones_max }); });
  V.entrar = async ({ carpetas = [] } = {}) => {
    C.pintar(await pedir("entrar_carpetas", "devolver", carpetas));
    if (carpetas.length) V.analizar(); else V.refrescar();
  };
}

/* ---------------------------------------------------------------- Actualizar */
{
  const raices = h("span"), irABusqueda = enlace("", () => irA("ajustes", { en: "busqueda" }, true));
  const C = listaCarpetas("actualizar", t("actualizar.vacio"), { analizar: () => V.analizar(), refrescar: () => V.refrescar() });
  const pintar = C.pintar;
  C.pintar = (r) => {
    pintar(r);
    const hay = r.raices.length > 0;
    raices.replaceChildren(...(hay ? [t("actualizar.raices") + " ", ...r.raices.flatMap(({ ruta, existe }, i) => [i ? ", " : "", h("span", { className: existe ? "ruta" : "ruta error" }, existe ? ruta : t("actualizar.raiz_no_existe", { ruta }))])] : [t("actualizar.raices_vacio")]));
    irABusqueda.textContent = t(hay ? "actualizar.raices_cambiar" : "actualizar.raices_anadir");
  };
  const V = revisionDe("actualizar",
    [CASILLA, columna("fichero", 220), columna("carpeta", 130), columna("estado", 140, ESTADO), columna("via", 130), columna("origen", 240)],
    () => [
      h("div", { className: "cabecera" }, h("h2", {}, t("actualizar.carpetas")),
        boton(t("devolver.constante"), () => C.sumar("constante"), "fino", t("actualizar.constante_ayuda")), C.anadir),
      tarjeta(C.lista,
        h("div", { className: "raiz pista", ayuda: t("actualizar.raices_ayuda") }, h("span", { className: "recortada" }, raices), irABusqueda)),
    ],
    () => ["analizar_actualizar"]);
  C.siHayFilas(() => V.hayFilas());
  V.entrar = async ({ carpetas = [] } = {}) => {
    C.pintar(await pedir("entrar_carpetas", "actualizar", carpetas));
    if (carpetas.length) V.analizar(); else V.refrescar();
  };
}
