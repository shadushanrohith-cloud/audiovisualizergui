
import os
import shutil

from PySide6.QtCore import Qt, QThread, Signal
from PySide6.QtWidgets import (
    QWidget, QFrame, QHBoxLayout, QVBoxLayout, QLabel, QPushButton,
    QListWidget, QListWidgetItem, QFileDialog, QLineEdit, QComboBox,
    QTextEdit, QMessageBox
)

import dbt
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

MOODS = ["Energetic", "Calm", "Dark", "Joyful", "Dreamy"]
STYLES = ["Abstract", "Neon", "Minimal", "Cinematic"]

AUDIO_FILTER = "Audio files (*.mp3 *.wav *.flac *.m4a *.aac *.ogg);;All files (*)"


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


class PipelineWorker(QThread):
    """Runs pipeline.run_pipeline() off the main thread.

    Your pipeline.py (in the same folder as this file) must contain:

        def run_pipeline(audio_path, title, theme, mood, style, notes,
                         out_dir, progress):
            ...
            return {"video_path": "...", "thumbnail_path": "...", "analysis": {...}}

    Save outputs inside out_dir. progress(percent, text) updates the status
    line. thumbnail_path and analysis are optional; at least one of video_path
    or thumbnail_path is needed. Raise an exception to report an error.
    """

    progress = Signal(int, str)
    done = Signal(object)
    failed = Signal(str)

    def __init__(self, kwargs):
        super().__init__()
        self.kwargs = kwargs

    def run(self):
        try:
            try:
                import pipeline
            except ModuleNotFoundError as e:
                if e.name == "pipeline":
                    self.failed.emit(
                        "pipeline.py was not found next to main.py. "
                        "Add it to enable Generate.")
                    return
                raise

            result = pipeline.run_pipeline(
                **self.kwargs, progress=lambda p, m: self.progress.emit(p, m))
            self.done.emit(result)

        except Exception as e:
            self.failed.emit(str(e) or e.__class__.__name__)


