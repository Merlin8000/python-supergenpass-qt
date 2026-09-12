# Windows 11 Setup

## Command-line interface

The password-generation core uses only Python's standard library and works on Windows 11.

Install Python 3.11 or newer, then run PowerShell commands like these:

```powershell
git clone https://github.com/Merlin8000/python-supergenpass.git
cd python-supergenpass
py -m pip install .
py -m supergenpass example.com
```

When prompted, enter the master password. To generate a PIN, use:

```powershell
py -m supergenpass --pin example.com
```

Use `py -m supergenpass` rather than `scripts/supergenpass`. The latter is a Unix-style launcher and is not the normal Windows entry point.

## Graphical interface

The current graphical interface uses GTK 3 and PyGObject:

```python
from gi.repository import Gtk, Gdk, GLib
```

This is the main Windows compatibility issue. The existing `-g` interface is not a native Windows installation path.

### Option 1: Run the existing GUI with WSL2

Use Ubuntu or another Linux distribution under WSL2. Install the GTK 3 and PyGObject system packages there, configure an X11 or Wayland display, clone the repository inside WSL, and run:

```bash
python -m pip install .
python -m supergenpass -g
```

The exact display setup depends on the WSL distribution and Windows display integration being used.

### Option 2: Port the GUI to a Windows-friendly toolkit

For a native Windows application, replace `supergenpass/gtkui.py` with an implementation using one of these toolkits:

- `tkinter`: included with the standard Python distribution and requires no additional Python package.
- `PySide6` or `PyQt6`: richer native desktop UI options, but they add a dependency.

The password and PIN generation logic in `supergenpass/__init__.py` can remain unchanged.

## Packaging work for a native Windows release

A polished Windows release should also:

- Add a Windows console entry point in the packaging configuration.
- Replace the Unix `scripts/supergenpass` launcher with a platform-neutral entry point.
- Remove or conditionally install the Linux `.desktop` file and `/usr/share/...` data files.
- Store user configuration in a Windows-appropriate location, such as `%APPDATA%`, instead of `/etc` and `~/.config`.
- Add Windows testing for the CLI, package installation, resource-file loading, and the chosen GUI toolkit.

## Current recommendation

Use `py -m supergenpass` for the CLI on Windows now. Use WSL2 for the existing GTK GUI, or port the GUI to `tkinter`, `PySide6`, or `PyQt6` for a native Windows experience.
