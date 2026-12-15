"""Verification engine. Thresholds come only from project.limits (user input)."""
from __future__ import annotations
from dataclasses import dataclass
from . import formula
from .engine import compute, type_table, steel_ratio_kg_m3
from .model import Project, Status, worst


@dataclass
class Finding:
    status: Status
    ref: str
    message: str


def verify(p: Project) -> tuple[Status, list[Finding]]:
    f: list[Finding] = []
    types = type_table(p)
    ids = [e.id for e in p.elements]
    for i in {x for x in ids if ids.count(x) > 1}:
        f.append(Finding(Status.CONFLICT, i, "duplicate element id"))
    for e in p.elements:
        et = types.get(e.type)
        if et is None:
            f.append(Finding(Status.MISSING, e.id, f"unknown type '{e.type}'"))
            continue
        need = set(et.params)
        for o in et.outputs:
            try:
                need |= formula.variables(o.expr)
            except formula.FormulaError as ex:
                f.append(Finding(Status.CONFLICT, e.id, str(ex)))
        for k in sorted(need - set(e.params)):
            f.append(Finding(Status.MISSING, e.id, f"parameter '{k}' not entered"))
        for k, v in e.params.items():
            if v < 0:
                f.append(Finding(Status.CONFLICT, e.id, f"negative value for '{k}'"))
        if e.count <= 0:
            f.append(Finding(Status.CONFLICT, e.id, "count must be positive"))
        if not e.source:
            f.append(Finding(Status.REVIEW, e.id, "no drawing/source reference"))
        if e.status != Status.VERIFIED:
            f.append(Finding(e.status, e.id, "element not marked Verified"))
    known = set(ids)
    for r in p.rebar:
        if r.element_id not in known:
            f.append(Finding(Status.CONFLICT, r.mark, f"rebar refers to unknown element '{r.element_id}'"))
        if r.dia_mm <= 0 or r.count <= 0 or r.length_m <= 0:
            f.append(Finding(Status.CONFLICT, r.mark, "diameter, count and length must be positive"))
    lo, hi = p.limits.get("steel_kg_m3_min"), p.limits.get("steel_kg_m3_max")
    if lo is not None or hi is not None:
        for i, v in steel_ratio_kg_m3(p, compute(p)).items():
            if (lo is not None and v < lo) or (hi is not None and v > hi):
                f.append(Finding(Status.REVIEW, i, f"steel ratio {v:.1f} kg/m3 outside user limits"))
    for b in p.boq:
        if b.material_rate is None and b.labor_rate is None:
            f.append(Finding(Status.MISSING, b.code, "no rate entered"))
    overall = worst([x.status for x in f]) if f else Status.VERIFIED
    if p.code_profile == "":
        f.append(Finding(Status.REVIEW, "project", "no code profile selected"))
        overall = worst([overall, Status.REVIEW])
    return overall, f
