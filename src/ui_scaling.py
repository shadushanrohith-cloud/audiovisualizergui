import re

from PySide6.QtCore import QObject, QEvent, QSize
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QApplication, QWidget


class RuntimeScaler(QObject):

    ALLOWED_SCALES = (0.9, 1.0, 1.1, 1.25, 1.5)

    # Widgets controlled by their own panel geometry logic.
    EXCLUDED_OBJECTS = {
        "settingsOverlay",
        "settingsDim",
        "settingsPanel",
        "loginOverlay",
        "loginDim",
        "loginSlidingPanel",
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

    # ==================================================
    # CHECK EXCLUDED WIDGET
    # ==================================================

    def _is_excluded(self, widget):

        current = widget

        while current is not None:

            if current.objectName() in self.EXCLUDED_OBJECTS:
                return True

            if current is self.root:
                break

            current = current.parentWidget()

        return False

    # ==================================================
    # CAPTURE WIDGET TREE
    # ==================================================

    def _capture_tree(self, widget):

        if widget is None:
            return

        self._capture_widget(widget)

        layout = widget.layout()

        if layout:
            self._capture_layout(layout)

        for child in widget.findChildren(QWidget):

            if self._is_excluded(child):
                continue

            self._capture_widget(child)

            child_layout = child.layout()

            if child_layout:
                self._capture_layout(child_layout)

    # ==================================================
    # CAPTURE ORIGINAL WIDGET VALUES
    # ==================================================

    def _capture_widget(self, widget):

        if widget in self.widget_data:
            return

        if self._is_excluded(widget):
            return

        font = QFont(widget.font())

        font_size = None
        font_type = None

        if font.pixelSize() > 0:

            font_size = font.pixelSize()
            font_type = "pixel"

        elif font.pointSizeF() > 0:

            font_size = font.pointSizeF()
            font_type = "point"

        minimum = widget.minimumSize()
        maximum = widget.maximumSize()
        geometry = widget.geometry()
        margins = widget.contentsMargins()

        icon_size = None

        if hasattr(widget, "iconSize"):

            size = widget.iconSize()

            icon_size = (
                size.width(),
                size.height()
            )

        self.widget_data[widget] = {

            "font": font,
            "font_size": font_size,
            "font_type": font_type,

            "minimum": (
                minimum.width(),
                minimum.height()
            ),

            "maximum": (
                maximum.width(),
                maximum.height()
            ),

            "geometry": (
                geometry.x(),
                geometry.y(),
                geometry.width(),
                geometry.height()
            ),

            "margins": (
                margins.left(),
                margins.top(),
                margins.right(),
                margins.bottom()
            ),

            "stylesheet": widget.styleSheet(),

            "icon_size": icon_size,

            "has_layout": widget.layout() is not None,
        }

    # ==================================================
    # CAPTURE LAYOUT
    # ==================================================

    def _capture_layout(self, layout):

        if layout is None:
            return

        if layout in self.layout_data:
            return

        margins = layout.contentsMargins()

        self.layout_data[layout] = {

            "margins": (
                margins.left(),
                margins.top(),
                margins.right(),
                margins.bottom()
            ),

            "spacing": layout.spacing()
        }

        for index in range(layout.count()):

            item = layout.itemAt(index)

            if item is None:
                continue

            child_layout = item.layout()

            if child_layout:
                self._capture_layout(child_layout)

    # ==================================================
    # SCALE HELPER
    # ==================================================

    @staticmethod
    def _scaled(value, factor):

        return round(value * factor)

    # ==================================================
    # SCALE STYLESHEET
    # ==================================================

    def _scale_stylesheet(self, stylesheet, factor):

        if not stylesheet:
            return stylesheet

        def replace_px(match):

            number = float(match.group(1))

            return f"{self._scaled(number, factor)}px"

        return re.sub(
            r"(-?\d+(?:\.\d+)?)px",
            replace_px,
            stylesheet
        )

    # ==================================================
    # APPLY WIDGET SCALE
    # ==================================================

    def _apply_widget(self, widget, factor):

        if self._is_excluded(widget):
            return

        data = self.widget_data.get(widget)

        if data is None:
            return

        # FONT

        if data["font_size"] is not None:

            scaled_font = QFont(data["font"])

            if data["font_type"] == "pixel":

                scaled_font.setPixelSize(
                    max(
                        1,
                        self._scaled(
                            data["font_size"],
                            factor
                        )
                    )
                )

            else:

                scaled_font.setPointSizeF(
                    max(
                        1.0,
                        data["font_size"] * factor
                    )
                )

            widget.setFont(scaled_font)

        # MINIMUM SIZE

        min_w, min_h = data["minimum"]

        widget.setMinimumSize(
            self._scaled(min_w, factor),
            self._scaled(min_h, factor)
        )

        # MAXIMUM SIZE

        max_w, max_h = data["maximum"]

        widget.setMaximumSize(
            self._scaled(max_w, factor)
            if max_w < 16777215 else max_w,

            self._scaled(max_h, factor)
            if max_h < 16777215 else max_h
        )

        # CONTENT MARGINS

        left, top, right, bottom = data["margins"]

        widget.setContentsMargins(
            self._scaled(left, factor),
            self._scaled(top, factor),
            self._scaled(right, factor),
            self._scaled(bottom, factor)
        )

        # ICON SIZE

        icon_size = data["icon_size"]

        if icon_size is not None:

            widget.setIconSize(
                QSize(
                    max(1, self._scaled(icon_size[0], factor)),
                    max(1, self._scaled(icon_size[1], factor))
                )
            )

        # MANUAL GEOMETRY

        if (
            widget.parentWidget() is not None
            and not data["has_layout"]
            and widget.parentWidget().layout() is None
        ):

            x, y, width, height = data["geometry"]

            widget.setGeometry(
                self._scaled(x, factor),
                self._scaled(y, factor),
                max(1, self._scaled(width, factor)),
                max(1, self._scaled(height, factor))
            )

        # STYLESHEET

        widget.setStyleSheet(
            self._scale_stylesheet(
                data["stylesheet"],
                factor
            )
        )

    # ==================================================
    # APPLY LAYOUT SCALE
    # ==================================================

    def _apply_layout(self, layout, factor):

        data = self.layout_data.get(layout)

        if data is None:
            return

        left, top, right, bottom = data["margins"]

        layout.setContentsMargins(
            self._scaled(left, factor),
            self._scaled(top, factor),
            self._scaled(right, factor),
            self._scaled(bottom, factor)
        )

        spacing = data["spacing"]

        if spacing >= 0:

            layout.setSpacing(
                self._scaled(spacing, factor)
            )

    # ==================================================
    # RESTORE ORIGINAL
    # ==================================================

    def restore_original(self):

        if self.root is None:
            return

        self.apply(1.0)

    # ==================================================
    # REBUILD BASELINE
    # ==================================================

    def rebuild_baseline(self):

        self.widget_data.clear()
        self.layout_data.clear()

        self._capture_tree(self.root)

    # ==================================================
    # APPLY SCALE
    # ==================================================

    def apply(self, scale):

        try:
            scale = float(scale)

        except (ValueError, TypeError):
            scale = 1.0

        if not any(
            abs(scale - allowed) < 0.0001
            for allowed in self.ALLOWED_SCALES
        ):
            scale = 1.0

        if self.root is None:
            return

        if self._applying:
            return

        self._applying = True

        try:

            self._capture_tree(self.root)

            self.current_scale = scale

            for widget in list(self.widget_data.keys()):

                try:

                    self._apply_widget(
                        widget,
                        scale
                    )

                except RuntimeError:
                    continue

            for layout in list(self.layout_data.keys()):

                try:

                    self._apply_layout(
                        layout,
                        scale
                    )

                except RuntimeError:
                    continue

            self.root.updateGeometry()
            self.root.update()

        finally:

            self._applying = False

    # ==================================================
    # EVENT FILTER
    # ==================================================

    def eventFilter(self, watched, event):

        if self._applying:
            return False

        if event.type() == QEvent.Type.Show:

            if isinstance(watched, QWidget):

                try:

                    self._capture_tree(self.root)

                    self.apply(
                        self.current_scale
                    )

                except RuntimeError:
                    pass

        return False

    # ==================================================
    # CLEANUP
    # ==================================================

    def stop(self):

        app = QApplication.instance()

        if app:
            app.removeEventFilter(self)

        self.widget_data.clear()
        self.layout_data.clear()
