"""
run_flny_table.py -- run one table for the CA, FL and NY tract instances and
write their rows to a separate <table>_FLNYCA_<group>.csv, leaving the CSV of
the other instances untouched.

run_table.py clears a table's CSV before it runs, so running it directly on the
CA/FL/NY dataset would overwrite the rows of the other instances. This wrapper
sets the existing CSV aside, runs run_table.py on the CA/FL/NY dataset, renames
the new output to <table>_FLNYCA_<group>.csv, and puts the original CSV back.

    python scripts/run_flny_table.py --table lower_bound_s --group black
    python scripts/run_flny_table.py --table lower_bound_s --group hispanic
"""
import argparse
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from paths import RESULTS  # noqa: E402

# dataset key in data/instances.json for each group
DATASET = {"black": "flnyca", "hispanic": "flnyca_hispanic"}

# CSVs each table writes, relative to results/<group>/ ("@" = relative to results/)
TABLE_CSV = {
    "instance_info":     ["instance_info.csv"],
    "lower_bound_s":     ["lower_bound_s_table.csv"],
    "upper_bound_mm":    ["upper_bound_minority_table.csv"],
    "fixing":            ["fixing_info.csv", "fixing_info_each_pass.csv"],
    "symmetry":          ["symmetry_table.csv"],
    "symmetry_feasible": ["symmetry_table_feasible.csv"],
    "gerrychain":        ["@gerrychain/gerrychain.csv"],
    "point_check":       ["point_check.csv"],
    "upper_bound_s":     ["upper_bound_s_table.csv"],
    "interesting_s":     ["interesting_s_vals.csv"],
}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--table", required=True, choices=sorted(TABLE_CSV))
    ap.add_argument("--group", required=True, choices=["black", "hispanic"])
    args = ap.parse_args()

    resdir = os.path.join(RESULTS, args.group)
    targets = [os.path.join(RESULTS, fn[1:]) if fn.startswith("@") else os.path.join(resdir, fn)
               for fn in TABLE_CSV[args.table]]

    # 1. set the existing CSVs aside
    stash = tempfile.mkdtemp(prefix="flnyca_stash_")
    saved = {}
    for t in targets:
        if os.path.exists(t):
            dst = os.path.join(stash, os.path.basename(t))
            shutil.move(t, dst)
            saved[t] = dst

    # 2. run
    cmd = [sys.executable, os.path.join(HERE, "run_table.py"),
           "--table", args.table, "--group", args.group, "--dataset", DATASET[args.group]]
    print(" ".join(cmd))
    sys.stdout.flush()
    rc = subprocess.call(cmd)

    # 3. rename the new output, 4. restore the original
    try:
        for t in targets:
            if os.path.exists(t):
                out = t.replace(".csv", "_FLNYCA_%s.csv" % args.group)
                shutil.move(t, out)
                print("CA/FL/NY rows -> %s" % out)
            else:
                print("NOTE: %s produced no rows" % t)
    finally:
        for t, src in saved.items():
            shutil.move(src, t)
        shutil.rmtree(stash, ignore_errors=True)

    sys.exit(rc)


if __name__ == "__main__":
    main()
