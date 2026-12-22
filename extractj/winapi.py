"""
Todo lo que se pide a Windows, con ctypes y winreg: abrir y enseñar ficheros,
portapapeles, tema, monitores y la ventana. Lo de los monitores, el tema y la
barra de título viene de BarraJ (barraj/winapi.py).
"""

import ctypes
import os
import subprocess
import sys
import time
from ctypes import wintypes
from typing import NamedTuple

# Lo que Windows ejecutaria con 'Abrir'. Los scripts se abren para editarlos; los
# programas, ni eso.
EXTENSIONES_SCRIPT = {".js", ".jse", ".vbs", ".vbe", ".wsf", ".wsh", ".hta", ".bat",
                      ".cmd", ".ps1", ".psm1", ".py", ".pyw", ".sh", ".reg", ".inf"}
EXTENSIONES_PROGRAMA = {".exe", ".com", ".scr", ".pif", ".msi", ".msp", ".jar", ".cpl",
                        ".msc", ".lnk", ".url", ".application", ".appref-ms"}


def abrir_carpeta(ruta):
    """Abre una carpeta en el explorador del sistema. Devuelve True si va bien.

    En Windows basta con os.startfile, que es biblioteca estandar. Los otros
    dos casos estan por si algun dia esto se ejecuta fuera de Windows.
    """
    if not ruta or not os.path.isdir(ruta):
        return False
    try:
        if hasattr(os, "startfile"):          # Windows
            os.startfile(ruta)                # noqa: S606
        elif sys.platform == "darwin":        # macOS
            subprocess.Popen(["open", ruta])
        else:                                 # Linux y similares
            subprocess.Popen(["xdg-open", ruta])
        return True
    except (OSError, ValueError):
        return False


def mostrar_en_carpeta(ruta):
    """Abre el explorador con el fichero (o la carpeta) ya seleccionado."""
    if os.name == "nt" and os.path.exists(ruta):
        try:
            # Como texto y no como lista: explorer no entiende las comillas que
            # pone subprocess alrededor de '/select,...'. Y siempre sale con
            # codigo 1, asi que no hay nada que comprobar despues.
            subprocess.Popen('explorer /select,"%s"' % os.path.normpath(ruta))
            return True
        except OSError:
            pass
    return abrir_carpeta(os.path.dirname(ruta))


def abrir_ruta(ruta):
    """Abre un fichero con su programa, o una carpeta. True si va bien.

    Abrir es para LEER: un .js o un .bat con doble clic se ejecutan, asi que los
    scripts se abren para editar y los ejecutables solo se ensenan en su carpeta.
    """
    if os.path.isdir(ruta):
        return abrir_carpeta(ruta)
    if not os.path.isfile(ruta):
        return False
    extension = os.path.splitext(ruta)[1].lower()
    if extension in EXTENSIONES_PROGRAMA:
        return mostrar_en_carpeta(ruta)
    try:
        if not hasattr(os, "startfile"):
            subprocess.Popen(["open" if sys.platform == "darwin" else "xdg-open", ruta])
        elif extension in EXTENSIONES_SCRIPT:
            try:
                os.startfile(ruta, "edit")        # noqa: S606
            except OSError:
                subprocess.Popen(["notepad.exe", ruta])
        else:
            try:
                os.startfile(ruta)                # noqa: S606
            except OSError:
                # Sin programa asociado (.java, .jsp...): que Windows pregunte.
                subprocess.Popen('rundll32.exe shell32.dll,OpenAs_RunDLL %s' % ruta)
        return True
    except (OSError, ValueError):
        return False


# --------------------------------------------------------------------------
# Apariencia de Windows
# --------------------------------------------------------------------------
def _leer_registro(clave, nombre):
    """Un valor de HKEY_CURRENT_USER, o None si no se puede leer."""
    try:
        import winreg
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER, clave) as abierta:
            return winreg.QueryValueEx(abierta, nombre)[0]
    except (OSError, ImportError):
        return None


def tema_de_windows():
    """'oscuro' o 'claro' según Configuración > Personalización > Colores."""
    claro = _leer_registro(r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize",
                           "AppsUseLightTheme")
    return "oscuro" if claro == 0 else "claro"


