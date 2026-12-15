import math, pytest
from qsboq import formula
from qsboq.engine import compute, aggregate, steel_summary
from qsboq.model import Project, Status
from qsboq.pricing import price, totals
from qsboq.rebar import unit_weight_kg_per_m
from qsboq.verify import verify
from qsboq.report import write_xlsx

A = "examples/synthetic_a.json"
B = "examples/synthetic_b_custom_type.json"


def test_formula_safe_and_correct():
    assert formula.evaluate("a*b+2", {"a": 3, "b": 4}) == 14
    assert formula.variables("a*b+sqrt(c)+pi") == {"a", "b", "c"}
    for bad in ["__import__('os')", "a.b", "[1]", "(lambda:1)()", "open('x')"]:
        with pytest.raises(formula.FormulaError):
            formula.evaluate(bad, {"a": 1})
    with pytest.raises(formula.FormulaError):
        formula.evaluate("a/0", {"a": 1})
    with pytest.raises(formula.FormulaError):
        formula.evaluate("x+1", {})


def test_unit_weight_geometry():
    # d=12 mm, density 7850 -> 0.888 kg/m (hand check: 7850*pi*0.012^2/4)
    assert unit_weight_kg_per_m(12) == pytest.approx(0.8878, abs=1e-3)
    assert unit_weight_kg_per_m(12, 7800) < unit_weight_kg_per_m(12)
    with pytest.raises(ValueError):
        unit_weight_kg_per_m(0)


def test_project_a_quantities():
    p = Project.load(A)
    qs = compute(p)
    # F1: 1*0.5*2 = 1 m3 x4 ; S1: 50*0.2 = 10 m3  -> G1 = 14
    assert aggregate(qs, output="volume", material="G1") == pytest.approx(14)
    assert aggregate(qs, type_key="wall_masonry", output="area") == pytest.approx(54)
    assert steel_summary(p)["total_kg"] == pytest.approx(10 * 2 * unit_weight_kg_per_m(12))


def test_project_a_pricing_separates_material_and_labor():
    p = Project.load(A)
    st = steel_summary(p)
    lines = price(p, compute(p), st["total_kg"])
    c, r, m = lines
    assert c.material_cost == pytest.approx(1400) and c.labor_cost == pytest.approx(280)
    assert r.material_cost == pytest.approx(st["total_kg"])
    assert m.total is None and m.status == Status.MISSING   # no rates -> not invented
    t = totals(lines)
    assert t["unpriced_lines"] == ["M-1"]
    assert t["total"] == pytest.approx(t["material"] + t["labor"])


def test_project_b_custom_type_and_waste():
    p = Project.load(B)
    qs = compute(p)
    net = math.pi * (5.3**2 - 25) * 4
    assert aggregate(qs, output="volume", gross=False) == pytest.approx(net)
    assert aggregate(qs, output="volume") == pytest.approx(net * 1.02)
    overall, _ = verify(p)
    assert overall == Status.VERIFIED


def test_verify_flags_problems():
    p = Project.from_dict({
        "name": "bad", "elements": [
            {"id": "X", "type": "box_member", "params": {"b": 1, "h": -1}},
            {"id": "X", "type": "nope", "params": {}}],
        "rebar": [{"element_id": "Z", "mark": "m", "dia_mm": 12, "count": 1, "length_m": 1}],
        "boq": [{"code": "L", "description": "d", "unit": "m", "source": {"manual": 1}}]})
    overall, finds = verify(p)
    msgs = " | ".join(f.message for f in finds)
    assert overall == Status.CONFLICT
    for s in ["duplicate element id", "parameter 'L' not entered", "negative value",
              "unknown type", "unknown element", "no rate entered", "no code profile"]:
        assert s in msgs


def test_steel_ratio_limits_are_user_input_only():
    d = {"name": "r", "code_profile": "c", "limits": {"steel_kg_m3_max": 50},
         "elements": [{"id": "E", "type": "box_member", "params": {"b": 1, "h": 1, "L": 1},
                       "source": "s", "status": "Verified"}],
         "rebar": [{"element_id": "E", "mark": "m", "dia_mm": 20, "count": 40, "length_m": 1}]}
    overall, finds = verify(Project.from_dict(d))
    assert overall == Status.REVIEW and any("steel ratio" in f.message for f in finds)
    d["limits"] = {}
    assert verify(Project.from_dict(d))[0] == Status.VERIFIED


def test_roundtrip_and_report(tmp_path):
    p = Project.load(A)
    f = tmp_path / "p.json"
    p.save(str(f))
    assert Project.load(str(f)).to_dict() == p.to_dict()
    write_xlsx(p, str(tmp_path / "r.xlsx"))
    assert (tmp_path / "r.xlsx").stat().st_size > 0
