from PyQt5.QtWidgets import (
    QFrame, QVBoxLayout, QComboBox, QHBoxLayout
)
from PyQt5.QtCore import Qt
import pyqtgraph.opengl as gl
import numpy as np
from PyQt5.QtGui import QVector3D


class ToolpathViewer(QFrame):

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("ToolpathViewer")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)

        # --------------------------
        # VIEW SELECTOR DROPDOWN
        # --------------------------
        topBar = QHBoxLayout()
        topBar.setContentsMargins(6, 6, 0, 0)

        self.viewDropdown = QComboBox()
        self.viewDropdown.addItems(["ISO", "Top", "Front", "Right"])
        self.viewDropdown.setObjectName("ViewerDropdown")
        self.viewDropdown.currentTextChanged.connect(self.changeView)

        topBar.addWidget(self.viewDropdown)
        topBar.addStretch()
        layout.addLayout(topBar)

        # --------------------------
        # 3D VIEWPORT
        # --------------------------
        self.view = gl.GLViewWidget()
        self.view.setBackgroundColor((12, 12, 14))
        self.view.opts["distance"] = 10000
        self.view.opts["fov"] = 1  # Orthographic projection
        self.view.opts["azimuth"] = 45
        self.view.opts["elevation"] = 30

        layout.addWidget(self.view)

        # --------------------------
        # AXES & GRIDS
        # --------------------------
        self._create_axes()
        self._create_grids()
        self.setISO()

        # Storage for toolpath rendering
        self.toolpath_items = []
        self.toolpath_segments = []
        self.bounding_box = None

    # ==========================================================
    # AXES CREATION
    # ==========================================================
    def _create_axes(self):
        L = 300

        self.axisX = gl.GLLinePlotItem(
            pos=np.array([[0,0,0],[L,0,0]]), color=(1,0,0,1), width=2
        )
        self.axisY = gl.GLLinePlotItem(
            pos=np.array([[0,0,0],[0,L,0]]), color=(0,1,0,1), width=2
        )
        self.axisZ = gl.GLLinePlotItem(
            pos=np.array([[0,0,0],[0,0,L]]), color=(0,0,1,1), width=2
        )

        self.view.addItem(self.axisX)
        self.view.addItem(self.axisY)
        self.view.addItem(self.axisZ)

    # ==========================================================
    # GRID CREATION
    # ==========================================================
    def _create_grids(self):
        SIZE = 20000
        STEP = 10

        # XY Grid (Z=0)
        self.gridXY = gl.GLGridItem()
        self.gridXY.setSize(SIZE, SIZE)
        self.gridXY.setSpacing(STEP, STEP)
        self.gridXY.rotate(90, 1, 0, 0)

        # XZ Grid (Y=0)
        self.gridXZ = gl.GLGridItem()
        self.gridXZ.setSize(SIZE, SIZE)
        self.gridXZ.setSpacing(STEP, STEP)

        # YZ Grid (X=0)
        self.gridYZ = gl.GLGridItem()
        self.gridYZ.setSize(SIZE, SIZE)
        self.gridYZ.setSpacing(STEP, STEP)
        self.gridYZ.rotate(90, 0, 1, 0)

        self.view.addItem(self.gridXY)
        self.view.addItem(self.gridXZ)
        self.view.addItem(self.gridYZ)

        self._hideAllGrids()

    def _hideAllGrids(self):
        self.gridXY.setVisible(False)
        self.gridXZ.setVisible(False)
        self.gridYZ.setVisible(False)

    # ==========================================================
    # VIEW CONTROLS (Top / Front / Right / ISO)
    # ==========================================================
    def changeView(self, mode):
        if mode == "ISO": self.setISO()
        elif mode == "Top": self.setTop()
        elif mode == "Front": self.setFront()
        elif mode == "Right": self.setRight()

    def setISO(self):
        self.view.opts["azimuth"] = 45
        self.view.opts["elevation"] = 30
        self._hideAllGrids()
        self.gridXZ.setVisible(True)
        self.view.update()

    def setTop(self):
        self.view.opts["azimuth"] = 0
        self.view.opts["elevation"] = 90
        self._hideAllGrids()
        self.gridXZ.setVisible(True)
        self.view.update()

    def setFront(self):
        self.view.opts["azimuth"] = 0
        self.view.opts["elevation"] = 0
        self._hideAllGrids()
        self.gridYZ.setVisible(True)
        self.view.update()

    def setRight(self):
        self.view.opts["azimuth"] = 90
        self.view.opts["elevation"] = 0
        self._hideAllGrids()
        self.gridXY.setVisible(True)
        self.view.update()

    # ==========================================================
    # TOOLPATH RENDERING
    # ==========================================================
    def clearToolpath(self):
        for item in self.toolpath_items:
            try:
                self.view.removeItem(item)
            except:
                pass
        self.toolpath_items = []

    def drawToolpath(self, segments):
        self.clearToolpath()
        self.toolpath_segments = segments

        if not segments:
            return

        all_pts = []

        for seg in segments:
            start = np.array(seg.start)
            end = np.array(seg.end)

            all_pts.append(start)
            all_pts.append(end)

            pts = np.vstack([start, end])

            # default color
            color = (1,1,0,1) if seg.motion == "G0" else (0.2,0.6,1,1)

            line = gl.GLLinePlotItem(
                pos=pts,
                width=2,
                color=color,
                antialias=True
            )

            self.view.addItem(line)
            self.toolpath_items.append(line)

        # compute bounding box
        all_pts = np.vstack(all_pts)
        mins = all_pts.min(axis=0)
        maxs = all_pts.max(axis=0)
        self.bounding_box = (mins, maxs)

        self.fitViewToPath()

    # ==========================================================
    def fitViewToPath(self):
        if not self.bounding_box:
            return

        mins, maxs = self.bounding_box
        center_np = (mins + maxs) / 2
        size = np.linalg.norm(maxs - mins)

        center = QVector3D(float(center_np[0]),
                           float(center_np[1]),
                           float(center_np[2]))

        self.view.opts["center"] = center
        self.view.opts["distance"] = size * 150 + 100
        self.view.update()

    # ==========================================================
    # HIGHLIGHT CURRENT SEGMENT
    # ==========================================================
    def highlightSegment(self, idx):
        """Glowing yellow head + solid yellow past path."""

        if idx < 0 or idx >= len(self.toolpath_items):
            return

        glow_yellow  = (1.0, 0.84, 0.0, 1)   # current head
        solid_yellow = (1.0, 1.0, 0.0, 1)   # past path
        rapid_color  = (0.2, 0.6, 1, 1)         # default G0
        cut_color    = (0.2, 0.6, 1, 1)     # default G1/G2/G3

        for i, (item, seg) in enumerate(zip(self.toolpath_items, self.toolpath_segments)):

            if i < idx:
                item.setData(color=solid_yellow)  # past

            elif i == idx:
                item.setData(color=glow_yellow)   # current

            else:
                # reset to original
                if seg.motion == "G0":
                    item.setData(color=rapid_color)
                else:
                    item.setData(color=cut_color)
