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

The graphical interface uses PySide6 (Qt for Python) and runs natively on
Windows — no WSL2 or X server is needed. Install it with the `gui` extra:

```powershell
py -m pip install .[gui]
py -m supergenpass -g
```

## Packaging work for a native Windows release

A polished Windows release should also:

- Replace the Unix `scripts/supergenpass` launcher with a platform-neutral entry point.
- Remove or conditionally install the Linux `.desktop` file and `/usr/share/...` data files.
- Store user configuration in a Windows-appropriate location, such as `%APPDATA%`, instead of `/etc` and `~/.config`.
- Add Windows testing for the CLI, package installation, resource-file loading, and the chosen GUI toolkit.

## Current recommendation

Use `py -m supergenpass` for the CLI on Windows. The graphical interface (`supergenpass -g`) runs natively via PySide6; install it with `py -m pip install .[gui]`.
