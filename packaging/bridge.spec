# Build the double-click app: uv run --group build pyinstaller packaging/bridge.spec
import sys
from pathlib import Path

root = Path(SPECPATH).parent
sys.path.insert(0, str(root))
from src import __version__

NAME = "Hamid H7 Bridge"
is_mac = sys.platform == "darwin"

analysis = Analysis([str(root / "app.py")], pathex=[str(root)])
pyz = PYZ(analysis.pure)

if is_mac:
    exe = EXE(pyz, analysis.scripts, exclude_binaries=True, name=NAME, console=False)
    files = COLLECT(exe, analysis.binaries, analysis.datas, name=NAME)
    app = BUNDLE(
        files,
        name=f"{NAME}.app",
        bundle_identifier="com.github.markusyeo.artisan-hamid-h7",
        version=__version__,
        info_plist={
            # macOS ends any app that uses Bluetooth without this text.
            "NSBluetoothAlwaysUsageDescription": "Connects to your Hamid H7 roaster to read"
            " its temperatures and control its heater and fan.",
            # A napping app would stop passing readings to Artisan mid-roast.
            "LSAppNapIsDisabled": True,
            "NSHighResolutionCapable": True,
        },
    )
else:
    # One file, because people run a program from inside the zip without extracting it.
    exe = EXE(
        pyz, analysis.scripts, analysis.binaries, analysis.datas, name=NAME, console=False
    )
