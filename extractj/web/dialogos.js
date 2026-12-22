/* Diálogos dentro de la página. <dialog> ya atrapa el foco y cierra con Esc. */

/* Enseña uno y espera. `botones` es [[valor, etiqueta]]; cerrarlo sin elegir es null.
   `alAceptar(valor)` puede devolver false para que no se cierre. */
function dialogo({ titulo, tono = "", cuerpo = [], botones, defecto, alAceptar, clase = "" }) {
  return new Promise((resolver) => {
    let elegido = null;
    const elegir = async (valor) => { if (!alAceptar || await alAceptar(valor) !== false) { elegido = valor; caja.close(); } };
    const bs = botones.map(([valor, txt]) => h("button", {
      type: "button", className: "boton" + (valor === defecto ? " principal" : ""), onclick: () => elegir(valor),
    }, txt));
    const caja = h("dialog", {
      className: clase, "aria-labelledby": "titulo_dialogo",
      onclose: () => { caja.remove(); resolver(elegido); },      // con Esc se cierra solo
      onkeydown: (e) => {
        if (e.key === "Enter" && e.target.matches("input:not([type=checkbox])")) { e.preventDefault(); elegir(defecto); }
      },
    },
    h("header", {}, tono && h("span", { className: "tono " + tono }, icono(tono)), h("h2", { id: "titulo_dialogo" }, titulo)),
    h("div", { className: "cuerpo" }, cuerpo),
    h("footer", {}, bs));
    document.body.append(caja);
    caja.showModal();
    (caja.querySelector("[data-foco]") ?? bs[botones.findIndex(([v]) => v === defecto)])?.focus();
    caja.querySelector("input[type=text][data-foco]")?.select();
  });
}
const hayDialogo = () => !!$("dialog[open]");

const parrafos = (texto) => h("div", { className: "mensaje" }, texto);
const avisar = (titulo, texto, tono = "info") =>
  dialogo({ titulo, tono, cuerpo: [parrafos(texto)], botones: [["aceptar", t("comun.aceptar")]], defecto: "aceptar" });

/* Lo que pregunta Python a mitad de una tarea (tareas.py). */
const PREGUNTAS = {
  /* `clase` dice qué se pregunta: como clase de CSS sería la de la lista de opciones, que
     corta el diálogo a 300 px. */
  opciones: (d) => dialogo({ ...d, clase: "", cuerpo: [parrafos(d.texto)] }),

  async texto(d) {
    const i = campo({ value: d.valor, "data-foco": "", maxLength: 200 });
    const r = await dialogo({
      titulo: d.titulo, cuerpo: [d.texto && parrafos(d.texto), etiquetado(d.etiqueta, i)],
      botones: [["si", d.boton], ["no", t("comun.cancelar")]], defecto: "si",
    });
    return r === "si" ? i.value : null;
  },

  /* Elegir una ruta de una lista. */
  async lista(d) {
    let elegida = d.elegida;
    const r = await dialogo({
      titulo: d.titulo, clase: "ancho",
      cuerpo: [parrafos(d.texto), h("div", { className: "opciones tarjeta", role: "radiogroup", "aria-label": d.titulo, ondblclick: (e) => e.target.closest("dialog").querySelector(".principal").click() },
        d.opciones.map((o) => h("label", {}, h("input", { type: "radio", name: "opcion", checked: o === elegida, onchange: () => { elegida = o; }, ...(o === elegida && { "data-foco": "" }) }), h("span", {}, o))))],
      botones: [["si", d.boton], ["no", t("comun.cancelar")]], defecto: "si",
    });
    return r === "si" ? elegida : null;
  },

  /* Una a una, con «aplicar a los restantes». Se decide todo antes de copiar. */
  async colisiones(d) {
    const decisiones = [], total = d.colisiones.length;
    const lado = (titulo, x) => h("div", { className: "lado" + (x.reciente ? " reciente" : "") },
      h("b", {}, titulo, x.reciente && h("span", { className: "pastilla" }, t("colision.mas_reciente"))),
      h("dl", {}, [["fecha", x.fecha || t("colision.fecha_desconocida")], ["tamano", x.tamano || t("colision.tamano_desconocido")], ["ruta", x.carpeta]]
        .flatMap(([k, v]) => [h("dt", {}, t("colision." + k)), h("dd", {}, v)])));
    while (decisiones.length < total) {
      const c = d.colisiones[decisiones.length], quedan = total - decisiones.length - 1;
      let todas = false;
      const r = await dialogo({
        titulo: t("colision.titulo"), tono: "aviso", clase: "ancho",
        cuerpo: [
          total > 1 && h("div", { className: "pista cuenta" }, t("colision.cuenta", { n: decisiones.length + 1, total })),
          parrafos(t("colision.texto", { nombre: c.nombre })),
          h("div", { className: "lados" }, lado(t("colision.existente"), c.existente), lado(t("colision.nuevo"), c.nuevo)),
          quedan > 0 && casilla(plural("colision.resto", quedan), false, (v) => { todas = v; }),
          h("p", { className: "pista" }, t("colision.pista")),
        ],
        botones: [["sustituir", t("colision.sustituir")], ["mantener", t("colision.mantener")], ["cancelar", t("colision.cancelar")]],
        defecto: "mantener",
      });
      if (r !== "sustituir" && r !== "mantener") return null;
      decisiones.push(...Array(todas ? quedan + 1 : 1).fill(r));
    }
    return decisiones;
  },
};
const preguntar = (d) => PREGUNTAS[d.clase](d);

