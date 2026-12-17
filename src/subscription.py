"""VOXY plans: 3 free uploads per user, then Pro (demo, no payment)."""
import json
import os

from PySide6.QtCore import Qt, QPoint, QRect, QRectF
from PySide6.QtGui import QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QButtonGroup, QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QRadioButton, QVBoxLayout
)

FREE_LIMIT = 3
DEBUG = False   # set to True to print the user name and plan info in the terminal
DATA_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plans_data.json")


# ============================================================
# STORAGE
# ============================================================

def _key(user):
    # Same account no matter how the name is typed: "Bob@X.com " == "bob@x.com"
    return (user or "").strip().lower()


def _load():
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            data = json.load(f)
            return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(data):
    tmp = DATA_FILE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
    os.replace(tmp, DATA_FILE)   # never leaves a half-written file


def _info(user):
    data = _load()
    k = _key(user)
    # also find entries saved earlier under a differently typed name
    for name, info in data.items():
        if _key(name) == k:
            return info
    return {}


def _update(user, **changes):
    data = _load()
    k = _key(user)
    # merge any old differently-typed entry into the clean key
    merged = {}
    for name in list(data):
        if _key(name) == k:
            merged.update(data.pop(name))
    merged.update(changes)
    data[k] = merged
    _save(data)


def remaining(user):
    info = _info(user)
    if DEBUG:
        print(f"DEBUG remaining: user={user!r} info={info} file={DATA_FILE}")
    if info.get("pro"):
        return float("inf")
    return max(0, FREE_LIMIT - info.get("used", 0))


def add_upload(user):
    _update(user, used=_info(user).get("used", 0) + 1)


def activate_pro(user, plan=None):
    _update(user, pro=True, plan=plan)


def deactivate_pro(user):
    _update(user, pro=False, plan=None)


# ============================================================
# PLANS DIALOG
# ============================================================

BOX_WIDTH = 950
BOX_MIN_HEIGHT = 490

# key, label, price, billing period, description
PLANS = (
    ("monthly",    "Monthly",    "$9.99",  "per month",
     "Flexible. Pay month to month and cancel any time."),
    ("six_months", "Six months", "$49.99", "every 6 months",
     "Save about 17%. Works out to roughly $8.33 a month."),
    ("annual",     "Annual",     "$89.99", "per year",
     "Best value. Save about 25%, roughly $7.50 a month."),
)


class _Box(QFrame):
    """One plain wide box: solid shiny black, thin white outline, rounded corners."""

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setPen(QPen(QColor(255, 255, 255, 46), 1))     # thin white outline
        p.setBrush(QColor("#050505"))                    # solid black, no fade
        # 0.5 inset keeps the 1px line fully inside the box so it isn't clipped
        p.drawRoundedRect(QRectF(0.5, 0.5, self.width() - 1, self.height() - 1), 8, 8)


