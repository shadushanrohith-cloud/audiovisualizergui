import hashlib
import hmac
import json
import sys
import os

from PySide6.QtCore import (
    Qt, QRect, QEvent, QPoint, QPropertyAnimation, QEasingCurve, Signal, QSize, QPointF, QRectF
)
from PySide6.QtGui import (
    QFont,
    QPixmap,
    QPainter,
    QColor,
    QLinearGradient,
    QKeySequence,
    QIcon,
    QPen,
    QShortcut
)
from PySide6.QtWidgets import (
    QApplication,
    QMainWindow,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QSizePolicy,
    QStackedWidget,
    QLineEdit
)

# ============================================================
# IMPORT PAGES
# ============================================================

from visuals import VisualsPage
from tracks import TracksPage
from live import LivePage
from output import OutputPage
from about_us import AboutPage


# ============================================================
# FEATURE CARD
# ============================================================

class FeatureCard(QFrame):

    def __init__(self, title, desc, parent=None):

        super().__init__(parent)

        self.setStyleSheet("""
            QFrame {
                background-color: #141414;
                border: 1px solid rgba(255, 255, 255, 0.07);
                border-radius: 20px;
            }

            QFrame:hover {
                border: 1px solid #d3d3d3;
                background-color: #1b1b1b;
            }
        """)

        self.setMinimumSize(
            220,
            150
        )

        self.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed
        )

        layout = QVBoxLayout(self)

        layout.setContentsMargins(
            16,
            16,
            16,
            16
        )

        layout.setSpacing(6)

        # Title
        title_label = QLabel(title)

        title_label.setFont(
            QFont(
                "Segoe UI",
                11,
                QFont.Bold
            )
        )

        title_label.setStyleSheet("""
            color: #ffffff;
            border: none;
            background: transparent;
        """)

        # Description
        desc_label = QLabel(desc)

        desc_label.setFont(
            QFont(
                "Segoe UI",
                9
            )
        )

        desc_label.setWordWrap(True)

        desc_label.setStyleSheet("""
            color: #aaaaaa;
            border: none;
            background: transparent;
        """)

        # Learn more
        learn_more_label = QLabel(
            "Learn more"
        )

        learn_more_label.setFont(
            QFont(
                "Segoe UI",
                9
            )
        )

        learn_more_label.setStyleSheet("""
            color: #aaaaaa;
            border: none;
            background: transparent;
        """)

        layout.addWidget(
            title_label
        )

        layout.addWidget(
            desc_label
        )

        layout.addStretch()

        layout.addWidget(
            learn_more_label
        )


# ============================================================
# BACKGROUND
# ============================================================

class BackgroundWidget(QWidget):

    def __init__(
        self,
        image_path,
        image_ratio=0.45,
        parent=None
    ):

        super().__init__(parent)

        self._pixmap = None
        self._image_ratio = image_ratio

        if image_path and os.path.exists(image_path):

            pm = QPixmap(image_path)

            if not pm.isNull():
                self._pixmap = pm

    def paintEvent(self, event):

        painter = QPainter(self)

        painter.setRenderHint(
            QPainter.SmoothPixmapTransform
        )

        # Black background
        painter.fillRect(
            self.rect(),
            QColor("#000000")
        )

        # Right-side image
        if self._pixmap is not None:

            split_x = int(
                self.width()
                * self._image_ratio
            )

            image_rect = QRect(
                split_x,
                0,
                self.width() - split_x,
                self.height()
            )

            if (
                image_rect.width() > 0
                and image_rect.height() > 0
            ):

                scaled = self._pixmap.scaled(
                    image_rect.size(),
                    Qt.KeepAspectRatioByExpanding,
                    Qt.SmoothTransformation
                )

                src_x = max(
                    0,
                    (
                        scaled.width()
                        - image_rect.width()
                    ) // 2
                )

                src_y = max(
                    0,
                    (
                        scaled.height()
                        - image_rect.height()
                    ) // 2
                )

                painter.drawPixmap(
                    image_rect,
                    scaled,
                    QRect(
                        src_x,
                        src_y,
                        image_rect.width(),
                        image_rect.height()
                    )
                )

                # Black fade
                feather_w = min(
                    180,
                    image_rect.width() // 3
                )

                if feather_w > 0:

                    gradient = QLinearGradient(
                        split_x,
                        0,
                        split_x + feather_w,
                        0
                    )

                    gradient.setColorAt(
                        0.0,
                        QColor(0, 0, 0, 255)
                    )

                    gradient.setColorAt(
                        1.0,
                        QColor(0, 0, 0, 0)
                    )

                    painter.fillRect(
                        QRect(
                            split_x,
                            0,
                            feather_w,
                            self.height()
                        ),
                        gradient
                    )

        super().paintEvent(event)


