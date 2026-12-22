/* Extraer: de dónde, qué y adónde. */

let F = D.formulario, extraccion = null;
const X = {};                             // los elementos que cambian

/* --------------------------------------------------------------- formulario */
let turnoRevision = 0, esperaRevision = 0;
function cambioFormulario(espera = 120) {
  clearTimeout(esperaRevision);
  esperaRevision = setTimeout(revisarFormulario, espera);
}

async function revisarFormulario() {
  const mio = ++turnoRevision, r = await pedir("revisar_formulario", F);
  if (mio !== turnoRevision) return;      // se ha seguido escribiendo
  r.lineas.forEach((l, i) => {
    const resumen = X.lineas.children[i]?.querySelector(".resumen");
    if (!resumen) return;
    resumen.textContent = l.texto;
    resumen.classList.toggle("con_filtros", l.con_filtros);
    resumen.nextSibling.textContent = l.nota;
  });
  if (r.detectar) detectarWorkspaces();   // una carpeta de un repositorio nuevo
  X.favorito.replaceChildren(icono(r.favorito ? "estrella_llena" : "estrella"), t(r.favorito ? "extraer.favorito_puesto" : "extraer.favorito_guardar"));
  X.favorito.classList.toggle("puesto", r.favorito);
  ponerAyuda(X.favorito, t(r.favorito ? "extraer.favorito_puesto_ayuda" : "extraer.favorito_ayuda"));
  X.nombre.placeholder = r.automatico;
  X.nombre.classList.toggle("mal", !!r.destino.error);
  X.destino.classList.toggle("mal", !!r.destino.mal);
  const error = r.destino.error || r.destino.mal;
  ponerAyuda(X.aviso, error || r.destino.carpeta);
  X.aviso.classList.toggle("error", !!error);
  X.aviso.replaceChildren(...(error ? [error] : r.destino.carpeta ? [r.destino.aviso + " ", h("span", { className: "ruta" }, r.destino.carpeta)] : []));
}

function pintarLineas() {
  X.lineas.replaceChildren(...F.lineas.map((l, i) => {
    const ruta = campoRuta({ className: "largo", value: l.ruta, placeholder: t("extraer.ruta"), "aria-label": t("extraer.ruta"), oninput: () => { l.ruta = ruta.value; cambioFormulario(); } });
    return h("div", { className: "origen" },
      h("span", { className: "numero" }, i + 1),
      ruta,
      botonIcono("carpeta", t("extraer.elegir"), async () => {
        const elegida = await pedir("elegir_carpeta", l.ruta || F.destino);
        if (elegida) { l.ruta = elegida; ruta.ponerRuta(elegida); cambioFormulario(0); }
      }),
      campo({ className: "extensiones", value: l.extensiones, placeholder: t("extraer.extensiones_vacio"), "aria-label": t("extraer.extensiones"), oninput: (e) => { l.extensiones = e.target.value; cambioFormulario(); } }),
      boton(t("extraer.filtros"), async () => {
        const filtros = await editarFiltros(l.ruta, l.filtros);
        if (filtros) { l.filtros = filtros; cambioFormulario(0); }
      }),
      botonIcono("quitar", t("extraer.quitar_linea"), () => {
        F.lineas.splice(i, 1);
        if (!F.lineas.length) F.lineas.push(lineaVacia());
        pintarLineas();
      }, "fino"),
      h("div", { className: "debajo" },
        casilla(t("extraer.subcarpetas"), l.subcarpetas, (v) => { l.subcarpetas = v; cambioFormulario(); }),
        h("span", { className: "resumen pista" }), h("span", { className: "nota_workspace" })));
  }));
  X.cuantas.textContent = F.lineas.length > 1 ? F.lineas.length : "";
  cambioFormulario(0);
}
const lineaVacia = () => ({ ruta: "", extensiones: "", filtros: {}, subcarpetas: true });

/* La extensión global solo actúa cuando se cambia su campo: entonces se escribe en
   todas las líneas. Cargar un favorito o añadir una línea no la aplican. */
let esperaGlobal = 0;
function cambioGlobal() {
  clearTimeout(esperaGlobal);
  esperaGlobal = setTimeout(aplicarGlobal, 500);
}
async function aplicarGlobal() {
  if (!esperaGlobal) return;
  clearTimeout(esperaGlobal);
  esperaGlobal = 0;
  const nuevas = await pedir("aplicar_global", F.extension, F.lineas.map((l) => l.extensiones));
  nuevas.forEach((texto, i) => {
    if (!F.lineas[i]) return;
    F.lineas[i].extensiones = texto;
    X.lineas.children[i].querySelector(".extensiones").value = texto;
  });
  cambioFormulario(0);
}

