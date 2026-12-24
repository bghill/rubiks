"""Cube state. Pure logic, no Qt.

Coordinates: x = right, y = up, z = towards the viewer (front). Each cubie on the
surface has an integer position, with the values along each axis listed in LAYERS,
and an integer rotation matrix. Each sticker is a (home normal, colour) pair
carried by its cubie.
"""
from __future__ import annotations

from dataclasses import dataclass, field

from .notation import FACES, INNER, ROTATIONS, SLICES, WIDE, Move

Vec = tuple[int, int, int]
Mat = tuple[Vec, Vec, Vec]

# Supported cube sizes and the coordinate each of their layers sits at.
LAYERS: dict[int, tuple[int, ...]] = {2: (-1, 1), 3: (-1, 0, 1), 4: (-3, -1, 1, 3)}

IDENTITY: Mat = ((1, 0, 0), (0, 1, 0), (0, 0, 1))

# Outward normal of each face and the colour (named by the face it starts on).
FACE_NORMALS: dict[str, Vec] = {
    "U": (0, 1, 0), "D": (0, -1, 0),
    "R": (1, 0, 0), "L": (-1, 0, 0),
    "F": (0, 0, 1), "B": (0, 0, -1),
}
NORMAL_TO_FACE = {v: k for k, v in FACE_NORMALS.items()}

# face -> (axis index, side of that axis, quarter turns about the +axis per clockwise
# move). A clockwise turn is -90 degrees about the outward normal.
FACE_SPEC: dict[str, tuple[int, int, int]] = {
    "U": (1, 1, -1), "D": (1, -1, 1),
    "R": (0, 1, -1), "L": (0, -1, 1),
    "F": (2, 1, -1), "B": (2, -1, 1),
}
# Slices and rotations turn the way the named face does.
FOLLOWS = {"M": "L", "E": "D", "S": "F", "x": "R", "y": "U", "z": "F"}


def symbols(size: int) -> tuple[str, ...]:
    """The move symbols that exist on a size x size cube."""
    extra = {2: (), 3: tuple(SLICES), 4: WIDE + INNER}[size]
    return (*FACES, *extra, *ROTATIONS)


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


def move_rotation(move: Move, size: int = 3) -> tuple[int, tuple[int, ...], int]:
    """Return (axis, turning layers, signed quarter turns about +axis) for a move."""
    name = move.face
    if name not in symbols(size):
        raise ValueError(f"{move} is not possible on a {size}x{size} cube")
    face = FOLLOWS.get(name) or next(c for c in name if c in FACE_SPEC)
    axis, side, sign = FACE_SPEC[face]
    outer = LAYERS[size][-1]
    if name in ROTATIONS:
        layers = LAYERS[size]
    elif name in SLICES:
        layers = (0,)
    elif name in INNER:
        layers = (side * (outer - 2),)
    elif name in WIDE:
        layers = (side * outer, side * (outer - 2))
    else:
        layers = (side * outer,)
    return axis, layers, sign * move.power


@dataclass
class Cubie:
    home: Vec
    pos: Vec
    rot: Mat = IDENTITY
    # (home normal, colour letter)
    stickers: list[tuple[Vec, str]] = field(default_factory=list)

    def in_layers(self, axis: int, layers: tuple[int, ...]) -> bool:
        return self.pos[axis] in layers


class Cube:
    def __init__(self, size: int = 3):
        if size not in LAYERS:
            raise ValueError(f"unsupported cube size: {size!r}")
        self.size = size
        self.cubies: list[Cubie] = []
        for x in LAYERS[size]:
            for y in LAYERS[size]:
                for z in LAYERS[size]:
                    if max(abs(x), abs(y), abs(z)) != LAYERS[size][-1]:
                        continue  # inside the cube
                    c = Cubie((x, y, z), (x, y, z))
                    for n in FACE_NORMALS.values():
                        # a sticker exists where the cubie lies on that outer face
                        if sum(a * b for a, b in zip(n, c.home)) == LAYERS[size][-1]:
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
        axis, layers, _ = move_rotation(move, self.size)
        return [c for c in self.cubies if c.in_layers(axis, layers)]

    def supports(self, move: Move) -> bool:
        """Slices need a 3x3; wide and inner-layer moves need a 4x4."""
        return move.face in symbols(self.size)

    def check(self, move: Move) -> None:
        move_rotation(move, self.size)  # raises ValueError if unsupported

    def apply(self, move: Move) -> None:
        axis, layers, quarters = move_rotation(move, self.size)
        r = quarter_matrix(axis, quarters)
        for c in self.cubies:
            if c.in_layers(axis, layers):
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

        outer = LAYERS[n_cells][-1]

        def index(v: int) -> int:  # coordinate to row or column number
            return (v + outer) * (n_cells - 1) // (2 * outer)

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


def move_for(axis: int, layer: int, quarters: int, size: int = 3) -> Move | None:
    """Find the move that turns just `layer` about +axis by `quarters` (+1/-1)."""
    for symbol in symbols(size):
        for power in (1, -1):
            move = Move(symbol, power)
            if move_rotation(move, size) == (axis, (layer,), quarters):
                return move
    return None
