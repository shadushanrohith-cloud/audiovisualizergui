import sys
import os
import math

from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import (
    QFont,
    QPixmap,
    QPainter,
    QPainterPath,
    QPen,
    QColor,
    QLinearGradient,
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
)

from visuals import VisualsPage
from tracks import TracksPage
from live import LivePage
from output import OutputPage
from about_us import AboutPage


class HeaderIcon(QPushButton):
    SIZE = 34

    def __init__(self, kind, parent=None):
        super().__init__(parent)
        self.kind = kind
        self.setFixedSize(self.SIZE, self.SIZE)
        self.setCursor(Qt.PointingHandCursor)
        self.setFlat(True)
        self.setStyleSheet("""
            QPushButton {
                border: none;
                background: transparent;
            }
        """)
        self.setToolTip(kind.capitalize())

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)

        rect = self.rect()
        cx = rect.width() / 2
        cy = rect.height() / 2
        color = QColor("#ffffff" if self.underMouse() else "#dddddd")

        if self.kind == "search":
            pen = QPen(color, 2)
            pen.setCapStyle(Qt.RoundCap)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)

            center = QPointF(cx - 2, cy - 2)
            radius = 6
            painter.drawEllipse(center, radius, radius)
            painter.drawLine(
                QPointF(center.x() + 4.5, center.y() + 4.5),
                QPointF(cx + 7, cy + 7)
            )

        elif self.kind == "settings":
            pen = QPen(color, 1.5)
            painter.setPen(pen)
            painter.setBrush(Qt.NoBrush)

            outer_r = 8
            inner_r = 5.2
            path = QPainterPath()

            for i in range(16):
                angle = math.pi * i / 8
                r = outer_r if i % 2 == 0 else inner_r
                x = cx + r * math.cos(angle)
                y = cy + r * math.sin(angle)

                if i == 0:
                    path.moveTo(x, y)
                else:
                    path.lineTo(x, y)

            path.closeSubpath()
            painter.drawPath(path)
            painter.drawEllipse(QPointF(cx, cy), 2.4, 2.4)

        super().paintEvent(event)


class BackgroundWidget(QWidget):
    def __init__(self, image_path, parent=None):
        super().__init__(parent)
        self.pixmap = QPixmap(image_path) if os.path.exists(image_path) else None

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        painter.fillRect(self.rect(), QColor("#050505"))

        if self.pixmap and not self.pixmap.isNull():
            # Fill the whole window without stretching the image.
            scaled = self.pixmap.scaled(
                self.size(),
                Qt.KeepAspectRatioByExpanding,
                Qt.SmoothTransformation
            )

            x = max(0, (scaled.width() - self.width()) // 2)
            y = max(0, (scaled.height() - self.height()) // 2)

            painter.drawPixmap(
                self.rect(),
                scaled,
                QRectF(
                    x, y, self.width(), self.height()
                ).toRect()
            )

            # Dark overlay so text remains readable.
            overlay = QLinearGradient(0, 0, 0, self.height())
            overlay.setColorAt(0.0, QColor(0, 0, 0, 110))
            overlay.setColorAt(0.45, QColor(0, 0, 0, 30))
            overlay.setColorAt(0.75, QColor(0, 0, 0, 65))
            overlay.setColorAt(1.0, QColor(0, 0, 0, 190))
            painter.fillRect(self.rect(), overlay)

            # Darken the header area.
            top_fade = QLinearGradient(0, 0, 0, 180)
            top_fade.setColorAt(0.0, QColor(0, 0, 0, 175))
            top_fade.setColorAt(1.0, QColor(0, 0, 0, 0))
            painter.fillRect(
                self.rect().adjusted(0, 0, 0, -self.height() + 180),
                top_fade
            )

        painter.end()


class FeatureCard(QFrame):
    def __init__(self, icon, title, desc, parent=None):
        super().__init__(parent)

        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        self.setStyleSheet("""
            QFrame {
                background: rgba(0, 0, 0, 185);
                border: 1px solid rgba(255, 255, 255, 0.38);
                border-radius: 14px;
            }
            QFrame:hover {
                background: rgba(0, 0, 0, 215);
                border: 1px solid rgba(255, 255, 255, 0.75);
            }
        """)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 17, 22, 17)
        layout.setSpacing(5)

        icon_label = QLabel(icon)
        icon_label.setFont(QFont("Segoe UI Symbol", 20))
        icon_label.setStyleSheet(
            "color: white; background: transparent; border: none;"
        )

        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 10, QFont.Bold))
        title_label.setStyleSheet(
            "color: white; background: transparent; border: none;"
        )

        desc_label = QLabel(desc)
        desc_label.setWordWrap(True)
        desc_label.setFont(QFont("Segoe UI", 9))
        desc_label.setStyleSheet(
            "color: #dddddd; background: transparent; border: none;"
        )

        arrow = QLabel("→")
        arrow.setFont(QFont("Segoe UI", 15))
        arrow.setStyleSheet(
            "color: white; background: transparent; border: none;"
        )

        layout.addWidget(icon_label)
        layout.addWidget(title_label)
        layout.addWidget(desc_label)
        layout.addStretch()
        layout.addWidget(arrow)


class VoxyWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("VOXY — Every Beat Has a Visual")
        self.setMinimumSize(900, 600)

        script_dir = os.path.dirname(os.path.abspath(__file__))
        img_path = os.path.abspath(
            os.path.join(script_dir, "..", "assets", "concert_bg.jpg")
        )

        self.bg = BackgroundWidget(img_path)
        self.setCentralWidget(self.bg)

        self.main_layout = QVBoxLayout(self.bg)
        self.main_layout.setContentsMargins(42, 20, 42, 28)
        self.main_layout.setSpacing(0)

        self.create_header()

        self.pages = QStackedWidget()
        self.pages.setStyleSheet("""
            QStackedWidget {
                background: transparent;
                border: none;
            }
        """)

        self.home_page = self.create_home_page()

        self.pages.addWidget(self.home_page)
        self.pages.addWidget(VisualsPage())
        self.pages.addWidget(TracksPage())
        self.pages.addWidget(LivePage())
        self.pages.addWidget(OutputPage())
        self.pages.addWidget(AboutPage())

        self.main_layout.addWidget(self.pages, 1)

        self.switch_page(0)

    def create_header(self):
        header = QHBoxLayout()
        header.setSpacing(7)

        logo = QLabel("VOXY")
        logo.setAlignment(Qt.AlignCenter)
        logo.setFont(QFont("Segoe UI", 17, QFont.Bold))
        logo.setStyleSheet("""
            QLabel {
                color: white;
                background: transparent;
                border: none;
                letter-spacing: 4px;
            }
        """)
        logo.setFixedWidth(105)

        header.addWidget(logo)
        header.addStretch(1)

        self.nav_buttons = []

        nav_data = [
            ("Home", 0),
            ("Visuals", 1),
            ("Tracks", 2),
            ("Live", 3),
            ("Output", 4),
            ("About Us", 5),
        ]

        for label, index in nav_data:
            button = QPushButton(label)
            button.setCursor(Qt.PointingHandCursor)
            button.setCheckable(True)
            button.setMinimumHeight(38)

            button.setStyleSheet("""
                QPushButton {
                    color: #dddddd;
                    background: transparent;
                    border: none;
                    border-bottom: 2px solid transparent;
                    font-family: "Segoe UI";
                    font-size: 11px;
                    padding: 7px 10px;
                }

                QPushButton:hover {
                    color: white;
                }

                QPushButton:checked {
                    color: white;
                    border-bottom: 2px solid white;
                    font-weight: bold;
                }
            """)

            button.clicked.connect(
                lambda checked=False, i=index: self.switch_page(i)
            )

            header.addWidget(button)
            self.nav_buttons.append(button)

        header.addStretch(1)

        header.addWidget(HeaderIcon("search"))
        header.addWidget(HeaderIcon("settings"))

        divider = QFrame()
        divider.setFixedSize(1, 22)
        divider.setStyleSheet(
            "background: rgba(255,255,255,0.35); border: none;"
        )
        header.addWidget(divider)

        launch = QPushButton("Launch VOXY  →")
        launch.setCursor(Qt.PointingHandCursor)
        launch.setFixedHeight(38)

        launch.setStyleSheet("""
            QPushButton {
                color: white;
                background: rgba(0,0,0,80);
                border: 1px solid rgba(255,255,255,0.65);
                border-radius: 19px;
                padding: 0 16px;
                font-family: "Segoe UI";
                font-size: 10px;
                font-weight: bold;
            }

            QPushButton:hover {
                background: white;
                color: black;
            }
        """)

        header.addWidget(launch)

        self.main_layout.addLayout(header)

    def create_home_page(self):
        page = QWidget()
        page.setStyleSheet("background: transparent;")

        root = QVBoxLayout(page)
        root.setContentsMargins(0, 0, 0, 0)
        root.setSpacing(0)

        hero = QVBoxLayout()
        hero.setAlignment(Qt.AlignCenter)
        hero.setSpacing(10)

        hero.addStretch(1)

        heading = QLabel(
            "Your Mind Has a Soundtrack.\n"
            "It’s Time to Hear It."
        )

        heading.setObjectName("heroHeading")
        heading.setAlignment(Qt.AlignCenter)
        heading.setWordWrap(True)
        heading.setFont(QFont("Segoe UI", 42, QFont.Normal))

        heading.setStyleSheet("""
            QLabel {
                color: white;
                background: transparent;
                border: none;
            }
        """)

        subtitle = QLabel(
            "Experience real-time music created from your thoughts. "
            "Focus deeper. Relax faster. Create like never before."
        )

        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setWordWrap(True)
        subtitle.setMaximumWidth(760)
        subtitle.setFont(QFont("Segoe UI", 12))

        subtitle.setStyleSheet("""
            QLabel {
                color: #eeeeee;
                background: transparent;
                border: none;
            }
        """)

        buttons = QHBoxLayout()
        buttons.setAlignment(Qt.AlignCenter)
        buttons.setSpacing(16)

        preorder = QPushButton("Pre-Order Now   →")
        preorder.setCursor(Qt.PointingHandCursor)
        preorder.setFixedHeight(54)

        preorder.setStyleSheet("""
            QPushButton {
                color: white;
                background: #000000;
                border: 1px solid rgba(255,255,255,0.25);
                border-radius: 27px;
                padding: 0 28px;
                font-size: 12px;
                font-weight: bold;
            }

            QPushButton:hover {
                background: #ffffff;
                color: #000000;
            }
        """)

        demo = QPushButton("Try the Demo   ▶")
        demo.setCursor(Qt.PointingHandCursor)
        demo.setFixedHeight(54)

        demo.setStyleSheet("""
            QPushButton {
                color: white;
                background: rgba(0,0,0,60);
                border: 1px solid rgba(255,255,255,0.75);
                border-radius: 27px;
                padding: 0 28px;
                font-size: 12px;
            }

            QPushButton:hover {
                background: rgba(255,255,255,35);
            }
        """)

        buttons.addWidget(preorder)
        buttons.addWidget(demo)

        hero.addWidget(heading)
        hero.addWidget(subtitle, 0, Qt.AlignCenter)
        hero.addSpacing(12)
        hero.addLayout(buttons)

        hero.addStretch(1)

        root.addLayout(hero, 1)

        cards = QHBoxLayout()
        cards.setSpacing(16)

        card_data = [
            ("◉", "Real-time calming",
             "Real-time calming soundscapes."),

            ("✿", "Private & encrypted",
             "Encrypted brain data, always."),

            ("♫", "AI music generation",
             "Let your brain generate music."),

            ("✦", "Neuroscience based",
             "Built with real neuroscience."),
        ]

        for icon, title, desc in card_data:
            card = FeatureCard(icon, title, desc)
            card.setMinimumHeight(130)
            cards.addWidget(card, 1)

        root.addLayout(cards)

        return page

    def resizeEvent(self, event):
        super().resizeEvent(event)

        w = self.width()
        h = self.height()

        margin_x = max(20, min(42, int(w * 0.028)))
        margin_top = max(12, min(20, int(h * 0.020)))
        margin_bottom = max(16, min(28, int(h * 0.028)))

        self.main_layout.setContentsMargins(
            margin_x,
            margin_top,
            margin_x,
            margin_bottom
        )

        heading = self.home_page.findChild(QLabel, "heroHeading")

        if heading:
            size = max(28, min(42, int(w * 0.027)))
            heading.setFont(QFont("Segoe UI", size, QFont.Normal))

    def switch_page(self, index):
        self.pages.setCurrentIndex(index)

        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)


if __name__ == "__main__":
    app = QApplication(sys.argv)

    window = VoxyWindow()

    # Starts maximized, but the layout remains responsive
    # if you restore or resize the window.
    window.showMaximized()

    sys.exit(app.exec())
