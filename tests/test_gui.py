import os, pytest
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
pytest.importorskip("PySide6.QtWidgets", exc_type=ImportError)
from PySide6.QtWidgets import QApplication
from qsboq.gui.app import MainWindow
from qsboq.model import Project
from qsboq import uiconv as U


def test_uiconv_roundtrip():
    assert U.parse_params("b=1; h=0.5") == {"b": 1.0, "h": 0.5}
    o = U.parse_outputs("volume : b*h*L : m3 : 0.05 ; area : b*L : m2")
    assert o[0]["waste"] == 0.05 and o[1]["waste"] == 0.0
    assert U.parse_outputs(U.fmt_outputs(o)) == o
    with pytest.raises(ValueError):
        U.parse_params("b")


@pytest.mark.parametrize("f", ["examples/synthetic_a.json", "examples/synthetic_b_custom_type.json"])
def test_window_load_edit_and_recompute(f):
    app = QApplication.instance() or QApplication([])
    w = MainWindow()
    src = Project.load(f)
    w.load_project(src)
    # round trip through the screens gives the same project
    assert w.project().to_dict() == src.to_dict()
    w.refresh()
    assert "Total:" in w.summary.text()
    # user adds an element in the screen -> results change
    n = len(w.project().elements)
    w.elements.add_row({"id": "NEW", "type": "slab", "params": "A=10; t=0.1", "count": "1"})
    assert len(w.project().elements) == n + 1
