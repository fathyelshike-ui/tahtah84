"""Excel report writer (values; every line carries its status)."""
from __future__ import annotations
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill
from .engine import compute, steel_summary
from .pricing import price, totals
from .verify import verify

HDR = PatternFill("solid", fgColor="1F3864")


def _head(ws, cols):
    ws.append(cols)
    for c in ws[1]:
        c.font = Font(bold=True, color="FFFFFF")
        c.fill = HDR
    ws.sheet_view.rightToLeft = False


def write_xlsx(p, path: str) -> None:
    qs = compute(p)
    st = steel_summary(p)
    lines = price(p, qs, st["total_kg"])
    tot = totals(lines)
    overall, finds = verify(p)
    wb = Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws.append(["Project", p.name])
    ws.append(["Code profile (label)", p.code_profile])
    ws.append(["Overall status", overall.value])
    ws.append(["Rebar total (kg)", st["total_kg"]])
    ws.append([f"Material cost ({p.currency})", tot["material"]])
    ws.append([f"Labour cost ({p.currency})", tot["labor"]])
    ws.append([f"Total ({p.currency})", tot["total"]])
    ws.append(["Unpriced lines", ", ".join(tot["unpriced_lines"])])
    ws.column_dimensions["A"].width = 28
    ws.column_dimensions["B"].width = 40

    w = wb.create_sheet("Quantities")
    _head(w, ["Element", "Type", "Building", "Level", "Material", "Output",
              "Unit", "Net", "Waste", "Gross", "Status", "Error"])
    for q in qs:
        w.append([q.element_id, q.type_key, q.building, q.level, q.material,
                  q.output, q.unit, q.net, q.waste, q.gross, q.status.value, q.error])

    w = wb.create_sheet("Rebar BBS")
    _head(w, ["Element", "Mark", "Dia mm", "Count", "Length m", "Weight kg"])
    for r in st["rows"]:
        w.append([r["element_id"], r["mark"], r["dia_mm"], r["count"],
                  r["length_m"], r["weight_kg"]])
    for d, kg in sorted(st["by_dia"].items()):
        w.append(["", "TOTAL", d, "", "", kg])

    w = wb.create_sheet("BOQ")
    _head(w, ["Code", "Description", "Unit", "Qty", "Material rate", "Labour rate",
              "Material cost", "Labour cost", "Total", "Status", "Note"])
    for l in lines:
        w.append([l.code, l.description, l.unit, l.qty, l.material_rate,
                  l.labor_rate, l.material_cost, l.labor_cost, l.total,
                  l.status.value, l.note])

    w = wb.create_sheet("Verification")
    _head(w, ["Status", "Ref", "Message"])
    for x in finds:
        w.append([x.status.value, x.ref, x.message])
    wb.save(path)
