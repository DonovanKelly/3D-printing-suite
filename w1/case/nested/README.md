# W1 Slim with an interlocking rim

[Print the 12-minute fit sample](W1-P1S-Rim-fit.3mf) · [Open the case project](W1-P1S-Nested.3mf) · [Try the joint in 3D](W1-Preview.html)

[Watch the lid opening](W1-Opening.mp4) · [Replay the Project Chrono tests](W1-Simulation.html) · [Read the simulation results and assumptions](chrono/README.md)

Four rounded tongues on the lid enter matching sockets in the cradle. Their sides limit sliding and their ends resist twisting. The flat shoulders still carry the closing load. Only the four mating areas thicken inward, so the [Slim](../slim/README.md) exterior, flat top, finger scoop, twin hinges and captive latch stay the same.

[![Four sockets around the rim and sections through the front right joint as it closes](W1-Rim.png)](W1-Rim.svg)

## Check the fit first

Open the [sample project](W1-P1S-Rim-fit.3mf) in Bambu Studio at 100% scale. These two pieces come from the front right corner of the case, with small flat feet for printing. They take about **12 minutes and 2.11 g** of PLA on the P1S. Use the same material and settings as the case.

1. Leave the socket facing up. Flip the tongue over and align the two curved outside edges.
2. Press the tongue into the socket. The flat shoulders should meet under light finger pressure. Check for side play and separate the pieces by hand.
3. If they bind, check for stray filament in the groove and clean the edges. Avoid forcing the joint. The sample checks local fit. A full print can still warp or flex.

In the [interactive preview](W1-Preview.html), select **Rim** and **Open joint**. Move the slider through the first three degrees of opening to see the contact surfaces. The colors identify the two halves.

## Print and assemble

**Use plates 1 and 2 together.** The old flat cradle has no sockets for these tongues. The Slim handle, captive slide, 07 clamp, screws and nuts are reusable. Follow the [twin-hinge assembly sequence](../twin-hinge/README.md#try-the-mechanism-first) with the new shells. Use four M3 × 20 mm countersunk screws for the hinges and handle, two M3 × 8 mm for the slide, and six M3 nuts.

| Plate | Part | PLA with supports | Estimated time |
| --- | --- | ---: | ---: |
| 1 | Cradle with four sockets | 115.01 g | 2 h 29 min |
| 2 | Lid with four tongues | 143.38 g | 3 h 5 min |
| 3 | Folding handle | 9.40 g | 22 min |
| 4 | Captive slide and spring clamp | 6.26 g | 21 min |

The two shells take **5 h 34 min and 258 g** of PLA. Estimated weight for all five parts after support removal is **259 g**, about 3 g above the flat Slim version, excluding hardware and pumps. The folded case is 157.6 × 146.85 × 140.7 mm.

Keep the saved orientation and support painting. The cradle prints bottom down and the lid prints flat top down. Both sides of the joint grow upward without support. The saved P1S slice confines support interfaces to the front rails, handle pocket and finger scoop. It uses PLA Basic, textured PEI, a 0.4 mm nozzle and 0.20 mm layers. The lid has three wall loops and 8% gyroid infill. Other parts use four loops and 12%.

Move the slide fully right before closing. Let all four tongues seat, then slide left to lock. If a corner stays high, check the sockets and hinge alignment before trying again. Guide the lid onto a clear, level surface. If released partway open, the empty case can rock briefly before both halves settle. Test the assembled case with a dummy load over a soft surface before carrying the pumps.

## Clearances and checks

Each tongue is 2.2 mm wide and projects 2.2 mm into a 2.6 mm deep pocket. A 0.8 mm tip radius and 0.3 mm mouth chamfer guide entry. The nominal gap is 0.20 mm per side at the front. The inner side of each rear pocket has 0.10 mm extra clearance for the hinge arc.

The rigid CAD comparison below holds the cradle, locked slide, clamp and hinge hardware fixed. Each movement starts at center with 0.01 mm between the flat faces to isolate side contact. Each value is the first detected contact in either direction at 0.01 mm or 0.01° resolution.

| Motion from center | Flat Slim | Interlocking rim |
| --- | ---: | ---: |
| Left or right | 0.50 mm | 0.19 mm |
| Forward or back | 0.30 mm | 0.19 mm |
| Twist about the vertical centerline | 0.40° | 0.17° |

The isolated tongues also stopped 0.25 mm shifts in 24 directions and 0.22° twists with 0.6 mm vertical separation. Both the assembly and print meshes retained at least 0.17 mm sampled clearance between tongues and sockets through opening. These are digital checks. Printed tolerances, hinge play and elastic flex affect actual movement.

The full assembly passed the latch, screw access, 90° handle and 118° lid motion checks. The V3 and V4 pump pairs passed straight insertion at 108° and maintained at least 1.75 mm sampled lid clearance during opening. SolidCraft flagged narrow mesh triangles on two lid faces. All five bodies passed closed-volume checks and STEP reimport. Both P1S projects sliced without warnings in Bambu Studio 2.9.2.65.

[SolidCraft](W1-Nested.sc) · [STEP](W1-Nested.step) · [Assembled 3MF](W1-Nested.3mf) · [Cradle](Cradle.3mf) · [Lid](Lid.3mf) · [Slide](Slide.3mf) · [Plain sample](Rim-fit.3mf)

Run `python3 nested.py`, `python3 fit_sample.py` and `python3 verify_nested.py` here with the [parent dependencies](../README.md#files-and-rebuilding), Shapely 2 and Rtree. The scripts use the Slim and twin-hinge sources. The saved P1S layouts, preview and diagram are separate exports.
