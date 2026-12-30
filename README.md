# Hamid H7 Bridge

Hamid H7 Bridge is a small app that connects a Hamid H7 or H7s coffee roaster to [Artisan](https://artisan.tools), the free roasting software. It works on Mac, Windows and Linux.

### [Download the app](https://github.com/markusyeo/artisan-hamid-h7/releases/latest)

> [!WARNING]
> This app controls a real heater. Stay with the roaster while it is on. In an emergency, use the roaster's power switch. Its knobs don't work while it follows a curve.

<p><img src="docs/images/roast.png" width="800" alt="Artisan during a roast: the bean temperature follows the template curve, with live readings on the right and fan and heater buttons below"></p>

## Start here

1. [Set up the app and Artisan](docs/setup.md). You do this once.
2. [Do a roast](docs/roast.md). Try it with no beans first.
3. [Draw your own roast curve](artisan/CURVE_EDIT.md), if you want one.

## When to use the power switch

The heater stays on in these cases, and the app can't turn it off:

- Bluetooth disconnects during a roast.
- The app crashes.
- The computer goes to sleep or loses power.

Switch the roaster off at its power switch. This also stops the fan.

The heater also stays on when the curve ends, or when you close Artisan during a roast. The app still works then, so click **Turn heater off** in the app.

The roaster doesn't switch its heater off by itself when it gets too hot. We found no such limit in its firmware, and this app has none.

We know about the knobs from reading the firmware. We haven't tried this on a real roaster.

## Fix a problem

- [The app can't find the roaster](docs/troubleshooting.md#the-app-cant-find-the-roaster)
- [The temperatures stop during a roast](docs/troubleshooting.md#the-temperatures-stop-during-a-roast)
- [Artisan shows no temperatures](docs/troubleshooting.md#artisan-shows-no-temperatures)
- [The heater doesn't follow the curve](docs/troubleshooting.md#the-heater-doesnt-follow-the-curve)
- [The heater turns back on after DROP](docs/troubleshooting.md#the-heater-turns-back-on-after-drop)

## More

- [Firmware patch](https://github.com/markusyeo/hamid-h7-firmware). You don't need it. It makes the temperature steps finer, about 0.25 °C instead of 1 °C.
- [What has been tested](docs/setup.md#what-has-been-tested)
- [Developer guide](docs/development.md)
- [MIT license](LICENSE)
