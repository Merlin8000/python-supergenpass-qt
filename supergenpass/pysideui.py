# SuperGenPass PySide6 User Interface
# Copyright (C) 2026  Paul Dunbar <merlin@ethernaut.net>
# Copyright (C) 2012-2013  Vianney le Clément de Saint-Marcq <vleclement@gmail.com>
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

import hashlib
import math
import os
import subprocess
import sys

from PySide6 import QtCore, QtGui, QtWidgets

# QMimeData moved from QtGui to QtCore in Qt 6.9.
try:
    from PySide6.QtCore import QMimeData
except ImportError:  # Qt < 6.9
    from PySide6.QtGui import QMimeData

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


class CollapsibleGroup(QtWidgets.QWidget):
    """Accordion-style collapsible group without a checkbox."""

    def __init__(self, title, parent=None):
        super().__init__(parent)
        self._checked = False
        self._content = None

        layout = QtWidgets.QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        header = QtWidgets.QPushButton(title)
        header.setCheckable(True)
        header.setChecked(False)
        header.setStyleSheet(
            'QPushButton { text-align: left; padding: 6px; border: none; '
            'background: transparent; font-weight: bold; }'
            'QPushButton::checked { background: transparent; }'
        )
        header.toggled.connect(self._on_toggled)
        layout.addWidget(header)
        self._header = header

        container = QtWidgets.QFrame()
        container.setLayout(QtWidgets.QVBoxLayout())
        layout.addWidget(container)
        self._content = container

    @property
    def content_layout(self):
        return self._content.layout()

    def isChecked(self):
        return self._checked

    def setChecked(self, value):
        self._checked = value
        self._header.blockSignals(True)
        self._header.setChecked(value)
        self._header.blockSignals(False)
        self._content.setVisible(value)

    def _on_toggled(self, checked):
        self._checked = checked
        self._content.setVisible(checked)
        self.emit_toggled(checked)

    def emit_toggled(self, checked):
        if hasattr(self, '_callback') and self._callback:
            self._callback(checked, self)

    def setCallback(self, callback):
        self._callback = callback


