import random
from collections import deque

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (QHBoxLayout, QLabel, QLineEdit, QListWidget, QMainWindow, QPushButton,
                               QSlider, QSplitter, QTabWidget, QVBoxLayout, QWidget)

from cube.history import Session
from cube.notation import Move, parse
from .cube3d import CubeView
from .graph_view import GraphView
from .net2d import NetView
from .notation_table import make_notation_table


class MainWindow(QMainWindow):
    def __init__(self, size: int = 3):
        super().__init__()
        self.setWindowTitle("Rubik's Cube Visualizer" + ("" if size == 3 else f" ({size}x{size})"))
        self.session = Session(size)
        self.pending: deque[Move] = deque()
        self.playing = False
        self.fast = False

        self.view = CubeView(self.session.cube)
        self.net = NetView(self.session.cube)
        self.graph = GraphView(self.session.cube)
        self.view.motionChanged.connect(self.graph.set_motion)
        self.view.userMove.connect(self.do_user_move)
        self.view.animationFinished.connect(lambda: QTimer.singleShot(0, self._pump))

        views = QSplitter(Qt.Vertical)
        views.addWidget(self.view)
        views.addWidget(self.net)
        views.addWidget(self.graph)
        views.setStretchFactor(0, 3)
        views.setStretchFactor(1, 2)
        views.setStretchFactor(2, 3)
        views.setSizes([340, 220, 340])

        # right panel: transport + move list + input, and a notation tab
        self.list = QListWidget()
        self.list.currentRowChanged.connect(self._on_row)
        self.input = QLineEdit()
        example = "Rw U 2R' F2" if size == 4 else "R U R' U' F2"
        self.input.setPlaceholderText(f"Type moves, e.g. {example}  (Enter)")
        self.input.returnPressed.connect(self.run_input)
        self.status = QLabel()

        def btn(text, tip, fn):
            b = QPushButton(text)
            b.setToolTip(tip)
            b.clicked.connect(fn)
            return b

        self.b_play = btn("▶ Play", "Replay the recorded moves from the current position", self.toggle_play)
        transport = QHBoxLayout()
        transport.addWidget(btn("⏮", "Rewind to start", self.rewind))
        transport.addWidget(btn("◀", "Step back", self.step_back))
        transport.addWidget(self.b_play)
        transport.addWidget(btn("▶|", "Step forward", self.step_forward))
        self.speed = QSlider(Qt.Horizontal)
        self.speed.setRange(1, 10)
        self.speed.setValue(5)
        self.speed.setToolTip("Animation speed")
        actions = QHBoxLayout()
        actions.addWidget(btn("Scramble", f"Append {self.scramble_length} random moves", self.scramble))
        actions.addWidget(btn("Reset", "Solve the cube and clear the move list", self.reset))

        moves_tab = QWidget()
        lay = QVBoxLayout(moves_tab)
        lay.addLayout(transport)
        row = QHBoxLayout()
        row.addWidget(QLabel("Speed"))
        row.addWidget(self.speed)
        lay.addLayout(row)
        lay.addWidget(self.list, 1)
        lay.addWidget(self.input)
        lay.addLayout(actions)
        lay.addWidget(self.status)
        keys = "U D L R F B M E S x y z" if size == 3 else "U D L R F B x y z"
        modifiers = "Shift = prime, Ctrl = wide, Alt = inner layer" if size == 4 else "Shift = prime"
        hint = QLabel("Drag a sticker to turn a layer · drag background or right-drag to orbit · "
                      f"wheel zooms · keys {keys} ({modifiers})")
        hint.setWordWrap(True)
        lay.addWidget(hint)

        tabs = QTabWidget()
        tabs.addTab(moves_tab, "Moves")
        tabs.addTab(make_notation_table(size), "Notation")

        split = QSplitter()
        split.addWidget(views)
        split.addWidget(tabs)
        split.setStretchFactor(0, 3)
        split.setStretchFactor(1, 1)
        split.setSizes([720, 380])
        self.setCentralWidget(split)
        self.resize(1100, 920)
        self.refresh()

    # -- helpers -------------------------------------------------------------
    @property
    def duration(self) -> int:
        if self.fast:
            return 60
        return int(900 / (1 + self.speed.value() * 1.2))

    def refresh(self):
        s = self.session
        self.list.blockSignals(True)
        self.list.clear()
        self.list.addItem("Start")
        for i, m in enumerate(s.moves, 1):
            self.list.addItem(f"{i}. {m}")
        for i in range(s.cursor + 1, self.list.count()):
            self.list.item(i).setForeground(Qt.gray)
        self.list.setCurrentRow(s.cursor)
        self.list.blockSignals(False)
        self.net.update()
        self.graph.update()
        self.view.update()
        self.status.setText(f"Move {s.cursor} of {len(s.moves)}" + (" — solved" if s.cube.is_solved() else ""))
        self.b_play.setText("⏸ Pause" if self.playing else "▶ Play")

    def _animate(self, move: Move):
        self.refresh()
        self.view.animate(move, self.duration)

    def _stop(self):
        self.playing = False
        self.pending.clear()
        self.fast = False
        self.view.snap()

    def _pump(self):
        """Run the next queued/replayed move once the previous animation has finished."""
        if self.view.animating:
            return
        if self.pending:
            move = self.pending.popleft()
            self.session.perform(move)
            self._animate(move)
        elif self.playing and self.session.can_forward:
            self._animate(self.session.step_forward())
        else:
            self.playing = self.fast = False
            self.refresh()

    # -- actions -------------------------------------------------------------
    def do_user_move(self, move: Move):
        self._stop()
        self.session.perform(move)
        self._animate(move)

    def run_input(self):
        try:
            moves = parse(self.input.text())
            for move in moves:
                self.session.cube.check(move)
        except ValueError as e:
            self.status.setText(str(e))
            return
        self.input.clear()
        self._stop()
        self.pending.extend(moves)
        self._pump()

    def step_back(self):
        self._stop()
        m = self.session.step_back()
        if m:
            self._animate(m)

    def step_forward(self):
        self._stop()
        m = self.session.step_forward()
        if m:
            self._animate(m)

    def rewind(self):
        self._stop()
        self.session.rewind()
        self.refresh()

    def toggle_play(self):
        if self.playing:
            self._stop()
            self.refresh()
            return
        if not self.session.can_forward:
            self.session.rewind()  # replay from the beginning
        self.playing = True
        self._pump()

    @property
    def scramble_length(self) -> int:
        return 40 if self.session.cube.size == 4 else 20

    def scramble(self):
        self._stop()
        last = ""
        choices = list("UDLRFB")
        if self.session.cube.size == 4:
            choices += ["Uw", "Rw", "Fw"]  # reaches the inner layers
        for _ in range(self.scramble_length):
            f = random.choice([x for x in choices if x != last])
            last = f
            self.pending.append(Move(f, random.choice((1, -1, 2))))
        self.fast = True
        self._pump()

    def reset(self):
        self._stop()
        self.session.clear()
        self.refresh()

    def _on_row(self, row):
        if row >= 0 and row != self.session.cursor:
            self._stop()
            self.session.goto(row)
            self.refresh()
