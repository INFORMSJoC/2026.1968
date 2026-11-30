"""
run_belotti_one.py -- wrapper around county_main.py of Belotti, Buchanan, and
Ezazipour (https://github.com/AustinLBuchanan/Polsby_Popper_optimization).
Place it in the src/ folder of that repository (see README.md here).

county_main.py ends a run with export_to_png and export_to_csv, which need
shapefiles and block-assignment files that are not part of our data, and both
run before the summary row is written. This wrapper replaces only these two
exporters: export_to_csv writes the plan as GEOID20,district, which
scripts/score_belotti_plans.py scores, and export_to_png is skipped. The model
and the solution method run unchanged.

    python run_belotti_one.py <state> <level> <objective> <contiguity> [timelimit=...]
    e.g.  python run_belotti_one.py MS county invpp lcut timelimit=3600
"""
import csv as _csv
import export


def _png(DG, labeling, png_filename, resize_factor=3):
    # Skip: their PNG export needs C:/districting-data-2020/<state>_<level>.shp.
    return


def _csv_export(DG, labeling, csv_filename):
    # Write GEOID20,district directly (no <state>_CD.baf needed). labeling[i] is
    # the 0-based district index of node i.
    with open(csv_filename, 'w', newline='') as fh:
        w = _csv.writer(fh)
        w.writerow(['GEOID20', 'district'])
        for i in DG.nodes:
            w.writerow([DG.nodes[i]['GEOID20'], labeling[i]])


export.export_to_png = _png
export.export_to_csv = _csv_export

# Gurobi 13 removed the internal helper gp.getsol that their tract warm-start
# (hess.hess_heuristic, line ~183) calls. Its return value is DISCARDED there
# (the next line reads x[i,j].x directly), so the call is vestigial -- supplying
# a no-op restores it without changing their heuristic at all.
import gurobipy as _gp  # noqa: E402
if not hasattr(_gp, "getsol"):
    _gp.getsol = lambda *a, **k: None

import county_main  # noqa: E402  (import after patching `export`)

if __name__ == "__main__":
    county_main.main()
