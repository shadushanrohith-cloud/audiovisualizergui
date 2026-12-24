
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
import theme


MOODS = ["Energetic", "Calm", "Dark", "Joyful", "Dreamy"]
STYLES = ["Abstract", "Neon", "Minimal", "Cinematic"]

AUDIO_FILTER = (
    "Audio files (*.mp3 *.wav *.flac *.m4a *.aac *.ogg);;"
    "All files (*)"
)


def human_size(n):
    for unit in ("B", "KB", "MB", "GB"):
        if n < 1024 or unit == "GB":
            return (
                f"{n:.0f} {unit}"
                if unit == "B"
                else f"{n:.1f} {unit}"
            )
        n /= 1024


class PipelineWorker(QThread):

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
                        "Add it to enable Generate."
                    )
                    return
                raise

            result = pipeline.run_pipeline(
                **self.kwargs,
                progress=lambda p, m: self.progress.emit(p, m)
            )

            self.done.emit(result)

        except Exception as e:
            self.failed.emit(
                str(e) or e.__class__.__name__
            )


class TracksPage(QWidget):

    def __init__(self):
        super().__init__()

        dbt.init()
        dbv.init()

        self.setObjectName("tracksPage")
        self.setAttribute(Qt.WA_StyledBackground, True)

        root = QHBoxLayout(self)

        root.setContentsMargins(0, 20, 0, 30)
        root.setSpacing(24)

        # ==============================================
        # LEFT - LIBRARY
        # ==============================================

        left = QVBoxLayout()
        left.setSpacing(12)

        title = QLabel("Tracks")
        title.setObjectName("title")

        hint = QLabel(
            "Upload your music. Every track is saved automatically."
        )
        hint.setObjectName("muted")

        left.addWidget(title)
        left.addWidget(hint)

        buttons = QHBoxLayout()

        self.upload_btn = QPushButton("Upload Tracks")
        self.upload_btn.setCursor(Qt.PointingHandCursor)
        self.upload_btn.clicked.connect(
            self.upload_tracks
        )

        self.remove_btn = QPushButton("Remove")
        self.remove_btn.setObjectName("ghost")
        self.remove_btn.setCursor(Qt.PointingHandCursor)
        self.remove_btn.clicked.connect(
            self.remove_track
        )

        buttons.addWidget(self.upload_btn)
        buttons.addWidget(self.remove_btn)
        buttons.addStretch()

        left.addLayout(buttons)

        self.track_list = QListWidget()
        self.track_list.currentItemChanged.connect(
            self.on_select
        )

        left.addWidget(self.track_list, 1)

        root.addLayout(left, 3)

        # ==============================================
        # RIGHT - ANALYSE PANEL
        # ==============================================

        panel = QFrame()
        panel.setObjectName("panel")

        form = QVBoxLayout(panel)

        form.setContentsMargins(24, 22, 24, 22)
        form.setSpacing(8)

        head = QLabel("Analyse")
        head.setObjectName("sectionTitle")

        self.selected_label = QLabel(
            "Select a track to begin"
        )
        self.selected_label.setObjectName("muted")
        self.selected_label.setWordWrap(True)

        form.addWidget(head)
        form.addWidget(self.selected_label)

        form.addSpacing(8)

        form.addWidget(QLabel("Main theme"))

        self.theme_edit = QLineEdit()
        self.theme_edit.setPlaceholderText(
            "e.g. a neon city at night"
        )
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
            "Anything else about the video: colors, scenes, feeling..."
        )
        self.notes_edit.setFixedHeight(90)

        form.addWidget(self.notes_edit)

        form.addSpacing(6)

        self.generate_btn = QPushButton("Generate")
        self.generate_btn.setCursor(Qt.PointingHandCursor)
        self.generate_btn.clicked.connect(
            self.generate
        )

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

        self.apply_theme()
        self.reload()

    # ==============================================
    # THEME
    # ==============================================

    def apply_theme(self):

        colors = theme.get_theme()

        bg = colors["BG"]
        panel = colors["PANEL"]
        text = colors["TEXT"]
        muted = colors["MUTED"]
        accent = colors["ACCENT"]
        border = colors["BORDER"]

        light = settings_theme_is_light(colors)

        hover = "#eeeeee" if light else "#252525"
        selected = "#e0e0e0" if light else "#383838"

        input_bg = "#ffffff" if light else "#1b1b1b"

        disabled_bg = "#e5e5e5" if light else "#2a2a2a"
        disabled_text = "#999999" if light else "#777777"

        ghost_hover = "#eeeeee" if light else "#252525"

        font_size = theme.fs(13)
        title_size = theme.fs(28)
        section_size = theme.fs(22)

        self.setStyleSheet(f"""

            QWidget#tracksPage {{
                background-color: {bg};
                color: {text};
                font-family: "Segoe UI";
                font-size: {font_size}px;
            }}

            QLabel {{
                background: transparent;
                color: {text};
            }}

            QLabel#title {{
                font-size: {title_size}px;
                font-weight: bold;
                color: {text};
            }}

            QLabel#sectionTitle {{
                font-size: {section_size}px;
                font-weight: bold;
                color: {text};
            }}

            QLabel#muted {{
                color: {muted};
            }}

            QFrame#panel {{
                background-color: {panel};
                border: 1px solid {border};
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
                background-color: {hover};
            }}

            QListWidget::item:selected {{
                background-color: {selected};
                color: {text};
            }}

            QLineEdit,
            QComboBox,
            QTextEdit {{
                background-color: {input_bg};
                color: {text};
                border: 1px solid {border};
                border-radius: 10px;
                padding: 8px;
                selection-background-color: {accent};
                selection-color: {bg};
            }}

            QLineEdit:focus,
            QComboBox:focus,
            QTextEdit:focus {{
                border: 1px solid {accent};
            }}

            QComboBox QAbstractItemView {{
                background-color: {input_bg};
                color: {text};
                border: 1px solid {border};
                selection-background-color: {selected};
                selection-color: {text};
                outline: 0;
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
                background-color: {disabled_bg};
                color: {disabled_text};
            }}

            QPushButton#ghost {{
                background-color: transparent;
                color: {text};
                border: 1px solid {border};
            }}

            QPushButton#ghost:hover {{
                background-color: {ghost_hover};
            }}

            QPushButton#ghost:disabled {{
                color: {disabled_text};
                border-color: {border};
            }}

        """)

        self.update()

    # ==============================================
    # LIBRARY
    # ==============================================

    def reload(self, select_id=None):

        self.track_list.clear()

        for row in dbt.list_tracks():

            item = QListWidgetItem(
                f"{row['title']}\n"
                f"{human_size(row['size_bytes'] or 0)}  ·  "
                f"{row['added_at']}"
            )

            item.setData(Qt.UserRole, row["id"])
            item.setData(Qt.UserRole + 1, row["title"])
            item.setData(Qt.UserRole + 2, row["file_path"])

            self.track_list.addItem(item)

            if row["id"] == select_id:
                self.track_list.setCurrentItem(item)

        self.on_select(
            self.track_list.currentItem(),
            None
        )

    def current_track(self):

        item = self.track_list.currentItem()

        if item is None:
            return None, None

        return (
            item.data(Qt.UserRole),
            item.data(Qt.UserRole + 1)
        )

    def on_select(self, current, _previous):

        has = current is not None

        self.generate_btn.setEnabled(
            has and self.worker is None
        )

        self.remove_btn.setEnabled(has)

        self.selected_label.setText(
            current.data(Qt.UserRole + 1)
            if has else "Select a track to begin"
        )

        self.status.setText("")

    # ==============================================
    # UPLOAD
    # ==============================================

    def upload_tracks(self):

        # Uploading requires a login.
        check = getattr(self, "can_upload", None)

        if check and not check():
            return

        left = self.uploads_left()

        # -1 means Supabase is unavailable.
        # Do not show Plans when there is an internet problem.
        if left < 0:
            return

        # Show Plans only when the actual upload limit is reached.
        if left == 0:
            self.limit_reached()
            return

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Upload tracks",
            "",
            AUDIO_FILTER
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
                        dbt.TRACKS_DIR,
                        f"{base}_{n}{ext}"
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
                    if track_id is not None:
                        dbt.delete_track(track_id)

                    if os.path.exists(dest):
                        os.remove(dest)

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

                if dest and os.path.exists(dest):
                    try:
                        os.remove(dest)
                    except OSError:
                        pass

                failed.append(
                    f"{os.path.basename(src)}: {e}"
                )

        if last_id is not None:
            self.reload(select_id=last_id)

        if failed:
            QMessageBox.warning(
                self,
                "Upload not completed",
                "\n".join(failed)
            )

        if over_limit:
            self.limit_reached()

    # ==============================================
    # REMOVE
    # ==============================================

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
            f'Remove "{title}" from your library?\n'
            "Visuals already generated from it are kept."
        )

        if answer == QMessageBox.Yes:

            dbt.delete_track(track_id)
            self.reload()

    # ==============================================
    # GENERATE
    # ==============================================

    def generate(self):

        if self.worker is not None:
            return

        track_id, title = self.current_track()

        if track_id is None:
            return

        main_theme = self.theme_edit.text().strip()

        if not main_theme:

            self.status.setText(
                "Add a main theme first."
            )

            self.theme_edit.setFocus()
            return

        self.job = {
            "track_id": track_id,
            "title": title,
            "theme": main_theme,
            "mood": self.mood_box.currentText(),
            "style": self.style_box.currentText(),
            "notes": self.notes_edit.toPlainText().strip(),
        }

        audio_path = self.track_list.currentItem().data(
            Qt.UserRole + 2
        )

        self.generate_btn.setEnabled(False)
        self.generate_btn.setText("Working...")

        self.status.setText("Starting...")

        self.worker = PipelineWorker({
            "audio_path": audio_path,
            "title": title,
            "theme": main_theme,
            "mood": self.job["mood"],
            "style": self.job["style"],
            "notes": self.job["notes"],
            "out_dir": dbv.VISUALS_DIR,
        })

        self.worker.progress.connect(
            lambda p, m: self.status.setText(
                f"{m} ({p}%)"
            )
        )

        self.worker.done.connect(
            self.on_pipeline_done
        )

        self.worker.failed.connect(
            self.on_pipeline_failed
        )

        self.worker.finished.connect(
            self.on_worker_finished
        )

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

        self.status.setText(
            f"Could not generate: {message}"
        )

    def on_worker_finished(self):

        self.worker.deleteLater()
        self.worker = None

        self.generate_btn.setText("Generate")

        self.generate_btn.setEnabled(
            self.track_list.currentItem() is not None
        )


def settings_theme_is_light(colors):

    return colors == theme.LIGHT
