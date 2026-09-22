from PySide6.QtWidgets import QWidget


class OutputPage(QWidget):

    def __init__(self):
        super().__init__()

        self.setStyleSheet("""
            QWidget {
                background-color: #000000;
            }
        """)