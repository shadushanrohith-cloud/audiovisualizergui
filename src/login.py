"""VOXY side login / register panel."""

from PySide6.QtCore import (
    Qt, QEvent, QPoint, QPropertyAnimation, QEasingCurve, Signal
)
from PySide6.QtGui import (
    QKeySequence,
    QShortcut
)
from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QLineEdit
)

from PySide6.QtGui import QIcon, QPixmap, QPainter, QColor, QPen

import re

import supabase_auth


def eye_icon(slashed):
    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.transparent)
    p = QPainter(pixmap)
    p.setRenderHint(QPainter.Antialiasing)
    p.setPen(QPen(QColor("#9a9a9a"), 2.5))
    p.drawEllipse(3, 9, 26, 14)
    p.drawEllipse(12, 12, 8, 8)
    if slashed:
        p.drawLine(6, 27, 26, 5)
    p.end()
    return QIcon(pixmap)


def add_eye(field):
    """Eye button inside a password box to show or hide the text."""
    action = field.addAction(eye_icon(False), QLineEdit.TrailingPosition)

    def toggle():
        hidden = field.echoMode() == QLineEdit.Password
        field.setEchoMode(QLineEdit.Normal if hidden else QLineEdit.Password)
        action.setIcon(eye_icon(hidden))

    action.triggered.connect(toggle)



PANEL_WIDTH = 380


class LoginPanel(QWidget):
    """Dimmed overlay with a column that slides in from the right."""

    logged_in = Signal(str)

    def __init__(self, parent):
        super().__init__(parent)
        self.signup_mode = False

        self.dim = QWidget(self)
        self.dim.setStyleSheet("background: rgba(0, 0, 0, 0.65);")

        self.panel = QFrame(self)
        self.panel.setObjectName("panel")
        self.panel.setStyleSheet("""
            #panel { background: #141414; border-left: 1px solid rgba(255,255,255,0.08); }
            QLabel { color: #cccccc; background: transparent; font-family: 'Segoe UI'; }
            QLabel#title { color: #ffffff; font-size: 24px; font-weight: 600; }
            QLabel#error { color: #ff8080; }
            QLineEdit {
                background: #1b1b1b; color: #ffffff; padding: 9px 10px;
                font-family: 'Segoe UI'; placeholder-text-color: #9a9a9a;
                border: 1px solid rgba(255,255,255,0.12); border-radius: 8px;
            }
            QLineEdit:focus { border-color: #d3d3d3; }
            QPushButton {
                background: #141414; color: #ffffff; padding: 9px;
                font-family: 'Segoe UI';
                border: 1px solid rgba(255,255,255,0.08); border-radius: 8px;
            }
            QPushButton:hover, QPushButton:focus { background: #1b1b1b; border-color: #d3d3d3; }
            QPushButton:disabled { background: #2a2a2a; color: #777777; border-color: #2a2a2a; }
            #submit { background: #d3d3d3; color: #111111; border: none; font-weight: 600; }
            #submit:hover, #submit:focus { background: #ffffff; }
            #submit:disabled { background: #2a2a2a; color: #777777; }
        """)

        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.setSpacing(12)

        layout.addSpacing(60)

        self.title = QLabel(objectName="title")
        layout.addWidget(self.title)

        self.username = QLineEdit(placeholderText="Email or username")
        self.handle = QLineEdit(placeholderText="Username (3-20: a-z, 0-9, _)")
        self.password = QLineEdit(placeholderText="Password")
        self.confirm = QLineEdit(placeholderText="Confirm password")
        for field in (self.username, self.handle, self.password, self.confirm):
            field.returnPressed.connect(self.submit)
            layout.addWidget(field)
        self.password.setEchoMode(QLineEdit.Password)
        add_eye(self.password)
        self.confirm.setEchoMode(QLineEdit.Password)
        add_eye(self.confirm)

        self.message = QLabel(wordWrap=True, objectName="error")
        layout.addWidget(self.message)

        self.submit_btn = QPushButton(objectName="submit")
        self.submit_btn.clicked.connect(self.submit)
        layout.addWidget(self.submit_btn)

        self.switch_btn = QPushButton()
        self.switch_btn.clicked.connect(lambda: self.set_mode(not self.signup_mode))
        layout.addWidget(self.switch_btn)
        layout.addStretch()

        self.anim = QPropertyAnimation(self.panel, b"pos", self)
        self.anim.setDuration(280)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.finished.connect(self._finished)
        self.closing = False

        QShortcut(QKeySequence(Qt.Key_Escape), self,
                  activated=self.close_panel, context=Qt.WidgetWithChildrenShortcut)
        self.dim.installEventFilter(self)
        parent.installEventFilter(self)
        self.hide()

    def set_mode(self, signup):
        self.signup_mode = signup
        self.title.setText("Create account" if signup else "Log in")
        self.submit_btn.setText("Sign up" if signup else "Log in")
        self.switch_btn.setText("Have an account? Log in" if signup else "New to VOXY? Sign up")
        self.confirm.setVisible(signup)
        self.handle.setVisible(signup)
        self.username.setPlaceholderText("Email" if signup else "Email or username")
        self.handle.clear()
        self.password.clear()
        self.confirm.clear()
        self.message.clear()

    def open_panel(self, signup=False):
        self.set_mode(signup)
        self.closing = False
        self._fit()
        self.show()
        self.raise_()
        self._slide(self.width(), self.width() - PANEL_WIDTH)
        self.username.setFocus()

    def close_panel(self):
        self.closing = True
        self._slide(self.panel.x(), self.width())

    def _slide(self, start, end):
        self.anim.stop()
        self.anim.setStartValue(QPoint(start, 0))
        self.anim.setEndValue(QPoint(end, 0))
        self.anim.start()

    def _finished(self):
        if self.closing:
            self.password.clear()
            self.confirm.clear()
            self.hide()

    def _fit(self):
        self.setGeometry(self.parentWidget().rect())
        self.dim.setGeometry(self.rect())
        self.panel.resize(PANEL_WIDTH, self.height())

    def eventFilter(self, obj, event):
        if obj is self.parentWidget() and event.type() == QEvent.Resize:
            self.anim.stop()
            self._fit()
            self.panel.move(self.width() - PANEL_WIDTH, 0)
            if self.closing:
                self.hide()
        elif obj is self.dim and event.type() == QEvent.MouseButtonPress:
            self.close_panel()
            return True
        return super().eventFilter(obj, event)

    def submit(self):
        identifier = self.username.text().strip().lower()
        password = self.password.text()
        if not identifier or not password:
            self.message.setText("Enter your email or username and your password.")
            return
        if self.signup_mode:
            username = self.handle.text().strip().lower()
            if "@" not in identifier:
                self.message.setText("Enter a valid email address.")
                return
            if not re.fullmatch(r"[a-z0-9_]{3,20}", username):
                self.message.setText("Username: 3 to 20 letters, numbers or _.")
                return
            if len(password) < 8:
                self.message.setText("Use at least 8 characters for the password.")
                return
            if password != self.confirm.text():
                self.message.setText("The passwords don't match.")
                return
            info, error = supabase_auth.sign_up(identifier, username, password)
        else:
            info, error = supabase_auth.sign_in(identifier, password)
        if error:
            self.message.setText(error)
            return
        if self.signup_mode and not info["confirmed"]:
            # Supabase is waiting for the email to be confirmed.
            self.set_mode(False)
            self.message.setText("Check your email to confirm your account, then log in.")
            return
        self.username.clear()
        self.logged_in.emit(info["name"])
        self.close_panel()
