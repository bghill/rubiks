import math

import pytest

from cube.graph import CENTERS, RADII, face_center, moving_position, positions
from cube.model import FACE_NORMALS, Cube, mat_vec, move_rotation, quarter_matrix
from cube.notation import ALL_SYMBOLS, Move

MOVES = [Move(f, p) for f in ALL_SYMBOLS for p in (1, -1, 2)]


def before(size, slot, move):
    """The slot a sticker occupied before `move` brought it to `slot`."""
    axis, layers, quarters = move_rotation(move, size)
    if slot[0][axis] not in layers:
        return slot
    r = quarter_matrix(axis, -quarters)
    return mat_vec(r, slot[0]), mat_vec(r, slot[1])


def moves_for(size):
    return [m for m in MOVES if Cube(size).supports(m)]


@pytest.mark.parametrize("size", [2, 3, 4])
def test_layout_matches_cube(size):
    assert set(positions(size)) == {(pos, n) for pos, n, _ in Cube(size).stickers()}
    points = list(positions(size).values())
    assert min(math.dist(a, b) for i, a in enumerate(points) for b in points[i + 1:]) > (0.18 if size == 4 else 0.25)


@pytest.mark.parametrize("size", [2, 3, 4])
def test_every_sticker_is_on_its_two_rings(size):
    for (pos, normal), point in positions(size).items():
        for axis in range(3):
            if not normal[axis]:
                assert math.dist(point, CENTERS[axis]) == pytest.approx(RADII[size][pos[axis]])


@pytest.mark.parametrize("size", [2, 3, 4])
def test_faces_are_clusters(size):
    for (_, normal), point in positions(size).items():
        own = math.dist(point, face_center(size, normal))
        assert all(own < math.dist(point, face_center(size, o)) for o in FACE_NORMALS.values() if o != normal)


@pytest.mark.parametrize("size,move", [(s, m) for s in (2, 3, 4) for m in moves_for(s)], ids=str)
def test_animation_runs_from_old_slot_to_new(size, move):
    points = positions(size)
    for slot in points:
        assert moving_position(size, slot, move, 0.0) == pytest.approx(points[before(size, slot, move)])
        assert moving_position(size, slot, move, 1.0) == pytest.approx(points[slot])
        path = [moving_position(size, slot, move, i / 100) for i in range(101)]
        assert max(math.dist(a, b) for a, b in zip(path, path[1:])) < 0.2  # no jumps


@pytest.mark.parametrize("size", [2, 3, 4])
@pytest.mark.parametrize("face", "UDLRFB")
def test_clockwise_turn_looks_clockwise(size, face):
    """Stickers on the turning face circle its centre clockwise, as in real life."""
    normal = FACE_NORMALS[face]
    cx, cy = face_center(size, normal)
    for slot in positions(size):
        if slot[1] == normal and slot[0] != normal:
            (ax, ay), (bx, by) = (moving_position(size, slot, Move(face), t) for t in (0.0, 0.1))
            assert (ax - cx) * (by - cy) - (ay - cy) * (bx - cx) < 0
