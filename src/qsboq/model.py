"""Project data model. Everything is user input; nothing is project-specific."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Any
import json


class Status(str, Enum):
    VERIFIED = "Verified"
    REVIEW = "Requires Review"
    MISSING = "Missing Information"
    CONFLICT = "Engineering Conflict"
    NOT_APPROVED = "Not Approved for Final Reporting"


# ordering: worst last
SEVERITY = [Status.VERIFIED, Status.REVIEW, Status.MISSING, Status.CONFLICT,
            Status.NOT_APPROVED]


def worst(statuses) -> Status:
    out = Status.VERIFIED
    for s in statuses:
        if SEVERITY.index(s) > SEVERITY.index(out):
            out = s
    return out


@dataclass
class Output:
    """One computed quantity of an element type (e.g. volume, formwork area)."""
    name: str
    expr: str
    unit: str
    waste: float = 0.0  # fraction, e.g. 0.05; user-supplied, default none


@dataclass
class ElementType:
    key: str
    name: str
    params: list[str]
    outputs: list[Output]
    category: str = "general"
    description: str = ""


@dataclass
class Element:
    id: str
    type: str
    params: dict[str, float]
    count: float = 1.0
    building: str = ""
    level: str = ""
    material: str = ""           # e.g. concrete grade label chosen by the user
    source: str = ""             # drawing / sheet reference
    status: Status = Status.REVIEW
    note: str = ""


@dataclass
class RebarItem:
    element_id: str
    mark: str
    dia_mm: float
    count: float
    length_m: float              # cut length per bar, user supplied
    note: str = ""


@dataclass
class BoqLine:
    code: str
    description: str
    unit: str
    # quantity source: {"aggregate": {"type":..,"output":..,"material":..}} |
    # {"rebar_kg": true} | {"manual": number}
    source: dict[str, Any]
    material_rate: float | None = None
    labor_rate: float | None = None
    status: Status = Status.REVIEW


@dataclass
class Project:
    name: str
    currency: str = ""
    code_profile: str = ""       # label only; code values are user-entered
    buildings: list[dict[str, Any]] = field(default_factory=list)
    element_types: list[ElementType] = field(default_factory=list)
    elements: list[Element] = field(default_factory=list)
    rebar: list[RebarItem] = field(default_factory=list)
    boq: list[BoqLine] = field(default_factory=list)
    limits: dict[str, float] = field(default_factory=dict)   # user thresholds
    steel_density: float = 7850.0

    # ---------- JSON ----------
    @classmethod
    def from_dict(cls, d: dict) -> "Project":
        ets = [ElementType(
            key=e["key"], name=e.get("name", e["key"]), params=e.get("params", []),
            outputs=[Output(**o) for o in e["outputs"]],
            category=e.get("category", "general"),
            description=e.get("description", "")) for e in d.get("element_types", [])]
        els = []
        for e in d.get("elements", []):
            e = dict(e)
            e["status"] = Status(e.get("status", Status.REVIEW.value))
            els.append(Element(**e))
        rb = [RebarItem(**r) for r in d.get("rebar", [])]
        bq = []
        for b in d.get("boq", []):
            b = dict(b)
            b["status"] = Status(b.get("status", Status.REVIEW.value))
            bq.append(BoqLine(**b))
        return cls(name=d["name"], currency=d.get("currency", ""),
                   code_profile=d.get("code_profile", ""),
                   buildings=d.get("buildings", []), element_types=ets,
                   elements=els, rebar=rb, boq=bq, limits=d.get("limits", {}),
                   steel_density=d.get("steel_density", 7850.0))

    def to_dict(self) -> dict:
        def enc(o):
            if isinstance(o, Enum):
                return o.value
            if hasattr(o, "__dataclass_fields__"):
                return {k: enc(v) for k, v in o.__dict__.items()}
            if isinstance(o, list):
                return [enc(i) for i in o]
            if isinstance(o, dict):
                return {k: enc(v) for k, v in o.items()}
            return o
        return enc(self)

    @classmethod
    def load(cls, path: str) -> "Project":
        with open(path, encoding="utf-8") as f:
            return cls.from_dict(json.load(f))

    def save(self, path: str) -> None:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(self.to_dict(), f, ensure_ascii=False, indent=2)
