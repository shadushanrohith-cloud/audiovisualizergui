import sys
import os

from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import (
    QFont,
    QPixmap,
    QPainter,
    QColor,
    QLinearGradient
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
    QStackedWidget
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
                background-color: #000000;
                border: 1px solid rgba(255, 255, 255, 0.6);
                border-radius: 12px;
            }

            QFrame:hover {
                border: 1px solid rgba(255, 255, 255, 0.9);
                background-color: #050505;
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
            color: #FFFFFF;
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

        script_dir = os.path.dirname(
            os.path.abspath(__file__)
        )

        img_path = os.path.abspath(
            os.path.join(
                script_dir,
                "..",
                "assets",
                "concert_bg.jpg"
            )
        )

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

            button = QPushButton(label)

            button.setCursor(
                Qt.PointingHandCursor
            )

            button.setCheckable(True)

            button.setFlat(True)

            button.setStyleSheet("""
                QPushButton {
                    color: #aaaaaa;
                    background: transparent;
                    border: none;
                    font-family: "Segoe UI";
                    font-size: 11px;
                    padding: 8px 10px;
                }

                QPushButton:hover {
                    color: #ffffff;
                }

                QPushButton:checked {
                    color: #ffffff;
                    font-weight: bold;
                    border-bottom: 2px solid #ffffff;
                }
            """)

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

        search_btn = QPushButton(
            "Search"
        )

        search_btn.setCursor(
            Qt.PointingHandCursor
        )

        search_btn.setStyleSheet("""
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
            search_btn
        )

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
        # LAUNCH VOXY
        # ----------------------------------------------------

        launch_btn = QPushButton(
            "Launch VOXY"
        )

        launch_btn.setCursor(
            Qt.PointingHandCursor
        )

        launch_btn.setStyleSheet("""
            QPushButton {
                background: rgba(255, 255, 255, 0.08);
                border: 1px solid rgba(255, 255, 255, 0.3);
                border-radius: 16px;
                color: #ffffff;
                padding: 6px 16px;
                font-size: 12px;
            }

            QPushButton:hover {
                background: rgba(255, 255, 255, 0.25);
            }
        """)

        header_layout.addWidget(
            launch_btn
        )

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
            40,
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
            680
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
            12
        )

        # Subtitle
        subtitle = QLabel(
            "AI   AUDIO   VISUALS"
        )

        subtitle.setFont(
            QFont(
                "Segoe UI",
                9,
                QFont.Bold
            )
        )

        subtitle.setStyleSheet("""
            color: #888888;
            letter-spacing: 2px;
            background: transparent;
        """)

        # Heading
        heading = QLabel(
            "Every Beat\nHas a Visual."
        )

        heading.setFont(
            QFont(
                "Segoe UI",
                48,
                QFont.Bold
            )
        )

        heading.setStyleSheet("""
            color: #ffffff;
            background: transparent;
        """)

        # Description
        description = QLabel(
            "VOXY uses AI to transform your music into dynamic visuals\n"
            "that respond to every beat, intensity and movement."
        )

        description.setFont(
            QFont(
                "Segoe UI",
                11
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