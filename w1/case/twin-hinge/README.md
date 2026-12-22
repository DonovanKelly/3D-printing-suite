# W1 twin-hinge case with a flat lid

[Print just the flat lid](W1-P1S-Flat-Lid.3mf) · [Open the four-plate case project](W1-P1S-Twin-Hinge.3mf) · [Try the hinge and latch test](W1-P1S-Hinge-Test.3mf) · [Rotate the assembly](W1-Preview.html)

![Front and rear of the W1 case with a flat top, recessed handle and two hinges](W1-Twin-Hinge.png)

**Already printed the twin-hinge case?** Only the lid changed. Use the standalone lid project or plate 2 of the full project. Reuse the cradle, slide, spring clamp, handle and fasteners. This lid fits the two spaced hinges.

**Keep the flat top against the plate.** Removing the center groove puts about 45% more of the lid face directly on the textured plate. The U-shaped handle pocket and front finger scoop keep their original depths. The screw openings have 45° sides near the end of the print and a short 1.6 mm bridge at the tip.

**Use the new cradle, lid and ribbed slide together.** The folding handle and 07 spring clamp carry over from the [original case](../README.md). The original ribbed slide lacks the retaining tongue. Use **M3 × 20 mm** screws in both new hinges. The earlier 16 mm screws fall short of the inner supports.

## Try the mechanism first

The optional [test plate](W1-P1S-Hinge-Test.3mf) prints two frames at the actual hinge spacing and latch distance, plus the slide and 07 clamp you can transfer to the case. It takes about 1 h 59 min and 64.5 g of PLA. Deselect the clamp if you already have a good 07. Use the same print settings as the case. Clear support material from the hinge holes, the little hooks and the continuous groove across the front rail.

Use flat-head socket screws measured from the top of the head to the tip, and one M3 hex nut per screw. The frame test needs four nuts. The case uses six in total. Snug the screws by hand until the heads seat.

| Joint | Screws | How it fits |
| --- | --- | --- |
| Slide | 2 × M3 × 8 mm | Drive through the ribbed face into the clamp nuts. |
| Rear hinges | 2 × M3 × 20 mm | Drive one from each outer end toward the center. Each tip enters the inner cradle support by about 3 mm. |
| Folding handle, full case only | 2 × M3 × 20 mm | Drive through the side openings into the lid nuts and handle eyes. |

1. **Fit the slide with the lid off.** Face the cradle. On the left half of the rail, push the slide in from the front with the tall hook up and the screw holes below the ribs. Seat the horizontal tongue in the new groove. Fit two nuts into the back of the 07 clamp. Feed the clamp up from below with its small hook up, spring under the screws and raised tip on your left. Align the key and groove, then install both 8 mm screws. The [07 guide](../detent/Snap-clamp.pdf) shows the clamp orientation.
2. **Check capture.** With the lid still off, move the slide fully left. Gently pull down and outward, then repeat at the middle and right. The slide should stay attached throughout. Move it fully right before fitting the lid.
3. **Fit the handle on the full lid.** Place the crossbar toward the finger scoop. Feed a nut up each inside slot and install the screws from outside. Check the handle swings freely.
4. **Join both hinges.** Feed a nut into the rear slot of each outer cradle knuckle with flats up and down. Place each lid lug between its pair of cradle supports. Start both screws before seating either one. If a screw misses the inner bore, check for support debris and realign the shells.
5. **Test for twist and binding.** Hold the cradle on a flat surface. With the latch to the right, gently lift first one front corner and then the other. Both hinges should turn together and the seam should close evenly without squeezing. Repeat ten times. Slide left to lock, gently check for lift, then tip the right end down over the table. The latch should stay left until deliberately released.

The spring catches at the locked end. Always park the slide fully right before closing. If the slide moved left while open, guide it back onto the right rail before lowering the lid. Support the open case by hand, especially when empty. The hinge has no hold-open stop.

## Print the case

Open the [case project](W1-P1S-Twin-Hinge.3mf) as a project at 100% in Bambu Studio. The saved settings use a P1S, 0.4 mm nozzle, textured PEI, PLA Basic, 0.20 mm layers, four walls and gyroid infill. The lid has an 8% infill override. Other parts use 12%. Supports start on the plate and are disabled for the spring clamp.

For the best exterior finish, keep the saved orientation and support painting. Both P1S projects block supports at the two side screw openings. In the lid slice, support contact is confined to the handle recess, finger scoop and front latch rail. Leave those supports enabled. The plain lid mesh contains geometry only.

| Plate | Part | PLA including supports | Time |
| --- | --- | ---: | ---: |
| 1 | Cradle with both hinge supports and the new groove | 139.26 g | 2 h 46 min |
| 2 | Flat lid with two hinge lugs | 182.65 g | 3 h 36 min |
| 3 | Original handle, skip if reusable | 9.40 g | 22 min |
| 4 | Captive slide and 07 clamp, skip if transferred from test | 6.26 g | 21 min |

Try the empty pumps in the cradle before printing the lid. Fit them controls up with port covers folded, flanges facing each other and the divider between them. Check that closing the lid requires no pressure. The sample frames check alignment and travel. Test the actual shells for twisting, latch retention and carrying strength with a dummy load over a soft surface before use.

## Design and verification

- The two lid bearings are **75.8 mm apart** on a common axis. Each 7.8 mm lug has a cradle support on each side and 0.5 mm nominal side gaps. The wider spacing resists twisting when the lid is lifted from one corner.
- The 1.4 mm thick tongue engages the lower groove by 2.2 mm. The groove limits downward movement to 0.6 mm even with the lid removed. The 07 clamp still hooks behind the lower rail.
- The enlarged shoulder cavity leaves about 3 mm of material at the sampled inner edges of the handle recess and scoop. The flat lid still weighs an estimated **174 g** after support removal, compared with 203 g for the original single-hinge lid. These estimates sum the model extrusion at 1.26 g/cm³. Compared with the earlier grooved twin-hinge lid, estimated support use drops from 11.3 g to 8.4 g.
- The lid and full case projects reopened and sliced without warnings in Bambu Studio 2.9.2.65. SolidCraft reported narrow triangles on four shell faces during mesh export. The five bodies passed closed-volume checks and STEP reimport. The motion checks covered hardware access, latch assembly, retention and 27.2 mm travel, 90° handle motion and lid motion through 118°. V3 and V4 both passed straight insertion at 108° with 1.75 mm minimum sampled lid clearance during opening.
- This is a digital prototype. Printed play, twisting under load, spring wear and balance still need physical testing. The case has no seal or load rating.

[SolidCraft](W1-Twin-Hinge.sc) · [STEP](W1-Twin-Hinge.step) · [Assembly 3MF](W1-Twin-Hinge.3mf) · [Plain test plate](Hinge-and-latch-test.3mf) · [Cradle](Cradle.3mf) · [Lid](Lid.3mf) · [Slide](Slide.3mf)

To rebuild the CAD and plain print meshes, run `python3 twin.py`, `python3 verify_twin.py` and `python3 sample_twin.py` in this directory with the [parent project dependencies](../README.md#files-and-rebuilding), Shapely 2 and Rtree. The saved P1S layouts and previews are separate exports.
