import sys
import os
import settings
import theme

from ui_scaling import RuntimeScaler

from PySide6.QtCore import (
    Qt, QRect, QSize, QPointF, QRectF
)

from PySide6.QtGui import (
    QFont,
    QPixmap,
    QPainter,
    QColor,
    QLinearGradient,
    QIcon,
    QPen,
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
    QMenu,
    QMessageBox,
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
from login import LoginPanel
from settings import SettingsPanel

import subscription


# ============================================================
# FEATURE CARD
# ============================================================

class FeatureCard(QFrame):

    def __init__(self, title, desc, parent=None):

        super().__init__(parent)

        self.title_label = QLabel(title)
        self.desc_label = QLabel(desc)
        self.learn_more_label = QLabel("Learn more")

        self.setMinimumSize(220, 150)

        self.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed
        )

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(6)

        layout.addWidget(self.title_label)
        layout.addWidget(self.desc_label)
        layout.addStretch()
        layout.addWidget(self.learn_more_label)

        self.apply_theme()

    def apply_theme(self):

        colors = theme.get_theme()

        panel = colors["PANEL"]
        text = colors["TEXT"]
        muted = colors["MUTED"]
        border = colors["BORDER"]
        accent = colors["ACCENT"]

        light = settings.get(
            "appearance.theme", "Dark"
        ) == "Light"

        # Match the selected Home navigation tab in Light Mode.
        if light:
            panel = "#e5e5e5"

        hover_bg = "#eeeeee" if light else "#1b1b1b"

        self.setStyleSheet(f"""
            QFrame {{
                background-color: {panel};
                border: 1px solid {border};
                border-radius: 16px;
            }}

            QFrame:hover {{
                border: 1px solid {accent};
                background-color: {hover_bg};
            }}
        """)

        self.title_label.setFont(
            QFont("Segoe UI", theme.fs(11), QFont.Bold)
        )

        self.desc_label.setFont(
            QFont("Segoe UI", theme.fs(9))
        )

        self.learn_more_label.setFont(
            QFont("Segoe UI", theme.fs(9))
        )

        self.title_label.setStyleSheet(f"""
            color: {text};
            border: none;
            background: transparent;
        """)

        self.desc_label.setStyleSheet(f"""
            color: {muted};
            border: none;
            background: transparent;
        """)

        self.learn_more_label.setStyleSheet(f"""
            color: {muted};
            border: none;
            background: transparent;
        """)


# ============================================================
# BACKGROUND
# ============================================================

# ============================================================
# BACKGROUND
# ============================================================

