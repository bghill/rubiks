"""Sticker graph: the stickers on the layer rings, clustered by face."""
from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QWidget

from cube.graph import CENTERS, RADII, face_center, moving_position, positions
from cube.model import Cube, LAYERS, NORMAL_TO_FACE, move_rotation
from cube.notation import Move
from .colors import STICKER_COLORS

# Bounding box of the rings in layout units.
_R = max(max(radii.values()) for radii in RADII.values())
LEFT = min(x for x, _ in CENTERS) - _R
RIGHT = max(x for x, _ in CENTERS) + _R
BOTTOM = min(y for _, y in CENTERS) - _R
TOP = max(y for _, y in CENTERS) + _R


class GraphView(QWidget):
    def __init__(self, cube: Cube):
        super().__init__()
        self.cube = cube
        self._move: Move | None = None
        self._t = 1.0
        self.setMinimumSize(240, 240)

    def set_motion(self, move: Move | None, t: float) -> None:
        """Follow a turn in progress; the model already contains `move`."""
        self._move, self._t = move, t
        self.update()

    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), self.palette().window())
        unit = min(self.width() / (RIGHT - LEFT + 0.4), self.height() / (TOP - BOTTOM + 0.4))
        ox = self.width() / 2 - unit * (LEFT + RIGHT) / 2
        oy = self.height() / 2 + unit * (BOTTOM + TOP) / 2

        def screen(pt):
            return QPointF(ox + unit * pt[0], oy - unit * pt[1])

        # edges; the rings being turned are drawn last, darker
        turning = None
        if self._move is not None:
            turning = move_rotation(self._move, self.cube.size)[:2]
        rings = [(axis, layer) for axis in range(3) for layer in LAYERS[self.cube.size]]

        def lit(ring):
            return turning is not None and ring[0] == turning[0] and ring[1] in turning[1]

        p.setBrush(Qt.NoBrush)
        for ring in sorted(rings, key=lit):
            axis, layer = ring
            colour = QColor("#303030" if lit(ring) else "#a8acb4")
            p.setPen(QPen(colour, max(1.0, unit * (0.045 if lit(ring) else 0.025))))
            p.drawEllipse(screen(CENTERS[axis]), unit * RADII[self.cube.size][layer], unit * RADII[self.cube.size][layer])

        # vertices
        radius = unit * (0.085 if self.cube.size == 4 else 0.11)
        p.setPen(QPen(QColor("#202020"), max(1.0, unit * 0.022)))
        for pos, normal, colour in self.cube.stickers():
            slot = (pos, normal)
            pt = (moving_position(self.cube.size, slot, self._move, self._t) if self._move
                  else positions(self.cube.size)[slot])
            p.setBrush(STICKER_COLORS[colour])
            p.drawEllipse(screen(pt), radius, radius)

        # face letters in the middle of each cluster
        font = QFont(self.font())
        font.setPixelSize(max(8, int(unit * 0.143)))
        font.setBold(True)
        p.setFont(font)
        for normal, face in NORMAL_TO_FACE.items():
            c = screen(face_center(self.cube.size, normal))
            if self.cube.size == 4:  # the stickers crowd the letter, so back it
                p.setPen(Qt.NoPen)
                p.setBrush(QColor(255, 255, 255, 220))
                p.drawEllipse(c, radius, radius)
            p.setPen(QColor(0, 0, 0, 150))
            p.drawText(QPointF(c.x() - p.fontMetrics().horizontalAdvance(face) / 2,
                               c.y() + p.fontMetrics().capHeight() / 2), face)
