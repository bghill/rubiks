# Rubik's Cube Visualizer

A small desktop app for thinking about Rubik's Cubes, built with PySide6.

![The app showing the 3D cube, the flat net, the sticker graph and the move list](docs/screenshot.png)

## Why
I personally like creating Rubik's solver algorithms without looking up what others
have done before. This helps me track effects of moves without worrying about
writing things down.

Rubik's cubes and other shapes are great for thinking about graph theory and group
theory problems.

## Features

- 3D cube view with animated turns, orbiting and zoom
- Flat net showing all six faces at once
- Sticker graph: the 54 stickers clustered by face, joined by the nine rings
  they travel along, animated with each turn (layout inspired by Nathaniel
  Cherian's [Rubik's Cube State Graph](https://www.nathanielc.com/sketches/rubiks-state-graph/))
- Recorded move list: rewind, step, replay, or click a move to jump to that state
- Standard notation input (for example `R U R' U' F2`), with a reference tab
- Random 20-move scramble

## Requirements

- Python 3.10 or newer
- [uv](https://docs.astral.sh/uv/)

## Run

```sh
git clone https://github.com/bghill/rubiks.git
cd rubiks
uv run python main.py           # 3x3 cube (default)
uv run python main.py --size 2  # 2x2 cube
uv run python main.py --size 4  # 4x4 cube
```

On the 2x2 there are no middle layers, so `M E S` moves are not available and
the sticker graph has 24 stickers on six rings.

The 4x4 has 96 stickers on twelve rings, and adds moves for its inner layers:

| Move | Notation | Keyboard |
| --- | --- | --- |
| Two outer layers together | `Rw` | Ctrl + `R` |
| Inner layer only | `2R` | Alt + `R` |

Dragging an inner sticker turns its inner layer. `M E S` are not available, and
Scramble makes 40 moves instead of 20.

`uv` installs the dependencies on the first run.

## Controls

| Action | Input |
| --- | --- |
| Turn a layer | Drag a sticker |
| Orbit the view | Drag the background, or right-drag |
| Zoom | Mouse wheel |
| Turn by keyboard | `U D L R F B M E S x y z` with the 3D view focused (Shift for counter-clockwise) |
| Type a sequence | Enter it in the text box and press Enter |

Making the inverse of the last move removes that move from the list instead of
adding a new one. Making a new move after stepping back discards the moves ahead.

## Development

```sh
uv run pytest
```

- `cube/`: cube state, notation and move history (no Qt)
- `ui/`: PySide6 widgets
- `tests/`: tests for `cube/`

## License

Copyright (C) 2026 Brandon Hill

Released under the GNU General Public License v3.0 only. See [LICENSE](LICENSE).
