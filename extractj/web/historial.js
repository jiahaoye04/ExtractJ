/* Historial y Ver ficheros. */

const fija = (clave, ancho, mas) => columna(clave, ancho, { ordena: false, ...mas });

/* ------------------------------------------------------------------ Historial */
{
  const F = { texto: "", tipo: "", desde: "", hasta: "" };
  let turno = 0, hay = false;
  const entrada = (k, props) => campo({ oninput: (e) => { F[k] = e.target.value; ver({ nuevas: true }); }, ...props });
  const texto = entrada("texto", { className: "largo", placeholder: t("historial.buscar_pista") });
  const tipo = desplegable(D.tipos_historial.map((v) => [v, t("historial_tipo." + (v || "todos"))]), "", (v) => { F.tipo = v; ver({ nuevas: true }); }, t("historial.tipo"));
  const desde = entrada("desde", { className: "fecha", placeholder: t("historial.fecha_ejemplo") }), hasta = entrada("hasta", { className: "fecha", placeholder: t("historial.fecha_ejemplo") });
  const bLimpiar = boton(t("historial.limpiar"), limpiar, "fino"), aviso = h("div", { className: "error aviso_filtro", role: "status", hidden: true });
  const cuenta = h("span", { className: "estado", role: "status" });
  const bDeshacer = boton(t("historial.deshacer"), () => deshacer(), "", t("historial.deshacer_ayuda"));
  const bExportar = boton(t("historial.exportar"), () => lanzar("exportar_historial", []), "", t("historial.exportar_ayuda"));
  const bVaciar = boton(t("historial.vaciar"), async () => { await lanzar("vaciar_historial", []).fin; ver(); });

  const T = tabla({
    nombre: t("seccion.historial"),
    columnas: [fija("fecha", 94, { entera: true }), fija("hora", 78, { entera: true }), fija("tipo", 160), fija("total", 76, { clase: "derecha" }), fija("rama", 110), fija("desde", 210), fija("destino", 210)],
    celda: (f, c) => (c === "destino" ? rutaRecortada(f.destino) : c !== "desde" ? f[c]
      : f.mas ? h("span", { className: "con_mas" }, rutaRecortada(f.desde), h("span", { className: "pista" }, t("historial.y_mas", { n: f.mas }))) : rutaRecortada(f.desde)),
    alElegir() { bDeshacer.disabled = !T.elegida()?.deshacer; },
    async menu(f) {
      const m = await pedir("menu_historial", f.id);
      return [...await opcionesRutas(m.copia, m.original), null,
        [t("historial.sustituidas"), m.sustituidos && (() => verFicheros("historial", f.id))],
        [t("historial.deshacer"), f.deshacer && (() => deshacer())]];
    },
    alVacio: () => (hay ? h("div", {}, h("p", {}, t("historial.nada_filtro")), boton(t("historial.limpiar"), limpiar))
      : h("div", {}, h("p", {}, t("historial.vacio")), h("p", { className: "pista" }, t("historial.vacio_pista")))),
  });

  async function ver(como) {
    const mio = ++turno, r = await pedir("ver_historial", F);
    if (mio !== turno) return;
    hay = r.hay;
    aviso.textContent = r.aviso;
    aviso.hidden = !r.aviso;
    cuenta.textContent = r.cuenta;
    bLimpiar.disabled = !Object.values(F).some(Boolean);
    bVaciar.disabled = !hay;
    bExportar.disabled = !r.filas.length;
    T.poner(r.filas, como);
  }
  function limpiar() {
    for (const [k, e] of Object.entries({ texto, tipo, desde, hasta })) F[k] = e.value = "";
    texto.focus();
    ver({ nuevas: true });
  }
  async function deshacer() {
    const f = T.elegida();
    if (!f?.deshacer || ocupado) return;
    const raiz = VISTAS.historial.raiz;
    bloquear(true, raiz);
    try { if (await lanzar("deshacer", [f.id]).fin) revisarConstante(); } finally { bloquear(false, raiz); }
    await ver();
    T.caja.focus();
  }

  VISTAS.historial = {
    crear: () => [
      h("div", { className: "cuerpo con_tabla" },
        h("div", { className: "filtros_historial" },
          etiquetado(t("historial.buscar"), texto), etiquetado(t("historial.tipo"), tipo),
          etiquetado(t("historial.desde"), desde), etiquetado(t("historial.hasta"), hasta), bLimpiar),
        aviso, T.raiz),
      h("footer", { className: "pie" }, h("div", { className: "linea" }, cuenta, bVaciar, bExportar, bDeshacer)),
    ],
    entrar: () => ver(),
  };
}

/* --------------------------------------------------------------- Ver ficheros */
/* Los de una copia guardada. `de` es "reciente" o "historial". */
async function verFicheros(de, id) {
  const r = await pedir("ver_ficheros", de, id);
  if (!r.error) return irA("ficheros", r, true);
  ponerGrupos(r.grupos);
  avisar(t("guardado.no_esta"), r.error, "aviso");
}
{
  const titulo = h("h2"), resumen = h("div", { className: "pista" }), donde = h("span", { className: "ruta" });
  let carpeta = "";
  const T = tabla({
    nombre: t("seccion.ficheros"),
    columnas: [fija("fichero", 260), fija("tamano", 90, { clase: "derecha" }), fija("carpeta_original", 360)],
    celda: (f, c) => (c === "carpeta_original" ? rutaRecortada(f.desde) : f[c]),
    menu: (f) => opcionesRutas(f.copia, f.original),
    alVacio: () => h("p", { className: "pista" }, t("guardado.vacia")),
  });
  VISTAS.ficheros = {
    crear: () => [
      h("div", { className: "cuerpo con_tabla" },
        h("div", { className: "datos_copia" }, titulo, resumen, h("div", { className: "pista" }, t("guardado.donde"), " ", donde)), T.raiz),
      h("footer", { className: "pie" }, h("div", { className: "linea" }, h("span", { className: "estado" }), boton(t("comun.abrir_carpeta"), () => abrirRuta(carpeta)))),
    ],
    entrar(r) {
      if (!r) return;
      carpeta = donde.textContent = r.carpeta;
      titulo.textContent = r.titulo;
      resumen.textContent = r.resumen;
      T.poner(r.filas, { nuevas: true });
    },
  };
}
