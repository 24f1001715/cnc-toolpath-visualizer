from PyQt5.QtWidgets import (
    QWidget, QPlainTextEdit, QTextEdit, QVBoxLayout,
    QHBoxLayout, QFrame, QPushButton, QComboBox
)
from PyQt5.QtGui import QColor, QPainter, QTextFormat, QFont
from PyQt5.QtCore import Qt, QRect, QSize, pyqtSignal

# ==========================================================
# Line Number Area
# ==========================================================

class LineNumberArea(QWidget):
    def __init__(self, editor):
        super().__init__(editor)
        self.codeEditor = editor

    def sizeHint(self):
        return QSize(self.codeEditor.lineNumberAreaWidth(), 0)

    def paintEvent(self, event):
        self.codeEditor.lineNumberAreaPaintEvent(event)


# ==========================================================
# Main Code Editor
# ==========================================================

class CodeEditor(QFrame):

    # 🔥 NEW SIGNAL: sent when Run button is clicked
    runClicked = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("CodeEditorBox")

        # ----------------------------
        # Outer layout (buttons + editor)
        # ----------------------------
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(6)

        # =====================================================
        # TOP BAR — MACHINE DROPDOWN + RUN BUTTON
        # =====================================================
        topBar = QHBoxLayout()
        topBar.setContentsMargins(0, 0, 0, 0)

        # Machine type dropdown
        self.machineDropdown = QComboBox()
        self.machineDropdown.addItems(["Milling", "Lathe"])
        self.machineDropdown.setObjectName("Dropdown")
        self.machineDropdown.setFixedWidth(120)

        # Run button
        self.runButton = QPushButton("Run")
        self.runButton.setObjectName("AccentButton")
        self.runButton.setFixedWidth(80)
        self.runButton.clicked.connect(lambda: self.runClicked.emit())

        topBar.addWidget(self.machineDropdown)
        topBar.addStretch()
        topBar.addWidget(self.runButton)

        layout.addLayout(topBar)

        # =====================================================
        # THE ACTUAL TEXT EDITOR WITH LINE NUMBERS
        # =====================================================
        self.editor = GcodeTextEditor(self)
        layout.addWidget(self.editor)

    # --------------------------------------------------------
    # Expose important editor methods for convenience
    # --------------------------------------------------------
    def toPlainText(self):
        return self.editor.toPlainText()

    def setPlainText(self, text):
        self.editor.setPlainText(text)

    def highlightLine(self, line_index):
        """Used by timeline/simulator to highlight a line."""
        cursor = self.editor.textCursor()
        cursor.movePosition(cursor.Start)
        cursor.movePosition(cursor.Down, cursor.MoveAnchor, line_index)
        self.editor.setTextCursor(cursor)
        self.editor.highlightCurrentLine()


# ===================================================================
# INTERNAL TEXT EDITOR CLASS (Syntax, Line Numbers, Highlighting)
# ===================================================================

