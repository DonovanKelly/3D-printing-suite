# W1 Level swing latches

## Wildflower Garden with the paddle latch

[Generate the personalized files locally](#cad-and-rebuild).
Open `garden/W1-Garden-Paddle.html` to inspect the case.
Use `garden/W1-P1S-Garden-Paddle.3mf` for printing.

The paddle passed the printed latch test. Both shells now have the Garden flowers. Two stems and two dots move clear of the new pivots. The lid keeps the butterfly and the original name and number. The base keeps the rosette.

Select **Engraving** to see the back of the lid. The preview adds contrast to the cuts. The P1S project uses one filament. Keep the project and preview private because they contain contact information.

Open the 3MF as a project in Bambu Studio. Keep the scale at 100% and use the saved supports.

| Plate | Part | Estimated PLA | Estimated time | When to print |
| --- | --- | ---: | ---: | --- |
| 1 | [Garden cradle](garden/W1-Garden-Paddle-Cradle.3mf) | 100.37 g | 3 h 15 min | Required |
| 2 | Local lid (`garden/W1-Garden-Paddle-Lid.3mf`) | 130.50 g | 3 h 46 min | Required |
| 3 | Folding handle | 7.53 g | 20 min | Skip if you have the Level handle. |
| 4 | Paddle | 3.54 g | 14 min | Skip if you reuse the test paddle. |

Bambu Studio sliced all four plates without warnings. Each shell is one closed solid. The minimum sampled wall thickness under the cuts was 1.42 mm on the cradle and 1.48 mm on the lid. The rear engraving is 0.42 mm deep. The model passed the paddle release and lid opening checks. The engraved case still needs a physical fit check.

## Compare the original latch options

[Try the 3D model](W1-Latches.html) · [Print all three latches and the mounts](W1-P1S-Latch-Test.3mf) · [Open the plain P1S case project](W1-P1S-Swing.3mf)

The curved back of the paddle gives your fingertip a lip to pull. It extends 10 mm less than the loop. The short tab uses the least space.

All three latches pivot on the lid. Press the lower tab against the cradle. The two spring arms spread over the catch and snap back behind its wide head. The bar below the catch resists lid lift. Pull the tab toward you to release the latch. It stays on the lid.

![Latches on the Level case. From left to right, the short tab, paddle and loop.](W1-Latches.png)

| Latch from left to right | Pivot to end | Arm width | What to compare |
| --- | ---: | ---: | --- |
| [Short tab](Short.3mf) | 34 mm | 1.80 mm | The thinnest arms should flex most easily. Check that you can reach under the short edge. |
| [Paddle](Paddle.3mf) | 40 mm | 2.20 mm | The front has three grip grooves. Check the lip with one fingertip. |
| [Loop](Loop.3mf) | 50 mm | 2.55 mm | The 17.8 × 15 mm opening gives more grip. Check that the longer tab stays clear of other items. |

All three fit the same new mounts. The arm width and pull shape both change. The test compares the complete latches. Actual release force, sound and wear remain unknown.

## Test the latch

The [P1S test plate](W1-P1S-Latch-Test.3mf) includes two short sections of the new case. The flat feet are print aids. The three latches transfer to the full case. Bambu Studio estimates **23.6 g of PLA and 52 minutes** including supports and startup.

Use two **M3 × 16 mm countersunk socket screws** and two M3 hex nuts. The model uses 90° heads and nuts that measure 5.5 mm across the flats and 2.4 mm thick. Include the head when you measure each screw.

1. Open the test plate as a project in Bambu Studio at 100% scale.
2. Keep the saved print orientation and support settings.
3. After printing, remove the supports from the two wall sections.
4. Clear the pivot holes, nut slots, spring slots and underside of the catch.
5. Hold the lid section with the print foot at the top and the hinge mounts toward you.
6. Insert one nut into each front slot with the flats at the top and bottom.
7. Put the paddle barrel between the mounts with the grip grooves toward you.
8. Insert one screw from each outer end toward the center.
9. Tighten each screw by hand until the head seats.
10. Check that the paddle swings freely.
11. Stand the cradle section on its print foot with the catch toward you.
12. Hold the two seam edges together with the sides flush.
13. Swing the paddle down.
14. Press the grooved end inward until both arms pass the catch.
15. Gently lift the lid section to check engagement.
16. Pull the bottom lip toward you until the arms clear the catch.
17. Swing the paddle away before you lift the lid section.

![The paddle holds the catch, clears it, then swings out on the two lid pivots.](W1-Release.png)

Repeat the test ten times for each latch. Use the same screws and nuts. Check that both arms return to their original positions. Stop if a spring stays bent, turns white or cracks. Reject a latch that binds or releases when you gently lift the lid.

## Fit the full case

**Print the new lid and cradle as a pair.** The [original Level case](../README.md) and the [earlier Garden case](../engraved/garden/README.md) use sliding rails. The paddle needs the new hinge mounts and catch. The pump seats, rim joints, rear hinges and folding handle keep their Level dimensions. The table below is for the plain case.

| [P1S plate](W1-P1S-Swing.3mf) | Part | Estimated PLA | Estimated time | When to print |
| --- | --- | ---: | ---: | --- |
| 1 | [Cradle](Cradle.3mf) | 101.81 g | 2 h 10 min | Required |
| 2 | [Lid](Lid.3mf) | 130.46 g | 2 h 58 min | Required |
| 3 | Folding handle | 7.53 g | 20 min | Reuse the Level handle if available. |
| 4 | Paddle | 3.54 g | 14 min | Skip this plate if you use a latch from the test. |

Use two M3 × 20 mm screws for the rear hinges and two M3 × 20 mm screws for the handle. Use one M3 nut per screw. Follow the [Level handle and rear hinge instructions](../../twin-hinge/README.md#try-the-mechanism-first) for these two joints only. Install the front latch as on the test pieces.

Hold the latch out as you lower the lid. Seat all four rim joints before you press the tab. In the preview, the green latch moves and the light-colored catch stays fixed. The project uses one filament.

This prototype has no carrying load rating. Test the assembled case empty first. Use a dummy load over a soft surface before you consider carrying the pumps by the handle.

## Model and print checks

- SolidCraft found no overlap in the closed paddle assembly. The STEP file reopened as four closed bodies. The assembly mesh export flagged narrow triangles on five lid faces. Each part in both P1S projects passed the closed-volume check.
- With the pivots centered, the spring model predicts about 1.2 mm of outward travel at each tip. It assumes a cantilever bend. It does not predict holding force.
- All three latches blocked a 0.35° lid lift in the closed model. Each latch cleared the mounts through 130° of rotation with the modeled spring movement.
- With each latch held at 85°, the lid cleared the cradle through 180°. Both W1 pump models passed insertion at 108°. Minimum sampled lid clearance was 1.75 mm.
- The P1S projects use PLA Basic, a 0.4 mm nozzle and 0.20 mm layers. The latches print face down with four walls and no supports. The test slice placed support only on the wall sections.
- Bambu Studio 2.9.2.65 sliced all five plates without warnings. The first shell slice logged ZFiller clipping messages. The final slice completed with a clear log. A toolpath check across each latch found separate walls for both arms and both side rails on all 19 flat layers.

## CAD and rebuild

[SolidCraft](W1-Swing.sc) · [Paddle assembly STEP](W1-Swing.step) · [Short tab STEP](Short.step) · [Loop STEP](Loop.step) · [Assembly 3MF](W1-Swing.3mf) · [Plain test plate](Latch-Test.3mf)

Use the [Level dependencies](../README.md#rebuild) with SolidCraft CLI 0.68.0. The viewer also uses Three.js and esbuild. Run the commands in this directory. Give the plate script an existing work directory for the thumbnail meshes.

```sh
python swing.py
python verify_swing.py
python plates.py /path/to/work
python preview.py
```

The two illustrations and plate thumbnails are separate renders. The plate script keeps the existing thumbnails unless you supply replacements in the work directory.

To rebuild the engraved case, use the [Garden dependencies](../engraved/garden/README.md#rebuild) and a separate work directory.
If `../engraved/Wildflowers.svg` is missing, [run the engraving script](../engraved/README.md#regenerating-the-personal-designs) to create it.
The paddle scripts read the name and number from the SVG outlines.
After you build the plain case, run these commands from this directory.

```sh
python garden/garden_paddle.py /path/to/garden-work
python garden/verify_garden.py /path/to/garden-work
python garden/render.py /path/to/garden-work
```

For custom plate thumbnails, put the 512 px and 128 px PNG files in the work directory. Use names such as `Cradle_512.png` and `Lid_128.png`. Run the first command again with `--project-only`.
