"""VOXY plans: 3 free uploads per user, then Pro (demo, no payment)."""
import json
import os

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QDialog, QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout

FREE_LIMIT = 3
DATA_FILE = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "plans_data.json")


def _load():
    try:
        with open(DATA_FILE, encoding="utf-8") as f:
            return json.load(f)
    except (OSError, ValueError):
        return {}


def _update(user, **changes):
    data = _load()
    data.setdefault(user, {}).update(changes)
    with open(DATA_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f)


def remaining(user):
    info = _load().get(user, {})
    if info.get("pro"):
        return float("inf")
    return max(0, FREE_LIMIT - info.get("used", 0))


def add_upload(user):
    _update(user, used=_load().get(user, {}).get("used", 0) + 1)


def activate_pro(user):
    _update(user, pro=True)


class PlansDialog(QDialog):
    """self.choice is 'free', 'pro' or None after exec()."""

    def __init__(self, parent, limit_reached=False):
        super().__init__(parent)
        self.choice = None
        self.setWindowTitle("VOXY Plans")
        self.setStyleSheet("""
            QDialog { background: #000000; }
            QLabel { color: #cccccc; font-size: 14px; background: transparent; font-family: 'Segoe UI'; }
            QLabel#title { color: #ffffff; font-size: 26px; font-weight: 600; }
            QLabel#heading { color: #ffffff; font-size: 20px; font-weight: 600; }
            QLabel#hint { color: #9a9a9a; font-size: 12px; }
            QFrame#card { background: #141414; border: 1px solid rgba(255,255,255,0.08); border-radius: 16px; }
            QFrame#card:hover { background: #1b1b1b; border-color: #d3d3d3; }
            QPushButton {
                background: #141414; color: #ffffff; padding: 10px 24px;
                font-family: 'Segoe UI';
                border: 1px solid rgba(255,255,255,0.08); border-radius: 8px;
            }
            QPushButton:hover, QPushButton:focus { background: #1b1b1b; border-color: #d3d3d3; }
            QPushButton:disabled { background: #2a2a2a; color: #777777; border-color: #2a2a2a; }
            QPushButton#main { background: #d3d3d3; color: #111111; border: none; font-weight: 600; }
            QPushButton#main:hover, QPushButton#main:focus { background: #ffffff; }
        """)
        page = QVBoxLayout(self)
        page.setContentsMargins(40, 32, 40, 32)
        page.setSpacing(24)
        title = QLabel("You've used your 3 free uploads" if limit_reached else "Choose your VOXY plan")
        title.setObjectName("title")
        title.setAlignment(Qt.AlignCenter)
        page.addWidget(title)
        row = QHBoxLayout()
        row.setSpacing(20)
        row.addStretch()
        if not limit_reached:
            row.addWidget(self._card("VOXY Free", "Upload up to 3 tracks free.", "Start free", "free", False))
        row.addWidget(self._card("VOXY Pro", "Unlimited track uploads.\nDemo only: no payment is taken.",
                                 "Activate Pro demo", "pro", True))
        row.addStretch()
        page.addLayout(row)

    def _card(self, name, text, button_text, choice, main):
        card = QFrame()
        card.setObjectName("card")
        card.setFixedSize(300, 230)
        col = QVBoxLayout(card)
        col.setContentsMargins(26, 24, 26, 24)
        heading = QLabel(name)
        heading.setObjectName("heading")
        button = QPushButton(button_text)
        if main:
            button.setObjectName("main")
        button.clicked.connect(lambda: self._pick(choice))
        col.addWidget(heading)
        body, _, note = text.partition("\n")
        col.addWidget(QLabel(body))
        if note:
            hint = QLabel(note)
            hint.setObjectName("hint")
            col.addWidget(hint)
        col.addStretch()
        col.addWidget(button)
        return card

    def _pick(self, choice):
        self.choice = choice
        self.accept()