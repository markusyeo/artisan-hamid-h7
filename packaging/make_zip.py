"""Put the built app, its Artisan settings and its instructions in one zip.

uv run packaging/make_zip.py mac-apple-silicon
"""

import importlib.metadata
import re
import shutil
import subprocess
import sys
import sysconfig
import tkinter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from src import __version__  # noqa: E402

DIST = ROOT / "dist"
APP_NAME = "Hamid H7 Bridge"
LICENSE_FILE = re.compile(r"(^|/)(licen[cs]e|copying|notice)[^/]*$", re.IGNORECASE)


def installed_dependencies(name: str, found: dict[str, importlib.metadata.Distribution]) -> None:
    """Collect a package and everything it needs on this system."""
    try:
        package = importlib.metadata.distribution(name)
    except importlib.metadata.PackageNotFoundError:
        return  # Needed on another system only.
    if package.name in found:
        return
    found[package.name] = package
    for requirement in package.requires or []:
        if "extra ==" not in requirement:
            installed_dependencies(re.split(r"[^\w.-]", requirement, maxsplit=1)[0], found)


def third_party_licenses() -> str:
    """Return the licences of everything packed into the app, which they require."""
    packages: dict[str, importlib.metadata.Distribution] = {}
    for name in ("bleak", "websockets"):
        installed_dependencies(name, packages)
    # Only PyInstaller's own launcher ends up in the app, not what builds it.
    packages["pyinstaller"] = importlib.metadata.distribution("pyinstaller")

    parts: list[str] = [f"{APP_NAME} contains the following software.\n"]
    for name, package in sorted(packages.items(), key=lambda item: item[0].lower()):
        files = [
            Path(str(file.locate()))
            for file in package.files or []
            if LICENSE_FILE.search(file.as_posix())
        ]
        texts = [f.read_text(encoding="utf-8", errors="replace") for f in files if f.is_file()]
        declared = next(
            (
                package.metadata[k]
                for k in ("License-Expression", "License")
                if k in package.metadata
            ),
            "No license text included",
        )
        parts.append(f"{name} {package.version}\n\n" + ("\n".join(texts) or f"{declared}\n"))

    for title, candidates in (
        (
            f"Python {sys.version.split()[0]}",
            [
                Path(sys.base_prefix) / "LICENSE.txt",
                Path(sysconfig.get_path("stdlib")) / "LICENSE.txt",
            ],
        ),
        ("Tcl/Tk", [Path(tkinter.Tcl().eval("info library")) / "license.terms"]),
    ):
        text = next((p.read_text(encoding="utf-8") for p in candidates if p.is_file()), None)
        parts.append(f"{title}\n\n{text or 'See https://docs.python.org/3/license.html'}\n")
    return f"\n{'=' * 78}\n\n".join(parts)


def main() -> None:
    folder = DIST / f"Hamid-H7-Bridge-{__version__}-{sys.argv[1]}"
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir()

    suffix = {"darwin": ".app", "win32": ".exe"}.get(sys.platform, "")
    app = DIST / f"{APP_NAME}{suffix}"
    if app.is_dir():
        shutil.copytree(app, folder / app.name, symlinks=True)
    else:
        shutil.copy2(app, folder)
    shutil.copy(ROOT / "packaging" / "READ ME.txt", folder)
    shutil.copy(ROOT / "artisan" / "machines" / "Hamid" / "H7_H7s.aset", folder / "Hamid H7.aset")
    (folder / "LICENSES.txt").write_text(third_party_licenses(), encoding="utf-8")

    archive = folder.with_name(folder.name + ".zip")
    if sys.platform == "darwin":
        # Python's zip support breaks the links inside an app, and its signature.
        subprocess.run(["ditto", "-c", "-k", "--keepParent", folder, archive], check=True)
    else:
        shutil.make_archive(str(folder), "zip", DIST, folder.name)
    print(archive)


if __name__ == "__main__":
    main()
