import asyncio
from typing import Any

import pytest

from src import command_handler
from src.command_handler import CommandHandler


class FakeBLEClient:
    """Mock BLEClient that echoes written set values into telemetry fields."""

    def __init__(self, echo: bool = True) -> None:
        self.status = "Connected"
        self.bean_temperature = 100.2
        self.environment_temperature = 25.5
        self.heater_value = 0
        self.fan_value = 0
        self.has_fresh_reading = True
        self.last_reading_time = float("inf")
        self.pid_on_sent: bool | None = None
        self.calls: list[tuple[Any, ...]] = []
        self.send_result = True
        self.echo = echo
        self.send_delay = 0.0

    async def execute_command(self, method_name: str, *args: Any) -> bool:
        if self.send_delay:
            await asyncio.sleep(self.send_delay)
        self.calls.append((method_name, *args))
        if self.send_result and self.echo:
            if method_name == "set_fan":
                self.fan_value = args[0]
            elif method_name == "set_heater":
                self.heater_value = args[0]
            elif method_name in ("heater_off", "pid_off"):
                self.heater_value = 0
        return self.send_result


def make_handler(echo: bool = True) -> tuple[CommandHandler, FakeBLEClient]:
    fake = FakeBLEClient(echo=echo)
    return CommandHandler(fake), fake  # type: ignore[arg-type]


async def drain(handler: CommandHandler) -> None:
    while handler._pending_commands:
        await asyncio.gather(*handler._pending_commands.values(), return_exceptions=True)


async def test_get_data_returns_the_latest_reading() -> None:
    handler, _ = make_handler()
    response = await handler.process_command("getData")
    assert response["status"] == "success"
    assert response["data"] == {"BT": "100.20", "ET": "25.50", "heater": 0, "fan": 0}


async def test_get_data_has_an_empty_data_field_during_an_outage() -> None:
    """Artisan freezes its last values if the field is missing, and blanks them if it is empty."""
    handler, fake = make_handler()
    fake.status = "Disconnected"
    fake.has_fresh_reading = False
    assert (await handler.process_command("getData"))["data"] == {}


async def test_get_data_leaves_out_a_broken_probe() -> None:
    handler, fake = make_handler()
    fake.bean_temperature = -263.0
    assert (await handler.process_command("getData"))["data"] == {
        "ET": "25.50",
        "heater": 0,
        "fan": 0,
    }


async def test_heater_zero_also_turns_pid_off_and_drops_waiting_heat_commands() -> None:
    handler, fake = make_handler()
    fake.fan_value = 60
    fake.heater_value = 70
    fake.send_delay = 0.05
    await handler.process_command("pidOn")
    await handler.process_command("setPID", 180)
    response = await handler.process_command("setHeater", 0)
    assert response["status"] == "accepted"
    await drain(handler)
    assert fake.calls == [("heater_off",)]
    assert fake.heater_value == 0


async def test_heater_stepped_to_zero_also_turns_pid_off() -> None:
    handler, fake = make_handler()
    fake.heater_value = 1
    await handler.process_command("heaterStep", -1)
    await drain(handler)
    assert fake.calls == [("heater_off",)]


