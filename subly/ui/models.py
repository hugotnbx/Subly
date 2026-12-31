"""List models exposed to QML."""
from __future__ import annotations

from collections import deque

from PySide6.QtCore import Property, QAbstractListModel, QByteArray, QModelIndex, Qt, Signal, Slot


class RowModel(QAbstractListModel):
    """A list of dictionaries with a fixed set of keys, each key being a role."""

    countChanged = Signal()

    def __init__(self, *keys: str, parent=None) -> None:
        super().__init__(parent)
        self._roles = {Qt.ItemDataRole.UserRole + 1 + i: key for i, key in enumerate(keys)}
        self._ids = {key: role for role, key in self._roles.items()}
        self._rows: list[dict] = []

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._rows)

    def roleNames(self) -> dict:
        return {role: QByteArray(key.encode()) for role, key in self._roles.items()}

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid() or role not in self._roles:
            return None
        return self._rows[index.row()].get(self._roles[role])

    def reset(self, rows: list[dict]) -> None:
        if rows and [row.get("path") for row in rows] == [row.get("path") for row in self._rows]:
            # Same files: update in place, so that the view does not jump to the top.
            for index, row in enumerate(rows):
                self.change(index, **row)
            return
        self.beginResetModel()
        self._rows = rows
        self.endResetModel()
        self.countChanged.emit()

    def change(self, row: int, **values) -> None:
        self._rows[row].update(values)
        index = self.index(row)
        self.dataChanged.emit(index, index, [self._ids[key] for key in values])

    def rows(self) -> list[dict]:
        return self._rows

    @Property(int, notify=countChanged)
    def count(self) -> int:
        return len(self._rows)


class LogModel(QAbstractListModel):
    """The most recent activity lines."""

    LIMIT = 3000
    TEXT = Qt.ItemDataRole.UserRole + 1
    KIND = TEXT + 1

    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self._lines: deque[tuple[str, str]] = deque()

    def rowCount(self, parent=QModelIndex()) -> int:
        return 0 if parent.isValid() else len(self._lines)

    def roleNames(self) -> dict:
        return {self.TEXT: QByteArray(b"line"), self.KIND: QByteArray(b"kind")}

    def data(self, index, role=Qt.ItemDataRole.DisplayRole):
        if not index.isValid():
            return None
        kind, text = self._lines[index.row()]
        return {self.TEXT: text, self.KIND: kind}.get(role)

    def append(self, kind: str, text: str) -> None:
        if len(self._lines) >= self.LIMIT:
            self.beginRemoveRows(QModelIndex(), 0, 0)
            self._lines.popleft()
            self.endRemoveRows()
        row = len(self._lines)
        self.beginInsertRows(QModelIndex(), row, row)
        self._lines.append((kind, text))
        self.endInsertRows()

    @Slot()
    def clear(self) -> None:
        self.beginResetModel()
        self._lines.clear()
        self.endResetModel()

    def text(self) -> str:
        return "\n".join(text for _, text in self._lines)