function ponerFormulario(nuevo) {
  F = nuevo;
  X.nombre.value = F.nombre_carpeta;
  X.destino.ponerRuta(F.destino);
  repasarModo();
  pintarLineas();
}

/* Con «Usar esta carpeta» no se crea ninguna, así que el nombre no pinta nada. */
function repasarModo() {
  X.modo.value = F.modo_destino;
  X.campoNombre.hidden = F.modo_destino === "aqui";
}

/* ------------------------------------------------------ favoritos y recientes */
function ponerGrupos(nuevos) {
  if (!nuevos) return;
  grupos = nuevos;
  if (!X.favoritos) return;
  pintarFavoritos();
  pintarRecientes();
  cambioFormulario(0);
}

async function cargarGrupo(cual, id) {
  const nuevo = await pedir("cargar_grupo", cual, id, F);
  if (nuevo) ponerFormulario(nuevo);
}

const fichaGrupo = (g, titulo, onclick) => h("button", { className: "ficha", ayuda: g.detalle, onclick },
  h("span", { className: "titulo" }, titulo), h("span", { className: "pista" }, g.info));

function pintarFavoritos() {
  const todos = grupos.favoritos, busca = X.buscar.value.trim().toLowerCase();
  const visibles = todos.filter((g) => g.nombre.toLowerCase().includes(busca));
  X.buscador.hidden = !todos.length;
  X.cuantosFavoritos.textContent = busca && todos.length ? t("extraer.favoritos_de", { n: visibles.length, total: todos.length }) : todos.length || "";
  X.favoritos.replaceChildren(...(visibles.length ? visibles.map((g) => h("div", { className: "grupo" },
    fichaGrupo(g, g.nombre, () => cargarGrupo("favoritos", g.id)),
    botonIcono("renombrar", t("extraer.renombrar"), async () => ponerGrupos(await lanzar("renombrar_favorito", [g.id]).fin), "fino"),
    botonIcono("quitar", t("comun.quitar"), async () => ponerGrupos(await pedir("quitar_favorito", g.id)), "fino")))
    : [todos.length ? vacio(t("extraer.favoritos_nada")) : vacio(t("extraer.favoritos_vacio"), t("extraer.favoritos_vacio_pista"))]));
}

function pintarRecientes() {
  X.recientes.replaceChildren(...(grupos.recientes.length ? grupos.recientes.map((g) => {
    const esExtraccion = g.tipo === "extraccion", marca = h("button", { className: "boton marca", onclick: () => irA("devolver", { carpetas: [g.carpeta] }, true) });
    g.ponerMarca = (m) => {
      marca.hidden = !m;
      if (!m) return;
      marca.replaceChildren(icono("editar"), String(m.n));
      marca.setAttribute("aria-label", m.ayuda);
      ponerAyuda(marca, m.ayuda);
    };
    g.ponerMarca(g.marca);
    return h("div", { className: "grupo" },
      esExtraccion
        ? botonIcono(g.favorito ? "estrella_llena" : "estrella", t(g.favorito ? "extraer.favorito_puesto_ayuda" : "extraer.favorito_guardar"),
          async () => ponerGrupos(await lanzar("alternar_favorito_reciente", [g.id]).fin), "fino estrella" + (g.favorito ? " puesto" : ""))
        : h("span", { className: "hueco_icono" }, icono("actualizar")),
      fichaGrupo(g, g.titulo, () => (esExtraccion ? cargarGrupo("recientes", g.id) : irA("actualizar", { carpetas: [g.actualizar] }, true))),
      marca,
      g.guardado && boton(g.guardado, () => verFicheros("reciente", g.id), "pequeno"));
  }) : [vacio(t("extraer.recientes_vacio"), t("extraer.recientes_vacio_pista"))]));
  revisarRecientes();
}

/* Cuenta en segundo plano lo cambiado sin devolver. Solo con Extraer a la vista: en
   las demás secciones se escribe en esas mismas carpetas. */
let esperaRecientes = 0, revision = null;
function revisarRecientes() {
  clearTimeout(esperaRecientes);
  esperaRecientes = setTimeout(() => {
    const carpetas = grupos.recientes.filter((g) => g.carpeta).map((g) => g.carpeta);
    if (actual !== "extraer" || ocupado || !carpetas.length) return;
    revision?.soltar();
    revision = lanzar("revisar_recientes", [carpetas], (p) => {
      const g = grupos.recientes.find((x) => x.carpeta === p.carpeta);
      if (g) { g.marca = p.marca; g.ponerMarca(p.marca); }
    });
  }, 300);
}

