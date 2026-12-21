from pathlib import Path
import FreeCAD as App
import Part

outer = Part.makeBox(64, 42, 18)
core = Part.makeBox(61.55, 38, 20, App.Vector(.45, 2, 2))
outer.cut(core).exportStep(str(Path(__file__).with_name("bad_zero_draft_thin_wall.step")))
