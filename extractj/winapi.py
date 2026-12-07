"""Abrir y enseñar ficheros con Windows."""

import os
import subprocess
import sys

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


def tema_de_windows():
    """'oscuro' o 'claro' segun Configuracion > Personalizacion > Colores.

    Lee AppsUseLightTheme del registro con winreg (biblioteca estandar).
    Fuera de Windows, o si la clave no existe, se asume claro.
    """
    if sys.platform != "win32":
        return "claro"
    try:
        import winreg
        clave = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Themes\Personalize")
        try:
            valor, _ = winreg.QueryValueEx(clave, "AppsUseLightTheme")
        finally:
            winreg.CloseKey(clave)
        return "claro" if valor else "oscuro"
    except (OSError, ImportError):
        return "claro"
