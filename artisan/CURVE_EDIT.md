# Draw your own roast curve

[Back to the start page](../README.md)

A curve tells the roaster which bean temperature to reach at each moment. Start from the sample curve, or from any roast you saved, and change it in Artisan's Designer. You don't need the roaster for this.

The pictures show Artisan 5 on Linux. Mac and Windows look slightly different.

## 1. Open a curve

Choose **File > Open** and pick a curve, such as [`Reference Curve (no fan).alog`](Reference%20Curve%20(no%20fan).alog). To download that file, open the link and click **Download raw file** above the text.

## 2. Open the Designer

1. Choose **Tools > Designer**.

   <p><img src="../docs/images/curve-designer-menu.png" width="460" alt="Artisan's Tools menu, with Designer highlighted"></p>

2. Artisan asks for the number of spline nodes, which are the points you can drag. Keep 10 and click **OK**. Fewer points make a simpler curve.

   <p><img src="../docs/images/curve-nodes.png" width="310" alt="The Designer Spline Fit window, set to 10 nodes"></p>

## 3. Change the curve

Drag the points on the blue line, which is the bean temperature. Drag up or down to change the temperature, and left or right to change the time. If a point doesn't move, try again.

<p><img src="../docs/images/curve-drag.png" width="800" alt="Artisan's Designer, with one point of the blue line being dragged"></p>

Keep the line rising without jumps or dips. The heater follows them. The thin blue line shows how fast the temperature rises.

Leave the red line at 0. The settings files here don't use it.

To type exact numbers, right-click the graph and choose **Config**. Change the times and BT values, click **Apply**, then **Close**.

<p><img src="../docs/images/curve-config.png" width="380" alt="The Designer Config window, with a time, BT and ET value for each stage of the roast"></p>

The bridge ignores targets above 250 °C.

## 4. Save it

1. Right-click the graph, choose **Exit**, and click **OK**.
2. Choose **File > Save As** and give the curve a new name.

## 5. Use it

Load the curve before your next roast. The [roasting page](../docs/roast.md#2-choose-a-curve-or-roast-by-hand) shows how. Try a new curve without beans first.
