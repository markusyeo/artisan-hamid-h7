from dataclasses import replace

import pytest

pytest.importorskip("tkinter")

from app import ACTION_BUTTONS, ROASTER_STATES, question_before, warning_for
from src.ble_client import SWITCH_OFF
from src.bridge import Action, State, Status

ROASTING = Status(
    state="connected",
    roaster_connected=True,
    artisan_connected=True,
    has_reading=True,
    bean_temperature=180.0,
    environment_temperature=210.0,
    heater=60,
    heater_may_be_on=True,
    heater_off_waiting=False,
    heater_off_failed=False,
    fan=50,
    problem=None,
)


def test_no_warning_during_a_normal_roast() -> None:
    assert warning_for(ROASTING) is None


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        # The heater comes first, even while the bridge is still searching.
        ({"roaster_connected": False, "problem": "Roaster not found."}, SWITCH_OFF),
        ({"roaster_connected": False, "heater": 0}, f"may be on. {SWITCH_OFF}"),
        (
            {
                "roaster_connected": False,
                "heater": 0,
                "heater_may_be_on": False,
                "problem": "Roaster not found.",
            },
            "not found",
        ),
        ({"artisan_connected": False}, "Artisan is not connected"),
        ({"bean_temperature": -263.0}, "bean probe"),
        ({"environment_temperature": 4036.0}, "air probe"),
        ({"has_reading": False}, "no readings. The heater was last at 60%. Press Reconnect"),
        ({"has_reading": False, "state": "stopping"}, "last at 60%."),
        ({"heater_off_failed": True}, SWITCH_OFF),
        ({"roaster_connected": False, "heater_off_waiting": True}, f"{SWITCH_OFF} If the app"),
    ],
)
def test_warns_about_what_matters_most(change: dict[str, object], expected: str) -> None:
    assert expected in (warning_for(replace(ROASTING, **change)) or "")  # type: ignore[arg-type]


LOST = {"state": "lost", "roaster_connected": False}
OFF = {"heater": 0, "heater_may_be_on": False}


@pytest.mark.parametrize(
    ("action", "change", "expected"),
    [
        ("stop", {}, "at 60%. Stop turns it off"),
        ("stop", {"heater": 0}, "may be on. Stop turns it off"),
        ("reconnect", {}, "turns the heater off first"),
        ("stop", LOST, SWITCH_OFF),
        ("reconnect", LOST, None),
        ("stop", OFF, None),
        ("reconnect", OFF, None),
        ("start", {}, None),
    ],
)
def test_asks_before_touching_a_heater_that_is_on(
    action: Action, change: dict[str, object], expected: str | None
) -> None:
    question = question_before(action, replace(ROASTING, **change))  # type: ignore[arg-type]
    if expected is None:
        assert question is None
    else:
        assert expected in (question or "")


@pytest.mark.parametrize(
    ("state", "enabled"),
    [
        ("stopped", {"start"}),
        ("searching", {"stop", "reconnect"}),
        ("connected", {"stop", "reconnect"}),
        ("lost", {"stop", "reconnect"}),
        ("stopping", set()),
        ("reconnecting", set()),
    ],
)
def test_offers_only_the_buttons_that_make_sense(state: State, enabled: set[str]) -> None:
    assert {action for action, (_, states) in ACTION_BUTTONS.items() if state in states} == enabled
    assert ROASTER_STATES[state]
