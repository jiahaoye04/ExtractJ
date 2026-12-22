/* Workspaces: el selector de encima del menú y su apartado de Ajustes. */

let W = D.workspaces;
const iguales = (a, b) => JSON.stringify(a) === JSON.stringify(b);
const activoDe = (proyecto) => proyecto.workspaces.find((w) => w.id === proyecto.activo);
const ramaDe = (w) => w.rama || t("workspace.sin_rama");

function ponerWorkspaces(nuevos) {
  if (!nuevos || iguales(nuevos, W)) return;
  W = nuevos;
  refrescar();
}

/* Los que hay ahora en el disco. Se mira al abrir, al volver a la ventana y al desplegar
   el selector: un worktree se crea y se borra fuera de aquí. */
let detectando = null;
async function detectarWorkspaces() {
  detectando ??= lanzar("detectar_workspaces", []).fin.finally(() => { detectando = null; });
  const r = await detectando;
  if (!r) return;
  const cambian = !iguales(r.workspaces, W) || !iguales(r.grupos, grupos);
  ponerWorkspaces(r.workspaces);
  if (cambian) ponerGrupos(r.grupos);     // de paso, repasa las líneas de Extraer
}

async function cambiarWorkspace(id) {
  if (ocupado) return;
  const despues = VISTAS[actual].cambiaWorkspace?.();
  const r = await pedir("cambiar_workspace", id, F);
  ponerWorkspaces(r.workspaces);
  ponerFormulario(r.formulario);
  ponerGrupos(r.grupos);
  despues?.();
  revisarConstante();
  if (r.aviso) avisar(t("comun.no_se_puede"), r.aviso, "aviso");
}

/* Con un solo workspace no aparece: quien no los use no nota nada. */
function selectorWorkspace() {
  const nombre = h("span", { className: "titulo" }), rama = h("span", { className: "pista" });
  const b = h("button", { className: "selector", "aria-haspopup": "menu", onclick: desplegar }, icono("workspace"), h("span", {}, nombre, rama));
  alRefrescar(() => {
    const proyecto = W.proyectos.find((p) => p.id === W.actual), w = proyecto && activoDe(proyecto);
    b.hidden = !w;
    if (!w) return;
    nombre.textContent = w.nombre;
    rama.textContent = ramaDe(w);
    b.setAttribute("aria-label", `${t("workspace.selector")}: ${w.nombre}, ${ramaDe(w)}`);
    ponerAyuda(b, t("workspace.selector_ayuda", { nombre: w.nombre, rama: ramaDe(w), raiz: w.raiz }));
  });
  async function desplegar() {
    // Con una unidad de red dormida puede tardar: se enseña lo que ya se sabía
    await Promise.race([detectarWorkspaces(), new Promise((listo) => setTimeout(listo, 400))]);
    if (b.hidden || ocupado || hayDialogo()) return;
    const r = b.getBoundingClientRect(), varios = W.proyectos.length > 1;
    abrirMenu([
      ...W.proyectos.flatMap((p) => [
        varios && p.nombre,
        ...p.workspaces.map((w) => [
          h("span", { className: "dos_lineas" }, h("span", {}, w.nombre), h("span", { className: "pista" }, ramaDe(w))),
          () => w.id !== p.activo && cambiarWorkspace(w.id),
          { role: "menuitemradio", "aria-checked": w.id === p.activo, ayuda: w.raiz }]),
      ].filter(Boolean)),
      null, [t("workspace.ajustes"), () => irA("ajustes", { en: "workspaces" }, true)],
    ], r.left, r.bottom + 4);
  }
  return b;
}

function workspacesAjuste() {
  const lista = h("div");
  const deUno = (w) => {
    const nombre = campo({
      className: "nombre_workspace", value: w.nombre, placeholder: w.automatico, maxLength: 60,
      "aria-label": t("ajustes.workspace_nombre", { nombre: w.nombre }), ayuda: t("ajustes.workspace_nombre_ayuda"),
      onchange: async () => {
        const error = await ponerAjuste("workspace_nombre", { id: w.id, nombre: nombre.value });
        if (error) { nombre.value = w.nombre; avisar(t("ajustes.workspaces"), error); }
      },
      onkeydown: (e) => { if (e.key === "Enter") nombre.blur(); },
    });
    return h("div", { className: "raiz" }, nombre, h("span", { className: "ruta" }, w.raiz), h("span", { className: "pista nota" }, ramaDe(w)),
      w.manual && botonIcono("quitar", t("ajustes.workspace_quitar"), () => ponerAjuste("workspace_quitado", w.id), "fino"));
  };
  let pintado = null;
  alRefrescar(() => {
    if (iguales(W.proyectos, pintado)) return;                // sin quitar el foco a un nombre a medias
    pintado = W.proyectos;
    lista.replaceChildren(...(W.proyectos.length ? W.proyectos.flatMap((p) => [
      W.proyectos.length > 1 && h("div", { className: "raiz pista" }, p.nombre), ...p.workspaces.map(deUno)].filter(Boolean))
      : [h("div", { className: "raiz pista" }, t("ajustes.workspaces_vacio"))]));
  });
  return [fila(t("ajustes.workspaces_fila"), t("ajustes.workspaces_pista"), boton(t("ajustes.workspace_anadir"), async () => {
    const elegida = await pedir("elegir_carpeta", "");
    const error = elegida && await ponerAjuste("workspace_nuevo", elegida);
    if (error) avisar(t("ajustes.workspaces"), error);
  })), lista];
}
