from __future__ import annotations
import argparse, sys
from .model import Project
from .verify import verify
from .report import write_xlsx


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="qsboq")
    sub = ap.add_subparsers(dest="cmd", required=True)
    v = sub.add_parser("verify", help="check a project file")
    v.add_argument("project")
    r = sub.add_parser("report", help="write an Excel report")
    r.add_argument("project")
    r.add_argument("-o", "--output", required=True)
    a = ap.parse_args(argv)
    p = Project.load(a.project)
    if a.cmd == "verify":
        overall, finds = verify(p)
        for f in finds:
            print(f"[{f.status.value}] {f.ref}: {f.message}")
        print("Overall:", overall.value)
        return 0
    write_xlsx(p, a.output)
    print("written", a.output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
