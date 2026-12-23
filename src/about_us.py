from PySide6.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QScrollArea,
    QFrame
)

from PySide6.QtCore import Qt

import settings


class AboutPage(QWidget):

    COLUMN_WIDTH = 580

    def __init__(self):

        super().__init__()

        self.setObjectName("aboutPage")

        # ---------- Main Layout ----------

        outer = QVBoxLayout(self)

        outer.setContentsMargins(
            0, 0, 0, 0
        )

        outer.setSpacing(0)

        # ---------- Scroll Area ----------

        self.scroll = QScrollArea()

        self.scroll.setObjectName("aboutScroll")

        self.scroll.setWidgetResizable(True)

        self.scroll.setHorizontalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.scroll.setVerticalScrollBarPolicy(
            Qt.ScrollBarAlwaysOff
        )

        self.scroll.setFrameShape(
            QFrame.NoFrame
        )

        outer.addWidget(
            self.scroll,
            1
        )

        # ---------- Content ----------

        self.content = QWidget()

        self.content.setObjectName(
            "aboutContent"
        )

        self.content.setAutoFillBackground(False)

        self.scroll.setWidget(
            self.content
        )

        content_v = QVBoxLayout(
            self.content
        )

        content_v.setContentsMargins(
            0, 0, 0, 0
        )

        content_v.setSpacing(0)

        # ---------- Text Row ----------

        top = QWidget()

        top.setObjectName(
            "aboutTop"
        )

        top_layout = QHBoxLayout(top)

        top_layout.setContentsMargins(
            150, 40, 40, 40
        )

        column = QWidget()

        column.setObjectName(
            "aboutColumn"
        )

        column.setFixedWidth(
            self.COLUMN_WIDTH
        )

        col = QVBoxLayout(column)

        col.setContentsMargins(
            0, 0, 0, 0
        )

        col.setSpacing(14)

        # ---------- Title ----------

        col.addWidget(
            self._label(
                "Where sound becomes light.",
                "title"
            )
        )

        # ---------- Introduction ----------

        col.addWidget(
            self._label(
                "Hey, welcome to VOXY! We built this for DJs who want their sets "
                "to look as good as they sound. Drop in your tracks, and VOXY "
                "figures out the vibe, makes visuals to match, and lights up an "
                "LED wall while you play.",
                "intro"
            )
        )

        col.addSpacing(20)

        col.addWidget(
            self._divider()
        )

        col.addSpacing(10)

        # ---------- How It Works ----------

        sections = [

            (
                "Analyse",
                "You upload a track. VOXY listens to it and picks up the rhythm, "
                "the energy and the overall mood."
            ),

            (
                "Generate",
                "AI creates a set of visuals made just for that track. They get "
                "saved and linked to it, so they're ready whenever you need them."
            ),

            (
                "Perform",
                "On the night, VOXY works out which track is playing, pulls up "
                "its visuals and makes them react to the music in real time. "
                "Then it all goes straight to the LED screen."
            ),

        ]

        for head, body in sections:

            col.addWidget(
                self._label(head, "heading")
            )

            col.addWidget(
                self._label(body, "body")
            )

            col.addSpacing(8)

        col.addSpacing(10)

        col.addWidget(
            self._divider()
        )

        col.addSpacing(10)

        # ---------- Who Made It ----------

        col.addWidget(
            self._label(
                "Who's behind it?",
                "heading"
            )
        )

        col.addWidget(
            self._label(
                "VOXY is an Individual Design Project by AKS Rohith, built at "
                "General Sir John Kotelawala Defence University and supervised by "
                "LCdr(L) CPTK Kumara. It mixes AI, audio processing and video "
                "into one automated live-performance system.",
                "body"
            )
        )

        top_layout.addWidget(
            column,
            alignment=Qt.AlignTop
        )

        top_layout.addStretch()

        content_v.addWidget(
            top
        )

        # ---------- Space Before Footer ----------

        content_v.addStretch(1)

        content_v.addSpacing(50)

        # ---------- Footer Divider ----------

        content_v.addWidget(
            self._divider()
        )

        # ---------- Footer ----------

        footer = QWidget()

        footer.setObjectName(
            "aboutFooter"
        )

        footer_layout = QHBoxLayout(footer)

        footer_layout.setContentsMargins(
            150, 24, 40, 24
        )

        footer_layout.setSpacing(150)

        # Phone

        footer_layout.addLayout(
            self._contact_block(
                "PHONE",
                "(+94) 74 022 3182"
            )
        )

        # Email

        email_block = self._contact_block(
            "EMAIL",
            '<a href="mailto:nextronofficial@outlook.com">'
            'nextronofficial@outlook.com</a>',
            rich=True
        )

        footer_layout.addLayout(
            email_block
        )

        # Location

        footer_layout.addLayout(
            self._contact_block(
                "LOCATION",
                "Kurunegala, Sri Lanka, Asia"
            )
        )

        footer_layout.addStretch()

        # Copyright

        copy = QLabel(
            "© 2026 VOXY"
        )

        copy.setObjectName(
            "footerCopy"
        )

        footer_layout.addWidget(
            copy,
            alignment=Qt.AlignBottom
        )

        content_v.addWidget(
            footer
        )

        # ---------- Apply Theme ----------

        self.apply_theme()

    # =====================================================
    # THEME MANAGEMENT
    # =====================================================

    def apply_theme(self):

        current_theme = settings.get(
            "appearance.theme",
            "Dark"
        )

        is_light = (
            str(current_theme).strip().lower() == "light"
        )

        # ---------- LIGHT MODE ----------

        if is_light:

            self.setAutoFillBackground(True)

            self.setStyleSheet("""

                QWidget#aboutPage {
                    background-color: #A9A9A9;
                    color: #202020;
                }

                QScrollArea#aboutScroll {
                    background: transparent;
                    border: none;
                }

                QScrollArea#aboutScroll QWidget#qt_scrollarea_viewport {
                    background: transparent;
                }

                QWidget#aboutContent,
                QWidget#aboutTop,
                QWidget#aboutColumn,
                QWidget#aboutFooter {
                    background: transparent;
                }

                QLabel#title {
                    font-size: 44px;
                    font-weight: bold;
                    letter-spacing: 1px;
                    color: #171717;
                    background: transparent;
                }

                QLabel#intro {
                    font-size: 16px;
                    color: #444444;
                    background: transparent;
                }

                QLabel#heading {
                    font-size: 20px;
                    font-weight: bold;
                    color: #a77d00;
                    background: transparent;
                }

                QLabel#body {
                    font-size: 14px;
                    color: #444444;
                    background: transparent;
                }

                QLabel#footerCopy {
                    font-size: 12px;
                    color: #666666;
                    background: transparent;
                }

                QLabel#contactLabel {
                    font-size: 11px;
                    color: #666666;
                    letter-spacing: 1px;
                    background: transparent;
                }

                QLabel#contactValue {
                    font-size: 14px;
                    color: #222222;
                    background: transparent;
                }

                QLabel#contactValue a {
                    color: #a77d00;
                    text-decoration: none;
                }

                QFrame#divider {
                    background-color: rgba(100, 100, 100, 80);
                    max-height: 1px;
                    min-height: 1px;
                    border: none;
                }

            """)

        # ---------- DARK MODE ----------

        else:

            self.setAutoFillBackground(False)

            self.setStyleSheet("""

                QWidget#aboutPage {
                    background: transparent;
                    
                }

                QScrollArea#aboutScroll {
                    border: none;
                    background: transparent;
                }

                QScrollArea#aboutScroll QWidget#qt_scrollarea_viewport {
                    background: transparent;
                }

                QWidget#aboutContent,
                QWidget#aboutTop,
                QWidget#aboutColumn,
                QWidget#aboutFooter {
                    background: transparent;
                }

                QLabel#title {
                    font-size: 44px;
                    font-weight: bold;
                    letter-spacing: 1px;
                    color: #ffffff;
                    background: transparent;
                }

                QLabel#intro {
                    font-size: 16px;
                    color: #cccccc;
                    background: transparent;
                }

                QLabel#heading {
                    font-size: 20px;
                    font-weight: bold;
                    color: #f5c518;
                    background: transparent;
                }

                QLabel#body {
                    font-size: 14px;
                    color: #aaaaaa;
                    background: transparent;
                }

                QLabel#footerCopy {
                    font-size: 12px;
                    color: #666666;
                    background: transparent;
                }

                QLabel#contactLabel {
                    font-size: 11px;
                    color: #777777;
                    letter-spacing: 1px;
                    background: transparent;
                }

                QLabel#contactValue {
                    font-size: 14px;
                    color: #ffffff;
                    background: transparent;
                }

                QLabel#contactValue a {
                    color: #f5c518;
                    text-decoration: none;
                }

                QFrame#divider {
                    background-color: #222222;
                    max-height: 1px;
                    min-height: 1px;
                    border: none;
                }

            """)

        # ---------- Scroll Viewport ----------

        self.scroll.viewport().setAutoFillBackground(
            False
        )

        self.scroll.viewport().setStyleSheet("""
            background: transparent;
            border: none;
        """)

        # ---------- Content Background ----------

        self.content.setAutoFillBackground(
            False
        )

        self.content.setStyleSheet("""
            background: transparent;
        """)

    # =====================================================
    # HELPER METHODS
    # =====================================================

    def _label(self, text, name):

        lbl = QLabel(text)

        lbl.setObjectName(name)

        lbl.setWordWrap(True)

        return lbl

    def _contact_block(self, label, value, rich=False):

        block = QVBoxLayout()

        block.setSpacing(2)

        block.addWidget(
            self._label(
                label,
                "contactLabel"
            )
        )

        val = QLabel(value)

        val.setObjectName(
            "contactValue"
        )

        if rich:

            val.setTextFormat(
                Qt.RichText
            )

            val.setOpenExternalLinks(
                True
            )

        block.addWidget(
            val
        )

        return block

    def _divider(self):

        line = QFrame()

        line.setObjectName(
            "divider"
        )

        line.setFrameShape(
            QFrame.NoFrame
        )

        return line
