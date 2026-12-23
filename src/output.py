from PySide6.QtCore import Qt
from PySide6.QtWidgets import QWidget

import theme


class OutputPage(QWidget):

    def __init__(self):
        super().__init__()

        self.setAttribute(Qt.WA_StyledBackground, True)

        self.apply_theme()

    def apply_theme(self):
        colors = theme.get_theme()

        bg = colors["BG"]

        self.setStyleSheet(f"""
            QWidget {{
                background-color: {bg};
            }}
        """)
