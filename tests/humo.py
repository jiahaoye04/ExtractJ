"""
Prueba de humo, solo en Windows: abre ExtractJ de verdad con datos temporales, comprueba
que arranca, guarda capturas y lo cierra. La lanza la Action «Pruebas»; no es de unittest
porque necesita una ventana.

    python tests/humo.py capturas                            # desde el código
    python tests/humo.py capturas dist/ExtractJ/ExtractJ.exe # el .exe, recién compilado

Las capturas son de toda la pantalla: no la lances en un equipo que se esté usando.
"""

import ctypes
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import traceback
from ctypes import wintypes

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

from PIL import Image, ImageGrab  # noqa: E402

from extractj import rutas, ventana, winapi  # noqa: E402
from extractj.extraccion import extraer_en_limpio  # noqa: E402
from extractj.version import IDENTIDAD_WINDOWS, NOMBRE_APP, VERSION  # noqa: E402

WM_CLOSE, WM_GETICON = 0x0010, 0x007F
PEDIDO = "package com.ejemplo.pedidos;\n\n// Año nuevo\npublic class Pedido {\n}\n"
ESPERA_S = 60
TOPE_S = 300                         # si algo se cuelga, se corta con una captura
fallos = []


def comprobar(que, bien, detalle=""):
    print(("  bien  " if bien else "  MAL   ") + que + (f" ({detalle})" if detalle else ""), flush=True)
    if not bien:
        fallos.append(que)


def esperar(condicion, que, segundos=ESPERA_S):
    """El valor de `condicion()` en cuanto lo tenga."""
    limite = time.monotonic() + segundos
    while time.monotonic() < limite:
        valor = condicion()
        if valor:
            return valor
        time.sleep(0.2)
    raise TimeoutError(que)


def ventanas(titulo=None, proceso=None, clase=None):
    """Las ventanas visibles con ese título, de ese proceso y de esa clase, si se indican."""
    user32, halladas = ctypes.WinDLL("user32"), []

    @ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    def una(hwnd, _):
        texto, tipo = ctypes.create_unicode_buffer(200), ctypes.create_unicode_buffer(200)
        pid = wintypes.DWORD()
        user32.GetWindowTextW(wintypes.HWND(hwnd), texto, 200)
        user32.GetClassNameW(wintypes.HWND(hwnd), tipo, 200)
        user32.GetWindowThreadProcessId(wintypes.HWND(hwnd), ctypes.byref(pid))
        if titulo in (None, texto.value) and proceso in (None, pid.value) \
                and clase in (None, tipo.value) and user32.IsWindowVisible(wintypes.HWND(hwnd)):
            halladas.append(hwnd)
        return True

    user32.EnumWindows(una, 0)
    return halladas


def capturar(carpeta, nombre):
    ImageGrab.grab().save(os.path.join(carpeta, nombre + ".png"))


def cerrar(hwnd):
    ctypes.WinDLL("user32").PostMessageW(wintypes.HWND(hwnd), WM_CLOSE, 0, 0)


# ------------------------------------------------------------------------- el logo
def identidad():
    """El AppUserModelID de este proceso, o '' si no tiene."""
    texto = ctypes.c_wchar_p()
    ctypes.WinDLL("shell32").GetCurrentProcessExplicitAppUserModelID(ctypes.byref(texto))
    return texto.value or ""


def es_el_logo(icono):
    """Si un System.Drawing.Icon es el logo de su tamaño, píxel a píxel."""
    lado, dibujo = icono.Width, icono.ToBitmap()
    ruta = os.path.join(ventana.RECURSOS, f"logo_{lado}.png")
    if not os.path.exists(ruta):
        return False
    logo = Image.open(ruta).convert("RGBA")
    for x in range(lado):
        for y in range(lado):
            r, g, b, a = logo.getpixel((x, y))
            p = dibujo.GetPixel(x, y)
            if a == 255 and (p.R, p.G, p.B) != (r, g, b):
                return False
    return True