class VisualHashWidget(QtWidgets.QWidget):
    """Draw a visual hash of the master passphrase."""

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

    # Fallback for how long the copied password stays on the clipboard before
    # it is cleared (in seconds), used when args carries no clipboard_timeout
    # (e.g. when PySideUI is constructed directly in tests).
    DEFAULT_CLIPBOARD_TIMEOUT_S = 30

    def __init__(self, args):
        self.password = ''
        self.masterhash = None
        self.shapes = []

        # How long the copied password stays on the clipboard before it is
        # cleared, in milliseconds. A short timeout does NOT stop clipboard
        # managers from keeping a copy of the password (they capture it the
        # instant it is set); it only limits how long the password sits in
        # the clipboard for other software to read.
        self.clipboard_timeout_ms = (
            getattr(args, 'clipboard_timeout', self.DEFAULT_CLIPBOARD_TIMEOUT_S) * 1000
        )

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

        self.window.setWindowIcon(QtGui.QIcon(ICON_PATH))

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

        if args.domain:
            # A domain given on the command line wins over the clipboard.
            domain = args.domain
            if args.strip:
                stripped = strip_domain(domain)
                if stripped:
                    domain = stripped
                # strip_domain() returns None for names it does not recognize
                # (e.g. a single label such as "localhost"); keep the raw text
                # so the user can see and correct it.
        else:
            domain = self._clipboard_text()
        if domain:
            self.f_domain.setText(domain)

        self._connect_signals()

        # Pressing Enter in any field must trigger "OK".
        # Without an explicit default, Qt picks the first auto-default button in
        # tab order, which is "Cancel": Enter then quit without copying anything.
        self.f_apply.setDefault(True)

        # Set the initial focus only now that the widgets are inside the dialog;
        # a setFocus() call made before the layout exists is lost on re-parenting.
        (self.f_master if domain else self.f_domain).setFocus()

    def _build_password_tab(self):
        page = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(page)
        result_layout = QtWidgets.QHBoxLayout()
        result_layout.addWidget(QtWidgets.QLabel('Generated password:'))
        result_layout.addWidget(self.f_password, 1)
        result_layout.addWidget(self.f_show_password)
        layout.addLayout(result_layout)

        expander1 = CollapsibleGroup('Options')
        self.f_expanders.append(expander1)
        grid = QtWidgets.QGridLayout()
        grid.addWidget(QtWidgets.QLabel('Length:'), 0, 0)
        grid.addWidget(self.f_length, 0, 1)
        grid.addWidget(QtWidgets.QLabel('Algorithm:'), 1, 0)
        grid.addWidget(self.f_algorithm, 1, 1)
        grid.addWidget(QtWidgets.QLabel('Salt:'), 2, 0)
        grid.addWidget(self.f_salt, 2, 1)
        expander1.content_layout.addLayout(grid)
        layout.addWidget(expander1)
        expander1.setCallback(
            lambda checked, expander=expander1: self.on_options_toggled(checked, expander)
        )
        return page

    def _build_pin_tab(self):
        page = QtWidgets.QWidget()
        layout = QtWidgets.QVBoxLayout(page)
        layout.addWidget(QtWidgets.QLabel('Generated PIN:'))
        layout.addWidget(self.f_pin)
        expander2 = CollapsibleGroup('Options')
        self.f_expanders.append(expander2)
        grid = QtWidgets.QGridLayout()
        grid.addWidget(QtWidgets.QLabel('PIN length:'), 0, 0)
        grid.addWidget(self.f_pinlength, 0, 1)
        expander2.content_layout.addLayout(grid)
        layout.addWidget(expander2)
        expander2.setCallback(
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

        warning = QtWidgets.QLabel(
            'Warning: your clipboard manager (CopyQ, Ditto, etc.) may keep a '
            'copy of the password even after this window clears the clipboard. '
            'The password is tagged as secret so Klipper skips it, but other '
            'managers may not; stop yours before generating, or see the README '
            'for per-manager options.'
        )
        warning.setWordWrap(True)
        warning.setStyleSheet('color: #b35c00;')

        button_row = QtWidgets.QHBoxLayout()
        button_row.addStretch(1)
        button_row.addWidget(self.f_cancel)
        button_row.addWidget(self.f_apply)

        main_layout = QtWidgets.QVBoxLayout(self.window)
        main_layout.addLayout(form_layout)
        main_layout.addWidget(self.f_method)
        main_layout.addWidget(warning)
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
        # Qt's read came back empty; on Wayland that can mean the compositor
        # never delivered the selection to Qt, not that there is no text.
        text = self._wayland_clipboard_text()
        if text:
            domain = strip_domain(text)
            if domain:
                return domain
        return ''

    def _wayland_clipboard_text(self):
        """Read the clipboard with wl-paste, as a Wayland-only fallback.

        Some Wayland compositors (observed with KWin 6.7) deliver the
        clipboard selection only through the ext-data-control protocol, which
        some Qt builds never bind; Qt's classic wl_data_device clipboard then
        never receives a selection event and QClipboard.text() keeps returning
        an empty string even though the user has copied text. wl-paste reads
        the same selection via ext-data-control, so it succeeds where Qt
        fails. The fallback is only attempted when Qt's own read came back
        empty, so working setups (X11, Windows, healthy Wayland) never pay
        for the subprocess.
        """
        if QtWidgets.QApplication.platformName() != 'wayland':
            return ''
        try:
            proc = subprocess.run(
                ['wl-paste', '--no-newline'],
                capture_output=True, timeout=2)
        except (OSError, subprocess.SubprocessError):
            return ''  # wl-paste missing, or it hung
        if proc.returncode != 0:
            return ''
        return proc.stdout.decode('utf-8', 'replace')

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
        if not self.password:
            return
        clipboard = QtWidgets.QApplication.clipboard()
        # Tag the data with x-kde-passwordManagerHint so Klipper treats it as
        # a password and keeps it out of its history. KeePassXC,
        # KWalletManager and QtPass use the same hint; on Wayland the
        # equivalent is wl-copy --sensitive.
        mime_data = QMimeData()
        mime_data.setText(self.password)
        mime_data.setData('x-kde-passwordManagerHint', b'secret')
        clipboard.setMimeData(mime_data)
        # The window is only hidden, not closed, so the process stays alive and
        # keeps owning the clipboard until on_timeout() wipes it and quits.
        QtCore.QTimer.singleShot(self.clipboard_timeout_ms, self.on_timeout)
        self.window.hide()

    def on_timeout(self):
        clipboard = QtWidgets.QApplication.clipboard()
        if clipboard.text() == self.password:
            clipboard.clear()
        self.app.quit()
