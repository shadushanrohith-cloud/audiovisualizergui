import json
import os
import shutil

from PySide6.QtCore import Qt, QSize, QUrl
from PySide6.QtGui import QDesktopServices, QIcon, QPixmap
from PySide6.QtWidgets import (
    QWidget, QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QFileDialog, QMessageBox
)

import dbv

STYLE = """
QWidget { background-color: #000000; color: #efefef; font-family: "Segoe UI"; font-size: 13px; }
QLabel { background: transparent; }
QLabel#title { font-size: 28px; font-weight: bold; }
QLabel#muted { color: #9a9a9a; }
QFrame#panel { background-color: #141414; border-radius: 16px; }
QListWidget {
    background-color: #141414; border: 1px solid rgba(255,255,255,0.08);
    border-radius: 16px; padding: 8px; outline: 0;
}
QListWidget::item { padding: 10px; border-radius: 10px; }
QListWidget::item:hover { background: rgba(255,255,255,0.08); }
QListWidget::item:selected { background: rgba(255,255,255,0.16); color: #ffffff; }
QLineEdit, QComboBox, QTextEdit {
    background-color: #1b1b1b; border: 1px solid rgba(255,255,255,0.12);
    border-radius: 10px; padding: 8px;
}
QLineEdit:focus, QComboBox:focus, QTextEdit:focus { border-color: #d3d3d3; }
QComboBox QAbstractItemView { background-color: #1b1b1b; selection-background-color: #333333; }
QPushButton {
    background-color: #d3d3d3; color: #111111; border: none;
    border-radius: 18px; padding: 9px 22px; min-height: 18px; font-weight: bold;
}
QPushButton:hover { background-color: #ffffff; }
QPushButton:disabled { background-color: #2a2a2a; color: #777777; }
QPushButton#ghost { background: transparent; color: #dddddd; border: 1px solid rgba(255,255,255,0.25); }
QPushButton#ghost:hover { background: rgba(255,255,255,0.10); }
QPushButton#ghost:disabled { color: #555555; border-color: rgba(255,255,255,0.08); }
"""



