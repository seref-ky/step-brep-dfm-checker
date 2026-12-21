import json
import os
from pathlib import Path
import re
import shutil

import pytest
from PIL import Image

from step_dfm.cli import main
from step_dfm.report import analyze

ROOT = Path(__file__).resolve().parents[1]
BASE = dict(null=False, valid=True, solids=1, bbox_mm=[10,20,30],
            volume_mm3=1000000, angles=[2], walls=[2])


@pytest.mark.parametrize("material,density", list(zip(
    ("steel","stainless","aluminum","abs","pom","pa66_gf30"),
    (7.85,7.93,2.70,1.05,1.41,1.36))))
def test_mass_stock(material, density):
    r = analyze(BASE, material, 1.25)
    assert r["mass_kg"] == density
    assert r["stock_mm"] == [12.5,22.5,32.5]


@pytest.mark.parametrize("changes,status", [
    ({}, "PASS"), (dict(null=True), "FAIL"), (dict(valid=False), "FAIL"),
    (dict(solids=0), "FAIL"), (dict(overlaps=[1]), "FAIL"),
    (dict(angles=[0]), "FAIL"), (dict(angles=[.5]), "WARN"),
    (dict(angles=[1]), "PASS"), (dict(angles=[]), "WARN"),
    (dict(walls=[]), "WARN"), (dict(walls=[.45]), "FAIL"),
    (dict(walls=[1,4]), "PASS"), (dict(walls=[5]), "WARN")])
def test_verdict(changes, status):
    assert analyze(BASE | changes)["verdict"] == status


def test_percentiles():
    w = analyze(BASE | dict(walls=list(range(1,12))))["wall_mm"]
    assert [w[k] for k in ("min","p10","median","p90","max")] == [1,2,6,10,11]


def test_portable():
    for f in ROOT.rglob("*"):
        if f.is_file() and f.suffix in {".md",".py",".step",".json",".toml",".txt"}:
            s = f.read_text(encoding="utf-8-sig")
            assert not re.search(r"(?i)\b[a-z]:[\\/]|obsi[d]ian|\.secr[e]ts", s), f
            if f.suffix == ".json":
                assert not re.search(r'"\s*/', s)


@pytest.mark.skipif(not shutil.which(os.getenv("FREECADCMD") or "freecadcmd"),
                    reason="FreeCADCmd unavailable")
@pytest.mark.parametrize("bad", [True, False])
def test_real_step(tmp_path, bad):
    name = "bad_zero_draft_thin_wall.step" if bad else "IK-120_enclosure_base.step"
    args = [str(ROOT/"examples"/name), "--material", "abs", "--out", str(tmp_path)]
    if not bad:
        args += ["--min-draft", ".5", "--max-wall", "3.5"]
    assert main(args) == 2
    r = json.loads((tmp_path/"dfm_report.json").read_text())
    assert r["file"] == name and r["checks"]["B-Rep"] == "PASS"
    assert r["checks"]["Draft"] == r["checks"]["Thin walls"] == "FAIL"
    assert r["draft"]["minimum_deg"] == 0
    if bad:
        assert r["wall_mm"]["min"] == pytest.approx(.45)
        assert r["draft"]["zero"] == 8
    else:
        assert r["bbox_mm"] == pytest.approx([120,80,31.5])
        assert r["volume_mm3"] == pytest.approx(44804.18, abs=.01)
    assert "FAIL" in (tmp_path/"dfm_report.md").read_text(encoding="utf8")
    with Image.open(tmp_path/"dfm_preview.png") as im:
        im.verify()


@pytest.mark.parametrize("strict,expected", [(True,2), (False,0)])
def test_warning_exit(tmp_path, strict, expected, monkeypatch):
    from step_dfm import preview
    monkeypatch.setattr(preview, "render", lambda *args: None)
    monkeypatch.setattr(shutil, "which", lambda x: "freecadcmd")

    def worker(*args, cwd, **kwargs):
        (Path(cwd)/"metrics.json").write_text(json.dumps(BASE | dict(walls=[5])))
        return type("Result", (), {"returncode": 0})

    monkeypatch.setattr("step_dfm.cli.subprocess.run", worker)
    args = [str(ROOT/"examples/IK-120_enclosure_base.step"), "--out", str(tmp_path)]
    assert main(args + (["--strict"] if strict else [])) == expected
