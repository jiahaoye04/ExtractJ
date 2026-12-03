[Español](README.md) · **English**

# ExtractJ

![Version](https://img.shields.io/badge/version-2.2.0-2f7fd1)
![Python](https://img.shields.io/badge/python-3.8%2B-3776ab)
![Platform](https://img.shields.io/badge/platform-Windows%2010%20%7C%2011-555555)
![Dependencies](https://img.shields.io/badge/dependencies-none-2e8b57)

**Gather the files you need from any project into a single folder, keep them
up to date, and send your changes back where they belong.**

ExtractJ (*Extraer Ficheros* in its window) goes through one or more folders,
with or without their subfolders, and copies the files you care about into a
single place. You choose the file types for each folder, filter by name and
size, or take just a random sample. If you keep copies of files for
reference, ExtractJ updates them when the originals change. And if you edit
them in the copy, it sends them back to their original location without
overwriting anyone's work.

- Grab every `.java` file in a project in one go.
- Pull the `.jsp` and `.css` files containing `cocina` from three different
  folders.
- Take twenty random files from a huge directory to have a look.
- Bring your folder of reference classes up to date after a merge.
- Edit files in `CopiaJAVA` and send them back to their package with one
  button.

> **About the language:** ExtractJ's interface is in Spanish. This guide gives
> each button and option in Spanish, as you'll see it on screen, followed by
> its meaning in English.

> ### 🆕 What's new in 2.2 · “Back Home”
>
> **Send back to source**: files you change in the copies folder go back to
> their original location. ExtractJ knows what changed and on which side,
> never overwrites an original that was also edited, and everything can be
> undone. Plus: an **Include subfolders** checkbox per folder, **cancel** an
> extraction, and a **history with filters** and CSV export.
>
> [Read the release notes →](docs/notas-de-version/2.2.0.en.md)

---

## Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Getting started](#getting-started)
- [The window](#the-window)
- [Extensions](#extensions)
- [Filters](#filters)
- [Favorites](#favorites)
- [Recents and saved copies](#recents-and-saved-copies)
- [Update folder](#update-folder)
- [Send back to source](#send-back-to-source)
- [History](#history)
- [Light and dark theme](#light-and-dark-theme)
- [FAQ](#faq)
- [Your data](#your-data)
- [Versions](#versions)

---

## Requirements

- **Windows 10 or 11.**
- **Python 3.8 or later**, with `tkinter`, which comes with the official
  installer from [python.org](https://www.python.org/downloads/).

That's all: ExtractJ only uses Python's standard library.

---

## Installation

1. Download the repository: **Code → Download ZIP**, or
   `git clone https://github.com/jiahaoye04/ExtractJ.git`.
2. Keep these two together in the same folder:
   - `ExtraerFicheros.py`
   - `ExtraerFicheros.bat`
3. Double-click `ExtraerFicheros.bat`.

The first time, a `config.json` with your preferences is created next to the
program.

**If nothing happens when you open it**, edit the `.bat` in Notepad and put
the full path to your `pythonw.exe` on the `set "PYTHONW=..."` line.

### Updating to a new version

Replace `ExtraerFicheros.py` with the new one. Your `config.json` is kept, and
if it comes from an older version it's converted automatically at startup. The
header shows the installed version number.

---

## Getting started

Your first extraction, in four steps:

1. In **Carpetas de origen** (*Source folders*), pick a folder with the `...`
   button.
2. In the field next to it, type the extensions: `.java`. Empty extracts every
   type.
3. Check the **Destino** (*Destination*). Below it you'll see the folder that
   will be created, for example `CopiaJAVA`.
4. Press **Extraer ficheros** (*Extract files*).

When it finishes, the folder with everything copied opens (*Abrir la carpeta
al terminar*, *Open the folder when done*, on by default).

While copying, the button becomes **Cancelar extracción** (*Cancel
extraction*). If you press it, copying stops and the destination folder is
deleted, so nothing is left half-done.

---

## The window

- **Header:** installed version, theme, **Actualizar carpeta…** (*Update
  folder*), **Devolver al origen…** (*Send back to source*) and **Historial**
  (*History*). Below them, the global extension and the global name filter.
- **Left column:** the source folders and, underneath, *Recientes*
  (*Recents*).
- **Right column:** favorites.
- **Bottom:** the destination, the progress bar and the **Extract files**
  button, which always stays in view.

The window grows by itself up to 80 % of the screen height. Beyond that, each
section gets its own scroll bar, and the mouse wheel scrolls whichever one is
under the pointer.

### Source folders

- Each line is a folder with its extensions.
- **Incluir subcarpetas** (*Include subfolders*), checked by default, goes
  through every subfolder. Uncheck it to extract only the files directly
  inside that folder.
- **+ Añadir carpeta** (*Add folder*) adds a line; the `×` removes one and
  **Limpiar** (*Clear*) empties them all.
- Long paths are shown from the end, where the folder name that matters is.

### Destination folder

| What you extract                              | Folder created      |
|-----------------------------------------------|---------------------|
| A single extension on every line              | `CopiaJAVA`         |
| Several extensions                            | `CopiaMIXTO`        |
| Every line without an extension (all types)   | `CopiaTODO`         |
| A mix of lines with and without extensions    | `CopiaMIXTO`        |

With **Open the folder when done** checked, it opens in Explorer as soon as
you close the summary message.

---

## Extensions

- Separate them with spaces: `.java .jsp .css`.
- **An empty line extracts every type**, including files with no extension
  (`Makefile`, `LICENSE`).
- **Extensión global** (*Global extension*): whatever you type at the top is
  written into every line when you change it. Each line loses the previous
  global extension, gets the new one and keeps its own. With the global set to
  `.java` and a line with `.jsp .java`, changing the global to `.css` leaves
  that line with `.jsp .css`.
- The global **only applies when you change it**. Loading a favorite, adding a
  line or opening the program don't apply it. To spread it again, type a
  letter and delete it.
- Editing a line by hand never changes the global.
- If you type an unknown extension, the extraction doesn't start and you're
  told which line has the problem.

---

## Filters

### Global name filter

At the top, for all lines at once:

- **Inclusion** with its mode: *Contiene* (*Contains*), *Empieza por*
  (*Starts with*) or *Termina por* (*Ends with*).
- **Excluir** (*Exclude*): drops anything containing that word.

It's compared against the **name without the extension**, case-insensitive:
`holacocina.java` does pass *Ends with* `cocina`.

### Per-folder filters

Each line's **Filtros…** (*Filters*) button lets you set:

- **Minimum and maximum size**, in KB, with decimals (`1,5`).
- **Name contains**, for that folder only.
- **Random sample:** a fixed number of files or a percentage, picked at
  random among those that pass the other filters.

The summary appears in blue under the path, for example
`Filtros: <= 40 KB · 15 al azar` (*≤ 40 KB · 15 at random*).

If you put **the same folder on two lines with different filters**, it runs
two passes and files aren't repeated. That way you can take, say, 10 at random
plus every file under 3 KB.

---

## Favorites

A favorite is a **whole group**: a name and all its folders, with their
extensions, filters and subfolders checkbox. Pressing it loads them all at
once.

- **☆ Guardar favorito** (*Save favorite*) saves the current lines. It turns
  into **★ En favoritos** (*In favorites*) when what you see matches a saved
  one exactly; pressing it then removes it.
- The star only lights up if **folders, extensions, filters and subfolders**
  match.
- **Saving the same folders again overwrites** that favorite, offering you the
  previous name. With one folder more or less, it's a new favorite.
- **Buscar** (*Search*) filters favorites by name.
- **Sustituir al cargar** (*Replace on load*): off, pressing a favorite
  **adds** its folders to the ones you already have, so you can combine
  several. On, it replaces whatever is there.
- Hover over a favorite to see all its folders.

---

## Recents and saved copies

*Recientes* (*Recents*) shows your latest operations:

- **Extractions**, with a star to save them as a favorite. Pressing them loads
  their folders.
- **↻ Updates**, which reopen *Update folder* with that folder.

There's one row per set of folders: repeating an operation moves its row to
the top, without duplicating it.

### Saved copies

ExtractJ can **keep a copy of the files** from your latest operations:

| Setting                                  | What it does                                                                                 |
|------------------------------------------|----------------------------------------------------------------------------------------------|
| **Recordar** (*Remember*, 1–10)          | How many rows *Recents* has                                                                  |
| **Guardar ficheros de** (*Save files from*, 0–10) | How many of them keep a copy. Never more than *Remember*; at 0 nothing is saved     |
| **Copias en… / Cambiar…** (*Copies in… / Change…*) | Where they're stored. By default, `Extracciones guardadas` next to the program     |

- For an **extraction**, the copied files are saved. Button
  **Ver ficheros (N)** (*View files*).
- For an **update**, the replaced versions are saved. Button
  **Versiones viejas (N)** (*Old versions*).

Copies that are no longer needed **are deleted automatically**. For safety,
ExtractJ only deletes folders containing its own `_contenido_extractj.json`
file: it never touches a folder it didn't create.

---

## Update folder

*New in 2.1.* For when you keep copies of project files and they go stale.

1. Press **Actualizar carpeta…** (*Update folder*) in the header.
2. Under **Rutas de búsqueda** (*Search paths*), add where the originals are.
   For a Java project, the `src` folder; for JSP, CSS or JS, the web folder
   too.
3. Under **Carpeta a actualizar** (*Folder to update*), pick your folder with
   *Examinar…* (*Browse*). By default it suggests `ConstanteJAVA` inside the
   destination.
4. Press **Analizar** (*Analyze*), check the preview and press
   **Actualizar marcados** (*Update checked*).

### How it finds the originals

1. **Folder record:** if it was updated before, it goes straight there.
2. **`.java`, by its `package`:** `package com.example.app;` in `Class.java`
   → `src\com\example\app\Class.java`. Exact even with classes of the same
   name in other packages.
3. **By name**, for everything else and for Java files that moved package.
   `build`, `bin`, `target`, `.git` and the like are skipped.

### Preview

| State                                 | What it means                          | What you can do                      |
|---------------------------------------|----------------------------------------|--------------------------------------|
| **Cambiado** (Changed)                | The original differs from your copy    | Checked by default; click the box to uncheck |
| **Igual** (Same)                      | Already up to date                     | Nothing                              |
| **Varios candidatos** (Several candidates) | Several files have that name      | Double-click and pick the original   |
| **No encontrado** (Not found)         | Not in the search paths                | Double-click and point to it by hand |

**Content** is compared, not dates. Nothing is modified until you press
*Update checked*, and files that aren't found are never touched.

When updating, the folder stores each file's original in
`_origenes_extractj.json`, including those you picked by hand: next time
everything resolves instantly.

Only files directly inside the folder are checked, not those in its
subfolders.

---

## Send back to source

*New in 2.2.* For when you edit files in the copies folder and want to take
the changes back where they belong.

1. Press **Devolver al origen…** (*Send back to source*) in the header. It
   opens with your latest extraction's folder already listed; you can add more
   (*+ Añadir carpeta*, *Última extracción* / *Latest extraction*,
   *Carpeta Constante* / *Constant folder*).
2. Press **Analizar** (*Analyze*) and check the preview.
3. Press **Devolver marcados** (*Send back checked*).

### How it knows what changed

Every extraction leaves a record in the copies folder
(`_origenes_extractj.json`) with each file's original and its **fingerprint**:
what the content was when it was copied. By comparing the copy, the original
and that fingerprint, ExtractJ knows who changed what.

| State                                 | What happened                           | What's done                              |
|---------------------------------------|-----------------------------------------|------------------------------------------|
| **Cambiado** (Changed)                | Only the copy was edited                | Checked by default                       |
| **Conflicto** (Conflict)              | Both the copy and the original changed  | Unchecked; sent back only if you check it |
| **Sin referencia** (No reference)     | The folder has no record                | Unchecked; your call                     |
| **Cambió el original** (Original changed) | Only the original changed           | Nothing                                  |
| **Igual** (Same)                      | Copy and original match                 | Nothing                                  |
| **No registrado** (Not recorded)      | New or renamed file in the copy         | Ignored                                  |
| **No encontrado** (Not found)         | The original is no longer where it was  | Double-click to point to it by hand      |

*Marcar cambiados* (*Check changed*) only checks *Changed* files: conflicts
are checked one by one. Right before writing, ExtractJ makes sure nothing
changed since the analysis.

Folders from before 2.2 have no record: originals are searched for as in
*Update folder*, and everything that differs shows up as *No reference*.

### Undo

Before overwriting, the originals are stored in
`Extracciones guardadas\_devoluciones`. To undo: **History** → select the
send-back → **Deshacer devolución** (*Undo send-back*). If an original was
edited again afterwards, you're asked what to do.

Backups are kept for **the number of days and send-backs** you choose in the
window (by default, 7 days and 10 send-backs, whichever comes first).

### Before extracting again

The `Copia...` folder is emptied on every extraction. If it has changes that
haven't been sent back, or files that didn't come from the extraction,
ExtractJ warns you and offers **Devolver primero…** (*Send back first…*).

---

## History

The **Historial** (*History*) button lists your extractions, updates and
send-backs: date, time, type, number of files, source and destination. The
last 200 are kept.

- **Buscar** (*Search*), **Tipo** (*Type*) and **Desde / Hasta**
  (*From / To*, dates like `03/12/2026`, day/month/year) filter the list.
- **Exportar CSV…** (*Export CSV*) saves what you see, ready to open in Excel.
- **Deshacer devolución** (*Undo send-back*), with a send-back selected.

---

## Light and dark theme

The **Tema** (*Theme*) selector in the header has three options:

- **Sistema** (*System*, default): follows Windows, even if you change it
  while the program is open.
- **Claro** (*Light*) and **Oscuro** (*Dark*): force one.

The change is instant in every window, including the title bar on Windows 10
and 11. Message boxes and the folder picker belong to the system and follow
the Windows theme.

---

## FAQ

**Does ExtractJ modify my original files?**
Only if you ask it to with *Send back to source*, and only the files you
check, backing them up first so you can undo. Extracting is copying, never
moving, and *Update folder* only writes to the folder you choose.

**What happens to the `CopiaJAVA` folder if it already existed?**
It's emptied before every extraction, and you're asked for confirmation first.
If it has changes that haven't been sent back to source, the prompt tells you
and lets you send them back first.

**What if two files have the same name?**
The copy is flat, without subfolders: the second one is saved as
`Name_1.java`, the third as `Name_2.java`, and so on.

**My extension isn't valid.**
ExtractJ accepts a broad list of known types (code, documents, images, audio,
video, archives…). If one you need is missing, open an *issue*.

**It doesn't find any file.**
Check the filters: the message suggests whether one of them may be too
strict.

**Update folder says there are no search paths.**
Add at least one with *+ Añadir ruta* (*Add path*). For Java, the project's
`src` folder.

**Does it work outside Windows?**
It's designed for Windows. Being Python with `tkinter` it may start on other
systems, but it isn't tested there, and the system theme and the dark title
bar only work on Windows.

---

## Your data

Everything stays on your computer. ExtractJ doesn't connect to the internet.

| File                          | Where                         | What it stores                                                                                     |
|-------------------------------|-------------------------------|----------------------------------------------------------------------------------------------------|
| `config.json`                 | Next to the program           | Preferences, favorites, recents, history and search paths                                          |
| `Extracciones guardadas/`     | Next to the program, or where you choose | Copies of your latest operations                                                        |
| `_contenido_extractj.json`    | Inside each saved copy        | List of files and their source; authorizes automatic deletion                                      |
| `_origenes_extractj.json`     | In each extracted or updated folder | Each file's original and its fingerprint                                                     |
| `_devoluciones/`              | Inside `Extracciones guardadas` | Originals overwritten when sending back, so you can undo                                         |

If you delete `config.json`, ExtractJ goes back to factory settings; saved
copies stay in their folder until you delete them. None of these files is
uploaded to the repository: they're in `.gitignore`.

---

## Versions

| Version | Date        | Highlights                                                       |
|---------|-------------|------------------------------------------------------------------|
| **2.2.0** | 2026-12-03 | Send back to source, subfolders, cancel, filterable history · [notes](docs/notas-de-version/2.2.0.en.md) |
| 2.1.1   | 2026-11-23  | Favorites with the same folder repeated · [notes](docs/notas-de-version/2.1.1.en.md) |
| 2.1.0   | 2026-11-18  | Update folder · [notes](docs/notas-de-version/2.1.0.en.md)        |
| 2.0.1   | 2026-11-05  | Repository and README fixes                                      |
| 2.0.0   | 2026-10-29  | Per-folder filters, saved copies, dark mode, two columns         |
| 1.3.0   | 2026-09-18  | Several folders at once, name filter, group favorites            |
| 1.2.0   | 2026-09-02  | Resizable window, unlimited favorites, open when done            |
| 1.1.0   | 2026-07-21  | Favorites with name and extension                                |
| 1.0.0   | 2026-07-20  | First Python version                                             |

- [Full changelog](CHANGELOG.md) (Spanish)
- [Release notes](docs/notas-de-version/README.en.md)
- [Technical development notes](docs/NOTAS_TECNICAS.md) (Spanish)
