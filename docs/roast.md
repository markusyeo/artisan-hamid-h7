# Do a roast

[Back to the start page](../README.md)

[Set up the app and Artisan](setup.md) first.

> [!WARNING]
> Stay with the roaster while it is on. In an emergency, use its power switch. Its knobs don't work while it follows a curve. Do your first try with no beans.

## 1. Connect

1. Open the app and wait until it shows the roaster as Connected.
2. Click **ON** in Artisan.
3. Check that temperatures appear on the right. ET is the air temperature and BT is the bean temperature.

Don't turn on the heat until you see temperatures. The heat buttons can work even when the readings don't.

<p><img src="images/connected.png" width="800" alt="Artisan after pressing ON: live readings on the right, fan and heat buttons at the bottom"></p>

Keep the app open while you roast. On a laptop, keep the lid open too.

## 2. Choose a curve, or roast by hand

With a curve, the roaster changes its own heat to match the bean temperature in the curve. You still set the fan.

1. Click **Load** under TEMPLATE. Before Artisan 5, choose **Roast > Background**, then **Load**.
2. Pick a roast you saved, or the [sample curve](../artisan/Reference%20Curve%20%28no%20fan%29.alog). To download the sample, open that link and click **Download raw file** above the text.

<p><img src="images/template.png" width="640" alt="The TEMPLATE panel on Artisan's start screen, with the Load button"></p>

The sample curve starts with a cold roaster at 36 °C, so don't preheat for it. It reaches 199 °C after 8 minutes. It is an example, not a recipe for your beans.

To roast by hand, don't load a curve. If one is loaded, click **Clear**.

## 3. Set the fan and preheat

1. Set the fan to 30% or more. The app refuses to follow a curve with a slower fan.
2. Turn on the heat with the heat buttons. Don't click START yet.

<p><img src="images/controls.png" width="560" alt="Fan and heat buttons at the bottom of the Artisan window, such as Fan 30 and Heat 40"></p>

## 4. Add the beans

1. Click **START**.
2. Add the beans and click **CHARGE** at once. If you wait, the heater follows the curve late.
3. If you use a curve, check that the heater reading changes by itself and that BT stays close to the curve. The roaster can miss the command to start, and the app can't tell.

<p><img src="images/charge.png" width="500" alt="The row of buttons below the graph after pressing START: CHARGE, DRY END, FC START, DROP, COOL END and EVENT"></p>

To take over from the curve, click **Heat 0** and wait until the heater reads 0. Then set the heat yourself.

## 5. Finish

1. Click **DROP** when you release the beans, and before the curve ends. DROP turns the heater off.
2. Check that the heater reading on the right is 0. If it isn't, click **Turn heater off** in the app. If that doesn't work, switch the roaster off at its power switch.
3. Let the fan cool the roaster. **COOL END** sets it to 100%.
4. When the roaster is cool, click **Fan 0**.
5. Click **OFF** in Artisan, then **Quit** in the app.

<p><img src="images/drop.png" width="800" alt="Artisan after pressing DROP, with the heater reading 0"></p>

To keep the roast, choose **File > Save**. You can load it as a curve next time.

## The buttons in the app

| Button | What it does |
| --- | --- |
| Stop | Turns the heater off and disconnects, so another app can use the roaster |
| Start | Connects again |
| Reconnect | Turns the heater off, disconnects and connects again |
| Turn heater off | Turns the heater off and stays connected |

The fan keeps running after all of these. After Stop or Reconnect, the roaster no longer follows the curve, so set the heat yourself.
