from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QWidget

import theme


class OutputPage(QWidget):

    def apply_theme(self):
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.fillRect(self.rect(), QColor(theme.get_theme()["BG"]))
        painter.end()