def icono_de_la_ventana(hwnd, grande):
    """El que usa Windows: el grande en la barra de tareas y Alt+Tab; el pequeño, en la
    barra de título."""
    from System import IntPtr
    from System.Drawing import Icon
    enviar = ctypes.WinDLL("user32").SendMessageW
    enviar.restype, enviar.argtypes = ctypes.c_void_p, [
        wintypes.HWND, wintypes.UINT, ctypes.c_size_t, ctypes.c_ssize_t]
    mango = enviar(hwnd, WM_GETICON, int(grande), 0)
    return Icon.FromHandle(IntPtr(mango)) if mango else None


def comprobar_logo(hwnd):
    comprobar("tiene su botón en la barra de tareas", identidad() == IDENTIDAD_WINDOWS, identidad())
    for grande, donde in ((True, "la barra de tareas"), (False, "la barra de título")):
        icono = icono_de_la_ventana(hwnd, grande)
        comprobar("el logo sale en " + donde, bool(icono) and es_el_logo(icono),
                  f"{icono.Width} px" if icono else "sin icono")


# ------------------------------------------------------------------- desde el código
def preparar(carpeta):
    """Un proyecto inventado, en Windows-1252 y con CRLF, extraído a CopiaJAVA y a la
    Constante; un fichero retocado con un editor que lo ha guardado en UTF-8 y con LF, y
    otro que ha cambiado en el origen."""
    paquete = os.path.join(carpeta, "tienda", "src", "com", "ejemplo", "pedidos")
    os.makedirs(paquete)
    ficheros = []
    for nombre in ("Pedido", "Factura", "Cliente"):
        ficheros.append(os.path.join(paquete, nombre + ".java"))
        with open(ficheros[-1], "w", encoding="cp1252", newline="") as f:
            f.write("package com.ejemplo.pedidos;\r\n\r\n// Año\r\npublic class %s {\r\n}\r\n" % nombre)
    copia = os.path.join(carpeta, "CopiaJAVA")
    for destino in (copia, os.path.join(carpeta, "ConstanteJAVA")):
        extraer_en_limpio(ficheros, destino, [], None, False, None, lambda *_: None, lambda *_: None)
    with open(ficheros[-1], "a", encoding="cp1252", newline="") as f:
        f.write("// otra línea\r\n")
    with open(os.path.join(copia, "Pedido.java"), "w", encoding="utf-8", newline="") as f:
        f.write(PEDIDO)
    with open(os.path.join(rutas.directorio_programa(), rutas.FICHERO_CONFIG), "w",
              encoding="utf-8") as f:
        json.dump({"version": 7, "tema": "claro", "destino": carpeta, "extension": ".java",
                   "abrir_al_terminar": False}, f)
    return ficheros[0], copia


def manejar_dialogo(proceso, accion, nombre, captura):
    """Corre en otro proceso: elige una carpeta en el diálogo de Windows que tiene abierto
    `proceso`. `accion`: «nada» (se queda en la que está), «seleccionar» una de la lista o
    «entrar» en ella; y pulsa el botón de aceptar."""
    import clr
    for nombre_corto in ("UIAutomationClient", "UIAutomationTypes"):     # solo están en la GAC
        clr.AddReference(nombre_corto + ", Version=4.0.0.0, Culture=neutral, "
                         "PublicKeyToken=31bf3856ad364e35")
    from System import IntPtr
    from System.Windows.Automation import (
        AndCondition, AutomationElement, ControlType, InvokePattern, PropertyCondition,
        SelectionItemPattern, TreeScope,
    )

    def buscar(donde, ambito, **propiedades):
        condiciones = [PropertyCondition(getattr(AutomationElement, k + "Property"), v)
                       for k, v in propiedades.items()]
        return donde.FindFirst(ambito, AndCondition(*condiciones) if len(condiciones) > 1
                               else condiciones[0])

    hwnd = esperar(lambda: ventanas(proceso=int(proceso), clase="#32770"),
                   "no sale el diálogo de carpeta", 30)[0]
    dialogo = AutomationElement.FromHandle(IntPtr(hwnd))
    if accion != "nada":
        fila = esperar(lambda: buscar(dialogo, TreeScope.Descendants, Name=nombre,
                                      ControlType=ControlType.ListItem), "no sale la carpeta", 30)
        fila.GetCurrentPattern(SelectionItemPattern.Pattern).Select()
        time.sleep(0.7)
        if accion == "entrar":
            fila.GetCurrentPattern(InvokePattern.Pattern).Invoke()
            time.sleep(1.5)
    ImageGrab.grab().save(captura)
    aceptar = buscar(dialogo, TreeScope.Children, AutomationId="1", ControlType=ControlType.Button)
    aceptar.GetCurrentPattern(InvokePattern.Pattern).Invoke()


