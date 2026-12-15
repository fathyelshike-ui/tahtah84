"""Reinforcement: unit weight from geometry and bar-bending totals."""
from __future__ import annotations
import math
from .model import RebarItem


def unit_weight_kg_per_m(dia_mm: float, density: float = 7850.0) -> float:
    """w = density * pi * d^2 / 4  (d in m). Density is a project input."""
    if dia_mm <= 0:
        raise ValueError("diameter must be positive")
    d = dia_mm / 1000.0
    return density * math.pi * d * d / 4.0


def item_weight_kg(r: RebarItem, density: float = 7850.0) -> float:
    return r.count * r.length_m * unit_weight_kg_per_m(r.dia_mm, density)


def bbs(items: list[RebarItem], density: float = 7850.0) -> dict:
    """Bar bending schedule totals: per item, per diameter, grand total."""
    rows, by_dia = [], {}
    for r in items:
        w = item_weight_kg(r, density)
        rows.append({"element_id": r.element_id, "mark": r.mark,
                     "dia_mm": r.dia_mm, "count": r.count,
                     "length_m": r.length_m, "weight_kg": w})
        by_dia[r.dia_mm] = by_dia.get(r.dia_mm, 0.0) + w
    return {"rows": rows, "by_dia": by_dia, "total_kg": sum(by_dia.values())}


def by_element(items: list[RebarItem], density: float = 7850.0) -> dict[str, float]:
    out: dict[str, float] = {}
    for r in items:
        out[r.element_id] = out.get(r.element_id, 0.0) + item_weight_kg(r, density)
    return out
