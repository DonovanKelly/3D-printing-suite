"""Create flat calibration prints from the SolidCraft W1 model with Shapely 2 and NumPy."""
from pathlib import Path
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import argparse
import json
import subprocess
import tempfile

import numpy as np
from shapely import Point, Polygon, box, polygons, union_all
from shapely.affinity import rotate, translate

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "gauges"
BAND = 7.5
GAP = 0.50
SHEET = 0.40
FILES = ["01-Depth-70mm", "02-Rim", "03-Lengthwise-v3", "04-Crosswise", "00-All-four-v3"]


def mesh(path):
    with ZipFile(path) as archive:
        model = ET.fromstring(archive.read("3D/3dmodel.model"))
    assert model.get("unit") == "millimeter"
    xyz = np.array([[float(v.get(c)) for c in "xyz"] for v in model.iterfind(".//{*}vertex")])
    tris = np.array([[int(t.get(c)) for c in ("v1","v2","v3")] for t in model.iterfind(".//{*}triangle")])
    return xyz[tris]


def shadow(points):
    # Project the exported model, including the foot and stowed plug. Only
    # triangles facing the observer contribute. Discard tiny tessellation gaps.
    e1, e2 = points[:,1]-points[:,0], points[:,2]-points[:,0]
    take = e1[:,0]*e2[:,1] - e1[:,1]*e2[:,0] > 1e-10
    shape = union_all(polygons(points[take]), grid_size=0.001)
    shape = shape.buffer(.015).buffer(-.015)
    if shape.geom_type != "Polygon":
        shape = max(shape.geoms, key=lambda p:p.area)
    return Polygon(shape.exterior).simplify(.045)


def vertical_envelope(sh):
    # Sweep every edge of the outline towards the tabletop. This clears any
    # undercut while keeping the exact dome at the crown of each gauge.
    path = list(sh.exterior.coords)
    return union_all([Polygon([a,b,(b[0],-15),(a[0],-15)]).convex_hull
                      for a,b in zip(path,path[1:]) if abs(a[0]-b[0])>1.e-6],
                     grid_size=.001)


def punch(shape, x, y):
    return shape.difference(Point(x,y).buffer(1.7, quad_segs=6))


def contour(sh, longitudinal, rim_height=126.3, revision=3):
    sweep = vertical_envelope(sh)
    if longitudinal and revision == 4:
        # Clearance at the collector end. Follow the rolled edge as it turns
        # into the hard cup. The extra allowance dies away before the crown.
        # Coordinates are pump height above the shield end and forward depth.
        allowance = Polygon([(0, -1), (0, 11.2), (.35, 12.6), (1.35, 14.35),
                             (2.7, 15.8), (3.45, 17.5), (3.85, 21),
                             (3.85, 50.6), (7.7, 51.2), (11.2, 54.0),
                             (20, 54), (20, -1)])
        sweep = sweep.union(allowance)
    inside = sweep.buffer(GAP)
    outside = sweep.buffer(GAP+BAND)
    strip = outside.difference(inside).intersection(box(-100,0,170,100))
    if longitudinal:
        # Round hole at the controls end. Other end points towards the cup.
        strip = punch(strip, sh.bounds[2]+GAP+BAND/2, 6)
        # The V3 alignment mark points to the horizontal housing / cup seam.
        # Cut only the outer edge. The 0.5 mm fit allowance stays intact.
        seam = rim_height * .565
        high = strip.intersection(box(seam-.01,0,seam+.01,100)).bounds[3]
        notch = Polygon([(seam,high-2.0),(seam-3.5,high+1.5),(seam+3.5,high+1.5)])
        strip = strip.difference(notch)
    return strip.simplify(.065)


def move(shape, x, y):
    return translate(shape, x-shape.bounds[0], y-shape.bounds[1])


def replacement(rim_height):
    folder = ROOT / "v4"
    tris = mesh(folder / "Zomee-W1.3mf")
    tris[:,:,1] = tris[:,:,1].max() - tris[:,:,1]
    side = shadow(tris[:,:,[2,1]])
    arch = contour(side, True, rim_height, revision=4)
    assert arch.is_valid and arch.geom_type == "Polygon"
    assert arch.distance(side) >= .35
    x0, y0, x1, y1 = arch.bounds
    return [move(arch, (180-x1+x0)/2, (180-y1+y0)/2)]


