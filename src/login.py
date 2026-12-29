
"""VOXY side login / register panel."""

import re

from PySide6.QtCore import (
    Qt,
    QEvent,
    QPoint,
    QPropertyAnimation,
    QEasingCurve,
    Signal
)

from PySide6.QtGui import (
    QKeySequence,
    QShortcut,
    QIcon,
    QPixmap,
    QPainter,
    QColor,
    QPen
)

from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QLineEdit
)

import settings
import supabase_auth
import theme


PANEL_WIDTH = 380


# =========================================================
# PASSWORD EYE ICON
# =========================================================

def eye_icon(slashed=False):

    pixmap = QPixmap(32, 32)
    pixmap.fill(Qt.transparent)

    painter = QPainter(pixmap)
    painter.setRenderHint(QPainter.Antialiasing)

    painter.setPen(
        QPen(QColor("#9a9a9a"), 2.5)
    )

    painter.drawEllipse(3, 9, 26, 14)
    painter.drawEllipse(12, 12, 8, 8)

    if slashed:
        painter.drawLine(6, 27, 26, 5)

    painter.end()

    return QIcon(pixmap)


def add_eye(field):

    action = field.addAction(
        eye_icon(False),
        QLineEdit.TrailingPosition
    )

    def toggle():

        hidden = (
            field.echoMode() == QLineEdit.Password
        )

        field.setEchoMode(
            QLineEdit.Normal
            if hidden
            else QLineEdit.Password
        )

        action.setIcon(
            eye_icon(hidden)
        )

    action.triggered.connect(toggle)


# =========================================================
# LOGIN PANEL
# =========================================================

