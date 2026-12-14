# SuperGenPass Python module and Qt interface

This project is a Python 3.x implementation of the [SuperGenPass](http://www.supergenpass.com/) bookmarklet,
designed to be compatible with the [Android SuperGenPass utility](http://staticfree.info/projects/sgp/).
It provides a module to be used in other programs, a command-line interface and
a Qt interface (PySide6).

Compared with the original [SuperGenPass](http://www.supergenpass.com/) bookmarklet, it has a number of
additional features:

* customizable hashing algorithm and password length,
* optional salt appended to the master password,
* PIN generation based on HOTP.

## Installation

### On Linux (system-wide, survives Python upgrades)

On a `dnf`-based distribution (Fedora, RHEL, ...), the recommended way to
install is the system-wide installer:

```sh
sudo bash scripts/install-system.sh
```

This copies the package from your checkout into `/usr/local/lib`, installs
a version-agnostic `#!/usr/bin/env python3` launcher at
`/usr/local/bin/supergenpass`, installs the desktop entry and icon, installs
PySide6 from the distribution packages (for the graphical interface), and
removes any stale `pip` installs. Because the package is pure Python and the
launcher uses `env python3`, no action is needed when the distribution
upgrades its Python. To update the app, do a `git pull` and re-run the
installer.

### With pip

To install the module and interface for the current user, do:

```sh
python -m pip install --user .
```

Alternatively, install it in a virtual environment:

```sh
python -m venv .venv
.venv/bin/python -m pip install .
```

The module and the CLI do not require any extra module. The graphical
interface requires [PySide6](https://pypi.org/project/PySide6/), which can be installed with the `gui` extra:

```sh
python -m pip install --user ".[gui]"
```

Note that a `pip` install is tied to the interpreter it was installed with:
after a major Python version upgrade, the install must be repeated (which is
why the system-wide installer above is preferred on Linux).

### Uninstall

To remove all traces of SuperGenPass — the system-wide install, old
version-locked `pip` copies, and user-level `~/.local` leftovers — do:

```sh
sudo bash scripts/uninstall-system.sh
```

The script is idempotent, so it is safe to run on machines that never had
the app. It keeps the distribution's PySide6 by default (other applications
may use it); pass `--remove-pyside6` to remove it as well, and `--dry-run`
to preview what would be removed.

## Usage

### As a Python module

The module is named `supergenpass`. The three main methods are:

* `generate(master, domain)`: derive a SuperGenPass password,
* `generate_pin(master, domain)`: generate a PIN,
* `strip_domain(domain)`: strip a domain name/URL to its base domain name.

Use Python's `help` function for more information.

### As a standalone program

You can launch the CLI using `supergenpass` in your shell. Use with `-h`
to get the full list of accepted arguments.

To launch the graphical interface, use `supergenpass -g`. The domain textbox will
be populated with the clipboard's content if a URL or domain name is
recognized. The derived password will be copied to the clipboard when clicking
on the OK button. If the password is still in the clipboard after 2 minutes,
it will be cleared.

On Windows, installing from source automatically adds a `SuperGenPass`
entry to the Start Menu that opens the graphical interface without a console
window (see [WINDOWS.md](WINDOWS.md)).

The default options may be altered in `~/.config/supergenpass.ini` (for
user-specific configuration) or `/etc/supergenpass.ini` (for system-wide
configuration). A template is provided in
[`supergenpass.ini.sample`](supergenpass.ini.sample); copy it to one of the
locations above and adjust the values. See `supergenpass -h` for more
information.

## Author, license and acknowledgements

This project was adopted from [python-supergenpass](https://github.com/vianney/python-supergenpass)
by Vianney le Clément de Saint-Marcq, and modified to use PySide6 instead of GTK+.

The source code for this project is available at
<https://github.com/Merlin8000/python-supergenpass-qt>.

Copyright (C) 2026  Paul Dunbar <merlin AT ethernaut · net>
Copyright (C) 2012-2013  Vianney le Clément de Saint-Marcq <vleclement AT gmail · com>

This program is free software: you can redistribute it and/or modify
it under the terms of the GNU General Public License as published by
the Free Software Foundation, either version 3 of the License, or
(at your option) any later version.

This program is distributed in the hope that it will be useful,
but WITHOUT ANY WARRANTY; without even the implied warranty of
MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
GNU General Public License for more details.

You should have received a copy of the GNU General Public License
along with this program.  If not, see <http://www.gnu.org/licenses/>.

Some code/inspiration is taken from the following GPLv3+ projects:

* SuperGenPass password generator
  Copyright (c) 2009 Michael Gorven
  <http://michael.gorven.za.net/blog/2009/06/18/supergenpass-cellphones-command-line>
* Android SuperGenPass utility
  Copyright (C) 2010 Steve Pomeroy
  <http://staticfree.info/projects/sgp/>

SuperGenPass icon, (C) 2010 by Steve Pomeroy, used under a
[Creative Commons Attribution-ShareAlike license](http://creativecommons.org/licenses/by-sa/3.0/)