def generate(rim_height=126.3):
    tris = mesh(ROOT / "Zomee-W1.3mf")
    # Translate depth so that the rear tangent is at the table.
    tris[:,:,1] = tris[:,:,1].max()-tris[:,:,1]
    face = shadow(tris[:,:,[0,2]])
    side = shadow(tris[:,:,[2,1]])
    end = shadow(tris[:,:,[0,1]])
    # Generous local relief for the loose port cover. Preserve the rest
    # of the opening, especially the width and the little bottom foot.
    top = face.bounds[3]
    relief = box(-24.5,top-9,8.1,top+0.6).buffer(1.0)
    hole = face.union(relief).buffer(GAP)
    rim = hole.buffer(BAND).difference(hole)
    rim = punch(rim, 0, hole.bounds[3]+BAND/2).simplify(.065)
    depth = round(end.bounds[3])
    bridge = box(-76.5,0,76.5,depth+BAND).difference(box(-69,-2,69,depth))
    bridge = punch(bridge,0,depth+BAND/2)
    length = contour(side,True,rim_height)
    across = contour(end,False)
    parts = [bridge,rim,length,across]
    for p in parts:
        assert p.is_valid and p.geom_type=="Polygon"
    # All on one ordinary 256 mm bed. The crosswise arch nests inside the depth bridge.
    plate = [move(rim,0,0), move(rotate(length,90),137,0),
             move(bridge,31,167), move(across,43.1,154)]
    for i,p in enumerate(plate):
        assert p.bounds[2] < 246 and p.bounds[3] < 246
        for q in plate[:i]:
            assert p.distance(q)>3, p.distance(q)
    # Keep the pieces inside a printable area even when the slicer preserves
    # the supplied coordinates. Singles fit a 180 mm bed, the set a 256 mm bed.
    singles = []
    for p in parts:
        x0, y0, x1, y1 = p.bounds
        singles.append([move(p, (180-x1+x0)/2, (180-y1+y0)/2)])
    dx = (256-max(p.bounds[2] for p in plate))/2
    dy = (256-max(p.bounds[3] for p in plate))/2
    return singles + [[translate(p, dx, dy) for p in plate]]


def write_cad(parts, name, folder):
    steps = [{"command":"sketch.create","params":{"plane":"XY","name":"Contours"}}]
    for p in parts:
        for loop in [p.exterior, *p.interiors]:
            points = [[round(x,4), round(y,4)] for x,y in list(loop.coords)[:-1]]
            steps.append({"command":"sketch.line","params":{"points":points,"closed":True,"infer":False}})
    steps.append({"command":"sketch.finish","params":{}})
    steps.append({"command":"solid.extrude","params":{"sketch":"Contours","distance":SHEET,
                                                       "operation":"new","name":"Two layers"}})
    dest=folder/name
    result=subprocess.run(["solidcraft-cli","run","-","--save",str(dest)+".sc",
                           "--out",str(dest)+".3mf","--flat-faces","compact","--param-check","strict"],
                           input=json.dumps({"commands":steps}),text=True,capture_output=True,check=False)
    if result.returncode:
        raise RuntimeError(result.stderr)
    data=json.loads(result.stdout)
    assert all(b['closed'] for b in data['bodies'])
    assert abs(data['total']['volume_mm3']-SHEET*sum(p.area for p in parts))<.1
    print(name, [p.bounds for p in parts], data['total']['volume_mm3'],flush=True)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--height", type=float, default=126.3, help="same rim height as build.py")
    parser.add_argument("--lengthwise-only", action="store_true", help="leave all other gauges unchanged")
    parser.add_argument("--revision", type=int, choices=[3, 4], default=3,
                        help="4 generates just the replacement gauge in v4/")
    args = parser.parse_args()
    if args.revision == 4:
        write_cad(replacement(args.height), "03-Lengthwise-v4", ROOT / "v4")
        raise SystemExit(0)
    OUT.mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=OUT) as folder:
        for name, parts in zip(FILES,generate(args.height)):
            if args.lengthwise_only and name != FILES[2]:
                continue
            write_cad(parts,name,Path(folder))
            for suffix in (".3mf",".sc"):
                (Path(folder)/(name+suffix)).replace(OUT/(name+suffix))