def color_acento():
    """Color de acento elegido en Windows, o None si no se puede leer."""
    abgr = _leer_registro(r"Software\Microsoft\Windows\DWM", "AccentColor")
    if not isinstance(abgr, int):
        return None
    return "#{:02x}{:02x}{:02x}".format(abgr & 255, abgr >> 8 & 255, abgr >> 16 & 255)


# --------------------------------------------------------------------------
# Portapapeles
# --------------------------------------------------------------------------
CF_UNICODETEXT = 13
GMEM_MOVEABLE = 2


def copiar_texto(texto):
    """Pone un texto en el portapapeles. True si va bien."""
    user32, kernel32 = _dll("user32"), _dll("kernel32")
    kernel32.GlobalAlloc.restype = kernel32.GlobalLock.restype = ctypes.c_void_p
    kernel32.GlobalAlloc.argtypes = [wintypes.UINT, ctypes.c_size_t]
    kernel32.GlobalLock.argtypes = kernel32.GlobalUnlock.argtypes = [ctypes.c_void_p]
    kernel32.GlobalFree.argtypes = [ctypes.c_void_p]
    user32.SetClipboardData.argtypes = [wintypes.UINT, ctypes.c_void_p]
    user32.SetClipboardData.restype = ctypes.c_void_p
    user32.OpenClipboard.argtypes = [wintypes.HWND]

    datos = texto.encode("utf-16-le") + b"\0\0"
    for _ in range(10):              # otro programa lo puede tener abierto un instante
        if user32.OpenClipboard(None):
            break
        time.sleep(0.02)
    else:
        return False
    try:
        user32.EmptyClipboard()
        memoria = kernel32.GlobalAlloc(GMEM_MOVEABLE, len(datos))
        if not memoria:
            return False
        ctypes.memmove(kernel32.GlobalLock(memoria), datos, len(datos))
        kernel32.GlobalUnlock(memoria)
        if not user32.SetClipboardData(CF_UNICODETEXT, memoria):
            kernel32.GlobalFree(memoria)
            return False
        return True                  # desde aquí, la memoria es de Windows
    finally:
        user32.CloseClipboard()


# --------------------------------------------------------------------------
# Monitores y ventana. Las medidas son píxeles físicos.
# --------------------------------------------------------------------------
MONITORINFOF_PRIMARY = 1
SWP_NOSIZE, SWP_NOMOVE, SWP_NOZORDER = 0x0001, 0x0002, 0x0004
SWP_NOACTIVATE, SWP_FRAMECHANGED = 0x0010, 0x0020
SW_MAXIMIZE, SW_SHOWNOACTIVATE = 3, 4
MB_ICONWARNING = 0x30

_DLL = {}


def _dll(nombre):
    """Cada DLL, una sola vez. Al pedirla, y no al importar: así el módulo se
    puede importar en cualquier sistema."""
    if nombre not in _DLL:
        _DLL[nombre] = ctypes.WinDLL(nombre, use_last_error=True)
    return _DLL[nombre]


class Monitor(NamedTuple):
    limites: tuple                   # izquierda, arriba, derecha, abajo
    trabajo: tuple                   # sin la barra de tareas
    dpi: int = 96
    principal: bool = False

    @property
    def escala(self):
        return self.dpi / 96


class _MONITORINFO(ctypes.Structure):
    _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]


class _WINDOWPLACEMENT(ctypes.Structure):
    _fields_ = [("length", wintypes.UINT), ("flags", wintypes.UINT), ("showCmd", wintypes.UINT),
                ("ptMinPosition", wintypes.POINT), ("ptMaxPosition", wintypes.POINT),
                ("rcNormalPosition", wintypes.RECT)]


def _rect(r):
    return r.left, r.top, r.right, r.bottom


