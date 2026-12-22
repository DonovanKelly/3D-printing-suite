# W1 case motion tests

[Open the 3D replay](../W1-Simulation.html) · [Case and fit sample](../README.md) · [Numerical results](results.json)

**The empty case rocks briefly if released partway open. Both halves end up supported.** The earlier replay stopped at 3° of backward tilt or the first lid contact. That cutoff could show the front lifting, but it could not establish that the case would fall over. The current simulation continues for 560 ms and lets the table push on both halves.

[Watch the two starting positions together](../W1-Opening.mp4) · [Looping animation](../W1-Opening.gif)

On the standard print with 8 mN·m of assumed hinge resistance, releasing the empty lid from 108° lets the front rise about **13 mm** before it returns to the table. Setting the lid on the table before letting go keeps the front down. Both runs finish with the lid flat and the front of the cradle touching the table. The cradle tilts about 3.6° toward the latch, leaving about 5 mm under the back of its flat bottom. Both runs start from rest with no pumps, the slide parked and the handle folded. The comparison clip shows the first 340 ms, slowed down with pauses.

The height of the brief lift depends strongly on the assumed hinge resistance and table response. For example, increasing hinge resistance to 40 mN·m gives about 37 mm of lift for the same 108° release. In all 24 combinations of starting position, payload, hinge resistance and print profile, the table supports both halves at the end of the run. Some combinations continue to move slightly. The exact bounce and settling angle need verification on a print.

A rear support and stop would be relevant if the lid needed to stay suspended at 108°. The case can open onto a clear, level table without those additions. The printable geometry and latch are unchanged.

## What to try in the viewer

- **Lid release** lets you switch between letting go at 108° and starting with the lid touching the table. Green dots indicate contact in side view, within 0.08 mm of the table. Orange marks the raised front edge. Press Play or scrub to about 204 ms with the standard, empty case and 8 mN·m hinge drag to see the largest front gap.
- **Balance** starts at 108°. Scrub toward closed to see where the weight crosses the rear support line. This test prescribes the angle and keeps the cradle level throughout. The hinge carries the lid’s weight. A hand lifting the lid would change the result.
- **Corner lift** and **Twist** show the effects of free play. The viewer magnifies small movements and labels each scale. Switch between the left and right pull points or change the gap.
- **Rim fit**, **Latch** and **Handle** show guided closure, sideways shaking and the flex of the raised grip. Use the softer spring option to reproduce the most demanding latch test.

The viewer runs offline in a WebGL browser. It interpolates precomputed results. Moving the camera has no effect on the simulation.

## Sliced mass and static balance

Bambu Studio 2.9.2.65 sliced both versions for a P1S with a 0.4 mm nozzle, 0.20 mm layers and Bambu PLA Basic. The standard comparison uses two walls, 15% grid infill, three bottom layers and five top layers. It retains the W1 plate orientations and supports. The saved project uses four walls and 12% gyroid on the cradle and small parts, three walls and 8% gyroid on the lid, and five bottom layers.

| Quantity | P1S Standard | Saved W1 |
| --- | ---: | ---: |
| Plastic in finished parts | 238 g | 259 g |
| Lid with folded handle and hardware | 137 g | 147 g |
| Empty assembled case | 246 g | 267 g |
| Empty balance threshold with lid held at angle | 61.6° | 63.0° |
| Rear margin at 108°, empty | −31.4 mm | −30.2 mm |
| Rear margin at 108°, one pump | +6.9 mm | +6.0 mm |
| Rear margin at 108°, two pumps | +18.9 mm | +18.0 mm |
| Minimum centered payload for static balance at 108° | 186 g | 194 g |

