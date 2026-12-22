# W1 Slim

[Open the P1S project](W1-P1S-Slim.3mf) · [Rotate the case and try the latch](W1-Preview.html) · [View the front and back](W1-Slim.png)

The printed parts weigh an estimated **256 g**, down from **324 g** for the [flat twin-hinge case](../twin-hinge/README.md). The lid accounts for 41 g of the 68 g saving. Both estimates use the model extrusion from the sliced plates at 1.26 g/cm³ and exclude supports, screws, nuts and pumps.

**Print the slim cradle and lid as a pair.** Both the hinge axis and front rail moved inward by 0.7 mm. Reuse the twin-hinge handle, captive slide, 07 spring clamp and fasteners. The earlier single-hinge slide lacks the retaining tongue.

[![Section through two W1 pumps, highlighting the narrower shoulder, thinner sidewalls and raised underside](W1-Section.png)](W1-Section.svg)

The folded case measures **157.6 × 146.85 × 140.7 mm** including the latch and hinges, down from 159 × 148.25 × 142.5 mm. The biggest change in shape is high on the lid, where it narrows by about 11.5 mm. The flat top, recessed handle, finger scoop and pump seats remain. The drawing shows the solid CAD section before slicing. The thicker areas around the handle contain sparse infill.

## Print and assemble

Open the 3MF as a project at 100% in Bambu Studio. Keep the lid flat against the bed and the saved support painting in place. In the P1S slice, support interfaces touch the front rails, handle pocket and finger scoop. The curved sides and the two driver openings stay clear.

| Plate | Part | PLA including supports | Time |
| --- | --- | ---: | ---: |
| 1 | Slim cradle | 113.34 g | 2 h 24 min |
| 2 | Slim lid | 141.90 g | 3 h 1 min |
| 3 | Folding handle | 9.40 g | 22 min |
| 4 | Captive slide and 07 spring clamp | 6.26 g | 21 min |
| **All** | **Five parts** | **270.90 g** | **6 h 8 min** |

The project uses PLA Basic on textured PEI, a 0.4 mm nozzle, 0.20 mm layers and gyroid infill. The lid uses three wall loops and 8% infill. Other parts use four loops and 12%. Printing just plates 1 and 2 takes about 5 h 25 min and 255 g of PLA.

1. Check that both empty pumps sit comfortably in the cradle with controls up, covers folded and flanges facing each other.
2. Follow the [twin-hinge assembly sequence](../twin-hinge/README.md#try-the-mechanism-first) with the slim shells. Use four M3 × 20 mm countersunk screws for the handle and hinges, two M3 × 8 mm for the slide and six M3 hex nuts.
3. Check that the latch stays captive with the lid open. Slide fully right to open or close and left to lock. Support the open case by hand. It can tip backward and has no hold-open stop.
4. Test corner lift, latch retention and carrying strength with a dummy load over a soft surface first. Thinner walls can flex more. This revision has only been tested digitally.

## Checks and files

The V3 and V4 models passed straight insertion at 108° and retained 1.75 mm minimum sampled lid clearance through opening. Checks also covered 118° lid travel, 90° handle rotation, screw and nut access and 27.2 mm of captive slide travel. The smooth exterior walls measured at least 49° above the plate on the cradle and 56° on the lid, excluding the local hardware and grip features.

SolidCraft flagged narrow triangles on two lid faces during mesh export. All five parts passed closed-volume checks and STEP reimport. Bambu Studio 2.9.2.65 sliced all four plates without warnings.

[SolidCraft](W1-Slim.sc) · [STEP](W1-Slim.step) · [Assembly 3MF](W1-Slim.3mf) · [Cradle](Cradle.3mf) · [Lid](Lid.3mf) · [Slide](Slide.3mf)

Run `python3 slim.py` and `python3 verify_slim.py` here with the [parent dependencies](../README.md#files-and-rebuilding), Shapely 2 and Rtree. These use the shared twin-hinge source and verification fixtures. The saved P1S project, preview and illustrations are separate exports.
