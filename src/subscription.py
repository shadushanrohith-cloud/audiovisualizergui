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
            QDialog { background: #080808; }
            QLabel { color: #f4f1e8; font-size: 14px; background: transparent; }
            QFrame#card { background: #161616; border: 1px solid #3a3322; border-radius: 18px; }
            QPushButton { background: #e6b943; color: #111111; border: none;
                          border-radius: 20px; padding: 12px 28px; font-weight: bold; }
            QPushButton:hover { background: #f5cd5f; }
        """)
        page = QVBoxLayout(self)
        page.setContentsMargins(40, 32, 40, 32)
        page.setSpacing(24)
        title = QLabel("You've used your 3 free uploads" if limit_reached else "Choose your VOXY plan")
        title.setStyleSheet("font-size: 26px; font-weight: bold;")
        title.setAlignment(Qt.AlignCenter)
        page.addWidget(title)
        row = QHBoxLayout()
        row.setSpacing(20)
        row.addStretch()
        if not limit_reached:
            row.addWidget(self._card("VOXY Free", "Upload up to 3 tracks free.", "Start free", "free"))
        row.addWidget(self._card("VOXY Pro", "Unlimited track uploads.\nDemo only: no payment is taken.",
                                 "Activate Pro demo", "pro"))
        row.addStretch()
        page.addLayout(row)

    def _card(self, name, text, button_text, choice):
        card = QFrame()
        card.setObjectName("card")
        card.setFixedSize(300, 230)
        col = QVBoxLayout(card)
        col.setContentsMargins(26, 24, 26, 24)
        heading = QLabel(name)
        heading.setStyleSheet("font-size: 22px; font-weight: bold; color: #e6b943;")
        button = QPushButton(button_text)
        button.clicked.connect(lambda: self._pick(choice))
        col.addWidget(heading)
        col.addWidget(QLabel(text))
        col.addStretch()
        col.addWidget(button)
        return card

    def _pick(self, choice):
        self.choice = choice
        self.accept()
