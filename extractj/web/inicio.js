/* Menú, navegación, atajos y arranque. */

const SECCIONES = ["extraer", "devolver", "actualizar", "historial", "ajustes"];
let anteriores = [];                      // de dónde se ha entrado en un detalle

/* `detalle`: se entra desde otra vista y «Volver» lleva de vuelta a ella. */
function irA(nombre, datos, detalle = false) {
  const vista = VISTAS[nombre];
  if (!vista || ocupado) return;
  if (nombre !== actual) anteriores = detalle ? [...anteriores, actual] : [];
  ensenar(nombre, datos);
}

function volver() {
  if (ocupado || !anteriores.length) return false;
  const nombre = anteriores.at(-1);
  anteriores = anteriores.slice(0, -1);
  ensenar(nombre);
  return true;
}

function ensenar(nombre, datos) {
  const vista = VISTAS[nombre];
  if (nombre !== actual) {
    VISTAS[actual]?.salir?.();
    if (actual) VISTAS[actual].raiz.hidden = true;
    if (!vista.raiz) {
      vista.volver = h("button", { className: "boton fino volver", ayuda: t("comun.volver_ayuda"), onclick: volver }, icono("volver"), t("comun.volver"));
      vista.titulo = h("h1", { tabIndex: -1 }, t("seccion." + nombre));
      vista.raiz = h("section", { className: "vista " + nombre, "aria-label": t("seccion." + nombre) });
      vista.raiz.append(h("header", { className: "cabeza" }, vista.volver, vista.titulo, ...(vista.cabeza ?? [])), ...vista.crear());
      $("#vistas").append(vista.raiz);
    }
    actual = nombre;
    vista.raiz.hidden = false;
    document.querySelectorAll("#menu [data-seccion]").forEach((b) => (b.dataset.seccion === nombre ? b.setAttribute("aria-current", "page") : b.removeAttribute("aria-current")));
  }
  vista.volver.hidden = !anteriores.length;
  vista.entrar?.(datos);
}

function montarMenu() {
  $("#menu").append(selectorWorkspace(), ...SECCIONES.filter((s) => VISTAS[s]).flatMap((s) => [
    s === "ajustes" && h("div", { className: "resorte" }),
    h("button", { "data-seccion": s, "aria-label": t("seccion." + s), ayuda: t("seccion_ayuda." + s), onclick: () => irA(s) }, icono(s), h("span", {}, t("seccion." + s))),
  ].filter(Boolean)), h("div", { className: "version" }, t("app.version", { version: D.version })));
}

/* ------------------------------------------------------------------- atajos */
const ATAJOS = { h: "historial", d: "devolver", u: "actualizar" };
document.addEventListener("keydown", (e) => {
  const tecla = e.key.toLowerCase();
  const del_navegador = e.key === "F5" || e.key === "F3" || e.key === "F7" || (e.ctrlKey && ["r", "p", "f", "g", "s", "o", "j", "+", "=", "-", "0"].includes(tecla));
  if (del_navegador) return e.preventDefault();
  const conCtrl = e.ctrlKey && !e.altKey && !e.shiftKey;
  if (conCtrl && ATAJOS[tecla]) {         // también dentro de un campo, donde Ctrl+H borraría
    e.preventDefault();
    if (!hayDialogo()) irA(ATAJOS[tecla]);
  } else if (hayDialogo() || ocupado) {
    if (e.altKey && e.key.startsWith("Arrow")) e.preventDefault();
  } else if (conCtrl && e.key === "Enter") {
    if (actual === "extraer") { e.preventDefault(); extraer(); }
  } else if (e.altKey && e.key === "ArrowLeft") {
    e.preventDefault();
    volver();
  } else if (e.key === "Escape") {        // en un desplegable, Esc cierra su lista
    if (!e.defaultPrevented && !e.target.matches?.("select")) volver();
  } else VISTAS[actual]?.tecla?.(e);
});

/* Lo del navegador que no pinta nada en una aplicación. */
window.addEventListener("wheel", (e) => { if (e.ctrlKey) e.preventDefault(); }, { passive: false });
window.addEventListener("contextmenu", (e) => e.preventDefault());
for (const evento of ["dragstart", "dragover", "drop"]) window.addEventListener(evento, (e) => e.preventDefault());

/* ----------------------------------------------------------------- arranque */
/* Con el tema «Sistema», la ventana cambia cuando cambia Windows. Con los demás,
   Windows solo toca la barra de título, y Python la vuelve a poner. */
setInterval(async () => {
  const a = await pedir("aspecto");
  if (a.tema === "sistema" && aspecto.tema === "sistema" && JSON.stringify(a.tokens) !== JSON.stringify(aspecto.tokens)) aplicarAspecto(a);
}, 3000);
window.addEventListener("focus", () => {
  if (actual === "extraer") { revisarRecientes(); cambioFormulario(); }
  if (!ocupado) { detectarWorkspaces(); repasarConstante(); }
});

window.addEventListener("pywebviewready", () => {
  aplicarAspecto(aspecto);
  montarMenu();
  irA("extraer");
  detectarWorkspaces().finally(revisarConstante);
  setTimeout(() => pedir("lista"), 0);    // requestAnimationFrame no corre con la ventana oculta
  setTimeout(() => pedir("limpiar"), 1500);
});
