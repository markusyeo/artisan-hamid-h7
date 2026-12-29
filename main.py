import argparse
import asyncio
import errno
import logging
import sys

from src.ble_client import BLEClient
from src.machine import Machine
from src.websocket_server import WebSocketServer

logger = logging.getLogger(__name__)

PORT = 8080
DEVICE_NAME_PREFIX = "MATCHBOX"

LOG_LEVELS: dict[str, int] = {
    "debug": logging.DEBUG,
    "info": logging.INFO,
    "warning": logging.WARNING,
    "error": logging.ERROR,
    "critical": logging.CRITICAL,
    "none": logging.CRITICAL + 10,
}


def parse_args() -> argparse.Namespace:
    """Parse command line arguments."""
    parser = argparse.ArgumentParser(
        description="Artisan bridge for Hamid H7 and H7s coffee roasters"
    )
    parser.add_argument(
        "--log-level",
        choices=LOG_LEVELS.keys(),
        default="info",
        help="Set the logging level",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=PORT,
        help=f"Port for Artisan to connect to (default {PORT}, which the Artisan settings use)",
    )
    return parser.parse_args()


async def main() -> int:
    """Run the bridge until it is stopped. Returns the process exit code."""
    args = parse_args()
    logging.basicConfig(
        level=LOG_LEVELS[args.log_level],
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )
    if args.log_level != "debug":
        # At info level these libraries narrate every socket and scan event.
        logging.getLogger("websockets").setLevel(max(LOG_LEVELS[args.log_level], logging.WARNING))
        logging.getLogger("bleak").setLevel(max(LOG_LEVELS[args.log_level], logging.WARNING))

    ws_server = WebSocketServer(port=args.port)
    ble_client = BLEClient(Machine(), device_name_prefix=DEVICE_NAME_PREFIX)
    ws_server.set_ble_client(ble_client)

    # Claim the port before touching Bluetooth, so a second copy of the bridge
    # exits here instead of competing with the first one for the roaster.
    try:
        await ws_server.start()
    except OSError as e:
        if e.errno != errno.EADDRINUSE:
            raise
        logger.error(
            f"Port {args.port} is already in use, most likely by another copy of this bridge."
            " Stop that one, then start this one again. To see what is using it, run:"
            f" lsof -nP -iTCP:{args.port} -sTCP:LISTEN"
        )
        return 1

    try:
        await ble_client.run()
    finally:
        logger.info("Stopping the bridge.")
        await ws_server.stop()
        await ble_client.stop()
        if ble_client.heater_value > 0:
            logger.warning(
                f"The heater was last at {ble_client.heater_value}%. Stopping the bridge does"
                " not turn it off. Check the roaster."
            )
    return 0


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except KeyboardInterrupt:
        logger.info("Bridge stopped.")
