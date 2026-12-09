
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

from accounts import (
    account_manager,
    FREE_LIFETIME_UPLOAD_LIMIT,
    FREE_STORAGE_LIMIT
)


# ============================================================
# VOXY BLACK AND GOLD THEME
# ============================================================

STYLE = """
QWidget {
    background-color: #080808;
    color: #F5F2E9;
    font-family: "Segoe UI";
    font-size: 13px;
}

QLabel {
    background: transparent;
}

QLabel#title {
    font-size: 28px;
    font-weight: bold;
    color: #F5F2E9;
}

QLabel#muted {
    color: #999999;
}

QLabel#plan {
    color: #E5B943;
    font-size: 12px;
    font-weight: bold;
}

QFrame#panel {
    background-color: #171717;
    border: 1px solid #302817;
    border-radius: 16px;
}

QListWidget {
    background-color: #141414;
    border: 1px solid rgba(229,185,67,0.18);
    border-radius: 16px;
    padding: 8px;
    outline: 0;
}

QListWidget::item {
    padding: 12px;
    border-radius: 10px;
}

QListWidget::item:hover {
    background: rgba(229,185,67,0.10);
}

QListWidget::item:selected {
    background: rgba(229,185,67,0.20);
    color: #F5D77B;
}

QLineEdit, QComboBox, QTextEdit {
    background-color: #202020;
    color: #F5F2E9;
    border: 1px solid rgba(229,185,67,0.20);
    border-radius: 10px;
    padding: 9px;
}

QLineEdit:focus, QComboBox:focus, QTextEdit:focus {
    border: 1px solid #E5B943;
}

QComboBox QAbstractItemView {
    background-color: #202020;
    color: #F5F2E9;
    selection-background-color: #463817;
}

QPushButton {
    background-color: #E5B943;
    color: #111111;
    border: none;
    border-radius: 18px;
    padding: 10px 22px;
    min-height: 18px;
    font-weight: bold;
}

QPushButton:hover {
    background-color: #F5D77B;
}

QPushButton:disabled {
    background-color: #292929;
    color: #777777;
}

QPushButton#ghost {
    background: transparent;
    color: #E5B943;
    border: 1px solid rgba(229,185,67,0.45);
}

QPushButton#ghost:hover {
    background: rgba(229,185,67,0.10);
}

QPushButton#ghost:disabled {
    color: #555555;
    border-color: rgba(255,255,255,0.08);
}

QPushButton#upgrade {
    background: #252016;
    color: #F5D77B;
    border: 1px solid #9B792A;
    border-radius: 18px;
    padding: 10px 16px;
}

QPushButton#upgrade:hover {
    background: #382D17;
}
"""


MOODS = ["Energetic", "Calm", "Dark", "Joyful", "Dreamy"]

STYLES = ["Abstract", "Neon", "Minimal", "Cinematic"]

AUDIO_FILTER = (
    "Audio files (*.mp3 *.wav *.flac *.m4a *.aac *.ogg);;"
    "All files (*)"
)


# ============================================================
# HELPER
# ============================================================

def human_size(n):

    for unit in ("B", "KB", "MB", "GB"):

        if n < 1024 or unit == "GB":

            return (
                f"{n:.0f} {unit}"
                if unit == "B"
                else f"{n:.1f} {unit}"
            )

        n /= 1024


# ============================================================
# BACKGROUND PIPELINE WORKER
# ============================================================

class PipelineWorker(QThread):
    """Runs the audio-to-visual generation pipeline."""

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


# ============================================================
# TRACKS PAGE
# ============================================================

