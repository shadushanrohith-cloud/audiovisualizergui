"""VOXY side login / register panel."""
import hashlib
import hmac
import json
import os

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

USERS_FILE = os.path.join(os.path.expanduser("~"), ".voxy_users.json")


PANEL_WIDTH = 380


def load_users():
    if not os.path.exists(USERS_FILE):
        return {}
    with open(USERS_FILE, encoding="utf-8") as f:
        return json.load(f)


def hash_password(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000).hex()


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
            #panel { background: #000000; border-left: 1px solid rgba(255,255,255,0.4); }
            QLabel { color: #ffffff; background: transparent; }
            QLineEdit {
                background: #0d0d0d; color: #ffffff; padding: 10px;
                border: 1px solid rgba(255,255,255,0.3); border-radius: 8px;
            }
            QLineEdit:focus { border-color: #ffffff; }
            QPushButton { color: #aaaaaa; background: transparent; border: none; padding: 8px; }
            QPushButton:hover, QPushButton:focus { color: #ffffff; }
            #submit { background: #ffffff; color: #000000; border-radius: 18px;
                      padding: 10px; font-weight: bold; }
            #submit:hover, #submit:focus { background: #cccccc; }
        """)

        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.setSpacing(12)

        layout.addSpacing(60)

        self.title = QLabel()
        self.title.setStyleSheet("font-size: 26px; font-weight: bold;")
        layout.addWidget(self.title)

        self.username = QLineEdit(placeholderText="Username")
        self.password = QLineEdit(placeholderText="Password")
        self.confirm = QLineEdit(placeholderText="Confirm password")
        for field in (self.username, self.password, self.confirm):
            field.returnPressed.connect(self.submit)
            layout.addWidget(field)
        self.password.setEchoMode(QLineEdit.Password)
        self.confirm.setEchoMode(QLineEdit.Password)

        self.message = QLabel(wordWrap=True)
        self.message.setStyleSheet("color: #ff8080;")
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
        name = self.username.text().strip()
        password = self.password.text()
        if not name or not password:
            self.message.setText("Enter a username and password.")
            return
        try:
            users = load_users()
            key = name.lower()
            if self.signup_mode:
                if key in users:
                    self.message.setText("That username is taken. Choose another.")
                    return
                if len(password) < 8:
                    self.message.setText("Use at least 8 characters for the password.")
                    return
                if password != self.confirm.text():
                    self.message.setText("The passwords don't match.")
                    return
                salt = os.urandom(16)
                users[key] = {"salt": salt.hex(), "hash": hash_password(password, salt)}
                with open(USERS_FILE, "w", encoding="utf-8") as f:
                    json.dump(users, f)
            else:
                user = users.get(key)
                if not user or not hmac.compare_digest(
                        user["hash"], hash_password(password, bytes.fromhex(user["salt"]))):
                    self.message.setText("Wrong username or password.")
                    return
        except (OSError, ValueError, KeyError):
            self.message.setText(f"Can't read or save accounts. Check {USERS_FILE}")
            return
        self.username.clear()
        self.logged_in.emit(name)
        self.close_panel()