class LoginPanel(QWidget):

    logged_in = Signal(str)

    def __init__(self, parent=None):

        super().__init__(parent)

        self.setObjectName("loginOverlay")

        self.signup_mode = False
        self.closing = False

        self.setAttribute(
            Qt.WA_StyledBackground,
            True
        )

        # -------------------------------------------------
        # DIM OVERLAY
        # -------------------------------------------------

        self.dim = QWidget(self)

        self.dim.setObjectName("loginDim")

        self.dim.setAttribute(
            Qt.WA_StyledBackground,
            True
        )

        self.dim.setStyleSheet("""
            background-color: rgba(0, 0, 0, 165);
        """)

        # -------------------------------------------------
        # SLIDING PANEL
        # -------------------------------------------------

        self.panel = QFrame(self)

        self.panel.setObjectName(
            "loginSlidingPanel"
        )

        layout = QVBoxLayout(self.panel)

        layout.setContentsMargins(
            32, 24, 32, 32
        )

        layout.setSpacing(12)

        layout.addSpacing(60)

        # TITLE

        self.title = QLabel(
            objectName="title"
        )

        layout.addWidget(self.title)

        # EMAIL / LOGIN USERNAME

        self.username = QLineEdit(
            placeholderText="Email"
        )

        layout.addWidget(self.username)

        # SIGNUP USERNAME

        self.signup_username = QLineEdit(
            placeholderText="Username"
        )

        layout.addWidget(self.signup_username)

        # PASSWORD

        self.password = QLineEdit(
            placeholderText="Password"
        )

        self.password.setEchoMode(
            QLineEdit.Password
        )

        add_eye(self.password)

        layout.addWidget(self.password)

        # CONFIRM PASSWORD

        self.confirm = QLineEdit(
            placeholderText="Confirm password"
        )

        self.confirm.setEchoMode(
            QLineEdit.Password
        )

        add_eye(self.confirm)

        layout.addWidget(self.confirm)

        # ENTER KEY

        for field in (
            self.username,
            self.signup_username,
            self.password,
            self.confirm
        ):

            field.returnPressed.connect(
                self.submit
            )

        # ERROR MESSAGE

        self.message = QLabel(
            wordWrap=True,
            objectName="error"
        )

        layout.addWidget(self.message)

        # SUBMIT BUTTON

        self.submit_btn = QPushButton(
            objectName="submit"
        )

        self.submit_btn.clicked.connect(
            self.submit
        )

        layout.addWidget(self.submit_btn)

        # SWITCH LOGIN / SIGNUP

        self.switch_btn = QPushButton()

        self.switch_btn.clicked.connect(
            lambda: self.set_mode(
                not self.signup_mode
            )
        )

        layout.addWidget(self.switch_btn)

        layout.addStretch()

        # -------------------------------------------------
        # ANIMATION
        # -------------------------------------------------

        self.anim = QPropertyAnimation(
            self.panel,
            b"pos",
            self
        )

        self.anim.setDuration(280)

        self.anim.setEasingCurve(
            QEasingCurve.OutCubic
        )

        self.anim.finished.connect(
            self._finished
        )

        # -------------------------------------------------
        # ESCAPE SHORTCUT
        # -------------------------------------------------

        self.escape_shortcut = QShortcut(
            QKeySequence(Qt.Key_Escape),
            self
        )

        self.escape_shortcut.setContext(
            Qt.WidgetWithChildrenShortcut
        )

        self.escape_shortcut.activated.connect(
            self.close_panel
        )

        # -------------------------------------------------
        # APPLICATION EVENT FILTER
        # -------------------------------------------------

        self.app = QApplication.instance()

        if self.app:

            self.app.installEventFilter(
                self
            )

        # INITIALIZE

        self.apply_theme()

        self.set_mode(False)

        self.hide()

    # =====================================================
    # PANEL WIDTH
    # =====================================================

    def get_panel_width(self):

        return theme.scale(PANEL_WIDTH)

    # =====================================================
    # THEME
    # =====================================================

    def apply_theme(self):

        light = (
            settings.get(
                "appearance.theme",
                "Dark"
            ) == "Light"
        )

        if light:

            self.panel.setStyleSheet("""
                QFrame#loginSlidingPanel {
                    background-color: #ffffff;
                    border-left: 1px solid #dddddd;
                }

                QLabel#title {
                    color: #171717;
                    font-size: 25px;
                    font-weight: bold;
                }

                QLabel#error {
                    color: #dc2626;
                    font-size: 12px;
                }

                QLineEdit {
                    background-color: #f5f5f5;
                    color: #171717;
                    border: 1px solid #dddddd;
                    border-radius: 8px;
                    padding: 12px;
                    font-size: 14px;
                }

                QLineEdit:focus {
                    border: 1px solid #777777;
                }

                QPushButton#submit {
                    background-color: #171717;
                    color: white;
                    border: none;
                    border-radius: 8px;
                    padding: 13px;
                    font-size: 14px;
                    font-weight: bold;
                }

                QPushButton#submit:hover {
                    background-color: #333333;
                }

                QPushButton {
                    background: transparent;
                    color: #555555;
                    border: none;
                    padding: 8px;
                }

                QPushButton:hover {
                    color: #000000;
                }
            """)

        else:

            self.panel.setStyleSheet("""
                QFrame#loginSlidingPanel {
                    background-color: #141414;
                    border-left: 1px solid #333333;
                }

                QLabel#title {
                    color: #efefef;
                    font-size: 25px;
                    font-weight: bold;
                }

                QLabel#error {
                    color: #ff6b6b;
                    font-size: 12px;
                }

                QLineEdit {
                    background-color: #202020;
                    color: #efefef;
                    border: 1px solid #383838;
                    border-radius: 8px;
                    padding: 12px;
                    font-size: 14px;
                }

                QLineEdit:focus {
                    border: 1px solid #888888;
                }

                QPushButton#submit {
                    background-color: #eeeeee;
                    color: #111111;
                    border: none;
                    border-radius: 8px;
                    padding: 13px;
                    font-size: 14px;
                    font-weight: bold;
                }

                QPushButton#submit:hover {
                    background-color: #cccccc;
                }

                QPushButton {
                    background: transparent;
                    color: #aaaaaa;
                    border: none;
                    padding: 8px;
                }

                QPushButton:hover {
                    color: #ffffff;
                }
            """)

    # =====================================================
    # LOGIN / SIGNUP MODE
    # =====================================================

    def set_mode(self, signup):

        self.signup_mode = signup

        self.title.setText(
            "Create account"
            if signup
            else "Log in"
        )

        self.submit_btn.setText(
            "Sign up"
            if signup
            else "Log in"
        )

        self.switch_btn.setText(
            "Have an account? Log in"
            if signup
            else "New to VOXY? Sign up"
        )

        self.username.setPlaceholderText(
            "Email" if signup else "Email or username"
        )

        self.signup_username.setVisible(signup)
        self.confirm.setVisible(signup)

        self.password.clear()
        self.signup_username.clear()
        self.confirm.clear()
        self.message.clear()

    # =====================================================
    # OPEN PANEL
    # =====================================================

    def open_panel(self, signup=False):

        self.anim.stop()

        self.closing = False

        self.set_mode(signup)

        self._fit()

        panel_width = self.get_panel_width()

        self.panel.move(
            self.width(),
            0
        )

        self.show()

        self.dim.show()
        self.panel.show()

        self.raise_()

        self.dim.lower()
        self.panel.raise_()

        self._slide(
            self.width(),
            self.width() - panel_width
        )

        self.username.setFocus()

    # =====================================================
    # CLOSE PANEL
    # =====================================================

    def close_panel(self):

        if self.closing:
            return

        if not self.isVisible():
            return

        self.closing = True

        self._slide(
            self.panel.x(),
            self.width()
        )

    # =====================================================
    # SLIDE ANIMATION
    # =====================================================

    def _slide(self, start, end):

        self.anim.stop()

        self.anim.setStartValue(
            QPoint(start, 0)
        )

        self.anim.setEndValue(
            QPoint(end, 0)
        )

        self.anim.start()

    # =====================================================
    # ANIMATION FINISHED
    # =====================================================

    def _finished(self):

        if self.closing:

            self.password.clear()
            self.confirm.clear()
            self.signup_username.clear()

            self.panel.hide()
            self.dim.hide()

            self.panel.move(
                self.width(),
                0
            )

            self.hide()

            self.closing = False

    # =====================================================
    # FIT OVERLAY AND PANEL
    # =====================================================

    def _fit(self):

        parent = self.parentWidget()

        if not parent:
            return

        self.setGeometry(
            parent.rect()
        )

        self.dim.setGeometry(
            self.rect()
        )

        panel_width = self.get_panel_width()

        self.panel.resize(
            panel_width,
            self.height()
        )

    # =====================================================
    # RESIZE PANEL
    # =====================================================

    def resize_panel(self):

        self.anim.stop()

        self._fit()

        panel_width = self.get_panel_width()

        if self.closing:

            self.panel.move(
                self.width(),
                0
            )

        elif self.isVisible():

            self.panel.move(
                self.width() - panel_width,
                0
            )

            self.dim.lower()
            self.panel.raise_()

        else:

            self.panel.move(
                self.width(),
                0
            )

    # =====================================================
    # EVENT FILTER
    # =====================================================

    def eventFilter(self, obj, event):

        # PARENT RESIZE

        if (
            obj is self.parentWidget()
            and event.type() == QEvent.Resize
        ):

            self.resize_panel()

        # OUTSIDE CLICK

        if (
            self.isVisible()
            and not self.closing
            and event.type()
            == QEvent.MouseButtonPress
            and isinstance(obj, QWidget)
        ):

            parent = self.parentWidget()

            if (
                parent
                and obj.window() == parent.window()
            ):

                click_position = (
                    event.globalPosition().toPoint()
                )

                panel_position = (
                    self.panel.mapToGlobal(
                        QPoint(0, 0)
                    )
                )

                panel_rect = (
                    self.panel.rect().translated(
                        panel_position
                    )
                )

                if not panel_rect.contains(
                    click_position
                ):

                    self.close_panel()

        return super().eventFilter(
            obj,
            event
        )


    # =====================================================
    # SUBMIT LOGIN / SIGNUP
    # =====================================================

    def submit(self):

        identifier = (
            self.username.text()
            .strip()
            .lower()
        )

        password = self.password.text()

        if not identifier or not password:

            self.message.setText(
                "Enter your email/username and password."
            )

            return

        if self.signup_mode:

            email = identifier

            username = (
                self.signup_username.text()
                .strip()
                .lower()
            )

            if "@" not in email:

                self.message.setText(
                    "Enter a valid email address."
                )

                return

            if not re.fullmatch(
                r"[a-z0-9_]{3,20}",
                username
            ):

                self.message.setText(
                    "Username must be 3-20 characters. "
                    "Use lowercase letters, numbers and underscore."
                )

                return

            if len(password) < 8:

                self.message.setText(
                    "Use at least 8 characters for the password."
                )

                return

            if password != self.confirm.text():

                self.message.setText(
                    "The passwords don't match."
                )

                return

            data, error = supabase_auth.sign_up(
                email,
                username,
                password
            )

            if error:

                self.message.setText(error)
                return

            self.set_mode(False)

            self.message.setText(
                "Check your email to confirm your account, then log in."
            )

            return

        else:

            data, error = supabase_auth.sign_in(
                identifier,
                password
            )

            if error:

                self.message.setText(error)
                return

            if data:

                name = data.get("name") or identifier

                self.username.clear()
                self.signup_username.clear()

                self.logged_in.emit(name)
                self.close_panel()

                return

            self.message.setText(
                "Login failed. Please try again."
            )

    # =====================================================
    # CLEANUP
    # =====================================================

    def cleanup(self):

        if self.app:

            self.app.removeEventFilter(
                self
            )
