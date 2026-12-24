import re

from PySide6.QtCore import QObject, QEvent, QSize
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QWidget


class RuntimeScaler(QObject):

    ALLOWED_SCALES = (0.9, 1.0, 1.1, 1.25, 1.5)

    # Widgets controlled by their own panel geometry logic.
    EXCLUDED_OBJECTS = {
        "settingsOverlay", "settingsDim", "settingsPanel",
        "loginOverlay", "loginDim", "loginSlidingPanel",
    }

    def __init__(self, root_widget):
        super().__init__()
        self.root = root_widget
        self.current_scale = 1.0
        self.widget_data = {}
        self.layout_data = {}
        self._applying = False

        self._capture_tree(self.root)

        app = QApplication.instance()
        if app:
            app.installEventFilter(self)

    def _is_excluded(self, widget):
        current = widget
        while current is not None:
            if current.objectName() in self.EXCLUDED_OBJECTS:
                return True
            if current is self.root:
                break
            current = current.parentWidget()
        return False

    # ---------------- CAPTURE ORIGINAL VALUES ----------------

    def _capture_tree(self, widget):
        if widget is None:
            return
        for item in [widget] + widget.findChildren(QWidget):
            if item not in self.widget_data and not self._is_excluded(item):
                self._capture_widget(item)
                self._capture_layout(item.layout())

    def _capture_widget(self, widget):
        if widget in self.widget_data or self._is_excluded(widget):
            return

        font = QFont(widget.font())
        font_size = font_type = None
        if font.pixelSize() > 0:
            font_size, font_type = font.pixelSize(), "pixel"
        elif font.pointSizeF() > 0:
            font_size, font_type = font.pointSizeF(), "point"

        minimum = widget.minimumSize()
        maximum = widget.maximumSize()
        geometry = widget.geometry()
        margins = widget.contentsMargins()

        icon_size = None
        if hasattr(widget, "iconSize"):
            size = widget.iconSize()
            icon_size = (size.width(), size.height())

        self.widget_data[widget] = {
            "font": font,
            "font_size": font_size,
            "font_type": font_type,
            "minimum": (minimum.width(), minimum.height()),
            "maximum": (maximum.width(), maximum.height()),
            "geometry": (geometry.x(), geometry.y(),
                         geometry.width(), geometry.height()),
            "margins": (margins.left(), margins.top(),
                        margins.right(), margins.bottom()),
            "stylesheet": widget.styleSheet(),
            "icon_size": icon_size,
            "has_layout": widget.layout() is not None,
        }

    def _capture_layout(self, layout):
        if layout is None or layout in self.layout_data:
            return

        m = layout.contentsMargins()
        self.layout_data[layout] = {
            "margins": (m.left(), m.top(), m.right(), m.bottom()),
            "spacing": layout.spacing()
        }

        for index in range(layout.count()):
            item = layout.itemAt(index)
            if item is not None and item.layout():
                self._capture_layout(item.layout())

    # ---------------- APPLY ----------------

    @staticmethod
    def _scaled(value, factor):
        return round(value * factor)

    def _scale_stylesheet(self, stylesheet, factor):
        if not stylesheet or factor == 1.0:
            return stylesheet

        def replace_px(match):
            return f"{self._scaled(float(match.group(1)), factor)}px"

        return re.sub(r"(-?\d+(?:\.\d+)?)px", replace_px, stylesheet)

    def _apply_widget(self, widget, factor):
        if self._is_excluded(widget):
            return

        data = self.widget_data.get(widget)
        if data is None:
            return

        if data["font_size"] is not None:
            font = QFont(data["font"])
            if data["font_type"] == "pixel":
                font.setPixelSize(max(1, self._scaled(data["font_size"], factor)))
            else:
                font.setPointSizeF(max(1.0, data["font_size"] * factor))
            if widget.font() != font:
                widget.setFont(font)

        min_w, min_h = data["minimum"]
        widget.setMinimumSize(
            self._scaled(min_w, factor), self._scaled(min_h, factor))

        max_w, max_h = data["maximum"]
        widget.setMaximumSize(
            self._scaled(max_w, factor) if max_w < 16777215 else max_w,
            self._scaled(max_h, factor) if max_h < 16777215 else max_h)

        widget.setContentsMargins(
            *(self._scaled(v, factor) for v in data["margins"]))

        icon_size = data["icon_size"]
        if icon_size is not None:
            widget.setIconSize(QSize(
                max(1, self._scaled(icon_size[0], factor)),
                max(1, self._scaled(icon_size[1], factor))))

        # Widgets positioned by hand (no layout)
        parent = widget.parentWidget()
        if (parent is not None and not data["has_layout"]
                and parent.layout() is None):
            x, y, width, height = data["geometry"]
            widget.setGeometry(
                self._scaled(x, factor),
                self._scaled(y, factor),
                max(1, self._scaled(width, factor)),
                max(1, self._scaled(height, factor)))

        # setStyleSheet is slow, so call it only when the style changes
        style = self._scale_stylesheet(data["stylesheet"], factor)
        if widget.styleSheet() != style:
            widget.setStyleSheet(style)

    def _apply_layout(self, layout, factor):
        data = self.layout_data.get(layout)
        if data is None:
            return

        layout.setContentsMargins(
            *(self._scaled(v, factor) for v in data["margins"]))

        if data["spacing"] >= 0:
            layout.setSpacing(self._scaled(data["spacing"], factor))

    def restore_original(self):
        if self.root is not None:
            self.apply(1.0)

    def rebuild_baseline(self):
        self.widget_data.clear()
        self.layout_data.clear()
        self._capture_tree(self.root)

    def apply(self, scale):
        try:
            scale = float(scale)
        except (ValueError, TypeError):
            scale = 1.0

        if not any(abs(scale - a) < 0.0001 for a in self.ALLOWED_SCALES):
            scale = 1.0

        if self.root is None or self._applying:
            return

        self._applying = True
        try:
            self._capture_tree(self.root)
            self.current_scale = scale

            for widget in list(self.widget_data):
                try:
                    self._apply_widget(widget, scale)
                except RuntimeError:
                    continue

            for layout in list(self.layout_data):
                try:
                    self._apply_layout(layout, scale)
                except RuntimeError:
                    continue

            self.root.updateGeometry()
            self.root.update()
        finally:
            self._applying = False

    # ---------------- NEW WIDGETS ONLY ----------------

    def eventFilter(self, watched, event):
        if (
            self._applying
            or event.type() != QEvent.Type.Show
            or not isinstance(watched, QWidget)
            or watched in self.widget_data  # already scaled
        ):
            return False

        try:
            if not self.root.isAncestorOf(watched) or self._is_excluded(watched):
                return False

            self._applying = True
            old_layouts = set(self.layout_data)

            self._capture_widget(watched)
            self._capture_layout(watched.layout())
            self._apply_widget(watched, self.current_scale)

            for layout in set(self.layout_data) - old_layouts:
                self._apply_layout(layout, self.current_scale)
        except RuntimeError:
            pass
        finally:
            self._applying = False

        return False

    def stop(self):
        app = QApplication.instance()
        if app:
            app.removeEventFilter(self)
        self.widget_data.clear()
        self.layout_data.clear()