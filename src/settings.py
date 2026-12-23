"""VOXY Settings - Right-side sliding panel."""

import json
import os
import sys
import tempfile

from PySide6.QtCore import (
    Qt,
    QEvent,
    QPoint,
    QPropertyAnimation,
    QEasingCurve,
    Signal
)

from PySide6.QtGui import QKeySequence, QShortcut

from PySide6.QtWidgets import (
    QApplication,
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QFrame,
    QComboBox,
    QCheckBox,
    QScrollArea,
    QMessageBox
)


# ============================================================
# SETTINGS STORAGE
# ============================================================

def _settings_path():

    if sys.platform == "darwin":
        base = os.path.expanduser(
            "~/Library/Application Support"
        )

    elif os.name == "nt":
        base = os.environ.get(
            "APPDATA",
            os.path.expanduser("~")
        )

    else:
        base = os.environ.get(
            "XDG_CONFIG_HOME",
            os.path.expanduser("~/.config")
        )

    folder = os.path.join(base, "VOXY")
    os.makedirs(folder, exist_ok=True)

    return os.path.join(folder, "settings.json")


DEFAULTS = {
    "general": {
        "ui_scale": 1.0,
        "start_fullscreen": True
    },

    "appearance": {
        "theme": "Dark",
        "font_size": "Medium",
        "show_background": True,
        "reduce_animations": False
    },

    "audio": {
        "output_device": "Default",
        "sample_rate": "44100 Hz"
    },

    "storage": {
        "storage_location": os.path.expanduser("~/VOXY")
    }
}


def _load():

    try:

        with open(
            _settings_path(),
            "r",
            encoding="utf-8"
        ) as file:

            data = json.load(file)

        if not isinstance(data, dict):
            return {}

        return data

    except (
        OSError,
        json.JSONDecodeError,
        TypeError
    ):

        return {}


def _save(data):

    path = _settings_path()
    folder = os.path.dirname(path)
    temp_path = None

    try:

        with tempfile.NamedTemporaryFile(
            mode="w",
            encoding="utf-8",
            dir=folder,
            delete=False,
            suffix=".tmp"
        ) as file:

            json.dump(data, file, indent=4)
            temp_path = file.name

        os.replace(temp_path, path)

    except OSError:

        if temp_path and os.path.exists(temp_path):

            try:
                os.remove(temp_path)
            except OSError:
                pass

        raise


def get(key, default=None):

    data = _load()
    current = data

    for part in key.split("."):

        if not isinstance(current, dict):
            return default

        if part not in current:
            return default

        current = current[part]

    return current


def set(key, value):

    data = _load()
    parts = key.split(".")
    current = data

    for part in parts[:-1]:

        if part not in current:
            current[part] = {}

        if not isinstance(current[part], dict):
            current[part] = {}

        current = current[part]

    current[parts[-1]] = value

    _save(data)


def get_scale():

    scale = get("general.ui_scale", 1.0)

    allowed = [0.9, 1.0, 1.1, 1.25, 1.5]

    try:
        scale = float(scale)

    except (ValueError, TypeError):
        return 1.0

    return scale if scale in allowed else 1.0


# ============================================================
# SETTINGS PANEL
# ============================================================

PANEL_WIDTH = 380