These margins apply before the lid touches the table, with the angle fixed and no external support. A negative value indicates a tendency to rock backward. Once the lid rests on the table, it extends the support area. The balance calculation considers fore-aft tipping on a level table. It omits side roll with a single pump and any shifting contents. Each pump is fixed in its pocket at an assumed **272 g** from the [supplier’s 0.6 lb figure](https://www.cambridgemedsupply.com/breastpumps/zomee-breastpumps/zomee-w1-breastpump), with no added liquid. A scale measurement and the pump’s actual center of mass would improve the one-pump estimate.

## What moved under load

| Test | P1S Standard result | Interpretation |
| --- | --- | --- |
| Twist, 0.10 N·m | 0.196° with the rim, 0.469° with rim contact disabled | The rim reduces modeled twist by 58%. Both runs keep the two hinge bearings and omit lateral latch support. |
| Front corner pulled up, 5 N | 0.55 mm left, 0.65 mm right | Adding 0.60 mm of hypothetical hook play raises the right corner to 1.22 mm. |
| Closure from a 0.45 mm side offset | Under 0.03 mm residual sideways shift | The rounded entries guide the lid into place in both directions. Sticking and warped prints could still cause binding. |
| Sideways shake, 6 Hz for one second | 0.95 mm peak travel at 5 g with zero outward play, against a 2.52 mm crest | All nominal trials at 1, 3 and 5 g stayed below the crest, including those with 0.2 and 0.4 mm outward play. |
| Softer spring, less friction and 0.4 mm outward play | Reached the 2.44 mm crest during the 5 g trial | The simulation stops at the start of the crest. Full unlocking and open-lid slider escape are outside this test. |
| Two pumps carried by the raised grip | 7.75 N static load, 0.036 mm modeled center flex | The model covers the grip alone. It gives no load rating for the case, screws or printed layers. |

These are engineering estimates. The most useful physical checks are how freely the hinge swings, whether both halves rest comfortably on the table, and the right corner’s lift with the slide locked. The [rim sample](../W1-P1S-Rim-fit.3mf) lets you check sliding fit before committing to a smaller clearance. No drop or impact tests were performed.

## Model and checks

- [inputs.py](inputs.py) integrates model extrusion paths at 1.26 g/cm³, excluding supports and purge. The two large shells use extrusion-weighted centers and diagonal inertias. Small parts use their sliced masses and CAD shapes. Hardware uses approximate steel volumes. The assembled mesh supplies the table contact silhouette and the detent cam profile.
- [simulate.py](simulate.py) uses Project Chrono 10 rigid bodies and beam elements in SI units. The release uses a common revolute axis through both hinges, dry torques of 8 and 40 mN·m, viscous drag of 1.5 mN·m·s/rad and table friction of 0.4. Table reactions use four compliant contacts at the front and back of the cradle and both ends of the lid’s flat crown with 60 N/mm stiffness and 85 N·s/m damping. The lid’s initial gravity torque is about 88 mN·m on the standard print.
- The locked tests use separate rigid-body models for corner lift and in-plane twist. Local contact forces represent the bearings, rim and hook. Nominal pin clearance is ±0.30 mm, hinge side play is ±0.50 mm and the hook gap is 0.45 mm. Varying contact stiffness from 60 to 300 N/mm gives 0.63–0.71 mm right lift. The closure test drives the final 14° and allows about 0.025 mm of local compression. These tests omit shell flex and print distortion.
- The detent uses a beam spring following the CAD cam. The handle uses a fixed-end frame with an equivalent hollow section. The nominal modulus is 2.58 GPa from the [Bambu PLA Basic technical data sheet](https://store.bblcdn.eu/s8/default/073e722a4aa44f7cbfdc419d597475cc/Bambu_PLA_Basic_Technical_Data_Sheet.pdf#page=2). The sensitivity trial changes the modulus to 1.6 GPa and friction from 0.15 to 0.05. Friction, contact stiffness and hinge resistance have not been measured.
- [audit.py](audit.py) checks the release path against both pump mesh versions and hardware from 118° through 185° in 0.1° steps, extending the [existing checks](../README.md#clearances-and-checks). It checks the contact points against the lower outlines of both CAD shells near the table and verifies that the final table reactions balance the weight. It checks seating against CAD with a 0.01 mm face gap and compares selected results after halving the timestep or doubling the beam discretization. All comparisons passed the 2.5% numerical tolerance. That tolerance measures solver consistency. Accuracy against a physical print remains unverified.

## Reproduce the runs

From this directory, use Python 3.12 with NumPy and [PyChrono 10](https://api.projectchrono.org/10.0.0/pychrono_installation.html). The solver only needs the bundled [inputs.json](inputs.json). The CAD audit also needs the [case dependencies](../../README.md#files-and-rebuilding), SciPy, Shapely 2 and Rtree.

```sh
python simulate.py
python audit.py
```

To rebuild the viewer, install Three.js and esbuild locally and run the bundler.

```sh
npm install --no-save --package-lock=false three@0.180.0 esbuild@0.28.2
PATH="$PWD/node_modules/.bin:$PATH" python build_viewer.py
```

To refresh the mass properties, first run `python stock.py /path/to/standard.3mf`. Slice all four plates of the [saved project](../W1-P1S-Nested.3mf) and the comparison project into separate folders. Each folder should contain `plate_1.gcode` through `plate_4.gcode` with the original part IDs. Run `python inputs.py /path/to/saved-slice /path/to/standard-slice` before solving again. Changes to case geometry also require updating the contact locations and gaps in the solver and regenerating the preview meshes.
