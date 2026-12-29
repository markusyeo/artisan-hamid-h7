import asyncio
import contextlib
import json
import logging
import socket
from http import HTTPStatus
from typing import Any
from urllib.parse import urlsplit

import websockets
from websockets.asyncio.server import Server, ServerConnection
from websockets.exceptions import ConnectionClosed
from websockets.http11 import Request, Response

from src.ble_client import BLEClient
from src.command_handler import CommandHandler

logger = logging.getLogger(__name__)


def summarize_failed_handshake(record: logging.LogRecord) -> bool:
    """Shrink the traceback websockets logs for a failed handshake to one line.

    Any program that opens the port without speaking WebSocket triggers one: a
    port check, a browser tab, a script waiting for the bridge to come up. The
    server drops that connection and keeps serving. Debug level keeps the traceback.
    """
    if record.msg == "opening handshake failed" and not logger.isEnabledFor(logging.DEBUG):
        record.msg = "Ignored a connection that was not a WebSocket client. This is harmless."
        record.exc_info = None
        record.levelno = logging.INFO
        record.levelname = logging.getLevelName(logging.INFO)
    return True


def is_local_origin(origin: str | None) -> bool:
    """Tell programs on this computer apart from web pages.

    Browsers let any page open a WebSocket to localhost, and always say which site
    the page came from. Without this check, a web page could turn the heater on.
    Artisan names this computer as its origin.
    """
    if origin is None:
        return True
    host = urlsplit(origin).hostname
    return host in ("localhost", "127.0.0.1", "::1", socket.gethostname().lower())


class WebSocketServer:
    """WebSocket server bridging clients to the roaster BLE interface."""

    def __init__(self, port: int = 8080, host: str = "localhost") -> None:
        self.port = port
        self.host = host
        self.connected_clients: set[ServerConnection] = set()
        self.ble_client: BLEClient | None = None
        self.command_handler: CommandHandler | None = None
        self.server: Server | None = None

    def set_ble_client(self, ble_client: BLEClient) -> None:
        self.ble_client = ble_client
        self.command_handler = CommandHandler(ble_client)
        ble_client.set_notification_callback(self.on_temperature_update)

    async def on_temperature_update(self) -> None:
        if not self.ble_client or not self.command_handler:
            return

        self.command_handler.check_airflow()

        # The data envelope and the BT and ET field names match Artisan
        # WebSocket device protocol expectations.
        message = json.dumps(
            {
                "data": {
                    "BT": f"{self.ble_client.bean_temperature:.2f}",
                    "ET": f"{self.ble_client.environment_temperature:.2f}",
                    "status": self.ble_client.status,
                }
            }
        )
        await self.broadcast(message)

    async def broadcast(self, message: str) -> None:
        if not self.connected_clients:
            return

        tasks = [client.send(message) for client in self.connected_clients]
        await asyncio.gather(*tasks, return_exceptions=True)
        logger.debug(f"Broadcasted message to {len(self.connected_clients)} clients.")

    def refuse_web_pages(self, connection: ServerConnection, request: Request) -> Response | None:
        origin = request.headers.get("Origin")
        if is_local_origin(origin):
            return None
        logger.warning(f"Refused a connection from the web page {origin}.")
        return connection.respond(HTTPStatus.FORBIDDEN, "Web pages cannot control the roaster.\n")

    async def handler(self, websocket: ServerConnection) -> None:
        self.connected_clients.add(websocket)
        logger.info(f"Artisan connected. Open connections: {len(self.connected_clients)}")
        try:
            await self.consumer_handler(websocket)
        except ConnectionClosed as e:
            # Artisan can drop the socket without a closing handshake, for
            # example when it quits. That is an ordinary disconnect.
            logger.debug(f"Client {websocket.remote_address} closed without a handshake: {e}")
        finally:
            self.connected_clients.remove(websocket)
            logger.info(f"Artisan disconnected. Open connections: {len(self.connected_clients)}")

    async def consumer_handler(self, websocket: ServerConnection) -> None:
        async for message in websocket:
            try:
                data: dict[str, Any] = json.loads(message)
                logger.debug(f"Received from {websocket.remote_address}: {data}")

                if not self.ble_client or not self.command_handler:
                    response = {
                        "id": data.get("id"),
                        "status": "error",
                        "message": "BLE client not connected",
                    }
                    await websocket.send(json.dumps(response))
                    continue

                await self.process_command(websocket, data)

            except json.JSONDecodeError:
                logger.error("Invalid JSON received from client.")
                await websocket.send(json.dumps({"status": "error", "message": "Invalid JSON"}))
            except ConnectionClosed:
                raise
            except Exception as e:
                logger.error(f"Error processing message: {e}")
                with contextlib.suppress(ConnectionClosed):
                    await websocket.send(
                        json.dumps({"status": "error", "message": f"An error occurred: {e}"})
                    )

    async def process_command(self, websocket: ServerConnection, data: dict[str, Any]) -> None:
        assert self.command_handler is not None

        command: str | None = data.get("command")
        req_id: str | int | None = data.get("id")
        value: Any = data.get("value")

        if not command:
            response = {"id": req_id, "status": "error", "message": "No command specified"}
            await websocket.send(json.dumps(response))
            return

        command_response = await self.command_handler.process_command(command, value)
        response = {"id": req_id, **command_response}

        logger.debug(f"Sending response to {websocket.remote_address}: {json.dumps(response)}")
        await websocket.send(json.dumps(response))

    async def start(self) -> None:
        """Bind the port and serve in the background. Raises OSError if the port is taken."""
        logging.getLogger("websockets.server").addFilter(summarize_failed_handshake)
        self.server = await websockets.serve(
            self.handler, self.host, self.port, process_request=self.refuse_web_pages
        )
        logger.info(f"Ready for Artisan at ws://{self.host}:{self.port}")

    async def refuse_commands(self) -> None:
        """Drop waiting commands and refuse new ones. Readings keep flowing."""
        if self.command_handler:
            self.command_handler.accepting_commands = False
            await self.command_handler.cleanup_pending_commands()

    async def stop(self) -> None:
        await self.refuse_commands()

        if self.server:
            self.server.close()
            await self.server.wait_closed()
            logger.info("WebSocket server stopped.")
