"""
run_ms_county_timing.py -- time the majority-Black MS county instance at s = 6
with and without the symmetry-breaking constraints (Section 7 of the paper and
the feasible-regime row of the symmetry table in the Online Supplement).

    without symmetry breaking: labeling_model(True, True, False)
    with    symmetry breaking: labeling_model(True, True, True)

Each variant is solved REPS times, alternating; the times are written to
results/black/ms_county_timing.csv. Run it on an otherwise idle machine.

    python scripts/run_ms_county_timing.py            (a few minutes)
"""
import csv
import os
import sys
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from paths import RESULTS  # noqa: E402

REPS = 3
S = 6
OUT = os.path.join(RESULTS, "black", "ms_county_timing.csv")


def main():
    from comp_experiment import problem_instance
    inst = problem_instance("MS", "county", None, "black")
    inst.s = S
    inst.model_time_limit = 3600
    print("k_m =", inst.k_minority)

    rows = []
    for rep in range(1, REPS + 1):
        for sym in (False, True):
            t0 = time.time()
            inst.labeling_model(True, True, sym)
            dt = time.time() - t0
            m = inst.m
            try:
                bound = m.ObjBound
            except Exception:
                bound = None
            rows.append(dict(rep=rep, symmetry=int(sym), k_m=inst.k_minority, s=S,
                             status=m.status, obj=inst.num_minority_districts, bound=bound,
                             seconds=round(dt, 2), gurobi_seconds=round(m.Runtime, 2)))
            print("rep %d  symmetry=%d  status=%s  obj=%s  bound=%s  %.2f s"
                  % (rep, sym, m.status, inst.num_minority_districts, bound, dt), flush=True)

    with open(OUT, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print("wrote", OUT)


if __name__ == "__main__":
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        sys.exit(0)
    main()
