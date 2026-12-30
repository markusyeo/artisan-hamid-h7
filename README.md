# Hamid H7 Bridge

Connects a Hamid H7 or H7s coffee roaster to [Artisan](https://artisan.tools), the free roasting software, over Bluetooth.

[![Latest release](https://img.shields.io/github/v/release/markusyeo/artisan-hamid-h7)](https://github.com/markusyeo/artisan-hamid-h7/releases/latest) [![Build](https://github.com/markusyeo/artisan-hamid-h7/actions/workflows/build.yml/badge.svg?branch=master)](https://github.com/markusyeo/artisan-hamid-h7/actions/workflows/build.yml) [![MIT license](https://img.shields.io/github/license/markusyeo/artisan-hamid-h7)](LICENSE)

**[Download](https://github.com/markusyeo/artisan-hamid-h7/releases/latest)** · [Set up](#set-up) · [Roast](#roast) · [When the heater stays on](#when-the-heater-stays-on) · [Problems](#problems) · [Developer guide](docs/development.md)

<p><img src="docs/images/roast.png" width="900" alt="Artisan during a roast: the bean temperature follows the template curve, with live readings on the right and fan and heater buttons below"></p>

With the bridge running, Artisan shows the bean and air temperatures, sets the fan and heater, and can follow a saved roast curve. You don't need Python or a terminal.

> [!WARNING]
> This app controls a real heater. Stay with the roaster whenever it is on, and be ready to turn the heater off at the roaster. Do your first try with no beans. If Bluetooth drops, [the heater stays on](#when-the-heater-stays-on).

## Set up

You do this once. You need a computer with Bluetooth and [Artisan](https://artisan.tools/download/) 2.8.4 or later.

### 1. Download the app

Open the [latest release](https://github.com/markusyeo/artisan-hamid-h7/releases/latest), scroll down to **Assets**, and click the zip for your computer.

| Your computer | File name ends in |
| --- | --- |
| Mac with an M1 chip or later | `mac-apple-silicon.zip` |
| Mac with an Intel chip | `mac-intel.zip` |
| Windows 10 or 11 | `windows.zip` |
| Linux | `linux.zip` |

To see which chip your Mac has, choose **Apple menu > About This Mac**.

### 2. Open the app

The app isn't signed with a paid certificate, so your computer warns you the first time.

<details>
<summary>Mac</summary>

1. Open the zip and move **Hamid H7 Bridge** to your Applications folder.
2. Open it. When macOS says it could not verify the app, click **Done**.
3. Go to **System Settings > Privacy & Security**, scroll down and click **Open Anyway**.
4. Allow Bluetooth when the app asks.

</details>

<details>
<summary>Windows</summary>

1. Right-click the zip and choose **Extract All**.
2. Open **Hamid H7 Bridge** in the extracted folder.
3. If Windows says it protected your PC, click **More info**, then **Run anyway**.

</details>

<details>
<summary>Linux</summary>

Extract the zip and run **Hamid H7 Bridge**. It needs BlueZ, which most desktop systems already have.

</details>

Turn the roaster on. After a few seconds, the window shows it as **Connected**.

<p><img src="docs/images/bridge-app.png" width="560" alt="The Hamid H7 Bridge window on a Mac. The roaster is connected and Artisan is not. Below are the Start, Stop and Reconnect buttons, and a separate Turn heater off button"></p>

### 3. Load the settings into Artisan

1. Choose **Config > Mode > Expert**. Artisan 4 and 5 hide the next menu item in the other modes. If your version has no **Mode** menu, skip this step.
2. If you use Artisan with another roaster too, choose **Help > Save Settings** first, so you can go back.
3. Choose **Help > Load Settings** and pick `Hamid H7.aset` from the folder you unzipped.

<p>
<img src="docs/images/expert-mode.png" width="430" alt="Artisan's Config menu, with Mode and then Expert highlighted">
<img src="docs/images/load-settings.png" width="420" alt="Artisan's Help menu, with Load Settings highlighted">
</p>

Fan and heat sliders appear on the left, and the bottom of the window says "Settings loaded".

<p><img src="docs/images/settings-loaded.png" width="640" alt="Artisan after loading the settings, with Fan and Heat sliders on the left"></p>

Keep Artisan in Celsius. The roaster reads every target temperature as Celsius.

> [!IMPORTANT]
> Did you download the app before 30 December 2026? Download it again and load the new settings file. With the older files, the heater could turn back on after DROP.

## Roast

### 1. Connect

Open the bridge app and wait for **Connected**. Then click **ON** in Artisan. The readings appear on the right. **ET** is the air temperature and **BT** is the bean temperature.

**Check that the temperatures show before you turn on the heat.** The heat buttons can work even when the readings don't.

<p><img src="docs/images/connected.png" width="800" alt="Artisan after pressing ON: live readings on the right, fan and heat buttons at the bottom"></p>

Keep the bridge app open while you roast. On a laptop, keep the lid open too.

### 2. Choose a curve, or roast by hand

To follow a curve, click **Load** under **TEMPLATE** and pick a roast saved in Artisan. Before Artisan 5, choose **Roast > Background**, then **Load**. The roaster then adjusts its own heater to follow the bean temperature in that curve. You still set the fan yourself.

To roast by hand, leave the template empty. If a curve is already loaded, click **Clear**.

<p><img src="docs/images/template.png" width="640" alt="The TEMPLATE panel on Artisan's start screen, with the Load button"></p>

If you have no saved roast yet, open the [sample curve](artisan/Reference%20Curve%20%28no%20fan%29.alog) and click **Download raw file** above the text. It starts with a cold roaster at 36 °C, so skip the preheating, and it reaches 199 °C after 8 minutes. It's an example, not a recipe for your beans. You can also [draw your own curve](artisan/CURVE_EDIT.md).

### 3. Set the fan and preheat

1. Set the fan to 30% or more. With a slower fan, the app refuses to follow a curve, and only the app's log says so.
2. Turn on the heat with the heat buttons. Don't click **START** yet.

<p><img src="docs/images/controls.png" width="560" alt="Fan and heat buttons at the bottom of the Artisan window, such as Fan 30 and Heat 40"></p>

### 4. Add the beans

Click **START**, add the beans, and click **CHARGE** straight away. If you wait between the two clicks, the heater follows the curve late by that time.

<p><img src="docs/images/charge.png" width="500" alt="The row of buttons below the graph after pressing START: CHARGE, DRY END, FC START, DROP, COOL END and EVENT"></p>

**If you follow a curve, check that the heater reading changes by itself and BT stays close to the curve.** The roaster can miss the command to start. The heater then stays where you set it, and the app can't tell.

To take over from the curve, click **Heat 0**, wait until the heater reads 0, and then set the heat yourself. The other heat buttons only last until the next target from the curve.

### 5. Finish

1. Click **DROP** when you release the beans, and before the curve ends. DROP turns the heater off.
2. **Check that the heater reading on the right is 0.** If it isn't, turn the heater off at the roaster. The slider on the left can show an old value for a while.
3. Let the fan cool the roaster. **COOL END** sets the fan to 100%. When the roaster is cool, click **Fan 0**.
4. Click **OFF** in Artisan, then **Quit** in the bridge app.

<p><img src="docs/images/drop.png" width="800" alt="Artisan after pressing DROP, with the heater reading 0"></p>

To keep the roast, choose **File > Save**. You can load it as a curve next time.

## When the heater stays on

In these cases the heater stays at its last setting, and you have to act.

| What happens | What to do |
| --- | --- |
| Bluetooth drops | Turn the heater off at the roaster. The app connects again by itself, but it doesn't change the heater |
| The bridge app crashes, or the computer sleeps or loses power | Turn the heater off at the roaster |
| The curve ends before you click DROP | Click **DROP**, or set the heat yourself |
| Artisan closes during a roast | Click **Turn heater off** in the bridge app |

Nothing cuts the heater if the roaster gets too hot. We found no such cut-off in the roaster's original firmware, and this app doesn't have one.

While the roaster is connected, you can turn the heater off with **DROP** or **Heat 0** in Artisan, or with **Stop**, **Reconnect**, **Turn heater off** or **Quit** in the bridge app. The fan keeps running.

## The buttons in the app

You control the roast in Artisan. These buttons are for the connection to the roaster.

| Button | What it does |
| --- | --- |
| **Stop** | Turns the heater off, checks that it reads 0, and disconnects. Another app can then use the roaster |
| **Start** | Connects to the roaster again |
| **Reconnect** | Drops the connection and makes a new one. Use it when the readings stop |
| **Turn heater off** | Turns the heater off and stays connected. Use it if Artisan stops responding |

If the heater may be on, Stop and Reconnect ask you first and then turn it off. Artisan needs no clicks. It shows no temperatures while the roaster is disconnected, and they come back by themselves.

**After Stop or Reconnect, the roast no longer follows its curve.** Set the heat yourself until you finish.

## Problems

**The app can't find the roaster.** Check that the roaster is on and close by, and that Bluetooth is on. Only one program can use the roaster at a time, so disconnect your phone and close other roasting apps. On a Mac, also check that **System Settings > Privacy & Security > Bluetooth** allows the app.

**The temperatures stop during a roast.** Click **Reconnect** in the bridge app. If the app says that the heater may be on, turn it off at the roaster.

**Artisan shows no temperatures, but the heat buttons work.** Load `Hamid H7.aset` from the latest release again.

**Artisan has no Load Settings menu item.** Choose **Config > Mode > Expert** first.

**The heater doesn't follow the curve after CHARGE.** Check that you loaded a curve and that the fan is at 30% or more, then read the log in the bridge app. If the app refused, raise the fan and set the heat yourself for this roast.

**The heater turns back on after DROP.** Turn it off at the roaster, then load the settings file from the latest release. To keep your own Artisan settings, [untick two boxes instead](artisan/README.md#the-heater-turns-back-on-after-drop).

**Port 8080 is already in use.** Another copy of the bridge is probably running. Close it and open the app again.

For anything else, click **Copy log** in the bridge app and paste it into a [new issue](https://github.com/markusyeo/artisan-hamid-h7/issues/new).

## What has been tested

| | Real H7 | Simulated roaster |
| --- | --- | --- |
| Mac app, Apple silicon | An earlier build, on one H7. Quitting it turned the heater off | Yes |
| Start, Stop and Reconnect | **Not yet** | Yes, in the middle of a roast in Artisan 5 |
| Settings file | **Not yet** | Full roasts in Artisan 5. A nearly identical earlier file worked in Artisan 2.8.4 to 5.0 |
| Windows, Linux and Intel Mac apps | **Not yet** | Automated checks only |

The Artisan pictures on this page are screenshots taken on Linux with a simulated roaster, so your windows look slightly different. We added the orange outlines.

## Related projects

- [Firmware patch for the H7](https://github.com/markusyeo/hamid-h7-firmware). It makes the temperature steps finer, about 0.25 °C instead of 1 °C. It's optional, and you still need this bridge. A failed install may need soldering to fix, so read its [risks and steps](https://github.com/markusyeo/hamid-h7-firmware#use-it) first.
- [Built-in Artisan driver](https://github.com/markusyeo/artisan/tree/hamid-h7-ble-2). It would connect Artisan to the roaster without this app. It isn't ready to use. It has only run with a simulated roaster, and it isn't part of Artisan.

## Contributing

The [developer guide](docs/development.md) covers running from source, the WebSocket commands, tests and releases. The [Artisan files page](artisan/README.md) explains each settings and curve file.

## License

[MIT](LICENSE)
