import asyncio
import json
import logging
import socket
from collections.abc import AsyncIterator

import pytest
from websockets import Origin
from websockets.asyncio.client import connect
from websockets.exceptions import InvalidStatus

from src.ble_client import BLEClient
from src.machine import Machine
from src.websocket_server import WebSocketServer


def free_port() -> int:
    with socket.socket() as s:
        s.bind(("127.0.0.1", 0))
        return s.getsockname()[1]


@pytest.fixture
async def server(caplog: pytest.LogCaptureFixture) -> AsyncIterator[WebSocketServer]:
    caplog.set_level(logging.INFO)
    ws_server = WebSocketServer(port=free_port(), host="127.0.0.1")
    ws_server.set_ble_client(BLEClient(Machine()))
    await ws_server.start()
    yield ws_server
    await ws_server.stop()


async def wait_for_log(caplog: pytest.LogCaptureFixture, text: str) -> logging.LogRecord:
    for _ in range(100):
        for record in caplog.records:
            if text in record.getMessage():
                return record
        await asyncio.sleep(0.02)
    raise AssertionError(f"{text!r} never logged; got {caplog.messages}")


async def test_port_probe_logs_one_line_and_server_keeps_working(
    server: WebSocketServer, caplog: pytest.LogCaptureFixture
) -> None:
    _, writer = await asyncio.open_connection("127.0.0.1", server.port)
    writer.close()
    record = await wait_for_log(caplog, "not a WebSocket client")
    assert record.exc_info is None
    assert record.levelno == logging.INFO

    async with connect(f"ws://127.0.0.1:{server.port}/WebSocket") as client:
        await client.send('{"command": "getData", "id": 1}')
        assert json.loads(await client.recv())["data"] == {}


@pytest.mark.parametrize(
    "origin",
    [
        None,
        f"http://{socket.gethostname()}",  # Artisan 3 and later
        "http://127.0.0.1:8080",  # Earlier Artisan versions
        "http://localhost:3000",
    ],
)
async def test_programs_on_this_computer_may_connect(
    server: WebSocketServer, origin: Origin | None
) -> None:
    async with connect(f"ws://127.0.0.1:{server.port}/WebSocket", origin=origin) as client:
        await client.send('{"command": "getData", "id": 1}')
        assert json.loads(await client.recv())["id"] == 1


@pytest.mark.parametrize("origin", ["https://example.com", "http://localhost.example.com", "null"])
async def test_web_pages_may_not_connect(server: WebSocketServer, origin: Origin) -> None:
    with pytest.raises(InvalidStatus) as refused:
        await connect(f"ws://127.0.0.1:{server.port}/WebSocket", origin=origin)
    assert refused.value.response.status_code == 403


async def test_abrupt_client_disconnect_is_not_an_error(
    server: WebSocketServer, caplog: pytest.LogCaptureFixture
) -> None:
    client = await connect(f"ws://127.0.0.1:{server.port}/WebSocket")
    client.transport.abort()
    await wait_for_log(caplog, "Artisan disconnected")
    assert server.connected_clients == set()
    assert [r for r in caplog.records if r.levelno >= logging.WARNING] == []


async def test_start_raises_when_port_is_taken(server: WebSocketServer) -> None:
    second = WebSocketServer(port=server.port, host="127.0.0.1")
    with pytest.raises(OSError):
        await second.start()