# ============================================================
# LOGIN PANEL
# ============================================================

# Local demo storage. Use a server-side login for a real release.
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


# ============================================================
# ICONS (drawn in code, no image files needed)
# ============================================================

def make_icon(kind, color="#ffffff"):

    pm = QPixmap(48, 48)
    pm.fill(Qt.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
    p.scale(2, 2)
    p.setPen(QPen(QColor(color), 1.8, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))

    def line(x1, y1, x2, y2):
        p.drawLine(QPointF(x1, y1), QPointF(x2, y2))

    if kind == "search":
        p.drawEllipse(QPointF(10.5, 10.5), 6.5, 6.5)
        line(15.5, 15.5, 21, 21)
    elif kind == "settings":
        p.drawEllipse(QPointF(12, 12), 3, 3)
        p.drawEllipse(QPointF(12, 12), 7, 7)
        p.translate(12, 12)
        for _ in range(8):
            line(0, -7.5, 0, -10)
            p.rotate(45)
    elif kind in ("login", "signup"):
        x = 12 if kind == "login" else 9.5
        p.drawEllipse(QPointF(x, 8), 4, 4)
        p.drawArc(QRectF(x - 7, 14, 14, 14), 0, 180 * 16)
        if kind == "signup":
            line(19, 7, 19, 13)
            line(16, 10, 22, 10)
    else:  # logout
        line(4, 4, 11, 4)
        line(4, 4, 4, 20)
        line(4, 20, 11, 20)
        line(10, 12, 21, 12)
        line(17, 8, 21, 12)
        line(17, 16, 21, 12)

    p.end()
    return QIcon(pm)


def set_icon_button(button, kind, tooltip):

    button.setText("")
    button.setIcon(make_icon(kind, "#555555"))
    button.setIconSize(QSize(20, 20))
    button.setFixedSize(34, 34)
    button.setCursor(Qt.PointingHandCursor)
    button.setToolTip(tooltip)
    button.setAccessibleName(tooltip)
    button.setStyleSheet("""
        QPushButton { background: #ffffff; border: 2px solid #d3d3d3; border-radius: 17px; }
        QPushButton:hover, QPushButton:focus { background: #d3d3d3; }
    """)


# ============================================================
# NAVIGATION TAB
# ============================================================

class NavTab(QPushButton):

    def __init__(self, text):
        super().__init__(text)
        self.setCheckable(True)
        self.setAttribute(Qt.WA_Hover)
        self.setFixedSize(114, 34)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        active = self.isChecked()
        hover = self.underMouse() or self.hasFocus()

        if active or hover:
            # Soft glass capsule, a light mirror effect
            box = QRectF(self.rect()).adjusted(0.5, 0.5, -0.5, -0.5)
            radius = box.height() / 2

            body = QLinearGradient(0, box.top(), 0, box.bottom())
            body.setColorAt(0.0, QColor(255, 255, 255, 62))
            body.setColorAt(0.5, QColor(255, 255, 255, 26))
            body.setColorAt(1.0, QColor(255, 255, 255, 40))

            rim = QLinearGradient(0, box.top(), 0, box.bottom())
            rim.setColorAt(0.0, QColor(255, 255, 255, 130))
            rim.setColorAt(0.5, QColor(255, 255, 255, 25))
            rim.setColorAt(1.0, QColor(255, 255, 255, 70))

            p.setBrush(body)
            p.setPen(QPen(rim, 1))
            p.drawRoundedRect(box, radius, radius)

        p.setFont(QFont("Segoe UI", 9, QFont.DemiBold if active else QFont.Normal))
        p.setPen(QColor("#ffffff" if active or hover else "#aaaaaa"))
        p.drawText(self.rect(), Qt.AlignCenter, self.text())


# ============================================================
# VOXY MAIN WINDOW
# ============================================================

class VoxyWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "VOXY — Every Beat Has a Visual"
        )

        self.setMinimumSize(
            1024,
            640
        )

        # ====================================================
        # BACKGROUND
        # ====================================================

        img_path = r"C:\Users\Shadushan\Desktop\audiovisualizergui\assets\images.jpg"

        if not os.path.exists(img_path):
            print("Background image not found:", img_path)

        bg_widget = BackgroundWidget(
            img_path,
            parent=self
        )

        self.setCentralWidget(
            bg_widget
        )

        main_layout = QVBoxLayout(
            bg_widget
        )

        main_layout.setContentsMargins(
            40,
            24,
            40,
            30
        )

        # ====================================================
        # NAVIGATION
        # ====================================================

        header_layout = QHBoxLayout()
        header_layout.setSpacing(2)

        # ----------------------------------------------------
        # LOGO
        # ----------------------------------------------------

        logo = QLabel("VOXY")

        logo.setFont(
            QFont(
                "Segoe UI",
                16,
                QFont.Bold
            )
        )

        logo.setStyleSheet("""
            color: #ffffff;
            letter-spacing: 2px;
            background: transparent;
        """)

        header_layout.addWidget(
            logo
        )

        header_layout.addStretch()

        # ----------------------------------------------------
        # NAVIGATION BUTTONS
        # ----------------------------------------------------

        self.nav_buttons = []

        nav_data = [
            ("Home", 0),
            ("Visuals", 1),
            ("Tracks", 2),
            ("Live", 3),
            ("Output", 4),
            ("About Us", 5)
        ]

        for label, index in nav_data:

            button = NavTab(label)

            button.setCursor(
                Qt.PointingHandCursor
            )

            # Switch page
            button.clicked.connect(
                lambda checked=False, i=index:
                self.switch_page(i)
            )

            header_layout.addWidget(
                button
            )

            header_layout.addSpacing(
                4
            )

            self.nav_buttons.append(
                button
            )

        header_layout.addStretch()

        # ----------------------------------------------------
        # SEARCH
        # ----------------------------------------------------

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search...")
        self.search_box.setFixedSize(220, 34)
        self.search_box.setTextMargins(0, 0, 30, 0)
        self.search_box.setStyleSheet("""
            QLineEdit {
                background: #d3d3d3;
                color: #222222;
                border: none;
                border-radius: 17px;
                padding-left: 14px;
                font-size: 13px;
                placeholder-text-color: #555555;
            }
        """)

        search_btn = QPushButton(self.search_box)
        search_btn.setGeometry(220 - 31, 3, 28, 28)
        search_btn.setIcon(make_icon("search", "#555555"))
        search_btn.setIconSize(QSize(18, 18))
        search_btn.setCursor(Qt.PointingHandCursor)
        search_btn.setToolTip("Search")
        search_btn.setAccessibleName("Search")
        search_btn.setStyleSheet("""
            QPushButton { background: #ffffff; border: none; border-radius: 14px; }
            QPushButton:hover { background: #eeeeee; }
        """)

        header_layout.addWidget(self.search_box)
        header_layout.addSpacing(8)

        # ----------------------------------------------------
        # SETTINGS
        # ----------------------------------------------------

        settings_btn = QPushButton(
            "Settings"
        )

        settings_btn.setCursor(
            Qt.PointingHandCursor
        )

        settings_btn.setStyleSheet("""
            QPushButton {
                color: #ffffff;
                border: none;
                background: transparent;
                font-size: 12px;
                padding: 0 8px;
            }

            QPushButton:hover {
                color: #cccccc;
            }
        """)

        header_layout.addWidget(
            settings_btn
        )

        header_layout.addSpacing(
            10
        )

        # ----------------------------------------------------
        # ACCOUNT
        # ----------------------------------------------------

        self.current_user = None
        self.user_label = QLabel()
        self.login_btn = QPushButton("Log In")
        self.logout_btn = QPushButton("Log Out")

        self.user_label.setStyleSheet(
            "color: #aaaaaa; background: transparent; font-size: 12px;"
        )
        header_layout.addWidget(self.user_label)

        for button in (self.login_btn, self.logout_btn):
            button.setCursor(Qt.PointingHandCursor)
            button.setStyleSheet(settings_btn.styleSheet())
            header_layout.addWidget(button)

        for button, kind, tip in (
            (settings_btn, "settings", "Settings"),
            (self.login_btn, "login", "Log in"),
            (self.logout_btn, "logout", "Log out"),
        ):
            set_icon_button(button, kind, tip)

        self.user_label.hide()
        self.logout_btn.hide()

        self.login_btn.clicked.connect(
            lambda: self.login_panel.open_panel(signup=False)
        )
        self.logout_btn.clicked.connect(lambda: self.set_user(None))

        header_layout.addSpacing(10)

        # Add navigation
        main_layout.addLayout(
            header_layout
        )

        # ====================================================
        # PAGE STACK
        # ====================================================

        self.pages = QStackedWidget()

        # ----------------------------------------------------
        # HOME PAGE
        # ----------------------------------------------------

        home_page = self.create_home_page()

        # ----------------------------------------------------
        # OTHER PAGES
        # ----------------------------------------------------

        visuals_page = VisualsPage()
        tracks_page = TracksPage()
        live_page = LivePage()
        output_page = OutputPage()
        about_page = AboutPage()

        # ----------------------------------------------------
        # ADD TO STACK
        # ----------------------------------------------------

        self.pages.addWidget(
            home_page
        )

        self.pages.addWidget(
            visuals_page
        )

        self.pages.addWidget(
            tracks_page
        )

        self.pages.addWidget(
            live_page
        )

        self.pages.addWidget(
            output_page
        )

        self.pages.addWidget(
            about_page
        )

        # Add stack to window
        main_layout.addWidget(
            self.pages,
            1
        )

        # Start on Home
        self.switch_page(0)

        # Sliding login column (created last so it sits on top)
        self.login_panel = LoginPanel(bg_widget)
        self.login_panel.logged_in.connect(self.set_user)

    # ========================================================
    # CREATE HOME PAGE
    # ========================================================

    def create_home_page(self):

        home_page = QWidget()

        home_page.setStyleSheet("""
            QWidget {
                background: transparent;
            }
        """)

        home_layout = QVBoxLayout(
            home_page
        )

        home_layout.setContentsMargins(
            0,
            16,
            0,
            0
        )

        # ====================================================
        # HERO
        # ====================================================

        body_layout = QHBoxLayout()

        body_layout.setContentsMargins(
            0,
            0,
            0,
            20
        )

        hero_panel = QWidget()

        hero_panel.setMaximumWidth(
            1100
        )

        hero_vbox = QVBoxLayout(
            hero_panel
        )

        hero_vbox.setContentsMargins(
            0,
            0,
            0,
            0
        )

        hero_vbox.setSpacing(
            16
        )

        # Subtitle
        subtitle = QLabel(
            "Welcome, we're glad you're here."
        )

        subtitle.setFont(QFont("Segoe UI", 16))
        subtitle.setStyleSheet("color: #dddddd; background: transparent;")
        subtitle.setTextFormat(Qt.PlainText)
        self.greeting = subtitle

        # Heading
        heading = QLabel(
            "Every Beat Has a Visual."
        )

        heading.setFont(
            QFont(
                "Segoe UI",
                52,
                QFont.Bold
            )
        )

        heading.setStyleSheet("""
            color: #ffffff;
            background: transparent;
        """)

        # Description
        description = QLabel(
            "VOXY uses AI to transform your music into dynamic visuals "
            "that respond to every beat, intensity and movement."
        )

        description.setFont(
            QFont(
                "Segoe UI",
                13
            )
        )

        description.setStyleSheet("""
            color: #cccccc;
            background: transparent;
        """)

        # ====================================================
        # BUTTONS
        # ====================================================

        btn_layout = QHBoxLayout()

        btn_layout.setSpacing(
            12
        )

        # Pre-order
        btn_preorder = QPushButton(
            "Pre-Order Now"
        )

        btn_preorder.setCursor(
            Qt.PointingHandCursor
        )

        btn_preorder.setStyleSheet("""
            QPushButton {
                background: rgba(255, 255, 255, 0.15);
                border: 1px solid rgba(255, 255, 255, 0.4);
                border-radius: 20px;
                color: #ffffff;
                padding: 10px 22px;
                min-height: 20px;
                font-weight: bold;
            }

            QPushButton:hover {
                background: #ffffff;
                color: #000000;
            }
        """)

        # Demo
        btn_demo = QPushButton(
            "Try the Demo"
        )

        btn_demo.setCursor(
            Qt.PointingHandCursor
        )

        btn_demo.setStyleSheet("""
            QPushButton {
                background: rgba(0, 0, 0, 0.6);
                border: 1px solid rgba(255, 255, 255, 0.2);
                border-radius: 20px;
                color: #ffffff;
                padding: 10px 22px;
                min-height: 20px;
            }

            QPushButton:hover {
                border-color: rgba(255, 255, 255, 0.5);
            }
        """)

        btn_layout.addWidget(
            btn_preorder
        )

        btn_layout.addWidget(
            btn_demo
        )

        btn_layout.addStretch()

        # Add hero content
        hero_vbox.addStretch()

        hero_vbox.addWidget(
            subtitle
        )

        hero_vbox.addWidget(
            heading
        )

        hero_vbox.addWidget(
            description
        )

        hero_vbox.addSpacing(
            10
        )

        hero_vbox.addLayout(
            btn_layout
        )

        hero_vbox.addStretch()

        body_layout.addWidget(
            hero_panel
        )

        body_layout.addStretch(
            1
        )

        home_layout.addLayout(
            body_layout,
            1
        )

        # ====================================================
        # FEATURE CARDS
        # ====================================================

        cards_layout = QHBoxLayout()

        cards_layout.setSpacing(
            16
        )

        cards_data = [
            (
                "AI Visual Generation",
                "Generates unique visuals from your music."
            ),
            (
                "Track Database",
                "Organize, manage and play your tracks."
            ),
            (
                "Live Detection",
                "Detects the current track in real time."
            ),
            (
                "LED Integration",
                "Seamless output for stage walls and LED screens."
            )
        ]

        for title, desc in cards_data:

            cards_layout.addWidget(
                FeatureCard(
                    title,
                    desc
                )
            )

        home_layout.addLayout(
            cards_layout
        )

        return home_page

    # ========================================================
    # LOGIN STATE
    # ========================================================

    def set_user(self, name):

        self.current_user = name
        signed_in = name is not None

        self.greeting.setText(
            f"Welcome back, {name}. Good to see you."
            if signed_in else "Welcome, we're glad you're here."
        )

        self.user_label.setText(f"Hi, {name}" if signed_in else "")
        self.user_label.setTextFormat(Qt.PlainText)
        self.user_label.setVisible(signed_in)
        self.logout_btn.setVisible(signed_in)
        self.login_btn.setVisible(not signed_in)

    # ========================================================
    # SWITCH PAGE
    # ========================================================

    def switch_page(self, index):

        self.pages.setCurrentIndex(
            index
        )

        # Update active navigation
        for i, button in enumerate(
            self.nav_buttons
        ):

            button.setChecked(
                i == index
            )


# ============================================================
# RUN VOXY
# ============================================================

if __name__ == "__main__":

    app = QApplication(
        sys.argv
    )

    window = VoxyWindow()

    window.showMaximized()

    sys.exit(
        app.exec()
    )