# Roast with Artisan

[Back to the start page](../README.md) · [When the heater stays on](../README.md#when-the-heater-stays-on)

You need to [set up the bridge and Artisan](setup.md) first.

> [!WARNING]
> Stay with the roaster whenever it is on, and be ready to switch it off at its power switch. While it follows a curve, its own knobs don't work. Do your first try with no beans.

## 1. Connect

Open the bridge app and wait for **Connected**. Then click **ON** in Artisan. The readings appear on the right. **ET** is the air temperature and **BT** is the bean temperature.

**Check that the temperatures show before you turn on the heat.** The heat buttons can work even when the readings don't. If no temperatures show, load `Hamid H7.aset` from the latest release again.

<p><img src="images/connected.png" width="800" alt="Artisan after pressing ON: live readings on the right, fan and heat buttons at the bottom"></p>

Keep the bridge app open while you roast. On a laptop, keep the lid open too.

## 2. Choose a curve, or roast by hand

To follow a curve, click **Load** under **TEMPLATE** and pick a roast saved in Artisan. Before Artisan 5, choose **Roast > Background**, then **Load**. The roaster then adjusts its own heater to follow the bean temperature in that curve. You still set the fan yourself.

To roast by hand, leave the template empty. If a curve is already loaded, click **Clear**.

<p><img src="images/template.png" width="640" alt="The TEMPLATE panel on Artisan's start screen, with the Load button"></p>

If you have no saved roast yet, open the [sample curve](../artisan/Reference%20Curve%20%28no%20fan%29.alog) and click **Download raw file** above the text. It starts with a cold roaster at 36 °C, so skip the preheating, and it reaches 199 °C after 8 minutes. It's an example, not a recipe for your beans. You can also [draw your own curve](../artisan/CURVE_EDIT.md).

## 3. Set the fan and preheat

1. Set the fan to 30% or more. With a slower fan, the app refuses to follow a curve, and only the app's log says so.
2. Turn on the heat with the heat buttons. Don't click **START** yet.

<p><img src="images/controls.png" width="560" alt="Fan and heat buttons at the bottom of the Artisan window, such as Fan 30 and Heat 40"></p>

## 4. Add the beans

Click **START**, add the beans, and click **CHARGE** straight away. If you wait between the two clicks, the heater follows the curve late by that time.

<p><img src="images/charge.png" width="500" alt="The row of buttons below the graph after pressing START: CHARGE, DRY END, FC START, DROP, COOL END and EVENT"></p>

**If you follow a curve, check that the heater reading changes by itself and BT stays close to the curve.** The roaster can miss the command to start. The heater then stays where you set it, and the app can't tell.

To take over from the curve, click **Heat 0**, wait until the heater reads 0, and then set the heat yourself. The other heat buttons only last until the next target from the curve.

## 5. Finish

1. Click **DROP** when you release the beans, and before the curve ends. DROP turns the heater off.
2. **Check that the heater reading on the right is 0.** If it isn't, click **Turn heater off** in the bridge app. If it still isn't 0, switch the roaster off at its power switch. The slider on the left can show an old value for a while.
3. Let the fan cool the roaster. **COOL END** sets the fan to 100%. When the roaster is cool, click **Fan 0**.
4. Click **OFF** in Artisan, then **Quit** in the bridge app.

<p><img src="images/drop.png" width="800" alt="Artisan after pressing DROP, with the heater reading 0"></p>

To keep the roast, choose **File > Save**. You can load it as a curve next time.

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

Stop, Start and Reconnect have only been tried with a simulated roaster so far.
