# Draw your own roast curve

A curve tells the roaster which bean temperature to reach at each moment. Start from the sample curve, or from any roast you saved, and change it in Artisan's Designer. You don't need the roaster for this.

The pictures show Artisan 5 on Linux. Mac and Windows look slightly different.

## 1. Open a curve

Choose **File > Open** and pick a curve, such as [`Reference Curve (no fan).alog`](Reference%20Curve%20(no%20fan).alog). To download that file, open the link and click **Download raw file** above the text.

## 2. Open the Designer

1. Choose **Tools > Designer**.

   <p><img src="../docs/images/curve-designer-menu.png" width="460" alt="Artisan's Tools menu, with Designer highlighted"></p>

2. Artisan asks how many points (nodes) to use. Keep 10 and click **OK**. Fewer points make a simpler curve.

   <p><img src="../docs/images/curve-nodes.png" width="310" alt="The Designer Spline Fit window, set to 10 nodes"></p>

## 3. Change the curve

Drag the points on the **blue line**, which is the bean temperature (BT). Up and down changes the temperature, and left and right changes the time. If a point doesn't move, try again.

<p><img src="../docs/images/curve-drag.png" width="800" alt="Artisan's Designer, with one point of the blue line being dragged"></p>

- **Keep the line rising smoothly.** The thin blue line shows how fast the temperature rises. If it jumps or dips, so does the heater.
- **Leave the red line (ET) at 0.** The settings files here don't use it. You set the fan yourself while you roast.
- **To type exact numbers,** right-click the graph and choose **Config**. Change the times and BT values, click **Apply**, then **Close**.

<p><img src="../docs/images/curve-config.png" width="380" alt="The Designer Config window, with a time, BT and ET value for each stage of the roast"></p>

The bridge ignores targets above 250 °C.

## 4. Save it

1. Right-click the graph, choose **Exit**, and click **OK**.
2. Choose **File > Save As** and give the curve a new name.

## 5. Use it

Load the curve under **TEMPLATE** before your next roast, as described in the [roasting guide](../docs/roast.md#2-choose-a-curve-or-roast-by-hand). Try a new curve without beans first.
