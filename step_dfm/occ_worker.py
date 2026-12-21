"""FreeCADCmd entry point. STEP_INPUT, STEP_OUTPUT and STEP_AXIS configure the job."""
import json
import math
import os
from itertools import combinations
from pathlib import Path

import FreeCAD as App
import Part


def points(face):
    u, U, v, V = face.ParameterRange
    for a, b in ((.5, .5), (.23, .31), (.77, .69), (.31, .77), (.69, .23)):
        x, y = u + a*(U-u), v + b*(V-v)
        p = face.valueAt(x, y)
        if face.isInside(p, 1e-6, False):
            yield p, face.normalAt(x, y)


def measure(solid, p, normal, length):
    start = p - normal * .0001
    if not solid.isInside(start, 1e-6, False):
        return None
    line = Part.makeLine(start, p - normal * length)
    segments = line.common(solid).Edges
    for edge in segments:
        if any((v.Point-start).Length < 1e-5 for v in edge.Vertexes):
            return edge.Length + .0001


def extract(shape, axis):
    data = dict(null=shape.isNull())
    if data["null"]:
        return data
    solids = shape.Solids
    box = shape.optimalBoundingBox(False, False)
    angles, walls, overlaps = [], [], []
    for (i, a), (j, b) in combinations(enumerate(solids, 1), 2):
        common = a.common(b)
        volume = 0 if common.isNull() else common.Volume
        if volume > 1e-6:
            overlaps.append(dict(pair=[i, j], volume_mm3=volume))
    for face in shape.Faces:
        if isinstance(face.Surface, (Part.Plane, Part.Cylinder, Part.Cone)):
            dots = [min(1, abs(n.dot(axis))) for _, n in points(face)]
            if dots and min(dots) < .99:
                angles.append(math.degrees(math.asin(min(dots))))
    for solid in solids:
        for face in solid.Faces:
            width = face.Area / max(e.Length for e in face.Edges)
            for p, n in points(face):
                depth = measure(solid, p, n, box.DiagonalLength + 1)
                if depth and depth <= width:
                    walls.append(round(depth, 6))
    data.update(valid=shape.isValid(), solids=len(solids), shells=len(shape.Shells),
                faces=len(shape.Faces), edges=len(shape.Edges), overlaps=overlaps,
                bbox_mm=[round(x, 6) for x in (box.XLength, box.YLength, box.ZLength)],
                volume_mm3=sum(s.Volume for s in solids), area_mm2=shape.Area,
                angles=angles, walls=walls)
    return data


out = Path(os.environ.get("STEP_OUTPUT", "."))
shape = Part.read(os.environ["STEP_INPUT"])
axis = App.Vector(*[int(c == os.environ.get("STEP_AXIS", "Z")) for c in "XYZ"])
result = extract(shape, axis)
if not result["null"] and result["faces"]:
    shape.exportStl(str(out / "part.stl"), .03)
(out / "metrics.json").write_text(json.dumps(result), encoding="utf8")
