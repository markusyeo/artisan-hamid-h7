# Set up the app and Artisan

[Back to the start page](../README.md)

You need:

- A computer with Bluetooth 4.0 or later.
- [Artisan](https://artisan.tools/download/) 2.8.4 or later.

## 1. Download the app

Open the [latest release](https://github.com/markusyeo/artisan-hamid-h7/releases/latest), scroll down to **Assets**, and click the zip for your computer.

| Your computer | File name ends in |
| --- | --- |
| Mac with an M1 chip or later | `mac-apple-silicon.zip` |
| Mac with an Intel chip | `mac-intel.zip` |
| Windows 10 or 11 | `windows.zip` |
| Linux | `linux.zip` |

To see which chip your Mac has, open the Apple menu and choose **About This Mac**.

## 2. Open the app

The app isn't signed, so Mac and Windows warn you the first time you open it.

### On a Mac

1. Open the zip and move Hamid H7 Bridge to your Applications folder.
2. Open it. When macOS says that it could not verify the app, click **Done**.
3. Open **System Settings > Privacy & Security**, scroll down, and click **Open Anyway**.
4. When the app asks for Bluetooth, click **Allow**.

### On Windows

1. Right-click the zip and choose **Extract All**.
2. Open Hamid H7 Bridge in the extracted folder.
3. If Windows says that it protected your PC, click **More info**, then **Run anyway**.

### On Linux

1. Extract the zip.
2. Run Hamid H7 Bridge. It needs BlueZ 5.55 or later.

### Check that it connects

Turn the roaster on. After a few seconds, the app shows it as Connected. If it doesn't, see [The app can't find the roaster](troubleshooting.md#the-app-cant-find-the-roaster).

<p><img src="images/bridge-app.png" width="560" alt="The Hamid H7 Bridge window on a Mac. The roaster is connected and Artisan is not. Below are the Start, Stop and Reconnect buttons, and a separate Turn heater off button"></p>

## 3. Load the settings into Artisan

If you also use Artisan with another roaster, choose **Help > Save Settings** first. Load that file to go back.

1. Choose **Config > Mode > Expert**. If your Artisan has no Mode menu, skip this step.

   <p><img src="images/expert-mode.png" width="430" alt="Artisan's Config menu, with Mode and then Expert highlighted"></p>

2. Choose **Help > Load Settings**, and pick `Hamid H7.aset` from the folder you unzipped.

   <p><img src="images/load-settings.png" width="420" alt="Artisan's Help menu, with Load Settings highlighted"></p>

3. Check that fan and heat sliders appear on the left.

   <p><img src="images/settings-loaded.png" width="640" alt="Artisan after loading the settings, with Fan and Heat sliders on the left"></p>

Keep Artisan in Celsius. The roaster reads every target temperature as Celsius.

> [!IMPORTANT]
> If you downloaded the app before 30 December 2026, download it again and load the new settings file. With the older files, the heater could turn back on after DROP.

Next, [do a roast](roast.md).

## What has been tested

On one real H7s with the upgraded fan, we tried an earlier build of the Mac app for Apple chips. Quitting it turned the heater off. We haven't tried the app on a plain H7.

These have only run with a simulated roaster:

- The Start, Stop and Reconnect buttons.
- The current settings file. We did full roasts with it in Artisan 5. An earlier file with nearly the same content worked in Artisan 2.8.4 to 5.0.

The Windows, Linux and Intel Mac apps have only passed automatic checks.

The warning that the knobs don't work while the roaster follows a curve comes from reading the firmware. We haven't tried it on a real roaster.