async def test_pid_off_drops_heat_commands_waiting_for_a_retry(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """PID overwrites the heater, so a heat command stays unconfirmed and would be sent again."""
    monkeypatch.setattr(command_handler, "CONFIRMATION_TIMEOUT_SECONDS", 0.05)
    monkeypatch.setattr(command_handler, "CONFIRMATION_POLL_SECONDS", 0.01)
    handler, fake = make_handler(echo=False)
    await handler.process_command("setHeater", 40)
    await asyncio.sleep(0.02)
    await handler.process_command("pidOff")
    await asyncio.sleep(0.1)
    assert fake.calls == [("set_heater", 40), ("pid_off",)]


async def test_pid_off_is_not_repeated_once_the_heater_is_wanted_again(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(command_handler, "CONFIRMATION_TIMEOUT_SECONDS", 0.05)
    monkeypatch.setattr(command_handler, "CONFIRMATION_POLL_SECONDS", 0.01)
    handler, fake = make_handler(echo=False)
    fake.heater_value = 40
    await handler.process_command("pidOff")
    await handler.process_command("setHeater", 30)
    await drain(handler)
    assert fake.calls.count(("pid_off",)) == 1


async def test_a_reading_from_before_the_command_does_not_confirm_it(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(command_handler, "CONFIRMATION_TIMEOUT_SECONDS", 0.05)
    monkeypatch.setattr(command_handler, "CONFIRMATION_POLL_SECONDS", 0.01)
    handler, fake = make_handler()
    fake.last_reading_time = 0
    await handler.process_command("setHeater", 0)
    await drain(handler)
    assert fake.calls == [("heater_off",), ("heater_off",)]


async def test_says_so_once_when_the_curve_ends(caplog: pytest.LogCaptureFixture) -> None:
    handler, fake = make_handler()
    fake.fan_value = 50
    fake.pid_on_sent = True
    for target in (-1.0, 180.0, -1.0, -1.0):
        await handler.process_command("setPID", target)
    await drain(handler)
    assert caplog.text.count("no PID target") == 1


async def test_pid_off_does_not_interrupt_turning_the_heater_off() -> None:
    handler, fake = make_handler()
    fake.heater_value = 40
    await handler.process_command("setHeater", 0)
    await handler.process_command("pidOff")
    await drain(handler)
    assert fake.calls == [("heater_off",), ("pid_off",)]


@pytest.mark.parametrize("off", [("pidOff", None), ("setHeater", 0), ("heaterStep", -40)])
async def test_an_old_reading_does_not_turn_the_heater_back_on(off: tuple[str, Any]) -> None:
    handler, fake = make_handler()
    fake.heater_value = 40
    await handler.process_command("getData")
    await handler.process_command(*off)
    assert (await handler.process_command("setHeater", 40))["status"] == "error"
    await drain(handler)
    assert ("set_heater", 40) not in fake.calls


async def test_heat_works_again_once_artisan_has_seen_the_heater_off() -> None:
    handler, fake = make_handler()
    fake.heater_value = 40
    await handler.process_command("getData")
    await handler.process_command("setHeater", 0)
    await drain(handler)
    for _ in range(command_handler.RECENT_READINGS):
        await handler.process_command("getData")
    assert (await handler.process_command("setHeater", 40))["status"] == "accepted"
    await drain(handler)
    assert fake.heater_value == 40


@pytest.mark.parametrize("on", [("setHeater", 30), ("heaterStep", 5), ("pidOn", None)])
async def test_only_a_repeated_reading_is_ignored_after_heater_off(on: tuple[str, Any]) -> None:
    handler, fake = make_handler()
    fake.fan_value = 50
    fake.heater_value = 40
    await handler.process_command("getData")
    await handler.process_command("setHeater", 0)
    assert (await handler.process_command(*on))["status"] == "accepted"
    assert (await handler.process_command("setHeater", 40))["status"] == "accepted"
    await drain(handler)


@pytest.mark.parametrize("command", [("pidOn", None), ("setPID", 180)])
async def test_pid_needs_airflow(command: tuple[str, Any]) -> None:
    handler, fake = make_handler()
    fake.fan_value = 29
    assert "fan at 30%" in (await handler.process_command(*command))["message"]
    fake.fan_value = 30
    assert (await handler.process_command(*command))["status"] == "accepted"
    await drain(handler)


@pytest.mark.parametrize("command", [("setFan", 29), ("fanStep", -5), ("fanDown", None)])
async def test_fan_stays_up_while_pid_is_on(command: tuple[str, Any]) -> None:
    handler, fake = make_handler()
    fake.fan_value = 31
    fake.pid_on_sent = True
    assert "must stay at 30%" in (await handler.process_command(*command))["message"]
    fake.pid_on_sent = False
    assert (await handler.process_command(*command))["status"] == "accepted"
    await drain(handler)


async def test_pid_waiting_to_be_sent_counts_as_on() -> None:
    handler, fake = make_handler()
    fake.fan_value = 50
    fake.send_delay = 0.05
    await handler.process_command("pidOn")
    assert (await handler.process_command("setFan", 0))["status"] == "error"
    await drain(handler)


async def test_no_stepping_without_a_recent_reading() -> None:
    handler, fake = make_handler()
    fake.has_fresh_reading = False
    assert (await handler.process_command("fanStep", 1))["status"] == "error"
    assert fake.calls == []


async def test_nothing_but_readings_once_stopping() -> None:
    handler, fake = make_handler()
    handler.refuse_commands("Stopping")
    assert (await handler.process_command("setHeater", 50))["status"] == "error"
    assert (await handler.process_command("getData"))["status"] == "success"
    assert fake.calls == []


async def test_write_command_rejected_when_disconnected() -> None:
    handler, fake = make_handler()
    fake.status = "Disconnected"
    response = await handler.process_command("setFan", 50)
    assert response["status"] == "error"
    assert fake.calls == []


async def test_unknown_command() -> None:
    handler, _ = make_handler()
    response = await handler.process_command("brewEspresso")
    assert response["status"] == "error"


async def test_value_command_requires_value() -> None:
    handler, _ = make_handler()
    response = await handler.process_command("setFan")
    assert response["status"] == "error"


@pytest.mark.parametrize(
    ("command", "value"),
    [("setFan", 150), ("setFan", -1), ("setHeater", 101), ("setPID", 0), ("setPID", 356)],
)
async def test_out_of_range_value_rejected_before_accepting(command: str, value: int) -> None:
    handler, fake = make_handler()
    response = await handler.process_command(command, value)
    assert response["status"] == "error"
    assert "out of range" in response["message"]
    assert fake.calls == []


async def test_set_fan_accepted_and_confirmed() -> None:
    handler, fake = make_handler()
    response = await handler.process_command("setFan", 50)
    assert response["status"] == "accepted"
    await drain(handler)
    assert fake.calls == [("set_fan", 50)]


async def test_unconfirmed_command_is_retried(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(command_handler, "CONFIRMATION_TIMEOUT_SECONDS", 0.05)
    monkeypatch.setattr(command_handler, "CONFIRMATION_POLL_SECONDS", 0.01)
    handler, fake = make_handler(echo=False)
    await handler.process_command("setHeater", 40)
    await drain(handler)
    assert fake.calls == [("set_heater", 40), ("set_heater", 40)]


@pytest.mark.parametrize("off", [("setHeater", 0), ("pidOff", None)])
async def test_names_the_power_switch_when_the_heater_stays_on(
    off: tuple[str, Any], monkeypatch: pytest.MonkeyPatch, caplog: pytest.LogCaptureFixture
) -> None:
    monkeypatch.setattr(command_handler, "CONFIRMATION_TIMEOUT_SECONDS", 0.05)
    monkeypatch.setattr(command_handler, "CONFIRMATION_POLL_SECONDS", 0.01)
    handler, fake = make_handler(echo=False)
    fake.heater_value = 60
    fake.fan_value = 20  # With PID on, a slow fan does not cut the heater.
    await handler.process_command(*off)
    await drain(handler)
    assert "power switch" in caplog.messages[-1]
    assert "does not heat" not in caplog.messages[-1]


async def test_simple_command_not_retried_when_send_succeeds() -> None:
    handler, fake = make_handler()
    fake.fan_value = 50
    response = await handler.process_command("pidOn")
    assert response["status"] == "accepted"
    await drain(handler)
    assert fake.calls == [("pid_on",)]


async def test_newer_command_supersedes_pending_one() -> None:
    handler, fake = make_handler()
    fake.send_delay = 0.05
    await handler.process_command("setFan", 40)
    await handler.process_command("setFan", 50)
    assert len(handler._pending_commands) == 1
    await drain(handler)
    assert fake.calls == [("set_fan", 50)]


async def test_new_command_cancels_confirmation_wait(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(command_handler, "CONFIRMATION_TIMEOUT_SECONDS", 10.0)
    handler, fake = make_handler(echo=False)
    await handler.process_command("setFan", 40)
    await asyncio.sleep(0.05)
    assert fake.calls == [("set_fan", 40)]

    await handler.process_command("setFan", 50)
    assert len(handler._pending_commands) == 1
    fake.echo = True
    await drain(handler)
    assert fake.calls == [("set_fan", 40), ("set_fan", 50)]


async def test_step_command_resolves_to_absolute_set() -> None:
    handler, fake = make_handler()
    fake.fan_value = 40
    response = await handler.process_command("fanStep", 5)
    assert response == {"status": "accepted", "target": 45}
    await drain(handler)
    assert fake.calls == [("set_fan", 45)]


async def test_step_command_clamps_to_range() -> None:
    handler, fake = make_handler()
    fake.heater_value = 98
    response = await handler.process_command("heaterStep", 5)
    assert response["target"] == 100
    fake.fan_value = 2
    response = await handler.process_command("fanStep", -5)
    assert response["target"] == 0


async def test_step_command_validation() -> None:
    handler, fake = make_handler()
    assert (await handler.process_command("fanStep"))["status"] == "error"
    assert (await handler.process_command("fanStep", 0))["status"] == "error"
    assert (await handler.process_command("fanStep", "abc"))["status"] == "error"
    assert fake.calls == []


async def test_rapid_steps_accumulate_despite_telemetry_lag() -> None:
    handler, fake = make_handler(echo=False)
    fake.fan_value = 40
    fake.send_delay = 0.05
    r1 = await handler.process_command("fanStep", 1)
    r2 = await handler.process_command("fanStep", 1)
    r3 = await handler.process_command("fanStep", 1)
    assert (r1["target"], r2["target"], r3["target"]) == (41, 42, 43)
    fake.echo = True
    await drain(handler)
    assert fake.calls[-1] == ("set_fan", 43)


async def test_step_bases_on_pending_slider_target() -> None:
    handler, fake = make_handler(echo=False)
    fake.fan_value = 10
    fake.send_delay = 0.05
    await handler.process_command("setFan", 60)
    response = await handler.process_command("fanStep", -5)
    assert response["target"] == 55
    fake.echo = True
    await drain(handler)
    assert fake.calls[-1] == ("set_fan", 55)


async def test_step_falls_back_to_telemetry_when_idle() -> None:
    handler, fake = make_handler()
    fake.fan_value = 40
    await handler.process_command("setFan", 60)
    await drain(handler)
    assert handler._pending_targets == {}
    fake.fan_value = 60
    response = await handler.process_command("fanStep", 1)
    assert response["target"] == 61


async def test_cleanup_cancels_pending_commands() -> None:
    handler, fake = make_handler()
    fake.send_delay = 1.0
    await handler.process_command("setFan", 40)
    handler.refuse_commands("Stopping")
    assert handler._pending_commands == {}
    assert fake.calls == []
