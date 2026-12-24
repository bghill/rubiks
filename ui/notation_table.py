from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem

from cube.notation import NOTATION_TABLE, SLICES


def make_notation_table(size: int = 3) -> QTableWidget:
    # a 2x2 has no slice moves to describe
    rows = [row for row in NOTATION_TABLE if size == 3 or row[0] not in tuple(SLICES)]
    t = QTableWidget(len(rows), 3)
    t.setHorizontalHeaderLabels(["Symbol", "Name", "Meaning"])
    t.verticalHeader().hide()
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionMode(QAbstractItemView.NoSelection)
    t.setWordWrap(True)
    for r, row in enumerate(rows):
        for c, text in enumerate(row):
            t.setItem(r, c, QTableWidgetItem(text))
    h = t.horizontalHeader()
    h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
    h.setSectionResizeMode(1, QHeaderView.ResizeToContents)
    h.setSectionResizeMode(2, QHeaderView.Stretch)
    t.resizeRowsToContents()
    return t
