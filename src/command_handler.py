import asyncio
import logging
from collections.abc import Callable
from typing import Any

from src.ble_client import BLEClient
from src.machine import PLAUSIBLE_CELSIUS

logger = logging.getLogger(__name__)

# With PID on, the firmware appears to heat at any fan speed. With PID off, it
# cuts the heater below this fan speed by itself.
MIN_FAN_WITH_PID = 30
# Above any roast. Mostly catches Artisan running in Fahrenheit, which sends its
# background curve in Fahrenheit to a roaster that only understands Celsius.
MAX_PID_CELSIUS = 250

SIMPLE_COMMANDS: dict[str, str] = {
    "fanUp": "fan_up",
    "fanDown": "fan_down",
    "heaterUp": "heater_up",
    "heaterDown": "heater_down",
    "pidOn": "pid_on",
    "pidOff": "pid_off",
}

VALUE_COMMANDS: dict[str, tuple[str, Callable[[Any], float], Callable[[float], bool]]] = {
    "setFan": ("set_fan", int, lambda v: 0 <= v <= 100),
    "setHeater": ("set_heater", int, lambda v: 0 <= v <= 100),
    "setPID": ("set_pid", float, lambda v: 0 < v <= MAX_PID_CELSIUS),
}

# Telemetry echoes heater and fan values in use by the machine so
# these commands can be verified. The PID target is not echoed and
# directional step commands have no absolute target so neither is confirmable.
CONFIRMABLE_COMMANDS: dict[str, str] = {
    "setFan": "fan_value",
    "setHeater": "heater_value",
}

# Relative steps of any size. Artisan built-in step buttons use fixed
# increments. Each step resolves to an absolute set command so it
# flows through the confirmation pipeline.
STEP_COMMANDS: dict[str, str] = {
    "fanStep": "setFan",
    "heaterStep": "setHeater",
}
CONFIRMATION_TIMEOUT_SECONDS = 5.0
CONFIRMATION_POLL_SECONDS = 0.25
MAX_SEND_ATTEMPTS = 2

# Commands that could turn the heater back on behind a request to turn it off.
HEATING_COMMANDS = ("pidOn", "setPID", "setHeater", "heaterUp", "heaterDown")


