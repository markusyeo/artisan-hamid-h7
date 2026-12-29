This version fixes the Artisan settings file. **If you used 0.1.0, load the new `Hamid H7.aset` in Artisan again.**

With the 0.1.0 file, an Artisan that never had an extra device set up showed no readings, while the heater buttons still worked. If your Artisan already shows temperatures, you aren't affected.

The setup steps in `READ ME.txt` now match Artisan 5, where Load Settings is hidden until you choose Config > Mode > Expert. They also say to set the fan to 30% or more before CHARGE, because the app refuses PID below that. The app itself works the same as in 0.1.0.

| Computer | File |
| --- | --- |
| Mac with an M1 chip or later | `mac-apple-silicon` |
| Mac with an Intel chip | `mac-intel` |
| Windows 10 or 11 | `windows` |
| Linux | `linux` |

**This app controls a real heater. Stay with the roaster whenever it is on**, and check that Artisan shows temperatures before you turn on the heat. Quitting the app turns the heater off. If Bluetooth drops, the heater stays at its last setting, so turn it off at the roaster.

**What has been tested:** the new settings file works in Artisan 5.0.0 with a simulated roaster. The Mac app (Apple silicon) was tried on one real Hamid H7 as version 0.1.0, and quitting it turned the heater off. The Windows, Linux and Intel Mac apps start and answer Artisan in automated checks, but haven't been tried with a real roaster. For your first try, use an empty chamber and be ready to turn the heater off at the roaster.

The app isn't signed with a paid certificate, so macOS and Windows warn you the first time you open it. `READ ME.txt` explains what to click.
