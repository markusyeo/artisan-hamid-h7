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
| Fix a problem | [FAQ](#faq) |
| Change the code | [Developer guide](docs/development.md) |

<p><img src="docs/images/roast.png" width="900" alt="Artisan during a roast: the bean temperature follows the template curve, with live readings on the right and fan and heater buttons below"></p>

## The short version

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

Click a question to open it.

### Connecting

<details>
<summary><b>The app can't find the roaster</b></summary>

Check that the roaster is on and close by, and that Bluetooth is on. Only one program can use the roaster at a time, so disconnect your phone and close other roasting apps. On a Mac, also check that **System Settings > Privacy & Security > Bluetooth** allows the app.

</details>

<details>
<summary><b>My computer says the app is unsafe</b></summary>

The app isn't signed with a paid certificate. [Set up](docs/setup.md#2-open-the-app) shows what to click on Mac and Windows.

</details>

<details>
<summary><b>The temperatures stop during a roast</b></summary>

Click **Reconnect** in the bridge app. If the app says that the heater may be on, switch the roaster off at its power switch. The knobs don't work while it follows a curve. After Reconnect the roast no longer follows its curve, so set the heat yourself.

</details>

<details>
<summary><b>How do I let another app use the roaster?</b></summary>

Click **Stop** in the bridge app. It turns the heater off and disconnects. Click **Start** to connect again.

</details>

<details>
<summary><b>It says that port 8080 is already in use</b></summary>

Another copy of the bridge is probably running. Close it and open the app again.

</details>

### Artisan

<details>
<summary><b>I can't find Load Settings in Artisan</b></summary>

Choose **Config > Mode > Expert** first. Artisan 4 and 5 hide it in the other modes.

</details>

<details>
<summary><b>Artisan shows no temperatures, but the heat buttons work</b></summary>

Turn the heat off. Then load `Hamid H7.aset` from the latest release again.

</details>

<details>
<summary><b>Which version of Artisan do I need?</b></summary>

Version 2.8.4 or later. Keep it in Celsius, because the roaster reads every target temperature as Celsius.

</details>

### Heater

<details>
<summary><b>The heater doesn't follow the curve after CHARGE</b></summary>

Check that you loaded a curve and that the fan is at 30% or more, then read the log in the bridge app. If the app refused, raise the fan and set the heat yourself for this roast.

</details>

<details>
<summary><b>The heater turns back on after DROP</b></summary>

Click **Turn heater off** in the bridge app. If the heater still doesn't read 0, switch the roaster off at its power switch. Then load the settings file from the latest release. To keep your own Artisan settings, [untick two boxes instead](artisan/README.md#the-heater-turns-back-on-after-drop).

</details>

<details>
<summary><b>What do the buttons in the app do?</b></summary>

You control the roast in Artisan. These buttons are for the connection to the roaster.

| Button | What it does |
| --- | --- |
| **Stop** | Turns the heater off, checks that it reads 0, and disconnects. Another app can then use the roaster |
| **Start** | Connects to the roaster again |
| **Reconnect** | Drops the connection and makes a new one. Use it when the readings stop |
| **Turn heater off** | Turns the heater off and stays connected. Use it if Artisan stops responding |

If the heater may be on, Stop and Reconnect ask you first and then turn it off. Artisan needs no clicks. It shows no temperatures while the roaster is disconnected, and they come back by themselves.

**After Stop or Reconnect, the roast no longer follows its curve.** Set the heat yourself until you finish.

</details>

### About the project

<details>
<summary><b>I downloaded the app before 30 December 2026. Do I need the new one?</b></summary>

Yes. Download it again, even if yours says 0.1.0, and load the new settings file. With the older files, the heater could turn back on after DROP.

</details>

<details>
<summary><b>What has been tested on a real roaster?</b></summary>

| | Real H7 | Simulated roaster |
| --- | --- | --- |
| Mac app, Apple silicon | An earlier build, on one H7. Quitting it turned the heater off | Yes |
| Start, Stop and Reconnect | **Not yet** | Yes, in the middle of a roast in Artisan 5 |
| Settings file | **Not yet** | Full roasts in Artisan 5. A nearly identical earlier file worked in Artisan 2.8.4 to 5.0 |
| Windows, Linux and Intel Mac apps | **Not yet** | Automated checks only |

The Artisan pictures in these guides are screenshots taken on Linux with a simulated roaster, so your windows look slightly different. We added the orange outlines.

</details>

<details>
<summary><b>Do I need to change the firmware?</b></summary>

No. The bridge works with the original firmware. There is an optional [firmware patch for the H7](https://github.com/markusyeo/hamid-h7-firmware). It makes the temperature steps finer, about 0.25 °C instead of 1 °C. You still need this bridge with it. A failed install may need soldering to fix, so read its [risks and steps](https://github.com/markusyeo/hamid-h7-firmware#use-it) first.

</details>

<details>
<summary><b>Can Artisan connect without this app?</b></summary>

Not yet. A [built-in Artisan driver](https://github.com/markusyeo/artisan/tree/hamid-h7-ble-2) is in progress, but it has only run with a simulated roaster, and it isn't part of Artisan.

</details>

Is your question missing? Click **Copy log** in the bridge app and paste it into a [new issue](https://github.com/markusyeo/artisan-hamid-h7/issues/new).

## License

[MIT](LICENSE)
