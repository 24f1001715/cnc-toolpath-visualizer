from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLabel, QFrame, QGridLayout, QHBoxLayout
)
from PyQt5.QtCore import Qt


class ResultsPanel(QFrame):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ResultsPanel")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(10)

        # Header
        header = QLabel("RESULTS")
        header.setObjectName("PanelHeader")
        header.setAlignment(Qt.AlignHCenter)   # CENTERED
        layout.addWidget(header)

        # Add spacing under the header
        layout.addSpacing(15)


        # Table layout
        self.grid = QGridLayout()
        self.grid.setSpacing(6)
        layout.addLayout(self.grid)

        # Fields
        self.fields = {
            "Total Time": "0.00 s",
            "Total Distance": "0.00 mm",
            "Feed Distance": "0.00 mm",
            "Rapid Distance": "0.00 mm",
            "Avg Feedrate": "0 mm/min",
            "Max Feedrate": "0 mm/min",
            "Min Feedrate": "0 mm/min",
            "Spindle Speed": "0 RPM",
            "G-Code Lines": "0",
            "Total Moves": "0",
        }

        self.valueLabels = {}

        # Create table rows
        row = 0
        for key, value in self.fields.items():

            # Title
            title = QLabel(key)
            title.setObjectName("TableKey")

            # Value
            val = QLabel(value)
            val.setObjectName("TableValue")

            # Add to grid
            self.grid.addWidget(title, row, 0, alignment=Qt.AlignLeft)
            self.grid.addWidget(val, row, 1, alignment=Qt.AlignRight)

            # Divider line
            divider = QFrame()
            divider.setObjectName("RowDivider")
            divider.setFrameShape(QFrame.HLine)
            divider.setFixedHeight(1)

            self.grid.addWidget(divider, row + 1, 0, 1, 2)

            self.valueLabels[key] = val
            row += 2

        layout.addStretch()

    # ------------------------------
    # Update a single value
    # ------------------------------
    def updateField(self, name, value):
        if name in self.valueLabels:
            self.valueLabels[name].setText(str(value))

    # ------------------------------
    # Update multiple fields
    # ------------------------------
    def updateResults(self, results: dict):
        for key, val in results.items():
            if key in self.valueLabels:
                self.valueLabels[key].setText(str(val))
