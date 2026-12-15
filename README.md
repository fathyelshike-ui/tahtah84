# qsboq: generic quantity takeoff, pricing and verification engine

Project-agnostic. No project data, prices or code values are built in; the user enters them.

## Principles
- Element types are defined by formulas (safe evaluator). Add your own in any project.
- No default prices. A line without rates is flagged `Missing Information`, never guessed.
- Material and labour are priced separately.
- Every element/line carries a status: Verified, Requires Review, Missing Information, Engineering Conflict, Not Approved for Final Reporting.
- Code thresholds (e.g. steel kg/m3) exist only as user input in `limits`.
- Rebar weight is computed from diameter and density (project input).

## Use
    pip install -e ".[dev]"
    pytest
    qsboq verify examples/synthetic_a.json
    qsboq report examples/synthetic_a.json -o report.xlsx

Examples are synthetic test data. Real projects are separate JSON files (keep them out of git if private).

## Desktop app
    pip install -e ".[gui]"
    qsboq-gui
Screens: project, element types (user formulas), elements, rebar, BOQ lines, results/verification. Save/Open as JSON, export to Excel.
Nothing in the code is specific to any project; real projects are entered through the screens.

## Roadmap
SQLite storage, Excel/CSV import, PDF reports; each phase needs approval.
Windows exe: Actions > "Build Windows exe" (GUI + CLI).