class BackgroundWidget(QWidget):

    def __init__(
        self,
        image_path,
        light_image_path=None,
        image_ratio=0.45,
        image_top=90,
        parent=None
    ):

        super().__init__(parent)

        self._dark_pixmap = None
        self._light_pixmap = None
        self._pixmap = None

        self._image_ratio = image_ratio
        self._image_top = image_top

        self.show_image = True

        # Load Dark Mode image
        if image_path and os.path.exists(image_path):

            dark_pm = QPixmap(image_path)

            if not dark_pm.isNull():
                self._dark_pixmap = dark_pm
            else:
                print("Could not load Dark Mode background:", image_path)

        else:
            print("Dark Mode background image not found:", image_path)

        # Load Light Mode image
        if light_image_path and os.path.exists(light_image_path):

            light_pm = QPixmap(light_image_path)

            if not light_pm.isNull():
                self._light_pixmap = light_pm
            else:
                print("Could not load Light Mode background:", light_image_path)

        else:
            print("Light Mode background image not found:", light_image_path)

        self.apply_theme()

    def apply_theme(self):

        colors = theme.get_theme()

        self.bg_color = QColor(colors["BG"])

        light = (
            settings.get("appearance.theme", "Dark") == "Light"
        )

        if light and self._light_pixmap is not None:
            self._pixmap = self._light_pixmap
        else:
            self._pixmap = self._dark_pixmap

        self.update()

    def paintEvent(self, event):

        painter = QPainter(self)

        try:

            painter.setRenderHint(
                QPainter.RenderHint.Antialiasing
            )

            painter.setRenderHint(
                QPainter.RenderHint.SmoothPixmapTransform
            )

            # Background colour
            painter.fillRect(
                self.rect(),
                self.bg_color
            )

            # Draw background image
            if self._pixmap is not None and self.show_image:

                split_x = int(
                    self.width() * self._image_ratio
                )

                top = self._image_top

                image_rect = QRect(
                    split_x,
                    top,
                    self.width() - split_x,
                    self.height() - top
                )

                if image_rect.width() > 0 and image_rect.height() > 0:

                    scaled = self._pixmap.scaled(
                        image_rect.size(),
                        Qt.AspectRatioMode.KeepAspectRatioByExpanding,
                        Qt.TransformationMode.SmoothTransformation
                    )

                    src_x = max(
                        0,
                        (scaled.width() - image_rect.width()) // 2
                    )

                    src_y = max(
                        0,
                        (scaled.height() - image_rect.height()) // 2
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

                    # --------------------------------
                    # LIGHT / DARK FADE
                    # --------------------------------

                    light_mode = (
                        settings.get("appearance.theme", "Dark") == "Light"
                    )

                    if light_mode:
                        fade_color = QColor(245, 245, 245, 255)
                    else:
                        fade_color = QColor(0, 0, 0, 255)

                    transparent_color = QColor(
                        fade_color.red(),
                        fade_color.green(),
                        fade_color.blue(),
                        0
                    )

                    # Horizontal fade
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
                            fade_color
                        )

                        gradient.setColorAt(
                            1.0,
                            transparent_color
                        )

                        painter.fillRect(
                            QRect(
                                split_x,
                                top,
                                feather_w,
                                image_rect.height()
                            ),
                            gradient
                        )

                    # Vertical fade
                    top_fade = min(
                        60,
                        image_rect.height() // 4
                    )

                    if top_fade > 0:

                        vgrad = QLinearGradient(
                            0,
                            top,
                            0,
                            top + top_fade
                        )

                        vgrad.setColorAt(
                            0.0,
                            fade_color
                        )

                        vgrad.setColorAt(
                            1.0,
                            transparent_color
                        )

                        painter.fillRect(
                            QRect(
                                split_x,
                                top,
                                image_rect.width(),
                                top_fade
                            ),
                            vgrad
                        )

        finally:

            painter.end()

# ============================================================
# ICONS
# ============================================================

def make_icon(kind, color="#ffffff"):

    pm = QPixmap(48, 48)
    pm.fill(Qt.transparent)

    p = QPainter(pm)

    p.setRenderHint(
        QPainter.Antialiasing
    )

    p.scale(2, 2)

    p.setPen(
        QPen(
            QColor(color),
            1.8,
            Qt.SolidLine,
            Qt.RoundCap,
            Qt.RoundJoin
        )
    )

    def line(x1, y1, x2, y2):

        p.drawLine(
            QPointF(x1, y1),
            QPointF(x2, y2)
        )

    if kind == "search":

        p.drawEllipse(
            QPointF(10.5, 10.5),
            6.5,
            6.5
        )

        line(15.5, 15.5, 21, 21)

    elif kind == "settings":

        p.drawEllipse(
            QPointF(12, 12),
            3,
            3
        )

        p.drawEllipse(
            QPointF(12, 12),
            7,
            7
        )

        p.translate(12, 12)

        for _ in range(8):
            line(0, -7.5, 0, -10)
            p.rotate(45)

    elif kind in ("login", "signup"):

        x = 12 if kind == "login" else 9.5

        p.drawEllipse(
            QPointF(x, 8),
            4,
            4
        )

        p.drawArc(
            QRectF(x - 7, 14, 14, 14),
            0,
            180 * 16
        )

        if kind == "signup":
            line(19, 7, 19, 13)
            line(16, 10, 22, 10)

    else:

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

    button.setIcon(
        make_icon(kind, "#555555")
    )

    button.setIconSize(QSize(18, 18))
    button.setFixedSize(38, 30)
    button.setCursor(Qt.PointingHandCursor)
    button.setToolTip(tooltip)
    button.setAccessibleName(tooltip)

    button.setStyleSheet("""
        QPushButton {
            background: #ffffff;
            border: 1px solid #d3d3d3;
            border-radius: 8px;
        }

        QPushButton:hover,
        QPushButton:focus {
            background: #d3d3d3;
        }
    """)


