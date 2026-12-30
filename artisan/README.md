# Artisan setup for Hamid H7 and H7s roasters

Configure Artisan to communicate with Hamid H7 and H7s coffee roasters through the WebSocket bridge. You need Artisan 2.8.4 or later.

**If you loaded a settings file before 30 December 2026, load the new one.** With the old files, the heater could turn back on after DROP. To keep your own settings instead, see [Troubleshooting](#the-heater-turns-back-on-after-drop).

## Initial setup

Complete the following steps to configure Artisan. The screenshots show an earlier version, so Artisan 5 looks different.

### 1. Load settings

1. Open Artisan.
2. In Artisan 5, select **Config** → **Mode** → **Expert**. The other modes hide **Load Settings** and **Save Settings**.
3. Select **Help** → **Load Settings**.
4. Choose `hamid-h7 (no fan).aset` from this directory.

![Load Settings](images/0.%20Load%20Settings.png)

### 2. Verify loaded settings

Loading the settings applies the Hamid H7 device configuration and preconfigured interface.

![Settings Loaded](images/1.%20Settings%20Loaded.png)

### 3. Set background curve

1. Select **Roast** → **Template**. Before Artisan 5, this was called **Background**.
2. Select `Reference Curve (no fan).alog`.
3. Artisan displays the reference roasting curve in the main chart area.

![Set Background Curve](images/2.%20Set%20Background%20Curve.png)

### 4. Start monitoring

1. Open the Hamid H7 Bridge app, or run `uv run main.py` in the project root.
2. Click **ON** to start monitoring.
3. Artisan connects to the Hamid H7 roaster through the WebSocket bridge.

![Start Monitoring](images/3.%20Start%20Monitoring.png)

### 5. Begin roasting

1. Preheat with only **ON** pressed. The heater buttons already work.
2. Set the fan to 30% or more, because **CHARGE** turns on PID and the bridge refuses PID at a lower fan speed. Artisan shows no message when that happens, but the bridge's log does.
3. Click **START** just before you add the beans, then **CHARGE**. Artisan sends the curve's PID targets late by the time between the two, and sends none until that time has passed.
4. Click **DROP** when you release the beans. It turns PID and the heater off. Check that the heater reads 0.

![Charge after clicking start](images/4.%20Charge%20after%20clicking%20start.png)

## Included configuration files

| File | Purpose |
| --- | --- |
| [`hamid-h7 (no fan).aset`](hamid-h7%20(no%20fan).aset) | Artisan settings file configured for Hamid H7 and H7s roasters with heater control. |
| [`Reference Curve (no fan).alog`](Reference%20Curve%20(no%20fan).alog) | Sample roasting profile loaded as a visual background reference. |
| [`machines/Hamid/H7_H7s.aset`](machines/Hamid/H7_H7s.aset) | Machine-only preset that configures device communication without altering user theme preferences. |

## Operational notes

- **Fine adjustment buttons.** The interface provides **Fan -1**, **Fan +1**, **Heat -1**, and **Heat +1** buttons for 1-percent adjustments. The standard **-** and **+** buttons use the larger step size built into roaster firmware. Single-step buttons require the WebSocket bridge to process `fanStep` and `heaterStep` commands.
- **Fan control state.** The default configuration disables fan control and provides heater control only.
- **Startup sequence.** Start the WebSocket server before initiating monitoring in Artisan.
- **Background curve guidance.** Background curves are optional and provide visual guidance during a roast. To edit curves, follow [CURVE_EDIT.md](CURVE_EDIT.md).

## Native support in Artisan

A driver that connects Artisan to the H7 directly, without this bridge, is being tested. It isn't part of Artisan yet, so use the bridge for now.

## Troubleshooting

If connection or monitoring issues occur, verify the following items:

1. The WebSocket server is running and connected to the Hamid H7 roaster.
2. The correct settings file is loaded in Artisan. If the heater buttons work but Artisan shows no temperatures, load the file from the newest version.
3. The Hamid H7 roaster is powered on with Bluetooth enabled.
4. For additional diagnostics, consult [README.md](../README.md).

### The heater turns back on after DROP

The settings files from before 30 December 2026 could make Artisan send the roaster's heater readings back to it as commands. Load the new settings file, or fix your own settings:

1. In Artisan 4 or 5, select **Config** → **Mode** → **Expert**.
2. Select **Config** → **Events** → **Quantifiers**, and untick **Action** for Fan and Heat.

If you use Artisan's own PID with another roaster, load the new file instead. It also stops that PID at DROP.

