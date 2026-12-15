# Windows 11 Setup

> **Copyright and license.** Copyright (C) 2026 Paul Dunbar
> <merlin@ethernaut.net>. This document is part of the SuperGenPass project and
> is free software: you can redistribute it and/or modify it under the terms of
> the GNU General Public License as published by the Free Software Foundation,
> either version 3 of the License, or (at your option) any later version. See
> [COPYING](COPYING) for the full license text.

## Command-line interface

The password-generation core uses only Python's standard library and works on Windows 11.

Install Python 3.11 or newer, then run PowerShell commands like these:

```powershell
git clone https://github.com/Merlin8000/python-supergenpass-qt.git
cd python-supergenpass-qt
py -m pip install .
py -m supergenpass example.com
```

When prompted, enter the master password. To generate a PIN, use:

```powershell
py -m supergenpass --pin example.com
```

Use `py -m supergenpass` rather than `scripts/supergenpass`. The latter is a Unix-style launcher and is not the normal Windows entry point.

## Graphical interface

The graphical interface uses PySide6 (Qt for Python) and runs natively on
Windows — no WSL2 or X server is needed. Install it with the `gui` extra:

```powershell
py -m pip install .[gui]
py -m supergenpass -g
```

## Start Menu shortcut

Installing from source on Windows automatically creates a Start Menu
shortcut that launches the graphical interface — no extra command is needed.
During the build, the package's PEP 517 backend (`build_backend.py`) writes
`SuperGenPass.lnk` to the per-user Start Menu
(`%APPDATA%\Microsoft\Windows\Start Menu\Programs`), so it does not require
administrator rights.

The shortcut targets `pyw`, the windowed Python launcher that ships with
standard Windows Python installs and is on `PATH`, with the arguments
`-m supergenpass -g`, so the GUI opens without a console window. It uses
`supergenpass\data\supergenpass.ico` from the source checkout as its icon.

Notes and limitations:

- The shortcut is only created when the wheel is built from source
  (for example `py -m pip install .[gui]`). Installing a pre-built wheel
  does not run the build hook, so no shortcut is created.
- `pyw` ignores activated virtual environments: `pyw -m supergenpass` finds
  the package in the default Python environment only. If you install into a
  virtual environment, launch the GUI with that environment's `pythonw`
  instead.
- The icon is referenced from the source checkout. If you delete the
  checkout, the shortcut keeps working but loses its icon.
- Re-run `py -m pip install .` to replace the shortcut, for example after
  upgrading Python.

## Standalone executable (optional)

If you would rather ship a single `.exe` than depend on an installed Python,
build one with [PyInstaller](https://pyinstaller.org/). Create a small
launcher, `supergenpass_gui.py`:

```python
from supergenpass.__main__ import main

# The executable is windowed, so it always opens the GUI;
# command-line options (for example -l 16 or a domain name)
# configure it.
main()
```

Then, from the directory containing the `supergenpass` package:

```powershell
py -m pip install pyinstaller
py -m PyInstaller --onefile --windowed --name SuperGenPass `
    --add-data "supergenpass\data;supergenpass\data" `
    --icon supergenpass\data\supergenpass.ico supergenpass_gui.py
```

The result is `dist\SuperGenPass.exe`. Because it is built `--windowed` it
has no console, so it always opens the GUI: double-clicking it launches the
GUI, and options such as `example.com -l 16` configure it. For the
interactive command-line interface, use `py -m supergenpass` from a
terminal. Note that PyInstaller bundling of PySide6 has known edge cases
(plugin discovery, file size), so test the resulting executable on the
target machine before distributing it.

## Packaging work for a native Windows release

A polished Windows release should also:

- Replace the Unix `scripts/supergenpass` launcher with a platform-neutral entry point.
- Remove or conditionally install the Linux `.desktop` file and `/usr/share/...` data files.
- Store user configuration in a Windows-appropriate location, such as `%APPDATA%`, instead of `/etc` and `~/.config`.
- Add Windows testing for the CLI, package installation, resource-file loading, and the chosen GUI toolkit.
- Optionally ship the PyInstaller standalone executable (`dist\SuperGenPass.exe`, see above) alongside the `pip` installation.

## Current recommendation

Use `py -m supergenpass` for the CLI on Windows. The graphical interface (`supergenpass -g`) runs natively via PySide6; install it with `py -m pip install .[gui]`.
