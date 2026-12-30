# Hamid H7 Bridge

Connects a Hamid H7 or H7s coffee roaster to [Artisan](https://artisan.tools), the free roasting software, over Bluetooth.

[![Latest release](https://img.shields.io/github/v/release/markusyeo/artisan-hamid-h7)](https://github.com/markusyeo/artisan-hamid-h7/releases/latest) [![Build](https://github.com/markusyeo/artisan-hamid-h7/actions/workflows/build.yml/badge.svg?branch=master)](https://github.com/markusyeo/artisan-hamid-h7/actions/workflows/build.yml) [![MIT license](https://img.shields.io/github/license/markusyeo/artisan-hamid-h7)](LICENSE)

> [!WARNING]
> This app controls a real heater. Stay with the roaster whenever it is on, and be ready to switch it off at its power switch. Do your first try with no beans. If Bluetooth drops, [the heater stays on](#when-the-heater-stays-on), and the roaster's own knobs may not turn it off.

## Start here

| I want to... | Go to |
| --- | --- |
| Install it for the first time | [Download](https://github.com/markusyeo/artisan-hamid-h7/releases/latest), then [Set up](docs/setup.md) |
| Roast | [Roast, step by step](docs/roast.md) |
| Make my own roast curve | [Draw a curve](artisan/CURVE_EDIT.md) |
| Know when I must turn the heater off myself | [When the heater stays on](#when-the-heater-stays-on) |
| See what Stop and Reconnect do | [The buttons in the app](docs/roast.md#the-buttons-in-the-app) |
| Fix a problem | [FAQ](#faq) |
| Change the code | [Developer guide](docs/development.md) |

<p><img src="docs/images/roast.png" width="900" alt="Artisan during a roast: the bean temperature follows the template curve, with live readings on the right and fan and heater buttons below"></p>

## Quick start

1. [Download](https://github.com/markusyeo/artisan-hamid-h7/releases/latest) the zip for your computer, unzip it and open **Hamid H7 Bridge**. ([Your computer warns you the first time](docs/setup.md#2-open-the-app).)
2. In Artisan, choose **Config > Mode > Expert**, then **Help > Load Settings**, and pick `Hamid H7.aset` from the unzipped folder. You do this once. If you use Artisan with another roaster too, choose **Help > Save Settings** first.
3. Turn the roaster on and wait until the app shows **Connected**. Then click **ON** in Artisan and check that the temperatures show.
4. Set the fan to 30% or more and preheat with the heat buttons. Click **START**, add the beans, and click **CHARGE**.
5. Click **DROP** when you release the beans, and before the curve ends. Check that the heater reads 0. If it doesn't, switch the roaster off at its power switch.

The [setup](docs/setup.md) and [roasting](docs/roast.md) pages have pictures of each step.

## When the heater stays on

In these cases the heater stays at its last setting, and you have to act.

| What happens | What to do |
| --- | --- |
| Bluetooth drops | **Switch the roaster off at its power switch.** The app connects again by itself, but it doesn't change the heater |
| The bridge app crashes, or the computer sleeps or loses power | **Switch the roaster off at its power switch** |
| The curve ends before you click DROP | Click **DROP**, or set the heat yourself |
| Artisan closes during a roast | Click **Turn heater off** in the bridge app |

**Don't rely on the roaster's knobs.** While the roaster follows a curve, it ignores its heater and fan knobs, and only the power switch turns the heater off. The switch also stops the fan. We found this by reading the roaster's original firmware, and haven't tried it on a real roaster.

Nothing cuts the heater if the roaster gets too hot. We found no such cut-off in the roaster's original firmware, and this app doesn't have one.

While the roaster is connected, you can turn the heater off with **DROP** or **Heat 0** in Artisan, or with **Stop**, **Reconnect**, **Turn heater off** or **Quit** in the bridge app. The fan keeps running.

## FAQ

<details>
<summary><b>The app can't find the roaster</b></summary>

- Make sure the roaster is on and you are near it.
- Turn on your computer's Bluetooth. It must support **Bluetooth Low Energy** (Bluetooth 4.0 or later).
- Disconnect your phone from the roaster, and close other roasting apps. Only one can connect at a time.

**Mac**

- Open **System Settings > Privacy & Security > Bluetooth** and turn on **Hamid H7 Bridge**. Then quit the app and open it again.

**Windows**

- To see your Bluetooth version, open **Device Manager > Bluetooth**, right-click your Bluetooth adapter, and choose **Properties > Advanced**. The [LMP number](https://support.microsoft.com/windows/what-bluetooth-version-is-on-my-pc-f5d4cff7-c00d-337b-a642-d2d23b082793) must be 6 or higher.

**Linux**

- Run `bluetoothctl --version`. You need BlueZ 5.55 or later.

</details>

<details>
<summary><b>The temperatures stop during a roast</b></summary>

1. Click **Reconnect** in the bridge app.
2. If the app says that the heater may be on, switch the roaster off at its power switch. Its knobs don't work while it follows a curve.
3. When the temperatures are back, set the heat yourself. The roast no longer follows its curve.

</details>

<details>
<summary><b>The heater doesn't follow the curve after CHARGE</b></summary>

- Check that you loaded a curve in Artisan.
- Check that the fan is at 30% or more.
- Read the log in the bridge app. If the app refused to follow the curve, the log says why.

For this roast, raise the fan and set the heat yourself.

</details>

<details>
<summary><b>The heater turns back on after DROP</b></summary>

1. Click **Turn heater off** in the bridge app.
2. If the heater still doesn't read 0, switch the roaster off at its power switch.
3. Before the next roast, load the settings file from the latest release. To keep your own Artisan settings, [untick two boxes instead](artisan/README.md#the-heater-turns-back-on-after-drop).

</details>

<details>
<summary><b>Do I need to change the firmware?</b></summary>

No. The bridge works with the original firmware.

There is an optional [firmware patch](https://github.com/markusyeo/hamid-h7-firmware) for finer temperature steps, about 0.25 °C instead of 1 °C.

- You still need this bridge with it.
- A failed install may need soldering to fix. Read its [risks and steps](https://github.com/markusyeo/hamid-h7-firmware#use-it) first.

</details>

For anything else, click **Copy log** in the bridge app and paste it into a [new issue](https://github.com/markusyeo/artisan-hamid-h7/issues/new).

## License

[MIT](LICENSE)
