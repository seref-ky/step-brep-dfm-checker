# Headless STEP B-Rep & DFM Checker

Screen STEP solids for topology errors, interference, mold draft and wall
thickness. FreeCADCmd runs OpenCASCADE in a separate process. PyVista renders
the temporary STL off screen. Measurements use the original B-Rep.

![IK-120 review](examples/output/ik120_base/dfm_preview.png)

## Quickstart

Install Python 3.10+ and FreeCAD with FreeCADCmd. Tested with Python 3.12
and FreeCAD 1.1.4. Put freecadcmd on PATH, set FREECADCMD to its executable,
or pass --freecadcmd (highest priority). VTK needs an off-screen OpenGL backend.

```sh
python -m pip install -r requirements.txt
python -m step_dfm examples/IK-120_enclosure_base.step --material abs --min-draft 0.5 --min-wall 1 --max-wall 3.5 --out examples/output/ik120_base
python -m step_dfm examples/bad_zero_draft_thin_wall.step --material abs --out examples/output/bad_part
python -m pytest -v
```

Both examples intentionally demonstrate exit 2. PASS and WARN exit 0.
--strict promotes WARN to exit 2. Invalid arguments and import errors also
exit 2. The output directory defaults to the current directory. Each run
replaces dfm_report.json, dfm_report.md and dfm_preview.png there.

| Sample | B-Rep | Envelope (mm) | Volume (mm³) | Zero draft | Min wall (mm) | DFM |
|---|---|---|---:|---:|---:|---|
| [IK-120](examples/output/ik120_base/dfm_report.md) | PASS | 120 × 80 × 31.5 | 44804.18 | 2 / 63 | 0.8004 | FAIL |
| [Negative control](examples/output/bad_part/dfm_report.md) | PASS | 64 × 42 × 18 | 10961.60 | 8 / 8 | 0.45 | FAIL |

The IK-120 STEP vertices span Z = 0 to 31.5 mm. The full envelope includes
all protrusions. Its valid solid still triggers local molding checks.

![Negative control](examples/output/bad_part/dfm_preview.png)

Regenerate the open box with `freecadcmd examples/generate_bad_part.py`.
The core is offset 0.45 mm from one side. The three other walls and floor
are 2 mm thick. Real STEP tests skip if FreeCADCmd cannot be found.

## Interpretation

- Null, invalid or solid-free geometry and overlapping solid pairs above
  0.000001 mm³ fail. Pairwise intersections scale quadratically. Volume
  and mass sum individual solids, including any overlap.
- --material selects steel (default 7.85), stainless (7.93), aluminum (2.70),
  abs (1.05), pom (1.41) or pa66_gf30 (1.36), in g/cm³. Mass in kg equals
  volume in mm³ times density divided by one million. --stock-allowance
  adds 2.5 mm per side by default to the axis-aligned envelope.
- --pull-axis accepts X, Y or Z (default). Up to five interior UV points per
  plane, cylinder or cone give the minimum arcsin of the absolute normal
  projection. Faces with all projections ≥ 0.99 are excluded. Zero draft
  fails when --min-draft is positive (default 1 degree). Other angles below
  target warn. Unsigned angles cannot detect undercuts.
- Inward normal lines intersect each solid. The first continuous material
  segment gives depth. Depths exceeding face area divided by longest edge
  are discarded to suppress longitudinal rays along narrow rims. Values
  below --min-wall (1 mm) fail and above --max-wall (4 mm) warn.
  Missing samples warn. Quantiles weight accepted samples equally.
  Small faces, holes, bosses and ribs can bias results. Review flagged
  features manually. Sampling cannot certify moldability or predict shrinkage.

For raw data set STEP_INPUT to the input file, STEP_OUTPUT to an existing
directory and STEP_AXIS to Z, X or Y. Run `freecadcmd step_dfm/occ_worker.py`
to produce metrics.json and part.stl.

## License

[MIT](LICENSE). FreeCAD and Python dependencies retain their own licenses.
