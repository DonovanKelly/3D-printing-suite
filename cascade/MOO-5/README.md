# Cascade V2 with the five-card MOO drawer

This version holds five 50 × 88 mm business cards between the original cash clip and the six-step credit-card mechanism. The combined paper stack should be 2.25 mm or less. Five cards at 0.45 mm each fit this allowance.

**Use the MOO5 body and drawer together.** The deeper drawer needs a wider slot. Both parts differ from the two-card version. The maximum closed thickness increases by 1.4 mm, to 22.44 mm. The original wallet width, length, lever geometry and credit-card compartment stay the same.

## Printing and use

Open **Print and assembly.pdf** for the illustrated guide. Open **Cascade 3D.html** in a browser to inspect the model offline. The preview shows the two parts in different colors and lets you operate the slide and lever. The sample cards appear only in the preview.

Choose one full-wallet print format in the **Print** folder.

- **Cascade MOO5 P1S.3mf** contains the Bambu Studio project for a P1S with a 0.4 mm nozzle and one color of Bambu PLA Basic. Estimated use is 61.3 g in 2 h 41 min. Confirm the selected machine, plate and filament before slicing.
- **Cascade MOO5 print plate.3mf** contains both parts in print orientation without a printer profile.
- **01 Cascade MOO5 body and lever.stl** and **02 MOO5 drawer 50x88.stl** are separate millimeter meshes. Keep the lever inside the upright body and print the drawer flat with the pocket up. The recommended starting settings are 100% scale, 0.20 mm layers, three walls and no supports.

**Optional latch test.3mf** prints a short section of the updated guide and latch. It takes about 17 minutes and 3.9 g on the same profile. Feed the plain end in first with the tooth toward the grooved rail. The spring should click closed and stop when pulled open. This sample checks local tolerances. The full slide also needs to stay flat.

To assemble, lay the wallet with the clip up and the credit-card opening at the top. Insert the straight edge of the empty drawer from the left, with the pocket facing up and the spring tab at the bottom. Slide the ribs outward to open. With the tray extended, load each paper card long edge first under the cover and seat it below the rim. To take one out, pinch the top card at the curved cutout. Push the tray flush to close.

## Dimensions and checks

| Feature | Design size |
|---|---|
| Closed wallet including lever and clip | 60 × 103.24 × 22.44 mm |
| Business card pocket | 51 × 89 × 2.40 mm |
| MOO card stack | Five 50 × 88 mm cards, 2.25 mm combined |
| Credit cards modeled | Six flat cards, 53.98 × 85.60 × 0.76 mm each |
| Drawer floor | 0.80 mm |
| Drawer edge and slot | 3.20 mm in a 3.80 mm slot |
| Drawer travel | 34 mm |

The card thicknesses are assumptions for the digital fit check. The paper stack has 0.15 mm below the pocket rim, plus the clearance above the drawer. Heavily textured or warped cards can use more space.

The checks covered 241 drawer positions through insertion and use, the swept volume of all five business cards with six credit cards loaded, and 81 lever positions through 40 degrees. The original credit-card retaining tips must flex about 0.49 mm per side during ejection. The contact zones match the supplied wallet. Lever motion uses a card centered over each step. Flex and card movement are geometric approximations. The full wallet, drawer alone and latch sample sliced without warnings in Bambu Studio.

This design has not been physically printed. Spring force, friction, card retention, warping and durability depend on your print. Clear loose strands and first-layer flare before assembly. Avoid pulling past the stop.

## Rebuilding the print meshes

Use the original unmodified Cascade V2 ZIP as input. The tested environment used Python 3.12, NumPy 2.5.5, trimesh 5.2.5, manifold3d 4.0.0, networkx 3.7, SciPy 1.18.1 and lxml 6.2.1.

```sh
python build.py /path/to/Cascade+card+wallet+V2.zip output
python sample.py output
python verify.py /path/to/Cascade+card+wallet+V2.zip
```

These scripts regenerate the generic print plate, STLs and latch sample and run the fit checks. The printer-specific project, preview and guide are separate files.
