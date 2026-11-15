import ipaddress
import socket

import pytest


class NetworkBlocked(RuntimeError):
    pass


_LOOPBACK_NAMES = {"localhost", "127.0.0.1", "::1"}


def _is_loopback(address) -> bool:
    """True for a loopback (host, port[, ...]) address or an AF_UNIX path. Loopback is allowed so the asyncio
    ProactorEventLoop self-pipe (socket.socketpair() falls back to a 127.0.0.1 TCP pair on Windows) and in-process
    TestClient plumbing work; anything else is external network and stays blocked."""
    if isinstance(address, (str, bytes)):
        return True  # AF_UNIX socket path, never leaves the machine
    if not isinstance(address, tuple) or not address:
        return False
    host = address[0]
    if isinstance(host, bytes):
        host = host.decode(errors="ignore")
    if host in _LOOPBACK_NAMES:
        return True
    try:
        return ipaddress.ip_address(host).is_loopback
    except ValueError:
        return False


@pytest.fixture(autouse=True)
def _no_network(request, monkeypatch):
    if request.node.get_closest_marker("network"):
        return

    def blocked():
        return NetworkBlocked(f"network access attempted during {request.node.nodeid}")

    real_connect = socket.socket.connect
    real_connect_ex = socket.socket.connect_ex
    real_create_connection = socket.create_connection
    real_getaddrinfo = socket.getaddrinfo

    def connect(self, address, *args, **kwargs):
        if not _is_loopback(address):
            raise blocked()
        return real_connect(self, address, *args, **kwargs)

    def connect_ex(self, address, *args, **kwargs):
        if not _is_loopback(address):
            raise blocked()
        return real_connect_ex(self, address, *args, **kwargs)

    def create_connection(address, *args, **kwargs):
        if not _is_loopback(address):
            raise blocked()
        return real_create_connection(address, *args, **kwargs)

    def getaddrinfo(host, *args, **kwargs):
        if not _is_loopback((host,)):
            raise blocked()
        return real_getaddrinfo(host, *args, **kwargs)

    monkeypatch.setattr(socket.socket, "connect", connect)
    monkeypatch.setattr(socket.socket, "connect_ex", connect_ex)
    monkeypatch.setattr(socket, "create_connection", create_connection)
    monkeypatch.setattr(socket, "getaddrinfo", getaddrinfo)
