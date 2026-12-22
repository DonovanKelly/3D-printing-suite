# W1 Level · Wildflower Garden

[Generate the personalized files locally](#rebuild).
Open `W1-Garden.html` to inspect the case.
Use `W1-P1S-Garden.3mf` for the four print plates.
Follow the [Level assembly instructions](../../README.md#printing-and-assembly).

The floral carving wraps around the lid and cradle. The handle surrounds a butterfly on the crown. The base carries a matching rosette. Both curved shells retain their original outer dimensions, hinge positions, rim, pump seats and latch. The personalized files and previews contain contact information. Use the [plain Level case](../../README.md) for public sharing.

The preview darkens the recesses to show detail. Turn off **Enhance engraving shadows** for a single-color view of the shells. The green handle and latch identify separate printed parts. The project uses one filament.

## Print

Use the four-plate project at 100% scale to keep the original bed orientation, support settings and support exclusions over the artwork. Print **plates 1 and 2** for the full design. Reuse the W1 Level small parts or print plates 3 and 4 as needed.

| Plate | Part | Material including support | Estimated time |
| --- | --- | ---: | ---: |
| 1 | [Garden cradle](W1-Garden-Cradle.3mf) | 107.41 g | 3 h 27 min |
| 2 | Local lid (`W1-Garden-Lid.3mf`) | 132.01 g | 3 h 49 min |
| 3 | Handle | 7.53 g | 20 min |
| 4 | Latch and clamp | 4.65 g | 19 min |

Bambu Studio 2.9.2.65 generated all four plates using P1S Standard, PLA Basic, a 0.4 mm nozzle, 0.20 mm layers, two walls and 15% grid infill. The final report returned success with no per-plate warnings. The console separately logged internal ZFiller clipping diagnostics. G-code inspection located support interfaces at the latch, scoop and handle pocket, clear of the artwork. The 0.40 mm recesses on the flat faces leave short bridges. Actual surface finish and fine details remain untested on a physical print.

Both exported shells were reloaded as closed, single solids. The minimum wall thickness sampled at recess floor triangle centers was 1.42 mm on the cradle and 1.48 mm on the lid, measured along the local normal. The contact engraving keeps its original 0.42 mm depth along the rear axis.

## Rebuild

Use the [engraving dependencies](../README.md#regenerating-the-personal-designs). Run the following here with an existing working directory and a private two-line file containing the name and number. The working directory holds the intermediate meshes and viewer data.

```sh
python cut.py /path/to/work /path/to/contact.txt
python check.py /path/to/work
python project.py /path/to/work
python render.py /path/to/work
```

The project script uses rendered plate thumbnails from the working directory if present. The comparison PNG is a separate render. For new text or artwork, check spacing, wall thickness and the sliced preview again.
