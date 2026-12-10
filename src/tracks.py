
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
# VOXY THEME
# ============================================================

STYLE = """
QWidget {
    background-color: #10121A;
    color: #F1F2F8;
    font-family: "Segoe UI";
    font-size: 13px;
}

QLabel {
    background: transparent;
}

QLabel#title {
    font-size: 28px;
    font-weight: bold;
    color: #F4F3FA;
}

QLabel#muted {
    color: #9B9DAF;
}

QLabel#plan {
    color: #B9A8FF;
    font-size: 12px;
    font-weight: bold;
}

QFrame#panel {
    background-color: #191C28;
    border: 1px solid #292D40;
    border-radius: 16px;
}

QListWidget {
    background-color: #171A25;
    border: 1px solid #292D40;
    border-radius: 16px;
    padding: 8px;
    outline: 0;
}

QListWidget::item {
    padding: 12px;
    border-radius: 10px;
}

QListWidget::item:hover {
    background: #25283A;
}

QListWidget::item:selected {
    background: #34304D;
    color: #D7CCFF;
}

QLineEdit, QComboBox, QTextEdit {
    background-color: #222635;
    color: #F1F2F8;
    border: 1px solid #34394D;
    border-radius: 10px;
    padding: 9px;
}

QLineEdit:focus, QComboBox:focus, QTextEdit:focus {
    border: 1px solid #A994F5;
}

QComboBox QAbstractItemView {
    background-color: #222635;
    color: #F1F2F8;
    selection-background-color: #34304D;
}

QPushButton {
    background-color: #A994F5;
    color: #171421;
    border: none;
    border-radius: 18px;
    padding: 10px 22px;
    min-height: 18px;
    font-weight: bold;
}

QPushButton:hover {
    background-color: #C0B2FF;
}

QPushButton:disabled {
    background-color: #303342;
    color: #777B8C;
}

QPushButton#ghost {
    background: transparent;
    color: #C0B2FF;
    border: 1px solid #51466F;
}

QPushButton#ghost:hover {
    background: #29263A;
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
            self.failed.emit(str(e) or e.__class__.__name__)


# ============================================================
# TRACKS PAGE
# ============================================================

class TracksPage(QWidget):

    # main.py listens to this signal.
    # It opens SubscriptionPage only when an upload is attempted
    # after a Free Plan limit has been reached.
    subscription_requested = Signal(str)

    def __init__(self):

        super().__init__()

        dbt.init()
        dbv.init()

        self.current_username = None
        self.worker = None
        self.job = None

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

        buttons.addWidget(self.upload_btn)
        buttons.addWidget(self.remove_btn)
        buttons.addStretch()

        left.addLayout(buttons)

        # Track list

        self.track_list = QListWidget()
        self.track_list.currentItemChanged.connect(self.on_select)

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
        self.generate_btn.clicked.connect(self.generate)

        form.addWidget(self.generate_btn)

        # Status

        self.status = QLabel("")
        self.status.setObjectName("muted")
        self.status.setWordWrap(True)

        form.addWidget(self.status)
        form.addStretch()

        panel.setFixedWidth(360)
        root.addWidget(panel)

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

            dbt.claim_legacy_tracks(self.current_username)

            # New accounts automatically start with Free.
            # This does NOT open the subscription page.
            if not account_manager.has_selected_subscription(
                self.current_username
            ):
                account_manager.set_subscription(
                    self.current_username,
                    "free"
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
            return

        plan = account_manager.get_subscription(
            self.current_username
        )

        account_manager.sync_uploads(
            self.current_username,
            dbt.count_tracks(self.current_username)
        )

        total_uploads = account_manager.get_lifetime_uploads(
            self.current_username
        )

        stored_tracks = dbt.count_tracks(
            self.current_username
        )

        if plan == "pro":

            self.plan_label.setText(
                f"✦ PRO PLAN  |  "
                f"{total_uploads} lifetime uploads  |  "
                f"{stored_tracks} tracks stored"
            )

        else:

            self.plan_label.setText(
                f"FREE PLAN  |  "
                f"{total_uploads}/{FREE_LIFETIME_UPLOAD_LIMIT} lifetime uploads"
                f"  |  "
                f"{stored_tracks}/{FREE_STORAGE_LIMIT} stored tracks"
            )

        # Keep Upload enabled even after reaching a limit.
        # Clicking it will open the subscription page.
        self.upload_btn.setEnabled(True)

    # ========================================================
    # TRACK LIBRARY
    # ========================================================

    def reload(self, select_id=None):

        self.track_list.clear()

        if not self.current_username:

            self.on_select(None, None)
            self.update_subscription_display()
            return

        rows = dbt.list_tracks(self.current_username)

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

        self.on_select(self.track_list.currentItem(), None)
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
    # CHECK FREE PLAN LIMITS
    # ========================================================

    def check_upload_limit(self):

        username = self.current_username

        if not username:
            return False

        plan = account_manager.get_subscription(username)

        if plan == "pro":
            return True

        account_manager.sync_uploads(
            username,
            dbt.count_tracks(username)
        )

        lifetime_count = account_manager.get_lifetime_uploads(
            username
        )

        stored_count = dbt.count_tracks(username)

        # Lifetime upload limit

        if lifetime_count >= FREE_LIFETIME_UPLOAD_LIMIT:

            self.status.setText(
                "Your Free Plan lifetime upload limit has been reached."
            )

            self.subscription_requested.emit(username)
            return False

        # Simultaneous storage limit

        if stored_count >= FREE_STORAGE_LIMIT:

            self.status.setText(
                "Your Free Plan storage limit has been reached."
            )

            self.subscription_requested.emit(username)
            return False

        return True

    # ========================================================
    # UPLOAD TRACKS
    # ========================================================

    def upload_tracks(self):

        self._over_limit = False

        if not self.current_username:

            QMessageBox.warning(
                self,
                "Login required",
                "Please log in before uploading tracks."
            )

            return

        # Check limits BEFORE opening the file picker.
        if not self.check_upload_limit():
            return

        files, _ = QFileDialog.getOpenFileNames(
            self,
            "Upload tracks",
            "",
            AUDIO_FILTER
        )

        if not files:
            return

        username = self.current_username
        plan = account_manager.get_subscription(username)

        # Calculate how many tracks can still be uploaded.
        if plan != "pro":

            lifetime_count = account_manager.get_lifetime_uploads(
                username
            )

            stored_count = dbt.count_tracks(username)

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

                self.subscription_requested.emit(username)
                return

            if len(files) > capacity:
                files = files[:capacity]
                self._over_limit = True

        last_id = None
        failed = []
        successful = 0

        for src in files:

            dest = None
            track_id = None

            try:

                if not os.path.isfile(src):
                    raise RuntimeError(
                        "Selected file does not exist."
                    )

                # Recheck the limits before each upload.
                # This protects the account if its limits change
                # while multiple files are being processed.
                if not self.check_upload_limit():
                    break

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

                # Add track to database.

                track_id = dbt.add_track(
                    base,
                    dest,
                    username
                )

                if track_id is None:
                    raise RuntimeError(
                        "Could not add this track to your library."
                    )

                # Record lifetime upload.
                # Deleting a track will NOT reset this number.

                if not account_manager.record_upload(username):

                    dbt.delete_track(track_id, username)

                    track_id = None
                    dest = None

                    raise RuntimeError(
                        "Could not record your upload. "
                        "Please try again."
                    )

                last_id = track_id
                successful += 1

            except Exception as e:

                if track_id is not None:

                    dbt.delete_track(
                        track_id,
                        username
                    )

                elif dest and os.path.exists(dest):

                    try:
                        os.remove(dest)
                    except OSError:
                        pass

                failed.append(
                    f"{os.path.basename(src)}: {e}"
                )

        # Refresh page.

        self.reload(select_id=last_id)

        # Upload result.

        if failed:

            QMessageBox.warning(
                self,
                "Upload result",
                "\n".join(failed)
            )

        elif successful:

            self.status.setText(
                f"Successfully uploaded {successful} track(s)."
            )

        if self._over_limit:
            self.subscription_requested.emit(username)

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
