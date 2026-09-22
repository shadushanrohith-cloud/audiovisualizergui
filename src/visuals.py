from PySide6.QtWidgets import QWidget


class VisualsPage(QWidget):

    def __init__(self):
        super().__init__()

        self.setStyleSheet("""
            QWidget {
                background-color: #000000;
            }
        """)