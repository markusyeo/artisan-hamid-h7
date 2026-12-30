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
from functools import partial
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText

from src import __version__
from src.bridge import DEFAULT_PORT, Action, Bridge, PortInUseError, State, Status
from src.machine import PLAUSIBLE_CELSIUS

logger = logging.getLogger(__name__)

APP_NAME = "Hamid H7 Bridge"
REFRESH_MS = 500
MAX_LOG_LINES = 500
RED = "#b3261e"
RED_ON_DARK = "#ffb4ab"

ROASTER_STATES: dict[State, str] = {
    "searching": "Searching...",
    "connected": "Connected",
    "lost": "Connection lost. Searching again...",
    "stopping": "Stopping. Turning the heater off...",
    "reconnecting": "Reconnecting...",
    "stopped": "Stopped. Press Start to connect.",
}
ACTION_BUTTONS: dict[Action, tuple[str, tuple[State, ...]]] = {
    "start": ("Start", ("stopped",)),
    "stop": ("Stop", ("searching", "connected", "lost")),
    "reconnect": ("Reconnect", ("searching", "connected", "lost")),
}


def question_before(action: Action, status: Status) -> str | None:
    """Say what an action does to the heater, if the heater may be on."""
    if not status.heater_may_be_on or action == "start":
        return None
    if not status.roaster_connected:
        if action == "reconnect":
            return None  # Only searches sooner. The connection is already gone.
        return (
            "The heater may still be on. After Stop, the app no longer looks for the roaster, so"
            " it can't turn the heater off. Turn it off at the roaster first."
        )
    heater = f"The heater is at {status.heater}%." if status.heater else "The heater may be on."
    if action == "stop":
        return (
            f"{heater} Stop turns it off and then disconnects from the roaster. The fan keeps"
            " running."
        )
    return (
        f"{heater} The app can't control it while it reconnects, so it turns the heater off first."
        " The fan keeps running.\n\nThe roast no longer follows its curve after that. Set the"
        " heat yourself."
    )


def warning_for(status: Status) -> str | None:
    """Pick the one thing the person should act on, most dangerous first."""
    if status.heater_may_be_on and not status.roaster_connected:
        warning = (
            f"The heater was at {status.heater}% when the connection was lost, and it stays"
            " there. Turn it off at the roaster."
            if status.heater
            else "The connection was lost just after the heater or PID was turned on, so the"
            " heater may be on. Turn it off at the roaster."
        )
        if status.heater_off_waiting:
            warning += " The app also turns it off as soon as it is connected again."
        return warning
    if status.heater_off_failed:
        return (
            "The roaster did not confirm that the heater is off, so the app is still connected."
            " Turn the heater off at the roaster."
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
    if status.roaster_connected and not status.has_reading:
        warning = "The roaster is sending no readings."
        if status.heater_may_be_on:
            warning += f" The heater was last at {status.heater}%."
        if status.state == "connected":
            warning += " Press Reconnect if they don't come back."
        return warning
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

    def request(self, action: Action) -> None:
        if self._loop and self.is_alive():
            self._loop.call_soon_threadsafe(self.bridge.request, action)

    def turn_heater_off(self) -> None:
        if self._loop and self.is_alive():
            asyncio.run_coroutine_threadsafe(
                self.bridge.commands.process_command("setHeater", 0), self._loop
            )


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
        root.minsize(460, 480)
        root.protocol("WM_DELETE_WINDOW", self.quit)
        if sys.platform == "darwin":
            root.createcommand("::tk::mac::Quit", self.quit)

        frame = ttk.Frame(root, padding=16)
        frame.pack(fill="both", expand=True)
        frame.columnconfigure(1, weight=1)
        frame.rowconfigure(6, weight=1)

        self.roaster = tk.StringVar(value="Starting...")
        self.artisan = tk.StringVar(value="Starting...")
        self.readings = tk.StringVar()
        for row, (label, text) in enumerate(
            (("Roaster", self.roaster), ("Artisan", self.artisan), ("Readings", self.readings))
        ):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky="w", padx=(0, 16), pady=3)
            ttk.Label(frame, textvariable=text).grid(row=row, column=1, sticky="w", pady=3)

        self.warning = ttk.Label(frame, style="Danger.TLabel", wraplength=420)
        self.warning.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(8, 8))
        self.warning.bind("<Configure>", lambda e: self.warning.configure(wraplength=e.width))

        connection = ttk.Frame(frame)
        connection.grid(row=4, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        self.action_buttons: dict[Action, ttk.Button] = {}
        for action, (label, _) in ACTION_BUTTONS.items():
            button = ttk.Button(connection, text=label, command=partial(self.act, action))
            button.pack(side="left", padx=(0, 8))
            self.action_buttons[action] = button

        # Apart from the connection buttons, because it is not the "off" to a "Start".
        safety = ttk.LabelFrame(frame, text="If Artisan stops responding", padding=8)
        safety.grid(row=5, column=0, columnspan=2, sticky="ew", pady=(0, 12))
        self.heater_button = ttk.Button(
            safety,
            text="Turn heater off",
            style="Danger.TButton",
            command=self.thread.turn_heater_off,
        )
        self.heater_button.pack(side="left", padx=(0, 12))
        ttk.Label(safety, text="The fan keeps running.").pack(side="left")

        self.log_box = ScrolledText(frame, height=8, wrap="word", state="disabled")
        self.log_box.grid(row=6, column=0, columnspan=2, sticky="nsew")

        buttons = ttk.Frame(frame)
        buttons.grid(row=7, column=0, columnspan=2, sticky="ew", pady=(12, 0))
        ttk.Button(buttons, text="Copy log", command=self.copy_log).pack(side="left")
        ttk.Button(buttons, text="Quit", command=self.quit).pack(side="right")
        self._color_warnings()

    def start(self) -> None:
        self.thread.start()
        self.refresh()

    def _color_warnings(self) -> None:
        """Keep the red readable. macOS can switch to dark mode while the app is open."""
        # Only macOS changes the window's background. Elsewhere, the theme is light.
        dark = sys.platform == "darwin" and self.root.tk.getboolean(
            self.root.tk.call("::tk::unsupported::MacWindowStyle", "isdark", self.root)
        )
        red = RED_ON_DARK if dark else RED
        style = ttk.Style()
        for name in ("Danger.TLabel", "Danger.TButton"):
            if str(style.lookup(name, "foreground")) != red:
                style.configure(name, foreground=red)

    def refresh(self) -> None:
        self._show_log()
        self._color_warnings()
        if not self.thread.is_alive():
            self._finish()
            return

        status = self.bridge.status()
        self.roaster.set(ROASTER_STATES[status.state])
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
            else "None"
        )
        if not self.stopping:
            self.warning.configure(text=warning_for(status) or "")
            self.heater_button.state(["!disabled" if status.state == "connected" else "disabled"])
            for action, (_, states) in ACTION_BUTTONS.items():
                enabled = status.state in states
                self.action_buttons[action].state(["!disabled" if enabled else "disabled"])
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

    def act(self, action: Action) -> None:
        question = question_before(action, self.bridge.status())
        if question is None or messagebox.askokcancel(APP_NAME, question):
            self.thread.request(action)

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
        for button in (self.heater_button, *self.action_buttons.values()):
            button.state(["disabled"])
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
