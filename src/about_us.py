from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QScrollArea, QFrame
)
from PySide6.QtCore import Qt


class AboutPage(QWidget):

    COLUMN_WIDTH = 580  # width of the text column (keeps the CD image visible on the right)

    def __init__(self):
        super().__init__()

        # Transparent everywhere so the previous background shows through
        self.setStyleSheet("""
            QWidget {
                background: transparent;
                color: #ffffff;
            }
            QScrollArea {
                border: none;
                background: transparent;
            }
            QLabel#title {
                font-size: 44px;
                font-weight: bold;
                letter-spacing: 1px;
            }
            QLabel#intro {
                font-size: 16px;
                color: #cccccc;
            }
            QLabel#heading {
                font-size: 20px;
                font-weight: bold;
                color: #f5c518;
            }
            QLabel#body {
                font-size: 14px;
                color: #aaaaaa;
            }
            QLabel#footerCopy {
                font-size: 12px;
                color: #666666;
            }
            QLabel#contactLabel {
                font-size: 11px;
                color: #777777;
                letter-spacing: 1px;
            }
            QLabel#contactValue {
                font-size: 14px;
                color: #ffffff;
            }
            QLabel#contactValue a {
                color: #f5c518;
                text-decoration: none;
            }
            QFrame#divider {
                background-color: #222222;
                max-height: 1px;
                min-height: 1px;
            }
        """)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        # ---------- Scroll area (text + footer, no visible scrollbar) ----------
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)  # wheel still scrolls
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.viewport().setAutoFillBackground(False)
        outer.addWidget(scroll, 1)

        content = QWidget()
        content.setAutoFillBackground(False)
        scroll.setWidget(content)

        # Vertical stack: [text row] -> stretch -> spacing -> [footer]
        content_v = QVBoxLayout(content)
        content_v.setContentsMargins(0, 0, 0, 0)
        content_v.setSpacing(0)

        # ---------- Text row ----------
        top = QWidget()
        top_layout = QHBoxLayout(top)
        top_layout.setContentsMargins(150, 40, 40, 40)

        column = QWidget()
        column.setFixedWidth(self.COLUMN_WIDTH)
        col = QVBoxLayout(column)
        col.setContentsMargins(0, 0, 0, 0)
        col.setSpacing(14)

        col.addWidget(self._label("Where sound becomes light.", "title"))
        col.addWidget(self._label(
            "Hey, welcome to VOXY! We built this for DJs who want their sets "
            "to look as good as they sound. Drop in your tracks, and VOXY "
            "figures out the vibe, makes visuals to match, and lights up an "
            "LED wall while you play.",
            "intro"))

        col.addSpacing(20)
        col.addWidget(self._divider())
        col.addSpacing(10)

        # ---------- How it works ----------
        sections = [
            ("Analyse",
             "You upload a track. VOXY listens to it and picks up the rhythm, "
             "the energy and the overall mood."),
            ("Generate",
             "AI creates a set of visuals made just for that track. They get "
             "saved and linked to it, so they're ready whenever you need them."),
            ("Perform",
             "On the night, VOXY works out which track is playing, pulls up "
             "its visuals and makes them react to the music in real time. "
             "Then it all goes straight to the LED screen."),
        ]
        for head, body in sections:
            col.addWidget(self._label(head, "heading"))
            col.addWidget(self._label(body, "body"))
            col.addSpacing(8)

        col.addSpacing(10)
        col.addWidget(self._divider())
        col.addSpacing(10)

        # ---------- Who made it ----------
        col.addWidget(self._label("Who's behind it?", "heading"))
        col.addWidget(self._label(
            "VOXY is an Individual Design Project by AKS Rohith, built at "
            "General Sir John Kotelawala Defence University and supervised by "
            "LCdr(L) CPTK Kumara. It mixes AI, audio processing and video "
            "into one automated live-performance system.",
            "body"))

        top_layout.addWidget(column, alignment=Qt.AlignTop)
        top_layout.addStretch()

        content_v.addWidget(top)

        # Pushes the footer to the bottom when the content is short;
        # when the content is long, the footer simply follows it.
        content_v.addStretch(1)

        # Minimum gap between the About text and the footer
        content_v.addSpacing(50)

        # ---------- Footer (inside the scroll area) ----------
        content_v.addWidget(self._divider())

        footer = QWidget()
        footer_layout = QHBoxLayout(footer)
        footer_layout.setContentsMargins(150, 24, 40, 24)
        footer_layout.setSpacing(150)   # 1.5x more gap between contact details

        footer_layout.addLayout(self._contact_block("PHONE", "(+94) 74 022 3182"))

        email_block = self._contact_block(
            "EMAIL",
            '<a href="mailto:nextronofficial@outlook.com">'
            'nextronofficial@outlook.com</a>',
            rich=True)
        footer_layout.addLayout(email_block)

        footer_layout.addLayout(
            self._contact_block("LOCATION", "Kurunegala, Sri Lanka, Asia"))

        footer_layout.addStretch()

        copy = QLabel("© 2026 VOXY")
        copy.setObjectName("footerCopy")
        footer_layout.addWidget(copy, alignment=Qt.AlignBottom)

        content_v.addWidget(footer)

    # ---------- helpers ----------
    def _label(self, text, name):
        lbl = QLabel(text)
        lbl.setObjectName(name)
        lbl.setWordWrap(True)
        return lbl

    def _contact_block(self, label, value, rich=False):
        block = QVBoxLayout()
        block.setSpacing(2)
        block.addWidget(self._label(label, "contactLabel"))
        val = QLabel(value)
        val.setObjectName("contactValue")
        if rich:
            val.setTextFormat(Qt.RichText)
            val.setOpenExternalLinks(True)
        block.addWidget(val)
        return block

    def _divider(self):
        line = QFrame()
        line.setObjectName("divider")
        line.setFrameShape(QFrame.NoFrame)
        return line