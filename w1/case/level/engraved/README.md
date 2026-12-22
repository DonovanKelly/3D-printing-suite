# W1 Level · Engraved lids

The [plain W1 Level case](../README.md) includes the [assembly instructions](../README.md#printing-and-assembly).
To personalize a lid, [generate the files locally](#regenerating-the-personal-designs).
The models, artwork and previews contain your contact details. Keep them private.
Open `W1-Engravings.html` after generation to compare the designs.

| Local P1S project | Lid mesh | Artwork | Plate 2 with support | Estimated time |
| --- | --- | --- | ---: | ---: |
| `W1-P1S-Wildflowers.3mf` | `W1-Lid-Wildflowers.3mf` | `Wildflowers.svg` | 131.83 g | 3 h 09 min |
| `W1-P1S-Olive.3mf` | `W1-Lid-Olive.3mf` | `Olive.svg` | 131.80 g | 3 h 08 min |
| `W1-P1S-Moon.3mf` | `W1-Lid-Moon.3mf` | `Moon.svg` | 131.87 g | 3 h 08 min |

Use one complete P1S project at 100% scale to keep the support exclusions. **Print only plate 2 if you have the equal-depth Level cradle.** For an earlier W1 revision, print the matching Level cradle on plate 1 too. The handle, hinges, latch, pump seats and interlocking rim retain the Level dimensions.

## Print checks

The lettering and motifs are recessed 0.42 mm along the rear axis of the lid. Each pocket follows the outside curve. The phone digits are about 5.6 mm tall. The viewer darkens the recesses for comparison. Clear **Enhance carved shadows** for the single-color lighting preview.

Each lid is one closed solid. The minimum remaining wall measured at the centers of the pocket floor triangles was 1.54 mm along the local normal. Sliced in Bambu Studio 2.9.2.65 with the Level P1S Standard profile, 0.4 mm nozzle, 0.20 mm layers, PLA Basic, two walls and 15% grid. All three slices completed without warnings. G-code inspection located support interfaces only at the handle, scoop and latch. Sharp tips and small strokes can round off in a physical print. The lids have not been test printed.

## Regenerating the personal designs

The scripts use the Level Python environment plus FontTools, URW Base 35 OpenType fonts, Shapely 2.1 or newer, Manifold3D and Trimesh. The viewer build also needs Three.js and esbuild. From this folder, use a private working directory with a two-line UTF-8 file containing the name on line one and number on line two.

```sh
python engrave.py /path/to/work/contact.txt
python plates.py
python preview.py /path/to/work
```

The first script writes SVG outlines and lid meshes here, then stores intermediate viewer geometry beside the contact file. The final projects and viewer are saved here. Inspect letter spacing and recheck the slice after changing the text. The comparison PNG and plate thumbnails are separate renders.
