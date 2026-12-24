import math

import pytest

from cube.graph import CENTERS, POSITIONS, RADII, moving_position
from cube.model import FACE_NORMALS, Cube, mat_vec, move_rotation, quarter_matrix
from cube.notation import Move

MOVES = [Move(f, p) for f in "UDLRFBMESxyz" for p in (1, -1, 2)]


def before(slot, move):
    """The slot a sticker occupied before `move` brought it to `slot`."""
    axis, layer, quarters = move_rotation(move)
    if layer is not None and slot[0][axis] != layer:
        return slot
    r = quarter_matrix(axis, -quarters)
    return mat_vec(r, slot[0]), mat_vec(r, slot[1])


def test_layout_matches_cube():
    assert set(POSITIONS) == {(pos, n) for pos, n, _ in Cube().stickers()}
    points = list(POSITIONS.values())
    assert min(math.dist(a, b) for i, a in enumerate(points) for b in points[i + 1:]) > 0.25


def test_every_sticker_is_on_its_two_rings():
    for (pos, normal), point in POSITIONS.items():
        for axis in range(3):
            if not normal[axis]:
                assert math.dist(point, CENTERS[axis]) == pytest.approx(RADII[pos[axis]])


def test_faces_are_clusters():
    for normal in FACE_NORMALS.values():
        center = POSITIONS[normal, normal]
        for (_, n), point in POSITIONS.items():
            own = math.dist(point, center)
            if n == normal:
                assert all(own < math.dist(point, POSITIONS[o, o]) for o in FACE_NORMALS.values() if o != normal)


@pytest.mark.parametrize("move", MOVES, ids=str)
def test_animation_runs_from_old_slot_to_new(move):
    for slot in POSITIONS:
        assert moving_position(slot, move, 0.0) == pytest.approx(POSITIONS[before(slot, move)])
        assert moving_position(slot, move, 1.0) == pytest.approx(POSITIONS[slot])
        path = [moving_position(slot, move, i / 100) for i in range(101)]
        assert max(math.dist(a, b) for a, b in zip(path, path[1:])) < 0.2  # no jumps


@pytest.mark.parametrize("face", "UDLRFB")
def test_clockwise_turn_looks_clockwise(face):
    """Stickers on the turning face circle its centre clockwise, as in real life."""
    normal = FACE_NORMALS[face]
    cx, cy = POSITIONS[normal, normal]
    for slot in POSITIONS:
        if slot[1] == normal and slot[0] != normal:
            (ax, ay), (bx, by) = (moving_position(slot, Move(face), t) for t in (0.0, 0.1))
            assert (ax - cx) * (by - cy) - (ay - cy) * (bx - cx) < 0