/* -------------------------------------------------- la Constante, desactualizada */
/* Se repasa al abrir, al cambiar algo que la afecte y, como mucho cada cinco minutos, al
   volver a la ventana. */
const PAUSA_CONSTANTE = 5 * 60 * 1000;
let revisionConstante = null, constanteRevisada = Date.now();
async function revisarConstante() {
  revisionConstante?.soltar();
  constanteRevisada = Date.now();
  const mia = revisionConstante = lanzar("revisar_constante", []), r = await mia.fin;
  if (r && revisionConstante === mia) ponerAvisoConstante(r.aviso);
}
function repasarConstante() {
  if (Date.now() - constanteRevisada >= PAUSA_CONSTANTE) revisarConstante();
}
function ponerAvisoConstante(aviso) {
  X.constante.hidden = !aviso;
  X.constante.replaceChildren(...(aviso ? [h("span", {}, aviso.texto), h("div", { className: "control" },
    boton(t("constante.actualizar"), () => irA("actualizar", { carpetas: [aviso.carpeta] }, true), "pequeno", t("constante.actualizar_ayuda")),
    botonIcono("quitar", t("constante.cerrar"), () => { ponerAvisoConstante(null); pedir("cerrar_aviso_constante"); }, "fino"))] : []));
}

/* ------------------------------------------------------------------- extraer */
function ponerProgreso(n, total) {
  X.barra.poner(n, total);
  X.contador.textContent = total ? `${n} / ${total}` : "";
}

function ponerOcupado(si) {
  bloquear(si, X.cuerpo, X.campos);
  X.boton.replaceChildren(t(si ? "extraer.parar" : "extraer.boton"));
  X.boton.classList.toggle("principal", !si);
  X.boton.disabled = false;
  ponerAyuda(X.boton, t(si ? "extraer.parar_ayuda" : "extraer.boton_ayuda"));
  ponerProgreso(si ? 0 : null, 0);
}

async function extraer() {
  if (ocupado) {
    X.boton.disabled = true;
    X.estado.textContent = t("extraer.cancelando");
    return extraccion.cancelar();
  }
  ponerOcupado(true);
  let r = null;
  try {
    await aplicarGlobal();
    extraccion = lanzar("extraer", [F], (p) => {
      if (p.texto && !X.boton.disabled) X.estado.textContent = p.texto;
      if (p.n != null) ponerProgreso(p.n, p.total);
    });
    r = await extraccion.fin;
  } finally { ponerOcupado(false); }
  X.estado.textContent = r ? r.estado : t(extraccion.final === "cancelada" ? "extraer.cancelado" : "extraer.error");
  if (r?.grupos) { ponerGrupos(r.grupos); revisarConstante(); } else cambioFormulario(0);
  if (r?.campo === "nombre") X.nombre.focus();
  if (r?.devolver) irA("devolver", { carpetas: r.devolver }, true);
}