class SettingsPanel(QWidget):

    # Signal used by main.py
    settings_saved = Signal()

    def __init__(self, parent=None):

        super().__init__(parent)

        self.setObjectName("settingsOverlay")

        self.is_open = False
        self.closing = False

        self.combos = []
        self.checkboxes = []

        self.setAttribute(
            Qt.WA_StyledBackground,
            True
        )

        # ----------------------------------------------------
        # DIM OVERLAY
        # ----------------------------------------------------

        self.dim = QWidget(self)

        self.dim.setObjectName("settingsDim")

        self.dim.setAttribute(
            Qt.WA_StyledBackground,
            True
        )

        self.dim.setStyleSheet("""
            background-color: rgba(0, 0, 0, 165);
        """)

        # ----------------------------------------------------
        # PANEL
        # ----------------------------------------------------

        self.panel = QFrame(self)

        self.panel.setObjectName("settingsPanel")

        panel_layout = QVBoxLayout(self.panel)

        panel_layout.setContentsMargins(
            24, 22, 24, 22
        )

        panel_layout.setSpacing(12)

        # ----------------------------------------------------
        # HEADER
        # ----------------------------------------------------

        header = QHBoxLayout()

        self.title = QLabel("Settings")
        self.title.setObjectName("title")

        header.addWidget(self.title)
        header.addStretch()

        self.close_btn = QPushButton("✕")

        self.close_btn.setFixedSize(34, 34)

        self.close_btn.clicked.connect(
            self.close_panel
        )

        header.addWidget(self.close_btn)

        panel_layout.addLayout(header)

        # ----------------------------------------------------
        # SCROLL AREA
        # ----------------------------------------------------

        self.scroll = QScrollArea()

        self.scroll.setWidgetResizable(True)

        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.content = QWidget()

        self.content_layout = QVBoxLayout(
            self.content
        )

        self.content_layout.setContentsMargins(
            0, 8, 4, 12
        )

        self.content_layout.setSpacing(10)

        self._create_sections()

        self.scroll.setWidget(self.content)

        panel_layout.addWidget(
            self.scroll,
            1
        )

        # ----------------------------------------------------
        # FOOTER
        # ----------------------------------------------------

        footer = QHBoxLayout()

        self.reset_btn = QPushButton("Reset")

        self.reset_btn.clicked.connect(
            self.reset_settings
        )

        footer.addWidget(self.reset_btn)

        footer.addStretch()

        self.save_btn = QPushButton("Save Changes")

        self.save_btn.setObjectName("save")

        self.save_btn.clicked.connect(
            self.save_settings
        )

        footer.addWidget(self.save_btn)

        panel_layout.addLayout(footer)

        # ----------------------------------------------------
        # THEME
        # ----------------------------------------------------

        self.apply_theme()

        # ----------------------------------------------------
        # ANIMATION
        # ----------------------------------------------------

        self.anim = QPropertyAnimation(
            self.panel,
            b"pos",
            self
        )

        self.anim.setDuration(280)

        self.anim.setEasingCurve(
            QEasingCurve.OutCubic
        )

        self.anim.finished.connect(
            self._finished
        )

        # ----------------------------------------------------
        # ESCAPE SHORTCUT
        # ----------------------------------------------------

        self.shortcut = QShortcut(
            QKeySequence(Qt.Key_Escape),
            self
        )

        self.shortcut.setContext(
            Qt.WidgetWithChildrenShortcut
        )

        self.shortcut.activated.connect(
            self.close_panel
        )

        # ----------------------------------------------------
        # APPLICATION EVENT FILTER
        # ----------------------------------------------------

        self.app = QApplication.instance()

        if self.app:

            self.app.installEventFilter(
                self
            )

        self.hide()

        self.load_values()

    # ========================================================
    # UI SCALE
    # ========================================================

    def get_panel_width(self):

        import theme

        return theme.scale(PANEL_WIDTH)

    # ========================================================
    # THEME
    # ========================================================

    def apply_theme(self):

        import theme

        bg = "#000000"
        panel = "#141414"
        text = "#efefef"
        muted = "#9a9a9a"
        accent = "#d3d3d3"
        border = "#333333"

        self.panel.setStyleSheet(f"""
            #settingsPanel {{
                background: {panel};
                border-left: 1px solid {border};
            }}

            QLabel {{
                color: {text};
                background: transparent;
                font-family: 'Segoe UI';
                font-size: {theme.fs(13)}px;
            }}

            QLabel#title {{
                color: {text};
                font-size: {theme.fs(24)}px;
                font-weight: 600;
            }}

            QLabel#section {{
                color: {text};
                font-size: {theme.fs(15)}px;
                font-weight: 600;
                padding-top: 12px;
            }}

            QLabel#description {{
                color: {muted};
                font-size: {theme.fs(11)}px;
            }}

            QComboBox {{
                background: {bg};
                color: {text};
                padding: 8px;
                border: 1px solid {border};
                border-radius: 8px;
                font-size: {theme.fs(13)}px;
            }}

            QComboBox:hover {{
                border-color: {accent};
            }}

            QComboBox QAbstractItemView {{
                background: {panel};
                color: {text};
                selection-background-color: #333333;
                selection-color: {text};
            }}

            QCheckBox {{
                color: {text};
                spacing: 10px;
                font-size: {theme.fs(13)}px;
            }}

            QCheckBox::indicator {{
                width: 17px;
                height: 17px;
            }}

            QCheckBox::indicator:unchecked {{
                border: 1px solid #666666;
                border-radius: 4px;
                background: {bg};
            }}

            QCheckBox::indicator:checked {{
                border: 1px solid {accent};
                border-radius: 4px;
                background: {accent};
            }}

            QPushButton {{
                background: {panel};
                color: {text};
                padding: 9px;
                font-family: 'Segoe UI';
                font-size: {theme.fs(13)}px;
                border: 1px solid {border};
                border-radius: 8px;
            }}

            QPushButton:hover {{
                background: #1b1b1b;
                border-color: {accent};
            }}

            QPushButton#save {{
                background: {accent};
                color: #111111;
                border: none;
                font-weight: 600;
            }}

            QPushButton#save:hover {{
                background: #ffffff;
            }}

            QScrollArea {{
                border: none;
                background: transparent;
            }}

            QScrollBar:vertical {{
                background: {panel};
                width: 5px;
                margin: 0;
            }}

            QScrollBar::handle:vertical {{
                background: #555555;
                border-radius: 2px;
                min-height: 25px;
            }}

            QScrollBar::add-line:vertical,
            QScrollBar::sub-line:vertical {{
                height: 0;
            }}
        """)

        self.storage_label.setStyleSheet(f"""
            color: {muted};
            background: {bg};
            padding: 10px;
            border-radius: 8px;
            font-size: {theme.fs(12)}px;
        """)

    # ========================================================
    # SECTION HELPERS
    # ========================================================

    def add_section(self, title):

        label = QLabel(title)

        label.setObjectName("section")

        self.content_layout.addWidget(label)

    def add_description(self, text):

        label = QLabel(text)

        label.setObjectName("description")

        label.setWordWrap(True)

        self.content_layout.addWidget(label)

    def add_combo(self, label_text, options, key):

        label = QLabel(label_text)

        self.content_layout.addWidget(label)

        combo = QComboBox()

        combo.addItems(options)

        combo.setProperty(
            "setting_key",
            key
        )

        self.content_layout.addWidget(combo)

        self.combos.append(combo)

        return combo

    def add_checkbox(self, text, key):

        checkbox = QCheckBox(text)

        checkbox.setProperty(
            "setting_key",
            key
        )

        self.content_layout.addWidget(checkbox)

        self.checkboxes.append(checkbox)

        return checkbox

    # ========================================================
    # CREATE SETTINGS SECTIONS
    # ========================================================

    def _create_sections(self):

        # GENERAL

        self.add_section("General")

        self.add_description(
            "Customize the overall application behavior."
        )

        self.scale_combo = self.add_combo(
            "UI Scale",
            ["90%", "100%", "110%", "125%", "150%"],
            "general.ui_scale"
        )

        self.fullscreen_check = self.add_checkbox(
            "Start in fullscreen",
            "general.start_fullscreen"
        )

        # APPEARANCE

        self.add_section("Appearance")

        self.add_description(
            "Customize how VOXY looks."
        )

        self.theme_combo = self.add_combo(
            "Theme",
            ["Dark", "Light"],
            "appearance.theme"
        )

        self.font_combo = self.add_combo(
            "Font Size",
            ["Small", "Medium", "Large"],
            "appearance.font_size"
        )

        self.background_check = self.add_checkbox(
            "Show background photo",
            "appearance.show_background"
        )

        self.animation_check = self.add_checkbox(
            "Reduce animations",
            "appearance.reduce_animations"
        )

        # AUDIO

        self.add_section("Audio")

        self.add_description(
            "Audio settings. More options can be added later."
        )

        self.audio_combo = self.add_combo(
            "Output Device",
            ["Default"],
            "audio.output_device"
        )

        self.sample_combo = self.add_combo(
            "Sample Rate",
            ["44100 Hz", "48000 Hz", "96000 Hz"],
            "audio.sample_rate"
        )

        # STORAGE

        self.add_section("Storage & Data")

        self.add_description(
            "VOXY storage location."
        )

        self.storage_label = QLabel()

        self.storage_label.setWordWrap(True)

        self.content_layout.addWidget(
            self.storage_label
        )

        # ACCOUNT

        self.add_section("Account")

        self.add_description(
            "Manage your VOXY account and subscription."
        )

        self.account_label = QLabel(
            "Account information is available after login."
        )

        self.account_label.setWordWrap(True)

        self.content_layout.addWidget(
            self.account_label
        )

        # ABOUT

        self.add_section("About VOXY")

        self.add_description(
            "VOXY — Every Beat Has a Visual."
        )

        self.version_label = QLabel(
            "Version 1.0.0"
        )

        self.content_layout.addWidget(
            self.version_label
        )

        self.content_layout.addStretch()

    # ========================================================
    # LOAD SETTINGS
    # ========================================================

    def load_values(self):

        scale = get(
            "general.ui_scale",
            1.0
        )

        scale_map = {
            0.9: "90%",
            1.0: "100%",
            1.1: "110%",
            1.25: "125%",
            1.5: "150%"
        }

        try:

            scale = float(scale)

        except (ValueError, TypeError):

            scale = 1.0

        self.scale_combo.setCurrentText(
            scale_map.get(scale, "100%")
        )

        self.theme_combo.setCurrentText(
            get("appearance.theme", "Dark")
        )

        self.font_combo.setCurrentText(
            get("appearance.font_size", "Medium")
        )

        self.fullscreen_check.setChecked(
            get("general.start_fullscreen", True)
        )

        self.background_check.setChecked(
            get("appearance.show_background", True)
        )

        self.animation_check.setChecked(
            get("appearance.reduce_animations", False)
        )

        self.audio_combo.setCurrentText(
            get("audio.output_device", "Default")
        )

        self.sample_combo.setCurrentText(
            get("audio.sample_rate", "44100 Hz")
        )

        storage_path = get(
            "storage.storage_location",
            os.path.expanduser("~/VOXY")
        )

        self.storage_label.setText(
            storage_path
        )

    # ========================================================
    # SAVE SETTINGS
    # ========================================================

    def save_settings(self):

        scale_values = {
            "90%": 0.9,
            "100%": 1.0,
            "110%": 1.1,
            "125%": 1.25,
            "150%": 1.5
        }

        values = {

            "general.ui_scale": scale_values.get(
                self.scale_combo.currentText(),
                1.0
            ),

            "general.start_fullscreen":
                self.fullscreen_check.isChecked(),

            "appearance.theme":
                self.theme_combo.currentText(),

            "appearance.font_size":
                self.font_combo.currentText(),

            "appearance.show_background":
                self.background_check.isChecked(),

            "appearance.reduce_animations":
                self.animation_check.isChecked(),

            "audio.output_device":
                self.audio_combo.currentText(),

            "audio.sample_rate":
                self.sample_combo.currentText()
        }

        try:

            for key, value in values.items():

                set(key, value)

        except OSError as error:

            QMessageBox.warning(
                self,
                "Settings",
                f"Could not save settings:\n{error}"
            )

            return

        self.apply_theme()

        # Notify main.py after successful save.
        self.settings_saved.emit()

        QMessageBox.information(
            self,
            "Settings",
            "Settings saved successfully."
        )

        self.close_panel()

    # ========================================================
    # RESET SETTINGS
    # ========================================================

    def reset_settings(self):

        answer = QMessageBox.question(
            self,
            "Reset Settings",
            "Reset all settings to default values?",
            QMessageBox.Yes | QMessageBox.No
        )

        if answer != QMessageBox.Yes:
            return

        try:

            _save(DEFAULTS)

        except OSError as error:

            QMessageBox.warning(
                self,
                "Settings",
                f"Could not reset settings:\n{error}"
            )

            return

        self.load_values()

        self.apply_theme()

        # Notify main.py after successful reset.
        self.settings_saved.emit()

        QMessageBox.information(
            self,
            "Settings",
            "Settings have been reset to default values."
        )

    # ========================================================
    # OPEN PANEL
    # ========================================================

    def show_panel(self):

        self.anim.stop()

        self.closing = False

        self._fit()

        self.is_open = True

        self.panel.move(
            self.width(),
            0
        )

        self.show()

        self.dim.show()
        self.panel.show()

        self.raise_()

        self.dim.lower()
        self.panel.raise_()

        panel_width = self.get_panel_width()

        self._slide(
            self.width(),
            self.width() - panel_width
        )

    # ========================================================
    # CLOSE PANEL
    # ========================================================

    def close_panel(self):

        if not self.is_open or self.closing:
            return

        self.closing = True

        self._slide(
            self.panel.x(),
            self.width()
        )

    # ========================================================
    # SLIDE ANIMATION
    # ========================================================

    def _slide(self, start, end):

        self.anim.stop()

        self.anim.setStartValue(
            QPoint(start, 0)
        )

        self.anim.setEndValue(
            QPoint(end, 0)
        )

        self.anim.start()

    # ========================================================
    # ANIMATION FINISHED
    # ========================================================

    def _finished(self):

        if self.closing:

            self.is_open = False

            self.panel.hide()
            self.dim.hide()

            self.panel.move(
                self.width(),
                0
            )

            self.hide()

            self.closing = False

    # ========================================================
    # FIT PANEL
    # ========================================================

    def _fit(self):

        parent = self.parentWidget()

        if not parent:
            return

        self.setGeometry(
            parent.rect()
        )

        self.dim.setGeometry(
            self.rect()
        )

        self.panel.resize(
            self.get_panel_width(),
            self.height()
        )

    # ========================================================
    # RESIZE PANEL
    # ========================================================

    def resize_panel(self):

        if not self.parentWidget():
            return

        self.anim.stop()

        self._fit()

        if self.is_open and not self.closing:

            self.panel.move(
                self.width() - self.get_panel_width(),
                0
            )

        else:

            self.panel.move(
                self.width(),
                0
            )

    # ========================================================
    # EVENT FILTER
    # ========================================================

    def eventFilter(self, obj, event):

        # PARENT WINDOW RESIZE

        if (
            obj is self.parentWidget()
            and event.type() == QEvent.Resize
        ):

            self.anim.stop()

            self._fit()

            if self.is_open and not self.closing:

                self.panel.move(
                    self.width() - self.get_panel_width(),
                    0
                )

            else:

                self.panel.move(
                    self.width(),
                    0
                )

            if self.isVisible():

                self.dim.lower()
                self.panel.raise_()

        # OUTSIDE CLICK

        if (
            self.isVisible()
            and self.is_open
            and not self.closing
            and event.type() == QEvent.MouseButtonPress
            and isinstance(obj, QWidget)
        ):

            parent = self.parentWidget()

            if (
                parent
                and obj.window() == parent.window()
            ):

                click_position = (
                    event.globalPosition().toPoint()
                )

                panel_position = (
                    self.panel.mapToGlobal(
                        QPoint(0, 0)
                    )
                )

                panel_rect = (
                    self.panel.rect().translated(
                        panel_position
                    )
                )

                if not panel_rect.contains(
                    click_position
                ):

                    self.close_panel()

        return super().eventFilter(
            obj,
            event
        )

    # ========================================================
    # CLEANUP
    # ========================================================

    def cleanup(self):

        if self.app:

            self.app.removeEventFilter(
                self
            )
