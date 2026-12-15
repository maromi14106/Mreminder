"""Coordinate app launches with the existing per-profile lock and IPC names."""

import time
from hashlib import sha256
from pathlib import Path

from PySide6.QtCore import QLockFile, QObject, QTimer, Signal
from PySide6.QtNetwork import QLocalServer, QLocalSocket

from core.app_paths import get_app_data_dir
from core.logger import get_logger

RETRIES = 10
CONNECT_MS = 200
WRITE_MS = 500
REQUEST_BYTES = 4
IDENTIFIER_LENGTH = 16


class SingleInstanceError(Exception):
    """The primary window could not start or acknowledge a request."""


class SingleInstance(QObject):
    """Own the lock until the database and all windows are closed."""

    show_requested = Signal()

    def __init__(
        self, lock_path: Path | None = None, server_name: str | None = None
    ) -> None:
        super().__init__()
        home = lock_path.parent if lock_path and server_name else get_app_data_dir()
        token = sha256(str(home).encode()).hexdigest()[:IDENTIFIER_LENGTH]
        self._name = server_name or f"Local\\mreminder_ipc_{token}"
        self._lock = QLockFile(str(lock_path or home / "mreminder.lock"))
        self._lock.setStaleLockTime(0)
        self._server: QLocalServer | None = None
        if not self._lock.tryLock(0):
            get_logger().info("Secondary launch")
            return
        server = QLocalServer(self)
        try:
            if not server.listen(self._name):
                QLocalServer.removeServer(self._name)
                if not server.listen(self._name):
                    raise SingleInstanceError(
                        f"QLocalServer listen失敗: {server.errorString()}"
                    )
            self._server = server
            server.newConnection.connect(self._accept)
            get_logger().info("Primary acquired lock, listening for requests")
        except Exception:
            self._lock.unlock()
            raise

    @property
    def is_primary(self) -> bool:
        """Only the lock owner may run the scheduler."""
        return self._server is not None

    def _accept(self) -> None:
        """Drain queued connections without blocking the GUI on incoming data."""
        while self._server and self._server.hasPendingConnections():
            socket = self._server.nextPendingConnection()
            if not socket:
                break
            socket.setReadBufferSize(REQUEST_BYTES)
            socket.readyRead.connect(self._ready)
            socket.disconnected.connect(socket.deleteLater)
            QTimer.singleShot(WRITE_MS, socket, socket.disconnectFromServer)
            self._read(socket)

    def _ready(self) -> None:
        socket = self.sender()
        if isinstance(socket, QLocalSocket):
            self._read(socket)

    def _read(self, socket: QLocalSocket) -> None:
        if socket.bytesAvailable() < REQUEST_BYTES:
            return
        command = bytes(socket.read(REQUEST_BYTES))
        socket.disconnectFromServer()
        if command == b"SHOW":
            self.show_requested.emit()

    def notify_primary(self, silent: bool = False) -> None:
        """Allow the first process time to bring up its local server."""
        if self.is_primary:
            return
        request = "PING" if silent else "SHOW"
        for attempt in range(1, RETRIES + 1):
            client = QLocalSocket()
            client.connectToServer(self._name)
            if not client.waitForConnected(CONNECT_MS):
                client.abort()
                time.sleep(CONNECT_MS / 1000)
                continue
            prefix = (
                f"Failed to write to primary instance (Server: {self._name}, "
                f"Message: '{request}', Attempt: {attempt}): "
            )
            try:
                if client.write(request.encode()) != REQUEST_BYTES:
                    raise SingleInstanceError(prefix + client.errorString())
                client.flush()
                if (
                    not client.waitForBytesWritten(WRITE_MS)
                    and client.bytesToWrite() > 0
                ):
                    raise SingleInstanceError(
                        prefix
                        + "waitForBytesWritten failed and bytesToWrite > 0: "
                        + client.errorString()
                    )
                get_logger().info("Sent %s", request)
                return
            finally:
                client.disconnectFromServer()
        raise SingleInstanceError(f"{request}送信失敗 (timeout)")

    def close(self) -> None:
        """Only remove the endpoint owned by this process."""
        if self._server is not None:
            server, self._server = self._server, None
            try:
                server.close()
                QLocalServer.removeServer(self._name)
            finally:
                self._lock.unlock()
