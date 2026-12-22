import pytest
from hypothesis import given, settings, strategies as st

from step_dfm.report import analyze


@settings(max_examples=32, derandomize=True, deadline=None)
@given(st.integers(2, 200), st.integers(1, 10), st.integers(1, 15))
def test_cube_stock_and_exact_limits(side, allowance, limit):
    data = dict(null=False, valid=True, solids=1, volume_mm3=side**3,
                bbox_mm=[side] * 3, walls=[limit, limit + 2], angles=[limit])
    opts = dict(allowance=allowance, draft=limit, low=limit, high=limit + 2)
    r = analyze(data, **opts)
    assert r["mass_kg"] == pytest.approx(7850 * (side / 1000)**3)
    assert all((x - side) / 2 == allowance for x in r["stock_mm"])
    assert len(r["stock_mm"]) == 3
    assert r["verdict"] == "PASS"
    bad = analyze(dict(data, walls=[limit - 0.1, limit + 2.1], angles=[limit / 2]), **opts)
    assert bad["checks"]["Draft"] == bad["checks"]["Sink risk"] == "WARN"
    assert bad["checks"]["Thin walls"] == bad["verdict"] == "FAIL"
