from PyQt5.QtCore import QTimer

class SimulationEngine:
    def __init__(self, timeline, viewer, editor):
        self.timeline = timeline
        self.viewer = viewer
        self.editor = editor

        self.segments = []
        self.current = 0
        self.speed = 1      # multiplier
        self.playing = False

        # Playback timer
        self.timer = QTimer()
        self.timer.timeout.connect(self._stepForward)

        # Connect timeline buttons
        self.timeline.playPressed.connect(self.play)
        self.timeline.pausePressed.connect(self.pause)
        self.timeline.nextPressed.connect(self.nextFrame)
        self.timeline.prevPressed.connect(self.prevFrame)
        self.timeline.startPressed.connect(self.jumpToStart)
        self.timeline.endPressed.connect(self.jumpToEnd)
        self.timeline.speedChanged.connect(self._changeSpeed)
        self.timeline.frameSelected.connect(self.jumpToFrame)



    # -------------------------------------------------------------------
    # LOAD SEGMENTS FROM PARSER
    # -------------------------------------------------------------------
    def loadSegments(self, segs):
        self.segments = segs
        self.current = 0
        if segs:
            self._updateUI()



    # -------------------------------------------------------------------
    # PLAYBACK FUNCTIONS
    # -------------------------------------------------------------------
    def play(self):
        if not self.segments:
            return
        self.playing = True
        interval = int(150 / self.speed)  # speed multiplier
        self.timer.start(interval)
        print("PLAY")

    def pause(self):
        self.playing = False
        self.timer.stop()
        print("PAUSE")

    def _changeSpeed(self, spd):
        self.speed = spd
        if self.playing:
            self.timer.start(int(150 / self.speed))
        print("Speed:", spd)



    # -------------------------------------------------------------------
    # ADVANCE ONE FRAME
    # -------------------------------------------------------------------
    def _stepForward(self):
        if not self.playing:
            return

        if self.current >= len(self.segments) - 1:
            self.pause()
            return

        self.current += 1
        self._updateUI()



    # -------------------------------------------------------------------
    # BUTTON ACTIONS
    # -------------------------------------------------------------------
    def nextFrame(self):
        if self.current < len(self.segments) - 1:
            self.current += 1
            self._updateUI()

    def prevFrame(self):
        if self.current > 0:
            self.current -= 1
            self._updateUI()

    def jumpToStart(self):
        self.current = 0
        self._updateUI()

    def jumpToEnd(self):
        if self.segments:
            self.current = len(self.segments) - 1
            self._updateUI()

    def jumpToFrame(self, index):
        if 0 <= index < len(self.segments):
            self.current = index
            self._updateUI()



    # -------------------------------------------------------------------
    # UPDATE VIEWER + TIMELINE + EDITOR
    # -------------------------------------------------------------------
    def _updateUI(self):
        seg = self.segments[self.current]

        # Highlight the path segment
        self.viewer.highlightSegment(self.current)

        # Highlight the line in the editor
        self.editor.highlightLine(seg.line_index)

        # Move timeline marker
        self.timeline.setFrame(self.current)

