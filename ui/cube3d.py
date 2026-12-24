"""3D cube view: software projection with painter's-algorithm sorting."""
import math

from PySide6.QtCore import QEasingCurve, QPointF, QVariantAnimation, Qt, Signal
from PySide6.QtGui import QColor, QPainter, QPen, QPolygonF
from PySide6.QtWidgets import QWidget

from cube.model import Cube, LAYERS, mat_vec, move_for, move_rotation
from cube.notation import FACES, ROTATIONS, SLICES, Move
from .colors import STICKER_COLORS

CAMERA_DIST = 9.0
UNITS = [(1, 0, 0), (0, 1, 0), (0, 0, 1)]
BODY = QColor("#141414")


def fmul(m, v):
    return tuple(sum(m[i][j] * v[j] for j in range(3)) for i in range(3))


def fmat(a, b):
    return tuple(tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3))


def rot_axis(axis, angle):
    c, s = math.cos(angle), math.sin(angle)
    if axis == 0:
        return ((1, 0, 0), (0, c, -s), (0, s, c))
    if axis == 1:
        return ((c, 0, s), (0, 1, 0), (-s, 0, c))
    return ((c, -s, 0), (s, c, 0), (0, 0, 1))


def cross(a, b):
    return (a[1] * b[2] - a[2] * b[1], a[2] * b[0] - a[0] * b[2], a[0] * b[1] - a[1] * b[0])


