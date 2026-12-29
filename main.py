import argparse
import asyncio
import logging
import signal
import sys

from src import __version__
from src.bridge import DEFAULT_PORT, Bridge, PortInUseError

logger = logging.getLogger(__name__)

LOG_LEVELS = {
    "debug": logging.DEBUG,
    "info": logging.INFO,
    "warning": logging.WARNING,
    "error": logging.ERROR,
    "critical": logging.CRITICAL,
    "none": logging.CRITICAL + 1,
}


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="Run the WebSocket bridge between Artisan and the Hamid H7 roaster."
    )
    parser.add_argument("--version", action="version", version=__version__)
    parser.add_argument(
        "--log-level",
        choices=LOG_LEVELS.keys(),
        default="info",
        help="Set the logging level",
    )
    parser.add_argument(
        "--port",
        type=int,
        default=DEFAULT_PORT,
        help=f"Port for Artisan to connect to (default {DEFAULT_PORT}, which the Artisan"
        " settings use)",
    )
    return parser.parse_args()


def set_up_logging(level: int) -> None:
    logging.basicConfig(level=level, format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
    if level > logging.DEBUG:
        # At info level these libraries narrate every socket and scan event.
        logging.getLogger("websockets").setLevel(max(level, logging.WARNING))
        logging.getLogger("bleak").setLevel(max(level, logging.WARNING))


def stop_on_signals() -> None:
    """Make Ctrl+C, a closed terminal and a stopped process all turn the heater off first.

    Python 3.10 answers Ctrl+C by cancelling every task at once, which would drop
    the Bluetooth connection before the heater is off.
    """
    loop = asyncio.get_running_loop()
    main_task = asyncio.current_task()
    assert main_task is not None
    cancel = main_task.cancel
    stopping = False

    def stop(*_: object) -> None:
        nonlocal stopping
        if stopping:
            logger.info("Still stopping. Making sure the heater is off first.")
            return
        stopping = True
        loop.call_soon_threadsafe(cancel)

    for name in ("SIGINT", "SIGTERM", "SIGHUP", "SIGBREAK"):
        if hasattr(signal, name):  # Each system has only some of them.
            signal.signal(getattr(signal, name), stop)


async def main() -> int:
    """Run the bridge until it is stopped. Returns the process exit code."""
    args = parse_args()
    set_up_logging(LOG_LEVELS[args.log_level])

    stop_on_signals()
    try:
        await Bridge(port=args.port).run()
    except PortInUseError as e:
        logger.error(e)
        return 1
    return 0


if __name__ == "__main__":
    try:
        sys.exit(asyncio.run(main()))
    except asyncio.CancelledError:
        logger.info("Bridge stopped.")