class TracksPage(QWidget):

    def __init__(self):
        super().__init__()
        dbt.init()
        dbv.init()
        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(STYLE)

        root = QHBoxLayout(self)
        root.setContentsMargins(0, 20, 0, 30)
        root.setSpacing(24)

        # ---------- left: library ----------
        left = QVBoxLayout()
        left.setSpacing(12)

        title = QLabel("Tracks")
        title.setObjectName("title")

        hint = QLabel("Upload your music. Every track is saved automatically.")
        hint.setObjectName("muted")

        left.addWidget(title)
        left.addWidget(hint)

        buttons = QHBoxLayout()

        self.upload_btn = QPushButton("Upload Tracks")
        self.upload_btn.setCursor(Qt.PointingHandCursor)
        self.upload_btn.clicked.connect(self.upload_tracks)

        self.remove_btn = QPushButton("Remove")
        self.remove_btn.setObjectName("ghost")
        self.remove_btn.setCursor(Qt.PointingHandCursor)
        self.remove_btn.clicked.connect(self.remove_track)

        buttons.addWidget(self.upload_btn)
        buttons.addWidget(self.remove_btn)
        buttons.addStretch()

        left.addLayout(buttons)

        self.track_list = QListWidget()
        self.track_list.currentItemChanged.connect(self.on_select)
        left.addWidget(self.track_list, 1)

        root.addLayout(left, 3)

        # ---------- right: analyse ----------
        panel = QFrame()
        panel.setObjectName("panel")

        form = QVBoxLayout(panel)
        form.setContentsMargins(24, 22, 24, 22)
        form.setSpacing(8)

        head = QLabel("Analyse")
        head.setObjectName("title")
        head.setStyleSheet("font-size: 22px;")

        self.selected_label = QLabel("Select a track to begin")
        self.selected_label.setObjectName("muted")
        self.selected_label.setWordWrap(True)

        form.addWidget(head)
        form.addWidget(self.selected_label)
        form.addSpacing(8)

        form.addWidget(QLabel("Main theme"))

        self.theme_edit = QLineEdit()
        self.theme_edit.setPlaceholderText("e.g. a neon city at night")
        form.addWidget(self.theme_edit)

        form.addWidget(QLabel("Mood"))

        self.mood_box = QComboBox()
        self.mood_box.addItems(MOODS)
        form.addWidget(self.mood_box)

        form.addWidget(QLabel("Style"))

        self.style_box = QComboBox()
        self.style_box.addItems(STYLES)
        form.addWidget(self.style_box)

        form.addWidget(QLabel("Other details"))

        self.notes_edit = QTextEdit()
        self.notes_edit.setPlaceholderText(
            "Anything else about the video: colors, scenes, feeling...")
        self.notes_edit.setFixedHeight(90)
        form.addWidget(self.notes_edit)

        form.addSpacing(6)

        self.generate_btn = QPushButton("Generate")
        self.generate_btn.setCursor(Qt.PointingHandCursor)
        self.generate_btn.clicked.connect(self.generate)
        form.addWidget(self.generate_btn)

        self.status = QLabel("")
        self.status.setObjectName("muted")
        self.status.setWordWrap(True)
        form.addWidget(self.status)

        form.addStretch()

        panel.setFixedWidth(360)
        root.addWidget(panel)

        self.worker = None
        self.job = None

        self.reload()

    # ---------- library ----------

    def reload(self, select_id=None):
        self.track_list.clear()

        for row in dbt.list_tracks():
            item = QListWidgetItem(
                f"{row['title']}\n{human_size(row['size_bytes'] or 0)}  ·  {row['added_at']}"
            )

            item.setData(Qt.UserRole, row["id"])
            item.setData(Qt.UserRole + 1, row["title"])
            item.setData(Qt.UserRole + 2, row["file_path"])

            self.track_list.addItem(item)

            if row["id"] == select_id:
                self.track_list.setCurrentItem(item)

        self.on_select(self.track_list.currentItem(), None)

    def current_track(self):
        item = self.track_list.currentItem()

        if item is None:
            return None, None

        return item.data(Qt.UserRole), item.data(Qt.UserRole + 1)

    def on_select(self, current, _previous):
        has = current is not None

        self.generate_btn.setEnabled(has and self.worker is None)
        self.remove_btn.setEnabled(has)

        self.selected_label.setText(
            current.data(Qt.UserRole + 1)
            if has else "Select a track to begin"
        )

        self.status.setText("")

    def upload_tracks(self):
        # Uploading requires a login.
        check = getattr(self, "can_upload", None)

        if check and not check():
            return

        left = self.uploads_left()

        # -1 means Supabase is unavailable.
        # Do not show the Plans window when there is an internet problem.
        if left < 0:
            return

        # Show Plans only when the actual upload limit is reached.
        if left == 0:
            self.limit_reached()
            return

        files, _ = QFileDialog.getOpenFileNames(
            self, "Upload tracks", "", AUDIO_FILTER
        )

        if not files:
            return

        over_limit = len(files) > left

        if over_limit:
            files = files[:int(left)]

        last_id = None
        failed = []

        for src in files:
            dest = None
            track_id = None

            try:
                name = os.path.basename(src)
                base, ext = os.path.splitext(name)

                dest = os.path.join(dbt.TRACKS_DIR, name)
                n = 1

                while os.path.exists(dest):
                    dest = os.path.join(
                        dbt.TRACKS_DIR, f"{base}_{n}{ext}"
                    )
                    n += 1

                # Save the file and database record locally.
                shutil.copy2(src, dest)

                track_id = dbt.add_track(
                    base, dest, os.path.getsize(dest)
                )

                # Ask Supabase to approve and count this upload.
                allowed = self.count_upload()

                if not allowed:
                    # Remove the local record and file if rejected.
                    dbt.delete_track(track_id)

                    failed.append(
                        f"{name}: Upload was not approved by the server."
                    )
                    break

                last_id = track_id

            except Exception as e:
                # Clean up a partially saved upload.
                if track_id is not None:
                    try:
                        dbt.delete_track(track_id)
                    except Exception:
                        pass

                elif dest and os.path.exists(dest):
                    try:
                        os.remove(dest)
                    except OSError:
                        pass

                failed.append(f"{os.path.basename(src)}: {e}")

        self.reload(select_id=last_id)

        if failed:
            QMessageBox.warning(
                self,
                "Upload not completed",
                "\n".join(failed)
            )

        if over_limit:
            self.limit_reached()

    def remove_track(self):
        check = getattr(self, "can_upload", None)

        if check and not check():
            return

        track_id, title = self.current_track()

        if track_id is None:
            return

        answer = QMessageBox.question(
            self,
            "Remove track",
            f"Remove \"{title}\" from your library?\n"
            "Visuals already generated from it are kept."
        )

        if answer == QMessageBox.Yes:
            dbt.delete_track(track_id)
            self.reload()

    # ---------- generate ----------

    def generate(self):
        if self.worker is not None:
            return

        track_id, title = self.current_track()

        if track_id is None:
            return

        theme = self.theme_edit.text().strip()

        if not theme:
            self.status.setText("Add a main theme first.")
            self.theme_edit.setFocus()
            return

        self.job = {
            "track_id": track_id,
            "title": title,
            "theme": theme,
            "mood": self.mood_box.currentText(),
            "style": self.style_box.currentText(),
            "notes": self.notes_edit.toPlainText().strip(),
        }

        audio_path = self.track_list.currentItem().data(Qt.UserRole + 2)

        self.generate_btn.setEnabled(False)
        self.generate_btn.setText("Working...")
        self.status.setText("Starting...")

        self.worker = PipelineWorker({
            "audio_path": audio_path,
            "title": title,
            "theme": theme,
            "mood": self.job["mood"],
            "style": self.job["style"],
            "notes": self.job["notes"],
            "out_dir": dbv.VISUALS_DIR,
        })

        self.worker.progress.connect(
            lambda p, m: self.status.setText(f"{m} ({p}%)")
        )

        self.worker.done.connect(self.on_pipeline_done)
        self.worker.failed.connect(self.on_pipeline_failed)
        self.worker.finished.connect(self.on_worker_finished)

        self.worker.start()

    def on_pipeline_done(self, result):
        j = self.job

        def get(key):
            return (
                result.get(key)
                if isinstance(result, dict)
                else getattr(result, key, None)
            )

        thumbnail = get("thumbnail_path")
        video = get("video_path")
        analysis = get("analysis")

        if not thumbnail and not video:
            self.status.setText(
                "The pipeline returned no video or image."
            )
            return

        try:
            dbv.add_visual(
                j["track_id"],
                j["title"],
                j["theme"],
                j["mood"],
                j["style"],
                j["notes"],
                thumbnail,
                video,
                analysis
            )

        except Exception as e:
            self.status.setText(
                f"Generated, but could not save: {e}"
            )
            return

        self.status.setText(
            "Saved to Visuals. Open the Visuals tab to see it."
        )

    def on_pipeline_failed(self, message):
        self.status.setText(f"Could not generate: {message}")

    def on_worker_finished(self):
        self.worker.deleteLater()
        self.worker = None

        self.generate_btn.setText("Generate")
        self.generate_btn.setEnabled(
            self.track_list.currentItem() is not None
        )
