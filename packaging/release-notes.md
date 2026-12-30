This is the first stable version. It connects a Hamid H7 or H7s to Artisan over Bluetooth, without Python or a terminal. Download the zip for your computer and follow `READ ME.txt` inside it.

> [!WARNING]
> This app controls a real heater. Stay with the roaster whenever it is on, and be ready to turn the heater off at the roaster.

> [!IMPORTANT]
> **Did you download this app before 30 December 2026?** Download it again, even if yours says 0.1.0, 0.1.1 or 0.1.2. This release replaces all of them. Then load the new `Hamid H7.aset` in Artisan. With the older settings files, the heater could turn back on after DROP.

## The buttons

- **Stop** turns the heater off, checks that it reads 0, and disconnects. The app stays open, and another app can use the roaster.
- **Start** finds the roaster and connects again. If you pressed Stop while the connection was lost and the heater was on, Start turns it off.
- **Reconnect** drops the connection and makes a new one. Use it when the readings stop. If the heater is on, the app turns it off first, or as soon as it is connected again if the old connection is stuck.
- **Turn heater off** is for when Artisan stops responding. No button turns the heater on. Do that in Artisan.

The app asks first if the heater may be on when you press Stop or Reconnect. Artisan stays connected all the time. It shows no temperatures while the roaster is disconnected, and they come back by themselves.

After Stop or Reconnect, the roast no longer follows its curve. Set the heat yourself until you finish.

## What isn't covered

- **Bluetooth drops:** the heater stays at its last setting. Turn it off at the roaster. The app connects again by itself and leaves the heater as it was. Only if the connection drops while Stop or Reconnect is turning the heater off does it finish that once it is connected again.
- **The curve ends, or Artisan closes during a roast:** the heater stays where it was, because the roaster's PID only adjusts it when Artisan sends a new target. Press DROP before the curve ends, or set the heater yourself.
- **The roaster misses the command that turns PID on:** the heater stays at its manual setting, and the app can't tell. After CHARGE, check that the heater follows the curve.
- **No over-temperature cut-off:** we found none in the roaster's firmware, and the app doesn't have one either.

## Downloads

| Computer | File |
| --- | --- |
| Mac with an M1 chip or later | `mac-apple-silicon` |
| Mac with an Intel chip | `mac-intel` |
| Windows 10 or 11 | `windows` |
| Linux | `linux` |

The app isn't signed with a paid certificate, so macOS and Windows warn you the first time you open it. `READ ME.txt` explains what to click.

## What has been tested

Start, Stop and Reconnect have only been tested with a simulated roaster, using the real Artisan (5.0.1 development version) in the middle of a roast. That includes a connection that drops while the heater is being turned off, and one that is stuck.

An earlier build of the Mac app (Apple silicon) was tried on one real Hamid H7, and quitting it turned the heater off. The Windows, Linux and Intel Mac apps have only passed automated checks. For your first try, use an empty chamber.
