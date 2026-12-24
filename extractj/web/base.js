"use strict";
/* Lo común a todas las vistas: elementos, textos, controles y el trato con Python.
   La página solo pinta y recoge lo que se elige; decidir es cosa de Python
   (puente.py). Los controles vienen de BarraJ (barraj/web/pagina.js). */

const D = JSON.parse(document.getElementById("datos").textContent);
let A = D.ajustes, grupos = D.grupos, aspecto = D.aspecto;

const $ = (s) => document.querySelector(s);

function t(clave, datos) {
  const texto = D.textos[clave] ?? clave;
  return datos ? texto.replace(/\{(\w+)\}/g, (todo, k) => datos[k] ?? todo) : texto;
}
const plural = (clave, n, datos) => t(clave + (n === 1 ? ".uno" : ".varios"), { n, ...datos });
const pares = (valores, prefijo) => valores.map((v) => [v, t(prefijo + v)]);

/* Crea un elemento. Los textos van como nodos, nunca como HTML: los nombres de
   fichero y las rutas vienen del disco. `ayuda` es el texto que sale al pasar. */
function h(etiqueta, props = {}, ...hijos) {
  const e = document.createElement(etiqueta);
  for (const [k, v] of Object.entries(props)) {
    if (k === "style") for (const [p, x] of Object.entries(v)) e.style.setProperty(p, x);
    else if (k === "ayuda") ponerAyuda(e, v);
    else if (k.startsWith("on")) e.addEventListener(k.slice(2), v);
    else if (k in e && !k.startsWith("aria")) e[k] = v;
    else if (v != null) e.setAttribute(k, v);
  }
  e.append(...hijos.flat(Infinity).filter((x) => x != null && x !== false));
  return e;
}

/* -------------------------------------------------------------- con Python */
/* Un fallo no deja la página esperando: se enseña. */
async function pedir(metodo, ...datos) {
  try {
    return await window.pywebview.api[metodo](...datos);
  } catch (error) {
    avisar(t("comun.error_inesperado"), t("comun.error_inesperado_texto", { error: error.message }), "error");
    throw error;
  }
}

/* Trabajo largo. `fin` llega con el resultado, o con null si se cancela o falla;
   entonces `final` dice cuál de las dos. Al soltarla, lo que llegue se descarta. */
const tareas = new Map();
let numeroTarea = 0;
function lanzar(metodo, datos, alAvanzar) {
  const id = "t" + ++numeroTarea, tarea = { id, alAvanzar, final: "" };
  tarea.fin = new Promise((resolver) => { tarea.acabar = (final, valor) => { tareas.delete(id); tarea.final = final; resolver(valor); }; });
  tarea.cancelar = () => pedir("cancelar", id);
  tarea.soltar = () => { if (tareas.has(id)) { tarea.cancelar(); tarea.acabar("cancelada", null); } };
  tareas.set(id, tarea);
  pedir(metodo, id, ...datos).catch(() => tarea.acabar("error", null));
  return tarea;
}

/* Todo lo que Python cuenta por su cuenta entra por aquí. */
async function recibir(evento) {
  if (evento.tipo === "salir") return confirmarSalida();
  if (evento.tipo === "aviso") return avisar(evento.titulo, evento.texto, "aviso");
  const tarea = tareas.get(evento.tarea);
  if (evento.tipo === "pregunta") return pedir("responder", evento.tarea, tarea ? await preguntar(evento.dialogo) : null);
  if (!tarea) return;
  if (evento.tipo === "progreso") return tarea.alAvanzar?.(evento);
  tarea.acabar(evento.tipo, evento.tipo === "fin" ? evento.resultado : null);
  if (evento.tipo === "error") avisar(evento.titulo, evento.texto, "error");
}

/* Abre, enseña en su carpeta o copia una ruta. */
async function abrirRuta(ruta, como = "abrir") {
  const error = await pedir("abrir", ruta, como);
  if (error) avisar(t("comun.no_se_puede"), error, "aviso");
}

