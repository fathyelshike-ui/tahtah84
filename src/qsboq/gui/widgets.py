from __future__ import annotations
from PySide6.QtWidgets import (QWidget, QTableWidget, QTableWidgetItem, QVBoxLayout,
                               QHBoxLayout, QPushButton, QComboBox, QHeaderView)


class DictTable(QWidget):
    """Generic editable table. columns: (key, title, choices|None)."""

    def __init__(self, columns, parent=None):
        super().__init__(parent)
        self.columns = columns
        self.table = QTableWidget(0, len(columns))
        self.table.setHorizontalHeaderLabels([c[1] for c in columns])
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.Interactive)
        add = QPushButton("+ سطر / Add row")
        rem = QPushButton("حذف المحدد / Delete selected")
        add.clicked.connect(lambda: self.add_row({}))
        rem.clicked.connect(self.delete_selected)
        bar = QHBoxLayout()
        bar.addWidget(add)
        bar.addWidget(rem)
        bar.addStretch()
        lay = QVBoxLayout(self)
        lay.addLayout(bar)
        lay.addWidget(self.table)

    def add_row(self, row: dict):
        r = self.table.rowCount()
        self.table.insertRow(r)
        for c, (key, _t, choices) in enumerate(self.columns):
            val = row.get(key, "")
            if choices:
                cb = QComboBox()
                cb.addItems(choices)
                cb.setEditable(True)
                cb.setCurrentText(str(val) if val != "" else choices[0] if key == "status" else "")
                self.table.setCellWidget(r, c, cb)
            else:
                self.table.setItem(r, c, QTableWidgetItem("" if val is None else str(val)))

    def delete_selected(self):
        for r in sorted({i.row() for i in self.table.selectedIndexes()}, reverse=True):
            self.table.removeRow(r)

    def clear(self):
        self.table.setRowCount(0)

    def rows(self) -> list[dict]:
        out = []
        for r in range(self.table.rowCount()):
            d = {}
            for c, (key, _t, choices) in enumerate(self.columns):
                w = self.table.cellWidget(r, c)
                d[key] = w.currentText() if w is not None else (
                    self.table.item(r, c).text() if self.table.item(r, c) else "")
            if any(str(v).strip() for k, v in d.items() if k != "status"):
                out.append(d)
        return out
