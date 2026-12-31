"""One Subly window at a time: a second launch brings the first one forward."""
from __future__ import annotations

import getpass

from PySide6.QtCore import QObject, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket


class SingleInstance(QObject):
    activated = Signal()

    def __init__(self, name: str = "", parent=None) -> None:
        super().__init__(parent)
        self._name = name or f"Subly-{getpass.getuser()}"
        self._server = QLocalServer(self)
        self._server.setSocketOptions(QLocalServer.SocketOption.UserAccessOption)
        self._server.newConnection.connect(self._connected)

    def acquire(self) -> bool:
        """Return ``False`` when another window exists; it has been notified."""
        socket = QLocalSocket()
        socket.connectToServer(self._name)
        if socket.waitForConnected(300):
            socket.disconnectFromServer()
            return False
        QLocalServer.removeServer(self._name)  # left behind by a crash on Linux
        self._server.listen(self._name)
        return True

    def _connected(self) -> None:
        self._server.nextPendingConnection().deleteLater()
        self.activated.emit()
