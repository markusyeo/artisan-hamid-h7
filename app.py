"""The bridge as a double-click app: a small window that runs it and shows its state.

Bluetooth and the Artisan connection run in a background thread, because Tk needs
the main thread and Windows Bluetooth refuses to work in a thread that has a window.
"""

import argparse
import asyncio
import logging
import os
import queue
import signal
import subprocess
import sys
import threading
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from src import __version__
from src.bridge import DEFAULT_PORT, Bridge, PortInUseError, Status
from src.machine import PLAUSIBLE_CELSIUS

logger = logging.getLogger(__name__)

APP_NAME = "Hamid H7 Bridge"
REFRESH_MS = 500
MAX_LOG_LINES = 500


def warning_for(status: Status) -> str | None:
    """Pick the one thing the person should act on, most dangerous first."""
    if status.heater_may_be_on and not status.roaster_connected:
        if status.heater == 0:
            return (
                "The connection was lost just after the heater or PID was turned on, so the"
                " heater may be on. Turn it off at the roaster."
            )
        return (
            f"The heater was at {status.heater}% when the connection was lost, and it stays"
            " there. Turn it off at the roaster."
        )
    if status.roaster_connected and status.has_reading:
        low, high = PLAUSIBLE_CELSIUS
        for name, celsius in (
            ("bean", status.bean_temperature),
            ("air", status.environment_temperature),
        ):
            if not low <= celsius <= high:
                return (
                    f"The {name} probe reads {celsius:.0f} °C, so it is probably broken or"
                    " unplugged. Turn the heater off."
                )
        if status.heater > 0 and not status.artisan_connected:
            return f"The heater is at {status.heater}% and Artisan is not connected."
    if status.roaster_connected:
        return None if status.has_reading else "Connected, but the roaster is sending no readings."
    return status.problem


class BridgeThread(threading.Thread):
    """Run a Bridge in the background until stopped."""

    def __init__(self, bridge: Bridge) -> None:
        super().__init__(daemon=True)
        self.bridge = bridge
        self.error: Exception | None = None
        self._loop: asyncio.AbstractEventLoop | None = None
        self._task: asyncio.Task[None] | None = None
        self._stop_requested = False

    def run(self) -> None:
        try:
            asyncio.run(self._main())
        except asyncio.CancelledError:
            pass
        except Exception as e:
            self.error = e

    async def _main(self) -> None:
        self._loop = asyncio.get_running_loop()
        if self._stop_requested:
            return
        self._task = asyncio.create_task(self.bridge.run())
        await self._task

    def stop(self) -> None:
        # Only once: a second cancel would interrupt turning the heater off.
        if self._stop_requested:
            return
        self._stop_requested = True
        if self._loop and self._task:
            self._loop.call_soon_threadsafe(self._task.cancel)

    def turn_heater_off(self) -> None:
        handler = self.bridge.ws_server.command_handler
        if self._loop and handler and self.is_alive():
            asyncio.run_coroutine_threadsafe(handler.process_command("setHeater", 0), self._loop)


class QueueHandler(logging.Handler):
    """Hand log lines to the window, which alone may touch Tk."""

    def __init__(self) -> None:
        super().__init__()
        self.lines: queue.SimpleQueue[str] = queue.SimpleQueue()
        self.setFormatter(logging.Formatter("%(asctime)s  %(message)s", "%H:%M:%S"))

    def emit(self, record: logging.LogRecord) -> None:
        self.lines.put(self.format(record))


