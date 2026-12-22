# W1 · Cup-end fit check

**[Open gauge 03 in Bambu Studio](W1-P1S-03-Lengthwise-v4.3mf)**. Print just this arch at 100% scale. The saved P1S project uses a 0.4 mm nozzle, textured PEI plate and Bambu PLA Basic. Match the filament and plate to your setup. Reopening and slicing the project produced two 0.20 mm layers, 0.40 mm in total. Bambu Studio estimated 0.96 g of PLA and 9 min 34 s.

## Test

1. Let the print cool flat. Place the assembled pump funnel down on a flat table, with the cover folded and the ring gauge removed.
2. Put the round hole near the controls. Line up the outer V-notch with the joint between the mint housing and clear cup.
3. Hold the arch upright by its sides without pushing it down. Check whether both feet rest on the table together. A small gap along the cup is intentional.
4. If a foot lifts, record which end lifts and the gap under it in millimeters. A level side view with both feet in frame will help distinguish the first contact from the resulting tilt.

## Why the opening changed

In IMG_7238 and around 5–12 seconds of IMG_7239, the cup-side foot lifts near the transition to the silicone. Views without the gauge around 17–18 seconds help separate the silicone edge from the clear support. The V4 model rounds the lower edge into the collector over about 16 mm of depth. The V4 arch adds up to about 4 mm of room locally at the silicone corner and a small allowance around the clear support. These are trial adjustments estimated from the images. The confirmed 112.8 mm width, 126.3 mm rim height and 70 mm maximum depth remain unchanged.

![Modeled comparison of the old step and new rounded opening](Rim-fit.png)

[SolidCraft pump](Zomee-W1.sc) · [STEP](Zomee-W1.step) · [Pump mesh](Zomee-W1.3mf) · [Gauge geometry](03-Lengthwise-v4.3mf) · [SolidCraft gauge](03-Lengthwise-v4.sc)

SolidCraft and the STEP import each report one closed solid. The projected clearance between the V4 arch and the pump mesh is at least 0.43 mm. The printed V4 arch and twin-pump gauge both passed the physical fit check. A static mesh check of the two pump positions showed no interference with the existing cradle, lid or handle. The complete printed shells still need a trial fit.

## Rebuild

From the parent w1 directory, use SolidCraft CLI 0.68.0, NumPy and Shapely 2.

```sh
python3 build.py --revision 4
python3 gauges.py --revision 4
```

This regenerates the pump and gauge geometry. The Bambu Studio project is a separate saved plate.
