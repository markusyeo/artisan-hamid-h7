# Artisan bridge for Hamid H7 and H7s coffee roasters

A local bridge connecting the Hamid H7 and H7s coffee roaster to [Artisan](https://github.com/artisan-roaster-scope/artisan). The bridge communicates with the roaster over Bluetooth Low Energy and provides a WebSocket server on `localhost:8080` for Artisan telemetry and control.

```
+-------------------+           +-----------------------+           +-------------------+
|  Hamid H7 / H7s   |  <--BLE-> |  Artisan BLE Bridge   |  <-WS->   |      Artisan      |
|  Coffee Roaster   |           |  (localhost:8080)     |           |   Roaster Scope   |
+-------------------+           +-----------------------+           +-------------------+
```

## Download

Get the app for your computer from the [latest release](https://github.com/markusyeo/artisan-hamid-h7/releases/latest). The zip has the app, the Artisan settings file, and a `READ ME.txt` with three setup steps. You don't need Python or a terminal.

The app is a small window that shows whether the roaster and Artisan are connected, the current readings, and a button to turn the heater off. It isn't signed with a paid certificate, so macOS and Windows warn you the first time you open it. `READ ME.txt` explains how to get past that.

To run the bridge from source instead, follow [Installation](#installation).

## Safety

The bridge controls a real heater, so stay with the roaster whenever it is on.

- **Stopping the bridge turns the heater off.** It also turns PID off, waits for the roaster to report 0, and tells you if it doesn't. The fan keeps running. This can't work if the bridge crashes, the computer loses power, or you close a terminal window on Windows.
- **DROP turns PID and the heater off.** The bridge checks that the heater reads 0, and repeats the command once if it doesn't.
- **Heat 0 also turns PID off.** Otherwise the next PID target from Artisan turns the heater back on.
- **If Bluetooth drops, the heater stays at its last setting.** The bridge can't reach the roaster to change it, and the firmware has no timeout that we could find. Turn it off at the roaster.
- **The fan stays at 30% or more while PID is on.** The firmware cuts the heater at a lower fan speed in manual mode, but we found no such check in PID mode. If the roaster reports heat with a slower fan, the bridge turns the heater and PID off.
- **When the curve ends, the heater stays where it was.** The roaster's PID only adjusts the heater when Artisan sends a new target. The same happens if Artisan closes during a roast. Press DROP before the curve ends, or set the heater yourself.
- **The roaster can miss the command that turns PID on.** The heater then stays at its manual setting, and the bridge can't tell. After CHARGE, check that the heater follows the curve.
- **PID targets above 250 °C are refused.** Keep Artisan in Celsius, because the roaster reads every target as Celsius.
- **Web pages can't connect.** Only programs on your computer can control the roaster.

The points about the firmware come from reading its code and haven't all been tested on a roaster.

## Features

- **Artisan WebSocket server.** Listens on `localhost:8080` and streams live temperature data.
- **Automatic BLE management.** Scans for `MATCHBOX*` devices, establishes connections, and reconnects with exponential backoff.
- **Hardware control.** Controls heater power, fan speed, and PID target temperature.
- **Live telemetry.** Streams Bean Temperature (BT) and Environment Temperature (ET) readings every second.
- **Connection keepalive.** Sends periodic background writes to prevent roaster idle disconnects.
- **Honest outages.** Shows missing values in Artisan when readings stop, instead of the last ones.
- **Safe write pacing.** Paces writes by hardware timestamps to prevent roaster microcontroller buffer overflows.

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

The bridge uses port 8080, which the included Artisan settings expect. To use another port, start the bridge with `--port` and set the same port in Artisan under **Config** → **Port** → **WebSocket**. In Artisan 5, that menu item only appears after you choose **Config** → **Mode** → **Expert**.

```bash
uv run main.py --port 8090
```

### Logging options

To change log verbosity, provide the `--log-level` flag:

```bash
uv run main.py --log-level debug
```

Available levels: `debug`, `info`, `warning`, `error`, `critical`, and `none`. The default level is `info`.

## Connecting Artisan

1. Configure Artisan using the [Artisan setup guide](artisan/README.md).
2. Start the bridge with `uv run main.py`.
3. Ensure the roaster is powered on and Bluetooth is enabled on your computer.
4. In Artisan, click **ON** to begin live monitoring. Check that it shows temperatures before you turn on the heat, and preheat with only **ON** pressed.
5. Set the fan to 30% or more. The bridge refuses PID at a lower fan speed, and says so in its log. Artisan shows no message.
6. Click **START** just before **CHARGE**, which turns on PID. Artisan sends the curve's targets late by the time between the two.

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
| `setPID` | Float | Above 0, up to 250 | Sets the PID target temperature in degrees Celsius. |

### Command lifecycle and execution guarantees

- **Immediate response.** Commands return `{"status": "accepted"}` immediately and execute in the background.
- **Write pacing.** Hardware writes are spaced at least 1.0 second apart based on previous execution timestamps.
- **Command supersession.** A new command of a given type cancels any pending write of that same type.
- **Telemetry echo confirmation.** `setFan`, `setHeater` and `pidOff` commands poll roaster telemetry notifications. If the roaster does not report the requested target within 5.0 seconds, the bridge retries the write once.
- **Repeated readings.** After `pidOff` or `setHeater` 0, the bridge ignores a `setHeater` value that matches one of the last three heater readings it gave Artisan. The settings files from before 30 December 2026 could make Artisan send such old readings back as commands.
- **Accumulative stepping.** `fanStep` and `heaterStep` resolve relative to the latest pending target rather than lagging telemetry. Rapid button clicks accumulate accurately without losing intermediate steps.

## Optional firmware patch

The H7's original firmware rounds each probe reading to whole millivolts, so temperatures move in steps of about 1 °C. The bridge can't recover that detail. [hamid-h7-firmware](https://github.com/markusyeo/hamid-h7-firmware) has a patch that brings the steps down to about 0.25 °C, along with its test results, risks and remaining gaps.

You don't need the patch to use this bridge. It works with either firmware.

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

## Troubleshooting

### Port 8080 is already in use

Another program has the port, most likely another copy of the bridge. Stop it and start the bridge again. On macOS and Linux, this command shows which program it is:

```bash
lsof -nP -iTCP:8080 -sTCP:LISTEN
```

### "Ignored a connection that was not a WebSocket client"

This message is harmless. Something other than Artisan, such as a browser tab or a port check, opened the port and closed it again. Earlier versions printed a long `opening handshake failed` traceback for the same event.

### macOS is blocking Bluetooth

macOS grants Bluetooth to the app that the bridge runs in, such as Terminal, and not to the bridge itself. Allow that app in **System Settings** → **Privacy & Security** → **Bluetooth**, then quit and reopen it.

### Roaster not found

- Ensure the roaster is powered on and within Bluetooth range.
- Disconnect anything else that uses the roaster. While another program or phone is connected to it, the bridge cannot find it.
- Confirm Bluetooth is enabled on the host computer.
- Verify the roaster broadcasts a device name starting with `MATCHBOX`.

### Connection drops frequently

- Check Bluetooth signal strength and remove physical obstructions.
- Ensure no other application or phone is connected to the roaster.
- Restart the bridge with `--log-level debug` to inspect reconnection events.

### Commands do not take effect

- Verify the WebSocket telemetry payload reports `"status": "Connected"`.
- Check bridge terminal logs for hardware write errors or rejection notices.
- Avoid sending conflicting inputs faster than the 1.0 second hardware pacing window.

## Architecture

- [`main.py`](main.py) runs the bridge in a terminal.
- [`app.py`](app.py) runs the bridge in a window, and is what the releases contain.
- [`src/bridge.py`](src/bridge.py) starts and stops the parts below, and turns the heater off at the end.
- [`src/websocket_server.py`](src/websocket_server.py) runs the WebSocket server and broadcasts telemetry packets.
- [`src/command_handler.py`](src/command_handler.py) validates client commands, resolves relative steps, and manages retry queues.
- [`src/ble_client.py`](src/ble_client.py) manages BLE discovery, connections, telemetry callbacks, and idle keepalive tasks.
- [`src/machine.py`](src/machine.py) encodes TC4-compatible serial commands, decodes telemetry strings, and enforces write pacing.
- [`packaging/`](packaging) builds, tests, and zips the app.

## License

[MIT](LICENSE)
