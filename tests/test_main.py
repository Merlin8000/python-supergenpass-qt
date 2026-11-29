# Tests for the SuperGenPass command-line entry point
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

import contextlib
import io
import sys
import unittest
from unittest import mock

import supergenpass
from supergenpass import __main__ as main_module
from supergenpass.__main__ import main
from supergenpass import generate_pin


class MainDispatchTest(unittest.TestCase):
    """main() must pick the GUI or the CLI branch from the arguments
    and from whether a console (stdin) is available."""

    def setUp(self):
        # main() reads the system and user config files; keep the tests
        # independent of whatever configuration is installed on the
        # machine (a user's length = 14 would break the default-length
        # assertions below).
        config_read = mock.patch.object(main_module.configparser.ConfigParser, "read")
        config_read.start()
        self.addCleanup(config_read.stop)

    def _fake_pysideui(self):
        fake = mock.MagicMock(name="pysideui")
        fake.PySideUI = mock.MagicMock(name="PySideUI")
        return fake

    @contextlib.contextmanager
    def _patch_pysideui(self, fake):
        # __main__.py loads the GUI with `from . import pysideui`, and that
        # form checks the supergenpass package attribute before sys.modules.
        # Patching only sys.modules is therefore not enough once the real
        # module has been imported (for example by another test module in
        # the same run): the stale package attribute would win, the real
        # QApplication would start, and the whole suite would hang.
        with (
            mock.patch.dict(sys.modules, {"supergenpass.pysideui": fake}),
            mock.patch.object(supergenpass, "pysideui", fake, create=True),
        ):
            yield

    def _gui_args(self, fake):
        self.assertTrue(fake.PySideUI.called)
        return fake.PySideUI.call_args[0][0]

    def test_no_console_falls_back_to_gui_without_arguments(self):
        # The windowed executable, double-clicked.
        fake = self._fake_pysideui()
        with (
            self._patch_pysideui(fake),
            mock.patch.object(sys, "stdin", None),
            mock.patch.object(sys, "argv", ["SuperGenPass.exe"]),
        ):
            main()
        args = self._gui_args(fake)
        # No -g flag was given: the GUI is chosen by the stdin fallback,
        # not by the flag, and the default length applies.
        self.assertFalse(args.graphical)
        self.assertEqual(args.length, 10)

    def test_no_console_falls_back_to_gui_with_cli_options(self):
        # The windowed executable run as `SuperGenPass.exe -l 12`:
        # no -g flag, but no console either, so the GUI must open.
        fake = self._fake_pysideui()
        with self._patch_pysideui(fake), mock.patch.object(sys, "stdin", None):
            main(["-l", "12"])
        args = self._gui_args(fake)
        # No -g flag: the GUI is chosen by the stdin fallback.
        self.assertFalse(args.graphical)
        self.assertEqual(args.length, 12)

    def test_graphical_flag_uses_gui_with_console(self):
        fake = self._fake_pysideui()
        with self._patch_pysideui(fake):
            main(["-g"])
        args = self._gui_args(fake)
        self.assertTrue(args.graphical)

    def test_console_with_cli_arguments_uses_cli(self):
        fake = self._fake_pysideui()
        out = io.StringIO()
        with (
            self._patch_pysideui(fake),
            mock.patch.object(main_module, "input", return_value="example.com"),
            mock.patch.object(main_module, "getpass") as fake_getpass,
            mock.patch.object(sys, "stdout", out),
        ):
            fake_getpass.getpass.return_value = "secret"
            main(["-p"])
        fake.PySideUI.assert_not_called()
        fake_getpass.getpass.assert_called_once_with("Master password: ")
        self.assertEqual(
            out.getvalue(), generate_pin("secret", "example.com", 4) + "\n"
        )


if __name__ == "__main__":
    unittest.main()
