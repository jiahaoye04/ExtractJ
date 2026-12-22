/* Ajustes: Apariencia y General. Cada cambio se aplica y se guarda al momento. */

async function ponerAjuste(clave, valor) {
  const r = await lanzar("cambiar_ajuste", [clave, valor]).fin;
  if (!r) return "";
  A = r.ajustes;
  ponerWorkspaces(r.workspaces);
  ponerGrupos(r.grupos);
  refrescar();
  if (clave.startsWith("constante")) revisarConstante();
  return r.error;
}

function aplicarAspecto(a) {
  aspecto = a;
  const raiz = document.documentElement.style;
  for (const [k, v] of Object.entries(a.tokens)) raiz.setProperty("--" + k, v);
  raiz.colorScheme = a.base === "oscuro" ? "dark" : "light";
  refrescar();
}

function galeriaTemas() {
  const bs = D.temas.map((v) => [h("button", {}, h("span", { className: "muestra" }, h("b"), h("s"), h("i")), t("tema." + v)), v]);
  alRefrescar(() => bs.forEach(([b, v]) => {
    const c = aspecto.muestras[v], m = b.querySelector(".muestra");
    Object.assign(m.style, { background: c.fondo, borderColor: c.borde });
    m.querySelectorAll("b, s").forEach((x) => { x.style.background = c.texto; });
    m.querySelector("i").style.background = c.acento;
  }));
  return grupo(h("div", { className: "temas", "aria-label": t("ajustes.tema") }, bs.map(([b]) => b)), bs,
    () => aspecto.tema, async (v) => aplicarAspecto(await pedir("cambiar_tema", v)));
}

/* Arrastrar por el selector de color manda un aviso por píxel: se atiende de uno en
   uno y, al acabar, el último que haya llegado. */
let colorPendiente = null, creando = false;
async function crearDesdeColor(valor) {
  colorPendiente = valor;
  if (creando) return;
  creando = true;
  try {
    while (colorPendiente) {
      const este = colorPendiente;
      colorPendiente = null;
      aplicarAspecto(await pedir("crear_tema", "color", este));
    }
  } finally { creando = false; }
}
async function crearTema(desde) {
  const a = await pedir("crear_tema", desde);
  if (a) aplicarAspecto(a); else avisar(t("ajustes.crear_tema"), t("ajustes.sin_acento"), "aviso");
}

/* Se aplica al salir del campo o con Enter, no con cada tecla: bajar un límite
   puede borrar copias. */
function numeroAjuste(clave, min, max, nombre, unidad) {
  const i = h("input", {
    type: "number", min, "aria-label": nombre,
    onchange: async () => {
      const v = parseInt(i.value, 10);
      if (!isNaN(v) && v !== A[clave]) await ponerAjuste(clave, v);
      i.value = A[clave];
    },
    onkeydown: (e) => { if (e.key === "Enter") i.blur(); },
  });
  alRefrescar(() => { i.max = max(); if (document.activeElement !== i) i.value = A[clave]; });
  return unidad ? h("label", { className: "control" }, i, unidad) : i;
}

/* Una carpeta con su valor de fábrica: la ruta se lee en la pista. */
function carpetaAjuste(clave, titulo, real, textoDefecto, restaurar) {
  const pista = h("span", { className: "ruta" });
  const quitar = boton(restaurar, () => ponerAjuste(clave, ""), "fino");
  alRefrescar(() => { pista.textContent = A[clave] || t(textoDefecto, { ruta: real() }); quitar.hidden = !A[clave]; });
  return fila(titulo, pista, quitar, boton(t("ajustes.cambiar"), async () => {
    const elegida = await pedir("elegir_carpeta", real());
    if (elegida) ponerAjuste(clave, elegida);
  }));
}

function raicesAjuste() {
  const lista = h("div");
  alRefrescar(() => lista.replaceChildren(...(A.raices_busqueda.length ? A.raices_busqueda.map((r) => h("div", { className: "raiz" },
    h("span", { className: "ruta" }, r), botonIcono("quitar", t("comun.quitar"), () => ponerAjuste("raiz_quitada", r), "fino")))
    : [h("div", { className: "raiz pista" }, t("ajustes.raices_vacio"))])));
  return [fila(t("ajustes.raices"), t("ajustes.raices_pista"), boton(t("ajustes.raiz_anadir"), async () => {
    const elegida = await pedir("elegir_carpeta", A.raices_busqueda.at(-1) ?? "");
    const error = elegida && await ponerAjuste("raiz_nueva", elegida);
    if (error) avisar(t("ajustes.raices"), error);
  })), lista];
}

/* Lo ignorado en Devolver y en Actualizar, cada uno en lo suyo: sigue en la configuración hasta que se quita de aquí o con
   «Dejar de ignorar» en la tabla. */
