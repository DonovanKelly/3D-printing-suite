# Adjustable book scanning stand

The proposed stand puts the phone lens 12 to 21 inches above the table.
One pin sets the height in 1-inch steps. The base stays on the table.
The open front lets you slide a book into position and turn pages.

**Measure from the lens to the highest page.** If the page is 2 inches above
the table, use the 17-inch setting for a 15-inch gap. A 3-inch page height
needs the 18-inch setting for the same gap.

![The 17-inch setting leaves 15 inches between the lens and the page.](stand.png)

## Try a book

Open [index.html](index.html) locally in a browser with WebGL 2. The file works
offline. Drag the stand to rotate it. Select **Height pin** or **Cradle** to
see the joints. [stand.glb](stand.glb) contains the assembly and a sample phone
at the 17-inch setting. The viewer adds the book and the scale on the post.

1. Measure the width across both pages of the open book.
2. Set **Full width** to this measurement.
3. Set **Page length** to the distance from the top to the bottom of a page.
4. Set **Page above table** to the height of the highest page.
5. Select **Lens view** to see the estimated image.
6. Use **Lens above table** to try a different height.

The example assumes that the phone sees a width of 16 inches at a distance
of 12 inches. To check your phone, use the same lens, zoom and scanning app
that you plan to use for the book.

1. Select a landscape 4:3 image.
2. Put a tape measure across the table.
3. Hold the lens 12 inches above the tape with the phone parallel to the table.
4. Read the width from the left edge of the image to the right edge.
5. Enter that width under **Calibrate the 4:3 lens view**.
6. Select the suggested setting if it differs from the current height.

The viewer selects the lowest setting that gives at least 15 inches above
the page and an estimated ½-inch border on all sides. For a fixed camera
angle, the image width increases in proportion to the lens distance. A 4:3
image has a height of three quarters of that width. Page curvature, lens
distortion and automatic cropping can change the result. Wider views can
include the base outside the book.

## Proposed construction

A square post keeps the arm from turning. It sits behind the book and
82 mm to the right of the spine. This offset puts the sample phone's main
lens over the center of the spread. The cradle supports the case on two pads.
A corner stop and a strap retain the phone. The camera end extends past the
support so the lenses have a clear view.

The long tubes keep joints out of the middle of the post and arm.
The printed fittings connect the tubes. You can replace the cradle
for a different phone without changing the height mechanism.

| Part | Design size or material |
| --- | --- |
| Overall envelope | 668 × 466 × 645 mm, about 26.3 × 18.4 × 25.4 in |
| Frame | 25 × 25 mm square aluminum tube with a 2 mm wall |
| Tube lengths | One 600 mm post, one 570 mm rear rail, two 400 mm feet and one 300 mm arm |
| Printed parts | Rear elbows, front shoes, post socket, sliding collar, cap and phone cradle |
| Height adjustment | 6 mm pin with a spring ball, 6.5 mm holes, 25.4 mm pitch |
| Other hardware | M5 through bolts, an M6 thumb screw with a captive square nut, a flexible strap and rubber pads |
| Sample phone with case | 162 × 82 × 12 mm plus a 5 mm camera projection |

The pin supports the arm. The upper screw removes side play.
To change the height on a prototype, keep the arm supported until the pin
is back in place.

1. Remove the phone.
2. Loosen the upper screw.
3. Withdraw the lower pin.
4. Align the bottom of the sliding collar with the desired mark.
5. Insert the pin through both sides.
6. Check that the spring ball is clear of the collar.
7. Tighten the upper screw.

## What the model verifies

The geometry check covers all ten settings. A centered 19 × 12 inch book
up to 3 inches high clears the stand. The parts also clear the lines from
the lens to the pages. This check cannot tell you whether a specific camera
can capture both pages. The complete example frame clears the stand at the
17-inch setting with the example lens.

This concept still needs a physical prototype and load tests.
Before making the cradle, check the case dimensions, button positions,
camera projection and main lens position. Check the space on the table.
Test the collar fit, strap, arm deflection and stability with a dummy load
before you mount a phone. The model represents the hardware by its external
shape and omits threads. It contains no slicer settings.

## Rebuild and check

Run these commands in this directory. The geometry scripts use Python 3.12
with NumPy, manifold3d, trimesh and networkx. The browser build uses Node.js 22.

```sh
python -m pip install numpy==2.5.5 manifold3d==4.0.0 trimesh==5.2.5 networkx==3.7
python model.py
python verify.py
npm ci
npm test
npm run build
```

The Python model uses millimeters. The GLB uses meters. The build embeds the
GLB in the browser file. The preview image is a separate capture of the viewer.
