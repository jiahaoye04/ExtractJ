[Español](README.md) · **English**

<img src="docs/img/logo.png" alt="" width="128" height="128">

# ExtractJ

![Version](https://img.shields.io/badge/version-4.4.0-2f7fd1)
![Python](https://img.shields.io/badge/python-3.11%2B-3776ab)
![Platform](https://img.shields.io/badge/platform-Windows%2011-555555)
![Dependencies](https://img.shields.io/badge/dependencies-pywebview-2e8b57)

**Gather the files you need from any project into a single folder, keep them
up to date, and send your changes back where they belong.**

ExtractJ (formerly *Extraer Ficheros*) goes through one or more folders,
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

![The Extraer (Extract) section, with two source folders, favorites and recent extractions](docs/capturas/extraer.png)

> **About the language:** ExtractJ's interface is in Spanish. This guide gives
> each button and option in Spanish, as you'll see it on screen, followed by
> its meaning in English.

> ### 🆕 What's new in 4.4 · “Two Columns”
>
> *Send back* and *Update* now use two columns: [**the list on the left and the differences
> on the right**](#line-by-line-differences), full height and in a single text. If you edited
> the same file in two folders, [**you choose which one goes
> back**](#several-copies-of-the-same-file) right in the list, and the other stays as it was.
> And files created when sending back now say **Creado** (*Created*).
>
> [Read the release notes →](docs/notas-de-version/4.4.0.en.md) ·
> [What's new in 4.3 →](docs/notas-de-version/4.3.0.en.md)

---

## Contents

- [Requirements](#requirements)
- [Installation](#installation)
- [Getting started](#getting-started)
- [The window](#the-window)
- [Extract](#extract)
- [Extensions](#extensions)
- [Filters](#filters)
- [Favorites](#favorites)
- [Workspaces](#workspaces)
- [Recents and saved copies](#recents-and-saved-copies)
- [Update folder](#update-folder)
- [Send back to source](#send-back-to-source)
- [Line-by-line differences](#line-by-line-differences)
- [History](#history)
- [Keyboard shortcuts](#keyboard-shortcuts)
- [Themes](#themes)
- [Settings](#settings)
- [FAQ](#faq)
- [If something goes wrong](#if-something-goes-wrong)
- [Your data](#your-data)
- [Versions](#versions)

---

## Requirements

**Windows 11.** Nothing else, if you use `ExtractJ.exe`.

The window uses Microsoft Edge WebView2, which comes with Windows 11. On Windows 10
you may have to
[install it](https://developer.microsoft.com/microsoft-edge/webview2/); ExtractJ
isn't tested there.

To run it from source you also need **Python 3.11 or later**, from the official
installer at [python.org](https://www.python.org/downloads/), and one library:

```
python -m pip install pywebview
```

---

## Installation

1. Download `ExtractJ-X.Y.Z-windows.zip` from the
   [latest release](https://github.com/jiahaoye04/ExtractJ/releases/latest).
2. Unzip it where it's going to stay, in a folder you can write to: your data is
   stored there too. `ExtractJ.exe` needs the `_internal` folder next to it.
3. Double-click `ExtractJ.exe`.

> **“Windows protected your PC”.** It may show up the first time, because the
> executable isn't signed. Press **More info → Run anyway**.

### From source

1. Download the repository: **Code → Download ZIP**, or
   `git clone https://github.com/jiahaoye04/ExtractJ.git`.
2. Keep `ExtractJ.bat`, `ExtractJ.pyw` and the `extractj` folder together.
3. Double-click `ExtractJ.bat`.

**If nothing happens when you open it**, see
[If something goes wrong](#if-something-goes-wrong).

### Updating to a new version

Your data is next to the program, in `config.json` and `Extracciones guardadas`.
Close ExtractJ and:

- **With `ExtractJ.exe`:** replace `ExtractJ.exe` and the `_internal` folder with the
  new ones.
- **From source:** `git pull`, or replace `ExtractJ.bat`, `ExtractJ.pyw` and the
  `extractj` folder.
- **If you're coming from 3.0 or earlier** and put 4.0 in a different folder, copy
  your `config.json` there (and `Extracciones guardadas`, if it's next to the
  program). `ExtraerFicheros.py` and `ExtraerFicheros.bat` are no longer needed:
  shortcuts have to point to `ExtractJ.bat` or `ExtractJ.exe`.

Settings from earlier versions are converted automatically at startup. The installed
version is shown at the bottom left.

---

## Getting started

Your first extraction, in four steps:

1. In **Carpetas de origen** (*Source folders*), pick a folder with the
   folder button.
2. In the field next to it, type the extensions: `.java`. Empty extracts every
   type.
3. Check the **Destino** (*Destination*). Below it you'll see the folder that
   will be created, for example `CopiaJAVA`.
4. Press **Extraer ficheros** (*Extract files*).

When it finishes, the folder with everything copied opens (*Abrir la carpeta
al terminar*, *Open the folder when done*, on by default).

While copying, the button becomes **Cancelar extracción** (*Cancel
extraction*). If you press it, copying stops and the destination folder is
deleted, so nothing is left half-done. If the folder already existed, it isn't
deleted: it goes back to how it was.

---

## The window

On the left, the menu with the sections: **Extraer** (*Extract*), **Devolver al
origen** (*Send back to source*), **Actualizar carpeta** (*Update folder*),
**Historial** (*History*) and, at the bottom, **Ajustes** (*Settings*). In a narrow
window, only the icons are left.

- Each section stays **as you left it** when you move to another.
- When a section takes you to another one (for example, the mark on a recent to *Send
  back to source*), **← Volver** (*Back*) appears at the top. `Esc` and `Alt+←` work
  too.
- If you leave a section while it's analyzing, the analysis is cancelled. You can't
  switch sections during an extraction.
- ExtractJ remembers the size and position of the window.

---

## Extract

- **Top:** the global extension and the global name filter.
- **Center:** the source folders and, underneath, *Recientes* (*Recents*).
- **Right:** favorites.
- **Bottom:** the destination, the progress and the **Extract files** button, always
  in view.

### Source folders

- Each line is a folder with its extensions.
- **Incluir subcarpetas** (*Include subfolders*), checked by default, goes
  through every subfolder. Uncheck it to extract only the files directly
  inside that folder.
- **Añadir carpeta** (*Add folder*) adds a line; the `×` removes one and
  **Limpiar** (*Clear*) empties them all.
- Long paths are shown from the end, where the folder name that matters is.

### Destination folder

| What you extract                              | Folder created      |
|-----------------------------------------------|---------------------|
| A single extension on every line              | `CopiaJAVA`         |
| Several extensions                            | `CopiaMIXTO`        |
| Every line without an extension (all types)   | `CopiaTODO`         |
| A mix of lines with and without extensions    | `CopiaMIXTO`        |

If you'd rather use another name, type it in **Nombre de carpeta** (*Folder
name*). `{EXT}` is replaced by `JAVA`, `MIXTO` or `TODO`: `Constante{EXT}` gives
`ConstanteJAVA`. `{WS}` is replaced by the [workspace](#workspaces). Left empty, the
automatic name from the table is used.

Next to *Destino* you choose where the files go:

- **Crear carpeta dentro** (*Create a folder inside*, default): into a new folder inside
  the one you chose. If that one already has the name of the folder about to be created,
  it's used as is: you never get `abc\abc`.
- **Usar esta carpeta** (*Use this folder*): straight into the folder you chose. It
  counts as yours: it's never emptied, unless ExtractJ had already created it in another
  extraction.

The final path is always shown below. If the destination folder doesn't exist but its
parent does, ExtractJ offers to create it.

With **Open the folder when done** on, it opens in Explorer as soon as
you close the summary message.

### If the folder already exists

Below the destination you can see what's going to happen:

- **ExtractJ created it:** it's emptied before copying, after asking you.
- **It already existed:** files are copied on top and **nothing is deleted**.
  Identical files are skipped. If a name matches a different file, ExtractJ shows
  you the date and size of both and you choose: *Sustituir* (*Replace*),
  *Mantener el existente* (*Keep the existing one*) or *Cancelar extracción*
  (*Cancel extraction*), for that file or for all the remaining ones.

Replaced files are stored in `Extracciones guardadas\_sustituidos`. To see them:
**History** → right-click the extraction → **Ver las versiones sustituidas**
(*View the replaced versions*).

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

The summary appears highlighted under the path.

If you put **the same folder on two lines with different filters**, it runs
two passes and files aren't repeated. That way you can take, say, 10 at random
plus every file under 3 KB.

---

## Favorites

A favorite is a **whole group**: a name and all its folders, with their
extensions, filters and subfolders checkbox, plus the destination folder name.
Pressing it loads everything at once. With *Usar esta carpeta*, it saves which folder
too.

- **☆ Guardar favorito** (*Save favorite*) saves the current lines. It turns
  into **★ En favoritos** (*In favorites*) when what you see matches a saved
  one exactly; pressing it then removes it.
- The star only lights up if **folders, extensions, filters, subfolders and
  folder name** match.
- **Saving the same folders again overwrites** that favorite, offering you the
  previous name. With one folder more or less, it's a new favorite.
- **Buscar** (*Search*) filters favorites by name.
- **Sustituir al cargar** (*Replace on load*): off, pressing a favorite
  **adds** its folders to the ones you already have, so you can combine
  several. On, it replaces whatever is there.
- Hover over a favorite to see all its folders.

---

## Workspaces

*New in 4.2.* For when you work on several branches at once, each in its own folder. A
**workspace** is each of those folders. With git, you create them like this:

```
cd C:\Proyectos\tienda
git worktree add ..\tienda-cupones cupones
```

There's nothing to set up: as soon as a favorite, a recent or a search folder is in that
repository, ExtractJ finds its worktrees. With two or more, the **selector** appears at
the top of the menu, with the name and branch of the active one. ExtractJ doesn't run
git: it only reads its files.

When you switch workspace:

- **Favorites work in all of them.** They load with the active one's folders.
- **Whatever is in *Extraer* moves to it**, with its extensions and filters. If a folder
  doesn't exist there, the line stays and says so: “No existe en tienda-cupones” (*Doesn't
  exist in tienda-cupones*).
- ***Update folder* looks for the originals in it.**

Each project has its own active workspace: switching one doesn't touch your other
repositories. If you type a folder from another workspace by hand, that's the one
extracted, with a note telling you.

### A copies folder for each one

The main one uses the usual names. In the others, the automatic folder carries the
workspace's name: `CopiaJAVA` and `CopiaJAVA-tienda-cupones`. In a name of your own, use
`{WS}`: `Revision{EXT}-{WS}` gives `RevisionJAVA-tienda-cupones`, and `RevisionJAVA` in
the main one.

If the destination folder has copies from another workspace, ExtractJ suggests a
different one before touching anything.

### Sending back with workspaces

**Each copy goes back to the workspace it came from**, whichever is active. If there are
copies from another one, a **Devolver a** (*Send back to*) switch appears: *su workspace*
(*its workspace*) or *el activo* (*the active one*). With the active one, everything is
compared again against that branch; anything different there shows up as *Conflict* and
isn't checked for you. What you send back becomes the active one's, and *Undo* puts it
back as it was.

If you've deleted the worktree, its copies show up as **Su workspace ya no existe** (*Its
workspace no longer exists*). No folder is created in its old path: you can send them to
the active one.

### Separate clones and names

In **Ajustes → Workspaces**, **Añadir workspace…** (*Add workspace*) adds a clone that
isn't a worktree. You can also rename each one there; by default, it's the name of its
folder.

---

## Recents and saved copies

*Recientes* (*Recents*) shows your latest operations:

- **Extractions**, with a star to save them as a favorite. Pressing them loads
  their folders.
- **Updates**, which reopen *Update folder* with that folder.

There's one row per set of folders: repeating an operation moves its row to
the top, without duplicating it.

The pencil mark with a **3** means that row's folder has three changed files not yet
sent back. Press it to open *Send back to source* with that folder.

### Saved copies

ExtractJ can **keep a copy of the files** from your latest operations:

| In *Ajustes* (*Settings*)                | What it does                                                                                 |
|------------------------------------------|----------------------------------------------------------------------------------------------|
| **Extracciones recientes** (*Recent extractions*, 1–10) | How many rows *Recents* has                                                   |
| **Guardar los ficheros de las últimas** (*Save the files from the latest*, 0–10) | How many of them keep a copy. Never more than recents; at 0, none |
| **Carpeta de las copias** (*Copies folder*) | Where they're stored. By default, `Extracciones guardadas` next to the program            |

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

1. In **Ajustes → Búsqueda de originales** (*Settings → Search for originals*), add
   where the originals are. For a Java project, the `src` folder; for JSP, CSS or JS,
   the web folder too. You only need to do it once.
2. In **Actualizar carpeta** (*Update folder*), the list starts with your Constant
   folder (`ConstanteJAVA` inside the destination, or the one set in *Settings*). Use
   **Añadir** (*Add*) for more.
3. Press **Analizar** (*Analyze*), check the preview and press **Actualizar
   marcados** (*Update checked*).

Each folder in the list has a **checkbox**: only the checked ones are analysed and
updated, and the unchecked ones stay in the list for later. The list is saved. With
several folders, the table shows which one each file belongs to.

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
| **No encontrado** (Not found)         | Not in the search folders              | Double-click and point to it by hand, or ignore it |
| **Ignorado** (Ignored)                | A problem you chose to ignore          | Nothing                              |

**Content** is compared, not dates. Nothing is modified until you press
*Update checked*, and files that aren't found are never touched.

*Changed* can also be a copy you've edited and not sent back. If you check one, ExtractJ
tells you before replacing it.

When updating, the folder stores each file's original in
`_origenes_extractj.json`, including those you picked by hand: next time
everything resolves instantly. If every checked folder has that record, you don't need to
say where to search.

Only files directly inside the folder are checked, not those in its
subfolders.

### Ignoring when updating

*New in 4.3.* Anything under *Problemas* (*Problems*) that you don't want to see again can
be ignored with **right click → Ignorar** (*Ignore*) or the **Ignorar** button, one or
several at once. It's remembered for next time.

Each screen has its own list: ignoring a file here doesn't hide it in *Send back to
source*, or the other way round.

### Outdated Constant folder notice

*New in 4.3.* On startup, ExtractJ checks whether the originals of your Constant folder
have changed. If they have, a strip appears in *Extract*: “5 ficheros de ConstanteJAVA han
cambiado en el origen” (*5 files in ConstanteJAVA have changed in the source*).
**Actualizar** (*Update*) takes you to the preview, already analyzed.

- With [workspaces](#workspaces), it checks the active one's originals.
- It checks again when you switch workspaces, when you extract, send back or update, and
  when you return to the window, every 5 minutes at most.
- If you close the strip, it doesn't come back until something else changes.
- An original that no longer exists doesn't count. Neither does anything your copy already
  matches.

---

## Send back to source

*New in 2.2.* For when you edit files in the copies folder and want to take
the changes back where they belong.

1. Go to **Devolver al origen** (*Send back to source*). The first time, it opens
   with your latest extraction's folder already listed. **Añadir** (*Add*) brings in
   others: the *Última extracción* (*Latest extraction*), your *Carpeta Constante*
   (*Constant folder*) or any folder you pick.
2. Press **Analizar** (*Analyze*) and check the preview.
3. Press **Devolver marcados** (*Send back checked*).

The folder list is saved, and each folder has a **checkbox**: unchecked ones stay
listed but aren't analysed or sent back. Coming from a recent entry, that folder
becomes the only one checked.

![Send back to source, with the file table and the differences of one of the files](docs/capturas/devolver.png)

### How it knows what changed

Every extraction leaves a record in the copies folder
(`_origenes_extractj.json`) with each file's original and its **fingerprint**:
what the content was when it was copied. By comparing the copy, the original
and that fingerprint, ExtractJ knows who changed what.

| State                                 | What happened                           | What's done                              |
|---------------------------------------|-----------------------------------------|------------------------------------------|
| **Cambiado** (Changed)                | Only the copy was edited                | Checked by default                       |
| **Conflicto** (Conflict)              | Both the copy and the original changed  | Unchecked; sent back only if you check it |
| **Sin referencia** (No reference)     | It isn't known how it was when extracted | Unchecked; your call                    |
| **Cambió el original** (Original changed) | Only the original changed           | Nothing                                  |
| **Igual** (Same)                      | Copy and original match                 | Nothing                                  |
| **No está en el origen** (Not in the source) | It doesn't exist in the source, but where it goes is known | Unchecked; check it to create it (see below) |
| **No registrado** (Not recorded)      | New or renamed file with no known place | Double-click to choose its folder, or ignore it |
| **No encontrado** (Not found)         | The original can't be found             | Double-click to point to it by hand      |
| **Ignorado** (Ignored)                | A problem you chose to ignore           | Nothing                                  |
| **Solo cambia el formato** (Only the format changes) | Same text; the encoding or line endings differ | Nothing            |
| **Su workspace ya no existe** (Its workspace no longer exists) | Its worktree was deleted | Switch to *the active one* or pick the original by hand |
| **No elegida** (Not chosen)           | Another copy of the same file was sent back | Nothing (see below)                  |
| **Devuelto** (Sent back)              | It has just been sent back              | See what changed, or undo it             |
| **Creado** (Created)                  | It wasn't in the source and has just been created | Same                           |

*Marcar cambiados* (*Check changed*) only checks *Changed* files: conflicts
and files to be created are checked one by one. Right before writing, ExtractJ
makes sure nothing changed since the analysis.

### Several copies of the same file

*New in 4.4.* If you edited the same file in two copies folders, only one fits in the
original. They show up together, “Cupon.java · 2 copias, elige una” (*2 copies, choose one*),
each with its folder and the date you edited it. It works for three or more, too.

- **None is chosen to begin with.** Choosing one clears the others; click it again to go back
  to none. *Marcar cambiados* (*Check changed*) doesn't choose for you.
- With one selected, a switch above the differences compares it **con el original** (*with the
  original*) or **con la otra copia** (*with the other copy*).
- If you send back without choosing, everything else goes, and the summary tells you what's
  still pending.
- If the copies are identical, or would leave the original the same, there's nothing to choose.

Once the chosen one is sent back, the others become **No elegida** (*Not chosen*), under *Sin
cambios* (*No changes*), and stop asking for attention. ExtractJ **doesn't touch or delete
them**: that work isn't in the source, so you're still warned before their folder is emptied or
they're replaced. If you edit them, they count again. So they do with a right click → **Volver
a tener en cuenta** (*Take into account again*), or if you undo the send-back.

### Encoding and line endings

*New in 4.2.* Your editor may save the copy as UTF-8 or with other line endings. When you
send it back, the original **keeps its own**, and the copy ends up identical to it:

| The original                             | What's written                                          |
|------------------------------------------|---------------------------------------------------------|
| UTF-8, with or without BOM               | UTF-8, same as it was                                   |
| Windows-1252                             | Windows-1252                                            |
| Windows-1252, and the copy has a character that doesn't fit (`→`) | You're shown it and choose: send it back as UTF-8 or skip it |
| Only unaccented characters (ASCII)       | The one the file declares; if it declares none, the copy's |
| All line endings CRLF, or all LF         | The original's                                          |
| Mixed line endings, or none              | The copy's                                              |
| Binary or over 2 MB                      | The copy, as is                                         |

If in the copy you change the encoding **declared by the file itself** (`encoding` in an
XML, `pageEncoding` in a JSP, `charset` in an HTML or `@charset` in a CSS), ExtractJ takes
it that you want to change it: the original is written in the new one, even if your editor
saved the copy in another.

You can turn this off in **Ajustes → Devolver al origen** (*Settings → Send back to
source*); files are then copied as is.

### What isn't in the source

*New in 4.1.* A file in the copy shows up as **No está en el origen** when it
doesn't exist in the source but ExtractJ knows where it would go: where it was, if
it came from the extraction and someone deleted it; its search folder plus its
`package`, for a new `.java`; or the folder you pick with **Elegir carpeta…**
(*Choose folder*). Check it and sending back creates it there.

With **several selected**, the button becomes **Elegir carpeta para 5…** (*Choose folder
for 5*) and you pick it just once. Any file that already exists there is compared; the rest
show up as *Not in the source*. Nothing is created until you send back. Files that already
have an original, or several to choose from, are skipped, and ExtractJ tells you which.

If folders have to be created for the path to match, ExtractJ shows them first and
creates nothing without your permission. You can send back just the rest. Undoing
deletes the created file, and its folders too if they're left empty.

### Ignore

Anything under *Problemas* (*Problems*) that you don't want to send back can be
ignored with **right click → Ignorar** (*Ignore*) or the **Ignorar** button. It
moves to *Sin cambios* (*No changes*) and **is remembered in future extractions**.
Stop ignoring it with a right click, by choosing an original or a folder for it, or in
**Ajustes → Ficheros ignorados** (*Settings → Ignored files*).

Folders from before 2.2 have no record: originals are searched for as in
*Update folder*, and everything that differs shows up as *No reference*.

### Git branch

Extracting notes the branch the repository is on. If it's on a different one when
you send back, a strip tells you (“Extrajiste en «feature/x» y ahora el repo está
en «master»”, *You extracted on 'feature/x' and the repo is now on 'master'*) and
you're asked to confirm before anything is written. ExtractJ doesn't run git: it
only reads which branch you're on.

### See what you sent back

*New in 4.3.* Once files are sent back, the table moves by itself to the *Devueltos*
(*Sent back*) tab, with the first file selected. The panel compares **the original as it
was** (*Antes*) with **the original as it is now** (*Ahora*).

- You only see the changed lines and three around them. Everything else is folded into one
  line, “··· 124 líneas iguales ···” (*124 identical lines*), which unfolds when you click
  it.
- A file created when sending back shows up as **Creado** (*Created*), in full, as new.
- *Antes* comes from the backup. If it has already been deleted, ExtractJ tells you.

### Undo

Before overwriting, the originals are stored in
`Extracciones guardadas\_devoluciones`. To undo: **History** → select the
send-back → **Deshacer devolución** (*Undo send-back*). If an original was
edited again afterwards, you're asked what to do.

Backups are kept for **the number of days and copies** you choose in
**Ajustes → Copias de seguridad** (*Settings → Backups*; by default, 7 days and 10
send-backs, whichever comes first). The same limit
applies to files replaced when extracting on top of a folder.

### Before extracting again

Folders created by ExtractJ are emptied on every extraction. If they have changes
that haven't been sent back, copies you didn't choose, or files that didn't come from the
extraction, ExtractJ warns you and offers **Devolver primero…** (*Send back first…*).

---

## Line-by-line differences

In *Send back to source* and *Update folder*, select a file in the list and you'll see what
changes to its right, highlighted within each line too.

- **En línea** (*Inline*, the default) is a single text: what goes away, in red with a `−`;
  below it, what comes in, in green with a `+`. **Lado a lado** (*Side by side*) puts the
  original on the left and your copy on the right. The last one you used is remembered, and
  it's the same on both screens.
- **Ignorar espacios** (*Ignore whitespace*) is checked by default, and covers line endings
  too. If nothing else changes, the panel tells you so.
- In a **conflict** you choose what to compare: the copy with the current
  original, *Lo que cambiaste tú* (*What you changed*) or *Lo que cambió el
  original* (*What the original changed*). The last two need the starting text,
  which extractions store since 3.0.
- `Alt+↓` and `Alt+↑` go to the next and previous change.
- **Drag the bar between the list and the differences** to resize, or use the arrow keys.
  Double-click it to reset. **Diferencias** (*Differences*) folds the panel and leaves the full
  width to the list.
- In a narrow window, the differences move below the list.
- You can select and copy text: without numbers or signs and, side by side, without mixing one
  side with the other.
- Binary files aren't compared, and files over 2 MB only if you press *Comparar
  igualmente* (*Compare anyway*).

### The list

- **Each file takes two lines**: its name and state; below, its original's folder and, when
  there are copies from several folders, its own. Hover to see the full paths. If you make the
  list wide enough, the columns come back.
- **To sort**, press **Por estado** (*By state*) and choose; choosing the same one again
  reverses it. With columns, click their header. *Estado* (*State*) is sorted by importance:
  conflicts first.
- **Tabs:** *Todos* (*All*), *Marcados* (*Checked*), *Para devolver* / *Para
  actualizar* (*To send back* / *To update*), *Devueltos* / *Actualizados* (*Sent
  back* / *Updated*), *Sin cambios* (*No changes*) and *Problemas* (*Problems*).
- *Marcar cambiados* (*Check changed*) and *Ninguno* (*None*) act on what you see.
  *Send back checked* and *Update checked* act on every checked file, visible or
  not.
- **Right-click** a row to open the copy or the original, show them in their
  folder or copy their path. Also in *View files* and *History*. *Open* never runs
  a script or a program. In *Send back* and *Update*, also **Ignorar** (*Ignore*) and
  **Dejar de ignorar** (*Stop ignoring*).
- **Multiple selection**: `Ctrl`+click, `Shift`+click, `Shift`+arrows and `Ctrl+A`. It's
  for ignoring several at once and, in *Send back*, for choosing the same folder for them.
  It doesn't check anything for sending back or updating.

---

## History

The **Historial** (*History*) section lists your extractions, updates and
send-backs: date, time, type, number of files, git branch, source and
destination. The last 200 are kept.

- **Buscar** (*Search*), **Tipo** (*Type*) and **Desde / Hasta**
  (*From / To*, dates like `03/12/2026`, day/month/year) filter the list. Searching ignores
  case and accents.
- **Exportar CSV…** (*Export CSV*) saves what you see, ready to open in Excel.
- **Deshacer devolución** (*Undo send-back*), with a send-back selected.

---

## Keyboard shortcuts

| Shortcut         | What it does                 | Where                         |
|------------------|------------------------------|-------------------------------|
| `Ctrl+Enter`     | Extract                      | Extract                       |
| `Ctrl+H`         | History                      | Everywhere                    |
| `Ctrl+D`         | Send back to source          | Everywhere                    |
| `Ctrl+U`         | Update folder                | Everywhere                    |
| `Esc`, `Alt+←`   | Back                         | Wherever **← Volver** shows   |
| `Alt+↓`, `Alt+↑` | Next or previous change      | Send back and Update          |
| `Space`          | Check, uncheck or choose the copy | Send back and Update          |
| `Enter`          | Pick the original            | Send back and Update          |

With a message open or during an extraction, shortcuts do nothing.

---

## Themes

In **Ajustes → Apariencia** (*Settings → Appearance*):

- **Sistema** (*System*, default): light or dark, following Windows, even if you
  change it while the program is open.
- **Claro** (*Light*), **Oscuro** (*Dark*), **Medianoche** (*Midnight*), **Sakura**,
  **Bosque** (*Forest*), **Terminal**, **Café** (*Coffee*) and **Alto contraste**
  (*High contrast*).
- **Mi tema** (*My theme*): pick a color, use the Windows one (**Desde Windows**,
  *From Windows*) or press **Sorpréndeme** (*Surprise me*). The other colors are
  worked out so that everything stays readable.

![The Sakura, Forest, Coffee and Terminal themes](docs/capturas/temas.png)

The change is instant, title bar included. The dialogs for picking folders and files
belong to Windows and follow its theme.

---

## Settings

Everything you set up once is in **Ajustes** (*Settings*), and each change is saved
right away:

- **Tema** (*Theme*).
- **Recientes y copias guardadas** (*Recents and saved copies*): how many and where.
- **Copias de seguridad** (*Backups*): how long files overwritten when sending back
  or extracting on top are kept.
- **Devolver al origen** (*Send back to source*): keep the original's encoding and line
  endings.
- **Workspaces**: names and separate clones.
- **Ficheros ignorados** (*Ignored files*): the ones that don't show up under
  *Problems* when sending back or updating, and which screen each belongs to. Stop ignoring
  them one by one or all at once.
- **Búsqueda de originales** (*Search for originals*): the folders *Update folder*
  searches.
- **Carpeta Constante** (*Constant folder*): the one *Update folder* suggests.

If lowering a limit deletes saved copies, ExtractJ asks you first.

---

## FAQ

**Does ExtractJ modify my original files?**
Only if you ask it to with *Send back to source*, and only the files you
check, backing them up first so you can undo. Extracting is copying, never
moving, and *Update folder* only writes to the folder you choose.

**What happens to the destination folder if it already existed?**
If ExtractJ created it, it's emptied before every extraction, after asking you. If
it has changes that haven't been sent back to source, the prompt tells you and
lets you send them back first. If you had made it yourself, nothing is deleted:
files are copied on top and you're asked about matching names.

**Can I extract straight into my `ConstanteJAVA`?**
Yes. Choose the folder that contains it as *Destino* and type `ConstanteJAVA` (or
`Constante{EXT}`) in *Nombre de carpeta*. It won't be emptied, this time or the
next ones.

**What if two files have the same name?**
The copy is flat, without subfolders: the second one is saved as
`Name_1.java`, the third as `Name_2.java`, and so on.

**My extension isn't valid.**
ExtractJ accepts a broad list of known types (code, documents, images, audio,
video, archives…). If one you need is missing, open an *issue*.

**It doesn't find any file.**
Check the filters: the message suggests whether one of them may be too
strict.

**Update folder says there's nowhere to search for the originals.**
Add at least one folder in **Ajustes → Búsqueda de originales** (*Settings → Search
for originals*). For Java, the project's `src` folder.

**Does it work outside Windows?**
No: the window and several actions are Windows-only.

---

## If something goes wrong

- **Nothing happens when you open `ExtractJ.bat`.** It can't find Python. Edit the
  `.bat` in Notepad and put the full path to your `pythonw.exe` on the
  `set "PYTHONW=..."` line.
- **“Falta la librería pywebview”** (*The pywebview library is missing*). Install it
  with `python -m pip install pywebview`, using the same Python as the `.bat`.
- **“ExtractJ necesita Microsoft Edge WebView2”** (*ExtractJ needs Microsoft Edge
  WebView2*). Install it from
  [Microsoft's page](https://developer.microsoft.com/microsoft-edge/webview2/).
- **To see the full error**, run `python ExtractJ.pyw` in a console, from the
  program's folder.
- **If `config.json` can't be read**, ExtractJ sets it aside as
  `config.estropeado.json` and starts from scratch, without deleting it.

---

## Your data

Everything stays on your computer. ExtractJ doesn't connect to the internet.

| File                          | Where                         | What it stores                                                                                     |
|-------------------------------|-------------------------------|----------------------------------------------------------------------------------------------------|
| `config.json`                 | Next to the program           | Preferences, favorites, recents, history and search folders                                        |
| `Extracciones guardadas/`     | Next to the program, or where you choose | Copies of your latest operations                                                        |
| `_contenido_extractj.json`    | Inside each saved copy        | List of files and their source; authorizes automatic deletion                                      |
| `_origenes_extractj.json`     | In each extracted or updated folder | Each file's original, its fingerprint, its git branch and its workspace, and the copies not chosen |
| `_base_extractj.zip`          | In each extracted or updated folder | Each file's text when extracted, to tell changes apart in a conflict                         |
| `_devoluciones/`              | Inside `Extracciones guardadas` | Originals overwritten when sending back, so you can undo                                         |
| `_sustituidos/`               | Inside `Extracciones guardadas` | Files replaced when extracting on top of a folder that already existed                           |

If you delete `config.json`, ExtractJ goes back to factory settings; saved
copies stay in their folder until you delete them. None of these files is
uploaded to the repository: they're in `.gitignore`.

---

## Versions

| Version | Date        | Highlights                                                       |
|---------|-------------|------------------------------------------------------------------|
| **4.4.0** | 2026-12-24 | Two columns, inline differences, choosing between several copies and the *Created* state · [notes](docs/notas-de-version/4.4.0.en.md) |
| 4.3.0   | 2026-12-22  | What changed when sending back, stale Constant folder notice, ignoring when updating, one folder for several files · [notes](docs/notas-de-version/4.3.0.en.md) |
| 4.2.0   | 2026-12-22  | Workspaces, keeping the format when sending back, using the chosen folder and a logo · [notes](docs/notas-de-version/4.2.0.en.md) |
| 4.1.0   | 2026-12-15  | Create in the source, ignore, multiple selection and several folders · [notes](docs/notas-de-version/4.1.0.en.md) |
| 4.0.0   | 2026-12-07  | New interface, themes, settings in one place and `ExtractJ.exe` · [notes](docs/notas-de-version/4.0.0.en.md) |
| 3.0.0   | 2026-12-07  | A single window, line-by-line differences, folder name, extract without emptying · [notes](docs/notas-de-version/3.0.0.en.md) |
| 2.2.0   | 2026-12-03  | Send back to source, subfolders, cancel, filterable history · [notes](docs/notas-de-version/2.2.0.en.md) |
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
