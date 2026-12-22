# Dining room, kitchen and laundry

Open [index.html](index.html) in a WebGL 2 browser. The viewer includes Three.js and generates its textures locally, so it also works offline. To serve it on [localhost](http://localhost:4173/), run `node server.js` in this folder.

[Kitchen walkthrough](http://localhost:4173/?room=kitchen#inside) · [Laundry walls](http://localhost:4173/?room=laundry#wall) · [Connected plan](http://localhost:4173/?room=all#plan) · [Blender-compatible 3D file](room.glb)

![Connected cutaway showing the dining room, kitchen and laundry](overview.jpg)

## Explore the existing layout

- **All rooms** shows how the spaces connect. Select a room for a closer look.
- **3D view** lets you rotate by dragging and zoom by scrolling or pinching. Nearby walls lower automatically. Click a kitchen or laundry component to highlight it and read its approximate width, depth and height in centimetres. The island button toggles the rolling cart across the viewer. The circular arrow resets the camera.
- **Inside** puts you at eye level. Use the named viewpoints or drag to look around. Click or tap the floor to walk in a straight line. WASD moves, and the arrows move or turn. You can walk through both connecting openings.
- **Plan** shows openings, the stepped laundry footprint and room sizes. On wider screens, the kitchen shows the space to the sink counter and range at the island. Hiding the island in 3D updates those dimensions. Hardware and open doors can reduce the available space.
- **Walls** shows each kitchen run and both laundry storage walls straight on. The bottom marks give widths in centimetres. The side marks give heights above the floor. The kitchen door bay includes the wall around its frame. Small filler gaps may have only tick marks.

[Kitchen cutaway](kitchen.jpg) · [View from the dining doorway](inside.jpg) · [Laundry cutaway](laundry.jpg)

## Basis of the model

This is a visual reconstruction from `IMG_7235.MOV` and `IMG_7237.MOV`. The dimensions are estimates. The kitchen and laundry use perspective fits to repeated floor grout intersections, door edges, worktop corners and pantry shelves across several frames. A roughly 2.03 m opening height and 0.91 m worktop were the scale assumptions. The resulting tile spacing is about 34 cm. The model assumes aligned window-side walls, a common floor level and a 2.46 m ceiling. The displayed precision helps the parts line up within the model. It does not establish field accuracy.

| Area | Approximate geometry used |
| --- | --- |
| Dining | 5.76 × 4.26 m, with fireplace, tiled hearth area, entry, window, built-in and connecting openings |
| Kitchen | 3.54 × 3.16 m with two parallel runs, a 79 cm laundry opening and a glazed door by the range |
| Rolling island | 112 × 44 cm top, 92 cm high, in its filmed position |
| Laundry | 2.24 × 3.20 m overall with a 1.10 × 0.96 m corner removed, leaving a 1.14 m wide door recess |
| Machine wall | Utility tower, front-loading dryer, top-loading washer with raised lid, shelf top at 124 cm, upper cabinets starting at 154 cm |
| Pantry wall | Window with blinds, base about 91 cm wide and 39 cm deep, three shelves about 33 cm deep with tops at 128, 164 and 203 cm |

Loose items and countertop clutter are omitted. Appliance bodies, lid position, trim and visible service plates are simplified. Plumbing, wiring, cabinet interiors and fasteners behind finishes are unknown. The hall and carpeted opening beyond dining only have floor cues in the walkthrough.

**Before using the model for fabrication**, check each wall length, ceiling height, opening and sill position, and the depth of the laundry return with a tape. Check the washer and dryer bodies, hookups, open lid and door travel, and service space. Measure the current shelf heights and depths and confirm the supporting structure before planning replacements.

## Make changes

The source uses metres, with Y up. The origin is behind the dining fireplace. Positive X goes through the kitchen toward the laundry, and positive Z runs from the sink toward the range. Kitchen and laundry dimensions in the source are local to each room.

- [layout.js](src/layout.js) contains the bay widths, room dimensions, door and window positions, island, laundry offsets, appliance footprints and storage sizes. Both kitchen runs are listed from dining toward laundry. Keep the two totals equal. The pantry shelf top elevations are in `L.pantry.heights`.
- [kitchen.js](src/kitchen.js), [laundry.js](src/laundry.js) and [joinery.js](src/joinery.js) build the individual assemblies. Appliance detailing and cabinet internals are approximate. [house.js](src/house.js) connects the rooms and controls cutaways. [model.js](src/model.js) contains the original dining room and shared geometry helpers.
- [plan.js](src/plan.js) draws measurements over orthographic views. [viewer.js](src/viewer.js) controls the cameras, selections, navigation and export.

Run `npm ci` once, then `node --test` and `npm run build` after changes. Reload the page to see the new layout. The tests check that the modeled runs fit, passages connect and the walkthrough respects obstacles.

To regenerate [room.glb](room.glb), start the server and open [the export link](http://localhost:4173/#export). Save the download in this folder. It contains the complete walls, island and named components with the ceiling open for inspection. In Blender, use **File → Import → glTF 2.0**. The GLB is a snapshot. Edits in Blender do not propagate back to the Three.js source.