class TracksPage(QWidget):

    def __init__(self):

        super().__init__()

        dbt.init()
        dbv.init()

        self.current_username = None

        self.setAttribute(Qt.WA_StyledBackground, True)
        self.setStyleSheet(STYLE)

        root = QHBoxLayout(self)

        root.setContentsMargins(0, 20, 0, 30)
        root.setSpacing(24)

        # ====================================================
        # LEFT: TRACK LIBRARY
        # ====================================================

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

        # Subscription information

        self.plan_label = QLabel(
            "Please log in to view your library."
        )

        self.plan_label.setObjectName("plan")

        left.addWidget(self.plan_label)

        # Buttons

        buttons = QHBoxLayout()

        self.upload_btn = QPushButton("Upload Tracks")
        self.upload_btn.setCursor(Qt.PointingHandCursor)
        self.upload_btn.clicked.connect(self.upload_tracks)

        self.remove_btn = QPushButton("Remove")
        self.remove_btn.setObjectName("ghost")
        self.remove_btn.setCursor(Qt.PointingHandCursor)
        self.remove_btn.clicked.connect(self.remove_track)

        self.upgrade_btn = QPushButton("Upgrade to Pro")
        self.upgrade_btn.setObjectName("upgrade")
        self.upgrade_btn.setCursor(Qt.PointingHandCursor)
        self.upgrade_btn.clicked.connect(self.show_upgrade)

        buttons.addWidget(self.upload_btn)
        buttons.addWidget(self.remove_btn)
        buttons.addStretch()
        buttons.addWidget(self.upgrade_btn)

        left.addLayout(buttons)

        # Track list

        self.track_list = QListWidget()

        self.track_list.currentItemChanged.connect(
            self.on_select
        )

        left.addWidget(self.track_list, 1)

        root.addLayout(left, 3)

        # ====================================================
        # RIGHT: ANALYSE PANEL
        # ====================================================

        panel = QFrame()
        panel.setObjectName("panel")

        form = QVBoxLayout(panel)

        form.setContentsMargins(24, 22, 24, 22)
        form.setSpacing(8)

        head = QLabel("Analyse")
        head.setObjectName("title")

        head.setStyleSheet("font-size: 22px;")

        self.selected_label = QLabel(
            "Select a track to begin"
        )

        self.selected_label.setObjectName("muted")
        self.selected_label.setWordWrap(True)

        form.addWidget(head)
        form.addWidget(self.selected_label)

        form.addSpacing(8)

        # Theme

        form.addWidget(QLabel("Main theme"))

        self.theme_edit = QLineEdit()

        self.theme_edit.setPlaceholderText(
            "e.g. a neon city at night"
        )

        form.addWidget(self.theme_edit)

        # Mood

        form.addWidget(QLabel("Mood"))

        self.mood_box = QComboBox()
        self.mood_box.addItems(MOODS)

        form.addWidget(self.mood_box)

        # Style

        form.addWidget(QLabel("Style"))

        self.style_box = QComboBox()
        self.style_box.addItems(STYLES)

        form.addWidget(self.style_box)

        # Additional details

        form.addWidget(QLabel("Other details"))

        self.notes_edit = QTextEdit()

        self.notes_edit.setPlaceholderText(
            "Anything else about the video: colors, scenes, feeling..."
        )

        self.notes_edit.setFixedHeight(90)

        form.addWidget(self.notes_edit)

        form.addSpacing(6)

        # Generate

        self.generate_btn = QPushButton("Generate")

        self.generate_btn.setCursor(Qt.PointingHandCursor)

        self.generate_btn.clicked.connect(
            self.generate
        )

        form.addWidget(self.generate_btn)

        # Status

        self.status = QLabel("")

        self.status.setObjectName("muted")
        self.status.setWordWrap(True)

        form.addWidget(self.status)

        form.addStretch()

        panel.setFixedWidth(360)

        root.addWidget(panel)

        # Worker

        self.worker = None
        self.job = None

        self.upload_btn.setEnabled(False)
        self.generate_btn.setEnabled(False)
        self.remove_btn.setEnabled(False)

        self.reload()

    # ========================================================
    # USER ACCOUNT
    # ========================================================

    def set_current_user(self, username):

        self.current_username = (
            username.strip().lower()
            if username else None
        )

        if self.current_username:

            # Preserve older tracks from the previous database.
            dbt.claim_legacy_tracks(
                self.current_username
            )

        self.reload()

    # ========================================================
    # SUBSCRIPTION DISPLAY
    # ========================================================

    def update_subscription_display(self):

        if not self.current_username:

            self.plan_label.setText(
                "Please log in to view your library."
            )

            self.upload_btn.setEnabled(False)
            self.upgrade_btn.setVisible(False)

            return

        plan = account_manager.get_subscription(
            self.current_username
        )

        total_uploads = account_manager.get_lifetime_uploads(
            self.current_username
        )

        stored_tracks = dbt.count_tracks(
            self.current_username
        )

        # ----------------------------------------------------
        # PRO PLAN
        # ----------------------------------------------------

        if plan == "pro":

            self.plan_label.setText(
                f"✦ PRO PLAN  |  "
                f"{total_uploads} lifetime uploads  |  "
                f"{stored_tracks} tracks stored"
            )

            self.upgrade_btn.setVisible(False)
            self.upload_btn.setEnabled(True)

        # ----------------------------------------------------
        # FREE PLAN
        # ----------------------------------------------------

        elif plan == "free":

            self.plan_label.setText(
                f"FREE PLAN  |  "
                f"{total_uploads}/{FREE_LIFETIME_UPLOAD_LIMIT} lifetime uploads"
                f"  |  "
                f"{stored_tracks}/{FREE_STORAGE_LIMIT} stored tracks"
            )

            self.upgrade_btn.setVisible(True)

            can_upload = (
                total_uploads < FREE_LIFETIME_UPLOAD_LIMIT
                and stored_tracks < FREE_STORAGE_LIMIT
            )

            self.upload_btn.setEnabled(can_upload)

        # ----------------------------------------------------
        # NO PLAN SELECTED
        # ----------------------------------------------------

        else:

            self.plan_label.setText(
                "Please select a subscription plan to continue."
            )

            self.upload_btn.setEnabled(False)
            self.upgrade_btn.setVisible(False)

    # ========================================================
    # UPGRADE TO PRO
    # ========================================================

    def show_upgrade(self):

        QMessageBox.information(
            self,
            "VOXY Pro",
            "Upgrade to VOXY Pro\n\n"
            "FREE PLAN\n"
            "• 3 lifetime uploads\n"
            "• Maximum 3 stored tracks\n\n"
            "PRO PLAN\n"
            "• Unlimited lifetime uploads\n"
            "• Unlimited stored tracks\n"
            "• Access to future premium features\n\n"
            "Pro demo activation will be available "
            "through the VOXY subscription screen.\n\n"
            "Real online payments are not connected yet."
        )

    # ========================================================
    # TRACK LIBRARY
    # ========================================================

    def reload(self, select_id=None):

        self.track_list.clear()

        if not self.current_username:

            self.on_select(None, None)
            self.update_subscription_display()

            return

        rows = dbt.list_tracks(
            self.current_username
        )

        for row in rows:

            item = QListWidgetItem(
                f"{row['title']}\n"
                f"{human_size(row['size_bytes'] or 0)}"
                f"  ·  {row['added_at']}"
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

        self.update_subscription_display()

    def current_track(self):

        item = self.track_list.currentItem()

        if item is None:
            return None, None

        return (
            item.data(Qt.UserRole),
            item.data(Qt.UserRole + 1)
        )

    def on_select(self, current, _previous):

        has = (
            current is not None
            and self.current_username is not None
        )

        self.generate_btn.setEnabled(
            has and self.worker is None
        )

        self.remove_btn.setEnabled(has)

        self.selected_label.setText(
            current.data(Qt.UserRole + 1)
            if has
            else "Select a track to begin"
        )

        self.status.setText("")

    # ========================================================
    # UPLOAD TRACKS
    # ========================================================

    def upload_tracks(self):

        if not self.current_username:

            QMessageBox.warning(
                self,
                "Login required",
                "Please log in before uploading tracks."
            )

            return

        plan = account_manager.get_subscription(
            self.current_username
        )

        if plan not in ("free", "pro"):

            QMessageBox.warning(
                self,
                "Subscription required",
                "Please select a subscription plan first."
            )

            return

        # ----------------------------------------------------
        # CALCULATE AVAILABLE CAPACITY
        # ----------------------------------------------------

        if plan == "pro":

            capacity = None

        else:

            lifetime_count = account_manager.get_lifetime_uploads(
                self.current_username
            )

            stored_count = dbt.count_tracks(
                self.current_username
            )

            lifetime_remaining = max(
                0,
                FREE_LIFETIME_UPLOAD_LIMIT - lifetime_count
            )

            storage_remaining = max(
                0,
                FREE_STORAGE_LIMIT - stored_count
            )

            capacity = min(
                lifetime_remaining,
                storage_remaining
            )

            if capacity <= 0:

                QMessageBox.information(
                    self,
                    "Free plan limit reached",
                    "You've reached your Free Plan upload limit.\n\n"
                    "Deleting tracks can free storage space, "
                    "but it cannot restore lifetime uploads.\n\n"
                    "Upgrade to VOXY Pro for unlimited uploads."
                )

                self.show_upgrade()

                return

        # ----------------------------------------------------
        # SELECT AUDIO FILES
        # ----------------------------------------------------

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Upload tracks",
            "",
            AUDIO_FILTER
        )

        if not files:
            return

        selected_files = files

        # Prevent multi-file selection from bypassing limits.

        if capacity is not None and len(files) > capacity:

            selected_files = files[:capacity]

            QMessageBox.information(
                self,
                "Upload limit",
                f"You can upload {capacity} more track(s) "
                "with your current Free Plan.\n\n"
                "Only the allowed number of selected files "
                "will be uploaded."
            )

        # ----------------------------------------------------
        # SAVE TRACKS
        # ----------------------------------------------------

        last_id = None
        failed = []
        successful = 0

        for src in selected_files:

            dest = None
            track_id = None

            try:

                name = os.path.basename(src)

                base, ext = os.path.splitext(name)

                dest = os.path.join(
                    dbt.TRACKS_DIR,
                    name
                )

                n = 1

                while os.path.exists(dest):

                    dest = os.path.join(
                        dbt.TRACKS_DIR,
                        f"{base}_{n}{ext}"
                    )

                    n += 1

                # Copy audio file.

                shutil.copy2(src, dest)

                # Add track to the user's library.

                track_id = dbt.add_track(
                    base,
                    dest,
                    os.path.getsize(dest),
                    self.current_username
                )

                # Record lifetime upload.

                if not account_manager.record_upload(
                    self.current_username
                ):

                    dbt.delete_track(
                        track_id,
                        self.current_username
                    )

                    track_id = None
                    dest = None

                    raise RuntimeError(
                        "Could not save your upload allowance. "
                        "Please try again."
                    )

                last_id = track_id
                successful += 1

            except Exception as e:

                # Clean up unsuccessful uploads.

                if track_id is not None:

                    dbt.delete_track(
                        track_id,
                        self.current_username
                    )

                elif dest and os.path.exists(dest):

                    try:
                        os.remove(dest)

                    except OSError:
                        pass

                failed.append(
                    f"{os.path.basename(src)}: {e}"
                )

        # Refresh library and subscription information.

        self.reload(select_id=last_id)

        # ----------------------------------------------------
        # RESULTS
        # ----------------------------------------------------

        if failed:

            QMessageBox.warning(
                self,
                "Some files were not saved",
                "\n".join(failed)
            )

        elif successful:

            self.status.setText(
                f"Successfully uploaded {successful} track(s)."
            )

    # ========================================================
    # REMOVE TRACK
    # ========================================================

    def remove_track(self):

        track_id, title = self.current_track()

        if track_id is None or not self.current_username:
            return

        answer = QMessageBox.question(
            self,
            "Remove track",
            f'Remove "{title}" from your library?\n\n'
            "Visuals already generated from it are kept."
        )

        if answer == QMessageBox.Yes:

            deleted = dbt.delete_track(
                track_id,
                self.current_username
            )

            if deleted:

                self.status.setText(
                    "Track removed. Your lifetime upload count "
                    "has not been reset."
                )

            else:

                QMessageBox.warning(
                    self,
                    "Could not remove track",
                    "This track could not be found in your library."
                )

            self.reload()

    # ========================================================
    # GENERATE VISUALS
    # ========================================================

    def generate(self):

        if self.worker is not None:
            return

        if not self.current_username:
            return

        track_id, title = self.current_track()

        if track_id is None:
            return

        theme = self.theme_edit.text().strip()

        if not theme:

            self.status.setText(
                "Add a main theme first."
            )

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

        audio_path = (
            self.track_list.currentItem().data(Qt.UserRole + 2)
        )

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
            self.current_username is not None
            and self.track_list.currentItem() is not None
        )