def comprobar_dialogo(app, capturas, carpeta):
    """Que el diálogo devuelve la carpeta en la que se está o la seleccionada, no la de encima."""
    raiz = os.path.join(carpeta, "elegir")
    hija = os.path.join(raiz, "hija")
    os.makedirs(os.path.join(hija, "nieta"))
    for accion, esperada in (("nada", raiz), ("seleccionar", hija), ("entrar", hija)):
        otro = subprocess.Popen([
            sys.executable, os.path.abspath(__file__), "--dialogo", str(os.getpid()), accion, "hija",
            os.path.join(capturas, "dialogo_" + accion + ".png")])
        reloj = threading.Timer(60, lambda: ctypes.WinDLL("user32").PostMessageW(
            wintypes.HWND(ctypes.WinDLL("user32").GetForegroundWindow()), WM_CLOSE, 0, 0))
        reloj.start()
        elegida = app._puente.elegir_carpeta(raiz)
        reloj.cancel()
        comprobar(f"el diálogo de carpeta, {accion}", elegida == esperada and otro.wait(30) == 0,
                  str(elegida))


def comprobar_workspaces(js, capturas, carpeta):
    """Con worktrees de git de verdad: el selector, extraer del activo y uno borrado."""
    def git(*orden, en):
        subprocess.run(["git", "-c", "user.name=prueba", "-c", "user.email=prueba@example.com",
                        *orden], cwd=en, check=True, capture_output=True)
    taller, mejora = os.path.join(carpeta, "taller"), os.path.join(carpeta, "taller-mejora")
    os.makedirs(os.path.join(taller, "src"))
    git("init", "-b", "main", en=taller)
    with open(os.path.join(taller, "src", "Pieza.java"), "w", encoding="utf-8") as f:
        f.write("// de main\n")
    git("add", ".", en=taller)
    git("commit", "-m", "uno", en=taller)
    git("worktree", "add", "-b", "mejora", mejora, en=taller)
    pieza = os.path.join(mejora, "src", "Pieza.java")
    with open(pieza, "w", encoding="utf-8") as f:
        f.write("// de mejora\n")

    js('irA("extraer")')
    js("ponerFormulario({...F, destino: %s, nombre_carpeta: '', lineas: "
       "[{...lineaVacia(), ruta: %s, extensiones: '.java'}]}); 0"
       % (json.dumps(carpeta), json.dumps(os.path.join(taller, "src"))))
    esperar(lambda: not js('document.querySelector("#menu .selector").hidden'), "no sale el selector")
    nombres = js('W.proyectos[0].workspaces.map((w) => w.nombre + ":" + w.rama).join()')
    comprobar("detecta los worktrees de git", nombres == "taller:main,taller-mejora:mejora", nombres)
    js("cambiarWorkspace(W.proyectos[0].workspaces[1].id); 0")
    esperar(lambda: js("F.lineas[0].ruta") == os.path.dirname(pieza), "la línea no cambia de workspace")
    time.sleep(1)
    capturar(capturas, "codigo_workspaces")

    copias = os.path.join(carpeta, "CopiaJAVA-taller-mejora")
    js('document.querySelector(".extraer .pie .principal").click()')
    esperar(lambda: js("hayDialogo()"), "no acaba de extraer")
    capturar(capturas, "codigo_extraido")
    js('document.querySelector("dialog .principal").click()')
    with open(os.path.join(copias, "Pieza.java"), encoding="utf-8") as f:
        comprobar("extrae del workspace activo, a su carpeta", f.read() == "// de mejora\n")

    esperar(lambda: not js("ocupado"), "sigue ocupado")
    git("worktree", "remove", "--force", mejora, en=taller)
    js('irA("devolver", {carpetas: [%s]})' % json.dumps(copias))
    esperar(lambda: js("actual") == "devolver" and js(
        '[...document.querySelectorAll(".devolver .renglon")].map((r) => r.textContent).join()'
        '.includes(t("estado.sin_workspace"))'), "no avisa de que su workspace ya no existe")
    comprobar("avisa de que el workspace se ha borrado", not os.path.exists(mejora))
    time.sleep(1)
    capturar(capturas, "codigo_workspace_borrado")


