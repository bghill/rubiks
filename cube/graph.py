"""Planar layout of the sticker graph. Pure geometry, no Qt.

There is one circle per layer: for each axis, two concentric circles on a 2x2,
three on a 3x3 and four on a 4x4.
Every sticker position lies in two layers, so it is drawn where those two circles
cross. Two circles cross twice, giving the two opposite faces. A turn carries the
stickers of a layer along its circle. Coordinates are unitless with y up.
"""
from __future__ import annotations

import math
from functools import lru_cache

from .model import FACE_NORMALS, LAYERS, Vec, mat_vec, move_rotation, quarter_matrix
from .notation import Move

Point = tuple[float, float]
Slot = tuple[Vec, Vec]  # (cubie position, sticker normal)

# Centre of each axis's circles (x, y, z), and the radius for each layer by cube size.
CENTERS: tuple[Point, ...] = tuple(
    (math.cos(math.radians(a)), math.sin(math.radians(a))) for a in (330, 90, 210)
)
# A 2x2 and 4x4 have no layer 0, but that radius still marks the middle of their clusters.
# Its two rings sit closer together so that each face reads as one cluster.
RADII = {
    3: {1: 1.3, 0: 1.6, -1: 1.9},
    2: {1: 1.45, 0: 1.6, -1: 1.75},
    4: {3: 1.3, 1: 1.5, 0: 1.6, -1: 1.7, -3: 1.9},
}


def _axis_of(normal: Vec) -> int:
    return next(i for i in range(3) if normal[i])


def _position(size: int, pos: Vec, normal: Vec) -> Point:
    face_axis = _axis_of(normal)
    a, b = (i for i in range(3) if i != face_axis)
    (ax, ay), (bx, by) = CENTERS[a], CENTERS[b]
    ra, rb = RADII[size][pos[a]], RADII[size][pos[b]]
    d = math.hypot(bx - ax, by - ay)
    along = (ra * ra - rb * rb + d * d) / (2 * d)
    across = math.sqrt(ra * ra - along * along)
    ux, uy = (bx - ax) / d, (by - ay) / d
    crossings = [(ax + along * ux - s * across * uy, ay + along * uy + s * across * ux) for s in (1, -1)]
    # A positive face takes the crossing nearer its own axis's centre.
    pick = min if normal[face_axis] > 0 else max
    return pick(crossings, key=lambda p: math.dist(p, CENTERS[face_axis]))


def _all_slots(size: int) -> list[Slot]:
    slots = []
    for n in FACE_NORMALS.values():
        for u in LAYERS[size]:
            for v in LAYERS[size]:
                free = iter((u, v))
                slots.append((tuple(c * LAYERS[size][-1] if c else next(free) for c in n), n))
    return slots


@lru_cache(maxsize=None)
def positions(size: int) -> dict[Slot, Point]:
    """Where each sticker position of a size x size cube is drawn."""
    return {slot: _position(size, *slot) for slot in _all_slots(size)}


def face_center(size: int, normal: Vec) -> Point:
    """Middle of a face's cluster (the centre sticker's position on a 3x3)."""
    return _position(size, normal, normal)


def _turn(slot: Slot, axis: int, quarters: int) -> Slot:
    r = quarter_matrix(axis, quarters)
    return mat_vec(r, slot[0]), mat_vec(r, slot[1])


def _angle(p: Point, center: Point) -> float:
    return math.atan2(p[1] - center[1], p[0] - center[0])


@lru_cache(maxsize=None)
def _track(size: int, axis: int, layer: int, on_face: bool) -> tuple[Point, int]:
    """(centre, direction) of travel for a +1 quarter turn; direction +1 is anticlockwise.

    Stickers either follow the layer's ring (12 positions) or, when they are on the
    turning face itself, circle that face's centre (8 positions). A 2x2 has 8 and 4, a 4x4 16 and 16.
    """
    points = positions(size)
    center = CENTERS[axis]
    if on_face:
        unit = tuple((1 if layer > 0 else -1) if i == axis else 0 for i in range(3))
        center = face_center(size, unit)
    slots = [
        s for s in points
        if s[0][axis] == layer and bool(s[1][axis]) == on_face and points[s] != center
    ]
    slots.sort(key=lambda s: _angle(points[s], center))
    step = slots.index(_turn(slots[0], axis, 1))
    return center, 1 if step <= len(slots) / 2 else -1


def moving_position(size: int, slot: Slot, move: Move, t: float) -> Point:
    """Where to draw the sticker that ends up in `slot`, a fraction t through `move`."""
    axis, layers, quarters = move_rotation(move, size)
    pos, normal = slot
    points = positions(size)
    if t >= 1 or pos[axis] not in layers:
        return points[slot]
    on_face = bool(normal[axis])
    if on_face and sum(map(abs, pos)) == 1:  # a face centre spins in place
        return points[slot]
    center, direction = _track(size, axis, pos[axis], on_face)
    step = 1 if quarters > 0 else -1
    remaining = (1 - max(t, 0.0)) * abs(quarters)
    whole = min(int(remaining), abs(quarters) - 1)
    end = _turn(slot, axis, -step * whole)
    start = _turn(end, axis, -step)
    f = 1 - (remaining - whole)  # progress from start to end
    p0, p1 = points[start], points[end]
    way = direction * step
    a0 = _angle(p0, center)
    sweep = (way * (_angle(p1, center) - a0)) % math.tau
    angle = a0 + way * sweep * f
    radius = math.dist(p0, center) * (1 - f) + math.dist(p1, center) * f
    return center[0] + radius * math.cos(angle), center[1] + radius * math.sin(angle)
