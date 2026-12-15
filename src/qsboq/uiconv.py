"""Text <-> data conversions used by the editing screens (no Qt dependency)."""
from __future__ import annotations
import json


def parse_params(text: str) -> dict[str, float]:
    out: dict[str, float] = {}
    for part in text.replace("\n", ";").split(";"):
        part = part.strip()
        if not part:
            continue
        if "=" not in part:
            raise ValueError(f"expected name=value, got '{part}'")
        k, v = part.split("=", 1)
        out[k.strip()] = float(v.strip())
    return out


def fmt_params(d: dict) -> str:
    return "; ".join(f"{k}={v:g}" for k, v in d.items())


def parse_outputs(text: str) -> list[dict]:
    """'name : expr : unit : waste ; ...'  (waste optional, fraction)."""
    res = []
    for part in text.split(";"):
        part = part.strip()
        if not part:
            continue
        f = [x.strip() for x in part.split(":")]
        if len(f) < 3:
            raise ValueError(f"output needs name : expression : unit, got '{part}'")
        res.append({"name": f[0], "expr": f[1], "unit": f[2],
                    "waste": float(f[3]) if len(f) > 3 and f[3] else 0.0})
    return res


def fmt_outputs(outs: list[dict]) -> str:
    return " ; ".join(f"{o['name']} : {o['expr']} : {o['unit']} : {o.get('waste', 0):g}"
                      for o in outs)


def parse_source(text: str) -> dict:
    """Quantity source of a BOQ line. JSON, e.g.
    {"aggregate": {"type": "slab", "output": "volume", "material": "G1"}}
    {"rebar_kg": true, "divisor": 1}   or   {"manual": 12.5}"""
    text = text.strip()
    if not text:
        raise ValueError("quantity source is empty")
    return json.loads(text)


def fmt_source(d: dict) -> str:
    return json.dumps(d, ensure_ascii=False)


def opt_float(text: str):
    text = (text or "").strip()
    return float(text) if text else None