function ignoradosAjuste() {
  const lista = h("div"), vaciar = boton(t("ajustes.ignorados_vaciar"), () => ponerAjuste("ignorados_vaciados", true));
  alRefrescar(() => {
    vaciar.disabled = !A.ignorados.length;
    lista.replaceChildren(...(A.ignorados.length ? A.ignorados.map((e) => h("div", { className: "raiz" },
      h("span", { className: "ruta" }, h("strong", {}, e.nombre), " · ", e.ruta || t("ajustes.ignorado_sin_ruta")),
      h("span", { className: "pista nota" }, t("seccion." + e.en), "  ·  ", e.fecha),
      botonIcono("quitar", t("ajustes.ignorado_quitar"), () => ponerAjuste("ignorado_quitado", e.indice), "fino")))
      : [h("div", { className: "raiz pista" }, t("ajustes.ignorados_vacio"))]));
  });
  return [fila(t("ajustes.ignorados_fila"), t("ajustes.ignorados_pista"), vaciar), lista];
}

function nombreConstante() {
  const error = h("div", { className: "error", role: "alert" });
  const i = campo({
    "aria-label": t("ajustes.constante_nombre"),
    oninput: () => { error.textContent = ""; i.classList.remove("mal"); },
    onchange: async () => {
      const e = await ponerAjuste("constante_nombre", i.value);
      error.textContent = e;
      i.classList.toggle("mal", !!e);
    },
    onkeydown: (e) => { if (e.key === "Enter") i.blur(); },
  });
  alRefrescar(() => { if (document.activeElement !== i && !i.classList.contains("mal")) i.value = A.constante_nombre; });
  return fila(t("ajustes.constante_nombre"), error, i);
}

VISTAS.ajustes = {
  crear() {
    const apartado = (id, titulo, ...x) => h("section", { "data-en": id }, h("h3", {}, titulo), x);
    return [h("div", { className: "cuerpo estrecho" },
      h("h2", { className: "parte" }, t("ajustes.apariencia")),
      apartado("tema", t("ajustes.tema"), tarjeta(galeriaTemas(),
        fila(t("ajustes.crear_tema"), t("ajustes.crear_tema_pista"),
          color(() => aspecto.semillas.acento, crearDesdeColor, t("ajustes.desde_color")),
          boton(t("ajustes.desde_windows"), () => crearTema("windows"), "", t("ajustes.desde_windows_ayuda")),
          boton(t("ajustes.sorprendeme"), () => crearTema("azar"))))),
      h("h2", { className: "parte" }, t("ajustes.general")),
      apartado("recientes", t("ajustes.recientes"), tarjeta(
        fila(t("ajustes.max_recientes"), t("ajustes.max_recientes_pista"), numeroAjuste("max_recientes", 1, () => A.tope_recientes, t("ajustes.max_recientes"))),
        fila(t("ajustes.max_guardados"), t("ajustes.max_guardados_pista"), numeroAjuste("max_guardados", 0, () => A.max_recientes, t("ajustes.max_guardados"))),
        carpetaAjuste("carpeta_guardados", t("ajustes.almacen"), () => A.almacen, "ajustes.almacen_defecto", t("ajustes.almacen_restaurar")))),
      apartado("devolver", t("ajustes.devolver"), tarjeta(
        fila(t("ajustes.respetar_formato"), t("ajustes.respetar_formato_pista"),
          interruptor(() => A.respetar_formato, (v) => ponerAjuste("respetar_formato", v), t("ajustes.respetar_formato"))))),
      apartado("devoluciones", t("ajustes.devoluciones"), tarjeta(
        h("div", { className: "bloque pista" }, t("ajustes.devoluciones_pista")),
        fila(t("ajustes.dias"), null, numeroAjuste("devoluciones_dias", 1, () => A.tope_dias, t("ajustes.dias"), t("ajustes.unidad_dias"))),
        fila(t("ajustes.maximo"), t("ajustes.maximo_pista"), numeroAjuste("devoluciones_max", 1, () => A.tope_devoluciones, t("ajustes.maximo"), t("ajustes.unidad_copias"))))),
      apartado("ignorados", t("ajustes.ignorados"), tarjeta(ignoradosAjuste())),
      apartado("busqueda", t("ajustes.busqueda"), tarjeta(raicesAjuste())),
      apartado("workspaces", t("ajustes.workspaces"), tarjeta(workspacesAjuste())),
      apartado("constante", t("ajustes.constante"), tarjeta(
        h("div", { className: "bloque pista" }, t("ajustes.constante_pista")),
        nombreConstante(),
        carpetaAjuste("constante_base", t("ajustes.constante_base"), () => A.constante_base_real, "ajustes.constante_base_defecto", t("ajustes.constante_restaurar")))),
      h("div", { className: "acerca" }, h("img", { src: D.logo, alt: "" }),
        h("div", {}, h("strong", {}, D.nombre), h("div", { className: "pista" }, t("ajustes.version", { version: D.version })))))];
  },
  async entrar({ en } = {}) {
    A = await pedir("ajustes");           // la Constante depende del destino de Extraer
    refrescar();
    if (en) VISTAS.ajustes.raiz.querySelector(`[data-en="${en}"]`).scrollIntoView({ block: "start" });
  },
};
