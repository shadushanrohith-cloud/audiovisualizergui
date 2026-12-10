
import os
import sys

from PySide6.QtCore import (
    Qt, QRect, QEvent, QPoint, QPropertyAnimation,
    QEasingCurve, Signal, QSize, QPointF, QRectF, QTimer
)

from PySide6.QtGui import (
    QFont, QPixmap, QPainter, QColor, QLinearGradient,
    QKeySequence, QIcon, QPen, QShortcut
)

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout,
    QHBoxLayout, QLabel, QPushButton, QFrame,
    QSizePolicy, QStackedWidget, QLineEdit, QGridLayout,
    QMessageBox
)

from visuals import VisualsPage
from tracks import TracksPage
from live import LivePage
from output import OutputPage
from about_us import AboutPage

from accounts import account_manager


# ============================================================
# VOXY BLACK & GOLD THEME
# ============================================================

GOLD = "#E5B943"
GOLD_LIGHT = "#F5D77B"
BLACK = "#080808"
PANEL = "#141414"
PANEL_LIGHT = "#1D1D1D"
WHITE = "#F5F2E9"
GREY = "#A7A7A7"
BORDER = "rgba(229,185,67,0.25)"


# ============================================================
# FEATURE CARD
# ============================================================

class FeatureCard(QFrame):

    def __init__(self, title, desc, parent=None):
        super().__init__(parent)

        self.setStyleSheet("""
            QFrame {
                background-color: #141414;
                border: 1px solid rgba(229,185,67,0.16);
                border-radius: 20px;
            }

            QFrame:hover {
                border: 1px solid #E5B943;
                background-color: #1D1D1D;
            }
        """)

        self.setMinimumSize(220, 150)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(18, 18, 18, 18)
        layout.setSpacing(8)

        title_label = QLabel(title)
        title_label.setFont(QFont("Segoe UI", 11, QFont.Bold))
        title_label.setStyleSheet("""
            color: #F5D77B;
            border: none;
            background: transparent;
        """)

        desc_label = QLabel(desc)
        desc_label.setFont(QFont("Segoe UI", 9))
        desc_label.setWordWrap(True)
        desc_label.setStyleSheet("""
            color: #aaaaaa;
            border: none;
            background: transparent;
        """)

        learn_more_label = QLabel("EXPLORE  →")
        learn_more_label.setFont(QFont("Segoe UI", 8, QFont.Bold))
        learn_more_label.setStyleSheet("""
            color: #E5B943;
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

    def __init__(
        self,
        image_path,
        image_ratio=0.45,
        image_top=90,
        parent=None
    ):

        super().__init__(parent)

        self._pixmap = None
        self._image_ratio = image_ratio
        self._image_top = image_top
        self.show_image = True

        if image_path and os.path.exists(image_path):
            pm = QPixmap(image_path)

            if not pm.isNull():
                self._pixmap = pm

    def paintEvent(self, event):

        painter = QPainter(self)
        painter.setRenderHint(QPainter.SmoothPixmapTransform)

        painter.fillRect(self.rect(), QColor(BLACK))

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

                feather_w = min(180, image_rect.width() // 3)

                if feather_w > 0:

                    gradient = QLinearGradient(
                        split_x, 0,
                        split_x + feather_w, 0
                    )

                    gradient.setColorAt(0.0, QColor(0, 0, 0, 255))
                    gradient.setColorAt(1.0, QColor(0, 0, 0, 0))

                    painter.fillRect(
                        QRect(
                            split_x,
                            top,
                            feather_w,
                            image_rect.height()
                        ),
                        gradient
                    )

                top_fade = min(60, image_rect.height() // 4)

                if top_fade > 0:

                    vgrad = QLinearGradient(
                        0, top, 0, top + top_fade
                    )

                    vgrad.setColorAt(0.0, QColor(0, 0, 0, 255))
                    vgrad.setColorAt(1.0, QColor(0, 0, 0, 0))

                    painter.fillRect(
                        QRect(
                            split_x,
                            top,
                            image_rect.width(),
                            top_fade
                        ),
                        vgrad
                    )

        painter.end()


# ============================================================
# LOGIN PANEL
# ============================================================

PANEL_WIDTH = 380


class LoginPanel(QWidget):

    logged_in = Signal(str)

    def __init__(self, parent):

        super().__init__(parent)

        self.signup_mode = False
        self.closing = False

        self.dim = QWidget(self)
        self.dim.setStyleSheet(
            "background: rgba(0, 0, 0, 0.75);"
        )

        self.panel = QFrame(self)
        self.panel.setObjectName("panel")

        self.panel.setStyleSheet("""
            #panel {
                background: #0B0B0B;
                border-left: 1px solid #E5B943;
            }

            QLabel {
                color: #F5F2E9;
                background: transparent;
            }

            QLineEdit {
                background: #171717;
                color: #ffffff;
                padding: 11px;
                border: 1px solid rgba(229,185,67,0.3);
                border-radius: 8px;
                selection-background-color: #E5B943;
            }

            QLineEdit:focus {
                border: 1px solid #E5B943;
            }

            QPushButton {
                color: #aaaaaa;
                background: transparent;
                border: none;
                padding: 8px;
            }

            QPushButton:hover,
            QPushButton:focus {
                color: #F5D77B;
            }

            #submit {
                background: #E5B943;
                color: #080808;
                border-radius: 18px;
                padding: 11px;
                font-weight: bold;
            }

            #submit:hover,
            #submit:focus {
                background: #F5D77B;
            }
        """)

        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(32, 24, 32, 32)
        layout.setSpacing(12)

        layout.addSpacing(60)

        logo = QLabel("VOXY")
        logo.setStyleSheet("""
            color: #E5B943;
            font-size: 14px;
            font-weight: bold;
            letter-spacing: 5px;
        """)

        layout.addWidget(logo)

        self.title = QLabel()
        self.title.setStyleSheet(
            "font-size: 27px; font-weight: bold;"
        )

        layout.addWidget(self.title)

        subtitle = QLabel(
            "Your music. Your visuals. Your experience."
        )

        subtitle.setStyleSheet(
            "color: #888888; font-size: 11px;"
        )

        layout.addWidget(subtitle)
        layout.addSpacing(15)

        self.username = QLineEdit()
        self.username.setPlaceholderText("Username")

        self.password = QLineEdit()
        self.password.setPlaceholderText("Password")
        self.password.setEchoMode(QLineEdit.Password)

        self.confirm = QLineEdit()
        self.confirm.setPlaceholderText("Confirm password")
        self.confirm.setEchoMode(QLineEdit.Password)

        for field in (
            self.username,
            self.password,
            self.confirm
        ):
            field.returnPressed.connect(self.submit)
            layout.addWidget(field)

        self.message = QLabel()
        self.message.setWordWrap(True)
        self.message.setStyleSheet("color: #ff8080;")

        layout.addWidget(self.message)

        self.submit_btn = QPushButton()
        self.submit_btn.setObjectName("submit")
        self.submit_btn.clicked.connect(self.submit)

        layout.addWidget(self.submit_btn)

        self.switch_btn = QPushButton()
        self.switch_btn.clicked.connect(
            lambda: self.set_mode(not self.signup_mode)
        )

        layout.addWidget(self.switch_btn)
        layout.addStretch()

        self.anim = QPropertyAnimation(
            self.panel, b"pos", self
        )

        self.anim.setDuration(280)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.finished.connect(self._finished)

        QShortcut(
            QKeySequence(Qt.Key_Escape),
            self,
            activated=self.close_panel,
            context=Qt.WidgetWithChildrenShortcut
        )

        self.dim.installEventFilter(self)
        parent.installEventFilter(self)

        self.hide()

    def set_mode(self, signup):

        self.signup_mode = signup

        self.title.setText(
            "Create account" if signup else "Welcome back"
        )

        self.submit_btn.setText(
            "Create Account" if signup else "Log In"
        )

        self.switch_btn.setText(
            "Already have an account? Log in"
            if signup else "New to VOXY? Create an account"
        )

        self.confirm.setVisible(signup)

        self.password.clear()
        self.confirm.clear()
        self.message.clear()

        self.message.setStyleSheet("color: #ff8080;")

    def open_panel(self, signup=False):

        self.anim.stop()
        self.closing = False

        self.set_mode(signup)
        self._fit()

        self.show()
        self.raise_()

        self._slide(
            self.width(),
            self.width() - PANEL_WIDTH
        )

        self.username.setFocus()

    def close_panel(self):

        if not account_manager.is_logged_in():

            self.message.setText(
                "Please log in to continue."
            )

            self.message.setStyleSheet(
                "color: #ff8080;"
            )

            return

        self.closing = True

        self._slide(
            self.panel.x(),
            self.width()
        )

    def _slide(self, start, end):

        self.anim.stop()

        self.anim.setStartValue(QPoint(start, 0))
        self.anim.setEndValue(QPoint(end, 0))

        self.anim.start()

    def _finished(self):

        if self.closing:

            self.password.clear()
            self.confirm.clear()
            self.message.clear()

            self.hide()
            self.closing = False

    def _fit(self):

        self.setGeometry(self.parentWidget().rect())
        self.dim.setGeometry(self.rect())

        self.panel.resize(
            PANEL_WIDTH,
            self.height()
        )

    def eventFilter(self, obj, event):

        if (
            obj is self.parentWidget()
            and event.type() == QEvent.Resize
        ):

            self.anim.stop()
            self._fit()

            if self.closing:

                self.panel.move(self.width(), 0)
                self.hide()
                self.closing = False

            else:

                self.panel.move(
                    self.width() - PANEL_WIDTH,
                    0
                )

        elif (
            obj is self.dim
            and event.type() == QEvent.MouseButtonPress
        ):

            self.close_panel()
            return True

        return super().eventFilter(obj, event)

    def submit(self):

        name = self.username.text().strip()
        password = self.password.text()

        if not name or not password:

            self.message.setText(
                "Enter a username and password."
            )

            return

        if self.signup_mode:

            if len(password) < 4:

                self.message.setText(
                    "Password must be at least 4 characters."
                )

                return

            if password != self.confirm.text():

                self.message.setText(
                    "The passwords don't match."
                )

                return

            success, message = account_manager.register_user(
                name,
                password
            )

            if not success:

                self.message.setText(message)
                return

            self.set_mode(False)
            self.username.setText(name)

            self.message.setText(
                "Account created successfully! Please log in."
            )

            self.message.setStyleSheet(
                "color: #80e0a0;"
            )

            return

        success, message = account_manager.authenticate_user(
            name,
            password
        )

        if not success:

            self.message.setText(message)
            return

        current_name = account_manager.current_user

        self.username.clear()
        self.password.clear()
        self.confirm.clear()
        self.message.clear()

        self.logged_in.emit(current_name)

        self.close_panel()


# ============================================================
# FULL-SCREEN SUBSCRIPTION PAGE
# ============================================================

class SubscriptionPage(QWidget):

    plan_selected = Signal(str)
    back_requested = Signal()

    def __init__(self, parent=None):

        super().__init__(parent)

        self.current_plan = None
        self.first_selection = True

        self.setStyleSheet("""
            QWidget {
                background-color: #080808;
                color: #F5F2E9;
                font-family: 'Segoe UI';
            }

            QFrame#planCard {
                background-color: #151515;
                border: 1px solid rgba(229,185,67,0.25);
                border-radius: 20px;
            }

            QFrame#proCard {
                background-color: #19160E;
                border: 1px solid #E5B943;
                border-radius: 20px;
            }

            QLabel {
                background: transparent;
            }

            QPushButton {
                background: #E5B943;
                color: #080808;
                border: none;
                border-radius: 20px;
                padding: 12px 20px;
                font-weight: bold;
                font-size: 12px;
            }

            QPushButton:hover {
                background: #F5D77B;
            }

            QPushButton#secondary {
                background: transparent;
                color: #F5F2E9;
                border: 1px solid rgba(255,255,255,0.2);
            }

            QPushButton#secondary:hover {
                border-color: #E5B943;
                color: #F5D77B;
            }
        """)

        root = QVBoxLayout(self)
        root.setContentsMargins(55, 25, 55, 30)
        root.setSpacing(12)

        # TOP BAR
        top = QHBoxLayout()

        logo = QLabel("VOXY")
        logo.setStyleSheet("""
            color: #E5B943;
            font-size: 20px;
            font-weight: bold;
            letter-spacing: 5px;
        """)

        top.addWidget(logo)
        top.addStretch()

        self.back_btn = QPushButton("← Back to VOXY")
        self.back_btn.setObjectName("secondary")
        self.back_btn.clicked.connect(self.back_requested.emit)

        top.addWidget(self.back_btn)

        root.addLayout(top)

        root.addStretch(1)

        # HEADING
        eyebrow = QLabel("YOUR VOXY EXPERIENCE")
        eyebrow.setAlignment(Qt.AlignCenter)
        eyebrow.setStyleSheet("""
            color: #E5B943;
            font-size: 10px;
            font-weight: bold;
            letter-spacing: 4px;
        """)

        root.addWidget(eyebrow)

        heading = QLabel("Choose Your Experience")
        heading.setAlignment(Qt.AlignCenter)
        heading.setStyleSheet("""
            color: #F5F2E9;
            font-size: 34px;
            font-weight: bold;
        """)

        root.addWidget(heading)

        subtitle = QLabel(
            "Find the plan that matches the way you experience music."
        )

        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setStyleSheet(
            "color: #999999; font-size: 12px;"
        )

        root.addWidget(subtitle)
        root.addSpacing(20)

        # PLAN CARDS
        plans = QHBoxLayout()
        plans.setSpacing(22)

        # FREE CARD
        free_card = QFrame()
        free_card.setObjectName("planCard")
        free_card.setMinimumWidth(300)

        free_layout = QVBoxLayout(free_card)
        free_layout.setContentsMargins(28, 25, 28, 25)
        free_layout.setSpacing(13)

        free_tag = QLabel("START YOUR JOURNEY")
        free_tag.setStyleSheet("""
            color: #AAAAAA;
            font-size: 9px;
            font-weight: bold;
            letter-spacing: 2px;
        """)

        free_title = QLabel("VOXY Free")
        free_title.setStyleSheet(
            "font-size: 25px; font-weight: bold;"
        )

        free_price = QLabel("Free")
        free_price.setStyleSheet("""
            color: #E5B943;
            font-size: 34px;
            font-weight: bold;
        """)

        free_description = QLabel(
            "Everything you need to get started with VOXY."
        )

        free_description.setWordWrap(True)
        free_description.setStyleSheet(
            "color: #999999; font-size: 11px;"
        )

        free_features = QLabel(
            "✓  3 lifetime uploads\n"
            "✓  Maximum 3 stored tracks\n"
            "✓  Standard music management\n"
            "✓  Access to core features\n"
            "✓  Organise your music library"
        )

        free_features.setStyleSheet("""
            color: #D0D0D0;
            font-size: 12px;
            line-height: 1.8;
        """)

        free_features.setWordWrap(True)

        free_layout.addWidget(free_tag)
        free_layout.addWidget(free_title)
        free_layout.addWidget(free_price)
        free_layout.addWidget(free_description)
        free_layout.addSpacing(8)
        free_layout.addWidget(free_features)
        free_layout.addStretch()

        self.free_btn = QPushButton("Continue with Free")
        self.free_btn.clicked.connect(
            lambda: self.plan_selected.emit("free")
        )

        free_layout.addWidget(self.free_btn)

        # PRO CARD
        pro_card = QFrame()
        pro_card.setObjectName("proCard")
        pro_card.setMinimumWidth(300)

        pro_layout = QVBoxLayout(pro_card)
        pro_layout.setContentsMargins(28, 25, 28, 25)
        pro_layout.setSpacing(13)

        pro_tag = QLabel("THE COMPLETE EXPERIENCE")
        pro_tag.setStyleSheet("""
            color: #E5B943;
            font-size: 9px;
            font-weight: bold;
            letter-spacing: 2px;
        """)

        pro_title = QLabel("VOXY Pro")
        pro_title.setStyleSheet(
            "font-size: 25px; font-weight: bold;"
        )

        pro_price = QLabel("Unlimited")
        pro_price.setStyleSheet("""
            color: #F5D77B;
            font-size: 34px;
            font-weight: bold;
        """)

        pro_description = QLabel(
            "Enjoy the full potential of your music experience."
        )

        pro_description.setWordWrap(True)
        pro_description.setStyleSheet(
            "color: #999999; font-size: 11px;"
        )

        pro_features = QLabel(
            "✓  Unlimited lifetime uploads\n"
            "✓  Unlimited stored tracks\n"
            "✓  Premium visualizations\n"
            "✓  Advanced audio effects\n"
            "✓  Future premium features"
        )

        pro_features.setStyleSheet("""
            color: #E4DCC8;
            font-size: 12px;
            line-height: 1.8;
        """)

        pro_features.setWordWrap(True)

        pro_layout.addWidget(pro_tag)
        pro_layout.addWidget(pro_title)
        pro_layout.addWidget(pro_price)
        pro_layout.addWidget(pro_description)
        pro_layout.addSpacing(8)
        pro_layout.addWidget(pro_features)
        pro_layout.addStretch()

        self.pro_btn = QPushButton("Activate Pro Demo")
        self.pro_btn.clicked.connect(
            lambda: self.plan_selected.emit("pro")
        )

        pro_layout.addWidget(self.pro_btn)

        plans.addWidget(free_card, 1)
        plans.addWidget(pro_card, 1)

        root.addLayout(plans)

        # PAYMENT NOTICE
        note = QLabel(
            "DEMO MODE  •  No real payment is collected. "
            "Online payments are not connected yet."
        )

        note.setAlignment(Qt.AlignCenter)
        note.setStyleSheet("""
            color: #888888;
            font-size: 10px;
            padding: 12px;
        """)

        root.addWidget(note)

        self.status_label = QLabel("")
        self.status_label.setAlignment(Qt.AlignCenter)
        self.status_label.setStyleSheet(
            "color: #E5B943; font-size: 11px;"
        )

        root.addWidget(self.status_label)

        root.addStretch(1)

    def set_context(self, current_plan=None, first_selection=True):

        self.current_plan = current_plan
        self.first_selection = first_selection

        self.back_btn.setVisible(not first_selection)

        if current_plan == "free":
            self.status_label.setText(
                "Your current plan: VOXY Free"
            )
        elif current_plan == "pro":
            self.status_label.setText(
                "Your current plan: VOXY Pro (Demo)"
            )
        else:
            self.status_label.setText(
                "Select a plan to continue to VOXY."
            )


# ============================================================
# ICONS
# ============================================================

def make_icon(kind, color=WHITE):

    pm = QPixmap(48, 48)
    pm.fill(Qt.transparent)

    p = QPainter(pm)
    p.setRenderHint(QPainter.Antialiasing)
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
    button.setIcon(make_icon(kind, GOLD))
    button.setIconSize(QSize(20, 20))
    button.setFixedSize(34, 34)

    button.setCursor(Qt.PointingHandCursor)
    button.setToolTip(tooltip)
    button.setAccessibleName(tooltip)

    button.setStyleSheet("""
        QPushButton {
            background: #171717;
            border: 1px solid #E5B943;
            border-radius: 17px;
        }

        QPushButton:hover,
        QPushButton:focus {
            background: #302710;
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
        self.setFixedSize(114, 34)

    def paintEvent(self, event):

        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)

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
                QColor(229, 185, 67, 28)
            )

            p.setPen(
                QPen(QColor(229, 185, 67, 65), 1)
            )

            p.drawRoundedRect(box, 6, 6)

        font = QFont(
            "Segoe UI",
            9,
            QFont.Normal
        )

        font.setLetterSpacing(
            QFont.AbsoluteSpacing,
            1.0
        )

        p.setFont(font)

        p.setPen(
            QColor(GOLD_LIGHT if lit else "#999999")
        )

        p.drawText(
            self.rect(),
            Qt.AlignCenter,
            self.text()
        )

        p.end()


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

        self.current_user = None
        self.current_username = None
        self.last_page_index = 0

        # ----------------------------------------------------
        # OUTER STACK
        # This allows the subscription screen to occupy the
        # entire application window.
        # ----------------------------------------------------

        self.root_stack = QStackedWidget()
        self.setCentralWidget(self.root_stack)

        # ----------------------------------------------------
        # MAIN APPLICATION BACKGROUND
        # ----------------------------------------------------

        img_path = os.path.join(
            os.path.dirname(os.path.abspath(__file__)),
            "..",
            "assets",
            "images.jpg"
        )

        if not os.path.exists(img_path):
            print("Background image not found:", img_path)

        bg_widget = BackgroundWidget(
            img_path,
            parent=self.root_stack
        )

        self.bg_widget = bg_widget
        self.root_stack.addWidget(bg_widget)

        main_layout = QVBoxLayout(bg_widget)

        main_layout.setContentsMargins(
            40, 24, 40, 30
        )

        # ----------------------------------------------------
        # HEADER
        # ----------------------------------------------------

        header_layout = QHBoxLayout()
        header_layout.setSpacing(2)

        logo = QLabel("VOXY")

        logo.setFont(
            QFont("Segoe UI", 16, QFont.Bold)
        )

        logo.setStyleSheet("""
            color: #E5B943;
            letter-spacing: 3px;
            background: transparent;
        """)

        header_layout.addWidget(logo)
        header_layout.addStretch()

        # ----------------------------------------------------
        # NAVIGATION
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

            button.clicked.connect(
                lambda checked=False, i=index:
                self.switch_page(i)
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
        self.search_box.setFixedSize(180, 34)
        self.search_box.setTextMargins(0, 0, 30, 0)

        self.search_box.setStyleSheet("""
            QLineEdit {
                background: #1B1B1B;
                color: #F5F2E9;
                border: 1px solid rgba(229,185,67,0.4);
                border-radius: 17px;
                padding-left: 14px;
                font-size: 13px;
            }

            QLineEdit:focus {
                border: 1px solid #E5B943;
            }
        """)

        search_btn = QPushButton(self.search_box)
        search_btn.setGeometry(180 - 31, 3, 28, 28)

        search_btn.setIcon(
            make_icon("search", GOLD)
        )

        search_btn.setIconSize(QSize(18, 18))
        search_btn.setCursor(Qt.PointingHandCursor)
        search_btn.setToolTip("Search")

        search_btn.setStyleSheet("""
            QPushButton {
                background: #292313;
                border: none;
                border-radius: 14px;
            }

            QPushButton:hover {
                background: #443719;
            }
        """)

        header_layout.addWidget(self.search_box)
        header_layout.addSpacing(8)

        # ----------------------------------------------------
        # SUBSCRIPTION BUTTON
        # ----------------------------------------------------

        self.subscription_btn = QPushButton("Subscription")

        self.subscription_btn.setCursor(
            Qt.PointingHandCursor
        )

        self.subscription_btn.setFixedHeight(32)

        self.subscription_btn.setStyleSheet("""
            QPushButton {
                color: #F5D77B;
                background: transparent;
                border: 1px solid rgba(229,185,67,0.6);
                border-radius: 15px;
                padding: 5px 12px;
                font-size: 11px;
            }

            QPushButton:hover {
                background: rgba(229,185,67,0.12);
                border-color: #F5D77B;
            }
        """)

        self.subscription_btn.clicked.connect(
            self.open_subscription
        )

        header_layout.addWidget(self.subscription_btn)
        header_layout.addSpacing(8)

        # ----------------------------------------------------
        # ACCOUNT BUTTONS
        # ----------------------------------------------------

        self.user_label = QLabel()

        self.user_label.setStyleSheet("""
            color: #F5D77B;
            background: transparent;
            font-size: 12px;
            padding: 0 5px;
        """)

        self.login_btn = QPushButton("Log In")
        self.logout_btn = QPushButton("Log Out")

        account_button_style = """
            QPushButton {
                color: #080808;
                background: #E5B943;
                border: 1px solid #E5B943;
                border-radius: 15px;
                padding: 7px 15px;
                font-size: 11px;
                font-weight: bold;
            }

            QPushButton:hover {
                background: #F5D77B;
                border-color: #F5D77B;
            }
        """

        for button in (self.login_btn, self.logout_btn):

            button.setCursor(Qt.PointingHandCursor)
            button.setStyleSheet(account_button_style)
            button.setFixedHeight(32)

        header_layout.addWidget(self.user_label)
        header_layout.addWidget(self.login_btn)
        header_layout.addWidget(self.logout_btn)

        self.user_label.hide()
        self.logout_btn.hide()
        self.login_btn.show()

        header_layout.addSpacing(10)

        main_layout.addLayout(header_layout)

        # ----------------------------------------------------
        # MAIN PAGE STACK
        # ----------------------------------------------------

        self.pages = QStackedWidget()

        home_page = self.create_home_page()

        visuals_page = VisualsPage()
        self.tracks_page = TracksPage()
        live_page = LivePage()
        output_page = OutputPage()
        about_page = AboutPage()

        self.pages.addWidget(home_page)
        self.pages.addWidget(visuals_page)
        self.pages.addWidget(self.tracks_page)
        self.pages.addWidget(live_page)
        self.pages.addWidget(output_page)
        self.pages.addWidget(about_page)

        main_layout.addWidget(self.pages, 1)

        self.switch_page(0)

        # ----------------------------------------------------
        # SUBSCRIPTION PAGE
        # ----------------------------------------------------

        self.subscription_page = SubscriptionPage(
            self.root_stack
        )

        self.subscription_page.plan_selected.connect(
            self.handle_plan_selection
        )

        self.subscription_page.back_requested.connect(
            self.return_from_subscription
        )

        self.root_stack.addWidget(self.subscription_page)

        # ----------------------------------------------------
        # LOGIN PANEL
        # ----------------------------------------------------

        self.login_panel = LoginPanel(bg_widget)

        self.login_panel.logged_in.connect(
            self.set_user
        )

        # ----------------------------------------------------
        # BUTTON CONNECTIONS
        # ----------------------------------------------------

        self.login_btn.clicked.connect(
            lambda: self.login_panel.open_panel(signup=False)
        )

        self.logout_btn.clicked.connect(
            self.logout_user
        )

        # ----------------------------------------------------
        # INITIAL AUTHENTICATION
        # ----------------------------------------------------

        QTimer.singleShot(
            0,
            lambda: self.login_panel.open_panel(
                signup=not account_manager.has_accounts()
            )
        )

    # ========================================================
    # HOME PAGE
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

        body_layout = QHBoxLayout()
        body_layout.setContentsMargins(0, 0, 0, 20)

        hero_panel = QWidget()
        hero_panel.setMaximumWidth(1100)

        hero_vbox = QVBoxLayout(hero_panel)
        hero_vbox.setContentsMargins(0, 0, 0, 0)
        hero_vbox.setSpacing(16)

        subtitle = QLabel(
            "Welcome, we're glad you're here."
        )

        subtitle.setFont(QFont("Segoe UI", 16))

        subtitle.setStyleSheet("""
            color: #D7CBAE;
            background: transparent;
        """)

        self.greeting = subtitle

        heading = QLabel(
            "Every Beat Has a Visual."
        )

        heading.setFont(
            QFont("Segoe UI", 52, QFont.Bold)
        )

        heading.setStyleSheet("""
            color: #F5F2E9;
            background: transparent;
        """)

        description = QLabel(
            "VOXY uses AI to transform your music into dynamic visuals "
            "that respond to every beat, intensity and movement."
        )

        description.setFont(QFont("Segoe UI", 13))
        description.setWordWrap(True)

        description.setStyleSheet("""
            color: #cccccc;
            background: transparent;
        """)

        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(12)

        btn_preorder = QPushButton("Pre-Order Now")
        btn_preorder.setCursor(Qt.PointingHandCursor)

        btn_preorder.setStyleSheet("""
            QPushButton {
                background: #E5B943;
                border: 1px solid #E5B943;
                border-radius: 20px;
                color: #080808;
                padding: 10px 22px;
                min-height: 20px;
                font-weight: bold;
            }

            QPushButton:hover {
                background: #F5D77B;
            }
        """)

        btn_demo = QPushButton("Try the Demo")
        btn_demo.setCursor(Qt.PointingHandCursor)

        btn_demo.setStyleSheet("""
            QPushButton {
                background: rgba(0,0,0,0.65);
                border: 1px solid rgba(229,185,67,0.5);
                border-radius: 20px;
                color: #F5D77B;
                padding: 10px 22px;
                min-height: 20px;
            }

            QPushButton:hover {
                background: rgba(229,185,67,0.15);
                border-color: #E5B943;
            }
        """)

        btn_layout.addWidget(btn_preorder)
        btn_layout.addWidget(btn_demo)
        btn_layout.addStretch()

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

        for title, desc in cards_data:

            cards_layout.addWidget(
                FeatureCard(title, desc)
            )

        home_layout.addLayout(cards_layout)

        return home_page

    # ========================================================
    # ACCOUNT IDENTIFIER
    # ========================================================

    def get_account_username(self):

        if hasattr(account_manager, "get_current_account_key"):
            return account_manager.get_current_account_key()

        return getattr(
            account_manager,
            "current_username",
            None
        )

    # ========================================================
    # SUBSCRIPTION
    # ========================================================

    def get_user_plan(self):

        if not account_manager.is_logged_in():
            return None

        username = self.get_account_username()

        if not username:
            return None

        return account_manager.get_subscription(username)

    def open_subscription(self):

        if not account_manager.is_logged_in():

            QMessageBox.information(
                self,
                "Login required",
                "Please log in to view your subscription."
            )

            self.login_panel.open_panel(signup=False)
            return

        plan = self.get_user_plan()

        self.last_page_index = self.pages.currentIndex()

        self.subscription_page.set_context(
            current_plan=plan,
            first_selection=False
        )

        self.root_stack.setCurrentWidget(
            self.subscription_page
        )

    def handle_plan_selection(self, plan):

        if not account_manager.is_logged_in():
            return

        username = self.get_account_username()

        if not username:

            QMessageBox.warning(
                self,
                "Account error",
                "Could not identify your account. "
                "Please log in again."
            )

            return

        if plan == "pro":

            confirmation = QMessageBox.question(
                self,
                "Activate VOXY Pro Demo",
                "You are about to activate the VOXY Pro demo.\n\n"
                "This gives your account unlimited uploads and "
                "unlimited stored tracks.\n\n"
                "No real payment will be collected. "
                "Online payments are not connected yet.\n\n"
                "Do you want to continue?",
                QMessageBox.Yes | QMessageBox.No,
                QMessageBox.No
            )

            if confirmation != QMessageBox.Yes:
                return

        success = account_manager.set_subscription(
            username,
            plan
        )

        if not success:

            QMessageBox.warning(
                self,
                "Subscription error",
                "Your plan could not be saved. Please try again."
            )

            return

        if plan == "pro":

            QMessageBox.information(
                self,
                "Welcome to VOXY Pro!",
                "Your Pro demo has been activated successfully."
            )

        else:

            QMessageBox.information(
                self,
                "VOXY Free activated",
                "Your Free plan is now active. Enjoy VOXY!"
            )

        self.refresh_subscription()

        # Go to the main application after choosing a plan.
        self.root_stack.setCurrentWidget(self.bg_widget)
        self.switch_page(0)

    def return_from_subscription(self):

        if not account_manager.is_logged_in():
            return

        self.root_stack.setCurrentWidget(self.bg_widget)

        self.switch_page(
            self.last_page_index
        )

    def refresh_subscription(self):

        plan = self.get_user_plan()

        if plan == "pro":
            self.subscription_btn.setText("VOXY PRO")

        elif plan == "free":
            self.subscription_btn.setText("VOXY FREE")

        else:
            self.subscription_btn.setText("Subscription")

        if hasattr(self.tracks_page, "refresh_subscription"):
            self.tracks_page.refresh_subscription()

    # ========================================================
    # LOGIN STATE
    # ========================================================

    def set_user(self, name):

        self.current_user = name
        self.current_username = self.get_account_username()

        signed_in = name is not None

        self.greeting.setText(
            f"Welcome back, {name}. Good to see you."
            if signed_in
            else "Welcome, we're glad you're here."
        )

        self.user_label.setText(
            f"Hi, {name}" if signed_in else ""
        )

        self.user_label.setTextFormat(Qt.PlainText)

        self.user_label.setVisible(signed_in)
        self.logout_btn.setVisible(signed_in)
        self.login_btn.setVisible(not signed_in)

        self.user_label.update()
        self.logout_btn.update()
        self.login_btn.update()

        # Give the Tracks page the logged-in account.
        if hasattr(self.tracks_page, "set_current_user"):
            self.tracks_page.set_current_user(
                self.current_username
            )

        self.refresh_subscription()

        # First login: show the full-screen plan selection.
        # Existing users with a saved plan go directly to VOXY.
        has_plan = account_manager.has_selected_subscription(
            self.current_username
        )

        if not has_plan:

            self.subscription_page.set_context(
                current_plan=None,
                first_selection=True
            )

            QTimer.singleShot(
                300,
                lambda: self.root_stack.setCurrentWidget(
                    self.subscription_page
                )
                if account_manager.is_logged_in()
                else None
            )

        else:

            self.root_stack.setCurrentWidget(
                self.bg_widget
            )

    # ========================================================
    # LOGOUT
    # ========================================================

    def logout_user(self):

        # Clear the account from the Tracks page.
        if hasattr(self.tracks_page, "set_current_user"):
            self.tracks_page.set_current_user(None)

        account_manager.logout()

        self.current_user = None
        self.current_username = None

        self.greeting.setText(
            "Welcome, we're glad you're here."
        )

        self.user_label.clear()
        self.user_label.hide()

        self.logout_btn.hide()
        self.login_btn.show()

        self.subscription_btn.setText(
            "Subscription"
        )

        self.switch_page(0)

        self.root_stack.setCurrentWidget(
            self.bg_widget
        )

        QTimer.singleShot(
            0,
            lambda: self.login_panel.open_panel(signup=False)
        )

    # ========================================================
    # SWITCH PAGE
    # ========================================================

    def switch_page(self, index):

        self.pages.setCurrentIndex(index)

        self.bg_widget.show_image = (
            index in (0, 5)
        )

        self.bg_widget.update()

        for i, button in enumerate(self.nav_buttons):
            button.setChecked(i == index)


# ============================================================
# RUN VOXY
# ============================================================

if __name__ == "__main__":

    app = QApplication(sys.argv)

    app.setStyle("Fusion")

    window = VoxyWindow()

    window.showMaximized()

    sys.exit(app.exec())
