from PyQt5.QtWidgets import (
    QMainWindow, QWidget, QHBoxLayout, QVBoxLayout, QFrame, QSizePolicy
)
from PyQt5.QtCore import Qt

from ui.menu_box import MenuBox
from ui.code_editor import CodeEditor
from ui.toolpath_viewer import ToolpathViewer
from ui.timeline import Timeline
from ui.results_panel import ResultsPanel
from ui.info_panel import InfoPanel

from core.gcode_parser import GCodeParser
from core.simulation_engine import SimulationEngine
from core.statistics import compute_gcode_statistics



class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()

        self.setWindowTitle("CNC Toolpath Simulator")
        self.resize(1600, 900)
        self.setMinimumSize(1200, 700)

        self.applyTheme()
        self.setupPanels()

        # Connect RUN after editor is created
        self.codeEditor.runClicked.connect(self.runSimulation)



    # =====================================================================
    # BUILD UI LAYOUT
    # =====================================================================
    def setupPanels(self):

        central = QWidget()
        central.setMinimumSize(1200, 700)
        self.setCentralWidget(central)

        mainLayout = QHBoxLayout(central)
        mainLayout.setContentsMargins(8, 8, 8, 8)
        mainLayout.setSpacing(10)

        # ================================================================
        # LEFT COLUMN
        # ================================================================
        leftColumn = QVBoxLayout()
        leftColumn.setSpacing(10)

        # --- MENU BOX (top left)
        leftTop = QFrame()
        leftTop.setObjectName("BoxFrame")
        leftTop.setMinimumHeight(40)
        leftTop.setMaximumHeight(40)
        leftTop.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        ltLayout = QVBoxLayout(leftTop)
        ltLayout.setContentsMargins(8, 8, 8, 8)
        self.menuBox = MenuBox()
        ltLayout.addWidget(self.menuBox)

        # --- CODE EDITOR (bottom left)
        leftBottom = QFrame()
        leftBottom.setObjectName("BoxFrame")
        leftBottom.setMinimumWidth(500)
        leftBottom.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        lbLayout = QVBoxLayout(leftBottom)
        lbLayout.setContentsMargins(8, 8, 8, 8)
        self.codeEditor = CodeEditor()
        lbLayout.addWidget(self.codeEditor)

        leftColumn.addWidget(leftTop)
        leftColumn.addWidget(leftBottom)

        # ================================================================
        # CENTER COLUMN
        # ================================================================
        centerColumn = QVBoxLayout()
        centerColumn.setSpacing(10)

        # --- TOOLPATH VIEWER (top center)
        centerTop = QFrame()
        centerTop.setObjectName("BoxFrame")
        centerTop.setMinimumWidth(400)
        centerTop.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)

        ctLayout = QVBoxLayout(centerTop)
        ctLayout.setContentsMargins(8, 8, 8, 8)

        self.toolpathViewer = ToolpathViewer()
        self.toolpathViewer.setMinimumHeight(350)
        self.toolpathViewer.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        ctLayout.addWidget(self.toolpathViewer)

        # --- TIMELINE (bottom center)
        centerBottom = QFrame()
        centerBottom.setObjectName("BoxFrame")
        centerBottom.setMinimumHeight(90)
        centerBottom.setMaximumHeight(150)
        centerBottom.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

        cbLayout = QVBoxLayout(centerBottom)
        cbLayout.setContentsMargins(8, 8, 8, 8)

        self.timeline = Timeline()
        self.timeline.setMinimumHeight(60)
        self.timeline.setMaximumHeight(120)
        self.timeline.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        cbLayout.addWidget(self.timeline)

        centerColumn.addWidget(centerTop)
        centerColumn.addWidget(centerBottom)

        # ================================================================
        # RIGHT COLUMN
        # ================================================================
        rightColumn = QVBoxLayout()
        rightColumn.setSpacing(10)

        # --- RESULTS PANEL (top right)
        rightTop = QFrame()
        rightTop.setObjectName("BoxFrame")
        rightTop.setMinimumWidth(250)
        rightTop.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)

        rtLayout = QVBoxLayout(rightTop)
        rtLayout.setContentsMargins(8, 8, 8, 8)
        self.resultsPanel = ResultsPanel()
        rtLayout.addWidget(self.resultsPanel)

        # --- INFO PANEL (bottom right)
        rightBottom = QFrame()
        rightBottom.setObjectName("BoxFrame")
        rightBottom.setMinimumWidth(250)
        rightBottom.setSizePolicy(QSizePolicy.Preferred, QSizePolicy.Expanding)

        rbLayout = QVBoxLayout(rightBottom)
        rbLayout.setContentsMargins(8, 8, 8, 8)
        self.infoPanel = InfoPanel()
        rbLayout.addWidget(self.infoPanel)

        rightColumn.addWidget(rightTop)
        rightColumn.addWidget(rightBottom)

        # Add columns to the main layout
        mainLayout.addLayout(leftColumn, 28)
        mainLayout.addLayout(centerColumn, 55)
        mainLayout.addLayout(rightColumn, 17)



    # =====================================================================
    def applyTheme(self):
        try:
            with open("ui/theme.qss", "r") as f:
                self.setStyleSheet(f.read())
        except Exception as e:
            print("Error loading theme:", e)



    # =====================================================================
    # RUN SIMULATION (RUN button)
    # =====================================================================
    def runSimulation(self):
        print("RUN clicked")

        gcode = self.codeEditor.toPlainText()

        # Parse G-code
        parser = GCodeParser()
        result = parser.parse_text(gcode)

        # Draw toolpath
        self.toolpathViewer.drawToolpath(result.segments)

        # 🔥 IMPORTANT: build timeline BEFORE engine loads segments
        self.timeline.loadTimeline(len(result.segments))

        # Create simulation engine
        self.engine = SimulationEngine(
            self.timeline,
            self.toolpathViewer,
            self.codeEditor
        )

        # Load segments into engine
        self.engine.loadSegments(result.segments)

        # Compute and update statistics
        stats = compute_gcode_statistics(result.segments, gcode)
        self.resultsPanel.updateResults(stats)

        print("Simulation loaded with", len(result.segments), "segments")
