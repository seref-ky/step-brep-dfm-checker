import json
from statistics import quantiles, median

DENSITY = dict(steel=7.85, stainless=7.93, aluminum=2.70, abs=1.05,
               pom=1.41, pa66_gf30=1.36)


def analyze(data, material="steel", allowance=2.5, axis="Z", draft=1, low=1, high=4):
    r = data.copy()
    angles, walls = r.pop("angles", []), r.pop("walls", [])
    dims = r.get("bbox_mm", [])
    r.update(material=material, density_g_cm3=DENSITY[material],
             mass_kg=r.get("volume_mm3", 0)*DENSITY[material]/1e6,
             stock_mm=[x+2*allowance for x in dims], allowance_mm=allowance,
             pull_axis=axis, min_draft_deg=draft, wall_limits_mm=[low, high])
    zero = sum(a < 1e-6 for a in angles)
    below = sum(a < draft-1e-7 for a in angles)
    r["draft"] = dict(count=len(angles), minimum_deg=round(min(angles), 6) if angles else None,
                      zero=zero, below_limit=below)
    thin = sum(t < low for t in walls)
    thick = sum(t > high for t in walls)
    stats = dict(count=len(walls), thin=thin, thick=thick)
    if walls:
        deciles = quantiles(walls*2 if len(walls)==1 else walls, n=10, method="inclusive")
        stats.update(min=min(walls), p10=deciles[0], median=median(walls),
                     p90=deciles[-1], max=max(walls))
    r["wall_mm"] = stats
    intact = not r["null"] and r["valid"] and r["solids"] > 0
    checks = {
        "B-Rep": "PASS" if intact else "FAIL",
        "Interference": "FAIL" if r.get("overlaps") else "PASS" if intact else "WARN",
        "Draft": "FAIL" if zero and draft > 0 else "WARN" if below or not angles else "PASS",
        "Thin walls": "FAIL" if thin else "PASS" if walls else "WARN",
        "Sink risk": "WARN" if thick or not walls else "PASS",
    }
    r["checks"] = checks
    r["verdict"] = max(checks.values(), key=("PASS", "WARN", "FAIL").index)
    return r


def size(values):
    return " × ".join(f"{v:g}" for v in values) or "n/a"


def rows(r):
    d, w = r["draft"], r["wall_mm"]
    return [
        f"{r.get('solids',0)} solids / {r.get('shells',0)} shells / {r.get('faces',0)} faces / {r.get('edges',0)} edges",
        f"{len(r.get('overlaps', []))} overlapping pairs",
        f"{r['pull_axis']} pull / {d['zero']} zero / {d['below_limit']} of {d['count']} below {r['min_draft_deg']:g}°",
        f"{w['thin']} of {w['count']} below {r['wall_limits_mm'][0]:g} mm",
        f"{w['thick']} of {w['count']} above {r['wall_limits_mm'][1]:g} mm",
    ]


def distribution(r):
    return "  /  ".join(f"{r['wall_mm'][k]:.2f}" for k in ("min","p10","median","p90","max")) if r["wall_mm"]["count"] else "n/a"


def write(r, out):
    (out/"dfm_report.json").write_text(json.dumps(r, indent=2, allow_nan=False)+"\n", encoding="utf8")
    lines = [f"# {r['file']} · {r['verdict']}", "",
             f"Envelope {size(r.get('bbox_mm', []))} mm · Stock {size(r['stock_mm'])} mm",
             "", f"{r['material'].upper()} · {r['mass_kg']:.6f} kg · {r.get('volume_mm3',0):.2f} mm³ · {r.get('area_mm2',0):.2f} mm²",
             "", "| Check | Result | Evidence |", "|---|---|---|"]
    for (name, status), detail in zip(r["checks"].items(), rows(r)):
        lines.append(f"| {name} | {status} | {detail} |")
    lines += ["", f"Minimum sampled draft (°) — {r['draft']['minimum_deg']}",
              "", "Wall min / P10 / median / P90 / max (mm) — "+distribution(r),
              "", "Sampling can miss local features. Inspect flagged regions before release."]
    (out/"dfm_report.md").write_text("\n".join(lines)+"\n", encoding="utf8")
