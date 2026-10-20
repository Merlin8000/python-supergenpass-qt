# Tests for the SuperGenPass Windows Start Menu shortcut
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

import os
import sys
import unittest
from unittest import mock

import supergenpass
from supergenpass import shortcut


class PsQuoteTest(unittest.TestCase):
    def test_plain_path_is_wrapped_in_single_quotes(self):
        self.assertEqual(shortcut._ps_quote('C:\\Python311\\pythonw.exe'),
                         "'C:\\Python311\\pythonw.exe'")

    def test_embedded_single_quotes_are_doubled(self):
        self.assertEqual(shortcut._ps_quote("C:\\Users\\paul's"),
                         "'C:\\Users\\paul''s'")

    def test_spaces_are_kept_as_is(self):
        self.assertEqual(shortcut._ps_quote('Start Menu'), "'Start Menu'")

    def test_non_string_values_are_stringified(self):
        self.assertEqual(shortcut._ps_quote(10), "'10'")


class PowershellScriptTest(unittest.TestCase):
    def _script(self, lnk_path):
        return shortcut.powershell_script(
            lnk_path=lnk_path,
            target='C:\\Python311\\pythonw.exe',
            arguments=shortcut.SHORTCUT_ARGUMENTS,
            working_directory='C:\\Users\\paul',
            icon='C:\\Python311\\supergenpass.ico')

    def test_script_builds_the_shortcut_with_the_com_object(self):
        script = self._script('C:\\Users\\paul\\AppData\\SuperGenPass.lnk')
        self.assertIn('New-Object -ComObject WScript.Shell', script)
        self.assertIn(
            "$s = $ws.CreateShortcut('C:\\Users\\paul\\AppData\\SuperGenPass.lnk')",
            script)
        self.assertIn("$s.TargetPath = 'C:\\Python311\\pythonw.exe'", script)
        self.assertIn("$s.Arguments = '-m supergenpass -g'", script)
        self.assertIn("$s.WorkingDirectory = 'C:\\Users\\paul'", script)
        self.assertIn("$s.IconLocation = 'C:\\Python311\\supergenpass.ico'",
                      script)
        self.assertIn('$s.Save()', script)

    def test_script_doubles_embedded_single_quotes(self):
        script = self._script("C:\\Users\\paul's\\SuperGenPass.lnk")
        self.assertIn(
            "CreateShortcut('C:\\Users\\paul''s\\SuperGenPass.lnk')", script)


class DefaultsTest(unittest.TestCase):
    def test_shortcut_arguments_launch_the_gui_module(self):
        self.assertEqual(shortcut.SHORTCUT_ARGUMENTS, '-m supergenpass -g')

    def test_default_target_is_the_pyw_launcher(self):
        # pyw is on PATH with the standard Windows Python installer, so no
        # path discovery is needed (and the build-time venv's pythonw.exe
        # is deleted before the shortcut is created).
        self.assertEqual(shortcut.DEFAULT_TARGET, 'pyw')

    def test_default_icon_is_the_bundled_ico(self):
        icon = shortcut.default_icon()
        self.assertEqual(os.path.basename(icon), 'supergenpass.ico')
        self.assertEqual(os.path.dirname(icon), supergenpass.data_dir)
        self.assertTrue(os.path.isfile(icon))

    def test_default_start_menu_dir_uses_appdata(self):
        appdata = 'C:\\Users\\paul\\AppData\\Roaming'
        with mock.patch.dict(os.environ, {'APPDATA': appdata}):
            self.assertEqual(shortcut.default_start_menu_dir(),
                             os.path.join(appdata, 'Microsoft', 'Windows',
                                          'Start Menu', 'Programs'))

    def test_default_start_menu_dir_falls_back_to_the_home_directory(self):
        with mock.patch.dict(os.environ, {}, clear=True), \
                mock.patch('os.path.expanduser',
                           return_value='C:\\Users\\paul'):
            self.assertEqual(shortcut.default_start_menu_dir(),
                             os.path.join('C:\\Users\\paul', 'AppData',
                                          'Roaming', 'Microsoft', 'Windows',
                                          'Start Menu', 'Programs'))


class CreateShortcutTest(unittest.TestCase):
    def test_shortcut_is_refused_off_windows(self):
        with mock.patch.object(sys, 'platform', 'linux'):
            with self.assertRaises(RuntimeError) as raised:
                shortcut.create_start_menu_shortcut()
        self.assertIn('Windows', str(raised.exception))

    def test_creates_the_shortcut_with_powershell(self):
        run = mock.Mock(return_value=mock.Mock(returncode=0))
        start_menu_dir = ('C:\\Users\\paul\\AppData\\Roaming\\Microsoft\\'
                          'Windows\\Start Menu\\Programs')
        with mock.patch.object(sys, 'platform', 'win32'), \
                mock.patch.object(shortcut.subprocess, 'run', run), \
                mock.patch('os.path.expanduser',
                           return_value='C:\\Users\\paul'):
            lnk = shortcut.create_start_menu_shortcut(
                target='C:\\Python311\\pythonw.exe',
                icon='C:\\Python311\\supergenpass.ico',
                start_menu_dir=start_menu_dir)
        self.assertEqual(lnk, os.path.join(start_menu_dir, 'SuperGenPass.lnk'))
        run.assert_called_once()
        command = run.call_args[0][0]
        self.assertEqual(command[:6], ['powershell', '-NoProfile',
                                       '-NonInteractive', '-ExecutionPolicy',
                                       'Bypass', '-Command'])
        script = command[6]
        self.assertIn('New-Object -ComObject WScript.Shell', script)
        self.assertIn("$s.TargetPath = 'C:\\Python311\\pythonw.exe'", script)
        self.assertIn("$s.Arguments = '-m supergenpass -g'", script)
        self.assertIn("$s.IconLocation = 'C:\\Python311\\supergenpass.ico'",
                      script)
        # The default working directory comes from the user's home.
        self.assertIn("$s.WorkingDirectory = 'C:\\Users\\paul'", script)

    def test_default_target_is_used_when_no_target_is_given(self):
        run = mock.Mock(return_value=mock.Mock(returncode=0))
        with mock.patch.object(sys, 'platform', 'win32'), \
                mock.patch.object(shortcut.subprocess, 'run', run):
            shortcut.create_start_menu_shortcut(
                icon='C:\\Python311\\supergenpass.ico',
                start_menu_dir='C:\\Users\\paul\\Programs')
        script = run.call_args[0][0][6]
        self.assertIn("$s.TargetPath = 'pyw'", script)

    def test_powershell_failure_raises_with_the_error_detail(self):
        run = mock.Mock(return_value=mock.Mock(returncode=1, stdout='',
                                               stderr='Access is denied.'))
        with mock.patch.object(sys, 'platform', 'win32'), \
                mock.patch.object(shortcut.subprocess, 'run', run):
            with self.assertRaises(RuntimeError) as raised:
                shortcut.create_start_menu_shortcut(
                    target='C:\\Python311\\pythonw.exe',
                    icon='C:\\Python311\\supergenpass.ico',
                    start_menu_dir='C:\\Users\\paul\\Programs')
        self.assertIn('Access is denied.', str(raised.exception))


if __name__ == '__main__':
    unittest.main()
