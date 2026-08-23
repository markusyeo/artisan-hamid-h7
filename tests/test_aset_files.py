"""Guard the shipped Artisan .aset files against settings-load regressions.

Artisan's Help > Load Settings rejects any file without a top-level Mode key
(artisanlib/main.py settingsLoad: "not a valid settings file"). Qt stores
top-level keys in the [General] section of the INI file, so every .aset we
ship must carry Mode there or users cannot load it through the menu.
"""

import configparser
from pathlib import Path

import pytest

ARTISAN_DIR = Path(__file__).resolve().parent.parent / "artisan"
ASET_FILES = sorted(ARTISAN_DIR.rglob("*.aset"))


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
