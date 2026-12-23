"""VOXY Settings - Right-side sliding panel."""

import copy
import json
import os
import sys
import tempfile

from PySide6.QtCore import (
    Qt, QEvent, QPoint, QPropertyAnimation, QEasingCurve, Signal
)
from PySide6.QtGui import QKeySequence, QShortcut
from PySide6.QtWidgets import (
    QApplication, QWidget, QVBoxLayout, QHBoxLayout, QLabel, QPushButton,
    QFrame, QComboBox, QCheckBox, QScrollArea, QMessageBox
)


# ---------------- STORAGE (cached in memory) ----------------

def _settings_path():
    if sys.platform == "darwin":
        base = os.path.expanduser("~/Library/Application Support")
    elif os.name == "nt":
        base = os.environ.get("APPDATA", os.path.expanduser("~"))
    else:
        base = os.environ.get("XDG_CONFIG_HOME", os.path.expanduser("~/.config"))

    folder = os.path.join(base, "VOXY")
    os.makedirs(folder, exist_ok=True)
    return os.path.join(folder, "settings.json")


DEFAULTS = {
    "general": {"ui_scale": 1.0, "start_fullscreen": True},
    "appearance": {
        "theme": "Dark",
        "font_size": "Medium",
        "show_background": True,
        "reduce_animations": False
    },
    "audio": {"output_device": "Default", "sample_rate": "44100 Hz"},
    "storage": {"storage_location": os.path.expanduser("~/VOXY")}
}

SCALES = {"90%": 0.9, "100%": 1.0, "110%": 1.1, "125%": 1.25, "150%": 1.5}

_cache = None


def _load():
    global _cache
    if _cache is None:
        try:
            with open(_settings_path(), "r", encoding="utf-8") as file:
                data = json.load(file)
        except (OSError, ValueError, TypeError):
            data = {}
        _cache = data if isinstance(data, dict) else {}
    return _cache


def _save(data):
    global _cache
    path = _settings_path()
    temp_path = None
    try:
        with tempfile.NamedTemporaryFile(
            mode="w", encoding="utf-8", dir=os.path.dirname(path),
            delete=False, suffix=".tmp"
        ) as file:
            temp_path = file.name
            json.dump(data, file, indent=4)
        os.replace(temp_path, path)
        _cache = copy.deepcopy(data)
    except OSError:
        if temp_path and os.path.exists(temp_path):
            try:
                os.remove(temp_path)
            except OSError:
                pass
        raise


def get(key, default=None):
    current = _load()
    for part in key.split("."):
        if not isinstance(current, dict) or part not in current:
            return default
        current = current[part]
    return current


def _put(data, key, value):
    *parents, last = key.split(".")
    for part in parents:
        if not isinstance(data.get(part), dict):
            data[part] = {}
        data = data[part]
    data[last] = value


def set(key, value):
    data = copy.deepcopy(_load())
    _put(data, key, value)
    _save(data)


def get_scale():
    try:
        scale = float(get("general.ui_scale", 1.0))
    except (ValueError, TypeError):
        return 1.0
    return scale if scale in SCALES.values() else 1.0


# ---------------- SETTINGS PANEL ----------------

PANEL_WIDTH = 380


