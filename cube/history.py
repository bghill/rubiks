"""A cube plus its recorded move list with a cursor for rewind/replay."""
from __future__ import annotations

from .model import Cube
from .notation import Move


class Session:
    """Owns the cube and the move list. cursor = number of moves currently applied."""

    def __init__(self, size: int = 3):
        self.cube = Cube(size)
        self.moves: list[Move] = []
        self.cursor = 0

    # -- queries
    @property
    def can_back(self) -> bool:
        return self.cursor > 0

    @property
    def can_forward(self) -> bool:
        return self.cursor < len(self.moves)

    # -- recording
    def perform(self, move: Move) -> bool:
        """Apply a new move at the cursor; any redo tail is discarded.

        If the move undoes the previous move, that move is removed from the list
        instead of recording the new one. Returns True if the move was recorded.
        """
        self.cube.check(move)  # before the move list is touched
        del self.moves[self.cursor:]
        if self.moves and self.moves[-1].inverse == move:
            self.moves.pop()
            self.cursor -= 1
            self.cube.apply(move)
            return False
        self.moves.append(move)
        self.cursor += 1
        self.cube.apply(move)
        return True

    # -- navigation; each returns the move that was applied to the cube (or None)
    def step_back(self) -> Move | None:
        if not self.can_back:
            return None
        self.cursor -= 1
        undone = self.moves[self.cursor].inverse
        self.cube.apply(undone)
        return undone

    def step_forward(self) -> Move | None:
        if not self.can_forward:
            return None
        move = self.moves[self.cursor]
        self.cursor += 1
        self.cube.apply(move)
        return move

    def goto(self, index: int) -> None:
        """Jump to a state with `index` moves applied (no animation)."""
        index = max(0, min(index, len(self.moves)))
        self.cube.reset()
        self.cube.apply_all(self.moves[:index])
        self.cursor = index

    def rewind(self) -> None:
        self.goto(0)

    def clear(self) -> None:
        """Forget all moves and return to the solved cube."""
        self.moves.clear()
        self.cursor = 0
        self.cube.reset()