class CubeView(QWidget):
    userMove = Signal(object)   # a Move requested by mouse/keyboard
    animationFinished = Signal()
    motionChanged = Signal(object, float)  # (Move or None, progress 0..1)

    def __init__(self, cube: Cube):
        super().__init__()
        self.cube = cube
        self.yaw, self.pitch, self.zoom = -35.0, 25.0, 1.0
        self._anim_move: Move | None = None
        self._anim_t = 1.0
        self._anim = QVariantAnimation(self)
        self._anim.setStartValue(0.0)
        self._anim.setEndValue(1.0)
        self._anim.setEasingCurve(QEasingCurve.InOutQuad)
        self._anim.valueChanged.connect(self._on_anim_value)
        self._anim.finished.connect(self._on_anim_finished)
        self._hits = []
        self._drag_mode = None
        self._press = QPointF()
        self._press_hit = None
        self._last = QPointF()
        self.setMinimumSize(320, 320)
        self.setFocusPolicy(Qt.StrongFocus)
        self.setMouseTracking(False)

    # -- animation -----------------------------------------------------------
    @property
    def animating(self) -> bool:
        return self._anim_move is not None

    def snap(self):
        """Finish any running animation immediately (without emitting finished)."""
        if self._anim_move is not None:
            self._anim.stop()
            self._anim_move = None
            self.motionChanged.emit(None, 1.0)
            self.update()

    def animate(self, move: Move, duration_ms: int):
        """The model already contains `move`; animate the layer arriving there."""
        self.snap()
        if duration_ms <= 0:
            self.update()
            self.animationFinished.emit()
            return
        self._anim_move, self._anim_t = move, 0.0
        self.motionChanged.emit(move, 0.0)
        self._anim.setDuration(duration_ms)
        self._anim.start()

    def _on_anim_value(self, v):
        self._anim_t = float(v)
        if self._anim_move is not None:
            self.motionChanged.emit(self._anim_move, self._anim_t)
        self.update()

    def _on_anim_finished(self):
        if self._anim_move is not None:
            self._anim_move = None
            self.motionChanged.emit(None, 1.0)
            self.update()
            self.animationFinished.emit()

    # -- geometry ------------------------------------------------------------
    def _view_matrix(self):
        return fmat(rot_axis(0, math.radians(self.pitch)), rot_axis(1, math.radians(self.yaw)))

    def _project(self, v, f):
        s = f / (CAMERA_DIST - v[2])
        return QPointF(self.width() / 2 + s * v[0], self.height() / 2 - s * v[1])

    def _build(self):
        V = self._view_matrix()
        f = 1.5 * min(self.width(), self.height()) * self.zoom
        A = None
        anim_axis = anim_layers = None
        if self._anim_move is not None:
            axis, layers, quarters = move_rotation(self._anim_move, self.cube.size)
            A = rot_axis(axis, -(1.0 - self._anim_t) * quarters * math.pi / 2)
            anim_axis, anim_layers = axis, layers
        items = []
        self._hits = []
        # The whole cube is 3 units wide at either size.
        edge = 3 / self.cube.size
        # cubie centre per unit of position
        spacing = edge * (self.cube.size - 1) / (2 * LAYERS[self.cube.size][-1])
        for ci, c in enumerate(self.cube.cubies):
            turning = A is not None and c.pos[anim_axis] in anim_layers
            sticker_normals = {n: col for n, col in c.stickers}
            for e in [u for u in UNITS] + [tuple(-x for x in u) for u in UNITS]:
                ax = next(i for i in range(3) if e[i])
                t1, t2 = [UNITS[i] for i in range(3) if i != ax]

                def corner(a, b, h, lift=0.0):
                    local = tuple(edge * ((0.5 + lift) * e[i] + a * h * t1[i] + b * h * t2[i]) for i in range(3))
                    w = fmul(c.rot, local)
                    w = tuple(spacing * c.pos[i] + w[i] for i in range(3))
                    if turning:
                        w = fmul(A, w)
                    return fmul(V, w)

                nw = fmul(c.rot, e)
                nv = fmul(V, fmul(A, nw) if turning else nw)
                cv = corner(0, 0, 0)
                if sum(nv[i] * ((0, 0, CAMERA_DIST)[i] - cv[i]) for i in range(3)) <= 0:
                    continue
                for h, colour, lift, key in ((0.5, None, 0.0, "body"), (0.43, sticker_normals.get(e), 0.01, "sticker")):
                    if key == "sticker" and colour is None:
                        continue
                    pts = [corner(a, b, h, lift) for a, b in ((-1, -1), (1, -1), (1, 1), (-1, 1))]
                    poly = QPolygonF([self._project(p, f) for p in pts])
                    depth = cv[2] + (0.001 if key == "sticker" else 0.0)
                    hit = (ci, tuple(int(x) for x in mat_vec(c.rot, e)), c.pos) if key == "sticker" else None
                    items.append((depth, poly, STICKER_COLORS[colour] if colour else BODY, hit))
        items.sort(key=lambda it: it[0])
        return items, V

    # -- painting ------------------------------------------------------------
    def paintEvent(self, _event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.fillRect(self.rect(), QColor("#2b2f36"))
        items, _ = self._build()
        p.setPen(QPen(QColor("#050505"), 1))
        for _, poly, colour, hit in items:
            p.setBrush(colour)
            p.drawPolygon(poly)
            if hit is not None:
                self._hits.append((poly, hit))

    # -- input ---------------------------------------------------------------
    def _hit_at(self, pt):
        for poly, hit in reversed(self._hits):  # topmost first
            if poly.containsPoint(pt, Qt.OddEvenFill):
                return hit
        return None

    def mousePressEvent(self, ev):
        self.setFocus()
        self._press = self._last = ev.position()
        self._press_hit = None
        self._drag_mode = "orbit"
        if ev.button() == Qt.LeftButton and not self.animating:
            self._press_hit = self._hit_at(ev.position())
            if self._press_hit:
                self._drag_mode = "layer"

    def mouseMoveEvent(self, ev):
        pos = ev.position()
        if self._drag_mode == "orbit":
            d = pos - self._last
            self.yaw += d.x() * 0.5
            self.pitch = max(-89.0, min(89.0, self.pitch + d.y() * 0.5))
            self.update()
        elif self._drag_mode == "layer":
            d = pos - self._press
            if math.hypot(d.x(), d.y()) > 14:
                self._drag_mode = None
                move = self._layer_move(d)
                if move:
                    self.userMove.emit(move)
        self._last = pos

    def mouseReleaseEvent(self, _ev):
        self._drag_mode = None

    def wheelEvent(self, ev):
        self.zoom = max(0.4, min(2.0, self.zoom * (1.1 if ev.angleDelta().y() > 0 else 1 / 1.1)))
        self.update()

    def _layer_move(self, d):
        _, n, pos = self._press_hit
        V = self._view_matrix()
        best, best_score = None, 0.0
        for u in UNITS:
            if any(u[i] and n[i] for i in range(3)):
                continue  # skip the face's own normal axis
            for sgn in (1, -1):
                t = tuple(sgn * x for x in u)
                tv = fmul(V, t)
                score = d.x() * tv[0] + d.y() * -tv[1]
                if best is None or score > best_score:
                    best, best_score = t, score
        c = cross(n, best)
        axis = next(i for i in range(3) if c[i])
        return move_for(axis, pos[axis], c[axis], self.cube.size)

    def keyPressEvent(self, ev):
        for letter in FACES + SLICES + ROTATIONS:
            if ev.key() == getattr(Qt, "Key_" + letter.upper()) and not self.animating:
                symbol = letter
                if self.cube.size == 4 and letter in FACES:
                    if ev.modifiers() & Qt.ControlModifier:
                        symbol = letter + "w"
                    elif ev.modifiers() & Qt.AltModifier:
                        symbol = "2" + letter
                prime = bool(ev.modifiers() & Qt.ShiftModifier)
                move = Move(symbol, -1 if prime else 1)
                if self.cube.supports(move):
                    self.userMove.emit(move)
                    return
        super().keyPressEvent(ev)
