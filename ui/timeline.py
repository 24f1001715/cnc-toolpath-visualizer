from PyQt5.QtWidgets import (
    QWidget, QHBoxLayout, QVBoxLayout, QScrollArea, QFrame,
    QLabel, QPushButton, QComboBox
)
from PyQt5.QtCore import Qt, QSize, pyqtSignal
from PyQt5.QtGui import QColor, QPainter, QPen, QIcon


# ==============================================================
# Single tick mark for timeline
# ==============================================================
class TimelineTick(QFrame):
    def __init__(self, index):
        super().__init__()
        self.index = index
        self.selected = False
        self.setFixedSize(14, 40)
        self.setObjectName("TimelineTick")

    def paintEvent(self, event):
        painter = QPainter(self)

        # Background
        painter.fillRect(self.rect(), QColor("#0C0C0C"))

        # Highlighted (active frame)
        if self.selected:
            painter.setPen(QPen(QColor("#4AA3FF"), 2))
            painter.drawLine(self.width() // 2, 0, self.width() // 2, self.height())

        # Standard tick line
        painter.setPen(QPen(QColor("#2A2A2A"), 1))
        painter.drawLine(self.width() // 2, 8, self.width() // 2, self.height())


# ==============================================================
# MAIN TIMELINE UI
# ==============================================================
class Timeline(QWidget):

    # Signals sent to SimulationEngine
    playPressed = pyqtSignal()
    pausePressed = pyqtSignal()
    prevPressed = pyqtSignal()
    nextPressed = pyqtSignal()
    startPressed = pyqtSignal()
    endPressed = pyqtSignal()
    speedChanged = pyqtSignal(int)

    # Frame interactions
    tickClicked = pyqtSignal(int)
    frameSelected = pyqtSignal(int)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("TimelineContainer")
        self.setMaximumWidth(1080)

        self.ticks = []
        self.selectedIndex = -1

        rootLayout = QVBoxLayout(self)
        rootLayout.setContentsMargins(5, 5, 5, 5)
        rootLayout.setSpacing(5)

        # ------------------------------------------------------
        # PLAYBACK TOOLBAR
        # ------------------------------------------------------
        toolbar = QHBoxLayout()
        toolbar.setSpacing(8)

        icon_path = "assets/icons/"
        icon_size = QSize(16, 16)

        def makeBtn(icon_name):
            btn = QPushButton()
            btn.setIcon(QIcon(icon_path + icon_name))
            btn.setIconSize(icon_size)
            btn.setFixedSize(26, 26)
            return btn

        self.btnStart = makeBtn("start.png")
        self.btnPrev = makeBtn("prev.png")
        self.btnPlay = makeBtn("play.png")
        self.btnPause = makeBtn("pause.png")
        self.btnNext = makeBtn("next.png")
        self.btnEnd = makeBtn("end.png")

        # Connect controls
        self.btnStart.clicked.connect(lambda: self.startPressed.emit())
        self.btnPrev.clicked.connect(lambda: self.prevPressed.emit())
        self.btnPlay.clicked.connect(lambda: self.playPressed.emit())
        self.btnPause.clicked.connect(lambda: self.pausePressed.emit())
        self.btnNext.clicked.connect(lambda: self.nextPressed.emit())
        self.btnEnd.clicked.connect(lambda: self.endPressed.emit())

        toolbar.addWidget(self.btnStart)
        toolbar.addWidget(self.btnPrev)
        toolbar.addWidget(self.btnPlay)
        toolbar.addWidget(self.btnPause)
        toolbar.addWidget(self.btnNext)
        toolbar.addWidget(self.btnEnd)

        toolbar.addStretch()

        # Speed dropdown
        self.speedBox = QComboBox()
        self.speedBox.addItems(["1×", "2×", "5×", "10×"])
        self.speedBox.setObjectName("SpeedDropdown")

        self.speedBox.currentIndexChanged.connect(
            lambda idx: self.speedChanged.emit([1, 2, 5, 10][idx])
        )

        toolbar.addWidget(QLabel("Speed:"))
        toolbar.addWidget(self.speedBox)

        rootLayout.addLayout(toolbar)

        # ------------------------------------------------------
        # Ruler (numbers row)
        # ------------------------------------------------------
        self.rulerFrame = QFrame()
        self.rulerFrame.setObjectName("TimelineRuler")

        self.rulerLayout = QHBoxLayout(self.rulerFrame)
        self.rulerLayout.setContentsMargins(8, 0, 8, 0)
        self.rulerLayout.setSpacing(14)

        rootLayout.addWidget(self.rulerFrame)

        # ------------------------------------------------------
        # SCROLLABLE TICK TRACK
        # ------------------------------------------------------
        self.scroll = QScrollArea()
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOn)
        self.scroll.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.scroll.setObjectName("TimelineScroll")

        self.inner = QFrame()
        self.inner.setObjectName("TimelineInner")

        self.innerLayout = QHBoxLayout(self.inner)
        self.innerLayout.setContentsMargins(8, 4, 8, 4)
        self.innerLayout.setSpacing(2)

        self.scroll.setWidget(self.inner)
        rootLayout.addWidget(self.scroll)

    # ==============================================================
    # INTERNAL: Remove all widgets from innerLayout
    # ==============================================================
    def _clearInnerLayout(self):
        while self.innerLayout.count():
            item = self.innerLayout.takeAt(0)
            w = item.widget()
            if w is not None:
                w.deleteLater()

    # ==============================================================
    # BUILD THE TIMELINE
    # ==============================================================
    def loadTimeline(self, numLines):

        # --- Clear previous ticks ---
        self._clearInnerLayout()
        self.ticks.clear()

        # --- Clear ruler ---
        while self.rulerLayout.count():
            item = self.rulerLayout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        # --- Build ruler labels ---
        for i in range(numLines):
            if i % 10 == 0:
                lbl = QLabel(str(i))
                lbl.setObjectName("RulerLabel")
                self.rulerLayout.addWidget(lbl)
            else:
                spacer = QLabel("")
                spacer.setFixedWidth(14)
                self.rulerLayout.addWidget(spacer)

        self.rulerLayout.addStretch()

        # --- Build tick marks ---
        for i in range(numLines):
            tick = TimelineTick(i)
            tick.mousePressEvent = lambda e, idx=i: self._tickClicked(idx)
            self.ticks.append(tick)
            self.innerLayout.addWidget(tick)

        self.innerLayout.addStretch()

        # Activate frame 0
        if numLines > 0:
            self.setActiveLine(0)

    # ==============================================================
    # USER CLICKS FRAME
    # ==============================================================
    def _tickClicked(self, index):
        self.setActiveLine(index)
        self.tickClicked.emit(index)
        self.frameSelected.emit(index)

    # ==============================================================
    # SELECT A FRAME VISUALLY
    # ==============================================================
    def setActiveLine(self, index):
        if index < 0 or index >= len(self.ticks):
            return

        # Remove previous highlight
        if self.selectedIndex != -1:
            self.ticks[self.selectedIndex].selected = False
            self.ticks[self.selectedIndex].update()

        # Apply highlight to new frame
        self.selectedIndex = index
        self.ticks[index].selected = True
        self.ticks[index].update()

        # Auto scroll to visible
        self.scroll.ensureWidgetVisible(self.ticks[index])

    # ==============================================================
    # ENGINE CALLS THIS TO MOVE PLAYHEAD
    # ==============================================================
    def setFrame(self, index):
        self.setActiveLine(index)
