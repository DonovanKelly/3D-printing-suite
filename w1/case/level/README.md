# W1 Level

[Open the P1S project](W1-P1S-Level.3mf) · [Rotate the assembled case](W1-Preview.html) · [STEP](W1-Level.step) · [SolidCraft](W1-Level.sc) · [Assembly 3MF](W1-Level.3mf)

The hinge axis and seam moved up **3.35 mm**. The lid and cradle now measure **70.35 mm each** from the hinge center to the outside flat. The closed case is still 140.70 mm tall. The pump seats, folding handle, finger scoop, spring clamp, captive slide and four curved rim joints retain their fit.

![Previous cradle with a gap behind the front contact, compared with both new shells resting flat](W1-Level.png)

## Printing and assembly

**Print plates 1 and 2 together as a matched pair.** The old shells have different depths. You can reuse the [interlocking case](../nested/README.md) handle, slide, clamp and hardware. Keep the handle folded when laying the lid flat.

| Plate | Part | Slicer estimate with supports | Time |
| --- | --- | ---: | ---: |
| 1 | [Cradle](Cradle.3mf) | 108.85 g | 2 h 24 min |
| 2 | [Lid](Lid.3mf) | 131.94 g | 3 h 02 min |
| 3 | Folding handle | 7.53 g | 20 min |
| 4 | Slide and spring clamp | 4.65 g | 19 min |

Open the project at 100% scale. It uses P1S Standard with PLA Basic, a 0.4 mm nozzle, 0.20 mm layers, two walls and 15% grid infill. Keep the saved orientation, supports and blockers. Bambu Studio 2.9.2.65 sliced all plates without warnings. Support interfaces were confined to the front latch area, handle pocket and scoop.

Use the [twin-hinge assembly instructions](../twin-hinge/README.md#try-the-mechanism-first). Slide the latch fully right before closing. Seat all four tongues before locking. Check flat contact with the handle folded and the lid fully open on a level surface.

## Verification

- SolidCraft found no interference between the five parts, and the STEP reimport returned five closed bodies. The assembly mesh export reported narrow triangles on four curved faces. The assembly and individual print meshes passed the closed-volume checks.
- The opening sweep cleared the hardware through 180°. Both pump models passed insertion at 108° and retained at least 1.75 mm of sampled lid clearance. The rim maintained 0.177 mm of sampled opening clearance. Both hinge screws, the handle swing and the latch travel passed the existing checks.
- The table first touches the folded lid at 180° with the base level. Both flats rest on the same plane. Project Chrono confirmed support under both halves with the case empty or holding two pumps. The modeled rear gap on the [previous version](../nested/chrono/README.md) was about 5.2 mm with the lighter hinge resistance.
- This change addresses the resting angle. If you release the empty lid from 108°, the front can still rise briefly. With the same assumed hinge drag of 8 mN·m the calculated peak rose from about 13 to 16 mm. Guide the lid down to avoid that motion. Actual friction and print tolerances remain unmeasured.

## Rebuild

Run these commands in this folder with the [parent CAD dependencies](../README.md#files-and-rebuilding), SciPy, Shapely 2 and Rtree. The final command also needs [PyChrono 10](../nested/chrono/README.md#reproduce-the-runs).

```sh
python level.py
python verify_level.py
python print_project.py
python settling.py
```

The last command uses the supplied mass properties. To recompute them after slicing the four plates, pass the folder containing `plate_1.gcode` through `plate_4.gcode` to `settling.py`. The 3D preview, comparison image and thumbnails are separate exports.