FRANJA = 'document.querySelector(".extraer > .franja")'


def comprobar_constante(js, capturas, cuantos, texto):
    """La franja de la Constante, que avisa de los originales que han cambiado."""
    js('irA("extraer")')
    esperar(lambda: js(f"!{FRANJA}.hidden && {FRANJA}.textContent.includes({json.dumps(texto)})"),
            "no sale la franja de la Constante")
    comprobar(f"avisa de que la Constante se ha quedado vieja, con {cuantos}", True)
    time.sleep(0.5)
    capturar(capturas, f"codigo_constante_{cuantos}")


def actualizar_constante(js, capturas):
    """El enlace de la franja, y que se quita al poner al día la carpeta."""
    js(FRANJA + '.querySelector("button").click()')
    esperar(lambda: js("actual") == "actualizar" and not js("ocupado") and
            js('document.querySelectorAll(".actualizar .renglon").length') == 3,
            "la franja no lleva a Actualizar con la carpeta analizada")
    time.sleep(1)
    capturar(capturas, "codigo_constante_actualizar")
    js('document.querySelector(".actualizar .pie .principal").click()')
    for _ in range(2):              # la confirmación, si la hay, y el resultado
        try:
            esperar(lambda: js("hayDialogo()"), "sin diálogo", 5)
        except TimeoutError:
            break
        js('document.querySelector("dialog .principal").click()')
        time.sleep(1)
    js('irA("extraer")')
    comprobar("al ponerla al día, la franja se quita",
              esperar(lambda: js(f"{FRANJA}.hidden"), "la franja no se quita"))


def comprobar_devueltos(js, capturas):
    """Al acabar de devolver se ve lo que ha cambiado en el original."""
    esperar(lambda: js('document.querySelector(".devolver .titulos_dif").textContent.replace(/[−+]/g, "")'
                       ' === t("dif_lados.devuelto_izq") + t("dif_lados.devuelto_der")'),
            "no se compara el original de antes con el de ahora")
    filas = js('[...document.querySelectorAll(".devolver .renglon")].map((r) => r.textContent).join("|")')
    comprobar("salta a Devueltos, con lo devuelto", filas.startswith("Pedido.java") and "|" not in filas, filas)
    time.sleep(1)
    capturar(capturas, "codigo_devueltos")


# Cuántos `que` de `caja` se ven enteros, por debajo de su cabecera.
SE_VEN = """((caja, que) => {
  const e = document.querySelector(caja), r = e.getBoundingClientRect(), c = e.querySelector(".cabeza_tabla");
  return [...e.querySelectorAll(que)].filter((x) => { const y = x.getBoundingClientRect();
    return y.top >= r.top + (c?.offsetHeight ?? 0) - 1 && y.bottom <= r.bottom + 1; }).length;
})(%s, %s)"""
CLASES = ("Albaran", "Almacen", "Carrito", "Cliente", "Cupon", "Devolucion", "Envio", "Factura",
          "Impuesto", "Pedido", "Proveedor", "Sesion", "Tarifa", "Transporte")