def monitores():
    """Los monitores conectados. Nunca vacía: en el peor caso, el principal."""
    user32 = _dll("user32")
    encontrados = []
    tipo = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HMONITOR, wintypes.HDC,
                              ctypes.POINTER(wintypes.RECT), wintypes.LPARAM)

    def uno(hmon, _hdc, _r, _dato):
        info = _MONITORINFO()
        info.cbSize = ctypes.sizeof(info)
        if user32.GetMonitorInfoW(wintypes.HMONITOR(hmon), ctypes.byref(info)):
            dpi_x, dpi_y = wintypes.UINT(96), wintypes.UINT(96)
            try:
                _dll("shcore").GetDpiForMonitor(wintypes.HMONITOR(hmon), 0,
                                                ctypes.byref(dpi_x), ctypes.byref(dpi_y))
            except (AttributeError, OSError):
                pass
            encontrados.append(Monitor(_rect(info.rcMonitor), _rect(info.rcWork),
                                       dpi_x.value or 96,
                                       bool(info.dwFlags & MONITORINFOF_PRIMARY)))
        return True

    user32.EnumDisplayMonitors(None, None, tipo(uno), 0)
    if not encontrados:
        entero = (0, 0, user32.GetSystemMetrics(0), user32.GetSystemMetrics(1))
        encontrados.append(Monitor(entero, entero, principal=True))
    return encontrados


def poner_identidad(identidad):
    """Botón propio en la barra de tareas: Windows agrupa por AppUserModelID, no por
    icono, y sin él ejecutada desde el código cuenta como Python. Antes de crear
    ventanas."""
    try:
        funcion = _dll("shell32").SetCurrentProcessExplicitAppUserModelID
        funcion.argtypes = [wintypes.LPCWSTR]
        funcion(identidad)
    except (AttributeError, OSError):
        pass                         # solo se pierde el botón propio


def activar_dpi_por_monitor():
    """Antes de crear ventanas: sin esto, Windows las agranda como una imagen."""
    try:
        if _dll("user32").SetProcessDpiAwarenessContext(ctypes.c_void_p(-4)):
            return
        _dll("shcore").SetProcessDpiAwareness(2)
    except (AttributeError, OSError):
        pass


def dpi_de_ventana(hwnd):
    return _dll("user32").GetDpiForWindow(wintypes.HWND(hwnd)) or 96


def mover_ventana(hwnd, x, y, ancho, alto):
    _dll("user32").SetWindowPos(wintypes.HWND(hwnd), None, x, y, ancho, alto,
                                SWP_NOZORDER | SWP_NOACTIVATE)


def maximizar(hwnd):
    _dll("user32").ShowWindow(wintypes.HWND(hwnd), SW_MAXIMIZE)


def mostrar_sin_activar(hwnd):
    """Para las pruebas: se ve, pero no quita el foco a lo que se esté usando."""
    _dll("user32").ShowWindow(wintypes.HWND(hwnd), SW_SHOWNOACTIVATE)


def geometria(hwnd):
    """(x, y, ancho, alto, maximizada) de la ventana sin maximizar ni minimizar."""
    user32, datos = _dll("user32"), _WINDOWPLACEMENT()
    datos.length = ctypes.sizeof(datos)
    hwnd = wintypes.HWND(hwnd)
    if not user32.GetWindowPlacement(hwnd, ctypes.byref(datos)):
        return None
    maximizada, rect = bool(user32.IsZoomed(hwnd)), datos.rcNormalPosition
    if not maximizada and not user32.IsIconic(hwnd):
        # rcNormalPosition descuenta una barra de tareas arriba o a la izquierda
        user32.GetWindowRect(hwnd, ctypes.byref(rect))
    izq, arriba, der, abajo = _rect(rect)
    return izq, arriba, der - izq, abajo - arriba, maximizada


def barra_titulo_oscura(hwnd, oscura):
    """Barra de título oscura o clara. El repintado del marco hace que se vea al
    momento y no al perder el foco."""
    valor, puesta = ctypes.c_int(1 if oscura else 0), ctypes.c_int(-1)
    try:
        _dll("dwmapi").DwmGetWindowAttribute(
            wintypes.HWND(hwnd), 20, ctypes.byref(puesta), ctypes.sizeof(puesta))
        if puesta.value == valor.value:
            return
        for atributo in (20, 19):    # 19 en compilaciones antiguas de Windows 10
            if _dll("dwmapi").DwmSetWindowAttribute(
                    wintypes.HWND(hwnd), atributo, ctypes.byref(valor), ctypes.sizeof(valor)) == 0:
                break
        _dll("user32").SetWindowPos(
            wintypes.HWND(hwnd), None, 0, 0, 0, 0,
            SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_NOACTIVATE | SWP_FRAMECHANGED)
    except (AttributeError, OSError):
        pass


def mensaje_error(titulo, texto):
    _dll("user32").MessageBoxW(None, texto, titulo, MB_ICONWARNING)
