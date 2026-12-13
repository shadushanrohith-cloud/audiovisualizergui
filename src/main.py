import sys
import os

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
import subscription


# ============================================================
# FEATURE CARD
# ============================================================

class FeatureCard(QFrame):

    def __init__(self, title, desc, parent=None):

        super().__init__(parent)

        self.setStyleSheet("""
            QFrame {
                background-color: #141414;
                border: 1px solid rgba(255, 255, 255, 0.08);
                border-radius: 16px;
            }

            QFrame:hover {
                border: 1px solid #d3d3d3;
                background-color: #1b1b1b;
            }
        """)

        self.setMinimumSize(220, 150)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(6)

        # Title
        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 11, QFont.Bold))
        title_label.setStyleSheet("""
            color: #ffffff;
            border: none;
            background: transparent;
        """)

        # Description
        desc_label = QLabel(desc)
        desc_label.setFont(QFont("Segoe UI", 9))
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("""
            color: #aaaaaa;
            border: none;
            background: transparent;
        """)

        # Learn more
        learn_more_label = QLabel("Learn more")
        learn_more_label.setFont(QFont("Segoe UI", 9))
        learn_more_label.setStyleSheet("""
            color: #aaaaaa;
            border: none;
            background: transparent;
        """)

        layout.addWidget(title_label)
        layout.addWidget(desc_label)
        layout.addStretch()
        layout.addWidget(learn_more_label)


# ============================================================
# BACKGROUND
# ============================================================

