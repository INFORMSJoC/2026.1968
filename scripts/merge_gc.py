"""
merge_gc.py -- combine the per-instance results/gerrychain/gerrychain_<STATE>_<group>.csv
files written by run_gc_one.py into results/gerrychain/gerrychain_FLNYCA.csv.

    python scripts/merge_gc.py
"""
import csv
import glob
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from paths import RESULTS  # noqa: E402

GC_DIR = os.path.join(RESULTS, "gerrychain")
STATES = ("FL", "NY", "CA")
OUT = os.path.join(GC_DIR, "gerrychain_FLNYCA.csv")
HEADER = ["State", "parcel level", "group", "iterations", "time",
          "best #MM", "s at best", "pareto frontier"]


def main():
    rows = []
    # only the per-instance files written by run_gc_one.py
    paths = sorted(set(
        p for st in STATES for g in ("black", "hispanic")
        for p in glob.glob(os.path.join(GC_DIR, "gerrychain_%s_%s.csv" % (st, g)))))
    for path in paths:
        if os.path.basename(path) == OUT:
            continue
        with open(path) as fh:
            r = [row for row in csv.reader(fh) if row]
        if len(r) < 2:
            print("  ! %s has no data row, skipping" % path)
            continue
        for row in r[1:]:
            if len(row) != len(HEADER):
                print("  ! %s: expected %d columns, got %d, skipping"
                      % (path, len(HEADER), len(row)))
                continue
            rows.append(row)
        print("  + %s" % path)

    if not rows:
        print("No per-instance GerryChain files found. Nothing to merge.")
        return

    with open(OUT, "w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(HEADER)
        w.writerows(rows)

    print("\nWrote %s with %d row(s):\n" % (OUT, len(rows)))
    widths = [max(len(str(x)) for x in [HEADER[i]] + [r[i] for r in rows])
              for i in range(len(HEADER))]
    print("  " + "  ".join(h.ljust(widths[i]) for i, h in enumerate(HEADER)))
    for r in rows:
        print("  " + "  ".join(str(c).ljust(widths[i]) for i, c in enumerate(r)))


if __name__ == "__main__":
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        sys.exit(0)
    main()
