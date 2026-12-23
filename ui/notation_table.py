from PySide6.QtWidgets import QAbstractItemView, QHeaderView, QTableWidget, QTableWidgetItem

from cube.notation import NOTATION_TABLE


def make_notation_table() -> QTableWidget:
    t = QTableWidget(len(NOTATION_TABLE), 3)
    t.setHorizontalHeaderLabels(["Symbol", "Name", "Meaning"])
    t.verticalHeader().hide()
    t.setEditTriggers(QAbstractItemView.NoEditTriggers)
    t.setSelectionMode(QAbstractItemView.NoSelection)
    t.setWordWrap(True)
    for r, row in enumerate(NOTATION_TABLE):
        for c, text in enumerate(row):
            t.setItem(r, c, QTableWidgetItem(text))
    h = t.horizontalHeader()
    h.setSectionResizeMode(0, QHeaderView.ResizeToContents)
    h.setSectionResizeMode(1, QHeaderView.ResizeToContents)
    h.setSectionResizeMode(2, QHeaderView.Stretch)
    t.resizeRowsToContents()
    return t