class Window:
    def __init__(self, root: tk.Tk, bridge: Bridge, log: QueueHandler) -> None:
        self.root = root
        self.bridge = bridge
        self.log = log
        self.thread = BridgeThread(bridge)
        self.stopping = False

        root.title(f"{APP_NAME} {__version__}")
        root.minsize(460, 420)
        root.protocol("WM_DELETE_WINDOW", self.quit)
        if sys.platform == "darwin":
            root.createcommand("::tk::mac::Quit", self.quit)

        frame = ttk.Frame(root, padding=16)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(5, weight=1)

        self.roaster = tk.StringVar(value="Starting...")
        self.artisan = tk.StringVar(value="Starting...")
        self.readings = tk.StringVar()
        for row, (label, text) in enumerate(
            (("Roaster", self.roaster), ("Artisan", self.artisan), ("Readings", self.readings))
        ):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", padx=(0, 16), pady=3)
            ttk.Label(frame, textvariable=text).grid(row=row, column=1, sticky="w", pady=3)

        self.warning = tk.Label(frame, fg="#b3261e", justify="left", anchor="w", wraplength=420)
        self.warning.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 8))

        buttons = ttk.Frame(frame)
        buttons.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        self.heater_button = ttk.Button(
            buttons, text="Turn heater off", command=self.thread.turn_heater_off
        )
        self.heater_button.pack(side="left")
        ttk.Button(buttons, text="Quit", command=self.quit).pack(side="right")
        ttk.Button(buttons, text="Copy log", command=self.copy_log).pack(side="right", padx=8)

        self.log_box = ScrolledText(frame, height=8, wrap="word", state="disabled")
        self.log_box.grid(row=5, column=0, columnspan=2, sticky="nsew")

    def start(self) -> None:
        self.thread.start()
        self.refresh()

    def refresh(self) -> None:
        self._show_log()
        if not self.thread.is_alive():
            self._finish()
            return

        status = self.bridge.status()
        self.roaster.set("Connected" if status.roaster_connected else "Looking for it...")
        address = f"port {self.bridge.port}"
        self.artisan.set(
            f"Connected on {address}"
            if status.artisan_connected
            else f"Not connected. Press ON in Artisan ({address})."
        )
        self.readings.set(
            f"Bean {status.bean_temperature:.1f} °C, air {status.environment_temperature:.1f} °C,"
            f" heater {status.heater}%, fan {status.fan}%"
            if status.has_reading
            else "None yet"
        )
        if not self.stopping:
            self.warning.configure(text=warning_for(status) or "")
            self.heater_button.state(["!disabled" if status.roaster_connected else "disabled"])
        self.root.after(REFRESH_MS, self.refresh)

    def _show_log(self) -> None:
        self.log_box.configure(state="normal")
        while not self.log.lines.empty():
            self.log_box.insert("end", self.log.lines.get() + "\n")
            self.log_box.see("end")
        extra = int(self.log_box.index("end-1c").split(".")[0]) - MAX_LOG_LINES
        if extra > 0:
            self.log_box.delete("1.0", f"{extra + 1}.0")
        self.log_box.configure(state="disabled")

    def copy_log(self) -> None:
        self.root.clipboard_clear()
        self.root.clipboard_append(self.log_box.get("1.0", "end-1c"))

    def quit(self) -> None:
        if self.stopping:
            return
        status = self.bridge.status()
        if (
            status.roaster_connected
            and status.heater > 0
            and not messagebox.askokcancel(
                APP_NAME,
                f"The heater is at {status.heater}%. Quitting turns it off. The fan keeps running.",
            )
        ):
            return
        self.stop()

    def stop(self) -> None:
        self.stopping = True
        self.warning.configure(text="Stopping...")
        self.heater_button.state(["disabled"])
        self.thread.stop()

    def _finish(self) -> None:
        if self.bridge.heater_left_on:
            messagebox.showwarning(
                APP_NAME,
                "The heater could not be turned off from here. Turn it off at the roaster now.",
            )
        elif isinstance(self.thread.error, PortInUseError):
            messagebox.showerror(APP_NAME, str(self.thread.error))
        elif self.thread.error:
            messagebox.showerror(APP_NAME, f"The bridge stopped: {self.thread.error!r}")
        self.root.destroy()


def keep_computer_awake() -> None:
    """Stop the computer from sleeping mid-roast, which would leave the heater on.

    Closing a laptop's lid still puts it to sleep.
    """
    if sys.platform == "darwin":
        subprocess.Popen(["/usr/bin/caffeinate", "-i", "-w", str(os.getpid())])
    elif sys.platform == "win32":
        import ctypes

        es_continuous, es_system_required = 0x80000000, 0x00000001
        ctypes.windll.kernel32.SetThreadExecutionState(es_continuous | es_system_required)


def main() -> int:
    parser = argparse.ArgumentParser(description="Run the Hamid H7 bridge in a window.")
    parser.add_argument("--port", type=int, default=DEFAULT_PORT)
    args = parser.parse_args()

    log = QueueHandler()
    logging.basicConfig(level=logging.INFO, handlers=[log])
    for name in ("websockets", "bleak"):
        logging.getLogger(name).setLevel(logging.WARNING)

    if sys.platform == "win32":
        import ctypes

        ctypes.windll.shcore.SetProcessDpiAwareness(1)

    keep_computer_awake()
    root = tk.Tk()
    if sys.platform == "linux":
        ttk.Style().theme_use("clam")  # The default looks decades old.
    window = Window(root, Bridge(port=args.port), log)
    signal.signal(signal.SIGTERM, lambda _signal, _frame: window.stop())
    window.start()
    root.mainloop()
    return 1 if window.thread.error else 0


if __name__ == "__main__":
    sys.exit(main())
