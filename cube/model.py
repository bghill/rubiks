"""Cube state. Pure logic, no Qt.

Coordinates: x = right, y = up, z = towards the viewer (front). Each of the 26
cubies of a 3x3 (8 of a 2x2) has an integer position in {-1,0,1}^3 ({-1,1}^3) and an integer rotation matrix.
Each sticker is a (home normal, colour) pair carried by its cubie.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .notation import Move, SLICES

Vec = tuple[int, int, int]
Mat = tuple[Vec, Vec, Vec]

# Supported cube sizes and the coordinate each of their layers sits at.
LAYERS: dict[int, tuple[int, ...]] = {2: (-1, 1), 3: (-1, 0, 1)}

IDENTITY: Mat = ((1, 0, 0), (0, 1, 0), (0, 0, 1))

# Outward normal of each face and the colour (named by the face it starts on).
FACE_NORMALS: dict[str, Vec] = {
    "U": (0, 1, 0), "D": (0, -1, 0),
    "R": (1, 0, 0), "L": (-1, 0, 0),
    "F": (0, 0, 1), "B": (0, 0, -1),
}
NORMAL_TO_FACE = {v: k for k, v in FACE_NORMALS.items()}

# symbol -> (axis index, layer or None for the whole cube, quarter turns about the
# +axis per clockwise move). A clockwise turn is -90 degrees about the outward normal.
MOVE_SPEC: dict[str, tuple[int, int | None, int]] = {
    "U": (1, 1, -1), "D": (1, -1, 1),
    "R": (0, 1, -1), "L": (0, -1, 1),
    "F": (2, 1, -1), "B": (2, -1, 1),
    "M": (0, 0, 1), "E": (1, 0, 1), "S": (2, 0, -1),
    "x": (0, None, -1), "y": (1, None, -1), "z": (2, None, -1),
}


def mat_vec(m: Mat, v: Vec) -> Vec:
    return tuple(sum(m[i][j] * v[j] for j in range(3)) for i in range(3))  # type: ignore[return-value]


def mat_mul(a: Mat, b: Mat) -> Mat:
    return tuple(  # type: ignore[return-value]
        tuple(sum(a[i][k] * b[k][j] for k in range(3)) for j in range(3)) for i in range(3)
    )


def quarter_matrix(axis: int, quarters: int) -> Mat:
    """Rotation by quarters*90 degrees (right-handed) about the +axis."""
    base: Mat
    if axis == 0:
        base = ((1, 0, 0), (0, 0, -1), (0, 1, 0))
    elif axis == 1:
        base = ((0, 0, 1), (0, 1, 0), (-1, 0, 0))
    else:
        base = ((0, -1, 0), (1, 0, 0), (0, 0, 1))
    m = IDENTITY
    for _ in range(quarters % 4):
        m = mat_mul(base, m)
    return m


def move_rotation(move: Move) -> tuple[int, int | None, int]:
    """Return (axis, layer, signed quarter turns about +axis) for a move."""
    axis, layer, sign = MOVE_SPEC[move.face]
    return axis, layer, sign * move.power


@dataclass
class Cubie:
    home: Vec
    pos: Vec
    rot: Mat = IDENTITY
    # (home normal, colour letter)
    stickers: list[tuple[Vec, str]] = field(default_factory=list)

    def in_layer(self, axis: int, layer: int | None) -> bool:
        return layer is None or self.pos[axis] == layer


class Cube:
    def __init__(self, size: int = 3):
        if size not in LAYERS:
            raise ValueError(f"unsupported cube size: {size!r}")
        self.size = size
        self.cubies: list[Cubie] = []
        for x in LAYERS[size]:
            for y in LAYERS[size]:
                for z in LAYERS[size]:
                    if (x, y, z) == (0, 0, 0):
                        continue
                    c = Cubie((x, y, z), (x, y, z))
                    for n in FACE_NORMALS.values():
                        # a sticker exists where the cubie lies on that outer face
                        if sum(a * b for a, b in zip(n, c.home)) == 1:
                            c.stickers.append((n, NORMAL_TO_FACE[n]))
                    self.cubies.append(c)

    def reset(self) -> None:
        for c in self.cubies:
            c.pos, c.rot = c.home, IDENTITY

    def copy(self) -> "Cube":
        new = Cube(self.size)
        for a, b in zip(self.cubies, new.cubies):
            b.pos, b.rot = a.pos, a.rot
        return new

    def layer_cubies(self, move: Move) -> list[Cubie]:
        axis, layer, _ = move_rotation(move)
        return [c for c in self.cubies if c.in_layer(axis, layer)]

    def supports(self, move: Move) -> bool:
        """A 2x2 has no middle layers, so no slice moves."""
        return self.size == 3 or move.face not in SLICES

    def check(self, move: Move) -> None:
        if not self.supports(move):
            raise ValueError(f"{move} is not possible on a {self.size}x{self.size} cube")

    def apply(self, move: Move) -> None:
        self.check(move)
        axis, layer, quarters = move_rotation(move)
        r = quarter_matrix(axis, quarters)
        for c in self.cubies:
            if c.in_layer(axis, layer):
                c.pos = mat_vec(r, c.pos)
                c.rot = mat_mul(r, c.rot)

    def apply_all(self, moves) -> None:
        for m in moves:
            self.apply(m)

    def stickers(self):
        """Yield (position, current normal, colour) for all 54 stickers."""
        for c in self.cubies:
            for n, colour in c.stickers:
                yield c.pos, mat_vec(c.rot, n), colour

    def facelets(self) -> dict[str, list[list[str]]]:
        """size x size grids of colour letters per face, oriented as in a standard cross net."""
        n_cells = self.size
        grids = {f: [[""] * n_cells for _ in range(n_cells)] for f in FACE_NORMALS}

        def index(v: int) -> int:  # coordinate -1..1 to row or column number
            return (v + 1) * (n_cells - 1) // 2

        for (x, y, z), n, colour in self.stickers():
            face = NORMAL_TO_FACE[n]
            if face == "U":   row, col = z, x
            elif face == "D": row, col = -z, x
            elif face == "F": row, col = -y, x
            elif face == "B": row, col = -y, -x
            elif face == "R": row, col = -y, -z
            else:             row, col = -y, z
            grids[face][index(row)][index(col)] = colour
        return grids

    def is_solved(self) -> bool:
        return all(len({s for row in g for s in row}) == 1 for g in self.facelets().values())


def move_for(axis: int, layer: int, quarters: int) -> Move | None:
    """Find the face/slice move that turns `layer` about +axis by `quarters` (+1/-1)."""
    for symbol, (a, lay, sign) in MOVE_SPEC.items():
        if lay is None or a != axis or lay != layer:
            continue
        for power in (1, -1):
            if sign * power == quarters:
                return Move(symbol, power)
    return None
