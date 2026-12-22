# Zomee W1 exterior and fit gauges

**[Print V4 of gauge 03 for the P1S](v4/W1-P1S-03-Lengthwise-v4.3mf)** to check the silicone rim at the collector end. Reuse the other three gauges. [V4 model, fit diagram and instructions](v4/README.md)

The V4 lengthwise gauge and [twin-pump gauge](case/fit-check/README.md) both passed the physical fit check. The V4 model remains in its own folder alongside the original V3 reference.

## Revision 3 archive

The estimates come from reopening and slicing the saved file in Bambu Studio 2.9.2.65. [Plain 3MF](gauges/03-Lengthwise-v3.3mf) and [SolidCraft gauge](gauges/03-Lengthwise-v3.sc) contain the same geometry.

## What changed in V3

In IMG_7236, the red arch tips upward at the cup end. The gap at the center includes this tilt. Two views around 9.2 and 9.6 seconds were aligned using the known outlines of the ring and arch. The model now stays near maximum depth farther along the clear collector before rounding down. The revised gauge includes a small V-notch for alignment. Its inner edge still allows about 0.5 mm of clearance.

| Height from the low edge of the silicone rim toward the controls | V2 model depth | V3 model depth |
| ---: | ---: | ---: |
| 20 mm | 58.6 mm | 62.3 mm |
| 30 mm | 63.2 mm | 67.7 mm |
| 40 mm | 66.4 mm | 69.7 mm |
| 50 mm | 68.7 mm | 70.0 mm |
| 70 mm | 69.8 mm | 69.8 mm |

These are model dimensions. The changes are estimates from the video. Overall width, height and depth are unchanged. The front and crosswise outlines of the two exported meshes agree within 0.05 mm. The next test in IMG_7239 showed a remaining interference at the collector end of the arch.

## Print

- The project uses a P1S with a 0.4 mm nozzle, Bambu PLA Basic and a textured PEI plate. Match the nozzle, filament and plate to your setup.
- Keep 100% scale and the saved positions. Print flat, by layer, with no supports or brim. The first and second layers are 0.20 mm each. Check for two layers and 0.40 mm total height in Preview.
- Let the plate cool before lifting the thin strips. Keep them flat when checking the pump. If a strip flexes too much, increase Z thickness alone to 0.60 mm and keep X and Y unchanged.

## Check the fit

Fold the port cover into its normal position and lay the assembled pump funnel down on a hard, flat table. Avoid pressing on the soft rim. Hold the arches upright and square to the table. Remove the flat ring so both feet of the arch rest directly on the same table. Check whether both feet sit flat without pressure. A side photo level with the middle of the pump and showing both feet will help locate any remaining gap.

| Gauge | How to use it |
| --- | --- |
| [03 · Lengthwise V3](gauges/03-Lengthwise-v3.3mf) | Put the round hole at the controls end. Center the arch down the long axis. The V-notch on the outer edge should point toward the joint between the mint housing and clear cup. |
| [04 · Crosswise](gauges/04-Crosswise.3mf) | The shorter curved arch has no hole. Check across the widest part of the cup near the housing joint. |
| [02 · Rim](gauges/02-Rim.3mf) | Lower the ring around the pump. The small hole marks the controls end. Align the wider relief with the folded cover. Stop if the ring binds. The widest opening is about 113.7 mm. |
| [01 · Depth](gauges/01-Depth-70mm.3mf) | Put the straight bridge over the highest point. If both legs touch the table, subtract the gap above the dome from 70 mm. If the dome lifts both legs, level the bridge and add the gap under the legs to 70 mm. |

The ring and arches have about 0.5 mm of clearance around the projected outline, with extra room at the cover. The arches clear the widest silhouette across the pump, so some local gaps are expected. They cannot measure the recessed shoulder or the height of the small support directly. For another revision, a straight-on photo with both legs visible is useful. A close-up of the support from the side beside a millimeter scale would help confirm its projection.

## Earlier work in V2

The V1 loft narrowed abruptly beyond the lip, then widened again. Separate housing and shield lofts now give the shell a continuous taper. The shield edge measures about 10.9 mm front to back in the model. The flat block underneath became a narrow curved rib with a wall about 1.6 mm thick. Its bottom sits 4.4 mm above the lowest point of the silicone rim. The collector has a stepped joint under the housing. The five control faces and folded cover follow the top view.

The shape was fitted to the supplied photos, especially IMG_7226, IMG_7228 and IMG_7229, and the [Zomee W1 product views](https://zomee.com/products/mothers-nature-w1-warming-wearable-breast-pump) and [collector and shield photos](https://zomee.com/products/mothers-nature-w1-kit-with-24mm-breast-shield). Scaling the product top view to 112.8 by 70 mm gives the following approximate full widths. The comparison uses the same image as the fit. Physical accuracy still needs checking.

| Distance forward from shield plane | Photo | V1 model | V2 model |
| ---: | ---: | ---: | ---: |
| 16.6 mm | 103 mm | 100 mm | 103 mm |
| 29.9 mm | 97 mm | 106 mm | 98 mm |
| 43.5 mm | 90 mm | 98 mm | 91 mm |
| 57.6 mm | 74 mm | 82 mm | 73 mm |

## Reference model

[SolidCraft](Zomee-W1.sc) and [STEP](Zomee-W1.step) each contain one closed solid. [3MF](Zomee-W1.3mf) contains the reference mesh. The shield, funnel and outer shape are approximations. The body is symmetric apart from the port cover. The funnel ends at a blind face. The control markings and collector joint are surface boundaries. Button relief, internal assemblies, material flexibility and case clearance are omitted. In this revision Z=0 is the low edge of the shield and the dome points toward negative Y.

| Parameter | Nominal value | Basis |
| --- | ---: | --- |
| Width | 112.8 mm | Dial reading in IMG_7233 |
| RimHeight | 126.3 mm | Dial reading in IMG_7234 with the port cover open |
| Depth | 70.0 mm | Owner's estimate |
| TabRise | 2.3 mm | Estimate from the folded cover in photos |
| Height | 128.6 mm | RimHeight plus TabRise |

The calipers are beside the pump in the photographs. Their readings are working dimensions. The dimensions of the silicone edge, folded cover and support are photo estimates. The owner confirmed the other dimensions after the V2 test.

## Rebuild

Use SolidCraft CLI 0.68.0. The gauge generator also uses NumPy and Shapely 2. The scripts work in millimeters.

```sh
python3 build.py --revision 3 --width 112.8 --height 126.3 --depth 70 --rise 2.3
python3 gauges.py --height 126.3 --lengthwise-only
```

The scripts regenerate the model and individual lengthwise gauge. The P1S project is a separate saved layout. For a future full set, omit `--lengthwise-only` to generate the geometry in `gauges/00-All-four-v3.3mf`. Check the plate layout and slice again after any changes.
