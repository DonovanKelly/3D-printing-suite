# Cascade V2 with a side drawer

The new drawer sits between the money clip and the credit-card compartment. Slide the two ribbed grips together to open it, pinch a card at the cutout, then push the drawer closed. A small spring tab engages the closed detent and catches the stop at 34 mm. No screws, glue or separate springs are needed.

Open **Print and assembly.pdf** for the illustrated guide. **Cascade 3D.html** is an offline browser preview. Drag to rotate, slide the drawer, hide the cards or switch to the lever view. The preview shows the two printed objects in different colors for clarity.

## Choose one print format

- **Print/Cascade print plate.3mf** contains both parts in print orientation. Select your printer and material in your slicer.
- **Print/Cascade P1S.3mf** includes an optional Bambu Studio project for a P1S with a 0.4 mm nozzle and one color of Bambu PLA Basic. The estimate is 59.6 g and 2 h 37 min. Check your printer, plate and filament selections before slicing.
- **Print/01 Cascade body and lever.stl** and **Print/02 Business card drawer.stl** are the same parts as individual files in millimeters. Leave the lever in position inside the body. Keep the drawer separate and flat, pocket up.

**Print/Optional latch test.3mf** is a small sample of the guide and spring at full scale. The test uses about 3.2 g and takes about 16 minutes under the same settings. Keep the guide upright and insert the flat piece plain end first. Match the projecting tooth to the grooved rail. The sample checks the local fit of the spring and stop. It cannot predict bowing of the full drawer.

## Dimensions and checks

| Feature | Design size |
|---|---|
| Closed wallet including lever and clip | 60 × 103.24 × 21.04 mm |
| Original maximum thickness with clip | 16.04 mm |
| Business card pocket | 89.8 × 51.8 × 1.0 mm |
| Assumed paper size | US 3½ × 2 in, 88.9 × 50.8 mm |
| Suggested stack | Two flat paper cards, 0.80 mm combined or less |
| Drawer and slot | 1.80 mm rim height including the floor, 2.40 mm slot |
| Slide clearance | 0.30 mm per face at nominal dimensions |

The body uses the flat shell from the supplied V2 archive as the divider. The original clip moves outward by 5 mm onto a new recessed bed. The original flip-out part stays in place. The geometry checks covered 61 lever positions from 0° to 30°, a swept two-card stack and 241 drawer positions through installation and use. The spring check uses an approximate bend profile. Both print plates sliced without warnings in Bambu Studio.

This design has not been physically printed. Friction, holding force, flex life and the original print-in-place clearances still depend on your printer and material. If the slide feels tight, look for strings, curled edges and first-layer flare before applying pressure. Avoid pulling past the stop. The 55 mm wide business card format will not fit.

## Rebuild the printable meshes

The Python sources use the original unmodified ZIP as input. The tested environment used Python 3.12, NumPy 2.5.5, trimesh 5.2.5, manifold3d 4.0.0, networkx 3.7, SciPy 1.18.1 and lxml 6.2.1. From the directory containing the scripts, run the following commands with the path to the original ZIP.

```sh
python build.py /path/to/Cascade+card+wallet+V2.zip output
python sample.py output
python verify.py /path/to/Cascade+card+wallet+V2.zip
```

These scripts regenerate the generic print meshes and run the geometry checks. The P1S project, preview and illustrated guide are separate deliverables.
