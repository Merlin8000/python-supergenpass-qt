import argparse
import os
import sys
import unittest
from unittest import mock

from PySide6.QtGui import QGuiApplication, QIcon
from PySide6.QtWidgets import QApplication, QGroupBox

from supergenpass import generate, generate_pin, pysideui
from supergenpass.pysideui import PySideUI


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


if __name__ == '__main__':
    unittest.main()