# ============================================================
# NAVIGATION TAB
# ============================================================

class NavTab(QPushButton):

    def __init__(self, text):

        super().__init__(text)

        self.setCheckable(True)
        self.setAttribute(Qt.WA_Hover)
        self.setMinimumSize(58, 34)
        self.setMaximumSize(114, 34)
        self.setSizePolicy(
            QSizePolicy.Preferred,
            QSizePolicy.Fixed
        )

        self.apply_theme()

    def apply_theme(self):

        light = settings.get(
            "appearance.theme", "Dark"
        ) == "Light"

        if light:
            self.active_bg = "#e5e5e5"
            self.active_border = "#cccccc"
            self.active_text = "#171717"
            self.normal_text = "#666666"
        else:
            self.active_bg = "#1b1b1b"
            self.active_border = QColor(
                255, 255, 255, 40
            )
            self.active_text = "#e6e6e6"
            self.normal_text = "#8f8f8f"

        self.update()

    def paintEvent(self, event):

        p = QPainter(self)

        p.setRenderHint(
            QPainter.Antialiasing
        )

        active = self.isChecked()
        hover = self.underMouse() or self.hasFocus()
        lit = active or hover

        if lit:

            box = QRectF(
                0.5,
                (self.height() - 26) / 2,
                self.width() - 1,
                26
            )

            p.setBrush(
                QColor(self.active_bg)
            )

            if isinstance(self.active_border, QColor):
                border_color = self.active_border
            else:
                border_color = QColor(
                    self.active_border
                )

            p.setPen(
                QPen(
                    border_color,
                    1
                )
            )

            p.drawRoundedRect(
                box,
                8,
                8
            )

        font = QFont(
            "Segoe UI",
            theme.fs(9),
            QFont.Normal
        )

        font.setLetterSpacing(
            QFont.AbsoluteSpacing,
            1.0
        )

        p.setFont(font)

        p.setPen(
            QColor(
                self.active_text if lit
                else self.normal_text
            )
        )

        p.drawText(
            self.rect(),
            Qt.AlignCenter,
            self.text()
        )


# ============================================================
# VOXY MAIN WINDOW
# ============================================================

class VoxyWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle(
            "VOXY — Every Beat Has a Visual"
        )

        self.setMinimumSize(1024, 640)

        # BACKGROUND

        assets_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "..",
            "assets"
        )

        img_path = os.path.join(
            assets_path,
            "images.jpg"
        )

        light_img_path = os.path.join(
            assets_path,
            "images_light.png"
        )

        bg_widget = BackgroundWidget(
            img_path,
            light_image_path=light_img_path,
            parent=self
        )

        self.bg_widget = bg_widget
        self.setCentralWidget(bg_widget)

        main_layout = QVBoxLayout(bg_widget)

        main_layout.setContentsMargins(
            40, 24, 40, 30
        )

        # HEADER

        header_layout = QHBoxLayout()
        header_layout.setSpacing(2)

        self.logo = QLabel("VOXY")

        header_layout.addWidget(self.logo)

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

            button.clicked.connect(
                lambda checked=False, i=index:
                self.switch_page(i)
            )

            header_layout.addWidget(button)
            header_layout.addSpacing(4)

            self.nav_buttons.append(button)

        # SEARCH

        self.search_box = QLineEdit()

        self.search_box.setPlaceholderText(
            "Search..."
        )

        self.search_box.setMinimumSize(90, 30)
        self.search_box.setMaximumSize(260, 30)
        self.search_box.setSizePolicy(
            QSizePolicy.Expanding,
            QSizePolicy.Fixed
        )

        self.search_box.setTextMargins(
            0, 0, 32, 0
        )

        self.search_btn = QPushButton(
            self.search_box
        )

        self.search_btn.setGeometry(
            260 - 30, 3, 24, 24
        )

        self.search_btn.setIcon(
            make_icon("search", "#555555")
        )

        self.search_btn.setIconSize(
            QSize(16, 16)
        )

        self.search_btn.setCursor(
            Qt.PointingHandCursor
        )

        self.search_btn.setToolTip("Search")
        self.search_btn.setAccessibleName("Search")

        header_layout.addWidget(self.search_box, 1)
        header_layout.addSpacing(8)

        # SETTINGS

        self.settings_btn = QPushButton("Settings")

        self.settings_btn.setCursor(
            Qt.PointingHandCursor
        )

        set_icon_button(
            self.settings_btn,
            "settings",
            "Settings"
        )

        header_layout.addWidget(
            self.settings_btn
        )

        header_layout.addSpacing(10)

        # ACCOUNT

        self.current_user = None

        self.user_label = QLabel()

        self.login_btn = QPushButton("Log In")
        self.logout_btn = QPushButton("Log Out")

        self.user_label.setContentsMargins(
            0, 0, 8, 0
        )

        header_layout.addWidget(
            self.user_label
        )

        set_icon_button(
            self.login_btn,
            "login",
            "Log in"
        )

        set_icon_button(
            self.logout_btn,
            "logout",
            "Log out"
        )

        self.login_btn.setIcon(
            make_icon("login", "#ffffff")
        )

        self.logout_btn.setIcon(QIcon())
        self.logout_btn.setToolTip("Account")
        self.logout_btn.setAccessibleName("Account")

        self.user_label.hide()
        self.logout_btn.hide()

        header_layout.addWidget(self.login_btn)
        header_layout.addWidget(self.logout_btn)

        header_layout.addSpacing(10)

        main_layout.addLayout(header_layout)

        # PAGE STACK

        self.pages = QStackedWidget()

        self.home_page = self.create_home_page()

        self.visuals_page = VisualsPage()

        self.tracks_page = TracksPage()

        self.tracks_page.can_upload = (
            self.require_login
        )

        self.tracks_page.uploads_left = (
            lambda: subscription.remaining(
                self.current_user
            )
        )

        self.tracks_page.count_upload = (
            lambda: subscription.add_upload(
                self.current_user
            )
        )

        self.tracks_page.limit_reached = (
            self.limit_reached
        )

        self.live_page = LivePage()
        self.output_page = OutputPage()
        self.about_page = AboutPage()

        self.pages.addWidget(self.home_page)
        self.pages.addWidget(self.visuals_page)
        self.pages.addWidget(self.tracks_page)
        self.pages.addWidget(self.live_page)
        self.pages.addWidget(self.output_page)
        self.pages.addWidget(self.about_page)

        main_layout.addWidget(
            self.pages,
            1
        )

        # LOGIN PANEL

        self.login_panel = LoginPanel(
            bg_widget
        )

        self.login_panel.logged_in.connect(
            self.set_user
        )

        # SETTINGS PANEL

        self.settings_panel = SettingsPanel(
            bg_widget
        )

        self.settings_panel.settings_saved.connect(
            self.on_settings_saved
        )

        self.settings_panel.resize_panel()

        # BUTTON CONNECTIONS

        self.login_btn.clicked.connect(
            lambda: self.login_panel.open_panel(
                signup=False
            )
        )

        self.logout_btn.clicked.connect(
            self.show_account_menu
        )

        self.settings_btn.clicked.connect(
            self.show_settings
        )

        self.apply_theme()

        # INITIALIZE RUNTIME UI SCALING
        self.runtime_scaler = RuntimeScaler(self)

        # Apply saved UI scale
        self.runtime_scaler.apply(settings.get_scale())

        self.switch_page(0)

    # ========================================================
    # MAIN THEME
    # ========================================================

    def apply_theme(self):

        colors = theme.get_theme()

        bg = colors["BG"]
        text = colors["TEXT"]
        muted = colors["MUTED"]
        border = colors["BORDER"]
        accent = colors["ACCENT"]

        light = settings.get(
            "appearance.theme", "Dark"
        ) == "Light"

        self.bg_widget.apply_theme()

        if hasattr(self, "login_panel"):
            self.login_panel.apply_theme()

        # LOGO

        self.logo.setFont(
            QFont("Segoe UI", theme.fs(16), QFont.Bold)
        )

        self.logo.setStyleSheet(f"""
            color: {text};
            letter-spacing: 2px;
            background: transparent;
            font-size: {theme.fs(16)}px;
            font-weight: bold;
        """)

        # NAVIGATION

        for button in self.nav_buttons:
            button.apply_theme()

        # SEARCH

        input_bg = "#ffffff" if light else "#d3d3d3"
        input_text = "#222222"

        self.search_box.setStyleSheet(f"""
            QLineEdit {{
                background-color: {input_bg};
                color: {input_text};
                border: 1px solid {border};
                border-radius: 8px;
                padding-left: 12px;
                font-size: {theme.fs(13)}px;
            }}

            QLineEdit:focus {{
                border: 1px solid {accent};
            }}
        """)

        self.search_box.setPlaceholderText(
            "Search..."
        )

        self.search_btn.setIcon(
            make_icon("search", "#555555")
        )

        self.search_btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                border: none;
                border-radius: 6px;
            }

            QPushButton:hover {
                background: rgba(0, 0, 0, 0.08);
            }
        """)

        # SETTINGS BUTTON

        icon_color = "#555555" if light else "#eeeeee"
        icon_bg = "#ffffff" if light else "#252525"

        self.settings_btn.setIcon(
            make_icon("settings", icon_color)
        )

        self.settings_btn.setStyleSheet(f"""
            QPushButton {{
                background: {icon_bg};
                border: 1px solid {border};
                border-radius: 8px;
            }}

            QPushButton:hover,
            QPushButton:focus {{
                background: {accent};
            }}
        """)

        # USER LABEL

        self.user_label.setStyleSheet(f"""
            color: {muted};
            background: transparent;
            font-size: {theme.fs(12)}px;
        """)

        # LOGIN BUTTON

        self.login_btn.setIcon(
            make_icon("login", "#ffffff")
        )

        self.login_btn.setStyleSheet(f"""
            QPushButton {{
                background: #0f7a45;
                border: 1px solid #0f7a45;
                border-radius: 8px;
                font-size: {theme.fs(12)}px;
            }}

            QPushButton:hover,
            QPushButton:focus {{
                background: #13975a;
                border-color: #13975a;
            }}
        """)

        # ACCOUNT BUTTON

        self.logout_btn.setStyleSheet(f"""
            QPushButton {{
                background: #0f7a45;
                color: #ffffff;
                border: 1px solid #0f7a45;
                border-radius: 8px;
                font-size: {theme.fs(13)}px;
                font-weight: bold;
                padding: 0;
            }}

            QPushButton:hover,
            QPushButton:focus {{
                background: #13975a;
                border-color: #13975a;
            }}
        """)

        # HOME PAGE

        self.home_page.setStyleSheet("""
            QWidget {
                background: transparent;
            }
        """)

        self.greeting.setFont(
            QFont("Segoe UI", theme.fs(16))
        )

        self.heading.setFont(
            QFont("Segoe UI", theme.fs(52), QFont.Bold)
        )

        self.description.setFont(
            QFont("Segoe UI", theme.fs(13))
        )

        self.greeting.setStyleSheet(f"""
            color: {muted};
            background: transparent;
        """)

        self.heading.setStyleSheet(f"""
            color: {text};
            background: transparent;
        """)

        self.description.setStyleSheet(f"""
            color: {muted};
            background: transparent;
        """)

        self.btn_preorder.setStyleSheet(f"""
            QPushButton {{
                background: {accent};
                border: none;
                border-radius: 8px;
                color: {bg};
                padding: 10px 22px;
                min-height: 20px;
                font-weight: bold;
                font-size: {theme.fs(12)}px;
            }}

            QPushButton:hover {{
                background: {text};
                color: {bg};
            }}
        """)

        demo_bg = "#ffffff" if light else "#141414"
        demo_hover = "#eeeeee" if light else "#1b1b1b"

        self.btn_demo.setStyleSheet(f"""
            QPushButton {{
                background: {demo_bg};
                border: 1px solid {border};
                border-radius: 8px;
                color: {text};
                padding: 10px 22px;
                min-height: 20px;
                font-size: {theme.fs(12)}px;
            }}

            QPushButton:hover {{
                background: {demo_hover};
                border-color: {accent};
            }}
        """)

        # FEATURE CARDS

        for card in self.feature_cards:
            card.apply_theme()

        self.bg_widget.update()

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

        home_layout = QVBoxLayout(home_page)

        home_layout.setContentsMargins(
            0, 16, 0, 0
        )

        # HERO

        body_layout = QHBoxLayout()

        body_layout.setContentsMargins(
            0, 0, 0, 20
        )

        hero_panel = QWidget()
        hero_panel.setMaximumWidth(1100)

        hero_vbox = QVBoxLayout(hero_panel)

        hero_vbox.setContentsMargins(
            0, 0, 0, 0
        )

        hero_vbox.setSpacing(16)

        self.greeting = QLabel(
            "Welcome, we're glad you're here."
        )

        self.greeting.setFont(
            QFont("Segoe UI", theme.fs(16))
        )

        self.greeting.setTextFormat(
            Qt.PlainText
        )

        self.heading = QLabel(
            "Every Beat Has a Visual."
        )

        self.heading.setFont(
            QFont("Segoe UI", theme.fs(52), QFont.Bold)
        )

        self.description = QLabel(
            "VOXY uses AI to transform your music into dynamic visuals "
            "that respond to every beat, intensity and movement."
        )

        self.description.setFont(
            QFont("Segoe UI", theme.fs(13))
        )

        self.description.setWordWrap(True)

        # BUTTONS

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        self.btn_preorder = QPushButton(
            "Pre-Order Now"
        )

        self.btn_preorder.setCursor(
            Qt.PointingHandCursor
        )

        self.btn_demo = QPushButton(
            "Try the Demo"
        )

        self.btn_demo.setCursor(
            Qt.PointingHandCursor
        )

        self.btn_preorder.clicked.connect(
            lambda: self.show_plans()
        )

        btn_layout.addWidget(
            self.btn_preorder
        )

        btn_layout.addWidget(
            self.btn_demo
        )

        btn_layout.addStretch()

        hero_vbox.addStretch()

        hero_vbox.addWidget(
            self.greeting
        )

        hero_vbox.addWidget(
            self.heading
        )

        hero_vbox.addWidget(
            self.description
        )

        hero_vbox.addSpacing(10)

        hero_vbox.addLayout(
            btn_layout
        )

        hero_vbox.addStretch()

        body_layout.addWidget(
            hero_panel
        )

        body_layout.addStretch(1)

        home_layout.addLayout(
            body_layout,
            1
        )

        # FEATURE CARDS

        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(16)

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

        self.feature_cards = []

        for title, desc in cards_data:

            card = FeatureCard(
                title,
                desc
            )

            self.feature_cards.append(card)

            cards_layout.addWidget(card)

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
            f"Welcome back, {name.split('@')[0]}. Good to see you."
            if signed_in
            else "Welcome, we're glad you're here."
        )

        self.logout_btn.setText(
            name[:1].upper() if signed_in else ""
        )

        self.logout_btn.setVisible(
            signed_in
        )

        self.login_btn.setVisible(
            not signed_in
        )

    # ========================================================
    # SUBSCRIPTION
    # ========================================================

    def show_plans(self, limit_reached=False):

        dialog = subscription.PlansDialog(
            self,
            limit_reached
        )

        dialog.exec()

        if dialog.choice == "free":

            self.switch_page(2)

        elif (
            dialog.choice == "pro"
            and self.require_login()
        ):

            subscription.activate_pro(
                self.current_user
            )

            QMessageBox.information(
                self,
                "VOXY Pro",
                "Pro demo is active."
            )

    def limit_reached(self):

        self.show_plans(
            limit_reached=True
        )

    def require_login(self):

        if self.current_user is None:

            self.login_panel.open_panel(
                signup=False
            )

            return False

        return True

    # ========================================================
    # SETTINGS
    # ========================================================

    def show_settings(self):

        if self.settings_panel.is_open:

            self.settings_panel.close_panel()

        else:

            self.settings_panel.show_panel()

    def on_settings_saved(self):

        current_page = self.pages.currentIndex()

        self.bg_widget.show_image = (
            current_page in (0, 5)
            and settings.get(
                "appearance.show_background",
                True
            )
        )

        for i in range(self.pages.count()):

            page = self.pages.widget(i)

            if hasattr(page, "apply_theme"):
                page.apply_theme()

        self.apply_theme()

        self.bg_widget.apply_theme()
        self.bg_widget.update()

        if hasattr(self, "settings_panel"):
            self.settings_panel.resize_panel()
        # Apply updated UI scale
        if hasattr(self, "runtime_scaler"): 
            self.runtime_scaler.apply(1.0)
            self.apply_theme()
            self.runtime_scaler.rebuild_baseline()
            self.runtime_scaler.apply(settings.get_scale())

    # ========================================================
    # ACCOUNT MENU
    # ========================================================

    def show_account_menu(self):

        colors = theme.get_theme()

        bg = colors["PANEL"]
        text = colors["TEXT"]
        border = colors["BORDER"]

        light = settings.get(
            "appearance.theme", "Dark"
        ) == "Light"

        selected = "#e5e5e5" if light else "#333333"

        menu = QMenu(self)

        menu.setStyleSheet(f"""
            QMenu {{
                background: {bg};
                color: {text};
                border: 1px solid {border};
                font-size: {theme.fs(12)}px;
            }}

            QMenu::item {{
                padding: 8px 24px;
            }}

            QMenu::item:selected {{
                background: {selected};
            }}
        """)

        menu.addAction(
            "Log Out",
            lambda: self.set_user(None)
        )

        menu.exec(
            self.logout_btn.mapToGlobal(
                self.logout_btn.rect().bottomLeft()
            )
        )

    # ========================================================
    # SWITCH PAGE
    # ========================================================

    def switch_page(self, index):

        self.pages.setCurrentIndex(index)

        self.bg_widget.show_image = (
            index in (0, 5)
            and settings.get(
                "appearance.show_background",
                True
            )
        )

        self.bg_widget.update()

        for i, button in enumerate(self.nav_buttons):

            button.setChecked(i == index)
            button.update()

    # ========================================================
    # WINDOW RESIZE
    # ========================================================

    def resizeEvent(self, event):

        super().resizeEvent(event)

        if hasattr(self, "settings_panel"):
            self.settings_panel.resize_panel()

        if hasattr(self, "search_box") and hasattr(self, "search_btn"):
            self.search_btn.setGeometry(
                max(0, self.search_box.width() - 30),
                3,
                24,
                24
            )


# ============================================================
# RUN VOXY
# ============================================================

if __name__ == "__main__":

    # Runtime scaling is handled by RuntimeScaler.
    # Do not apply QT_SCALE_FACTOR here as well.

    app = QApplication(sys.argv)

    app.setApplicationName("VOXY")

    window = VoxyWindow()

    window.showMaximized()

    sys.exit(app.exec())
