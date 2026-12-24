/* Devolver al origen y Actualizar carpeta: analizar, revisar en la tabla y aplicar.
   Las filas son de Python; aquí se pide la pestaña que se mira. */

const PESTANAS = ["todos", "marcados", "pendientes", "hechos", "sin_cambios", "problemas"];
/* Lo que ocupa la lista de serie, al lado de las diferencias (del ancho) o encima (del alto).
   Se ponen encima si no hay este ancho para las dos. */
const REPARTO = { reparto_ancho: 0.4, reparto: 0.45 }, ANCHO_DOS_COLUMNAS = 780;
/* Desde qué ancho la lista enseña sus columnas en vez de dos renglones por fichero. Encima de
   las diferencias, antes: el sitio que falta ahí es de alto. */
const ANCHO_COLUMNAS = { reparto_ancho: 760, reparto: 560 };

/* `arriba` es la línea de carpetas; `analizar` devuelve [método, …datos]. */
function revisionDe(seccion, columnas, arriba, analizar) {
  let pestana = "todos", turno = 0, analisis = null, cola = Promise.resolve(), hayFilas = false;
  let alActivo = false;                   // devolver al workspace activo y no al de cada copia
  let deDonde = null;                     // la pestaña que se miraba antes de saltar sola a la de lo hecho

  /* ------------------------------------------------------------------- pintar */
  const resumen = h("span", { className: "pista resumen", role: "status" }), franja = h("div", { className: "franja", role: "status", hidden: true });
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
  /* Las copias que se descartaron al devolver otra vuelven a contar. */
  async function tenerEnCuenta(filas) {
    await cola;
    const r = await pedir("tener_en_cuenta", filas.map((f) => f.id));
    await refrescarTabla({ seguir: true });
    if (r.error) avisar(t("comun.no_se_puede"), r.error);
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

  /* Las copias que van al mismo original, juntas bajo un título que dice si falta elegir. Si
     solo se ve una (en «Marcados»), va como las demás. */
  function conTitulos(filas) {
    const veces = {}, titulos = {};
    for (const f of filas) if (f.grupo) veces[f.grupo.id] = (veces[f.grupo.id] ?? 0) + 1;
    return filas.flatMap((f) => {
      if (!(veces[f.grupo?.id] > 1)) return [f];
      f.enGrupo = true;
      if (titulos[f.grupo.id]) { titulos[f.grupo.id].suyas.push(f); return [f]; }
      return [titulos[f.grupo.id] = { id: "titulo" + f.grupo.id, titulo: f.grupo.titulo, suyas: [f] }, f];
    });
  }
  const tituloGrupo = (g, enDos) => {
    const [f] = g.suyas, elegida = g.suyas.find((x) => x.marcado);
    const linea = [h("span", { className: "nombre" }, g.titulo), h("span", { className: elegida ? "pista" : "elige" }, elegida ? t("grupo.elegida", { copia: elegida.grupo.copia }) : t("grupo.elige"))];
    return enDos ? [h("div", { className: "arriba" }, linea), h("div", { className: "abajo pista" }, dondeVa(f))] : linea;
  };

  const carpetaDe = (ruta) => ruta.slice(0, Math.max(0, ruta.search(/[\\/][^\\/]*$/)));
  const dondeVa = (f) => (f.original ? rutaPorElFinal(carpetaDe(f.original))
    : f.se_crea ? [h("span", { className: "fijo" }, t("origen.se_crea")), rutaPorElFinal(carpetaDe(f.se_crea))] : h("span", {}, f.texto_origen));

  /* Una fila en dos renglones: nombre y estado; debajo, la carpeta del original y, si hay
     copias de más de una, la suya. Lo demás, al pasar por encima. */
  let variasCarpetas = false;
  const dosRenglones = (f) => [
    h("div", { className: "arriba" }, h("span", { className: "nombre" }, f.enGrupo ? f.grupo.copia : f.fichero), h("span", { className: "celda_estado" }, t("estado." + f.estado))),
    h("div", { className: "abajo pista" }, f.enGrupo ? h("span", {}, t("grupo.editada", { fecha: f.grupo.fecha })) : dondeVa(f),
    variasCarpetas && !f.enGrupo && h("span", { className: "de_carpeta" }, f.carpeta)),
  ];
  const ayudaFila = (f) => [f.fichero, f.original || f.texto_origen, t("revision.copia_en", { ruta: f.copia }),
    f.via && t("revision.encontrado_por", { via: f.via })].filter(Boolean).join("\n");

  const T = tabla({
    nombre: t("revision.previa"), columnas, multiple: true, estrecha: dosRenglones, titulo: tituloGrupo, ayuda: ayudaFila, anchoColumnas: () => ANCHO_COLUMNAS[cual()],
    celda: (f, c) => (f.enGrupo && c === "fichero" ? f.grupo.fecha : f.enGrupo && c === "carpeta" ? f.grupo.copia : c === "estado" ? t("estado." + f.estado) : c === "origen" ? (f.original ? rutaRecortada(f.original) : f.texto_origen) : f[c]),
    clase: (f) => f.tono + (f.original ? "" : " sin_original") + (f.enGrupo ? " en_grupo" : ""),
    orden: () => D.interfaz.orden[seccion],
    async alOrdenar(columna) {
      const o = D.interfaz.orden[seccion];
      await ponerInterfaz({ orden: { ...D.interfaz.orden, [seccion]: { columna, inverso: o.columna === columna && !o.inverso } } });
      refrescarTabla();
    },
    alMarcar(f, valor) {
      const g = f.enGrupo && T.filas().find((x) => x.suyas?.includes(f));
      if (valor && g) g.suyas.forEach((x) => { x.marcado = false; });      // de cada grupo, una
      f.marcado = valor;
      (g ? [g, ...g.suyas] : [f]).forEach(T.repintar);
      enCola(async () => { pintarResumen(await pedir("marcar", seccion, f.id, valor)); if (pestana === "marcados") await refrescarTabla({ seguir: true }); });
    },
    alElegir() {
      const f = T.elegida();
      repasarElegir();
      if (explicacion) {
        explicacion.textContent = f ? [t("explicacion." + f.estado), f.rama, f.choca].filter(Boolean).join(" ") : "";
        ponerAyuda(explicacion, explicacion.scrollHeight > explicacion.clientHeight + 2 || explicacion.scrollWidth > explicacion.clientWidth ? explicacion.textContent : "");
      }
      repasarIgnorar();
      panel.mostrar(f);
    },
    alAbrir: () => elegirOriginal(),
    async menu(f, sel) {
      const ign = sel.filter((x) => x.ignorable), des = sel.filter((x) => x.ignorado), descartadas = sel.filter((x) => x.estado === "no_elegida");
      return [...await opcionesRutas(f.copia, f.original), null,
        [plural("menu.ignorar", Math.max(1, ign.length)), ign.length > 0 && (() => ignorar(ign, true))],
        [plural("menu.dejar_de_ignorar", Math.max(1, des.length)), des.length > 0 && (() => ignorar(des, false))],
        ...(descartadas.length ? [[plural("menu.tener_en_cuenta", descartadas.length), () => tenerEnCuenta(descartadas)]] : [])];
    },
    alVacio: () => (hayFilas ? h("p", { className: "pista" }, t("revision.nada_en_pestana"))
      : analisis ? h("p", { className: "pista" }, t("revision.analizando"))
        : h("div", {}, h("p", {}, t("revision_sin_analizar." + seccion)), h("p", { className: "pista" }, t("revision_sin_analizar_pista." + seccion)))),
  });
  const panel = panelDiferencias(seccion, async (abierto) => { await ponerInterfaz({ diferencias_abierto: abierto }); repasarPanel(); },
    () => seccion === "devolver" && pestana === "hechos");

  function pintarResumen(r) {
    resumen.textContent = r.texto;
    ponerAyuda(resumen, r.texto);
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
    variasCarpetas = new Set(r.filas.map((f) => f.carpeta_copia)).size > 1;
    T.poner(conTitulos(r.filas), como);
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
  /* La lista a la izquierda y las diferencias a la derecha. Si no caben, o si las
     diferencias están plegadas, una encima de la otra. Cada reparto se recuerda aparte. */
  const divisor = h("div", { className: "divisor", role: "separator", tabIndex: 0, "aria-label": t("revision.reparto") });
  const izquierda = h("div", { className: "lista" }, pestanas, T.raiz, explicacion);
  const reparto = h("div", { className: "reparto" }, izquierda, divisor, panel.raiz);
  let apilado = false;
  const cual = () => (apilado ? "reparto" : "reparto_ancho"), fraccion = () => D.interfaz[cual()][seccion] ?? REPARTO[cual()];
  function ponerReparto(f, guardar) {
    f = Math.max(0.1, Math.min(0.9, f));
    reparto.style.setProperty("--lista", f);
    reparto.style.setProperty("--panel", 1 - f);
    divisor.setAttribute("aria-valuenow", Math.round(f * 100));
    if (guardar == null) return;
    D.interfaz[cual()] = { ...D.interfaz[cual()], [seccion]: f };
    if (guardar) ponerInterfaz({ [cual()]: D.interfaz[cual()] });
  }
  const mover = (e) => {
    const a = (apilado ? T.raiz : izquierda).getBoundingClientRect(), b = panel.raiz.getBoundingClientRect();
    ponerReparto(apilado ? (e.clientY - a.top) / (b.bottom - a.top) : (e.clientX - a.left) / (b.right - a.left), false);
  };
  divisor.addEventListener("pointerdown", (e) => { divisor.setPointerCapture(e.pointerId); divisor.addEventListener("pointermove", mover); });
  divisor.addEventListener("lostpointercapture", () => { divisor.removeEventListener("pointermove", mover); ponerReparto(fraccion(), true); });
  divisor.addEventListener("dblclick", () => ponerReparto(REPARTO[cual()], true));
  divisor.addEventListener("keydown", (e) => {
    const paso = (apilado ? { ArrowUp: -0.05, ArrowDown: 0.05 } : { ArrowLeft: -0.05, ArrowRight: 0.05 })[e.key];
    if (paso && !e.altKey) { e.preventDefault(); ponerReparto(fraccion() + paso, true); }
  });
  function repasarReparto() {
    if (!reparto.clientWidth) return;     // no se ve
    apilado = !D.interfaz.diferencias_abierto || reparto.clientWidth < ANCHO_DOS_COLUMNAS;
    reparto.classList.toggle("apilado", apilado);
    divisor.setAttribute("aria-orientation", apilado ? "horizontal" : "vertical");
    ponerReparto(fraccion());
    T.repasarAncho();
  }
  new ResizeObserver(repasarReparto).observe(reparto);
  function repasarPanel() {
    divisor.hidden = !D.interfaz.diferencias_abierto;
    repasarReparto();
    panel.repasar();
  }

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
    ayudaAplicar: (texto) => ponerAyuda(bAplicar, texto),
    cabeza: [resumen, bAnalizar],
    crear() {
      pestanas.repasar();
      repasarPanel();
      return [h("div", { className: "cuerpo revision" }, h("div", { className: "linea_carpetas" }, arriba(), conmutador), franja, reparto),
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

/* Las carpetas de Devolver y Actualizar: una etiqueta por carpeta, con su casilla. Las
   desmarcadas se quedan apuntadas, pero no se analizan ni se tocan. «Añadir» abre un menú
   con las de siempre (`fijas`: [[cuál, texto, ayuda]]) y la que se elija. */
function listaCarpetas(seccion, vacio, fijas, V) {
  const lista = h("div", { className: "carpetas", role: "group", "aria-label": t("carpetas_lista." + seccion) });
  const anadir = h("button", { className: "boton pequeno", "aria-haspopup": "menu", ayuda: t("carpetas.anadir_ayuda"), onclick: () => {
    const r = anadir.getBoundingClientRect();
    abrirMenu([...fijas.map(([cual, texto, ayuda]) => [texto, () => sumar(cual), { ayuda }]),
      [t("carpetas.elegir"), async () => { const elegida = await pedir("elegir_carpeta", lista.ultima ?? F.destino); if (elegida) sumar("ruta", elegida); }]], r.left, r.bottom + 2);
  } }, icono("anadir"), t("carpetas.anadir"));
  let hayFilas = () => false;

  /* El nombre de cada una y, si se repite, lo que haga falta de su ruta para distinguirlas. */
  function nombres(rutas) {
    const partes = rutas.map((r) => r.split(/[\\/]/).filter(Boolean)), corto = (p, n) => p.slice(-n).join("\\");
    return rutas.map((ruta, i) => {
      let n = 1;
      while (n < partes[i].length && partes.some((p, k) => k !== i && corto(p, n).toLowerCase() === corto(partes[i], n).toLowerCase())) n++;
      return corto(partes[i], n) || ruta;
    });
  }

  async function pintar({ carpetas, error }) {
    const foco = [...lista.querySelectorAll("input, button")].indexOf(document.activeElement), suyos = nombres(carpetas.map((c) => c.ruta));
    lista.replaceChildren(...(carpetas.length ? carpetas.map((c, i) => {
      const usar = h("input", {
        type: "checkbox", checked: c.activa, "aria-label": t("carpetas.usar", { ruta: c.ruta }),
        onchange: async () => {
          pintar(await pedir("activar_carpeta", seccion, c.ruta, usar.checked));
          if (usar.checked && hayFilas()) V.analizar(); else V.refrescar();
        },
      });
      return h("div", { className: "etiqueta" + (c.activa ? "" : " apagada") + (c.mal ? " mal" : "") },
        h("label", { ayuda: `${c.ruta}\n${c.nota}\n\n${t("carpetas.usar_ayuda")}` }, usar, h("span", { className: "nombre" }, suyos[i]), c.mal && h("span", { className: "error" }, c.nota)),
        botonIcono("quitar", t("carpetas.quitar", { ruta: c.ruta }), async () => { pintar(await pedir("quitar_carpeta", seccion, c.ruta)); V.refrescar(); }, "fino"));
    }) : [h("span", { className: "pista" }, vacio)]));
    if (foco >= 0) [...lista.querySelectorAll("input, button")].at(Math.min(foco, 2 * carpetas.length - 1))?.focus();
    lista.ultima = carpetas.at(-1)?.ruta;
    if (error) avisar(t("comun.no_se_puede"), error);
  }
  const sumar = async (cual, ruta) => pintar(await pedir("sumar_carpeta", seccion, cual, ruta));
  return { lista, pintar, sumar, anadir, siHayFilas: (f) => { hayFilas = f; } };
}

/* ------------------------------------------------------------------ Devolver */
{
  const C = listaCarpetas("devolver", t("devolver.vacio"), [["ultima", t("devolver.ultima"), t("devolver.ultima_ayuda")], ["constante", t("devolver.constante"), t("devolver.constante_ayuda")]],
    { analizar: () => V.analizar(), refrescar: () => V.refrescar() });
  const V = revisionDe("devolver",
    [CASILLA, columna("fichero", 220), columna("carpeta", 130), columna("estado", 204, ESTADO), columna("origen", 240)],
    () => [C.lista, C.anadir],
    (alActivo) => ["analizar_devolver", alActivo]);
  C.siHayFilas(() => V.hayFilas());
  alRefrescar(() => V.ayudaAplicar(t("revision_boton_ayuda.devolver") + "\n\n" + t("devolver.retencion", { dias: plural("dias", A.devoluciones_dias), n: A.devoluciones_max })));
  V.entrar = async ({ carpetas = [] } = {}) => {
    C.pintar(await pedir("entrar_carpetas", "devolver", carpetas));
    if (carpetas.length) V.analizar(); else V.refrescar();
  };
}

/* ---------------------------------------------------------------- Actualizar */
{
  const raices = h("span"), irABusqueda = enlace("", () => irA("ajustes", { en: "busqueda" }, true));
  const C = listaCarpetas("actualizar", t("actualizar.vacio"), [["constante", t("devolver.constante"), t("actualizar.constante_ayuda")]],
    { analizar: () => V.analizar(), refrescar: () => V.refrescar() });
  const pintar = C.pintar;
  C.pintar = (r) => {
    pintar(r);
    const n = r.raices.length, faltan = r.raices.filter((x) => !x.existe).length;
    raices.textContent = n ? plural("actualizar.raices", n) + (faltan ? " " + plural("actualizar.raices_faltan", faltan) : "") : t("actualizar.raices_vacio");
    raices.classList.toggle("error", !n || !!faltan);
    ponerAyuda(raices, [...r.raices.map(({ ruta, existe }) => (existe ? ruta : t("actualizar.raiz_no_existe", { ruta }))), n && "", t("actualizar.raices_ayuda")].filter((x) => x !== 0).join("\n"));
    irABusqueda.textContent = t(n ? "actualizar.raices_cambiar" : "actualizar.raices_anadir");
  };
  const V = revisionDe("actualizar",
    [CASILLA, columna("fichero", 220), columna("carpeta", 130), columna("estado", 140, ESTADO), columna("via", 130), columna("origen", 240)],
    () => [C.lista, C.anadir, h("div", { className: "donde_buscar pista" }, raices, irABusqueda)],
    () => ["analizar_actualizar"]);
  C.siHayFilas(() => V.hayFilas());
  V.entrar = async ({ carpetas = [] } = {}) => {
    C.pintar(await pedir("entrar_carpetas", "actualizar", carpetas));
    if (carpetas.length) V.analizar(); else V.refrescar();
  };
}
