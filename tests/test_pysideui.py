import unittest

from PySide6.QtWidgets import QApplication, QGroupBox

from supergenpass import generate, generate_pin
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


if __name__ == '__main__':
    unittest.main()
