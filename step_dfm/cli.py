import argparse
import json
import math
import os
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory

from .report import analyze, write, DENSITY


def main(argv=None):
    p = argparse.ArgumentParser(description="Check STEP solids with FreeCADCmd")
    p.add_argument("part", type=Path)
    p.add_argument("--freecadcmd")
    p.add_argument("--out", type=Path, default=Path("."))
    p.add_argument("--material", choices=DENSITY, default="steel")
    p.add_argument("--pull-axis", choices=list("XYZ"), default="Z")
    p.add_argument("--strict", action="store_true")
    for name, default in [("stock-allowance",2.5), ("min-draft",1), ("min-wall",1), ("max-wall",4)]:
        p.add_argument("--"+name, type=float, default=default)
    a = p.parse_args(argv)
    if not a.part.is_file() or a.part.suffix.lower() not in (".step",".stp"):
        p.error("Expected an existing STEP file")
    if not (0 <= a.stock_allowance < math.inf and 0 <= a.min_draft <= 90
            and 0 < a.min_wall <= a.max_wall < math.inf):
        p.error("Invalid allowance, draft or wall limits")
    exe = shutil.which(a.freecadcmd or os.getenv("FREECADCMD") or "freecadcmd")
    if not exe:
        p.error("Set FREECADCMD or supply --freecadcmd")
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        env = dict(os.environ, STEP_INPUT=str(a.part.resolve()), STEP_OUTPUT=tmp, STEP_AXIS=a.pull_axis)
        shutil.copy(Path(__file__).with_name("occ_worker.py"), path)
        proc = subprocess.run([exe, "occ_worker.py"], cwd=tmp,
                              env=env, capture_output=True)
        if proc.returncode or not (path/"metrics.json").exists():
            p.error("FreeCAD could not analyze this file. "+proc.stderr.decode(errors="replace")[-500:])
        data = json.loads((path/"metrics.json").read_text())
        r = analyze(data, a.material, a.stock_allowance, a.pull_axis,
                    a.min_draft, a.min_wall, a.max_wall)
        r["file"] = a.part.name
        a.out.mkdir(parents=True, exist_ok=True)
        write(r, a.out)
        from .preview import render
        render(r, path/"part.stl", a.out/"dfm_preview.png")
        print(r["verdict"], a.part.name)
        return 2 if r["verdict"] == "FAIL" or (a.strict and r["verdict"] == "WARN") else 0
