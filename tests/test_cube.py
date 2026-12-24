import random

import pytest

from cube.history import Session
from cube.model import LAYERS, Cube, move_for, move_rotation, symbols
from cube.notation import Move, parse, format_moves


def run(text):
    c = Cube()
    c.apply_all(parse(text))
    return c


def test_parse_and_format():
    assert format_moves(parse("R U R' U' F2 M x'")) == "R U R' U' F2 M x'"
    assert parse("R2'") == [Move("R", 2)]
    with pytest.raises(ValueError):
        parse("Q")


@pytest.mark.parametrize("f", "UDLRFBMESxyz")
def test_four_turns_identity_and_inverse(f):
    assert run(f"{f} {f} {f} {f}").is_solved()
    assert run(f"{f} {f}'").is_solved()
    assert run(f"{f}2").facelets() == run(f"{f} {f}").facelets()
    assert run(f"{f}'").facelets() == run(f"{f} {f} {f}").facelets()


def test_sexy_move_period_six():
    assert run("R U R' U' " * 6).is_solved()
    assert not run("R U R' U' " * 5).is_solved()


def test_U_turn_clockwise_from_above():
    # After U, the front-row top stickers show the colour that was on the right face.
    g = run("U").facelets()
    assert g["F"][0] == ["R"] * 3
    assert g["R"][0] == ["B"] * 3
    assert g["U"] == [["U"] * 3] * 3


def test_other_faces_clockwise():
    assert run("R").facelets()["F"][0][2] == "D"   # R carries front-right up... D->F
    assert run("F").facelets()["R"][0][0] == "U"   # F: U -> R
    assert run("L").facelets()["F"][0][0] == "U"   # L: U -> F
    assert run("D").facelets()["F"][2] == ["L"] * 3
    assert run("B").facelets()["R"][0][2] == "D"   # B: D -> R... viewed from back


def test_slices_follow_faces():
    assert run("M").facelets()["F"][1][1] == "U"   # M like L: U -> F
    assert run("x").facelets() == run("R M' L'").facelets()
    assert run("y").facelets() == run("U E' D'").facelets()
    assert run("z").facelets() == run("F S B'").facelets()


def test_facelets_counts():
    random.seed(1)
    c = Cube()
    c.apply_all(Move(random.choice("UDLRFB"), random.choice((1, -1, 2))) for _ in range(50))
    flat = [s for g in c.facelets().values() for r in g for s in r]
    assert len(flat) == 54 and all(flat.count(f) == 9 for f in "UDLRFB")


def test_session_rewind_replay():
    s = Session()
    for m in parse("R U R' U' F"):
        s.perform(m)
    final = s.cube.facelets()
    s.step_back()
    s.step_back()
    assert s.cursor == 3
    s.perform(Move("L"))  # truncates the tail
    assert len(s.moves) == 4
    s.goto(0)
    assert s.cube.is_solved()
    s.goto(5 if False else 4)
    assert s.cursor == 4
    s2 = Session()
    for m in parse("R U R' U' F"):
        s2.perform(m)
    assert s2.cube.facelets() == final


def test_undoing_move_cancels_both():
    s = Session()
    for m in parse("R U"):
        s.perform(m)
    assert s.perform(Move("U", -1)) is False
    assert s.moves == [Move("R")] and s.cursor == 1
    assert s.cube.facelets() == run("R").facelets()
    s.perform(Move("R", -1))
    assert s.moves == [] and s.cube.is_solved()
    s.perform(Move("F", 2))
    s.perform(Move("F", 2))
    assert s.moves == [] and s.cube.is_solved()


def run2(text):
    c = Cube(2)
    c.apply_all(parse(text))
    return c


def test_2x2_has_24_stickers():
    c = Cube(2)
    assert len(c.cubies) == 8 and len(list(c.stickers())) == 24 and c.is_solved()


@pytest.mark.parametrize("f", "UDLRFBxyz")
def test_2x2_turns_match_3x3_corners(f):
    for text in (f, f"{f}'", f"{f}2", f"R U {f}"):
        big = run(text).facelets()
        corners = {face: [[g[0][0], g[0][2]], [g[2][0], g[2][2]]] for face, g in big.items()}
        assert run2(text).facelets() == corners


def test_2x2_rejects_slices_without_losing_history():
    s = Session(2)
    s.perform(Move("R"))
    s.perform(Move("U"))
    s.step_back()
    with pytest.raises(ValueError):
        s.perform(Move("M"))
    assert s.moves == [Move("R"), Move("U")] and s.cursor == 1


def test_unsupported_size():
    with pytest.raises(ValueError):
        Cube(5)


def run4(text):
    c = Cube(4)
    c.apply_all(parse(text))
    return c


def test_4x4_has_96_stickers():
    c = Cube(4)
    assert len(c.cubies) == 56 and len(list(c.stickers())) == 96 and c.is_solved()


def test_4x4_notation_round_trip():
    text = "Rw U2 2R' Fw2 x"
    assert format_moves(parse(text)) == text
    for bad in ("2Rw", "3R", "Mw"):
        with pytest.raises(ValueError):
            parse(bad)


@pytest.mark.parametrize("f", [m for m in symbols(4)])
def test_4x4_turns_identity(f):
    assert run4(f"{f} {f} {f} {f}").is_solved()
    assert run4(f"{f} {f}'").is_solved()


@pytest.mark.parametrize("f", "UDLRFB")
def test_4x4_layers(f):
    assert run4(f"{f}w").facelets() == run4(f"{f} 2{f}").facelets()
    grids = run4(f"2{f}").facelets()
    assert grids[f] == [[f] * 4] * 4  # an inner layer leaves its face alone
    assert not run4(f"2{f}").is_solved()


def test_4x4_rotations_are_all_layers():
    for rotation, a, b in (("x", "R", "L"), ("y", "U", "D"), ("z", "F", "B")):
        assert run4(f"R U F {rotation}").facelets() == run4(f"R U F {a}w {b}w'").facelets()


@pytest.mark.parametrize("f", "UDLRFBxyz")
def test_4x4_outer_turns_match_3x3(f):
    big = run4(f"R U {f}").facelets()
    small = run(f"R U {f}").facelets()
    for face, grid in big.items():
        assert [[grid[r][c] for c in (0, 3)] for r in (0, 3)] == [[small[face][r][c] for c in (0, 2)] for r in (0, 2)]


@pytest.mark.parametrize("size", [2, 3, 4])
def test_every_single_layer_turn_can_be_dragged(size):
    for axis in range(3):
        for layer in LAYERS[size]:
            for quarters in (1, -1):
                move = move_for(axis, layer, quarters, size)
                assert move_rotation(move, size) == (axis, (layer,), quarters)


@pytest.mark.parametrize("size,move", [(2, "M"), (2, "Rw"), (3, "2R"), (3, "Rw"), (4, "M")])
def test_moves_that_do_not_fit_the_size(size, move):
    with pytest.raises(ValueError):
        Cube(size).apply(parse(move)[0])
