"""Guard the shipped Artisan .aset files against settings-load regressions.

Artisan's Help > Load Settings rejects any file without a top-level Mode key
(artisanlib/main.py settingsLoad: "not a valid settings file"). Qt stores
top-level keys in the [General] section of the INI file, so every .aset we
ship must carry Mode there or users cannot load it through the menu.
"""

import configparser
import re
from pathlib import Path

import pytest

ARTISAN_DIR = Path(__file__).resolve().parent.parent / "artisan"
ASET_FILES = sorted(ARTISAN_DIR.rglob("*.aset"))


EXTRA_PORT_KEYS = (
    "extracomport",
    "extrabaudrate",
    "extrabytesize",
    "extraparity",
    "extrastopbits",
    "extratimeout",
)


def _list_length(value: str) -> int:
    """Count the items in a list as Qt writes it to a settings file.

    Qt writes a list of one as @Variant(...), whose bytes are a type number and
    then the item count, 4 bytes each.
    """
    if not value.startswith("@Variant("):
        return len(value.split(","))
    simple = {"0": 0, "a": 7, "b": 8, "t": 9, "n": 10, "v": 11, "f": 12, "r": 13}
    data = [
        int(char[2:], 16)
        if char.startswith("\\x")
        else simple.get(char[1:], ord(char[-1]))
        if char.startswith("\\")
        else ord(char)
        for char in re.findall(r"\\x[0-9a-fA-F]+|\\.|[^\\]", value.removeprefix("@Variant("))[:8]
    ]
    assert data[:4] == [0, 0, 0, 9], f"not a list: {value}"
    return int.from_bytes(bytes(data[4:]), "big")


def _load(path: Path) -> configparser.ConfigParser:
    parser = configparser.ConfigParser(strict=False, interpolation=None)
    parser.read(path, encoding="utf-8")
    return parser


def test_aset_files_found() -> None:
    assert ASET_FILES, f"no .aset files under {ARTISAN_DIR}"


@pytest.mark.parametrize("path", ASET_FILES, ids=lambda p: p.name)
def test_aset_has_top_level_mode(path: Path) -> None:
    parser = _load(path)
    assert parser.has_option("General", "Mode"), (
        f"{path.name} has no Mode key in [General]; Artisan's Load Settings "
        "rejects it as 'not a valid settings file'"
    )


@pytest.mark.parametrize("path", ASET_FILES, ids=lambda p: p.name)
def test_aset_has_a_port_for_every_extra_device(path: Path) -> None:
    """Without them, a new Artisan shows no readings at all, while the heater buttons work.

    Artisan wants port settings for each extra device, even one that has no port,
    such as the heater and fan readings. It raises an error on every sample if the
    numbers differ. An Artisan that had an extra device before hides the problem.
    """
    parser = _load(path)
    devices = _list_length(parser.get("ExtraDev", "extradevices"))
    assert devices > 0
    ports = {
        key: _list_length(parser.get("ExtraComm", key))
        if parser.has_option("ExtraComm", key)
        else 0
        for key in EXTRA_PORT_KEYS
    }
    assert ports == dict.fromkeys(EXTRA_PORT_KEYS, devices)


@pytest.mark.parametrize("path", ASET_FILES, ids=lambda p: p.name)
def test_aset_does_not_send_readings_back_as_commands(path: Path) -> None:
    """With Action on, Artisan sends each new heater or fan reading to the roaster as a command.

    It starts 45 seconds after the last button press. The readings lag behind, so
    after DROP it could turn the heater back on.
    """
    actions = _load(path).get("Quantifiers", "eventquantifieraction")
    assert [int(action) for action in actions.split(",")] == [0, 0, 0, 0]


@pytest.mark.parametrize("path", ASET_FILES, ids=lambda p: p.name)
def test_aset_stops_artisans_own_pid(path: Path) -> None:
    """Artisan keeps the PID settings of another roaster unless the file replaces them.

    Its own PID could then move the heater slider during a roast and after DROP,
    next to the roaster's PID that these files use.
    """
    pid = _load(path)["ArduinoPID"]
    assert (pid["pidPositiveTarget"], pid["pidNegativeTarget"]) == ("0", "0")
    assert pid["pidOffDROP"] == "true"