let saliendo = false;
async function confirmarSalida() {
  if (saliendo) return;                   // ya se está preguntando
  saliendo = true;
  const r = await dialogo({
    titulo: t("salir.titulo"), tono: "aviso", cuerpo: [parrafos(t("salir.texto"))],
    botones: [["salir", t("salir.boton")], ["seguir", t("salir.seguir")]], defecto: "seguir",
  });
  saliendo = false;
  if (r === "salir") pedir("salir");
}

/* ------------------------------------------------- filtros de una carpeta */
/* Devuelve los filtros nuevos, o null si no se cambian. */
async function editarFiltros(ruta, filtros) {
  const E = await pedir("filtros_para_editar", filtros);
  let leidos = null;
  const error = h("div", { className: "error", role: "alert" });
  const entrada = (k, props = {}) => campo({ value: E[k], oninput: (e) => { E[k] = e.target.value; error.textContent = ""; }, ...props });
  const cantidad = entrada("azar_valor", { className: "corto", "aria-label": t("filtros.cantidad") }), unidad = h("span", { className: "pista" });
  const repasar = () => { unidad.textContent = t("azar_unidad." + (E.azar_modo || "todos")); cantidad.hidden = !E.azar_modo; };
  const modo = desplegable(D.modos_azar.map((m) => [m, t("azar." + (m || "todos"))]), E.azar_modo, (v) => { E.azar_modo = v; error.textContent = ""; repasar(); if (!cantidad.hidden) cantidad.focus(); }, t("filtros.muestra"));
  repasar();
  const r = await dialogo({
    titulo: t("filtros.titulo"),
    cuerpo: [
      h("div", { className: "pista ruta" }, ruta || t("filtros.sin_carpeta")),
      tarjeta(
        fila(t("filtros.tamano"), null,
          h("label", { className: "control" }, t("filtros.minimo"), entrada("min_kb", { className: "corto", "data-foco": "" })),
          h("label", { className: "control" }, t("filtros.maximo"), entrada("max_kb", { className: "corto" })), t("filtros.kb")),
        fila(t("filtros.contiene"), null, entrada("contiene", { "aria-label": t("filtros.contiene") })),
        fila(t("filtros.muestra"), null, modo, cantidad, unidad)),
      h("p", { className: "pista" }, t("filtros.pista")), error,
    ],
    botones: [["si", t("comun.aceptar")], ["quitar", t("filtros.quitar")], ["no", t("comun.cancelar")]], defecto: "si", clase: "ancho",
    alAceptar: async (valor) => {
      if (valor === "no") return true;
      const leido = await pedir("leer_filtros", valor === "quitar" ? {} : E);
      error.textContent = leido.error ?? "";
      leidos = leido.filtros;
      return !leido.error;
    },
  });
  return r === "si" || r === "quitar" ? leidos : null;
}
