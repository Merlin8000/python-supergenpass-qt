# SuperGenPass PEP 517 build backend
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

"""PEP 517 build backend that wraps ``setuptools.build_meta``.

The only difference from the stock backend is that ``build_wheel`` creates
a Windows Start Menu shortcut for the graphical interface once the wheel
has been built. The shortcut is best effort: a failure is reported on
stderr and the build still succeeds.

The hook only runs when the package is built from source (``pip install .``
or an sdist); installing a pre-built wheel does not run it.
"""

import sys

from setuptools import build_meta


# Hooks that are passed through to setuptools unchanged.
build_sdist = build_meta.build_sdist
get_requires_for_build_wheel = build_meta.get_requires_for_build_wheel
get_requires_for_build_sdist = build_meta.get_requires_for_build_sdist
prepare_metadata_for_build_wheel = build_meta.prepare_metadata_for_build_wheel
__legacy__ = build_meta.__legacy__


def build_wheel(wheel_directory, config_settings=None,
                metadata_directory=None):
    """Build the wheel with setuptools, then add the Start Menu shortcut.

    The shortcut is only created on Windows, and only best effort: the
    build must not fail because of a cosmetic issue.

    """
    wheel_name = build_meta.build_wheel(wheel_directory, config_settings,
                                        metadata_directory)
    if sys.platform == 'win32':
        _maybe_create_shortcut()
    return wheel_name


def _maybe_create_shortcut():
    """Create the Start Menu shortcut, reporting (not raising) any failure."""
    try:
        from supergenpass import shortcut
        lnk_path = shortcut.create_start_menu_shortcut()
    except Exception as exc:
        # The build must not fail because the shortcut could not be created.
        print('warning: could not create the Start Menu shortcut: '
              + str(exc), file=sys.stderr)
        return
    print('Created Start Menu shortcut: ' + lnk_path)