/* --------------------------------------------------------------------- vista */
VISTAS.extraer = {
  crear() {
    Object.assign(X, {
      lineas: h("div"), cuantas: h("span", { className: "cuenta" }), favoritos: h("div", { className: "lista" }), recientes: h("div", { className: "lista" }),
      cuantosFavoritos: h("span", { className: "cuenta" }),
      favorito: h("button", { className: "boton fino estrella", onclick: async () => { await aplicarGlobal(); ponerGrupos(await lanzar("alternar_favorito", [F]).fin); } }),
      buscar: campo({ className: "largo", placeholder: t("extraer.favoritos_buscar"), "aria-label": t("extraer.favoritos_buscar"), oninput: pintarFavoritos }),
      destino: campoRuta({ className: "largo", value: F.destino, oninput: () => { F.destino = X.destino.value; cambioFormulario(); } }),
      nombre: campo({ value: F.nombre_carpeta, ayuda: t("extraer.nombre_ayuda"), oninput: () => { F.nombre_carpeta = X.nombre.value; cambioFormulario(); } }),
      modo: desplegable(pares(D.modos_destino, "modo_destino."), F.modo_destino, (v) => { F.modo_destino = v; repasarModo(); cambioFormulario(0); }, t("extraer.modo")),
      aviso: h("div", { className: "aviso_destino pista" }), constante: h("div", { className: "franja", role: "status", hidden: true }),
      estado: h("span", { className: "estado", role: "status" }, t("extraer.listo")), contador: h("span", { className: "contador" }),
      barra: barraProgreso(t("extraer.progreso")),
      boton: h("button", { className: "boton principal grande", onclick: extraer, ayuda: t("extraer.boton_ayuda") }, t("extraer.boton")),
    });
    X.buscador = h("div", { className: "buscador" }, icono("buscar"), X.buscar);
    const deF = (k, props) => campo({ className: "largo", value: F[k], oninput: (e) => { F[k] = e.target.value; props.alCambiar?.(); }, ...props });

    X.cuerpo = h("div", { className: "cuerpo dos_columnas" },
      h("div", {},
        tarjeta(h("div", { className: "globales" },
          etiquetado(t("extraer.extension"), deF("extension", { placeholder: ".java .jsp", ayuda: t("extraer.extension_pista"), alCambiar: cambioGlobal })),
          h("div", { className: "etiquetado", role: "group", "aria-label": t("extraer.filtro") }, h("span", {}, t("extraer.filtro")), h("div", { className: "control" },
            desplegable(pares(D.modos_filtro, "filtro_modo."), F.filtro_modo, (v) => { F.filtro_modo = v; }, t("extraer.filtro")),
            deF("incluir", { placeholder: t("extraer.texto"), "aria-label": t("extraer.filtro_texto"), ayuda: t("extraer.filtro_pista") }))),
          etiquetado(t("extraer.excluir"), deF("excluir", { placeholder: t("extraer.texto"), ayuda: t("extraer.excluir_pista") })))),
        h("div", { className: "cabecera" }, h("h2", {}, t("extraer.origenes"), X.cuantas),
          X.favorito, boton(t("extraer.limpiar"), () => ponerFormulario({ ...F, nombre_carpeta: "", lineas: [lineaVacia()] }), "fino", t("extraer.limpiar_ayuda"))),
        tarjeta(X.lineas, h("div", { className: "bajo_lineas" },
          h("button", { className: "boton", onclick: () => { F.lineas.push(lineaVacia()); pintarLineas(); X.lineas.lastChild.querySelector("input").focus(); } }, icono("anadir"), t("extraer.anadir")),
          h("span", { className: "pista" }, t("extraer.origenes_pista")))),
        h("div", { className: "cabecera" }, h("h2", {}, t("extraer.recientes")),
          botonIcono("ajustes", t("extraer.recientes_ajustes"), () => irA("ajustes", { en: "recientes" }, true), "fino")),
        tarjeta(X.recientes)),
      h("div", { className: "lateral" },
        h("div", { className: "cabecera" }, h("h2", {}, t("extraer.favoritos"), X.cuantosFavoritos)),
        tarjeta(X.buscador, X.favoritos, h("div", { className: "fila", ayuda: t("extraer.sustituir_ayuda") },
          h("div", { className: "texto" }, t("extraer.sustituir")), interruptor(() => A.sustituir_al_cargar, (v) => ponerAjuste("sustituir_al_cargar", v), t("extraer.sustituir"))))));
    X.campos = h("div", { className: "campos" },
      h("div", { className: "etiquetado destino" }, h("div", { className: "con_modo" }, h("span", {}, t("extraer.destino")), X.modo), h("div", { className: "control" }, X.destino,
        botonIcono("carpeta", t("extraer.elegir"), async () => {
          const elegida = await pedir("elegir_carpeta", F.destino);
          if (elegida) { F.destino = elegida; X.destino.ponerRuta(elegida); cambioFormulario(0); }
        }))),
      X.campoNombre = etiquetado(t("extraer.nombre"), X.nombre),
      h("div", { className: "abrir" }, interruptor(() => A.abrir_al_terminar, (v) => ponerAjuste("abrir_al_terminar", v), t("extraer.abrir")), h("span", {}, t("extraer.abrir"))));
    X.destino.setAttribute("aria-label", t("extraer.destino"));
    ponerAyuda(X.modo, t("extraer.modo_ayuda"));
    repasarModo();
    pintarLineas();
    pintarFavoritos();
    pintarRecientes();
    return [X.constante, X.cuerpo, h("footer", { className: "pie" }, X.barra, h("div", { className: "linea" }, X.campos, X.boton),
      h("div", { className: "linea abajo" }, X.aviso, X.estado, X.contador))];
  },
  entrar() { revisarRecientes(); cambioFormulario(0); },
  salir() { clearTimeout(esperaRecientes); revision?.soltar(); },
};
