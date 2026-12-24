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
        size = self.cube.size
        third = min(self.width() / 12.4, self.height() / 9.4)  # a face is 3 of these wide
        ox = (self.width() - third * 12.4) / 2 + third * 0.2
        oy = (self.height() - third * 9.4) / 2 + third * 0.2
        cell = third * 3 / size  # one sticker
        grids = self.cube.facelets()
        p.setPen(QPen(QColor("#202020"), max(1.0, third / 14)))
        font = QFont(self.font())
        font.setPixelSize(max(8, int(third * 0.45)))
        font.setBold(True)
        for face, (fc, fr) in LAYOUT.items():
            for r in range(size):
                for c in range(size):
                    rect = QRectF(ox + (fc * size + c) * cell, oy + (fr * size + r) * cell, cell, cell)
                    p.setBrush(STICKER_COLORS[grids[face][r][c]])
                    p.drawRect(rect)
            # face letter in the middle of the face
            middle = QRectF(ox + fc * 3 * third, oy + fr * 3 * third, 3 * third, 3 * third).center()
            badge = QRectF(middle.x() - third * 0.4, middle.y() - third * 0.4, third * 0.8, third * 0.8)
            if size % 2 == 0:  # no centre sticker: keep the letter clear of the grid lines
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, 210))
                p.drawEllipse(badge)
            p.setFont(font)
            p.setPen(QColor(0, 0, 0, 150))
            p.drawText(badge, Qt.AlignCenter, face)
            p.setPen(QPen(QColor("#202020"), max(1.0, third / 14)))
