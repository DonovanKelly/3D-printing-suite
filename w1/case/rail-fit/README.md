# W1 · Lid rail fit trial

**On hold after the orientation check.** Try the [original latch with both screw heads below the ribs](../Latch-orientation.png) first. This trial adds clearance and will not improve retention if the original already moves easily.

Keep the ribbed slide, clamp, fully seated M3 screws and nuts on the lower sample. The upper rail is the only change. The V4 lengthwise and twin-pump gauges passed, so the pump cavities stay the same. There is no added detent.

## Try the upper piece

1. Slide fully right. Remove the old upper sample. Check the rail edge and hook for any remaining support material. Hold the two sample walls square with their side edges flush and try the original again. If the upper wall rocks or sits too high, the hook can catch at the center.
2. If it still binds, print [06 · Upper rail only](W1-P1S-06-Upper-Rail.3mf) at 100% in Bambu Studio. Use the same filament as the first test. The saved P1S project uses a 0.4 mm nozzle, 0.20 mm layers and supports. The estimate is 18 min 5 s and 7.24 g of PLA. Let it cool and clear the support under the short lip.
3. Pair the new upper piece with the existing lower half from the short 00 latch test. Face the ribs toward you. The new lip goes on your left, beside the fixed rail on the right. Keep the side edges flush and the seam closed.
4. Slide left to lock, then right to release. Try ten cycles. Look for steady thumb pressure all the way across without having to squeeze or twist the sample. When locked, try a gentle lift and hold the right end down over a table. The hook should keep the pieces together and the slide should stay left.
5. If it sticks, note whether it catches at the center or drags the whole way left. If the latch drifts open or needs force, hold off on the full lid.

## After the sample passes

Print [03 · Revised lid](W1-P1S-03-Lid-Rail-Fit.3mf) in place of the original 03. The estimate is 4 h 31 min and 214.08 g of PLA. The cradle, handle, slide, clamp and fasteners are unchanged. The original 00 and 01 sample plates still show the earlier rail. Recheck retention on the empty assembled case, then use a dummy load over a soft surface before carrying pumps.

## What changed

The first 1.5 mm at the center end of the lid rail tapers on three faces. Along the straight section, the lip is 1.45 mm thick instead of 1.60 mm. Its front face moves in by 0.10 mm, the hook side gains 0.05 mm of clearance and the top sits 0.20 mm lower. The full 22 mm hook rests on the straight portion when locked.

The CAD checks covered the 27.2 mm slide travel, end stops, hook engagement, opening with the latch parked, handle movement and insertion of the V4 pumps. Both P1S projects reopened and sliced without warnings. As on the original case, the assembly mesh exporter reported narrow triangles on four shell faces. All five bodies checked as closed volumes. The friction of the revised printed rail still needs a physical test.

The two STL files are print-oriented copies. The assembled STEP, SolidCraft and W1-Rail-Fit.3mf files show all five parts in place. Use the P1S files for printing. From this directory, run `python build.py` and `python check.py` with the parent project dependencies and Shapely 2 to regenerate and verify the geometry. The saved slicer projects are separate.