/* ---------------------------------------------------------------- refrescar */
const refrescos = [];                     // lo que hay que repasar cuando cambia un dato
const alRefrescar = (f) => { refrescos.push(f); f(); };
const refrescar = () => refrescos.forEach((f) => f());

/* ------------------------------------------------------------------- ayudas */
/* Las del navegador no siguen el tema ni se pueden leer con el teclado. */
function ponerAyuda(e, texto) {
  if (texto) e.dataset.ayuda = texto; else delete e.dataset.ayuda;
  if (dueno === e) ocultarAyuda();
}
let dueno = null, esperaAyuda = 0;
function ocultarAyuda() {
  clearTimeout(esperaAyuda);
  if (dueno) { dueno = null; $("#ayuda").hidePopover(); }
}
function ensenarAyuda(e, espera) {
  if (e === dueno) return;
  ocultarAyuda();
  if (!e) return;
  esperaAyuda = setTimeout(() => {
    if (!e.isConnected || !e.dataset.ayuda) return;
    const caja = $("#ayuda");
    caja.textContent = e.dataset.ayuda;
    caja.showPopover();
    dueno = e;
    const r = e.getBoundingClientRect(), b = caja.getBoundingClientRect();
    const debajo = r.bottom + 6 + b.height < innerHeight;
    caja.style.left = Math.max(8, Math.min(r.left + r.width / 2 - b.width / 2, innerWidth - b.width - 8)) + "px";
    caja.style.top = Math.max(8, debajo ? r.bottom + 6 : r.top - b.height - 6) + "px";
  }, espera);
}
document.addEventListener("pointerover", (e) => ensenarAyuda(e.target.closest?.("[data-ayuda]"), 500));
document.addEventListener("focusin", (e) => { if (e.target.matches(":focus-visible")) ensenarAyuda(e.target.closest("[data-ayuda]"), 700); });
document.addEventListener("focusout", ocultarAyuda);
for (const evento of ["pointerdown", "keydown", "wheel"]) document.addEventListener(evento, ocultarAyuda, { capture: true, passive: true });
document.documentElement.addEventListener("pointerleave", ocultarAyuda);

/* ---------------------------------------------------------------- controles */
const ICONOS = {
  extraer: 0xE896, devolver: 0xE898, actualizar: 0xE895, historial: 0xE81C, ajustes: 0xE713,
  carpeta: 0xE838, anadir: 0xE710, quitar: 0xE711, estrella: 0xE734, estrella_llena: 0xE735,
  renombrar: 0xE8AC, editar: 0xE70F, buscar: 0xE721, volver: 0xE72B, filtro: 0xE71C,
  workspace: 0xE8B7, arriba: 0xE74A, abajo: 0xE74B,
  info: 0xE946, aviso: 0xE7BA, error: 0xEA39, hecho: 0xE930,
};
const icono = (nombre) => h("span", { className: "icono", "aria-hidden": "true" }, String.fromCharCode(ICONOS[nombre]));
const boton = (txt, onclick, clase = "", ayuda = "") => h("button", { className: "boton " + clase, onclick, ayuda }, txt);
const botonIcono = (nombre, txt, onclick, clase = "") =>
  h("button", { className: "boton solo_icono " + clase, "aria-label": txt, ayuda: txt, onclick }, icono(nombre));
const enlace = (txt, onclick) => h("button", { className: "enlace", onclick }, txt);

const campo = (props) => h("input", { type: "text", spellcheck: false, autocomplete: "off", ...props });

/* De una ruta larga interesa el final, que es donde está la carpeta. */
function campoRuta(props) {
  const i = campo(props), alFinal = () => { if (document.activeElement !== i) i.scrollLeft = i.scrollWidth; };
  i.addEventListener("blur", alFinal);
  new ResizeObserver(alFinal).observe(i);
  i.ponerRuta = (ruta) => { i.value = ruta; alFinal(); };
  return i;
}

const casilla = (txt, marcada, onchange) => {
  const i = h("input", { type: "checkbox", checked: marcada, onchange: () => onchange(i.checked) });
  return h("label", { className: "casilla" }, i, txt);
};

