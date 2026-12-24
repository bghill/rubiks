from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem

from cube.notation import BIG_CUBE_TABLE, NOTATION_TABLE, SLICES


def make_notation_table(size: int = 3) -> QTableWidget:
    # only a 3x3 has the M E S slices; a 4x4 has wide and inner-layer moves
    rows = [row for row in NOTATION_TABLE if size == 3 or row[0] not in tuple(SLICES)]
    if size == 4:
        rows += BIG_CUBE_TABLE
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
