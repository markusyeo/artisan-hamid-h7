from dataclasses import replace

import pytest

pytest.importorskip("tkinter")

from app import warning_for
from src.bridge import Status

ROASTING = Status(
    roaster_connected=True,
    artisan_connected=True,
    has_reading=True,
    bean_temperature=180.0,
    environment_temperature=210.0,
    heater=60,
    heater_may_be_on=True,
    fan=50,
    problem=None,
)


def test_no_warning_during_a_normal_roast() -> None:
    assert warning_for(ROASTING) is None


@pytest.mark.parametrize(
    ("change", "expected"),
    [
        # The heater comes first, even while the bridge is still searching.
        ({"roaster_connected": False, "problem": "Roaster not found."}, "Turn it off at the"),
        ({"roaster_connected": False, "heater": 0}, "may be on"),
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
        ({"has_reading": False}, "no readings"),
    ],
)
def test_warns_about_what_matters_most(change: dict[str, object], expected: str) -> None:
    assert expected in (warning_for(replace(ROASTING, **change)) or "")  # type: ignore[arg-type]
