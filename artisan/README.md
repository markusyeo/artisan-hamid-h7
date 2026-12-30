# Artisan files for the Hamid H7 and H7s

To set up Artisan, follow the steps with pictures in the [main README](../README.md#set-up). This page explains what each file is for. You need Artisan 2.8.4 or later.

**If you loaded a settings file before 30 December 2026, load the new one.** With the old files, the heater could turn back on after DROP. To keep your own settings instead, see [below](#the-heater-turns-back-on-after-drop).

## Which file do you need?

| File | What it is for |
| --- | --- |
| [`machines/Hamid/H7_H7s.aset`](machines/Hamid/H7_H7s.aset) | **Start with this one.** It adds the roaster, buttons and sliders, and leaves your colors and other preferences alone. The download has the same file, called `Hamid H7.aset`. |
| [`hamid-h7 (no fan).aset`](hamid-h7%20(no%20fan).aset) | The same controls plus a complete set of Artisan preferences, including colors. It replaces your own. |
| [`Reference Curve (no fan).alog`](Reference%20Curve%20(no%20fan).alog) | A sample roast to load as a template. |

"No fan" means that the curve doesn't control the fan. You set it yourself with the buttons or the slider. To draw your own curve, follow [Draw your own roast curve](CURVE_EDIT.md).

## Fan and heat buttons

- **Fan -1**, **Fan +1**, **Heat -1** and **Heat +1** change the setting by 1%.
- **Fan -**, **Fan +**, **Heat -** and **Heat +** use the larger step built into the roaster.
- The other buttons set the value they show.

## The heater turns back on after DROP

The settings files from before 30 December 2026 could make Artisan send the roaster's heater readings back to it as commands. Load the new settings file, or fix your own settings:

1. In Artisan 4 or 5, choose **Config > Mode > Expert**.
2. Choose **Config > Events**, open the **Quantifiers** tab, and untick **Action** for Fan and Heat.

If you use Artisan's own PID with another roaster, load the new file instead. It also stops that PID at DROP.
