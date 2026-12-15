from __future__ import annotations
import sys
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QMainWindow, QTabWidget, QWidget,
                               QFormLayout, QLineEdit, QVBoxLayout, QPushButton,
                               QFileDialog, QMessageBox, QLabel, QTableWidget,
                               QTableWidgetItem, QPlainTextEdit, QSplitter)
from ..library import BUILTIN
from ..model import Project, Status
from .. import uiconv as U
from ..engine import compute, steel_summary
from ..pricing import price, totals
from ..verify import verify
from ..report import write_xlsx
from .widgets import DictTable

STATUSES = [s.value for s in Status]


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("qsboq - Quantity Survey / BOQ")
        self.resize(1200, 750)
        self.path: str | None = None
        self.tabs = QTabWidget()
        self.setCentralWidget(self.tabs)

        # --- project tab
        w = QWidget(); f = QFormLayout(w)
        self.name = QLineEdit(); self.currency = QLineEdit()
        self.profile = QLineEdit(); self.density = QLineEdit("7850")
        self.profile.setPlaceholderText("اسم ملف الكود المختار (وصف فقط) / code profile label")
        f.addRow("اسم المشروع / Project name", self.name)
        f.addRow("العملة / Currency", self.currency)
        f.addRow("ملف الكود / Code profile", self.profile)
        f.addRow("كثافة الحديد kg/m3 / Steel density", self.density)
        self.limits = DictTable([("key", "حد / Limit key (e.g. steel_kg_m3_max)", None),
                                 ("value", "القيمة / Value", None)])
        f.addRow(QLabel("حدود يدخلها المستخدم (اختيارية) / User limits:"), self.limits)
        self.buildings = DictTable([("name", "مبنى / Building", None),
                                    ("levels", "الأدوار (مفصولة بفاصلة) / Levels", None)])
        f.addRow(QLabel("المباني / Buildings:"), self.buildings)
        self.tabs.addTab(w, "1. المشروع")

        # --- element types
        w = QWidget(); lay = QVBoxLayout(w)
        info = QLabel("القوالب الجاهزة (هندسة فقط): "
                      + ", ".join(t.key for t in BUILTIN)
                      + "\nصيغة المخرجات: الاسم : المعادلة : الوحدة : نسبة الهدر ; ...")
        info.setWordWrap(True)
        copy = QPushButton("نسخ القوالب الجاهزة للتعديل / Copy built-in types")
        copy.clicked.connect(self.copy_builtin)
        self.types = DictTable([("key", "المفتاح / key", None), ("name", "الاسم / name", None),
                                ("category", "الفئة / category", None),
                                ("params", "المعاملات (فاصلة) / params", None),
                                ("outputs", "المخرجات / outputs", None)])
        lay.addWidget(info); lay.addWidget(copy); lay.addWidget(self.types)
        self.tabs.addTab(w, "2. أنواع العناصر")

        # --- elements
        self.elements = DictTable([("id", "المعرّف", None), ("type", "النوع", None),
                                   ("building", "المبنى", None), ("level", "الدور", None),
                                   ("material", "المادة/الرتبة", None),
                                   ("count", "العدد", None),
                                   ("params", "الأبعاد name=value; ...", None),
                                   ("source", "مرجع المخطط", None),
                                   ("status", "الحالة", STATUSES), ("note", "ملاحظة", None)])
        self.tabs.addTab(self.elements, "3. العناصر")

        # --- rebar
        self.rebar = DictTable([("element_id", "العنصر", None), ("mark", "العلامة", None),
                                ("dia_mm", "القطر mm", None), ("count", "العدد", None),
                                ("length_m", "الطول m", None), ("note", "ملاحظة", None)])
        self.tabs.addTab(self.rebar, "4. حديد التسليح")

        # --- boq
        self.boq = DictTable([("code", "الكود", None), ("description", "الوصف", None),
                              ("unit", "الوحدة", None),
                              ("source", "مصدر الكمية (JSON)", None),
                              ("material_rate", "سعر المواد", None),
                              ("labor_rate", "سعر المصنعية", None),
                              ("status", "الحالة", STATUSES)])
        self.tabs.addTab(self.boq, "5. بنود المقايسة")

        # --- results
        w = QWidget(); lay = QVBoxLayout(w)
        run = QPushButton("حساب وتحقق / Calculate and verify")
        run.clicked.connect(self.refresh)
        self.summary = QLabel(""); self.summary.setTextFormat(Qt.PlainText)
        self.res_boq = QTableWidget(0, 9)
        self.res_boq.setHorizontalHeaderLabels(["Code", "Description", "Unit", "Qty",
                                                "Material", "Labour", "Total", "Status", "Note"])
        self.findings = QPlainTextEdit(); self.findings.setReadOnly(True)
        sp = QSplitter(Qt.Vertical); sp.addWidget(self.res_boq); sp.addWidget(self.findings)
        lay.addWidget(run); lay.addWidget(self.summary); lay.addWidget(sp)
        self.tabs.addTab(w, "6. النتائج والتحقق")

        mb = self.menuBar(); m = mb.addMenu("ملف / File")
        for text, fn in [("جديد / New", self.new), ("فتح / Open...", self.open),
                         ("حفظ / Save", self.save), ("حفظ باسم / Save as...", self.save_as),
                         ("تصدير Excel / Export...", self.export)]:
            m.addAction(text, fn)

    # ---------- project <-> widgets ----------
    def to_dict(self) -> dict:
        types = []
        for r in self.types.rows():
            types.append({"key": r["key"], "name": r["name"] or r["key"],
                          "category": r["category"] or "general",
                          "params": [x.strip() for x in r["params"].split(",") if x.strip()],
                          "outputs": U.parse_outputs(r["outputs"])})
        els = []
        for r in self.elements.rows():
            els.append({"id": r["id"], "type": r["type"], "building": r["building"],
                        "level": r["level"], "material": r["material"],
                        "count": float(r["count"] or 1), "params": U.parse_params(r["params"]),
                        "source": r["source"], "status": r["status"] or Status.REVIEW.value,
                        "note": r["note"]})
        rb = [{"element_id": r["element_id"], "mark": r["mark"], "dia_mm": float(r["dia_mm"]),
               "count": float(r["count"]), "length_m": float(r["length_m"]), "note": r["note"]}
              for r in self.rebar.rows()]
        bq = [{"code": r["code"], "description": r["description"], "unit": r["unit"],
               "source": U.parse_source(r["source"]),
               "material_rate": U.opt_float(r["material_rate"]),
               "labor_rate": U.opt_float(r["labor_rate"]),
               "status": r["status"] or Status.REVIEW.value} for r in self.boq.rows()]
        return {"name": self.name.text() or "Untitled", "currency": self.currency.text(),
                "code_profile": self.profile.text(),
                "steel_density": float(self.density.text() or 7850),
                "buildings": [{"name": r["name"],
                               "levels": [x.strip() for x in r["levels"].split(",") if x.strip()]}
                              for r in self.buildings.rows()],
                "limits": {r["key"]: float(r["value"]) for r in self.limits.rows()},
                "element_types": types, "elements": els, "rebar": rb, "boq": bq}

    def project(self) -> Project:
        return Project.from_dict(self.to_dict())

    def load_project(self, p: Project):
        self.name.setText(p.name); self.currency.setText(p.currency)
        self.profile.setText(p.code_profile); self.density.setText(f"{p.steel_density:g}")
        for t in (self.limits, self.buildings, self.types, self.elements, self.rebar, self.boq):
            t.clear()
        for k, v in p.limits.items():
            self.limits.add_row({"key": k, "value": v})
        for b in p.buildings:
            self.buildings.add_row({"name": b.get("name", ""),
                                    "levels": ", ".join(b.get("levels", []))})
        for t in p.element_types:
            self.types.add_row({"key": t.key, "name": t.name, "category": t.category,
                                "params": ", ".join(t.params),
                                "outputs": U.fmt_outputs([o.__dict__ for o in t.outputs])})
        for e in p.elements:
            self.elements.add_row({"id": e.id, "type": e.type, "building": e.building,
                                   "level": e.level, "material": e.material, "count": f"{e.count:g}",
                                   "params": U.fmt_params(e.params), "source": e.source,
                                   "status": e.status.value, "note": e.note})
        for r in p.rebar:
            self.rebar.add_row(r.__dict__)
        for b in p.boq:
            self.boq.add_row({"code": b.code, "description": b.description, "unit": b.unit,
                              "source": U.fmt_source(b.source),
                              "material_rate": "" if b.material_rate is None else b.material_rate,
                              "labor_rate": "" if b.labor_rate is None else b.labor_rate,
                              "status": b.status.value})

    # ---------- actions ----------
    def err(self, e):
        QMessageBox.warning(self, "خطأ في المدخلات / Input error", str(e))

    def copy_builtin(self):
        have = {r["key"] for r in self.types.rows()}
        for t in BUILTIN:
            if t.key not in have:
                self.types.add_row({"key": t.key, "name": t.name, "category": t.category,
                                    "params": ", ".join(t.params),
                                    "outputs": U.fmt_outputs([o.__dict__ for o in t.outputs])})

    def new(self):
        self.path = None
        self.load_project(Project(name=""))

    def open(self):
        f, _ = QFileDialog.getOpenFileName(self, "Open", "", "Project (*.json)")
        if f:
            try:
                self.load_project(Project.load(f)); self.path = f
            except Exception as e:
                self.err(e)

    def save_as(self):
        f, _ = QFileDialog.getSaveFileName(self, "Save", "", "Project (*.json)")
        if f:
            self.path = f; self.save()

    def save(self):
        if not self.path:
            return self.save_as()
        try:
            self.project().save(self.path)
            self.statusBar().showMessage("saved " + self.path, 4000)
        except Exception as e:
            self.err(e)

    def export(self):
        f, _ = QFileDialog.getSaveFileName(self, "Export", "", "Excel (*.xlsx)")
        if f:
            try:
                write_xlsx(self.project(), f)
                self.statusBar().showMessage("exported " + f, 4000)
            except Exception as e:
                self.err(e)

    def refresh(self):
        try:
            p = self.project()
        except Exception as e:
            return self.err(e)
        qs = compute(p); st = steel_summary(p)
        lines = price(p, qs, st["total_kg"]); tot = totals(lines)
        overall, finds = verify(p)
        self.summary.setText(
            f"Status: {overall.value} | Rebar: {st['total_kg']:.2f} kg | "
            f"Material: {tot['material']:.2f} | Labour: {tot['labor']:.2f} | "
            f"Total: {tot['total']:.2f} {p.currency}")
        self.res_boq.setRowCount(0)
        for l in lines:
            vals = [l.code, l.description, l.unit, l.qty, l.material_cost, l.labor_cost,
                    l.total, l.status.value, l.note]
            r = self.res_boq.rowCount(); self.res_boq.insertRow(r)
            for c, v in enumerate(vals):
                txt = "" if v is None else (f"{v:.3f}" if isinstance(v, float) else str(v))
                self.res_boq.setItem(r, c, QTableWidgetItem(txt))
        self.res_boq.resizeColumnsToContents()
        self.findings.setPlainText("\n".join(
            f"[{f.status.value}] {f.ref}: {f.message}" for f in finds) or "No findings.")


def main() -> int:
    app = QApplication(sys.argv)
    app.setLayoutDirection(Qt.RightToLeft)
    w = MainWindow(); w.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
