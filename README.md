# Artisan bridge for Hamid H7 and H7s coffee roasters

A small app that connects a Hamid H7 or H7s to [Artisan](https://artisan.tools), the free roasting software. Artisan then shows live temperatures, controls the fan and heater, and can follow a roast curve. You don't need any coding.

<p><img src="docs/images/roast.png" width="900" alt="Artisan during a roast: the bean temperature follows the template curve, with live readings on the right and fan and heater buttons below"></p>

*A roast in Artisan 5, five minutes in. The pictures on this page are real screenshots, taken on Linux with a simulated roaster. Mac and Windows look slightly different. The orange outlines were added.*

**[Download the latest version](https://github.com/markusyeo/artisan-hamid-h7/releases/latest)** for Mac, Windows or Linux, then follow the steps below.

> [!WARNING]
> This app controls a real heater. Stay with the roaster whenever it is on, and be ready to turn the heater off at the roaster. Do your first try with no beans.

**On this page:** [Set up](#set-up-once) · [Roast](#roast) · [Buttons](#the-buttons-in-the-app) · [When the heater stays on](#when-the-heater-stays-on) · [Which one do you need?](#which-one-do-you-need) · [Problems](#problems) · [For developers](#for-developers)

## Set up (once)

You need the roaster, a computer with Bluetooth, and [Artisan](https://artisan.tools/download/) 2.8.4 or later.

### 1. Download the app

Open the [latest release](https://github.com/markusyeo/artisan-hamid-h7/releases/latest), scroll down to **Assets**, and click the zip for your computer.

| Your computer | File name ends in |
| --- | --- |
| Mac with an M1 chip or later | `mac-apple-silicon.zip` |
| Mac with an Intel chip | `mac-intel.zip` |
| Windows 10 or 11 | `windows.zip` |
| Linux | `linux.zip` |

Not sure which Mac you have? Choose **Apple menu > About This Mac** and look for "Apple" or "Intel" next to the chip or processor.

### 2. Open the app

Your computer warns you the first time, because the app isn't signed with a paid certificate.

- **Mac:** open the zip and move **Hamid H7 Bridge** to your Applications folder. Open it, and click **Done** when macOS says it could not verify the app. Then go to **System Settings > Privacy & Security**, scroll down and click **Open Anyway**. Allow Bluetooth when the app asks.
- **Windows:** right-click the zip and choose **Extract All**. Open **Hamid H7 Bridge** in the extracted folder. If Windows says it protected your PC, click **More info**, then **Run anyway**.
- **Linux:** extract the zip and run **Hamid H7 Bridge**. It needs BlueZ, which most desktop systems already have.

Turn the roaster on. After a few seconds, the window shows it as **Connected**.

<p><img src="docs/images/bridge-app.png" width="560" alt="The Hamid H7 Bridge window. Roaster: Connected. Artisan: Not connected. Press ON in Artisan. Below are the Start, Stop and Reconnect buttons, and a separate button, Turn heater off"></p>

### 3. Switch Artisan to Expert mode

In Artisan, choose **Config > Mode > Expert**. Artisan 4 and 5 hide the next menu item in the other modes. If your version has no **Mode** menu, skip this step.

<p><img src="docs/images/expert-mode.png" width="500" alt="Artisan's Config menu, with Mode and then Expert highlighted"></p>

### 4. Load the settings file

1. If you already use Artisan with another roaster, choose **Help > Save Settings** first, so you can go back.
2. Choose **Help > Load Settings** and pick `Hamid H7.aset` from the folder you unzipped.

<p><img src="docs/images/load-settings.png" width="460" alt="Artisan's Help menu, with Load Settings highlighted"></p>

Fan and heat sliders appear on the left, and the bottom of the window says "Settings loaded".

<p><img src="docs/images/settings-loaded.png" width="640" alt="Artisan after loading the settings, with Fan and Heat sliders on the left"></p>

Keep Artisan in Celsius. The roaster reads every target temperature as Celsius.

> [!IMPORTANT]
> **Used a version before 0.1.2?** Load the new settings file again. With the old one, the heater could turn back on after DROP.

## Roast

### 1. Connect

Open the bridge app and wait until it shows the roaster as **Connected**. Then click **ON** in Artisan. The readings appear on the right: **ET** is the air temperature and **BT** is the bean temperature.

<p><img src="docs/images/connected.png" width="800" alt="Artisan after pressing ON: live readings on the right, fan and heat buttons at the bottom"></p>

**Check that the temperatures show before you turn on the heat.** The heat buttons can work even when the readings don't.

Keep the bridge app open while you roast. If you use a laptop, keep the lid open too.

### 2. Choose a curve, or roast by hand

- **To follow a curve,** click **Load** under **TEMPLATE** and pick a roast saved in Artisan. Before Artisan 5, choose **Roast > Background**, then **Load**. The roaster then adjusts its own heater to follow the bean temperature in that curve. You still set the fan yourself.
- **To roast by hand,** leave the template empty and use the heat buttons throughout. If a curve is already loaded, click **Clear**.

<p><img src="docs/images/template.png" width="640" alt="The TEMPLATE panel on Artisan's start screen, with the Load button"></p>

No saved roast yet? Try the [sample curve](artisan/Reference%20Curve%20%28no%20fan%29.alog): open that page and click the **Download raw file** button above the text. It starts with a cold roaster, at 36 °C, so skip the preheating, and it reaches 199 °C after 8 minutes. It's an example, not a recipe for your beans. You can also [draw your own curve](artisan/CURVE_EDIT.md).

### 3. Set the fan and preheat

Use the buttons at the bottom or the sliders on the left.

<p><img src="docs/images/controls.png" width="560" alt="Fan and heat buttons at the bottom of the Artisan window, such as Fan 30 and Heat 40"></p>

- **Set the fan to 30% or more.** The next step needs it. With a slower fan, the app refuses to follow a curve, and only the app's log says so.
- **Preheat with only ON pressed.** Turn on the heat with the heat buttons, and don't click START yet.

### 4. Add the beans

Click **START**. A row of buttons appears below the graph. Add the beans and click **CHARGE** straight away. If you wait between the two, the heater follows the curve late by that time.

<p><img src="docs/images/charge.png" width="500" alt="The row of buttons below the graph after pressing START: CHARGE, DRY END, FC START, DROP, COOL END and EVENT"></p>

**If you follow a curve, check that the heater reading changes by itself and BT stays close to the curve.** The roaster can miss the command to start. If it does, the heater stays where you set it, and the app can't tell.

To take over from the curve, click **Heat 0**, wait a few seconds until the heater reads 0, and then set the heat yourself. The other heat buttons only last until the next target from the curve.

### 5. Finish

1. Click **DROP** when you release the beans, and **before the curve ends**. DROP turns the heater off.
2. **Check that the heater reading on the right is 0.** If it isn't, turn the heater off at the roaster. The slider on the left can show an old value for a while.
3. Let the fan cool the roaster. **COOL END** sets the fan to 100%. When the roaster is cool, click **Fan 0**.
4. Click **OFF** in Artisan, then **Quit** in the bridge app.

To keep the roast, choose **File > Save**. You can load it as a curve next time.

<p><img src="docs/images/drop.png" width="800" alt="Artisan after pressing DROP, with the heater reading 0"></p>

## The buttons in the app

You control the roast in Artisan. The buttons in the bridge app are for the connection to the roaster. Start, Stop and Reconnect are new in version 0.1.3.

| Button | What it does |
| --- | --- |
| **Stop** | Turns the heater off, checks that it reads 0, and disconnects. The app stays open, and another app can use the roaster |
| **Start** | Connects to the roaster again |
| **Reconnect** | Drops the connection and makes a new one. Use it when the readings stop |
| **Turn heater off** | Turns off the heater and stays connected. Use it if Artisan stops responding |

If the heater may be on, Stop and Reconnect ask you first and then turn it off. The fan keeps running.

You don't have to press anything in Artisan. It shows no temperatures while the roaster is disconnected, and they come back by themselves. **The roast no longer follows its curve after Stop or Reconnect**, so set the heat yourself until you finish.

## When the heater stays on

These turn the heater off while the roaster is connected: **DROP** and **Heat 0** in Artisan, and **Stop**, **Reconnect**, **Turn heater off** and **Quit** in the bridge app. The fan keeps running.

In these cases **the heater stays at its last setting**, so act yourself:

| What happens | What to do |
| --- | --- |
| Bluetooth drops | Turn the heater off at the roaster. The app connects again by itself, but it doesn't change the heater |
| The bridge app crashes, or the computer sleeps or loses power | Turn the heater off at the roaster |
| The curve ends before you click DROP | Click **DROP**, or set the heat yourself |
| Artisan closes during a roast | Click **Turn heater off** in the bridge app |

There is no automatic cut-off if the roaster gets too hot. We found none in the roaster's original firmware, and this app doesn't have one.

## Which one do you need?

There are three projects for using an H7 with Artisan. **Today, use this bridge.**

| | What it does | Can you use it? |
| --- | --- | --- |
| **This bridge** | A small app that connects the roaster to Artisan | **Yes**, on Mac, Windows and Linux |
| **Built-in driver** | Artisan connects to the roaster by itself, with no extra app | **Not yet.** The [code](https://github.com/markusyeo/artisan/tree/hamid-h7-ble-2) has only run with a simulated roaster, and it isn't part of Artisan |
| **[Firmware patch](https://github.com/markusyeo/hamid-h7-firmware)** | Finer temperature steps: about 0.25 °C instead of 1 °C | **Optional.** It changes the roaster itself, and a failed install may need soldering to fix. Read its [risks and steps](https://github.com/markusyeo/hamid-h7-firmware#use-it) first |

The patch doesn't connect the roaster to Artisan, so you still need the bridge. The bridge works with the roaster's original firmware too.

### What has been tested

- **On a real roaster:** the Mac app (Apple silicon), version 0.1.0, on one H7. The firmware patch, on one empty roaster up to 70 °C.
- **With a simulated roaster:** version 0.1.2, with full roasts in Artisan 5. Version 0.1.3, with Stop, Start and Reconnect in the middle of a roast. The 0.1.1 settings file, which has nearly the same content, worked in Artisan 2.8.4 to 5.0.
- **Not on a real roaster yet:** versions 0.1.2 and 0.1.3, and the Windows, Linux and Intel Mac apps.

## Problems

**The app can't find the roaster.** Check that the roaster is on and close by, and that Bluetooth is on. Only one program can use the roaster at a time, so disconnect your phone and close other roasting apps. On a Mac, also check that the app is allowed under **System Settings > Privacy & Security > Bluetooth**.

**The temperatures stop during a roast.** Click **Reconnect** in the bridge app. If the app says that the heater may be on, turn it off at the roaster.

**Another app should use the roaster.** Click **Stop** in the bridge app. Click **Start** when you want it back.

**Artisan shows no temperatures, but the heat buttons work.** Load `Hamid H7.aset` from the newest version again.

**Artisan has no Load Settings menu item.** Choose **Config > Mode > Expert** first.

**The heater doesn't follow the curve after CHARGE.** Check that a curve is loaded and the fan is at 30% or more, then read the log in the bridge app. If the app refused, raise the fan and set the heat yourself for this roast.

**The heater turns back on after DROP.** Turn it off at the roaster, then load the settings file from version 0.1.2 or later. To keep your own Artisan settings, [untick two boxes instead](artisan/README.md#the-heater-turns-back-on-after-drop).

**Port 8080 is already in use.** Another copy of the bridge is probably running. Close it and open the app again.

**Something else?** Click **Copy log** in the bridge app and paste it into a [new issue](https://github.com/markusyeo/artisan-hamid-h7/issues/new).

## For developers

- [Developer guide](docs/development.md): running from source, command-line options, the WebSocket commands, tests, releases and code layout.
- [Artisan files](artisan/README.md): what each settings and curve file is for.

## License

[MIT](LICENSE)