class GcodeTextEditor(QPlainTextEdit):

    def __init__(self, parent=None):
        super().__init__(parent)

        # EDITOR LOOK
        self.setFont(QFont("Consolas", 12))
        self.setFrameStyle(QFrame.NoFrame)

        # Line number area
        self.lineNumberArea = LineNumberArea(self)

        # Signals
        self.blockCountChanged.connect(self.updateLineNumberAreaWidth)
        self.updateRequest.connect(self.updateLineNumberArea)
        self.cursorPositionChanged.connect(self.highlightCurrentLine)

        # Init
        self.updateLineNumberAreaWidth(0)
        self.highlightCurrentLine()

        # Syntax highlighting
        self.highlighter = GcodeHighlighter(self.document())

    # ------------------------------------------------------
    # LINE NUMBER WIDTH
    # ------------------------------------------------------
    def lineNumberAreaWidth(self):
        digits = len(str(max(1, self.blockCount())))
        return 12 + self.fontMetrics().width("9") * digits

    def updateLineNumberAreaWidth(self, _):
        self.setViewportMargins(self.lineNumberAreaWidth(), 0, 0, 0)

    # ------------------------------------------------------
    # LINE NUMBER REDRAW
    # ------------------------------------------------------
    def updateLineNumberArea(self, rect, dy):
        if dy:
            self.lineNumberArea.scroll(0, dy)
        else:
            self.lineNumberArea.update(
                0, rect.y(),
                self.lineNumberArea.width(),
                rect.height()
            )

        if rect.contains(self.viewport().rect()):
            self.updateLineNumberAreaWidth(0)

    # ------------------------------------------------------
    # PAINT LINE NUMBERS
    # ------------------------------------------------------
    def lineNumberAreaPaintEvent(self, event):
        painter = QPainter(self.lineNumberArea)
        painter.fillRect(event.rect(), QColor(20, 20, 20))

        block = self.firstVisibleBlock()
        num = block.blockNumber()

        top = int(self.blockBoundingGeometry(block).translated(self.contentOffset()).top())
        bottom = top + int(self.blockBoundingRect(block).height())

        while block.isValid() and top <= event.rect().bottom():
            if block.isVisible() and bottom >= event.rect().top():
                painter.setPen(QColor(140, 140, 140))
                painter.drawText(
                    0, top,
                    self.lineNumberArea.width() - 4,
                    self.fontMetrics().height(),
                    Qt.AlignRight,
                    str(num + 1)
                )
            block = block.next()
            top = bottom
            bottom = top + int(self.blockBoundingRect(block).height())
            num += 1

    # ------------------------------------------------------
    # RESIZE HANDLING
    # ------------------------------------------------------
    def resizeEvent(self, event):
        super().resizeEvent(event)
        rect = self.contentsRect()
        self.lineNumberArea.setGeometry(
            QRect(rect.left(), rect.top(), self.lineNumberAreaWidth(), rect.height())
        )

    # ------------------------------------------------------
    # HIGHLIGHT CURRENT LINE
    # ------------------------------------------------------
    def highlightCurrentLine(self):
        extra = []

        if not self.isReadOnly():
            sel = QTextEdit.ExtraSelection()
            sel.format.setBackground(QColor(35, 40, 45))
            sel.format.setProperty(QTextFormat.FullWidthSelection, True)
            sel.cursor = self.textCursor()
            sel.cursor.clearSelection()
            extra.append(sel)

        self.setExtraSelections(extra)


# ==========================================================
# SYNTAX HIGHLIGHTER
# ==========================================================

from PyQt5.QtGui import QSyntaxHighlighter, QTextCharFormat

def fmt(color, bold=False):
    f = QTextCharFormat()
    f.setForeground(QColor(color))
    if bold:
        f.setFontWeight(QFont.Bold)
    return f


class GcodeHighlighter(QSyntaxHighlighter):

    def __init__(self, document):
        super().__init__(document)

        self.rules = []

        # G words
        self.rules.append((r"\bG[0-9]+\b", fmt("#4FC3F7", True)))

        # XYZ axes
        self.rules.append((r"\bX[-0-9\.]+\b", fmt("#9AEDFE")))
        self.rules.append((r"\bY[-0-9\.]+\b", fmt("#9AEDFE")))
        self.rules.append((r"\bZ[-0-9\.]+\b", fmt("#9AEDFE")))

        # Arc IJK
        self.rules.append((r"\bI[-0-9\.]+\b", fmt("#8AFFC1")))
        self.rules.append((r"\bJ[-0-9\.]+\b", fmt("#8AFFC1")))
        self.rules.append((r"\bK[-0-9\.]+\b", fmt("#8AFFC1")))

        # Feed/spindle
        self.rules.append((r"\bF[0-9\.]+\b", fmt("#FFD479")))
        self.rules.append((r"\bS[0-9\.]+\b", fmt("#FFD479")))

        # Comments
        self.rules.append((r"\(.*?\)", fmt("#6A9955")))
        self.rules.append((r";.*$", fmt("#6A9955")))

    def highlightBlock(self, text):
        import re
        for pattern, style in self.rules:
            for match in re.finditer(pattern, text):
                start, end = match.span()
                self.setFormat(start, end - start, style)
