"""VOXY background: the image is scaled only when its size changes."""

import os

import settings
import theme

from PySide6.QtCore import Qt, QRect
from PySide6.QtGui import QPixmap, QPainter, QColor, QLinearGradient
from PySide6.QtWidgets import QWidget


def _pixmap(path):
    if path and os.path.exists(path):
        pm = QPixmap(path)
        if not pm.isNull():
            return pm
    print("Could not load background image:", path)
    return None


class BackgroundWidget(QWidget):

    def __init__(self, image_path, light_image_path=None,
                 image_ratio=0.45, image_top=90, parent=None):
        super().__init__(parent)
        self._dark = _pixmap(image_path)
        self._light = _pixmap(light_image_path)
        self._image_ratio = image_ratio
        self._image_top = image_top
        self._scaled = None
        self._scaled_key = None
        self.show_image = True
        self.apply_theme()

    def apply_theme(self):
        self.bg_color = QColor(theme.get_theme()["BG"])
        light = settings.get("appearance.theme", "Dark") == "Light"
        self._pixmap = self._light if light and self._light else self._dark
        self.fade = QColor(245, 245, 245) if light else QColor(0, 0, 0)
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        try:
            painter.fillRect(self.rect(), self.bg_color)
            if self._pixmap is None or not self.show_image:
                return

            x = int(self.width() * self._image_ratio)
            top = self._image_top
            w, h = self.width() - x, self.height() - top
            if w <= 0 or h <= 0:
                return

            key = (self._pixmap.cacheKey(), w, h)
            if key != self._scaled_key:
                self._scaled = self._pixmap.scaled(
                    w, h, Qt.KeepAspectRatioByExpanding, Qt.SmoothTransformation)
                self._scaled_key = key

            src_x = max(0, (self._scaled.width() - w) // 2)
            src_y = max(0, (self._scaled.height() - h) // 2)
            painter.drawPixmap(x, top, self._scaled, src_x, src_y, w, h)

            clear = QColor(self.fade)
            clear.setAlpha(0)

            # Left edge fade, then top edge fade
            side = min(180, w // 3)
            head = min(60, h // 4)
            for end_x, end_y, area in (
                (x + side, 0, QRect(x, top, side, h)),
                (0, top + head, QRect(x, top, w, head)),
            ):
                start_x, start_y = (x, 0) if end_x else (0, top)
                gradient = QLinearGradient(start_x, start_y, end_x, end_y)
                gradient.setColorAt(0.0, self.fade)
                gradient.setColorAt(1.0, clear)
                painter.fillRect(area, gradient)
        finally:
            painter.end()