class CommandHandler:
    """Process incoming commands and coordinate execution with the BLE client."""

    def __init__(self, ble_client: BLEClient) -> None:
        self.ble_client = ble_client
        self.accepting_commands = True
        self._pending_commands: dict[str, asyncio.Task[None]] = {}
        self._pending_targets: dict[str, tuple[str, int]] = {}

    async def process_command(self, command: str, value: Any = None) -> dict[str, Any]:
        if command == "getData":
            return self._latest_reading()

        if not self.accepting_commands:
            return {"status": "error", "message": "The bridge is stopping"}

        if self.ble_client.status != "Connected":
            return {
                "status": "error",
                "message": f"Cannot execute '{command}': BLE client is {self.ble_client.status}",
            }

        if command in VALUE_COMMANDS:
            if value is None:
                return {"status": "error", "message": f"Command '{command}' requires a value"}
            method_name, convert, is_valid = VALUE_COMMANDS[command]
            try:
                converted_value = convert(value)
            except (ValueError, TypeError, OverflowError) as e:
                return {
                    "status": "error",
                    "message": f"Invalid {command.removeprefix('set').lower()} value: {e}",
                }
            if not is_valid(converted_value):
                return {
                    "status": "error",
                    "message": f"Value {converted_value} out of range for '{command}'",
                }
            if refusal := self._refuse_low_fan(command, converted_value):
                return refusal
            if command == "setHeater" and converted_value == 0:
                self._schedule_heater_off()
            else:
                self._schedule(command, method_name, converted_value)
            return {"status": "accepted"}

        if command in STEP_COMMANDS:
            if value is None:
                return {"status": "error", "message": f"Command '{command}' requires a value"}
            try:
                delta = int(value)
            except (ValueError, TypeError, OverflowError) as e:
                return {"status": "error", "message": f"Invalid step value: {e}"}
            if delta == 0:
                return {"status": "error", "message": "Step value must be non-zero"}

            if not self.ble_client.has_fresh_reading:
                return {"status": "error", "message": "No recent reading to step from"}

            set_command = STEP_COMMANDS[command]
            method_name = VALUE_COMMANDS[set_command][0]
            # Base the step on the target of an in-flight set because telemetry lags
            # roughly one second. Rapid presses would otherwise step from the same
            # stale value. Falls back to the telemetry echo when idle.
            pending = self._pending_targets.get(set_command)
            base = (
                pending[1]
                if pending
                else getattr(self.ble_client, CONFIRMABLE_COMMANDS[set_command])
            )
            target = max(0, min(100, base + delta))
            if refusal := self._refuse_low_fan(set_command, target):
                return refusal
            if set_command == "setHeater" and target == 0:
                self._schedule_heater_off()
            else:
                self._schedule(set_command, method_name, target)
            return {"status": "accepted", "target": target}

        if command in SIMPLE_COMMANDS:
            if refusal := self._refuse_low_fan(command, None):
                return refusal
            self._schedule(command, SIMPLE_COMMANDS[command])
            return {
                "status": "accepted",
                "message": f"Command {command} accepted for execution",
            }

        logger.warning(f"Unknown command received: {command}")
        return {"status": "error", "message": f"Unknown command: {command}"}

    def _latest_reading(self) -> dict[str, Any]:
        """Answer Artisan's request for data.

        Artisan keeps showing its previous values when a reply has no data field,
        and shows a missing value when the field is there but empty. An outage
        must look like one, because the heater may still be on.
        """
        if not self.ble_client.has_fresh_reading:
            return {"status": "error", "message": "No reading from the roaster", "data": {}}
        data: dict[str, Any] = {
            "heater": self.ble_client.heater_value,
            "fan": self.ble_client.fan_value,
        }
        low, high = PLAUSIBLE_CELSIUS
        for name, celsius in (
            ("BT", self.ble_client.bean_temperature),
            ("ET", self.ble_client.environment_temperature),
        ):
            if low <= celsius <= high:
                data[name] = f"{celsius:.2f}"
        return {"status": "success", "data": data}

    def _refuse_low_fan(self, command: str, value: float | None) -> dict[str, Any] | None:
        """Refuse a command that would leave PID heating with too little air."""
        pending = self._pending_targets.get("setFan")
        fan = pending[1] if pending else self.ble_client.fan_value
        pid_on = self.ble_client.pid_on_sent or any(
            tid.startswith("pidOn_") for tid in self._pending_commands
        )

        if command in ("pidOn", "setPID") and fan < MIN_FAN_WITH_PID:
            message = f"PID needs the fan at {MIN_FAN_WITH_PID}% or more. It is at {fan}%."
        elif pid_on and (
            (command == "setFan" and value is not None and value < MIN_FAN_WITH_PID)
            # The firmware's own step is 2, and its result is not known in advance.
            or (command == "fanDown" and fan - 2 < MIN_FAN_WITH_PID)
        ):
            message = f"The fan must stay at {MIN_FAN_WITH_PID}% or more while PID is on."
        else:
            return None
        if command != "setPID":  # Artisan repeats setPID every second.
            logger.warning(f"Refused {command}. {message}")
        return {"status": "error", "message": message}

    def _cancel_pending(self, command: str) -> None:
        stale = [tid for tid in self._pending_commands if tid.startswith(f"{command}_")]
        for tid in stale:
            self._pending_commands[tid].cancel()
            del self._pending_commands[tid]

    def _schedule_heater_off(self) -> None:
        for command in HEATING_COMMANDS:
            self._cancel_pending(command)
        self._schedule("setHeater", "heater_off", expected=0)

    def _schedule(
        self, command: str, method_name: str, *args: Any, expected: int | None = None
    ) -> None:
        """Schedule a BLE write command and supersede any pending write of the same type."""
        self._cancel_pending(command)
        if expected is None and command in CONFIRMABLE_COMMANDS:
            expected = int(args[0])

        task_id = f"{command}_{asyncio.get_running_loop().time()}"
        if expected is not None:
            self._pending_targets[command] = (task_id, expected)
        self._pending_commands[task_id] = asyncio.create_task(
            self._execute_command_async(task_id, command, method_name, args, expected)
        )

    async def _execute_command_async(
        self,
        task_id: str,
        command: str,
        method_name: str,
        args: tuple[Any, ...],
        expected: int | None,
    ) -> None:
        try:
            for attempt in range(1, MAX_SEND_ATTEMPTS + 1):
                success = await self.ble_client.execute_command(method_name, *args)
                if not success:
                    logger.warning(f"{command}: send attempt {attempt} failed")
                    continue

                if expected is None:
                    logger.debug(f"{command} sent (not confirmable via telemetry)")
                    return

                if await self._await_confirmation(CONFIRMABLE_COMMANDS[command], expected):
                    logger.debug(f"{command}={expected} confirmed by telemetry")
                    return
                logger.warning(
                    f"{command}={expected} not confirmed by telemetry (attempt {attempt})"
                )

            target = "" if expected is None else f"={expected}"
            message = f"The roaster did not confirm {command}{target}. Check its screen."
            if command == "setHeater" and self.ble_client.fan_value < MIN_FAN_WITH_PID:
                message += f" It does not heat while the fan is below {MIN_FAN_WITH_PID}%."
            logger.error(message)
        except Exception as e:
            logger.error(f"Error executing async command {method_name}: {e}")
        finally:
            self._pending_commands.pop(task_id, None)
            # Only the task that recorded the target may clear it. A superseded
            # task cleanup runs after its successor has already claimed the slot.
            pending = self._pending_targets.get(command)
            if pending and pending[0] == task_id:
                del self._pending_targets[command]

    async def _await_confirmation(self, telemetry_attr: str, expected: float) -> bool:
        loop = asyncio.get_running_loop()
        deadline = loop.time() + CONFIRMATION_TIMEOUT_SECONDS
        while loop.time() < deadline:
            if getattr(self.ble_client, telemetry_attr) == expected:
                return True
            await asyncio.sleep(CONFIRMATION_POLL_SECONDS)
        return False

    async def cleanup_pending_commands(self) -> None:
        for task in self._pending_commands.values():
            if not task.done():
                task.cancel()
        self._pending_commands.clear()
