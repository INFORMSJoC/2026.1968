"""
add_flnyca_frontier.py -- write the CA, FL, and NY rows of
results/tradeoff/tradeoff_frontier.csv, the data of Figure 1.

For each instance and number m of majority-minority districts, the frontier
column lists the smallest diameter of any GerryChain plan with at least m such
districts, over all runs: the frontiers recorded in
results/gerrychain/gerrychain_FLNYCA.csv and gerrychain_FL_NY.csv, and the plans
stored as results/<group>/gerrychain/<STATE>_tract_(s,mm).pckl. A plan with m
districts also serves every level below m, which fills in the intermediate levels.

    python scripts/add_flnyca_frontier.py            # preview
    python scripts/add_flnyca_frontier.py --write    # update the CSV
"""
import argparse
import csv
import os
import re
import glob
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from paths import RESULTS  # noqa: E402

FRONTIER = os.path.join(RESULTS, "tradeoff", "tradeoff_frontier.csv")
GC = [os.path.join(RESULTS, "gerrychain", "gerrychain_FLNYCA.csv"),
      os.path.join(RESULTS, "gerrychain", "gerrychain_FL_NY.csv")]   # NY, majority-Latino
NEW_STATES = ("FL", "NY", "CA")

# k, from the apportionment table
K = {"FL": 28, "NY": 26, "CA": 52}

# upper bounds k_m (Table 6)
KM_UB = {("FL", "black"): 4,  ("FL", "hispanic"): 10,
         ("NY", "black"): 6,  ("NY", "hispanic"): 5,
         ("CA", "black"): 0,  ("CA", "hispanic"): 33}


def parse_frontier(text):
    """'(21|14) (20|11)' -> {14: 21, 11: 20}"""
    out = {}
    for s, mm in re.findall(r"\((\d+)\|(\d+)\)", text or ""):
        s, mm = int(s), int(mm)
        if mm and (mm not in out or s < out[mm]):
            out[mm] = s
    return out


def expand(points):
    """Fill intermediate levels by monotonicity: a plan with m districts also
    serves every level below m, at the same diameter."""
    if not points:
        return {}, 0
    best = max(points)
    filled = {}
    for level in range(1, best + 1):
        # smallest diameter among plans achieving at least this level
        cands = [s for mm, s in points.items() if mm >= level]
        filled[level] = min(cands)
    return filled, best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()

    points = {(st, g): {} for st in NEW_STATES for g in ("black", "hispanic")}

    def add(st, grp, pts):
        for mm, d in pts.items():
            cur = points[(st, grp)]
            if mm not in cur or d < cur[mm]:
                cur[mm] = d

    for path in GC:
        with open(path) as fh:
            for r in csv.DictReader(fh, skipinitialspace=True):
                st = r["State"].strip()
                grp = (r.get("group") or "hispanic").strip()   # gerrychain_FL_NY.csv is Latino only
                if st in NEW_STATES:
                    add(st, grp, parse_frontier(r.get("pareto frontier", "")))
    for (st, grp) in points:
        for fn in glob.glob(os.path.join(RESULTS, grp, "gerrychain", "%s_tract_(*).pckl" % st)):
            m = re.search(r"\((\d+),(\d+)\)\.pckl$", fn)
            if m and int(m.group(2)) > 0:
                add(st, grp, {int(m.group(2)): int(m.group(1))})

    new_rows = []
    for (st, grp), pts in points.items():
        filled, best = expand(pts)
        frontier_str = " ".join("%d:%d" % (lvl, filled[lvl])
                                for lvl in sorted(filled))
        new_rows.append([st, "tract", grp, K[st], KM_UB[(st, grp)],
                         best, frontier_str, ""])

    order = {"black": 0, "hispanic": 1}
    new_rows.sort(key=lambda x: (order[x[2]], x[0]))

    print("Rows to add:\n")
    hdr = ["State", "level", "group", "k", "kmUB(Tab3)", "max_MM_found",
           "frontier s_min(k_m)", "s*_proven"]
    print("  " + " | ".join(hdr))
    for r in new_rows:
        print("  " + " | ".join(str(c) for c in r))

    if not args.write:
        print("\n(preview only; pass --write to append)")
        return

    with open(FRONTIER) as fh:
        existing = [l.rstrip("\n") for l in fh if l.strip()]
    kept = [existing[0]] + [l for l in existing[1:]
                            if l.split(",")[0] not in NEW_STATES]
    with open(FRONTIER, "w", newline="") as fh:
        fh.write("\n".join(kept) + "\n")
        w = csv.writer(fh)
        w.writerows(new_rows)
    print("\nWrote %s" % FRONTIER)


if __name__ == "__main__":
    main()
