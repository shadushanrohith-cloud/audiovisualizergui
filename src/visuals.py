"""VOXY Visuals Page.

Displays, exports and deletes visuals belonging
to the currently logged-in user.
"""

import json
import os
import shutil

from PySide6.QtCore import Qt, QSize, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QWidget,
    QFrame,
    QHBoxLayout,
    QVBoxLayout,
    QLabel,
    QPushButton,
    QListWidget,
    QListWidgetItem,
    QFileDialog,
    QMessageBox
)

import dbv
import theme


class VisualsPage(QWidget):

    def __init__(self, user_email=None):

        super().__init__()

        # Current logged-in user
        self.user_email = (
            user_email.strip().lower()
            if isinstance(user_email, str) and user_email.strip()
            else None
        )

        dbv.init()

        self.setAttribute(
            Qt.WA_StyledBackground,
            True
        )

        # Apply current theme
        self.apply_theme()

        # ====================================================
        # ROOT LAYOUT
        # ====================================================

        root = QHBoxLayout(self)

        root.setContentsMargins(
            0, 20, 0, 30
        )

        root.setSpacing(24)

        # ====================================================
        # LEFT - GALLERY
        # ====================================================

        left = QVBoxLayout()

        left.setSpacing(12)

        title = QLabel("Visuals")
        title.setObjectName("title")

        hint = QLabel(
            "Everything you generate is saved here automatically."
        )

        hint.setObjectName("muted")

        left.addWidget(title)
        left.addWidget(hint)

        self.gallery = QListWidget()

        self.gallery.setViewMode(
            QListWidget.IconMode
        )

        self.gallery.setIconSize(
            QSize(220, 124)
        )

        self.gallery.setResizeMode(
            QListWidget.Adjust
        )

        self.gallery.setMovement(
            QListWidget.Static
        )

        self.gallery.setSpacing(10)
        self.gallery.setWordWrap(True)

        self.gallery.currentItemChanged.connect(
            self.on_select
        )

        left.addWidget(
            self.gallery,
            1
        )

        self.empty_label = QLabel(
            "No visuals yet. Upload a track and press Generate."
        )

        self.empty_label.setObjectName("muted")

        left.addWidget(self.empty_label)

        root.addLayout(left, 3)

        # ====================================================
        # RIGHT - DETAILS PANEL
        # ====================================================

        self.panel = QFrame()

        self.panel.setObjectName("panel")

        side = QVBoxLayout(self.panel)

        side.setContentsMargins(
            24, 22, 24, 22
        )

        side.setSpacing(8)

        # Preview

        self.preview = QLabel("Select a visual")

        self.preview.setObjectName("muted")

        self.preview.setAlignment(
            Qt.AlignCenter
        )

        self.preview.setMinimumHeight(190)

        side.addWidget(self.preview)

        # Visual name

        self.name_label = QLabel("")

        self.name_label.setObjectName(
            "visualName"
        )

        self.name_label.setWordWrap(True)

        # Information

        self.info_label = QLabel("")

        self.info_label.setObjectName("muted")

        self.info_label.setWordWrap(True)

        side.addWidget(self.name_label)
        side.addWidget(self.info_label)

        side.addStretch()

        # ====================================================
        # ACTION BUTTONS
        # ====================================================

        row = QHBoxLayout()

        self.play_btn = QPushButton("Play")

        self.export_btn = QPushButton("Export")
        self.export_btn.setObjectName("ghost")

        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setObjectName("ghost")

        for button in (
            self.play_btn,
            self.export_btn,
            self.delete_btn
        ):

            button.setCursor(
                Qt.PointingHandCursor
            )

            row.addWidget(button)

        self.play_btn.clicked.connect(
            self.play_video
        )

        self.export_btn.clicked.connect(
            self.export_visual
        )

        self.delete_btn.clicked.connect(
            self.delete_visual
        )

        side.addLayout(row)

        self.panel.setFixedWidth(360)

        root.addWidget(self.panel)

        # ====================================================
        # LOAD VISUALS
        # ====================================================

        self.reload()

    # ========================================================
    # APPLY THEME
    # ========================================================

    def apply_theme(self):

        colors = theme.get_theme()

        bg = colors["BG"]
        panel = colors["PANEL"]
        text = colors["TEXT"]
        muted = colors["MUTED"]
        accent = colors["ACCENT"]
        border = colors["BORDER"]

        normal_size = theme.fs(13)
        title_size = theme.fs(28)
        name_size = theme.fs(18)

        self.setStyleSheet(f"""

            QWidget {{
                background-color: {bg};
                color: {text};
                font-family: "Segoe UI";
                font-size: {normal_size}px;
            }}

            QLabel {{
                background: transparent;
            }}

            QLabel#title {{
                color: {text};
                font-size: {title_size}px;
                font-weight: bold;
            }}

            QLabel#muted {{
                color: {muted};
            }}

            QLabel#visualName {{
                color: {text};
                font-size: {name_size}px;
                font-weight: bold;
            }}

            QFrame#panel {{
                background-color: {panel};
                border-radius: 16px;
            }}

            QListWidget {{
                background-color: {panel};
                color: {text};
                border: 1px solid {border};
                border-radius: 16px;
                padding: 8px;
                outline: 0;
            }}

            QListWidget::item {{
                padding: 10px;
                border-radius: 10px;
            }}

            QListWidget::item:hover {{
                background: rgba(128, 128, 128, 0.12);
            }}

            QListWidget::item:selected {{
                background: rgba(128, 128, 128, 0.22);
                color: {text};
            }}

            QLineEdit, QComboBox, QTextEdit {{
                background-color: {panel};
                color: {text};
                border: 1px solid {border};
                border-radius: 10px;
                padding: 8px;
            }}

            QLineEdit:focus,
            QComboBox:focus,
            QTextEdit:focus {{
                border-color: {accent};
            }}

            QComboBox QAbstractItemView {{
                background-color: {panel};
                color: {text};
                selection-background-color: {accent};
            }}

            QPushButton {{
                background-color: {accent};
                color: {bg};
                border: none;
                border-radius: 18px;
                padding: 9px 22px;
                min-height: 18px;
                font-weight: bold;
            }}

            QPushButton:hover {{
                background-color: {text};
                color: {bg};
            }}

            QPushButton:disabled {{
                background-color: {border};
                color: {muted};
            }}

            QPushButton#ghost {{
                background: transparent;
                color: {text};
                border: 1px solid {border};
            }}

            QPushButton#ghost:hover {{
                background: rgba(128, 128, 128, 0.12);
            }}

            QPushButton#ghost:disabled {{
                color: {muted};
                border-color: {border};
            }}

        """)

    # ========================================================
    # UPDATE CURRENT USER
    # ========================================================

    def set_user(self, user_email):

        self.user_email = (
            user_email.strip().lower()
            if isinstance(user_email, str) and user_email.strip()
            else None
        )

        self.reload()

    # ========================================================
    # REFRESH WHEN PAGE OPENS
    # ========================================================

    def showEvent(self, event):

        self.apply_theme()

        self.reload()

        super().showEvent(event)

    # ========================================================
    # RELOAD GALLERY
    # ========================================================

    def reload(self):

        keep = self.current_id()

        self.gallery.clear()

        # No logged-in user: show no visuals.
        if not self.user_email:

            self.empty_label.setVisible(True)

            self.preview.setPixmap(QPixmap())
            self.preview.setText("Please log in to view your visuals.")

            self.name_label.setText("")
            self.info_label.setText("")

            self.play_btn.setEnabled(False)
            self.export_btn.setEnabled(False)
            self.delete_btn.setEnabled(False)

            self.play_btn.setVisible(False)

            return

        # Load only current user's visuals.
        rows = dbv.list_visuals(self.user_email)

        for row in rows:

            row = dict(row)

            item = QListWidgetItem(
                row["track_title"] or "Untitled"
            )

            item.setData(
                Qt.UserRole,
                row["id"]
            )

            item.setData(
                Qt.UserRole + 1,
                row
            )

            image_path = row.get("image_path")

            if (
                image_path
                and os.path.exists(image_path)
            ):

                item.setIcon(
                    QIcon(
                        QPixmap(
                            image_path
                        ).scaled(
                            440,
                            248,
                            Qt.KeepAspectRatio,
                            Qt.SmoothTransformation
                        )
                    )
                )

            self.gallery.addItem(item)

            if row["id"] == keep:

                self.gallery.setCurrentItem(item)

        self.empty_label.setVisible(
            not rows
        )

        self.on_select(
            self.gallery.currentItem(),
            None
        )

    # ========================================================
    # CURRENT VISUAL ID
    # ========================================================

    def current_id(self):

        item = self.gallery.currentItem()

        return (
            item.data(Qt.UserRole)
            if item else None
        )

    # ========================================================
    # CURRENT VISUAL DATA
    # ========================================================

    def current_row(self):

        item = self.gallery.currentItem()

        return (
            item.data(Qt.UserRole + 1)
            if item else None
        )

    # ========================================================
    # SELECT VISUAL
    # ========================================================

    def on_select(self, current, _previous):

        row = self.current_row()

        self.export_btn.setEnabled(
            row is not None
        )

        self.delete_btn.setEnabled(
            row is not None
        )

        self.play_btn.setEnabled(
            bool(row and row.get("video_path"))
        )

        self.play_btn.setVisible(
            bool(row and row.get("video_path"))
        )

        if row is None:

            self.preview.setPixmap(QPixmap())

            self.preview.setText(
                "Select a visual"
            )

            self.name_label.setText("")
            self.info_label.setText("")

            return

        image_path = row.get("image_path") or ""

        pix = (
            QPixmap(image_path)
            if image_path
            else QPixmap()
        )

        if pix.isNull():

            self.preview.setPixmap(QPixmap())

            self.preview.setText(
                "Video ready"
                if row.get("video_path")
                else "Preview missing"
            )

        else:

            self.preview.setPixmap(
                pix.scaledToWidth(
                    310,
                    Qt.SmoothTransformation
                )
            )

        self.name_label.setText(
            row.get("track_title") or "Untitled"
        )

        details = [
            f"Theme: {row.get('theme') or ''}",
            f"Mood: {row.get('mood') or ''}   Style: {row.get('style') or ''}"
        ]

        if row.get("notes"):

            details.append(
                f"Notes: {row['notes']}"
            )

        try:

            analysis = json.loads(
                row.get("analysis") or "{}"
            )

            if not isinstance(analysis, dict):
                analysis = {}

        except (ValueError, TypeError):

            analysis = {}

        for key, value in analysis.items():

            details.append(
                f"{key.replace('_', ' ').capitalize()}: {value}"
            )

        details.append(
            f"Created {row.get('created_at') or ''}"
        )

        self.info_label.setText(
            "\n".join(details)
        )

    # ========================================================
    # MEDIA PATH
    # ========================================================

    def media_path(self, row):

        if not row:
            return None

        video = row.get("video_path")

        if video and os.path.exists(video):
            return video

        image = row.get("image_path")

        return (
            image
            if image and os.path.exists(image)
            else None
        )

    # ========================================================
    # PLAY VIDEO
    # ========================================================

    def play_video(self):

        row = self.current_row()

        if row is None:
            return

        video = row.get("video_path")

        if video and os.path.exists(video):

            QDesktopServices.openUrl(
                QUrl.fromLocalFile(video)
            )

        else:

            QMessageBox.information(
                self,
                "Play",
                "The video file could not be found."
            )

    # ========================================================
    # EXPORT VISUAL
    # ========================================================

    def export_visual(self):

        row = self.current_row()

        path = self.media_path(row)

        if not path:
            return

        ext = os.path.splitext(path)[1]

        dest, _ = QFileDialog.getSaveFileName(
            self,
            "Export",
            os.path.basename(path),
            f"{ext.upper().lstrip('.')} file (*{ext})"
        )

        if dest:

            try:

                shutil.copy2(
                    path,
                    dest
                )

            except OSError as error:

                QMessageBox.warning(
                    self,
                    "Could not export",
                    str(error)
                )

    # ========================================================
    # DELETE VISUAL
    # ========================================================

    def delete_visual(self):

        row = self.current_row()

        if row is None or not self.user_email:
            return

        answer = QMessageBox.question(
            self,
            "Delete visual",
            "Delete this visual permanently?",
            QMessageBox.Yes | QMessageBox.No,
            QMessageBox.No
        )

        if answer == QMessageBox.Yes:

            deleted = dbv.delete_visual(
                row["id"],
                self.user_email
            )

            if deleted:

                self.reload()

            else:

                QMessageBox.warning(
                    self,
                    "Delete failed",
                    "You cannot delete this visual."
                )
