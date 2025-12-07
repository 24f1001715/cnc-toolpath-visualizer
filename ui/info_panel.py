from PyQt5.QtWidgets import (
    QFrame, QVBoxLayout, QLabel, QGridLayout
)
from PyQt5.QtCore import Qt


class InfoPanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("InfoPanel")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Heading
        header = QLabel("INFO")
        header.setObjectName("InfoHeader")
        header.setAlignment(Qt.AlignHCenter)   # Centered heading
        layout.addWidget(header)

        layout.addSpacing(6)  # Space under heading

        # Table layout
        self.grid = QGridLayout()
        self.grid.setSpacing(6)
        layout.addLayout(self.grid)

        # Default info fields
        self.fields = {
            "File Name": "None",
            "Machine Type": "Not Selected",
            "Tool": "Unknown",
            "Units": "mm",
            "G-code Standard": "ISO",
            "Work Offset": "G54",
            "Total Tools": "0",
            "Author": "—",
            "Loaded On": "—",
        }

        self.valueLabels = {}

        row = 0
        for key, value in self.fields.items():

            # Title
            title = QLabel(key)
            title.setObjectName("InfoKey")

            # Value
            val = QLabel(value)
            val.setObjectName("InfoValue")

            self.grid.addWidget(title, row, 0, alignment=Qt.AlignLeft)
            self.grid.addWidget(val, row, 1, alignment=Qt.AlignRight)

            # Divider
            divider = QFrame()
            divider.setObjectName("InfoDivider")
            divider.setFrameShape(QFrame.HLine)
            divider.setFixedHeight(1)

            self.grid.addWidget(divider, row + 1, 0, 1, 2)

            self.valueLabels[key] = val
            row += 2

        layout.addStretch()

    # Update single field
    def updateField(self, name, value):
        if name in self.valueLabels:
            self.valueLabels[name].setText(str(value))

    # Update multiple fields
    def updateInfo(self, info: dict):
        for key, val in info.items():
            if key in self.valueLabels:
                self.valueLabels[key].setText(str(val))