class BackgroundWidget(QWidget):

    def __init__(self, image_path, image_ratio=0.45, image_top=90, parent=None):

        super().__init__(parent)

        self._pixmap = None
        self._image_ratio = image_ratio
        self._image_top = image_top   # pushes the photo down, clear of the header
        self.show_image = True        # photo only on some pages

        if image_path and os.path.exists(image_path):
            pm = QPixmap(image_path)
            if not pm.isNull():
                self._pixmap = pm

    def paintEvent(self, event):

        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        # Black background
        painter.fillRect(self.rect(), QColor("#000000"))

        # Right-side image
        if self._pixmap is not None and self.show_image:

            split_x = int(self.width() * self._image_ratio)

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
                    Qt.KeepAspectRatioByExpanding,
                    Qt.SmoothTransformation
                )

                src_x = max(0, (scaled.width() - image_rect.width()) // 2)
                src_y = max(0, (scaled.height() - image_rect.height()) // 2)

                painter.drawPixmap(
                    image_rect,
                    scaled,
                    QRect(src_x, src_y, image_rect.width(), image_rect.height())
                )

                # Black fade
                feather_w = min(180, image_rect.width() // 3)

                if feather_w > 0:

                    gradient = QLinearGradient(split_x, 0, split_x + feather_w, 0)
                    gradient.setColorAt(0.0, QColor(0, 0, 0, 255))
                    gradient.setColorAt(1.0, QColor(0, 0, 0, 0))

                    painter.fillRect(
                        QRect(split_x, top, feather_w, image_rect.height()),
                        gradient
                    )

                # Soft black fade along the top edge of the photo
                top_fade = min(60, image_rect.height() // 4)

                if top_fade > 0:

                    vgrad = QLinearGradient(0, top, 0, top + top_fade)
                    vgrad.setColorAt(0.0, QColor(0, 0, 0, 255))
                    vgrad.setColorAt(1.0, QColor(0, 0, 0, 0))

                    painter.fillRect(
                        QRect(split_x, top, image_rect.width(), top_fade),
                        vgrad
                    )

        super().paintEvent(event)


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
    button.setIconSize(QSize(18, 18))
    button.setFixedSize(38, 30)
    button.setCursor(Qt.PointingHandCursor)
    button.setToolTip(tooltip)
    button.setAccessibleName(tooltip)
    button.setStyleSheet("""
        QPushButton { background: #ffffff; border: 1px solid #d3d3d3; border-radius: 8px; }
        QPushButton:hover, QPushButton:focus { background: #d3d3d3; }
    """)


# ============================================================
# NAVIGATION TAB  (squared, charcoal fill, hairline border)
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
        lit = active or hover

        if lit:
            # Same look for selected and hover: charcoal fill, hairline border
            box = QRectF(0.5, (self.height() - 26) / 2, self.width() - 1, 26)
            p.setBrush(QColor("#1b1b1b"))
            p.setPen(QPen(QColor(255, 255, 255, 40), 1))
            p.drawRoundedRect(box, 8, 8)   # small radius = squared look

        font = QFont("Segoe UI", 9, QFont.Normal)
        font.setLetterSpacing(QFont.AbsoluteSpacing, 1.0)   # space between letters
        p.setFont(font)
        p.setPen(QColor("#e6e6e6" if lit else "#8f8f8f"))
        p.drawText(self.rect(), Qt.AlignCenter, self.text())


# ============================================================
# VOXY MAIN WINDOW
# ============================================================

class VoxyWindow(QMainWindow):

    def __init__(self):

        super().__init__()

        self.setWindowTitle("VOXY — Every Beat Has a Visual")
        self.setMinimumSize(1024, 640)

        # ====================================================
        # BACKGROUND
        # ====================================================

        # Path is relative to this file, so it works on any computer
        img_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "..", "assets", "images.jpg"
        )

        if not os.path.exists(img_path):
            print("Background image not found:", img_path)

        bg_widget = BackgroundWidget(img_path, parent=self)
        self.bg_widget = bg_widget
        self.setCentralWidget(bg_widget)

        main_layout = QVBoxLayout(bg_widget)
        main_layout.setContentsMargins(40, 24, 40, 30)

        # ====================================================
        # NAVIGATION
        # ====================================================

        header_layout = QHBoxLayout()
        header_layout.setSpacing(2)

        # ----------------------------------------------------
        # LOGO
        # ----------------------------------------------------

        logo = QLabel("VOXY")
        logo.setFont(QFont("Segoe UI", 16, QFont.Bold))
        logo.setStyleSheet("""
            color: #ffffff;
            letter-spacing: 2px;
            background: transparent;
        """)

        header_layout.addWidget(logo)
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
            button.setCursor(Qt.PointingHandCursor)

            # Switch page
            button.clicked.connect(
                lambda checked=False, i=index: self.switch_page(i)
            )

            header_layout.addWidget(button)
            header_layout.addSpacing(4)
            self.nav_buttons.append(button)

        header_layout.addStretch()

        # ----------------------------------------------------
        # SEARCH
        # ----------------------------------------------------

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search...")
        self.search_box.setFixedSize(260, 30)
        self.search_box.setTextMargins(0, 0, 32, 0)
        self.search_box.setStyleSheet("""
            QLineEdit {
                background: #d3d3d3;
                color: #222222;
                border: none;
                border-radius: 8px;
                padding-left: 12px;
                font-size: 13px;
                placeholder-text-color: #555555;
            }
        """)

        search_btn = QPushButton(self.search_box)
        search_btn.setGeometry(260 - 30, 3, 24, 24)
        search_btn.setIcon(make_icon("search", "#555555"))
        search_btn.setIconSize(QSize(16, 16))
        search_btn.setCursor(Qt.PointingHandCursor)
        search_btn.setToolTip("Search")
        search_btn.setAccessibleName("Search")
        search_btn.setStyleSheet("""
            QPushButton { background: transparent; border: none; border-radius: 6px; }
            QPushButton:hover { background: rgba(0, 0, 0, 0.08); }
        """)

        header_layout.addWidget(self.search_box)
        header_layout.addSpacing(8)

        # ----------------------------------------------------
        # SETTINGS
        # ----------------------------------------------------

        settings_btn = QPushButton("Settings")
        settings_btn.setCursor(Qt.PointingHandCursor)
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

        header_layout.addWidget(settings_btn)
        header_layout.addSpacing(10)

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
        self.user_label.setContentsMargins(0, 0, 8, 0)   # gap after the name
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

        # The login button is green with a white icon
        self.login_btn.setIcon(make_icon("login", "#ffffff"))
        self.login_btn.setStyleSheet("""
            QPushButton { background: #0f7a45; border: 1px solid #0f7a45; border-radius: 8px; }
            QPushButton:hover, QPushButton:focus { background: #13975a; border-color: #13975a; }
        """)

        # The account button shows the user's initial instead of an icon.
        self.logout_btn.setIcon(QIcon())
        self.logout_btn.setToolTip("Account")
        self.logout_btn.setAccessibleName("Account")
        self.logout_btn.setStyleSheet("""
            QPushButton { background: #0f7a45; color: #ffffff;
                          border: 1px solid #0f7a45; border-radius: 8px;
                          font-size: 13px; font-weight: bold; padding: 0; }
            QPushButton:hover, QPushButton:focus { background: #13975a; border-color: #13975a; }
        """)

        self.user_label.hide()
        self.logout_btn.hide()

        self.login_btn.clicked.connect(
            lambda: self.login_panel.open_panel(signup=False)
        )
        self.logout_btn.clicked.connect(self.show_account_menu)

        header_layout.addSpacing(10)

        # Add navigation
        main_layout.addLayout(header_layout)

        # ====================================================
        # PAGE STACK
        # ====================================================

        self.pages = QStackedWidget()

        home_page = self.create_home_page()

        visuals_page = VisualsPage()
        tracks_page = TracksPage()
        tracks_page.can_upload = self.require_login
        tracks_page.uploads_left = lambda: subscription.remaining(self.current_user)
        tracks_page.count_upload = lambda: subscription.add_upload(self.current_user)
        tracks_page.limit_reached = self.limit_reached
        live_page = LivePage()
        output_page = OutputPage()
        about_page = AboutPage()

        self.pages.addWidget(home_page)
        self.pages.addWidget(visuals_page)
        self.pages.addWidget(tracks_page)
        self.pages.addWidget(live_page)
        self.pages.addWidget(output_page)
        self.pages.addWidget(about_page)

        main_layout.addWidget(self.pages, 1)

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

        home_layout = QVBoxLayout(home_page)
        home_layout.setContentsMargins(0, 16, 0, 0)

        # ====================================================
        # HERO
        # ====================================================

        body_layout = QHBoxLayout()
        body_layout.setContentsMargins(0, 0, 0, 20)

        hero_panel = QWidget()
        hero_panel.setMaximumWidth(1100)

        hero_vbox = QVBoxLayout(hero_panel)
        hero_vbox.setContentsMargins(0, 0, 0, 0)
        hero_vbox.setSpacing(16)

        # Subtitle
        subtitle = QLabel("Welcome, we're glad you're here.")
        subtitle.setFont(QFont("Segoe UI", 16))
        subtitle.setStyleSheet("color: #dddddd; background: transparent;")
        subtitle.setTextFormat(Qt.PlainText)
        self.greeting = subtitle

        # Heading
        heading = QLabel("Every Beat Has a Visual.")
        heading.setFont(QFont("Segoe UI", 52, QFont.Bold))
        heading.setStyleSheet("""
            color: #ffffff;
            background: transparent;
        """)

        # Description
        description = QLabel(
            "VOXY uses AI to transform your music into dynamic visuals "
            "that respond to every beat, intensity and movement."
        )
        description.setFont(QFont("Segoe UI", 13))
        description.setStyleSheet("""
            color: #cccccc;
            background: transparent;
        """)

        # ====================================================
        # BUTTONS
        # ====================================================

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        # Pre-order (the one main action: light gray fill)
        btn_preorder = QPushButton("Pre-Order Now")
        btn_preorder.setCursor(Qt.PointingHandCursor)
        btn_preorder.setStyleSheet("""
            QPushButton {
                background: #d3d3d3;
                border: none;
                border-radius: 8px;
                color: #111111;
                padding: 10px 22px;
                min-height: 20px;
                font-weight: bold;
            }

            QPushButton:hover {
                background: #ffffff;
            }
        """)

        # Demo (normal button: charcoal fill, hairline border)
        btn_demo = QPushButton("Try the Demo")
        btn_demo.setCursor(Qt.PointingHandCursor)
        btn_demo.setStyleSheet("""
            QPushButton {
                background: #141414;
                border: 1px solid rgba(255, 255, 255, 0.12);
                border-radius: 8px;
                color: #ffffff;
                padding: 10px 22px;
                min-height: 20px;
            }

            QPushButton:hover {
                background: #1b1b1b;
                border-color: #d3d3d3;
            }
        """)

        btn_preorder.clicked.connect(lambda: self.show_plans())
        btn_layout.addWidget(btn_preorder)
        btn_layout.addWidget(btn_demo)
        btn_layout.addStretch()

        # Add hero content
        hero_vbox.addStretch()
        hero_vbox.addWidget(subtitle)
        hero_vbox.addWidget(heading)
        hero_vbox.addWidget(description)
        hero_vbox.addSpacing(10)
        hero_vbox.addLayout(btn_layout)
        hero_vbox.addStretch()

        body_layout.addWidget(hero_panel)
        body_layout.addStretch(1)

        home_layout.addLayout(body_layout, 1)

        # ====================================================
        # FEATURE CARDS
        # ====================================================

        cards_layout = QHBoxLayout()
        cards_layout.setSpacing(16)

        cards_data = [
            ("AI Visual Generation", "Generates unique visuals from your music."),
            ("Track Database", "Organize, manage and play your tracks."),
            ("Live Detection", "Detects the current track in real time."),
            ("LED Integration", "Seamless output for stage walls and LED screens.")
        ]

        for title, desc in cards_data:
            cards_layout.addWidget(FeatureCard(title, desc))

        home_layout.addLayout(cards_layout)

        return home_page

    # ========================================================
    # LOGIN STATE
    # ========================================================

    def set_user(self, name):

        self.current_user = name
        signed_in = name is not None

        self.greeting.setText(
            f"Welcome back, {name.split('@')[0]}. Good to see you."
            if signed_in else "Welcome, we're glad you're here."
        )

        self.logout_btn.setText(name[:1].upper() if signed_in else "")
        self.logout_btn.setVisible(signed_in)
        self.login_btn.setVisible(not signed_in)

    def show_plans(self, limit_reached=False):

        dialog = subscription.PlansDialog(self, limit_reached)
        dialog.exec()

        if dialog.choice == "free":
            self.switch_page(2)
        elif dialog.choice == "pro" and self.require_login():
            subscription.activate_pro(self.current_user)
            QMessageBox.information(self, "VOXY Pro", "Pro demo is active.")

    def limit_reached(self):

        QMessageBox.warning(
            self, "Upload limit reached",
            "The Free plan allows 3 track uploads. Upgrade to upload more."
        )
        self.show_plans(limit_reached=True)

    def require_login(self):

        if self.current_user is None:
            self.login_panel.open_panel(signup=False)
            return False

        return True

    def show_account_menu(self):

        menu = QMenu(self)
        menu.setStyleSheet("""
            QMenu { background: #161616; color: #ffffff; border: 1px solid #333333; }
            QMenu::item { padding: 8px 24px; }
            QMenu::item:selected { background: #333333; }
        """)
        menu.addAction("Log Out", lambda: self.set_user(None))
        menu.exec(self.logout_btn.mapToGlobal(
            self.logout_btn.rect().bottomLeft()
        ))

    # ========================================================
    # SWITCH PAGE
    # ========================================================

    def switch_page(self, index):

        self.pages.setCurrentIndex(index)

        # The photo shows on Home (0) and About Us (5) only
        self.bg_widget.show_image = index in (0, 5)
        self.bg_widget.update()

        # Update active navigation
        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)


# ============================================================
# RUN VOXY
# ============================================================

if __name__ == "__main__":

    app = QApplication(sys.argv)

    window = VoxyWindow()
    window.showMaximized()

    sys.exit(app.exec())