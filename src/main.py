import urllib.request
import os
import sys

import settings
import theme
import subscription
from ui_scaling import RuntimeScaler

from PySide6.QtCore import Qt, QSize, QPointF, QRectF
from PySide6.QtGui import (
    QFont, QPixmap, QPainter, QColor, QIcon, QPen
)
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QLabel,
    QPushButton, QFrame, QMenu, QMessageBox, QSizePolicy, QStackedWidget,
    QLineEdit, QWidgetAction, QProgressBar, QFileDialog, QInputDialog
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

        self.profile_page = self.create_profile_page()
        self.pages.addWidget(self.profile_page)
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



    def create_profile_page(self):
        page = QWidget()
        page.setStyleSheet("QWidget { background: transparent; }")

        layout = QVBoxLayout(page)
        layout.setContentsMargins(40, 30, 40, 30)
        layout.setSpacing(20)

        heading = QLabel("My Profile")
        heading.setStyleSheet(
            "color: #FFFFFF; font-size: 28px; font-weight: bold;"
        )

        subtitle = QLabel("Manage your account information")
        subtitle.setStyleSheet("color: #B8C0CC; font-size: 13px;")

        card = QFrame()
        card.setObjectName("profileCard")
        card.setStyleSheet("""
            QFrame#profileCard {
                background-color: rgba(40, 45, 55, 0.85);
                border: 1px solid #555B66;
                border-radius: 14px;
            }
        """)

        card_layout = QVBoxLayout(card)
        card_layout.setContentsMargins(30, 25, 30, 25)
        card_layout.setSpacing(18)

        self.profile_avatar = QLabel("U")
        self.profile_avatar.setFixedSize(90, 90)
        self.profile_avatar.setAlignment(Qt.AlignCenter)
        self.profile_avatar.setStyleSheet("""
            background-color: #16A085;
            color: white;
            border-radius: 45px;
            font-size: 34px;
            font-weight: bold;
        """)

        self.profile_username = QLabel("Username")
        self.profile_email = QLabel("Email")
        self.profile_plan = QLabel("Plan: Free")
        self.profile_usage = QLabel("Upload Usage: 0/3")

        for label in (
            self.profile_username,
            self.profile_email,
            self.profile_plan,
            self.profile_usage
        ):
            label.setStyleSheet(
                "color: #FFFFFF; font-size: 15px; padding: 5px;"
            )



        self.avatar_section = QWidget(card)
        self.avatar_layout = QVBoxLayout(self.avatar_section)
        self.avatar_layout.setContentsMargins(0, 5, 0, 5)
        self.avatar_layout.setSpacing(16)

        # Profile avatar
        self.avatar_layout.addWidget(
            self.profile_avatar, 0, Qt.AlignCenter
        )

        # Change Photo button
        photo_button = QPushButton("Change Photo")
        photo_button.setCursor(Qt.PointingHandCursor)
        photo_button.setFixedSize(125, 36)
        photo_button.clicked.connect(self.change_profile_photo)
        photo_button.setStyleSheet("""
            QPushButton {
                background-color: #16A085;
                color: white;
                border: none;
                border-radius: 8px;
                font-size: 13px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #138D75;
            }
        """)

        # Remove Photo button
        remove_button = QPushButton("Remove Photo")
        remove_button.setCursor(Qt.PointingHandCursor)
        remove_button.setFixedSize(125, 36)
        remove_button.clicked.connect(self.remove_profile_photo)
        remove_button.setStyleSheet("""
            QPushButton {
                background-color: transparent;
                color: #FF7777;
                border: 1px solid #A94A4A;
                border-radius: 8px;
                font-size: 13px;
            }
            QPushButton:hover {
                background-color: rgba(255, 80, 80, 0.12);
                border: 1px solid #FF7777;
            }
        """)

        # Keep both buttons in one centered row
        photo_buttons_layout = QHBoxLayout()
        photo_buttons_layout.setSpacing(12)
        photo_buttons_layout.addWidget(photo_button)
        photo_buttons_layout.addWidget(remove_button)

        self.avatar_layout.addLayout(photo_buttons_layout)

        card_layout.addWidget(self.avatar_section)
        card_layout.addWidget(self.profile_username)
        card_layout.addWidget(self.profile_email)
        card_layout.addWidget(self.profile_plan)
        card_layout.addWidget(self.profile_usage)


        edit_button = QPushButton("Edit Profile")
        edit_button.setCursor(Qt.PointingHandCursor)
        edit_button.clicked.connect(self.edit_profile)
        edit_button.setStyleSheet("""
            QPushButton {
                background-color: #16A085;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 11px 24px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #138D75;
            }
        """)

        back_button = QPushButton("Back to Home")
        back_button.setCursor(Qt.PointingHandCursor)
        back_button.clicked.connect(lambda: self.switch_page(0))
        back_button.setStyleSheet("""
            QPushButton {
                background-color: #0f7a45;
                color: white;
                border: none;
                border-radius: 8px;
                padding: 10px 22px;
                font-weight: bold;
            }
            QPushButton:hover {
                background-color: #13975a;
            }
        """)

        button_layout = QHBoxLayout()
        button_layout.addWidget(edit_button)
        button_layout.addWidget(back_button)
        button_layout.addStretch()

        layout.addWidget(heading)
        layout.addWidget(subtitle)
        layout.addWidget(card)
        layout.addLayout(button_layout)
        layout.addStretch()

        return page

    def show_profile(self):
        username = self.current_user or "User"
        email = self.current_email or "Email unavailable"
        plan = self.current_plan.capitalize()


        self.profile_avatar.setPixmap(QPixmap())
        self.profile_avatar.setText(username[0].upper())

        photo_url = supabase_auth.get_profile_photo_url(username)

        if photo_url:
            try:
                with urllib.request.urlopen(
                    photo_url,
                    timeout=10
                ) as response:
                    image_data = response.read()

                pixmap = QPixmap()
                if pixmap.loadFromData(image_data):
                    self.profile_avatar.setPixmap(
                        pixmap.scaled(
                            90,
                            90,
                            Qt.KeepAspectRatioByExpanding,
                            Qt.SmoothTransformation
                        )
                    )
                    self.profile_avatar.setText("")

            except Exception as error:
                print("Profile photo loading failed:", error)


        self.profile_username.setText(f"Username: {username}")
        self.profile_email.setText(f"Email: {email}")
        self.profile_plan.setText(f"Plan: {plan}")

        if plan.lower() == "pro":
            usage = f"{self.uploads_used} uploads"
        else:
            usage = f"{self.uploads_used}/{self.uploads_limit}"

        self.profile_usage.setText(f"Upload Usage: {usage}")

        self.switch_page(6)



    def edit_profile(self):
        username, ok = QInputDialog.getText(
            self,
            "Edit Username",
            "Enter your new username:",
            text=self.current_user
        )

        if not ok or not username.strip():
            return

        new_username = username.strip()

        success, error = supabase_auth.update_username(
            self.current_user,
            new_username
        )

        if not success:
            QMessageBox.warning(
                self,
                "Update Failed",
                error or "Could not update username."
            )
            return

        self.current_user = new_username
        self.logout_btn.setText(new_username[0].upper())
        self.greeting.setText(
            f"Welcome back, {new_username}. Good to see you."
        )

        QMessageBox.information(
            self,
            "Success",
            "Username updated successfully."
        )

        self.show_profile()

    def change_profile_photo(self):
        photo_path, _ = QFileDialog.getOpenFileName(
            self,
            "Select Profile Photo",
            "",
            "Images (*.png *.jpg *.jpeg *.webp)"
        )

        if not photo_path:
            return

        photo_url, error = supabase_auth.upload_profile_photo(
            self.current_user,
            photo_path
        )

        if not photo_url:
            QMessageBox.warning(
                self,
                "Upload Failed",
                error or "Could not upload profile photo."
            )
            return

        success, error = supabase_auth.save_profile_photo_url(
            self.current_user,
            photo_url
        )

        if not success:
            QMessageBox.warning(
                self,
                "Save Failed",
                error or "Could not save profile photo."
            )
            return

        QMessageBox.information(
            self,
            "Success",
            "Profile photo updated successfully."
        )

        self.show_profile()

    def remove_profile_photo(self):
        reply = QMessageBox.question(
            self,
            "Remove Profile Photo",
            "Are you sure you want to remove your profile photo?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if reply != QMessageBox.Yes:
            return

        success, error = supabase_auth.remove_profile_photo(
            self.current_user
        )

        if not success:
            QMessageBox.warning(
                self,
                "Remove Failed",
                error or "Could not remove profile photo."
            )
            return

        QMessageBox.information(
            self,
            "Success",
            "Profile photo removed successfully."
        )

        self.show_profile()

    def set_user(self, name):
        self.current_user = name

        # Update user for both pages
        self.visuals_page.set_user(name)
        self.tracks_page.set_user(name)

        signed_in = name is not None

        self.current_email = None
        self.current_plan = "free"
        self.uploads_used = 0
        self.uploads_limit = 3

        if signed_in:
            self.current_email = supabase_auth.get_user_email(name)

            rows, error = supabase_auth.api(
                "GET",
                "profiles?select=plan,uploads_used,uploads_limit&limit=1",
                name
            )

            if rows and isinstance(rows, list):
                profile = rows[0]
                self.current_plan = profile.get("plan", "free")
                self.uploads_used = profile.get("uploads_used", 0)
                self.uploads_limit = profile.get("uploads_limit", 3)

        self.greeting.setText(
            f"Welcome back, {name.split('@')[0]}. Good to see you."
            if signed_in else "Welcome, we're glad you're here."
        )

        self.logout_btn.setText(
            name[:1].upper() if signed_in else ""
        )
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
        light = is_light()

        menu = QMenu(self)
        menu.setMinimumWidth(320)

        menu.setStyleSheet(f"""
            QMenu {{
                background: {c["PANEL"]};
                color: {c["TEXT"]};
                border: 1px solid {c["BORDER"]};
                border-radius: 16px;
                padding: 7px;
            }}
            QMenu::item {{
                padding: 12px 15px;
                min-height: 24px;
                border-radius: 9px;
                font-size: 14px;
                font-weight: 600;
            }}
            QMenu::item:selected {{
                background: {"#e5e5e5" if light else "#263448"};
            }}
            QMenu::separator {{
                height: 1px;
                background: {c["BORDER"]};
                margin: 8px 5px;
            }}
        """)

        username = self.current_user or "User"
        email = self.current_email or "Email unavailable"
        plan = self.current_plan.capitalize()

        # Account header
        header = QWidget()
        header.setMinimumWidth(290)

        header_layout = QHBoxLayout(header)
        header_layout.setContentsMargins(8, 8, 8, 10)
        header_layout.setSpacing(12)

        avatar = QLabel(username[0].upper())
        avatar.setFixedSize(54, 54)
        avatar.setAlignment(Qt.AlignCenter)
        avatar.setStyleSheet("""
            background-color: #079C9A;
            color: white;
            border-radius: 34px;
            font-size: 24px;
            font-weight: bold;
        """)

        details = QVBoxLayout()
        details.setSpacing(7)

        name_label = QLabel(username)
        name_label.setStyleSheet(
            "font-size: 16px; font-weight: bold; color: #FFFFFF;"
        )

        email_label = QLabel(email)
        email_label.setWordWrap(True)
        email_label.setStyleSheet(
            "font-size: 11px; color: #AAB4C5;"
        )

        details.addWidget(name_label)
        details.addWidget(email_label)

        header_layout.addWidget(avatar)
        header_layout.addLayout(details, 1)

        header_action = QWidgetAction(menu)
        header_action.setDefaultWidget(header)
        menu.addAction(header_action)

        menu.addSeparator()

        # Subscription Plan Card
        plan_card = QFrame()
        plan_card.setMinimumWidth(290)
        plan_card.setObjectName("planCard")
        plan_card.setStyleSheet("""
            QFrame#planCard {
                background-color: #292317;
                border: 1px solid #A98535;
                border-radius: 14px;
            }
        """)

        plan_layout = QHBoxLayout(plan_card)
        plan_layout.setContentsMargins(13, 11, 13, 11)
        plan_layout.setSpacing(11)

        crown = QLabel("♛")
        crown.setFixedSize(46, 46)
        crown.setAlignment(Qt.AlignCenter)
        crown.setStyleSheet("""
            background-color: #49391D;
            color: #FFD15C;
            border: 2px solid #B58A35;
            border-radius: 29px;
            font-size: 25px;
        """)

        plan_details = QVBoxLayout()
        plan_details.setSpacing(5)

        plan_title = QLabel("SUBSCRIPTION PLAN")
        plan_title.setObjectName("planTitle")
        plan_title.setFrameShape(QFrame.NoFrame)
        plan_title.setStyleSheet("""
            QLabel#planTitle {
                color: #F2C45B;
                font-size: 12px;
                font-weight: bold;
                background: transparent;
                border: none;
                padding: 0px;
            }
        """)

        plan_name = QLabel(f"{plan} Plan")
        plan_name.setStyleSheet(
            "color: #FFFFFF; font-size: 16px; font-weight: bold;"
        )

        plan_details.addWidget(plan_title)
        plan_details.addWidget(plan_name)

        plan_badge = QLabel(plan.upper())
        plan_badge.setAlignment(Qt.AlignCenter)
        plan_badge.setMinimumWidth(65)
        plan_badge.setStyleSheet("""
            background-color: #F3C34D;
            color: #30230C;
            border-radius: 15px;
            padding: 8px 12px;
            font-size: 12px;
            font-weight: bold;
        """)

        plan_layout.addWidget(crown)
        plan_layout.addLayout(plan_details, 1)
        plan_layout.addWidget(plan_badge)

        plan_action = QWidgetAction(menu)
        plan_action.setDefaultWidget(plan_card)
        menu.addAction(plan_action)

        menu.addSeparator()

        # Upload Usage Card
        usage_card = QFrame()
        usage_card.setMinimumWidth(290)
        usage_card.setObjectName("usageCard")
        usage_card.setStyleSheet("""
            QFrame#usageCard {
                background-color: #102D2B;
                border: 1px solid #237F70;
                border-radius: 14px;
            }
        """)

        usage_layout = QVBoxLayout(usage_card)
        usage_layout.setContentsMargins(13, 11, 13, 11)
        usage_layout.setSpacing(9)

        usage_header = QHBoxLayout()

        usage_icon = QLabel("☁")
        usage_icon.setFixedSize(42, 42)
        usage_icon.setAlignment(Qt.AlignCenter)
        usage_icon.setStyleSheet("""
            color: #48E7BD;
            font-size: 27px;
            background: transparent;
            border: none;
        """)

        usage_details = QVBoxLayout()
        usage_details.setSpacing(5)

        usage_title = QLabel("UPLOAD USAGE")
        usage_title.setObjectName("usageTitle")
        usage_title.setFrameShape(QFrame.NoFrame)
        usage_title.setStyleSheet("""
            QLabel#usageTitle {
                color: #48E7BD;
                font-size: 12px;
                font-weight: bold;
                background: transparent;
                border: none;
                padding: 0px;
            }
        """)

        if plan.lower() == "pro":
            usage_text = f"{self.uploads_used} uploads used"
            percentage_text = "∞"
            progress_value = 0
        else:
            limit = max(1, self.uploads_limit)
            used = max(0, self.uploads_used)
            percentage = min(100, int(used / limit * 100))

            usage_text = (
                f"{used} / {self.uploads_limit} uploads used"
            )
            percentage_text = f"{percentage}%"
            progress_value = percentage

        usage_value = QLabel(usage_text)
        usage_value.setStyleSheet(
            "color: #FFFFFF; font-size: 14px; font-weight: bold;"
        )

        usage_details.addWidget(usage_title)
        usage_details.addWidget(usage_value)

        percentage_label = QLabel(percentage_text)
        percentage_label.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
        percentage_label.setStyleSheet(
            "color: #48E7BD; font-size: 17px; font-weight: bold;"
        )

        usage_header.addWidget(usage_icon)
        usage_header.addLayout(usage_details, 1)
        usage_header.addWidget(percentage_label)

        progress = QProgressBar()
        progress.setRange(0, 100)
        progress.setValue(progress_value)
        progress.setTextVisible(False)
        progress.setFixedHeight(9)
        progress.setStyleSheet("""
            QProgressBar {
                background-color: #244A43;
                border: none;
                border-radius: 6px;
            }
            QProgressBar::chunk {
                background-color: #42E6B6;
                border-radius: 6px;
            }
        """)

        usage_layout.addLayout(usage_header)
        usage_layout.addWidget(progress)

        usage_action = QWidgetAction(menu)
        usage_action.setDefaultWidget(usage_card)
        menu.addAction(usage_action)

        menu.addSeparator()

        # My Profile
        profile_action = menu.addAction("♙    My Profile    ›")
        profile_action.triggered.connect(self.show_profile)

        # Logout
        logout_action = menu.addAction("⇥    Logout    ›")
        logout_action.triggered.connect(self.logout_user)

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
