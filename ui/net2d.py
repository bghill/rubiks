"""Flat cross-shaped view of the six faces."""
from PySide6.QtCore import QRectF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from cube.model import Cube
from .colors import STICKER_COLORS

# face -> (column, row) in the 4x3 cross layout (in face-sized cells)
LAYOUT = {"U": (1, 0), "L": (0, 1), "F": (1, 1), "R": (2, 1), "B": (3, 1), "D": (1, 2)}


class NetView(QWidget):
    def __init__(self, cube: Cube):
        super().__init__()
        self.cube = cube
        self.setMinimumSize(240, 180)

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), self.palette().window())
        cell = min(self.width() / 12.4, self.height() / 9.4)
        ox = (self.width() - cell * 12.4) / 2 + cell * 0.2
        oy = (self.height() - cell * 9.4) / 2 + cell * 0.2
        grids = self.cube.facelets()
        p.setPen(QPen(QColor("#202020"), max(1.0, cell / 14)))
        font = QFont(self.font())
        font.setPixelSize(max(8, int(cell * 0.45)))
        font.setBold(True)
        for face, (fc, fr) in LAYOUT.items():
            for r in range(3):
                for c in range(3):
                    rect = QRectF(ox + (fc * 3 + c) * cell, oy + (fr * 3 + r) * cell, cell, cell)
                    p.setBrush(STICKER_COLORS[grids[face][r][c]])
                    p.drawRect(rect)
                    if r == 1 and c == 1:
                        p.setFont(font)
                        p.setPen(QColor(0, 0, 0, 150))
                        p.drawText(rect, Qt.AlignCenter, face)
                        p.setPen(QPen(QColor("#202020"), max(1.0, cell / 14)))
