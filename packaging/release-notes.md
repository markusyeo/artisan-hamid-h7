This version corrects the heater warnings in the app. When Bluetooth disconnected during a roast, version 0.1.0 told you to turn the heater off at the roaster. But the roaster's knobs don't work while it follows a curve. The app now tells you to use the power switch.

> [!WARNING]
> This app controls a real heater. Stay with the roaster while it is on. In an emergency, use the roaster's power switch. Its knobs don't work while it follows a curve.

To update, download the zip for your computer and replace the old app. The buttons and the Artisan settings are the same as in 0.1.0.

> [!IMPORTANT]
> If you downloaded the app before 30 December 2026, also load the new `Hamid H7.aset` in Artisan. With the older settings files, the heater could turn back on after DROP.

## When to use the power switch

The heater stays on in these cases, and the app can't turn it off:

- Bluetooth disconnects during a roast.
- The app crashes.
- The computer goes to sleep or loses power.

Switch the roaster off at its power switch. This also stops the fan.

The heater also stays on when the curve ends, or when you close Artisan during a roast. The app still works then, so click **Turn heater off** in the app.

The app doesn't switch the heater off when the roaster gets too hot, and we found nothing in the roaster's firmware that does.

## Downloads

| Your computer | File name ends in |
| --- | --- |
| Mac with an M1 chip or later | `mac-apple-silicon.zip` |
| Mac with an Intel chip | `mac-intel.zip` |
| Windows 10 or 11 | `windows.zip` |
| Linux | `linux.zip` |

The app isn't signed, so Mac and Windows warn you the first time you open it. The [setup guide](https://github.com/markusyeo/artisan-hamid-h7/blob/master/docs/setup.md) shows what to click.

## What has been tested

On one real H7s with the upgraded fan, we tried an earlier build of the Mac app for Apple chips. Quitting it turned the heater off. The H7 uses the same board.

The new warnings and the Start, Stop and Reconnect buttons have only run with a simulated roaster. The Windows, Linux and Intel Mac apps have only passed automatic checks.

The warning that the knobs don't work while the roaster follows a curve comes from reading the firmware. We haven't tried it on a real roaster.
