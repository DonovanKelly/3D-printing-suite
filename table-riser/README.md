# Hollow table leg riser

The [P1S project](Four-Risers-24mm-P1S.3mf) has four identical risers on one plate.
They raise a table by **2.25 inches (57.15 mm)**. Each flat 23 mm foot
slides 16.2 mm into a 24 mm socket and rests on the ledge.
The riser is 73.35 mm tall. The orange area in the drawing shows the ledge.
It is part of the same print.

![A whole riser, a cutaway and a section with the foot on the ledge.](preview.png)

## Fit

The 24 mm socket gives a centered foot 0.5 mm of clearance on each side.
The ledge supports the outer 3.5 mm of the foot and leaves a 16 mm hole.
The tube has a 27 mm outside diameter. The 34 mm base extends 5.5 mm
beyond the centered foot on each side.

This design assumes straight, vertical legs and flat caps. It has no load rating.
The fit and stability still need a physical test.

1. Allow 6 mm of space around each foot at floor level for the base and clearance.
2. Check that each foot sits flat on its ledge.
3. Check the empty table for rocking or slipping before use.

## Print all four on a P1S

Bambu Studio 2.9.2.65 estimated **52 minutes and 51.3 g of PLA** for
all four risers. The time includes printer preparation. The estimate can
change with your plate and filament settings.

1. Open [Four-Risers-24mm-P1S.3mf](Four-Risers-24mm-P1S.3mf) as a project in Bambu Studio.
2. Check the printer and 0.4 mm nozzle.
3. Match the plate and PLA profiles to your hardware and spool. The project uses textured PEI and Bambu PLA Basic.
4. Keep the four risers upright at 100% scale.
5. Select **Slice plate**.
6. Check the preview before printing.

The slope under the ledge lets the printer build it inward without supports.
The project uses 0.54 mm wall lines and up to six Arachne wall loops.
The thin tube takes three lines across its 1.5 mm wall. The extra loops
fill the wider ledge. The first layer is 0.18 mm high. The other layers
are 0.27 mm high. Layer 212 ends at the ledge, 57.15 mm above the plate.

## Edit and check the model

Use Python 3.12 with CadQuery 2.8.0 in this directory. The tests also use
Trimesh 5.2.6, lxml and NetworkX.

1. Edit the dimensions in [riser.py](riser.py).
2. Run `python riser.py` to replace the [STEP model](riser.step).
3. If the shape changed, update all four models in the Bambu Studio project.
4. Run `python -m unittest -v` to check the STEP and 3MF files against the design.
