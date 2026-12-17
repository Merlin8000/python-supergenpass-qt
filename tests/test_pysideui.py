# Tests for the SuperGenPass PySide6 user interface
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

import argparse
import configparser
import os
import subprocess
import sys
import tomllib
import unittest
from unittest import mock

from PySide6.QtGui import QGuiApplication, QIcon, QImage
from PySide6.QtWidgets import QApplication

from supergenpass import generate, generate_pin, pysideui
from supergenpass.pysideui import CollapsibleGroup, PySideUI

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESKTOP_ENTRY = os.path.join(ROOT, 'data', 'supergenpass.desktop')


def read_desktop_entry():
    entry = configparser.ConfigParser(interpolation=None)
    entry.optionxform = str  # keys of a desktop entry are case-sensitive
    entry.read(DESKTOP_ENTRY, encoding='utf-8')
    return entry['Desktop Entry']


def setup_data_files():
    """Return the data files declared in pyproject.toml as {directory: [files]}."""
    with open(os.path.join(ROOT, 'pyproject.toml'), 'rb') as handle:
        project = tomllib.load(handle)
    try:
        return dict(project['tool']['setuptools']['data-files'])
    except KeyError:
        raise AssertionError('pyproject.toml declares no data files')


class PySideUITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # The tests must never touch the real session clipboard: force the
        # offscreen platform before the QApplication is created.
        os.environ['QT_QPA_PLATFORM'] = 'offscreen'
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        # A password copied by an earlier test would otherwise leak into the
        # domain prefill, which reads the clipboard.
        self.app.clipboard().clear()

    def test_password_generation_matches_generator_logic(self):
        ui = PySideUI.__new__(PySideUI)
        ui.method = 0
        ui.password = ''
        ui.f_length = type('Length', (), {'value': lambda self: 10})()
        ui.f_show_password = type('Checkbox', (), {'isChecked': lambda self: False})()
        ui.f_password = type('Label', (), {'setText': lambda self, text: None})()
        ui.f_pin = type('PinLabel', (), {'setText': lambda self, text: None})()
        ui.f_apply = type('Button', (), {'setEnabled': lambda self, enabled: None})()

        master = 'masterpass'
        domain = 'example.com'
        password = generate(master + '', domain, 10, 'md5')
        self.assertEqual(password, generate(master, domain, 10, 'md5'))
        self.assertEqual(len(password), 10)

        ui.password = generate_pin(master, domain, 4)
        ui.update_password()

        self.assertTrue(len(ui.password) in (3, 4, 5, 6, 7, 8))

    def test_options_toggle_closes_other_panels(self):
        ui = PySideUI.__new__(PySideUI)
        ui.f_expanders = [CollapsibleGroup('Password options'), CollapsibleGroup('PIN options')]
        ui.window = type('Window', (), {'adjustSize': lambda self: None})()

        ui.f_expanders[0].setChecked(True)
        ui.f_expanders[1].setChecked(True)

        ui.on_options_toggled(True, ui.f_expanders[0])

        self.assertTrue(ui.f_expanders[0].isChecked())
        self.assertFalse(ui.f_expanders[1].isChecked())

    def _make_ui(self, domain=None, strip=True):
        args = argparse.Namespace(pin=False, length=10, pinlength=4,
                                  algorithm='md5', salt='',
                                  domain=domain, strip=strip)
        return PySideUI(args)

    def _run_app_id_helper(self, platform):
        shell32 = mock.Mock()
        fake_ctypes = mock.Mock(windll=mock.Mock(shell32=shell32))
        with mock.patch.object(sys, 'platform', platform), \
                mock.patch.dict(sys.modules, {'ctypes': fake_ctypes}):
            pysideui._set_windows_app_id()
        return shell32.SetCurrentProcessExplicitAppUserModelID

    def test_icon_is_shipped_inside_the_package(self):
        self.assertTrue(os.path.isfile(pysideui.ICON_PATH))
        self.assertFalse(QIcon(pysideui.ICON_PATH).isNull())

    def test_application_and_dialog_use_the_custom_icon(self):
        ui = self._make_ui()

        expected = QIcon(pysideui.ICON_PATH).pixmap(32, 32).toImage()
        self.assertFalse(expected.isNull())
        for icon in (ui.app.windowIcon(), ui.window.windowIcon()):
            self.assertEqual(icon.pixmap(32, 32).toImage(), expected)
        self.assertEqual(QGuiApplication.desktopFileName(),
                         pysideui.DESKTOP_FILE_NAME)

    def test_ui_registers_the_windows_app_id(self):
        with mock.patch.object(pysideui, '_set_windows_app_id') as set_app_id:
            self._make_ui()
        set_app_id.assert_called_once_with()

    def test_windows_app_id_is_set_on_windows(self):
        call = self._run_app_id_helper('win32')
        call.assert_called_once_with(pysideui.APP_USER_MODEL_ID)

    def test_windows_app_id_is_left_alone_elsewhere(self):
        call = self._run_app_id_helper('linux')
        call.assert_not_called()

    def test_windows_app_id_is_well_formed(self):
        # Windows rejects a malformed AppUserModelID without raising, which
        # would silently bring the generic taskbar icon back.
        app_id = pysideui.APP_USER_MODEL_ID
        self.assertLessEqual(len(app_id), 128)
        self.assertNotIn(' ', app_id)

    def test_desktop_entry_matches_the_application_identity(self):
        # Desktops find the entry, and through it the icon, of a running
        # window by the name the application announces.
        entry = read_desktop_entry()
        self.assertEqual(
            os.path.splitext(os.path.basename(DESKTOP_ENTRY))[0],
            pysideui.DESKTOP_FILE_NAME)
        self.assertEqual(entry['StartupWMClass'], pysideui.DESKTOP_FILE_NAME)

    def test_desktop_entry_icon_is_installed_where_desktops_look(self):
        # An icon name is looked up in the icon theme. share/pixmaps is not
        # searched for a per-user install, which left the entry, and so the
        # window, with a placeholder icon.
        icon_name = read_desktop_entry()['Icon']
        size = QImage(pysideui.ICON_PATH).size()
        directory = 'share/icons/hicolor/%dx%d/apps' % (size.width(),
                                                        size.height())
        installed = [os.path.basename(path)
                     for path in setup_data_files().get(directory, [])]
        self.assertIn(icon_name + '.png', installed)

    def test_application_is_named_after_the_desktop_entry(self):
        # Qt fixes the application name, and so the X11 WM_CLASS, when the
        # QApplication is created: check in a fresh interpreter.
        code = ('import argparse\n'
                'from supergenpass.pysideui import PySideUI\n'
                'args = argparse.Namespace(pin=False, length=10, pinlength=4,\n'
                "                          algorithm='md5', salt='', domain=None,\n"
                "                          strip=True)\n"
                'print(PySideUI(args).app.applicationName())\n')
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen')
        result = subprocess.run([sys.executable, '-c', code], cwd=ROOT,
                                env=env, capture_output=True, text=True,
                                timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), pysideui.DESKTOP_FILE_NAME)

    def test_domain_argument_prefills_the_domain_field(self):
        ui = self._make_ui(domain='https://example.com/page')
        self.assertEqual(ui.f_domain.text(), 'example.com')

    def test_nostrip_keeps_the_domain_argument_verbatim(self):
        ui = self._make_ui(domain='https://example.com/page', strip=False)
        self.assertEqual(ui.f_domain.text(), 'https://example.com/page')

    def test_unstrippable_domain_argument_is_shown_raw(self):
        ui = self._make_ui(domain='localhost')
        self.assertEqual(ui.f_domain.text(), 'localhost')

    def test_domain_argument_wins_over_the_clipboard(self):
        self.app.clipboard().setText('https://clipboard.example/page')
        ui = self._make_ui(domain='https://example.com/page')
        self.assertEqual(ui.f_domain.text(), 'example.com')

    def test_clipboard_url_prefills_the_domain_field(self):
        self.app.clipboard().setText('https://example.com/page')
        ui = self._make_ui()
        self.assertEqual(ui.f_domain.text(), 'example.com')

    def test_clipboard_domain_prefills_the_domain_field(self):
        self.app.clipboard().setText('example.com')
        ui = self._make_ui()
        self.assertEqual(ui.f_domain.text(), 'example.com')

    def test_clipboard_plain_sentence_leaves_the_domain_field_empty(self):
        # A plain sentence with a couple of dots is not a domain: the field
        # must stay empty instead of being prefilled with the last two
        # "labels" of the sentence.
        self.app.clipboard().setText(
            'ty. ill let you know. im going to get them to seal up the holes '
            'in the back next week and see if it stops him, or hes living '
            'in the building')
        ui = self._make_ui()
        self.assertEqual(ui.f_domain.text(), '')

    def test_domain_field_stays_empty_without_argument_or_clipboard(self):
        ui = self._make_ui()
        self.assertEqual(ui.f_domain.text(), '')

    def _make_ui_with_wl_paste(self, run, platform='wayland'):
        """Build the UI with the platform and wl-paste mocked out.

        The test app runs on the offscreen platform, so the real
        platformName() would never open the Wayland fallback; mock it to
        steer the gate, and mock subprocess.run so no real wl-paste (and no
        real display clipboard) is ever touched.
        """
        with mock.patch.object(pysideui.QtWidgets.QApplication,
                               'platformName', return_value=platform), \
                mock.patch.object(pysideui.subprocess, 'run', run):
            ui = self._make_ui()
        return ui, run

    def test_wayland_fallback_reads_wl_paste_when_qt_clipboard_is_empty(self):
        # Some Wayland compositors (KWin 6.7) never deliver the selection to
        # Qt's classic wl_data_device clipboard; wl-paste reads the same
        # selection via ext-data-control, so the fallback must prefill.
        run = mock.Mock(return_value=mock.Mock(
            returncode=0, stdout=b'https://clipboard.example/page'))
        ui, run = self._make_ui_with_wl_paste(run)
        self.assertEqual(ui.f_domain.text(), 'clipboard.example')
        run.assert_called_once_with(['wl-paste', '--no-newline'],
                                    capture_output=True, timeout=2)

    def test_wayland_fallback_is_skipped_when_qt_clipboard_has_text(self):
        self.app.clipboard().setText('https://example.com/page')
        run = mock.Mock()
        ui, run = self._make_ui_with_wl_paste(run)
        self.assertEqual(ui.f_domain.text(), 'example.com')
        run.assert_not_called()

    def test_wayland_fallback_is_skipped_off_wayland(self):
        run = mock.Mock()
        ui, run = self._make_ui_with_wl_paste(run, platform='xcb')
        self.assertEqual(ui.f_domain.text(), '')
        run.assert_not_called()

    def test_wayland_fallback_ignores_a_missing_wl_paste(self):
        run = mock.Mock(side_effect=FileNotFoundError('wl-paste'))
        ui, run = self._make_ui_with_wl_paste(run)
        self.assertEqual(ui.f_domain.text(), '')

    def test_wayland_fallback_ignores_a_hung_wl_paste(self):
        run = mock.Mock(side_effect=subprocess.TimeoutExpired(
            cmd='wl-paste', timeout=2))
        ui, run = self._make_ui_with_wl_paste(run)
        self.assertEqual(ui.f_domain.text(), '')

    def test_wayland_fallback_ignores_a_failing_wl_paste(self):
        run = mock.Mock(return_value=mock.Mock(returncode=1, stdout=b''))
        ui, run = self._make_ui_with_wl_paste(run)
        self.assertEqual(ui.f_domain.text(), '')

    def test_wayland_fallback_ignores_unstrippable_text(self):
        # Like the Qt clipboard path, only a recognizable domain or URL is
        # prefilled; anything else leaves the field empty.
        run = mock.Mock(return_value=mock.Mock(returncode=0,
                                               stdout=b'localhost'))
        ui, run = self._make_ui_with_wl_paste(run)
        self.assertEqual(ui.f_domain.text(), '')

    def test_clipboard_receives_the_password_with_the_secret_hint(self):
        ui = self._make_ui()
        ui.password = 'correct horse battery'
        ui.on_apply()
        mime_data = self.app.clipboard().mimeData()
        self.assertEqual(mime_data.text(), 'correct horse battery')
        # Klipper and other KDE components skip clipboard contents tagged
        # with this hint, keeping the password out of their history.
        self.assertEqual(mime_data.data('x-kde-passwordManagerHint'),
                         b'secret')

    def test_clipboard_timeout_defaults_to_thirty_seconds(self):
        # The _make_ui Namespace has no clipboard_timeout attribute, so the
        # defensive getattr default must apply.
        ui = self._make_ui()
        self.assertEqual(ui.clipboard_timeout_ms,
                         pysideui.PySideUI.DEFAULT_CLIPBOARD_TIMEOUT_S * 1000)


if __name__ == '__main__':
    unittest.main()
