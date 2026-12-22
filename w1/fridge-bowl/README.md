# W1 twin pump fridge bowl

[Open the P1S project](W1-P1S-Fridge-Bowl.3mf) in Bambu Studio at **100% scale**. Print the single piece flat on its base with the opening up. No supports, brim, fasteners or assembly are needed.

![The empty bowl and the same bowl holding two W1 pumps](W1-Fridge-Bowl.png)

The bowl measures **159 × 123 × 68 mm**. It keeps the [case](../case/README.md) cradle's 3 mm floor, 2.5 mm upper wall, two foot rests and low divider. Both edges of the rim have a 1 mm round. The front and back are plain, with no hinge lip, screw pockets, latch track or stops.

Lower the pumps in with the controls up and the flanges facing each other across the divider. Allow about **132 mm** of shelf height with the pumps in place, plus room to lift them out. The pumps in the illustration are for reference only.

## Print and fit

The saved plate uses a P1S with a 0.4 mm nozzle, textured PEI, Bambu PLA Basic, 0.20 mm layers, four walls and 12% gyroid. Bambu Studio 2.9.2.65 reopened and sliced the project without warnings. It estimated **124 g** and **2 h 8 min** for 340 layers.

Both the V3 and V4 reference pairs cleared the bowl in a straight insertion check at 1 mm intervals. The nominal gap between each flange and the divider is 1.7 mm. This is an unprinted holder for the pumps. Check the fit with both empty pumps before use. Liquid containment and food contact have not been tested.

## Model files

[Plain 3MF](W1-Fridge-Bowl.3mf) · [STL in mm](W1-Fridge-Bowl.stl) · [STEP](W1-Fridge-Bowl.step) · [SolidCraft](W1-Fridge-Bowl.sc)

Run `python3 build.py` here with SolidCraft CLI 0.68.0, NumPy, trimesh, lxml, networkx, SciPy and python-fcl. It reuses the lower shell and supports from `../case/design.py`, rebuilds the four model files and checks the print meshes and pump fit. The P1S project and preview are separate exports.
