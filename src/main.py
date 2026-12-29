import os
import sys

import settings
import theme
import subscription
from ui_scaling import RuntimeScaler

from PySide6.QtCore import Qt, QSize, QPointF, QRectF
from PySide6.QtGui import QFont, QPixmap, QPainter, QColor, QIcon, QPen
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QMenu, QMessageBox, QSizePolicy, QStackedWidget,
    QLineEdit
)

from visuals import VisualsPage
from tracks import TracksPage
from live import LivePage
from output import OutputPage
from about_us import AboutPage
from login import LoginPanel
import supabase_auth
from settings import SettingsPanel
from background import BackgroundWidget


def is_light():
    return settings.get("appearance.theme", "Dark") == "Light"


class FeatureCard(QFrame):

    def __init__(self, title, desc, parent=None):
        super().__init__(parent)
        self.title_label = QLabel(title)
        self.desc_label = QLabel(desc)
        self.learn_more_label = QLabel("Learn more")
        self.setMinimumSize(220, 150)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(6)
        layout.addWidget(self.title_label)
        layout.addWidget(self.desc_label)
        layout.addStretch()
        layout.addWidget(self.learn_more_label)
        self.apply_theme()

    def apply_theme(self):
        c = theme.get_theme()
        light = is_light()
        panel = "#e5e5e5" if light else c["PANEL"]
        hover = "#eeeeee" if light else "#1b1b1b"

        self.setStyleSheet(f"""
            QFrame {{ background-color: {panel};
                border: 1px solid {c["BORDER"]}; border-radius: 16px; }}
            QFrame:hover {{ border: 1px solid {c["ACCENT"]};
                background-color: {hover}; }}
        """)
        self.title_label.setFont(QFont("Segoe UI", theme.fs(11), QFont.Bold))
        self.desc_label.setFont(QFont("Segoe UI", theme.fs(9)))
        self.learn_more_label.setFont(QFont("Segoe UI", theme.fs(9)))

        for label, color in (
            (self.title_label, c["TEXT"]),
            (self.desc_label, c["MUTED"]),
            (self.learn_more_label, c["MUTED"]),
        ):
            label.setStyleSheet(
                f"color: {color}; border: none; background: transparent;")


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
    else:
        for points in (
            (4, 4, 11, 4), (4, 4, 4, 20), (4, 20, 11, 20),
            (10, 12, 21, 12), (17, 8, 21, 12), (17, 16, 21, 12)
        ):
            line(*points)

    p.end()
    return QIcon(pm)


def set_icon_button(button, kind, tooltip):
    button.setText("")
    button.setIcon(make_icon(kind, "#555555"))
    button.setIconSize(QSize(18, 18))
    button.setFixedSize(38, 30)
    button.setCursor(Qt.PointingHandCursor)
    button.setToolTip(tooltip)
    button.setAccessibleName(tooltip)
    button.setStyleSheet("""
        QPushButton { background: #ffffff; border: 1px solid #d3d3d3;
            border-radius: 8px; }
        QPushButton:hover, QPushButton:focus { background: #d3d3d3; }
    """)


class NavTab(QPushButton):

    def __init__(self, text):
        super().__init__(text)
        self.setCheckable(True)
        self.setAttribute(Qt.WA_Hover)
        self.setMinimumSize(58, 34)
        self.setMaximumSize(114, 34)
        self.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Fixed)
        self.apply_theme()

    def apply_theme(self):
        if is_light():
            self.active_bg = QColor("#e5e5e5")
            self.active_border = QColor("#cccccc")
            self.active_text = QColor("#171717")
            self.normal_text = QColor("#666666")
        else:
            self.active_bg = QColor("#1b1b1b")
            self.active_border = QColor(255, 255, 255, 40)
            self.active_text = QColor("#e6e6e6")
            self.normal_text = QColor("#8f8f8f")
        self.update()

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        lit = self.isChecked() or self.underMouse() or self.hasFocus()

        if lit:
            box = QRectF(0.5, (self.height() - 26) / 2, self.width() - 1, 26)
            p.setBrush(self.active_bg)
            p.setPen(QPen(self.active_border, 1))
            p.drawRoundedRect(box, 8, 8)

        font = QFont("Segoe UI", theme.fs(9), QFont.Normal)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 1.0)
        p.setFont(font)
        p.setPen(self.active_text if lit else self.normal_text)
        p.drawText(self.rect(), Qt.AlignCenter, self.text())


class VoxyWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("VOXY — Every Beat Has a Visual")
        self.setMinimumSize(1024, 640)

        self.current_user = None

        assets = os.path.join(
            os.path.dirname(os.path.abspath(__file__)), "..", "assets")

        self.bg_widget = BackgroundWidget(
            os.path.join(assets, "images.jpg"),
            light_image_path=os.path.join(assets, "images_light.png"),
            parent=self)
        self.setCentralWidget(self.bg_widget)

        main_layout = QVBoxLayout(self.bg_widget)
        main_layout.setContentsMargins(40, 24, 40, 30)

        # Header
        header = QHBoxLayout()
        header.setSpacing(2)

        self.logo = QLabel("VOXY")
        header.addWidget(self.logo)

        self.nav_buttons = []
        names = ["Home", "Visuals", "Tracks", "Live", "Output", "About Us"]

        for index, name in enumerate(names):
            button = NavTab(name)
            button.setFocusPolicy(Qt.NoFocus)
            button.setCursor(Qt.PointingHandCursor)
            button.clicked.connect(
                lambda checked=False, i=index: self.switch_page(i))
            header.addWidget(button)
            header.addSpacing(4)
            self.nav_buttons.append(button)

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search...")
        self.search_box.setMinimumSize(90, 30)
        self.search_box.setMaximumSize(260, 30)
        self.search_box.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.search_box.setTextMargins(0, 0, 32, 0)

        self.search_btn = QPushButton(self.search_box)
        self.search_btn.setGeometry(230, 3, 24, 24)
        self.search_btn.setIconSize(QSize(16, 16))
        self.search_btn.setCursor(Qt.PointingHandCursor)
        self.search_btn.setToolTip("Search")
        self.search_btn.setAccessibleName("Search")
        header.addWidget(self.search_box, 1)
        header.addSpacing(8)

        self.settings_btn = QPushButton("Settings")
        set_icon_button(self.settings_btn, "settings", "Settings")
        header.addWidget(self.settings_btn)
        header.addSpacing(10)

        self.user_label = QLabel()
        self.user_label.setContentsMargins(0, 0, 8, 0)
        self.login_btn = QPushButton("Log In")
        self.logout_btn = QPushButton("Log Out")
        set_icon_button(self.login_btn, "login", "Log in")
        set_icon_button(self.logout_btn, "logout", "Log out")
        self.logout_btn.setIcon(QIcon())
        self.logout_btn.setToolTip("Account")
        self.logout_btn.setAccessibleName("Account")
        self.user_label.hide()
        self.logout_btn.hide()

        header.addWidget(self.user_label)
        header.addWidget(self.login_btn)
        header.addWidget(self.logout_btn)
        header.addSpacing(10)
        main_layout.addLayout(header)

        # Pages
        self.pages = QStackedWidget()
        self.home_page = self.create_home_page()

        # User-aware pages
        self.visuals_page = VisualsPage(
            user_email=self.current_user
        )

        self.tracks_page = TracksPage()

        # Set the initial user (None = logged out)
        self.tracks_page.set_user(self.current_user)

        self.tracks_page.can_upload = self.require_login
        self.tracks_page.uploads_left = (
            lambda: subscription.remaining(self.current_user))
        self.tracks_page.count_upload = (
            lambda: subscription.add_upload(self.current_user))
        self.tracks_page.limit_reached = self.limit_reached

        self.live_page = LivePage()
        self.output_page = OutputPage()
        self.about_page = AboutPage()

        for page in (
            self.home_page, self.visuals_page, self.tracks_page,
            self.live_page, self.output_page, self.about_page
        ):
            self.pages.addWidget(page)

        main_layout.addWidget(self.pages, 1)

        # Panels
        self.login_panel = LoginPanel(self.bg_widget)
        self.login_panel.logged_in.connect(self.set_user)

        self.settings_panel = SettingsPanel(self.bg_widget)
        self.settings_panel.settings_saved.connect(self.on_settings_saved)
        self.settings_panel.resize_panel()

        self.login_btn.clicked.connect(
            lambda: self.login_panel.open_panel(signup=False))
        self.logout_btn.clicked.connect(self.show_account_menu)
        self.settings_btn.clicked.connect(self.show_settings)

        self.apply_theme()
        self.runtime_scaler = RuntimeScaler(self)
        self.runtime_scaler.apply(settings.get_scale())
        self.switch_page(0)

    def apply_theme(self):
        c = theme.get_theme()
        bg, text, muted = c["BG"], c["TEXT"], c["MUTED"]
        border, accent = c["BORDER"], c["ACCENT"]
        light = is_light()

        self.bg_widget.apply_theme()
        if hasattr(self, "login_panel"):
            self.login_panel.apply_theme()

        self.logo.setFont(QFont("Segoe UI", theme.fs(16), QFont.Bold))
        self.logo.setStyleSheet(
            f"color: {text}; letter-spacing: 2px; background: transparent; "
            f"font-size: {theme.fs(16)}px; font-weight: bold;")

        for button in self.nav_buttons:
            button.apply_theme()

        self.search_box.setStyleSheet(f"""
            QLineEdit {{ background-color: {"#ffffff" if light else "#d3d3d3"};
                color: #222222; border: 1px solid {border}; border-radius: 8px;
                padding-left: 12px; font-size: {theme.fs(13)}px; }}
            QLineEdit:focus {{ border: 1px solid {accent}; }}
        """)
        self.search_btn.setIcon(make_icon("search", "#555555"))
        self.search_btn.setStyleSheet("""
            QPushButton { background: transparent; border: none; border-radius: 6px; }
            QPushButton:hover { background: rgba(0, 0, 0, 0.08); }
        """)

        self.settings_btn.setIcon(
            make_icon("settings", "#555555" if light else "#eeeeee"))
        self.settings_btn.setStyleSheet(f"""
            QPushButton {{ background: {"#ffffff" if light else "#252525"};
                border: 1px solid {border}; border-radius: 8px; }}
            QPushButton:hover, QPushButton:focus {{ background: {accent}; }}
        """)

        self.user_label.setStyleSheet(
            f"color: {muted}; background: transparent; font-size: {theme.fs(12)}px;")

        self.login_btn.setIcon(make_icon("login", "#ffffff"))
        green = """
            QPushButton:hover, QPushButton:focus {
                background: #13975a; border-color: #13975a; }
        """
        self.login_btn.setStyleSheet(f"""
            QPushButton {{ background: #0f7a45; border: 1px solid #0f7a45;
                border-radius: 8px; font-size: {theme.fs(12)}px; }}
        """ + green)
        self.logout_btn.setStyleSheet(f"""
            QPushButton {{ background: #0f7a45; color: #ffffff;
                border: 1px solid #0f7a45; border-radius: 8px;
                font-size: {theme.fs(13)}px; font-weight: bold; padding: 0; }}
        """ + green)

        self.home_page.setStyleSheet("QWidget { background: transparent; }")
        for label, size, color, weight in (
            (self.greeting, 16, muted, QFont.Normal),
            (self.heading, 52, text, QFont.Bold),
            (self.description, 13, muted, QFont.Normal),
        ):
            label.setFont(QFont("Segoe UI", theme.fs(size), weight))
            label.setStyleSheet(f"color: {color}; background: transparent;")

        self.btn_preorder.setStyleSheet(f"""
            QPushButton {{ background: {accent}; border: none; border-radius: 8px;
                color: {bg}; padding: 10px 22px; min-height: 20px;
                font-weight: bold; font-size: {theme.fs(12)}px; }}
            QPushButton:hover {{ background: {text}; color: {bg}; }}
        """)
        self.btn_demo.setStyleSheet(f"""
            QPushButton {{ background: {"#ffffff" if light else "#141414"};
                border: 1px solid {border}; border-radius: 8px; color: {text};
                padding: 10px 22px; min-height: 20px;
                font-size: {theme.fs(12)}px; }}
            QPushButton:hover {{ background: {"#eeeeee" if light else "#1b1b1b"};
                border-color: {accent}; }}
        """)

        for card in self.feature_cards:
            card.apply_theme()

    def create_home_page(self):
        home = QWidget()
        home.setStyleSheet("QWidget { background: transparent; }")
        home_layout = QVBoxLayout(home)
        home_layout.setContentsMargins(0, 16, 0, 0)

        body = QHBoxLayout()
        body.setContentsMargins(0, 0, 0, 20)
        hero = QWidget()
        hero.setMaximumWidth(1100)
        box = QVBoxLayout(hero)
        box.setContentsMargins(0, 0, 0, 0)
        box.setSpacing(16)

        self.greeting = QLabel("Welcome, we're glad you're here.")
        self.greeting.setTextFormat(Qt.PlainText)
        self.heading = QLabel("Every Beat Has a Visual.")
        self.description = QLabel(
            "VOXY uses AI to transform your music into dynamic visuals "
            "that respond to every beat, intensity and movement.")
        self.description.setWordWrap(True)

        buttons = QHBoxLayout()
        buttons.setSpacing(12)
        self.btn_preorder = QPushButton("Pre-Order Now")
        self.btn_preorder.setCursor(Qt.PointingHandCursor)
        self.btn_preorder.clicked.connect(lambda: self.show_plans())
        self.btn_demo = QPushButton("Try the Demo")
        self.btn_demo.setCursor(Qt.PointingHandCursor)
        buttons.addWidget(self.btn_preorder)
        buttons.addWidget(self.btn_demo)
        buttons.addStretch()

        box.addStretch()
        box.addWidget(self.greeting)
        box.addWidget(self.heading)
        box.addWidget(self.description)
        box.addSpacing(10)
        box.addLayout(buttons)
        box.addStretch()
        body.addWidget(hero)
        body.addStretch(1)
        home_layout.addLayout(body, 1)

        cards = QHBoxLayout()
        cards.setSpacing(16)
        self.feature_cards = []

        for title, desc in (
            ("AI Visual Generation", "Generates unique visuals from your music."),
            ("Track Database", "Organize, manage and play your tracks."),
            ("Live Detection", "Detects the current track in real time."),
            ("LED Integration", "Seamless output for stage walls and LED screens."),
        ):
            card = FeatureCard(title, desc)
            self.feature_cards.append(card)
            cards.addWidget(card)

        home_layout.addLayout(cards)
        return home

    def set_user(self, name):
        self.current_user = name

        # Update user for both pages
        self.visuals_page.set_user(name)
        self.tracks_page.set_user(name)

        signed_in = name is not None

        self.greeting.setText(
            f"Welcome back, {name.split('@')[0]}. Good to see you."
            if signed_in else "Welcome, we're glad you're here.")

        self.logout_btn.setText(name[:1].upper() if signed_in else "")
        self.logout_btn.setVisible(signed_in)
        self.login_btn.setVisible(not signed_in)

    def logout_user(self):
        if self.current_user:
            supabase_auth.sign_out(self.current_user)

        self.set_user(None)
        self.switch_page(0)

    def show_plans(self, limit_reached=False):
        dialog = subscription.PlansDialog(self, limit_reached)
        dialog.exec()
        if dialog.choice == "free":
            self.switch_page(2)

    def limit_reached(self):
        self.show_plans(limit_reached=True)

    def require_login(self):
        if self.current_user is None:
            self.login_panel.open_panel(signup=False)
            return False
        return True

    def show_settings(self):
        if self.settings_panel.is_open:
            self.settings_panel.close_panel()
        else:
            self.settings_panel.show_panel()

    def update_background(self, index):
        self.bg_widget.show_image = (
            index in (0, 5)
            and settings.get("appearance.show_background", True))
        self.bg_widget.update()

    def on_settings_saved(self):
        self.update_background(self.pages.currentIndex())

        self.runtime_scaler.apply(1.0)

        for i in range(self.pages.count()):
            page = self.pages.widget(i)
            if hasattr(page, "apply_theme"):
                page.apply_theme()

        self.apply_theme()

        self.runtime_scaler.rebuild_baseline()
        self.runtime_scaler.apply(settings.get_scale())
        self.settings_panel.resize_panel()

    def show_account_menu(self):
        c = theme.get_theme()
        selected = "#e5e5e5" if is_light() else "#333333"
        menu = QMenu(self)
        menu.setStyleSheet(f"""
            QMenu {{ background: {c["PANEL"]}; color: {c["TEXT"]};
                border: 1px solid {c["BORDER"]}; font-size: {theme.fs(12)}px; }}
            QMenu::item {{ padding: 8px 24px; }}
            QMenu::item:selected {{ background: {selected}; }}
        """)

        menu.addAction("Log Out", self.logout_user)
        menu.exec(self.logout_btn.mapToGlobal(
            self.logout_btn.rect().bottomLeft()))

    def switch_page(self, index):
        self.pages.setCurrentIndex(index)
        self.update_background(index)

        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)
            button.update()

    def resizeEvent(self, event):
        super().resizeEvent(event)

        if hasattr(self, "settings_panel"):
            self.settings_panel.resize_panel()

        if hasattr(self, "search_btn"):
            self.search_btn.setGeometry(
                max(0, self.search_box.width() - 30), 3, 24, 24)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    app.setApplicationName("VOXY")

    window = VoxyWindow()
    window.showMaximized()

    sys.exit(app.exec())
