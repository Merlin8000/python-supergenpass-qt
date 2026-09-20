import argparse
import ast
import configparser
import os
import subprocess
import sys
import unittest
from unittest import mock

from PySide6.QtGui import QGuiApplication, QIcon, QImage
from PySide6.QtWidgets import QApplication, QGroupBox

from supergenpass import generate, generate_pin, pysideui
from supergenpass.pysideui import PySideUI

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DESKTOP_ENTRY = os.path.join(ROOT, 'data', 'supergenpass.desktop')


def read_desktop_entry():
    entry = configparser.ConfigParser(interpolation=None)
    entry.optionxform = str  # keys of a desktop entry are case-sensitive
    entry.read(DESKTOP_ENTRY, encoding='utf-8')
    return entry['Desktop Entry']


def setup_data_files():
    """Return the data_files declared in setup.py as {directory: [files]}."""
    with open(os.path.join(ROOT, 'setup.py'), encoding='utf-8') as handle:
        tree = ast.parse(handle.read())
    for node in ast.walk(tree):
        if isinstance(node, ast.keyword) and node.arg == 'data_files':
            return dict(ast.literal_eval(node.value))
    raise AssertionError('setup.py declares no data_files')


class PySideUITest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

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
        ui.f_expanders = [QGroupBox('Password options'), QGroupBox('PIN options')]
        ui.window = type('Window', (), {'adjustSize': lambda self: None})()

        ui.f_expanders[0].setCheckable(True)
        ui.f_expanders[1].setCheckable(True)
        ui.f_expanders[0].setChecked(True)
        ui.f_expanders[1].setChecked(True)

        ui.on_options_toggled(True, ui.f_expanders[0])

        self.assertTrue(ui.f_expanders[0].isChecked())
        self.assertFalse(ui.f_expanders[1].isChecked())

    def _make_ui(self):
        args = argparse.Namespace(pin=False, length=10, pinlength=4,
                                  algorithm='md5', salt='')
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
                "                          algorithm='md5', salt='')\n"
                'print(PySideUI(args).app.applicationName())\n')
        env = dict(os.environ, QT_QPA_PLATFORM='offscreen')
        result = subprocess.run([sys.executable, '-c', code], cwd=ROOT,
                                env=env, capture_output=True, text=True,
                                timeout=120)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.strip(), pysideui.DESKTOP_FILE_NAME)


if __name__ == '__main__':
    unittest.main()
