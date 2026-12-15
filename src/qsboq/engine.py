"""Quantity engine: evaluates element types against element parameters."""
from __future__ import annotations
from dataclasses import dataclass
from . import formula
from .library import builtin_map
from .model import Project, Status, ElementType
from .rebar import bbs, by_element


@dataclass
class Quantity:
    element_id: str
    type_key: str
    output: str
    unit: str
    raw: float
    waste: float
    net: float            # raw, without waste
    gross: float          # raw * count * (1+waste)
    material: str
    category: str
    building: str
    level: str
    status: Status
    error: str = ""


def type_table(p: Project) -> dict[str, ElementType]:
    t = builtin_map()
    t.update({et.key: et for et in p.element_types})   # project types override
    return t


def compute(p: Project) -> list[Quantity]:
    types = type_table(p)
    out: list[Quantity] = []
    for el in p.elements:
        et = types.get(el.type)
        if et is None:
            out.append(Quantity(el.id, el.type, "", "", 0, 0, 0, 0, el.material, "",
                                el.building, el.level, Status.MISSING,
                                f"unknown element type '{el.type}'"))
            continue
        for o in et.outputs:
            try:
                raw = formula.evaluate(o.expr, el.params)
                err, st = "", el.status
            except formula.FormulaError as e:
                raw, err, st = 0.0, str(e), Status.MISSING
            out.append(Quantity(el.id, et.key, o.name, o.unit, raw, o.waste,
                                raw * el.count, raw * el.count * (1 + o.waste),
                                el.material, et.category, el.building, el.level,
                                st, err))
    return out


def aggregate(qs: list[Quantity], type_key=None, output=None, material=None,
              building=None, level=None, gross=True) -> float:
    total = 0.0
    for q in qs:
        if type_key and q.type_key != type_key:
            continue
        if output and q.output != output:
            continue
        if material is not None and q.material != material:
            continue
        if building and q.building != building:
            continue
        if level and q.level != level:
            continue
        total += q.gross if gross else q.net
    return total


def steel_summary(p: Project) -> dict:
    s = bbs(p.rebar, p.steel_density)
    s["by_element"] = by_element(p.rebar, p.steel_density)
    return s


def steel_ratio_kg_m3(p: Project, qs: list[Quantity]) -> dict[str, float]:
    """kg of rebar per m3 concrete for each element that has both."""
    kg = by_element(p.rebar, p.steel_density)
    vol = {}
    for q in qs:
        if q.output == "volume":
            vol[q.element_id] = vol.get(q.element_id, 0) + q.net
    return {i: kg[i] / vol[i] for i in kg if vol.get(i, 0) > 0}