def comprobar_copias(js, capturas, carpeta):
    """La lista y las diferencias, con las dos vistas, y el mismo fichero editado en dos
    copias: se elige una y la otra se queda como estaba."""
    ficheros = []
    for i, clase in enumerate(CLASES):
        paquete = os.path.join(carpeta, "ventas", "src", "com", "ejemplo", ("compras", "pedidos")[i % 2])
        os.makedirs(paquete, exist_ok=True)
        ficheros.append(os.path.join(paquete, clase + ".java"))
        with open(ficheros[-1], "w", encoding="utf-8", newline="") as f:
            f.write("package com.ejemplo.%s;\n\npublic class %s {\n" % (os.path.basename(paquete), clase)
                    + "".join("    private int campo%02d = %d;\n" % (n, n) for n in range(60)) + "}\n")
    copias = [os.path.join(carpeta, n) for n in ("CopiaVentas", "CopiaRevision")]

    def editar(ruta, linea):
        with open(ruta, encoding="utf-8", newline="") as f:
            texto = f.read()
        with open(ruta, "w", encoding="utf-8", newline="") as f:
            f.write(texto.replace("    private int campo08 = 8;\n", linea))

    for copia, linea in zip(copias, ("    private long campo08 = 800;\n", "    private int campo08 = 88;\n")):
        extraer_en_limpio(ficheros, copia, [], None, False, None, lambda *_: None, lambda *_: None)
        editar(os.path.join(copia, "Cupon.java"), linea)
    editar(os.path.join(copias[0], "Albaran.java"), "    private int campo08 = 80;\n")

    def pulsar(selector, texto=""):
        js('[...document.querySelectorAll(%s)].find((x) => x.textContent.includes(%s)).click(); 0'
           % (json.dumps(".devolver " + selector), json.dumps(texto)))

    def titulos():
        return js('[...document.querySelectorAll(".devolver .titulos_dif span")]'
                  '.map((x) => x.textContent).join("|")')

    js('ponerInterfaz({diferencias_vista: "linea"}); irA("devolver", {carpetas: %s}); 0' % json.dumps(copias))
    esperar(lambda: js('document.querySelectorAll(".devolver .titulo_grupo").length') == 1,
            "no sale el grupo de las dos copias")
    comprobar("de entrada no hay ninguna elegida",
              js('document.querySelectorAll(".devolver input[type=radio]:checked").length') == 0)
    js('(() => { const e = [...document.querySelectorAll(".devolver .renglon.en_grupo")][0];'
       ' e.dispatchEvent(new MouseEvent("mousedown", {bubbles: true})); })()')
    esperar(lambda: titulos() == "−Original|+Copia", "no se comparan en línea")
    comprobar("en línea, lo borrado y lo añadido van seguidos", js(
        '[...document.querySelectorAll(".devolver .renglon_dif")].map((x) => x.textContent).join("|")'
        '.includes("campo08 = 8;|")'))
    print("  medida  %s de página: %s ficheros y %s líneas enteros" % (
        js('innerWidth + "x" + innerHeight'), js(SE_VEN % ('".devolver .filas"', '".renglon"')),
        js(SE_VEN % ('".devolver .lineas"', '".renglon_dif"'))), flush=True)
    time.sleep(0.5)
    capturar(capturas, "codigo_copias")

    pulsar(".segmentos button", js('t("dif_copia.boton")'))
    esperar(lambda: titulos() == "−La copia de CopiaRevision|+Esta copia, la de CopiaVentas",
            "no se compara con la otra copia")
    pulsar(".segmentos.juntos button", js('t("dif_vista.lados")'))
    esperar(lambda: titulos() == "La copia de CopiaRevision|Esta copia, la de CopiaVentas",
            "no se ven lado a lado")
    comprobar("se comparan las dos copias, en línea y lado a lado", True)
    time.sleep(0.5)
    capturar(capturas, "codigo_copias_lado_a_lado")
    pulsar(".segmentos.juntos button", js('t("dif_vista.linea")'))

    for n in (0, 1):
        js('document.querySelectorAll(".devolver input[type=radio]")[%d].click(); 0' % n)
        time.sleep(0.5)
    comprobar("al elegir una se quita la otra", js(
        '[...document.querySelectorAll(".devolver input[type=radio]")].map((x) => x.checked).join()')
              == "false,true")
    js('document.querySelector(".devolver .pie .principal").click()')
    esperar(lambda: js("hayDialogo()"), "no acaba de devolver la elegida")
    js('document.querySelector("dialog .principal").click()')
    esperar(lambda: not js("ocupado"), "sigue ocupado")
    pulsar(".pestanas button", js('t("pestana.devolver_sin_cambios")'))
    esperar(lambda: js('[...document.querySelectorAll(".devolver .renglon")].map((r) => r.textContent).join()'
                       '.includes(t("estado.no_elegida"))'), "la otra no sale como no elegida")
    with open(ficheros[CLASES.index("Cupon")], encoding="utf-8") as f:
        comprobar("al original va la elegida", "campo08 = 88;" in f.read())
    with open(os.path.join(copias[0], "Cupon.java"), encoding="utf-8") as f:
        comprobar("la no elegida sigue como estaba", "private long campo08 = 800;" in f.read())
    time.sleep(0.5)
    capturar(capturas, "codigo_no_elegida")


