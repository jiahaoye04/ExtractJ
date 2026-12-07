@echo off
rem Lanzador de ExtractJ. Debe estar junto a ExtractJ.pyw y la carpeta extractj
rem Si Python no esta en el PATH, cambia la ruta de abajo por la de tu pythonw.exe

set "PYTHONW={your_location}\Python\bin\pythonw.exe"

if exist "%PYTHONW%" (
    start "" "%PYTHONW%" "%~dp0ExtractJ.pyw"
) else (
    start "" pythonw "%~dp0ExtractJ.pyw"
)
