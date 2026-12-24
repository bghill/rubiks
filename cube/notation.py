"""Singmaster notation: parsing, formatting and the reference table data."""
from __future__ import annotations

import re
from dataclasses import dataclass

FACES = "UDLRFB"
SLICES = "MES"
ROTATIONS = "xyz"
# 4x4 only: "Rw" turns the two layers on a side together, "2R" just the inner one.
WIDE = tuple(f + "w" for f in FACES)
INNER = tuple("2" + f for f in FACES)
ALL_SYMBOLS = (*FACES, *SLICES, *ROTATIONS, *WIDE, *INNER)

_TOKEN = re.compile(r"(2[UDLRFB]|[UDLRFB]w?|[MESxyz])(2'|'2|2|')?")


@dataclass(frozen=True)
class Move:
    """A single move. power: 1 = clockwise quarter, -1 = counter-clockwise, 2 = half."""

    face: str
    power: int = 1

    def __post_init__(self):
        if self.face not in ALL_SYMBOLS or self.power not in (1, -1, 2):
            raise ValueError(f"invalid move: {self.face!r}, {self.power!r}")

    def __str__(self) -> str:
        return self.face + {1: "", -1: "'", 2: "2"}[self.power]

    @property
    def inverse(self) -> "Move":
        return Move(self.face, self.power if self.power == 2 else -self.power)


def parse(text: str) -> list[Move]:
    """Parse a whitespace-separated sequence such as "R U R' U' F2". Raises ValueError."""
    moves: list[Move] = []
    for token in text.replace(",", " ").split():
        m = _TOKEN.fullmatch(token)
        if not m:
            raise ValueError(f"unrecognised move: {token!r}")
        suffix = m.group(2)
        power = 1 if not suffix else (-1 if suffix == "'" else 2)
        moves.append(Move(m.group(1), power))
    return moves


def format_moves(moves) -> str:
    return " ".join(str(m) for m in moves)


# (symbol, name, description) rows for the on-screen reference table.
NOTATION_TABLE = [
    ("U", "Up", "Turn the top face clockwise a quarter turn (as seen looking at that face)"),
    ("D", "Down", "Turn the bottom face clockwise a quarter turn"),
    ("L", "Left", "Turn the left face clockwise a quarter turn"),
    ("R", "Right", "Turn the right face clockwise a quarter turn"),
    ("F", "Front", "Turn the front face clockwise a quarter turn"),
    ("B", "Back", "Turn the back face clockwise a quarter turn"),
    ("X'", "Prime", "A letter followed by ' turns that face counter-clockwise (e.g. R')"),
    ("X2", "Double", "A letter followed by 2 turns that face a half turn (e.g. R2)"),
    ("M", "Middle", "Middle slice between L and R; turns in the direction of L"),
    ("E", "Equator", "Middle slice between U and D; turns in the direction of D"),
    ("S", "Standing", "Middle slice between F and B; turns in the direction of F"),
    ("x", "Rotate x", "Rotate the whole cube like R"),
    ("y", "Rotate y", "Rotate the whole cube like U"),
    ("z", "Rotate z", "Rotate the whole cube like F"),
]

# Extra rows for the 4x4.
BIG_CUBE_TABLE = [
    ("Xw", "Wide", "A letter followed by w turns that face and the layer behind it together (e.g. Rw)"),
    ("2X", "Inner", "2 before a letter turns only the second layer in from that face (e.g. 2R)"),
]
