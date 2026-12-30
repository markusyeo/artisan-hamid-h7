# Set up the bridge and Artisan

[Back to the start page](../README.md) · Next: [Roast](roast.md)

You do this once. You need:

- A computer with Bluetooth Low Energy (Bluetooth 4.0 or later).
- [Artisan](https://artisan.tools/download/) 2.8.4 or later.

## 1. Download the app

Open the [latest release](https://github.com/markusyeo/artisan-hamid-h7/releases/latest), scroll down to **Assets**, and click the zip for your computer.

| Your computer | File name ends in |
| --- | --- |
| Mac with an M1 chip or later | `mac-apple-silicon.zip` |
| Mac with an Intel chip | `mac-intel.zip` |
| Windows 10 or 11 | `windows.zip` |
| Linux | `linux.zip` |

To see which chip your Mac has, choose **Apple menu > About This Mac**.

## 2. Open the app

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

1. Extract the zip.
2. Run **Hamid H7 Bridge**. It needs BlueZ 5.55 or later, which most desktop systems already have.

</details>

Turn the roaster on. After a few seconds, the window shows it as **Connected**. If it doesn't:

- **Roaster not found.** Go through [these checks](../README.md#faq).
- **Port 8080 is already in use.** Close the other copy of the app and open it again.

<p><img src="images/bridge-app.png" width="560" alt="The Hamid H7 Bridge window on a Mac. The roaster is connected and Artisan is not. Below are the Start, Stop and Reconnect buttons, and a separate Turn heater off button"></p>

## 3. Load the settings into Artisan

1. Choose **Config > Mode > Expert**. Artisan 4 and 5 hide the next menu item in the other modes. If your version has no **Mode** menu, skip this step.
2. If you use Artisan with another roaster too, choose **Help > Save Settings** first, so you can go back.
3. Choose **Help > Load Settings** and pick `Hamid H7.aset` from the folder you unzipped.

<p>
<img src="images/expert-mode.png" width="430" alt="Artisan's Config menu, with Mode and then Expert highlighted">
<img src="images/load-settings.png" width="420" alt="Artisan's Help menu, with Load Settings highlighted">
</p>

Fan and heat sliders appear on the left, and the bottom of the window says "Settings loaded".

<p><img src="images/settings-loaded.png" width="640" alt="Artisan after loading the settings, with Fan and Heat sliders on the left"></p>

Keep Artisan in Celsius. The roaster reads every target temperature as Celsius.

> [!IMPORTANT]
> Did you download the app before 30 December 2026? Download it again and load the new settings file. With the older files, the heater could turn back on after DROP.

## What has been tested

| | Real H7 | Simulated roaster |
| --- | --- | --- |
| Mac app, Apple silicon | An earlier build, on one H7. Quitting it turned the heater off | Yes |
| Start, Stop and Reconnect | **Not yet** | Yes, in the middle of a roast in Artisan 5 |
| Settings file | **Not yet** | Full roasts in Artisan 5. A nearly identical earlier file worked in Artisan 2.8.4 to 5.0 |
| Windows, Linux and Intel Mac apps | **Not yet** | Automated checks only |

The Artisan pictures in these guides are screenshots taken on Linux with a simulated roaster, so your windows look slightly different. We added the orange outlines.

Next: [Roast](roast.md)
