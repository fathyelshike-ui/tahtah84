"""Safe evaluation of user-defined formulas (no eval/exec of arbitrary code)."""
from __future__ import annotations
import ast, math, operator

_BIN = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
        ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod}
_UN = {ast.USub: operator.neg, ast.UAdd: operator.pos}
_FUNCS = {"min": min, "max": max, "abs": abs, "sqrt": math.sqrt,
          "ceil": math.ceil, "floor": math.floor, "round": round}
_CONSTS = {"pi": math.pi}


class FormulaError(ValueError):
    pass


def variables(expr: str) -> set[str]:
    """Names a formula needs (excluding functions and constants)."""
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise FormulaError(f"bad formula '{expr}': {e}") from e
    return {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)
            and n.id not in _FUNCS and n.id not in _CONSTS}


def evaluate(expr: str, env: dict[str, float]) -> float:
    try:
        tree = ast.parse(expr, mode="eval")
    except SyntaxError as e:
        raise FormulaError(f"bad formula '{expr}': {e}") from e

    def ev(n):
        if isinstance(n, ast.Expression):
            return ev(n.body)
        if isinstance(n, ast.Constant) and isinstance(n.value, (int, float)) \
                and not isinstance(n.value, bool):
            return n.value
        if isinstance(n, ast.Name):
            if n.id in env:
                return env[n.id]
            if n.id in _CONSTS:
                return _CONSTS[n.id]
            raise FormulaError(f"missing value for '{n.id}' in '{expr}'")
        if isinstance(n, ast.BinOp) and type(n.op) in _BIN:
            return _BIN[type(n.op)](ev(n.left), ev(n.right))
        if isinstance(n, ast.UnaryOp) and type(n.op) in _UN:
            return _UN[type(n.op)](ev(n.operand))
        if isinstance(n, ast.Call) and isinstance(n.func, ast.Name) \
                and n.func.id in _FUNCS and not n.keywords:
            return _FUNCS[n.func.id](*[ev(a) for a in n.args])
        raise FormulaError(f"unsupported syntax in '{expr}'")

    try:
        return float(ev(tree))
    except ZeroDivisionError as e:
        raise FormulaError(f"division by zero in '{expr}'") from e
