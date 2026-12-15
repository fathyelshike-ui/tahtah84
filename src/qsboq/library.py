"""Generic geometric element templates. Pure geometry: no code values, no prices.
Users may copy, edit or add their own types in any project."""
from __future__ import annotations
from .model import ElementType, Output

BUILTIN: list[ElementType] = [
    ElementType("box_member", "Rectangular member (footing, column, beam, ...)",
                ["b", "h", "L"],
                [Output("volume", "b*h*L", "m3"),
                 Output("formwork", "2*(b+h)*L", "m2")],
                "concrete"),
    ElementType("slab", "Slab / raft / plain-concrete layer",
                ["A", "t"],
                [Output("volume", "A*t", "m3"),
                 Output("area", "A", "m2")],
                "concrete"),
    ElementType("circular_member", "Circular column / pile",
                ["d", "L"],
                [Output("volume", "pi*d*d/4*L", "m3"),
                 Output("formwork", "pi*d*L", "m2")],
                "concrete"),
    ElementType("wall_masonry", "Masonry wall",
                ["L", "H", "openings"],
                [Output("area", "L*H-openings", "m2")],
                "masonry"),
    ElementType("finish_area", "Finish over an area (plaster, paint, tiles, ...)",
                ["A"], [Output("area", "A", "m2")], "finishes"),
    ElementType("excavation", "Excavation / fill volume",
                ["L", "W", "D"], [Output("volume", "L*W*D", "m3")], "earthworks"),
]


def builtin_map() -> dict[str, ElementType]:
    return {t.key: t for t in BUILTIN}