def guion(app, capturas, original, copia):
    """Lo que haría alguien delante de la ventana."""
    js = app._web.evaluate_js
    hwnd = esperar(lambda: ventanas(f"{NOMBRE_APP} {VERSION}"), "la ventana no sale")[0]
    comprobar("la ventana se abre con su título", True)
    comprobar_logo(hwnd)
    comprobar_constante(js, capturas, 1, "1 fichero de ConstanteJAVA ha cambiado")
    for seccion in ("extraer", "actualizar", "historial", "ajustes"):
        js(f'irA("{seccion}")')
        time.sleep(1)
        comprobar(f"se ve la sección {seccion}", js("actual") == seccion)
        capturar(capturas, "codigo_" + seccion)
    js('document.querySelector(".acerca").scrollIntoView()')
    comprobar("el logo se ve en Ajustes", js('document.querySelector(".acerca img").naturalWidth') == 32)
    time.sleep(0.5)
    capturar(capturas, "codigo_version")

    comprobar_dialogo(app, capturas, os.path.dirname(copia))

    js('irA("devolver", {carpetas: [%s]})' % json.dumps(copia))
    esperar(lambda: js('document.querySelectorAll(".devolver .renglon").length') == 3, "sin analizar")
    time.sleep(1)
    capturar(capturas, "codigo_devolver")
    js('document.querySelector(".devolver .pie .principal").click()')
    esperar(lambda: js("hayDialogo()"), "no acaba de devolver")
    capturar(capturas, "codigo_devuelto")
    js('document.querySelector("dialog .principal").click()')
    for donde, ruta in (("original", original), ("copia", os.path.join(copia, "Pedido.java"))):
        with open(ruta, "rb") as f:
            comprobar(f"{donde}: lo devuelto, en Windows-1252 y con CRLF",
                      f.read() == PEDIDO.replace("\n", "\r\n").encode("cp1252"))
    comprobar("no se han acumulado diálogos", esperar(lambda: not js("hayDialogo()"), "diálogo") is True)
    comprobar_devueltos(js, capturas)
    comprobar_constante(js, capturas, 2, "2 ficheros de ConstanteJAVA han cambiado")
    actualizar_constante(js, capturas)
    comprobar_workspaces(js, capturas, os.path.dirname(copia))
    comprobar_copias(js, capturas, os.path.dirname(copia))
    cerrar(hwnd)