class SettingsPanel(QWidget):

    settings_saved = Signal()  # used by main.py

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("settingsOverlay")
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.is_open = False
        self.closing = False
        self.combos = []
        self.checkboxes = []

        self.dim = QWidget(self)
        self.dim.setObjectName("settingsDim")
        self.dim.setAttribute(Qt.WA_StyledBackground, True)
        self.dim.setStyleSheet("background-color: rgba(0, 0, 0, 165);")

        self.panel = QFrame(self)
        self.panel.setObjectName("settingsPanel")
        layout = QVBoxLayout(self.panel)
        layout.setContentsMargins(24, 22, 24, 22)
        layout.setSpacing(12)

        header = QHBoxLayout()
        self.title = QLabel("Settings")
        self.title.setObjectName("title")
        header.addWidget(self.title)
        header.addStretch()
        self.close_btn = QPushButton("✕")
        self.close_btn.setFixedSize(34, 34)
        self.close_btn.clicked.connect(self.close_panel)
        header.addWidget(self.close_btn)
        layout.addLayout(header)

        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.content = QWidget()
        self.content_layout = QVBoxLayout(self.content)
        self.content_layout.setContentsMargins(0, 8, 4, 12)
        self.content_layout.setSpacing(10)
        self._create_sections()
        self.scroll.setWidget(self.content)
        layout.addWidget(self.scroll, 1)

        footer = QHBoxLayout()
        self.reset_btn = QPushButton("Reset")
        self.reset_btn.clicked.connect(self.reset_settings)
        footer.addWidget(self.reset_btn)
        footer.addStretch()
        self.save_btn = QPushButton("Save Changes")
        self.save_btn.setObjectName("save")
        self.save_btn.clicked.connect(self.save_settings)
        footer.addWidget(self.save_btn)
        layout.addLayout(footer)

        self.apply_theme()

        self.anim = QPropertyAnimation(self.panel, b"pos", self)
        self.anim.setDuration(280)
        self.anim.setEasingCurve(QEasingCurve.OutCubic)
        self.anim.finished.connect(self._finished)

        self.shortcut = QShortcut(QKeySequence(Qt.Key_Escape), self)
        self.shortcut.setContext(Qt.WidgetWithChildrenShortcut)
        self.shortcut.activated.connect(self.close_panel)

        # The event filter is installed only while the panel is open
        self.app = QApplication.instance()

        self.hide()
        self.load_values()

    def get_panel_width(self):
        import theme
        return theme.scale(PANEL_WIDTH)

    def apply_theme(self):
        import theme
        bg, panel, text = "#000000", "#141414", "#efefef"
        muted, accent, border = "#9a9a9a", "#d3d3d3", "#333333"
        f13 = theme.fs(13)

        self.panel.setStyleSheet(f"""
            #settingsPanel {{ background: {panel}; border-left: 1px solid {border}; }}
            QLabel {{ color: {text}; background: transparent;
                font-family: 'Segoe UI'; font-size: {f13}px; }}
            QLabel#title {{ font-size: {theme.fs(24)}px; font-weight: 600; }}
            QLabel#section {{ font-size: {theme.fs(15)}px; font-weight: 600;
                padding-top: 12px; }}
            QLabel#description {{ color: {muted}; font-size: {theme.fs(11)}px; }}
            QComboBox {{ background: {bg}; color: {text}; padding: 8px;
                border: 1px solid {border}; border-radius: 8px; font-size: {f13}px; }}
            QComboBox:hover {{ border-color: {accent}; }}
            QComboBox QAbstractItemView {{ background: {panel}; color: {text};
                selection-background-color: #333333; selection-color: {text}; }}
            QCheckBox {{ color: {text}; spacing: 10px; font-size: {f13}px; }}
            QCheckBox::indicator {{ width: 17px; height: 17px; }}
            QCheckBox::indicator:unchecked {{ border: 1px solid #666666;
                border-radius: 4px; background: {bg}; }}
            QCheckBox::indicator:checked {{ border: 1px solid {accent};
                border-radius: 4px; background: {accent}; }}
            QPushButton {{ background: {panel}; color: {text}; padding: 9px;
                font-family: 'Segoe UI'; font-size: {f13}px;
                border: 1px solid {border}; border-radius: 8px; }}
            QPushButton:hover {{ background: #1b1b1b; border-color: {accent}; }}
            QPushButton#save {{ background: {accent}; color: #111111;
                border: none; font-weight: 600; }}
            QPushButton#save:hover {{ background: #ffffff; }}
            QScrollArea {{ border: none; background: transparent; }}
            QScrollBar:vertical {{ background: {panel}; width: 5px; margin: 0; }}
            QScrollBar::handle:vertical {{ background: #555555;
                border-radius: 2px; min-height: 25px; }}
            QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
        """)
        self.storage_label.setStyleSheet(
            f"color: {muted}; background: {bg}; padding: 10px; "
            f"border-radius: 8px; font-size: {theme.fs(12)}px;"
        )

    def _label(self, text, name=None):
        label = QLabel(text)
        if name:
            label.setObjectName(name)
        label.setWordWrap(True)
        self.content_layout.addWidget(label)
        return label

    def add_section(self, title):
        self._label(title, "section")

    def add_description(self, text):
        self._label(text, "description")

    def add_combo(self, label_text, options, key):
        self._label(label_text)
        combo = QComboBox()
        combo.addItems(options)
        combo.setProperty("setting_key", key)
        self.content_layout.addWidget(combo)
        self.combos.append(combo)
        return combo

    def add_checkbox(self, text, key):
        box = QCheckBox(text)
        box.setProperty("setting_key", key)
        self.content_layout.addWidget(box)
        self.checkboxes.append(box)
        return box

    def _create_sections(self):
        self.add_section("General")
        self.add_description("Customize the overall application behavior.")
        self.scale_combo = self.add_combo("UI Scale", list(SCALES), "general.ui_scale")
        self.fullscreen_check = self.add_checkbox(
            "Start in fullscreen", "general.start_fullscreen")

        self.add_section("Appearance")
        self.add_description("Customize how VOXY looks.")
        self.theme_combo = self.add_combo("Theme", ["Dark", "Light"], "appearance.theme")
        self.font_combo = self.add_combo(
            "Font Size", ["Small", "Medium", "Large"], "appearance.font_size")
        self.background_check = self.add_checkbox(
            "Show background photo", "appearance.show_background")
        self.animation_check = self.add_checkbox(
            "Reduce animations", "appearance.reduce_animations")

        self.add_section("Audio")
        self.add_description("Audio settings. More options can be added later.")
        self.audio_combo = self.add_combo(
            "Output Device", ["Default"], "audio.output_device")
        self.sample_combo = self.add_combo(
            "Sample Rate", ["44100 Hz", "48000 Hz", "96000 Hz"], "audio.sample_rate")

        self.add_section("Storage & Data")
        self.add_description("VOXY storage location.")
        self.storage_label = self._label("")

        self.add_section("Account")
        self.add_description("Manage your VOXY account and subscription.")
        self.account_label = self._label("Account information is available after login.")

        self.add_section("About VOXY")
        self.add_description("VOXY — Every Beat Has a Visual.")
        self.version_label = self._label("Version 1.0.0")
        self.content_layout.addStretch()

    def load_values(self):
        names = {value: name for name, value in SCALES.items()}
        self.scale_combo.setCurrentText(names[get_scale()])
        for combo in self.combos[1:]:
            section, name = combo.property("setting_key").split(".")
            combo.setCurrentText(get(f"{section}.{name}", DEFAULTS[section][name]))
        for box in self.checkboxes:
            section, name = box.property("setting_key").split(".")
            box.setChecked(get(f"{section}.{name}", DEFAULTS[section][name]))
        self.storage_label.setText(get(
            "storage.storage_location", DEFAULTS["storage"]["storage_location"]))

    def save_settings(self):
        data = copy.deepcopy(_load())
        _put(data, "general.ui_scale", SCALES.get(self.scale_combo.currentText(), 1.0))
        for combo in self.combos[1:]:
            _put(data, combo.property("setting_key"), combo.currentText())
        for box in self.checkboxes:
            _put(data, box.property("setting_key"), box.isChecked())
        try:
            _save(data)  # one write instead of eight
        except OSError as error:
            QMessageBox.warning(self, "Settings", f"Could not save settings:\n{error}")
            return
        self.apply_theme()
        self.settings_saved.emit()
        QMessageBox.information(self, "Settings", "Settings saved successfully.")
        self.close_panel()

    def reset_settings(self):
        answer = QMessageBox.question(
            self, "Reset Settings", "Reset all settings to default values?",
            QMessageBox.Yes | QMessageBox.No)
        if answer != QMessageBox.Yes:
            return
        try:
            _save(DEFAULTS)
        except OSError as error:
            QMessageBox.warning(self, "Settings", f"Could not reset settings:\n{error}")
            return
        self.load_values()
        self.apply_theme()
        self.settings_saved.emit()
        QMessageBox.information(
            self, "Settings", "Settings have been reset to default values.")

    def show_panel(self):
        self.anim.stop()
        self.closing = False
        self._fit()
        self.is_open = True
        if self.app:
            self.app.installEventFilter(self)
        self.panel.move(self.width(), 0)
        self.show()
        self.dim.show()
        self.panel.show()
        self.raise_()
        self.dim.lower()
        self.panel.raise_()
        self._slide(self.width(), self.width() - self.get_panel_width())

    def close_panel(self):
        if not self.is_open or self.closing:
            return
        self.closing = True
        self._slide(self.panel.x(), self.width())

    def _slide(self, start, end):
        self.anim.stop()
        self.anim.setStartValue(QPoint(start, 0))
        self.anim.setEndValue(QPoint(end, 0))
        self.anim.start()

    def _finished(self):
        if not self.closing:
            return
        self.is_open = False
        self.closing = False
        self.cleanup()
        self.panel.hide()
        self.dim.hide()
        self.panel.move(self.width(), 0)
        self.hide()

    def _fit(self):
        parent = self.parentWidget()
        if not parent:
            return
        self.setGeometry(parent.rect())
        self.dim.setGeometry(self.rect())
        self.panel.resize(self.get_panel_width(), self.height())

    def resize_panel(self):
        if not self.parentWidget():
            return
        self.anim.stop()
        self._fit()
        open_now = self.is_open and not self.closing
        x = self.width() - self.get_panel_width() if open_now else self.width()
        self.panel.move(x, 0)

    def eventFilter(self, obj, event):
        parent = self.parentWidget()

        if obj is parent and event.type() == QEvent.Resize:
            self.resize_panel()

        # Click outside the panel closes it
        if (
            event.type() == QEvent.MouseButtonPress
            and self.isVisible() and self.is_open and not self.closing
            and isinstance(obj, QWidget)
            and parent and obj.window() == parent.window()
        ):
            top_left = self.panel.mapToGlobal(QPoint(0, 0))
            area = self.panel.rect().translated(top_left)
            if not area.contains(event.globalPosition().toPoint()):
                self.close_panel()

        return super().eventFilter(obj, event)

    def cleanup(self):
        if self.app:
            self.app.removeEventFilter(self)