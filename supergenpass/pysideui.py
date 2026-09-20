import hashlib
import math
import os
import sys

from PySide6 import QtCore, QtGui, QtWidgets

from . import data_dir, generate, generate_pin, strip_domain

# Base name of the desktop entry (supergenpass.desktop) and the name the
# application goes by on the Linux desktop: the Wayland app id and the X11
# WM_CLASS. Desktops use it to match a running window to that entry, and so to
# the icon the entry names.
DESKTOP_FILE_NAME = 'supergenpass'

# Windows AppUserModelID, in the CompanyName.ProductName form that Microsoft
# recommends (no spaces, at most 128 characters).
APP_USER_MODEL_ID = 'SuperGenPass.SuperGenPass'

# The icon ships inside the package so it can be found from a source checkout
# and from an installed copy alike.
ICON_PATH = os.path.join(data_dir, 'supergenpass.png')


def _set_windows_app_id():
    """Give the process its own identity on the Windows taskbar.

    Windows groups windows by AppUserModelID. Unless one is set explicitly, a
    Python program is grouped under python.exe and the taskbar can keep
    showing the Python icon, whatever icon the windows themselves carry.
    """
    if sys.platform != 'win32':
        return
    import ctypes
    try:
        ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
            APP_USER_MODEL_ID)
    except (AttributeError, OSError):
        pass  # unavailable before Windows 7; only the taskbar icon suffers