def desde_el_codigo(capturas):
    carpeta = os.path.realpath(tempfile.mkdtemp(prefix="extractj_humo_"))
    programa = os.path.join(carpeta, "programa")
    os.makedirs(programa)
    rutas.usar_carpeta(programa)
    original, copia = preparar(carpeta)

    apps, salir = [], os._exit

    class Vigilada(ventana.Ventana):
        def __init__(self):
            super().__init__()
            apps.append(self)

    def acabar(codigo):
        """ventana.main() acaba con os._exit: antes, se mira cómo ha ido."""
        comprobar("acaba bien", codigo == 0, f"código {codigo}")
        with open(os.path.join(programa, rutas.FICHERO_CONFIG), encoding="utf-8") as f:
            comprobar("al cerrar guarda dónde estaba la ventana", bool(json.load(f)["interfaz"]["ventana"]))
        shutil.rmtree(carpeta, ignore_errors=True)
        print(f"{len(fallos)} fallos", flush=True)
        salir(1 if fallos else 0)

    def correr():
        try:
            esperar(lambda: apps and apps[0]._web and apps[0]._hwnd, "la página no se pinta")
            guion(apps[0], capturas, original, copia)
        except Exception as error:
            traceback.print_exc()
            comprobar("el guion llega al final", False, repr(error))
            capturar(capturas, "codigo_fallo")
            salir(1)

    def cortar():
        capturar(capturas, "codigo_colgado")
        print("se ha quedado colgado", flush=True)
        salir(2)

    ventana.Ventana, os._exit = Vigilada, acabar
    threading.Thread(target=correr, daemon=True).start()
    reloj = threading.Timer(TOPE_S, cortar)
    reloj.daemon = True
    reloj.start()
    ventana.main()


# --------------------------------------------------------------------------- el .exe
def el_exe(capturas, exe):
    exe = os.path.abspath(exe)
    config = os.path.join(os.path.dirname(exe), rutas.FICHERO_CONFIG)
    if os.path.exists(config):
        sys.exit("Ese ExtractJ.exe ya se ha usado: tiene su config.json. No se toca.")
    import clr
    clr.AddReference("System.Drawing")
    from System.Drawing import Icon
    comprobar("ExtractJ.exe lleva el logo", es_el_logo(Icon.ExtractAssociatedIcon(exe)))
    proceso = subprocess.Popen([exe])
    try:
        hwnd = esperar(lambda: ventanas(f"{NOMBRE_APP} {VERSION}", proceso.pid),
                       "la ventana no sale")[0]
        comprobar("ExtractJ.exe se abre", True)
        time.sleep(3)
        capturar(capturas, "exe")
        cerrar(hwnd)
        comprobar("ExtractJ.exe se cierra bien", proceso.wait(ESPERA_S) == 0)
        comprobar("guarda su config.json al lado", os.path.exists(config))
    except (TimeoutError, subprocess.TimeoutExpired) as error:
        capturar(capturas, "exe_fallo")
        comprobar("ExtractJ.exe responde", False, repr(error))
        proceso.kill()
    finally:
        if os.path.exists(config):
            os.remove(config)
    sys.exit(1 if fallos else 0)


if __name__ == "__main__":
    if sys.argv[1] == "--dialogo":
        winapi.activar_dpi_por_monitor()
        manejar_dialogo(*sys.argv[2:])
        sys.exit()
    os.makedirs(sys.argv[1], exist_ok=True)
    winapi.activar_dpi_por_monitor()         # antes de medir o capturar nada
    if len(sys.argv) > 2:
        el_exe(sys.argv[1], sys.argv[2])
    else:
        desde_el_codigo(os.path.abspath(sys.argv[1]))
