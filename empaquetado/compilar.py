"""
Compila ExtractJ.exe y lo deja en dist/ExtractJ-X.Y.Z-windows.zip. Viene de BarraJ
(empaquetado/compilar.py).

    python -m pip install -r empaquetado/requirements.txt
    python empaquetado/compilar.py
"""

import os
import shutil
import sys

RAIZ = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, RAIZ)

import PyInstaller.__main__  # noqa: E402
from PIL import Image, ImageDraw  # noqa: E402

from extractj.version import NOMBRE_APP, VERSION  # noqa: E402

BUILD = os.path.join(RAIZ, "build")
DIST = os.path.join(RAIZ, "dist")
AZUL, AZUL_OSCURO, BLANCO = "#2f7df0", "#1a56b8", "#ffffff"


def crear_icono(ruta: str) -> None:
    """Una carpeta de la que sale una flecha."""
    lado = 1024                             # se reduce: bordes suaves
    img = Image.new("RGBA", (lado, lado), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rounded_rectangle((40, 150, 520, 520), 80, fill=AZUL_OSCURO)      # la pestaña
    d.rounded_rectangle((40, 250, 984, 900), 90, fill=AZUL)
    d.rounded_rectangle((452, 360, 572, 640), 30, fill=BLANCO)
    d.polygon([(300, 570), (724, 570), (512, 800)], fill=BLANCO)
    img = img.resize((256, 256), Image.Resampling.LANCZOS)
    img.save(ruta, sizes=[(n, n) for n in (16, 20, 24, 32, 40, 48, 64, 256)])


def crear_datos_version(ruta: str) -> None:
    """Lo que enseña Windows en Propiedades → Detalles."""
    numeros = tuple(int(n) for n in VERSION.split(".")) + (0,)
    campos = {
        "ProductName": NOMBRE_APP, "FileDescription": NOMBRE_APP,
        "ProductVersion": VERSION, "FileVersion": VERSION,
        "InternalName": NOMBRE_APP, "OriginalFilename": f"{NOMBRE_APP}.exe",
    }
    cadenas = ", ".join(f"StringStruct({k!r}, {v!r})" for k, v in campos.items())
    with open(ruta, "w", encoding="utf-8") as f:
        f.write(
            f"VSVersionInfo(ffi=FixedFileInfo(filevers={numeros}, prodvers={numeros}), kids=["
            f"StringFileInfo([StringTable('0C0A04B0', [{cadenas}])]), "
            "VarFileInfo([VarStruct('Translation', [0x0C0A, 1200])])])"
        )


def main() -> None:
    os.makedirs(BUILD, exist_ok=True)
    icono, version = os.path.join(BUILD, "ExtractJ.ico"), os.path.join(BUILD, "version.txt")
    crear_icono(icono)
    crear_datos_version(version)
    # En modo carpeta: con --onefile arranca más lento y lo marcan algunos antivirus
    PyInstaller.__main__.run([
        os.path.join(RAIZ, "ExtractJ.pyw"),
        "--name", NOMBRE_APP, "--onedir", "--windowed", "--noconfirm", "--clean",
        "--icon", icono, "--version-file", version,
        "--paths", RAIZ, "--collect-data", "extractj",
        "--distpath", DIST, "--workpath", BUILD, "--specpath", BUILD,
    ])
    print(shutil.make_archive(
        os.path.join(DIST, f"{NOMBRE_APP}-{VERSION}-windows"), "zip", DIST, NOMBRE_APP
    ))


if __name__ == "__main__":
    main()