const interruptor = (leer, poner, nombre) => {
  const b = h("button", { className: "interruptor", role: "switch", "aria-label": nombre, onclick: () => poner(!leer()) });
  alRefrescar(() => b.setAttribute("aria-checked", !!leer()));
  return b;
};

/* Grupo de opciones con una sola elegida; las flechas pasan de una a otra.
   `elemento.cambiar(botones)` pone otras opciones. */
function grupo(elemento, botones, leer, poner, papel = "radio") {
  const marca = papel === "tab" ? "aria-selected" : "aria-checked";
  elemento.setAttribute("role", papel === "tab" ? "tablist" : "radiogroup");
  const preparar = ([b, v]) => {
    b.setAttribute("role", papel);
    b.addEventListener("click", () => poner(v));
  };
  botones.forEach(preparar);
  elemento.cambiar = (otros) => {
    botones = otros;
    botones.forEach(preparar);
    elemento.replaceChildren(...botones.map(([b]) => b));
    elemento.repasar();
  };
  elemento.addEventListener("keydown", (e) => {
    const paso = { ArrowRight: 1, ArrowDown: 1, ArrowLeft: -1, ArrowUp: -1 }[e.key];
    const vivos = botones.filter(([b]) => !b.disabled && !b.hidden);
    const i = vivos.findIndex(([b]) => b === document.activeElement);
    if (!paso || i < 0 || e.altKey) return;
    e.preventDefault();
    const [b, v] = vivos[(i + paso + vivos.length) % vivos.length];
    poner(v); b.focus();
  });
  elemento.repasar = () => {
    const actual = leer(), hay = botones.some(([, v]) => v === actual);
    botones.forEach(([b, v], i) => {
      b.setAttribute(marca, v === actual);
      b.tabIndex = v === actual || (!hay && !i) ? 0 : -1;
    });
  };
  alRefrescar(elemento.repasar);
  return elemento;
}

const desplegable = (opciones, valor, onchange, nombre) => {
  const s = h("select", { "aria-label": nombre, onchange: () => onchange(s.value) }, opciones.map(([v, txt]) => h("option", { value: v }, txt)));
  s.value = valor;
  return s;
};

const color = (leer, poner, nombre) => {
  const i = h("input", { type: "color", "aria-label": nombre, oninput: () => poner(i.value) });
  alRefrescar(() => { if (i.value !== leer()) i.value = leer(); });
  return h("span", { className: "color", ayuda: nombre }, i);
};

const fila = (titulo, pista, ...controles) => h("div", { className: "fila" },
  h("div", { className: "texto" }, titulo, pista && h("div", { className: "pista" }, pista)),
  h("div", { className: "control" }, controles));
const tarjeta = (...x) => h("div", { className: "tarjeta" }, x);
const etiquetado = (txt, ...x) => h("label", { className: "etiquetado" }, h("span", {}, txt), x);
const vacio = (txt, pista, ...x) => h("div", { className: "vacio" }, h("p", {}, txt), pista && h("p", { className: "pista" }, pista), x);

/* ------------------------------------------------------------------ vistas */
/* Cada sección se crea la primera vez que se entra y ya no se destruye: al volver
   está como se dejó. `crear` devuelve sus elementos; `entrar` y `salir` avisan. */
const VISTAS = {};
let actual = null, ocupado = false;       // ocupado: escribiendo, no se navega
function bloquear(si, ...partes) {
  ocupado = si;
  for (const e of [$("#menu"), ...partes]) e.inert = si;
  document.body.classList.toggle("ocupado", si);
}

/* n de total; sin total, no se sabe cuánto falta; con n nulo, se quita. */
function barraProgreso(nombre) {
  const barra = h("div", { className: "progreso", role: "progressbar", "aria-label": nombre, hidden: true }, h("i"));
  barra.poner = (n, total) => {
    barra.hidden = n == null;
    barra.classList.toggle("sin_fin", !total);
    barra.firstChild.style.transform = `scaleX(${total ? n / total : 1})`;
    if (total) barra.setAttribute("aria-valuenow", Math.round(100 * n / total)); else barra.removeAttribute("aria-valuenow");
  };
  return barra;
}
