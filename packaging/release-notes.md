This version fixes a heater fault. **If you used an earlier version, load the new `Hamid H7.aset` in Artisan again**, even if everything seemed to work.

With the old settings file, the heater could turn back on after DROP. Artisan was set to send the roaster's own heater readings back to it as commands, starting 45 seconds after you last pressed a heater button. If you'd rather keep your own Artisan settings, choose Config > Events > Quantifiers and untick Action for Fan and Heat. In Artisan 4 and 5, choose Config > Mode > Expert first.

## What changed

- **DROP:** the new settings file no longer sends readings back, and Artisan's own PID now also stops at DROP. The app blocks old readings too, in case you still use an old file.
- **Missed commands:** if the heater doesn't read 0 after DROP, the app sends the command again.
- **Quitting right after a heater button:** the app now turns the heater off even if the last reading still says 0. If it can't, it tells you.
- **Low fan:** if the roaster heats with the fan below 30%, the app turns the heater and PID off.
- **Setup steps:** preheat with only ON pressed, and click START just before CHARGE. Otherwise Artisan sends the curve's temperatures late.

## What isn't covered

- **Bluetooth drops:** the heater stays at its last setting. Turn it off at the roaster.
- **The curve ends, or Artisan closes during a roast:** the heater stays where it was, because the roaster's PID only adjusts it when Artisan sends a new target. Press DROP before the curve ends, or set the heater yourself.
- **The roaster misses the command that turns PID on:** the heater stays at its manual setting, and the app can't tell. After CHARGE, check that the heater follows the curve.
- **No over-temperature cut-off:** we found none in the roaster's firmware, and the app doesn't have one either.

**This app controls a real heater. Stay with the roaster whenever it is on**, and be ready to turn the heater off at the roaster.

## Downloads

| Computer | File |
| --- | --- |
| Mac with an M1 chip or later | `mac-apple-silicon` |
| Mac with an Intel chip | `mac-intel` |
| Windows 10 or 11 | `windows` |
| Linux | `linux` |

The app isn't signed with a paid certificate, so macOS and Windows warn you the first time you open it. `READ ME.txt` explains what to click.

## What has been tested

These fixes have only been tested with a simulated roaster, using the real Artisan (5.0.1 development version). The 0.1.1 settings file also loaded and worked in Artisan 2.8.4, 2.10.4, 3.0.2, 3.2.0, 3.4.0, 4.0.2, 4.2.0 and 5.0.0, apart from the DROP fault. The Mac app (Apple silicon) was tried on one real Hamid H7 as version 0.1.0. The Windows, Linux and Intel Mac apps have only passed automated checks. For your first try, use an empty chamber.
