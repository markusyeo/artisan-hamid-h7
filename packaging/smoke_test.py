"""Start a packaged app the way a person would, and check that Artisan could use it.

Build machines have no roaster and mostly no Bluetooth, so this covers starting,
answering Artisan, and stopping:

    uv run packaging/smoke_test.py "dist/Hamid H7 Bridge"
"""

import asyncio
import json
import signal
import subprocess
import sys
import time

from websockets.asyncio.client import connect

START_SECONDS = 60


async def ask_for_data() -> dict[str, object]:
    deadline = time.monotonic() + START_SECONDS
    while True:
        try:
            artisan = await connect("ws://127.0.0.1:8080/WebSocket")
            break
        except OSError:
            if time.monotonic() > deadline:
                raise
            await asyncio.sleep(0.5)
    async with artisan:
        await artisan.send('{"command": "getData", "id": 7}')
        return json.loads(await artisan.recv())


def main() -> None:
    path = sys.argv[1]
    if path.endswith(".app"):
        # Only an app started by macOS itself uses its own Bluetooth permission.
        process = subprocess.Popen(["open", "-W", "-n", path])
    else:
        process = subprocess.Popen([path])

    try:
        answer = asyncio.run(ask_for_data())
        assert answer["id"] == 7 and answer["data"] == {}, answer
        # Bluetooth trouble shows up a few seconds after the start.
        time.sleep(8)
        assert process.poll() is None, "the app stopped by itself"
        assert asyncio.run(ask_for_data())["id"] == 7
    except BaseException:
        process.kill()
        raise

    if path.endswith(".app"):
        subprocess.run(["pkill", "-TERM", "-f", "Contents/MacOS/Hamid H7 Bridge"], check=True)
        process.wait(30)
    elif sys.platform == "win32":
        # Windows has no polite way to ask from outside. The program unpacks itself
        # and runs as a second process, so both have to go.
        subprocess.run(["taskkill", "/F", "/T", "/PID", str(process.pid)], check=True)
    else:
        process.send_signal(signal.SIGTERM)
        assert process.wait(30) == 0
    print("OK")


if __name__ == "__main__":
    main()
