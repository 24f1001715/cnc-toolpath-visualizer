from PyQt5.QtWidgets import QWidget, QHBoxLayout, QLabel
from PyQt5.QtCore import Qt


class MenuBox(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        # This object name is used by theme.qss for styling
        self.setObjectName("MenuBox")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(12)

        # Create menu labels
        self.fileLabel = QLabel("File")
        self.editLabel = QLabel("Edit")
        self.windowLabel = QLabel("Windows")
        self.helpLabel = QLabel("Help")

        # Enable mouse click (we will connect later)
        for lbl in (self.fileLabel, self.editLabel, self.windowLabel, self.helpLabel):
            lbl.setObjectName("MenuLabel")
            lbl.setCursor(Qt.PointingHandCursor)  # hand cursor
            layout.addWidget(lbl)

        layout.addStretch()
