from PySide6.QtWidgets import QWidget


class LivePage(QWidget):

    def __init__(self):
        super().__init__()

        self.setStyleSheet("""
            QWidget {
                background-color: #000000;
            }
        """)