class VisualsPage(QWidget):

    def __init__(self):
        super().__init__()
        dbv.init()
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(STYLE)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 20, 0, 30)
        root.setSpacing(24)

        # ---------- left: gallery ----------
        left = QVBoxLayout()
        left.setSpacing(12)
        title = QLabel("Visuals")
        title.setObjectName("title")
        hint = QLabel("Everything you generate is saved here automatically.")
        hint.setObjectName("muted")
        left.addWidget(title)
        left.addWidget(hint)

        self.gallery = QListWidget()
        self.gallery.setViewMode(QListWidget.IconMode)
        self.gallery.setIconSize(QSize(220, 124))
        self.gallery.setResizeMode(QListWidget.Adjust)
        self.gallery.setMovement(QListWidget.Static)
        self.gallery.setSpacing(10)
        self.gallery.setWordWrap(True)
        self.gallery.currentItemChanged.connect(self.on_select)
        left.addWidget(self.gallery, 1)

        self.empty_label = QLabel("No visuals yet. Upload a track and press Generate.")
        self.empty_label.setObjectName("muted")
        left.addWidget(self.empty_label)
        root.addLayout(left, 3)

        # ---------- right: details ----------
        panel = QFrame()
        panel.setObjectName("panel")
        side = QVBoxLayout(panel)
        side.setContentsMargins(24, 22, 24, 22)
        side.setSpacing(8)

        self.preview = QLabel("Select a visual")
        self.preview.setObjectName("muted")
        self.preview.setAlignment(Qt.AlignCenter)
        self.preview.setMinimumHeight(190)
        side.addWidget(self.preview)

        self.name_label = QLabel("")
        self.name_label.setStyleSheet("font-size: 18px; font-weight: bold;")
        self.name_label.setWordWrap(True)
        self.info_label = QLabel("")
        self.info_label.setObjectName("muted")
        self.info_label.setWordWrap(True)
        side.addWidget(self.name_label)
        side.addWidget(self.info_label)
        side.addStretch()

        row = QHBoxLayout()
        self.play_btn = QPushButton("Play")
        self.export_btn = QPushButton("Export")
        self.export_btn.setObjectName("ghost")
        self.delete_btn = QPushButton("Delete")
        self.delete_btn.setObjectName("ghost")
        for b in (self.play_btn, self.export_btn, self.delete_btn):
            b.setCursor(Qt.PointingHandCursor)
            row.addWidget(b)
        self.play_btn.clicked.connect(self.play_video)
        self.export_btn.clicked.connect(self.export_visual)
        self.delete_btn.clicked.connect(self.delete_visual)
        side.addLayout(row)

        panel.setFixedWidth(360)
        root.addWidget(panel)

        self.reload()

    def showEvent(self, event):
        # Pick up anything generated on the Tracks tab
        self.reload()
        super().showEvent(event)

    def reload(self):
        keep = self.current_id()
        self.gallery.clear()
        rows = dbv.list_visuals()
        for row in rows:
            item = QListWidgetItem(row["track_title"] or "Untitled")
            item.setData(Qt.UserRole, row["id"])
            item.setData(Qt.UserRole + 1, dict(row))
            if row["image_path"] and os.path.exists(row["image_path"]):
                item.setIcon(QIcon(QPixmap(row["image_path"]).scaled(
                    440, 248, Qt.KeepAspectRatio, Qt.SmoothTransformation)))
            self.gallery.addItem(item)
            if row["id"] == keep:
                self.gallery.setCurrentItem(item)
        self.empty_label.setVisible(not rows)
        self.on_select(self.gallery.currentItem(), None)

    def current_id(self):
        item = self.gallery.currentItem()
        return item.data(Qt.UserRole) if item else None

    def current_row(self):
        item = self.gallery.currentItem()
        return item.data(Qt.UserRole + 1) if item else None

    def on_select(self, current, _previous):
        row = self.current_row()
        self.export_btn.setEnabled(row is not None)
        self.delete_btn.setEnabled(row is not None)
        self.play_btn.setVisible(bool(row and row.get("video_path")))
        if row is None:
            self.preview.setPixmap(QPixmap())
            self.preview.setText("Select a visual")
            self.name_label.setText("")
            self.info_label.setText("")
            return
        pix = QPixmap(row["image_path"]) if row["image_path"] else QPixmap()
        if pix.isNull():
            self.preview.setPixmap(QPixmap())
            self.preview.setText("Video ready" if row.get("video_path") else "Preview missing")
        else:
            self.preview.setPixmap(pix.scaledToWidth(310, Qt.SmoothTransformation))
        self.name_label.setText(row["track_title"] or "Untitled")
        details = [f"Theme: {row['theme']}", f"Mood: {row['mood']}   Style: {row['style']}"]
        if row["notes"]:
            details.append(f"Notes: {row['notes']}")
        try:
            analysis = json.loads(row.get("analysis") or "{}")
        except ValueError:
            analysis = {}
        for key, value in analysis.items():
            details.append(f"{key.replace('_', ' ').capitalize()}: {value}")
        details.append(f"Created {row['created_at']}")
        self.info_label.setText("\n".join(details))

    def media_path(self, row):
        video = row.get("video_path")
        return video if video and os.path.exists(video) else row["image_path"] or None

    def play_video(self):
        row = self.current_row()
        if row is None:
            return
        video = row.get("video_path")
        if video and os.path.exists(video):
            QDesktopServices.openUrl(QUrl.fromLocalFile(video))
        else:
            QMessageBox.information(self, "Play", "The video file could not be found.")

    def export_visual(self):
        row = self.current_row()
        path = self.media_path(row) if row else None
        if not path or not os.path.exists(path):
            return
        ext = os.path.splitext(path)[1]
        dest, _ = QFileDialog.getSaveFileName(
            self, "Export", os.path.basename(path), f"{ext.upper().lstrip('.')} file (*{ext})")
        if dest:
            try:
                shutil.copy2(path, dest)
            except OSError as e:
                QMessageBox.warning(self, "Could not export", str(e))

    def delete_visual(self):
        row = self.current_row()
        if row is None:
            return
        if QMessageBox.question(self, "Delete visual", "Delete this visual permanently?") == QMessageBox.Yes:
            dbv.delete_visual(row["id"])
            self.reload()