class PlansDialog(QDialog):
    """Upgrade window: one wide rounded black box, no title bar and no close
    button. Click anywhere outside the box (or press Esc) and it closes.

    After exec(): self.choice is 'free', 'pro' or None, and self.plan is
    'monthly', 'six_months', 'annual' or None."""

    def __init__(self, parent, limit_reached=False):
        super().__init__(parent, Qt.Dialog | Qt.FramelessWindowHint)
        self.setAttribute(Qt.WA_TranslucentBackground)
        self.choice = None
        self.plan = None
        self.setStyleSheet("""
            QLabel { color: #cccccc; font-size: 14px; background: transparent; font-family: 'Segoe UI'; }
            QLabel#title { color: #ffffff; font-size: 24px; font-weight: 600; }
            QLabel#heading { color: #ffffff; font-size: 20px; font-weight: 600; }
            QLabel#hint { color: #9a9a9a; font-size: 12px; }
            QLabel#price { color: #ffffff; font-size: 16px; font-weight: 600; }
            QLabel#desc { color: #9a9a9a; font-size: 12px; }
            QFrame#line { background: rgba(255,255,255,0.12); max-height: 1px; border: none; }
            QPushButton {
                background: #141414; color: #ffffff; padding: 11px 24px;
                font-family: 'Segoe UI';
                border: 1px solid rgba(255,255,255,0.18); border-radius: 8px;
            }
            QPushButton:hover, QPushButton:focus { background: #1b1b1b; border-color: #d3d3d3; }
            QPushButton#main { background: #d3d3d3; color: #222222; border: none;
                               border-radius: 8px; font-weight: 600; }
            QPushButton#main:hover, QPushButton#main:focus { background: #ffffff; }
            QRadioButton { color: #9a9a9a; font-size: 15px; font-family: 'Segoe UI';
                           spacing: 12px; padding: 6px 0px; background: transparent; }
            QRadioButton:hover, QRadioButton:checked { color: #ffffff; }
            QRadioButton::indicator { width: 16px; height: 16px; border-radius: 10px;
                                      border: 2px solid #777777; background: transparent; }
            QRadioButton::indicator:checked {
                border: 2px solid #d3d3d3;
                background: qradialgradient(cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5,
                    stop:0 #d3d3d3, stop:0.5 #d3d3d3, stop:0.55 transparent, stop:1 transparent);
            }
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)

        self.box = _Box()
        self.box.setFixedWidth(BOX_WIDTH)
        self.box.setMinimumHeight(BOX_MIN_HEIGHT)
        outer.addWidget(self.box, 0, Qt.AlignCenter)

        page = QVBoxLayout(self.box)
        page.setContentsMargins(110, 36, 110, 36)
        page.setSpacing(16)

        title = QLabel("You've used your 3 free uploads" if limit_reached else "Choose your VOXY plan")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignCenter)
        page.addWidget(title)
        page.addSpacing(10)

        if not limit_reached:
            page.addLayout(self._row("VOXY Free", "Upload up to 3 tracks free.", None, "Start free", "free", False))
            line = QFrame()
            line.setObjectName("line")
            page.addWidget(line)

        heading = QLabel("VOXY Pro")
        heading.setObjectName("heading")
        page.addWidget(heading)
        page.addWidget(QLabel("Unlimited track uploads."))

        # Three plan options, pick one
        self.plan_group = QButtonGroup(self)
        for key, label, price, per, desc in PLANS:
            block = QVBoxLayout()
            block.setSpacing(0)

            top = QHBoxLayout()
            option = QRadioButton(label)
            option.setProperty("plan", key)
            option.setCursor(Qt.PointingHandCursor)
            option.setMinimumHeight(32)
            option.setChecked(key == "monthly")
            self.plan_group.addButton(option)
            top.addWidget(option)
            top.addStretch()
            price_label = QLabel(f"{price}  {per}")
            price_label.setObjectName("price")
            top.addWidget(price_label)
            block.addLayout(top)

            desc_label = QLabel(desc)
            desc_label.setObjectName("desc")
            desc_label.setContentsMargins(28, 0, 0, 0)   # lines up under the label text
            block.addWidget(desc_label)

            page.addLayout(block)

        page.addStretch()

        note = QLabel("Demo only: no payment is taken.")
        note.setObjectName("hint")
        note.setAlignment(Qt.AlignCenter)
        page.addWidget(note)

        go = QPushButton("Activate Pro demo")
        go.setObjectName("main")
        go.setFixedSize(380, 46)
        go.setCursor(Qt.PointingHandCursor)
        go.clicked.connect(lambda: self._pick("pro"))
        page.addWidget(go, 0, Qt.AlignHCenter)

    def _row(self, name, text, hint, button_text, choice, main):
        row = QHBoxLayout()
        row.setSpacing(24)
        info = QVBoxLayout()
        info.setSpacing(4)
        heading = QLabel(name)
        heading.setObjectName("heading")
        info.addWidget(heading)
        info.addWidget(QLabel(text))
        if hint:
            note = QLabel(hint)
            note.setObjectName("hint")
            info.addWidget(note)
        row.addLayout(info, 1)
        button = QPushButton(button_text)
        button.setFixedWidth(220)
        button.setCursor(Qt.PointingHandCursor)
        if main:
            button.setObjectName("main")
        button.clicked.connect(lambda: self._pick(choice))
        row.addWidget(button, 0, Qt.AlignVCenter)
        return row

    def _pick(self, choice):
        self.choice = choice
        checked = self.plan_group.checkedButton()
        self.plan = checked.property("plan") if (choice == "pro" and checked) else None
        self.accept()

    def showEvent(self, event):
        # Cover the whole app window so a click anywhere outside the box closes it
        parent = self.parentWidget()
        if parent is not None:
            self.setGeometry(QRect(parent.mapToGlobal(QPoint(0, 0)), parent.size()))
        super().showEvent(event)

    def paintEvent(self, event):
        QPainter(self).fillRect(self.rect(), QColor(0, 0, 0, 175))   # dim the app behind

    def mousePressEvent(self, event):
        if not self.box.geometry().contains(event.position().toPoint()):
            self.reject()
            return
        super().mousePressEvent(event)