import socket

import pytest


class NetworkBlocked(RuntimeError):
    pass


@pytest.fixture(autouse=True)
def _no_network(request, monkeypatch):
    if request.node.get_closest_marker("network"):
        return

    def guard(*args, **kwargs):
        raise NetworkBlocked(f"network access attempted during {request.node.nodeid}")

    real_connect, real_connect_ex = socket.socket.connect, socket.socket.connect_ex

    def loopback_only(real):
        # Windows has no native socketpair(): CPython emulates it (and asyncio's event-loop self-pipe) with a
        # loopback connect. Allowing 127.0.0.1/::1 keeps every external connection blocked.
        def connect(sock, address, *args, **kwargs):
            if isinstance(address, tuple) and address and address[0] in ("127.0.0.1", "::1"):
                return real(sock, address, *args, **kwargs)
            guard()
        return connect

    monkeypatch.setattr(socket.socket, "connect", loopback_only(real_connect))
    monkeypatch.setattr(socket.socket, "connect_ex", loopback_only(real_connect_ex))
    monkeypatch.setattr(socket, "create_connection", guard)
    monkeypatch.setattr(socket, "getaddrinfo", guard)
