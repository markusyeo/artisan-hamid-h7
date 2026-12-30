# Developer guide

How to run the bridge from source, change it, and release it. To just use it, follow the [README](../README.md).

The bridge talks to the roaster over Bluetooth Low Energy (BLE), and serves Artisan over a WebSocket on `localhost:8080`.

```
+-------------------+           +-----------------------+           +-------------------+
|  Hamid H7 / H7s   |  <--BLE-> |  Artisan BLE Bridge   |  <-WS->   |      Artisan      |
|  Coffee Roaster   |           |  (localhost:8080)     |           |   Roaster Scope   |
+-------------------+           +-----------------------+           +-------------------+
```

A [built-in Artisan driver](https://github.com/markusyeo/artisan/tree/hamid-h7-ble-2) would replace the bridge. It has only run with a simulated roaster, and it isn't part of Artisan.

## Requirements

- Python 3.10 or newer (managed automatically by uv).
- [uv package manager](https://docs.astral.sh/uv/).
- Hamid H7 or H7s coffee roaster.
- Bluetooth Low Energy adapter on Windows, macOS, or Linux.

## Installation

1. Install uv by following the [official installation guide](https://docs.astral.sh/uv/getting-started/installation/).
2. Clone the repository and install all dependencies:

```bash
git clone https://github.com/markusyeo/artisan-hamid-h7.git
cd artisan-hamid-h7
uv sync
```

`uv sync` creates a virtual environment in `.venv` and installs all runtime and development packages automatically.

## Usage

To start the bridge, run:

```bash
uv run main.py
```

When started, the bridge performs the following startup sequence:

1. Starts the WebSocket server on `localhost:8080`.
2. Scans for Bluetooth Low Energy devices with names starting with `MATCHBOX`.
3. Connects to the roaster, discovers GATT characteristics, and subscribes to telemetry notifications.
4. Broadcasts live temperature readings to connected Artisan clients.

A normal start looks like this:

```
... INFO - Ready for Artisan at ws://localhost:8080
... INFO - Looking for the roaster (MATCHBOX*)...
... INFO - Connected to MATCHBOX_1234.
```

To stop the bridge, press Ctrl+C once and wait for the prompt. The bridge turns the heater off first, which takes a few seconds.

To start the window app from source, run `uv run app.py`.

### Port

The bridge uses port 8080, which the included Artisan settings expect. To use another port, start the bridge with `--port` and set the same port in Artisan under **Config > Port > WebSocket**. In Artisan 5, that menu item only appears after you choose **Config > Mode > Expert**.

```bash
uv run main.py --port 8090
```

### Logging options

To change log verbosity, provide the `--log-level` flag:

```bash
uv run main.py --log-level debug
```

Available levels: `debug`, `info`, `warning`, `error`, `critical`, and `none`. The default level is `info`.

## Features

- **Artisan WebSocket server.** Listens on `localhost:8080` and streams live temperature data.
- **Automatic BLE management.** Scans for `MATCHBOX*` devices, establishes connections, and reconnects with exponential backoff.
- **Hardware control.** Controls heater power, fan speed, and PID target temperature.
- **Live telemetry.** Streams Bean Temperature (BT) and Environment Temperature (ET) readings every second.
- **Connection keepalive.** Sends periodic background writes to prevent roaster idle disconnects.
- **Honest outages.** Shows missing values in Artisan when readings stop, instead of the last ones.
- **Safe write pacing.** Paces writes by hardware timestamps to prevent roaster microcontroller buffer overflows.

## Heater safety rules in the code

Keep these when you change the bridge. The points about the firmware come from reading its code and haven't all been tested on a roaster.

- **Stopping the bridge turns the heater off.** It also turns PID off, waits for the roaster to report 0, and tells you if it doesn't. This can't work if the bridge crashes, the computer loses power, or you close a terminal window on Windows.
- **Stop and Reconnect turn the heater off before they disconnect.** Nothing can change the heater while there is no connection. If the roaster doesn't confirm it, Stop stays connected. If the link drops first, or is stuck, the bridge turns the heater off over the next connection, before it takes commands again. That also happens at the next Start, if Stop was pressed while the connection was lost and the heater on.
- **A connection that drops by itself doesn't change the heater,** neither when it drops nor when it comes back. The window shows the last setting until then.
- **DROP turns PID and the heater off.** The bridge checks that the heater reads 0, and repeats the command once if it doesn't.
- **Heat 0 also turns PID off.** Otherwise the next PID target from Artisan turns the heater back on.
- **The fan stays at 30% or more while PID is on.** The firmware cuts the heater at a lower fan speed in manual mode, but we found no such check in PID mode. If the roaster reports heat with a slower fan, the bridge turns the heater and PID off.
- **PID targets are refused after PID was turned off,** until `pidOn`. Artisan keeps sending them, and one would turn the heater back on if the roaster had missed the command to turn PID off. Targets above 250 °C are always refused.
- **Web pages can't connect.** Only programs on the same computer can control the roaster.

The bridge can't cover these: Bluetooth dropping (the firmware has no timeout that we could find), a missed command to turn PID on, and targets that stop when the curve ends or Artisan closes. In each case, the heater stays at its last setting. While PID is on, the firmware also skips the code that reads the heater and fan knobs, and losing the Bluetooth connection doesn't turn PID off. Only the power switch then turns the heater off.

## WebSocket command protocol

Artisan sends JSON messages to `ws://localhost:8080`.

```json
{"command": "setHeater", "value": 75}
```

### Supported commands

| Command | Value type | Value range | Description |
| --- | --- | --- | --- |
| `getData` | None | None | Returns the latest BT, ET, heater power, and fan speed. The `data` field is empty when there is no reading from the last 5 seconds, and leaves out a probe that is broken. |
| `fanUp` | None | None | Increases fan speed using the device firmware step. |
| `fanDown` | None | None | Decreases fan speed using the device firmware step. |
| `setFan` | Integer | 0 to 100 | Sets fan speed to an absolute percentage. |
| `fanStep` | Integer | Signed delta | Adjusts fan speed by a custom increment, clamped to 0 to 100. |
| `heaterUp` | None | None | Increases heater power using the device firmware step. |
| `heaterDown` | None | None | Decreases heater power using the device firmware step. |
| `setHeater` | Integer | 0 to 100 | Sets heater power to an absolute percentage. 0 also turns PID off. |
| `heaterStep` | Integer | Signed delta | Adjusts heater power by a custom increment, clamped to 0 to 100. |
| `pidOn` | None | None | Enables roaster PID temperature regulation. Refused while the fan is below 30%. |
| `pidOff` | None | None | Disables roaster PID temperature regulation, which also sets the heater to 0. |
| `setPID` | Float | Above 0, up to 250 | Sets the PID target temperature in degrees Celsius. Refused after `pidOff` or `setHeater` 0, until the next `pidOn`. |

### Command lifecycle and execution guarantees

- **Immediate response.** Commands return `{"status": "accepted"}` immediately and execute in the background.
- **No roaster.** Artisan stays connected while the bridge is stopped, searching or reconnecting. `getData` then returns an empty `data` field, and every other command returns an error.
- **Write pacing.** Hardware writes are spaced at least 1.0 second apart based on previous execution timestamps.
- **Command supersession.** A new command of a given type cancels any pending write of that same type.
- **Telemetry echo confirmation.** `setFan`, `setHeater` and `pidOff` commands poll roaster telemetry notifications. If the roaster does not report the requested target within 5.0 seconds, the bridge retries the write once.
- **Repeated readings.** After `pidOff`, `setHeater` 0, Stop or Reconnect, the bridge ignores a `setHeater` value that matches one of the last three heater readings it gave Artisan. The settings files from before 30 December 2026 could make Artisan send such old readings back as commands.
- **Accumulative stepping.** `fanStep` and `heaterStep` resolve relative to the latest pending target rather than lagging telemetry. Rapid button clicks accumulate accurately without losing intermediate steps.

## Troubleshooting from source

### Port 8080 is already in use

Another program has the port, most likely another copy of the bridge. Stop it and start the bridge again. On macOS and Linux, this command shows which program it is:

```bash
lsof -nP -iTCP:8080 -sTCP:LISTEN
```

### "Ignored a connection that was not a WebSocket client"

This message is harmless. Something other than Artisan, such as a browser tab or a port check, opened the port and closed it again. Earlier versions printed a long `opening handshake failed` traceback for the same event.

### macOS is blocking Bluetooth

macOS grants Bluetooth to the app that the bridge runs in, such as Terminal, and not to the bridge itself. Allow that app in **System Settings > Privacy & Security > Bluetooth**, then quit and reopen it.

### Connection drops frequently

- Check Bluetooth signal strength and remove physical obstructions.
- Ensure no other application or phone is connected to the roaster.
- Restart the bridge with `--log-level debug` to inspect reconnection events.

### Commands do not take effect

- Verify the WebSocket telemetry payload reports `"status": "Connected"`.
- Check bridge terminal logs for hardware write errors or rejection notices.
- Avoid sending conflicting inputs faster than the 1.0 second hardware pacing window.

## Architecture

- [`main.py`](../main.py) runs the bridge in a terminal.
- [`app.py`](../app.py) runs the bridge in a window, and is what the releases contain.
- [`src/bridge.py`](../src/bridge.py) runs the parts below, handles Start, Stop and Reconnect, and turns the heater off before it disconnects.
- [`src/websocket_server.py`](../src/websocket_server.py) runs the WebSocket server and broadcasts telemetry packets.
- [`src/command_handler.py`](../src/command_handler.py) validates client commands, resolves relative steps, and manages retry queues.
- [`src/ble_client.py`](../src/ble_client.py) manages BLE discovery, connections, telemetry callbacks, and idle keepalive tasks.
- [`src/machine.py`](../src/machine.py) encodes TC4-compatible serial commands, decodes telemetry strings, and enforces write pacing.
- [`packaging/`](../packaging) builds, tests, and zips the app.

## Development

### Running verification tools

Run the verification suite from the repository root:

```bash
uv run pyrefly check    # Type checking
uv run ruff check .     # Linter
uv run ruff format .    # Formatter
uv run pytest           # Unit tests
```

To try the window app without a roaster, run it against a simulated one:

```bash
uv run python -m tests.fake_roaster
```

The tests also make this roaster miss commands, drop the link in the middle of one, or keep a link open that carries nothing. See [`tests/test_connection_controls.py`](../tests/test_connection_controls.py).

### Releasing

1. Change `__version__` in `src/__init__.py`, and `version` in `pyproject.toml` to match. Then run `uv lock`.
2. Update `packaging/release-notes.md`.
3. After merging, push a tag such as `v0.1.0`.

GitHub then builds and starts the app on macOS, Windows, and Linux, and drafts a release with the zips. Try the app on a real roaster before you publish the draft.

### Git pre-commit hook

To enforce code checks before every commit, install the pre-commit hook:

```bash
uv run pre-commit install
```

To run all checks manually across the repository:

```bash
uv run pre-commit run --all-files
```
