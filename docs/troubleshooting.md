# Fix a problem

[Back to the start page](../README.md)

## The app can't find the roaster

Try these in order.

1. Turn the roaster on, and move the computer close to it.
2. Turn on Bluetooth on the computer.
3. Disconnect your phone from the roaster, and close other roasting apps. The roaster connects to one app at a time.
4. On a Mac, open **System Settings > Privacy & Security > Bluetooth** and turn on Hamid H7 Bridge. Then quit the app and open it again.

If it still doesn't work, check that the computer has Bluetooth 4.0 or later, which is also called Bluetooth Low Energy. Microsoft explains [how to check on Windows](https://support.microsoft.com/windows/what-bluetooth-version-is-on-my-pc-f5d4cff7-c00d-337b-a642-d2d23b082793).

## The temperatures stop during a roast

1. Look at the app. If it says that the heater may be on, switch the roaster off at its power switch.
2. If it doesn't, click **Reconnect** in the app.
3. When the temperatures are back, set the heat yourself. The roaster no longer follows the curve.

## Artisan shows no temperatures

The heat buttons can still work, so turn the heat off first.

1. Check that the app shows the roaster as Connected.
2. Click **ON** in Artisan.
3. Load `Hamid H7.aset` from the latest release again. The [setup page](setup.md#3-load-the-settings-into-artisan) shows how.

## The heater doesn't follow the curve

For this roast, set the heat yourself. Before the next one:

1. Check that you loaded a curve in Artisan.
2. Set the fan to 30% or more before you click **CHARGE**. The app refuses to follow a curve with a slower fan.
3. Read the log in the app. It says when the app refused a command.

## The heater turns back on after DROP

1. Click **Turn heater off** in the app.
2. If the heater still doesn't read 0, switch the roaster off at its power switch.
3. Before the next roast, download the app again and load its settings file. Files from before 30 December 2026 have this fault.

To keep your own Artisan settings, [change two boxes instead](../artisan/README.md#the-heater-turns-back-on-after-drop).

## The app says that port 8080 is in use

Another copy of the app is probably open. Close it, then open the app again.

## Something else

Click **Copy log** in the app and paste it into a [new issue](https://github.com/markusyeo/artisan-hamid-h7/issues/new).
