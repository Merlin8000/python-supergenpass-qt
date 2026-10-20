# SuperGenPass Windows Start Menu shortcut
# Copyright (C) 2026  Paul Dunbar <merlin@ethernaut.net>
#
# This program is free software: you can redistribute it and/or modify
# it under the terms of the GNU General Public License as published by
# the Free Software Foundation, either version 3 of the License, or
# (at your option) any later version.
#
# This program is distributed in the hope that it will be useful,
# but WITHOUT ANY WARRANTY; without even the implied warranty of
# MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
# GNU General Public License for more details.
#
# You should have received a copy of the GNU General Public License
# along with this program.  If not, see <http://www.gnu.org/licenses/>.

"""Create a Windows Start Menu shortcut that launches the SuperGenPass GUI.

The shortcut points at the ``pyw`` windowed Python launcher so the
graphical interface opens without a console window, and uses the bundled
``supergenpass.ico`` for its icon. Only the standard library is used: the
``.lnk`` file is written by PowerShell's ``WScript.Shell`` COM object.
"""

import os
import subprocess
import sys


# Name of the shortcut (without the .lnk extension).
SHORTCUT_NAME = 'SuperGenPass'

# Target of the shortcut: the windowed (no-console) Python launcher that
# ships with the standard Windows Python installer and sits on PATH.
DEFAULT_TARGET = 'pyw'

# Arguments passed to the launcher: run the GUI module entry point.
SHORTCUT_ARGUMENTS = '-m supergenpass -g'


def _ps_quote(value):
    """Quote value for embedding in a PowerShell single-quoted string.

    Single quotes are the only character that needs escaping inside a
    PowerShell single-quoted string; they are doubled.

    """
    return "'" + str(value).replace("'", "''") + "'"


def default_icon():
    """Return the path to the bundled ``supergenpass.ico`` file."""
    from . import data_dir
    return os.path.join(data_dir, 'supergenpass.ico')


def default_start_menu_dir():
    """Return the per-user Start Menu ``Programs`` folder.

    Writing there does not require administrator rights.

    """
    appdata = os.environ.get('APPDATA')
    if appdata:
        return os.path.join(appdata, 'Microsoft', 'Windows',
                            'Start Menu', 'Programs')
    return os.path.join(os.path.expanduser('~'), 'AppData', 'Roaming',
                        'Microsoft', 'Windows', 'Start Menu', 'Programs')


def powershell_script(lnk_path, target, arguments, working_directory, icon):
    """Return a PowerShell script that creates the shortcut at ``lnk_path``.

    The script uses the ``WScript.Shell`` COM object to build a ``.lnk`` file
    with the given target, arguments, working directory and icon.

    """
    return (
        "$ws = New-Object -ComObject WScript.Shell\n"
        "$s = $ws.CreateShortcut(" + _ps_quote(lnk_path) + ")\n"
        "$s.TargetPath = " + _ps_quote(target) + "\n"
        "$s.Arguments = " + _ps_quote(arguments) + "\n"
        "$s.WorkingDirectory = " + _ps_quote(working_directory) + "\n"
        "$s.IconLocation = " + _ps_quote(icon) + "\n"
        "$s.Save()\n"
    )


def create_start_menu_shortcut(name=SHORTCUT_NAME, target=None, icon=None,
                               start_menu_dir=None,
                               arguments=SHORTCUT_ARGUMENTS,
                               working_directory=None):
    """Create (or replace) a Start Menu shortcut that launches the GUI.

    All parameters default to sensible Windows values and may be overridden
    for testing. Returns the path of the ``.lnk`` file that was written.

    Raises ``RuntimeError`` if not on Windows or if PowerShell fails.

    """
    if sys.platform != 'win32':
        raise RuntimeError('Start Menu shortcuts are only available on '
                           'Windows')

    if target is None:
        target = DEFAULT_TARGET
    if icon is None:
        icon = default_icon()
    if start_menu_dir is None:
        start_menu_dir = default_start_menu_dir()
    if working_directory is None:
        working_directory = os.path.expanduser('~')

    lnk_path = os.path.join(start_menu_dir, name + '.lnk')
    script = powershell_script(lnk_path, target, arguments,
                               working_directory, icon)
    command = ['powershell', '-NoProfile', '-NonInteractive',
               '-ExecutionPolicy', 'Bypass', '-Command', script]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        detail = (result.stderr or result.stdout or '').strip()
        raise RuntimeError('failed to create the Start Menu shortcut'
                           + (': ' + detail if detail else ''))
    return lnk_path