class VisualHashWidget(QtWidgets.QWidget):
    """Draw a visual hash similar to the GTK version."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.masterhash = None
        self.shapes = []
        self.setMinimumSize(48, 48)

    def set_masterhash(self, value):
        self.masterhash = value
        self.update()

    def _build_shapes(self):
        if self.shapes:
            return
        radius = 8
        path = QtGui.QPainterPath()
        path.addEllipse(-radius, -radius, radius * 2, radius * 2)
        self.shapes.append(path)

        path = QtGui.QPainterPath()
        path.addRect(-radius, -radius, radius, radius)
        self.shapes.append(path)

        path = QtGui.QPainterPath()
        points = [
            QtCore.QPointF(0, -8.475681),
            QtCore.QPointF(1.893601, -2.597389),
            QtCore.QPointF(8.069343, -2.612960),
            QtCore.QPointF(3.063910, 1.004453),
            QtCore.QPointF(4.987128, 6.873122),
            QtCore.QPointF(0, 3.230514),
            QtCore.QPointF(-4.987129, 6.873122),
            QtCore.QPointF(-2.763911, 1.004453),
            QtCore.QPointF(-8.769344, -2.612960),
            QtCore.QPointF(-1.893601, -2.597389),
        ]
        path.moveTo(points[0])
        for point in points[1:]:
            path.lineTo(point)
        path.closeSubpath()
        self.shapes.append(path)

        path = QtGui.QPainterPath()
        path.moveTo(-radius, radius)
        path.lineTo(radius, radius)
        path.lineTo(0, -radius)
        path.closeSubpath()
        self.shapes.append(path)

        path = QtGui.QPainterPath()
        path.moveTo(2.084458, -2.117061)
        path.lineTo(7.949692, -2.117061)
        path.lineTo(7.949692, 2.179814)
        path.lineTo(2.084458, 2.179814)
        path.lineTo(2.084458, 7.949692)
        path.lineTo(-2.212417, 7.949692)
        path.lineTo(-2.212417, 2.179814)
        path.lineTo(-7.949692, 2.179814)
        path.lineTo(-7.949692, -2.117061)
        path.lineTo(-2.212417, -2.117061)
        path.lineTo(-2.212417, -7.993038)
        path.lineTo(2.084458, -7.993038)
        path.closeSubpath()
        self.shapes.append(path)

        path = QtGui.QPainterPath()
        path.moveTo(3.723963, 0.060475)
        path.lineTo(8.083338, 4.419850)
        path.lineTo(4.438807, 8.064382)
        path.lineTo(0.079432, 3.705007)
        path.lineTo(-4.279943, 8.064382)
        path.lineTo(-7.924475, 4.419850)
        path.lineTo(-3.565100, 0.060475)
        path.lineTo(-7.924475, -4.298900)
        path.lineTo(-4.279943, -7.943432)
        path.lineTo(0.079432, -3.584057)
        path.lineTo(4.438807, -7.943432)
        path.lineTo(8.083338, -4.298900)
        path.closeSubpath()
        self.shapes.append(path)

        path = QtGui.QPainterPath()
        path.moveTo(0, -radius)
        path.lineTo(radius, 0)
        path.lineTo(0, radius)
        path.lineTo(-radius, 0)
        path.closeSubpath()
        self.shapes.append(path)

        path = QtGui.QPainterPath()
        path.addEllipse(-radius / 2, -radius / 2, radius, radius)
        self.shapes.append(path)

    def paintEvent(self, event):
        if not self.masterhash:
            return

        radius = 8
        spacing = 2
        shapewidth = radius * 2 + spacing
        nwidth = 4
        self._build_shapes()

        painter = QtGui.QPainter(self)
        painter.setRenderHint(QtGui.QPainter.Antialiasing)
        painter.setRenderHint(QtGui.QPainter.SmoothPixmapTransform)

        scale = min(self.width() / (nwidth * shapewidth),
                    self.height() / (nwidth * shapewidth))
        painter.translate(self.width() / 2, self.height() / 2)
        painter.scale(scale, scale)
        painter.translate(-((nwidth * shapewidth) / 2), -((nwidth * shapewidth) / 2))

        it = iter(self.masterhash)
        for dat1, dat2 in zip(it, it):
            dat = dat1 | (dat2 << 8)
            symbol = dat & 0x7
            x = ((dat >> 3) & 0x7) / 7 * (nwidth - 1) * shapewidth
            y = ((dat >> 6) & 0x7) / 7 * (nwidth - 1) * shapewidth
            r = ((dat >> 9) & 0x3) / 3
            g = ((dat >> 11) & 0x3) / 3
            b = ((dat >> 13) & 0x3) / 3
            painter.save()
            painter.translate(x + shapewidth / 2, y + shapewidth / 2)
            painter.fillPath(self.shapes[symbol], QtGui.QColor.fromRgbF(r, g, b))
            painter.restore()


class PySideUI:
    """Qt-based user interface for SuperGenPass."""

    def __init__(self, args):
        self.password = ''
        self.masterhash = None
        self.shapes = []

        _set_windows_app_id()  # must happen before any window is created
        # Qt takes the application name, and with it the X11 WM_CLASS that
        # desktops match against the desktop entry, from argv[0]. Given an
        # empty list, PySide6 names the application after this source file.
        self.app = QtWidgets.QApplication.instance() or \
            QtWidgets.QApplication([DESKTOP_FILE_NAME])
        self.app.setWindowIcon(QtGui.QIcon(ICON_PATH))
        QtGui.QGuiApplication.setDesktopFileName(DESKTOP_FILE_NAME)
        self.window = QtWidgets.QDialog()
        self.window.setWindowTitle('SuperGenPass')
        self.window.resize(440, 360)
        self.window.setWindowFlag(QtCore.Qt.WindowContextHelpButtonHint, False)

        css_path = os.path.join(data_dir, 'style.css')
        if os.path.exists(css_path):
            with open(css_path, encoding='utf-8') as handle:
                self.window.setStyleSheet(handle.read())

        self.f_domain = QtWidgets.QLineEdit()
        self.f_master = QtWidgets.QLineEdit()
        self.f_master.setEchoMode(QtWidgets.QLineEdit.Password)
        self.f_confirm = QtWidgets.QLineEdit()
        self.f_confirm.setEchoMode(QtWidgets.QLineEdit.Password)
        self.f_visualhash = VisualHashWidget()
        self.f_method = QtWidgets.QTabWidget()
        self.f_password = QtWidgets.QLabel()
        self.f_password.setWordWrap(True)
        self.f_password.setStyleSheet('font-weight: bold; font-size: 16px;')
        self.f_show_password = QtWidgets.QCheckBox('Show')
        self.f_pin = QtWidgets.QLabel()
        self.f_pin.setStyleSheet('font-weight: bold; font-size: 16px;')
        self.f_length = QtWidgets.QSpinBox()
        self.f_length.setRange(4, 88)
        self.f_pinlength = QtWidgets.QSpinBox()
        self.f_pinlength.setRange(3, 8)
        self.f_algorithm = QtWidgets.QComboBox()
        self.f_salt = QtWidgets.QLineEdit()
        self.f_apply = QtWidgets.QPushButton('OK')
        self.f_apply.setEnabled(False)
        self.f_cancel = QtWidgets.QPushButton('Cancel')
        self.f_expanders = []

        self.method = 1 if args.pin else 0
        self.f_method.addTab(self._build_password_tab(), 'Password')
        self.f_method.addTab(self._build_pin_tab(), 'PIN')
        self.f_method.setCurrentIndex(self.method)

        self.f_length.setValue(args.length)
        self.f_pinlength.setValue(args.pinlength)
        algs = []
        for alg in hashlib.algorithms_available:
            if alg.islower() or alg.lower() not in hashlib.algorithms_available:
                algs.append(alg)
        self.f_algorithm.addItems(algs)
        if args.algorithm in algs:
            self.f_algorithm.setCurrentText(args.algorithm)
        elif args.algorithm.lower() in algs:
            self.f_algorithm.setCurrentText(args.algorithm.lower())
        self.f_salt.setText(args.salt)

        domain = self._clipboard_text()
        if domain:
            self.f_domain.setText(domain)
            self.f_master.setFocus()
        else:
            self.f_domain.setFocus()

        self._connect_signals()

    def _build_password_tab(self):
        page = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(page)
        result_layout = QtWidgets.QHBoxLayout()
        result_layout.addWidget(QtWidgets.QLabel('Generated password:'))
        result_layout.addWidget(self.f_password, 1)
        result_layout.addWidget(self.f_show_password)
        layout.addLayout(result_layout)

        expander1 = QtWidgets.QGroupBox('Options')
        expander1.setCheckable(True)
        expander1.setChecked(False)
        self.f_expanders.append(expander1)
        grid = QtWidgets.QGridLayout(expander1)
        grid.addWidget(QtWidgets.QLabel('Length:'), 0, 0)
        grid.addWidget(self.f_length, 0, 1)
        grid.addWidget(QtWidgets.QLabel('Algorithm:'), 1, 0)
        grid.addWidget(self.f_algorithm, 1, 1)
        grid.addWidget(QtWidgets.QLabel('Salt:'), 2, 0)
        grid.addWidget(self.f_salt, 2, 1)
        layout.addWidget(expander1)
        expander1.toggled.connect(
            lambda checked, expander=expander1: self.on_options_toggled(checked, expander)
        )
        return page

    def _build_pin_tab(self):
        page = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(page)
        layout.addWidget(QtWidgets.QLabel('Generated PIN:'))
        layout.addWidget(self.f_pin)
        expander2 = QtWidgets.QGroupBox('Options')
        expander2.setCheckable(True)
        expander2.setChecked(False)
        self.f_expanders.append(expander2)
        grid = QtWidgets.QGridLayout(expander2)
        grid.addWidget(QtWidgets.QLabel('PIN length:'), 0, 0)
        grid.addWidget(self.f_pinlength, 0, 1)
        layout.addWidget(expander2)
        expander2.toggled.connect(
            lambda checked, expander=expander2: self.on_options_toggled(checked, expander)
        )
        return page

    def _connect_signals(self):
        self.f_domain.textChanged.connect(self.on_changed)
        self.f_master.textChanged.connect(self.on_changed)
        self.f_confirm.textChanged.connect(self.on_changed)
        self.f_salt.textChanged.connect(self.on_changed)
        self.f_length.valueChanged.connect(self.on_changed)
        self.f_pinlength.valueChanged.connect(self.on_changed)
        self.f_algorithm.currentIndexChanged.connect(self.on_changed)
        self.f_method.currentChanged.connect(self.on_method_changed)
        self.f_show_password.toggled.connect(self.on_show_password_toggled)
        self.f_apply.clicked.connect(self.on_apply)
        self.f_cancel.clicked.connect(self.on_cancel)

        form_layout = QtWidgets.QGridLayout()
        form_layout.addWidget(QtWidgets.QLabel('Domain:'), 0, 0)
        form_layout.addWidget(self.f_domain, 0, 1, 1, 2)
        form_layout.addWidget(QtWidgets.QLabel('Passphrase:'), 1, 0)
        form_layout.addWidget(self.f_master, 1, 1)
        form_layout.addWidget(self.f_confirm, 2, 1)
        form_layout.addWidget(self.f_visualhash, 1, 2, 2, 1)

        button_row = QtWidgets.QHBoxLayout()
        button_row.addStretch(1)
        button_row.addWidget(self.f_cancel)
        button_row.addWidget(self.f_apply)

        main_layout = QtWidgets.QVBoxLayout(self.window)
        main_layout.addLayout(form_layout)
        main_layout.addWidget(self.f_method)
        main_layout.addLayout(button_row)

        self.window.setLayout(main_layout)

    def _clipboard_text(self):
        clipboard = QtWidgets.QApplication.clipboard()
        for mode in (QtGui.QClipboard.Selection, QtGui.QClipboard.Clipboard):
            text = clipboard.text(mode)
            if text:
                domain = strip_domain(text)
                if domain:
                    return domain
        return ''

    def run(self):
        self.window.show()
        self.app.exec()

    def update_password(self):
        if self.method == 0:
            if self.f_show_password.isChecked():
                self.f_password.setText(self.password)
            else:
                hidden = '•' * int(self.f_length.value()) if self.password else ''
                self.f_password.setText(hidden)
        else:
            self.f_pin.setText(self.password)
        self.f_apply.setEnabled(bool(self.password))

    def on_cancel(self, *args):
        self.window.close()
        self.app.quit()

    def on_method_changed(self, index):
        self.method = index
        self.on_changed()

    def on_changed(self, *args):
        domain = self.f_domain.text()
        master = self.f_master.text()
        confirm = self.f_confirm.text()

        if master:
            masterhash = hashlib.sha1(master.encode()).digest()
        else:
            masterhash = None

        if masterhash != self.masterhash:
            self.masterhash = masterhash
            self.f_visualhash.set_masterhash(masterhash)

        if not confirm:
            confirm = master

        if master != confirm:
            self.f_confirm.setStyleSheet('QLineEdit { background-color: #f8d7da; color: #000; }')
        else:
            self.f_confirm.setStyleSheet('')

        if domain and master and master == confirm:
            salted_master = master + self.f_salt.text()
            if self.method == 0:
                self.password = generate(salted_master, domain,
                                         int(self.f_length.value()),
                                         self.f_algorithm.currentText())
            else:
                self.password = generate_pin(salted_master, domain,
                                            int(self.f_pinlength.value()))
        else:
            self.password = ''
        self.update_password()

    def on_show_password_toggled(self, checked):
        self.update_password()

    def on_options_toggled(self, checked, sender=None):
        if sender is None:
            return

        for expander in self.f_expanders:
            if expander is sender:
                continue
            expander.blockSignals(True)
            expander.setChecked(False)
            expander.blockSignals(False)

        self.window.adjustSize()

    def on_apply(self):
        clipboard = QtWidgets.QApplication.clipboard()
        clipboard.setText(self.password)
        QtCore.QTimer.singleShot(120000, self.on_timeout)
        self.window.hide()

    def on_timeout(self):
        clipboard = QtWidgets.QApplication.clipboard()
        if clipboard.text() == self.password:
            clipboard.clear()
        self.app.quit()
