"""Pricing: material and labour kept separate. No default prices exist."""
from __future__ import annotations
from dataclasses import dataclass
from .engine import aggregate, Quantity
from .model import Project, Status, worst


@dataclass
class PricedLine:
    code: str
    description: str
    unit: str
    qty: float | None
    material_rate: float | None
    labor_rate: float | None
    material_cost: float | None
    labor_cost: float | None
    total: float | None
    status: Status
    note: str = ""


def line_quantity(src: dict, p: Project, qs: list[Quantity],
                  steel_kg: float) -> float | None:
    if "manual" in src:
        return float(src["manual"])
    if "aggregate" in src:
        a = src["aggregate"]
        return aggregate(qs, a.get("type"), a.get("output"), a.get("material"),
                         a.get("building"), a.get("level"),
                         gross=a.get("gross", True))
    if src.get("rebar_kg"):
        return steel_kg / src.get("divisor", 1.0)    # divisor e.g. 100 for quintal
    return None


def price(p: Project, qs: list[Quantity], steel_kg: float) -> list[PricedLine]:
    res = []
    for b in p.boq:
        qty = line_quantity(b.source, p, qs, steel_kg)
        note, st = "", b.status
        if qty is None:
            note, st = "no quantity source", worst([st, Status.MISSING])
        mc = qty * b.material_rate if qty is not None and b.material_rate is not None else None
        lc = qty * b.labor_rate if qty is not None and b.labor_rate is not None else None
        if b.material_rate is None and b.labor_rate is None:
            note = (note + "; " if note else "") + "no rates entered"
            st = worst([st, Status.MISSING])
        parts = [x for x in (mc, lc) if x is not None]
        res.append(PricedLine(b.code, b.description, b.unit, qty, b.material_rate,
                              b.labor_rate, mc, lc, sum(parts) if parts else None,
                              st, note))
    return res


def totals(lines: list[PricedLine]) -> dict:
    m = sum(l.material_cost or 0 for l in lines)
    lab = sum(l.labor_cost or 0 for l in lines)
    return {"material": m, "labor": lab, "total": m + lab,
            "unpriced_lines": [l.code for l in lines if l.total is None]}
