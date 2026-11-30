"""
run_table.py -- run one experiment over a list of instances and write its CSV.

    python scripts/run_table.py --table <name> --group <black|hispanic|none> --dataset <key>

--dataset is a key of data/instances.json (e.g. paper, hispanic_paper, county,
flnyca, flnyca_hispanic). Each table calls one method of
comp_experiment.problem_instance and writes results/<group>/<csv>:

    instance_info      generate_instance_info               instance_info.csv
    lower_bound_s      generate_lower_bound_s_table         lower_bound_s_table.csv
    upper_bound_mm     generate_upper_bound_minority_table  upper_bound_minority_table.csv
    fixing             generate_fixing_info                 fixing_info.csv, fixing_info_each_pass.csv
    symmetry           generate_symmetry_table              symmetry_table.csv
    symmetry_feasible  generate_symmetry_feasible_table     symmetry_table_feasible.csv
    gerrychain         generate_gerrychain_run              results/gerrychain/gerrychain.csv
    point_check        check_points_with_prescribed_model   point_check.csv
    upper_bound_s      create_upper_bound_s_table           upper_bound_s_table.csv
    interesting_s      find_interesting_s_vals_no_minority  interesting_s_vals.csv

Run lower_bound_s before the other tables: the instance constructor caches l_s
and the independent sets, which the later tables reuse.
"""
import argparse
import json
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from paths import DATA, RESULTS  # noqa: E402

TABLES = {
    "instance_info":  "generate_instance_info",
    "lower_bound_s":  "generate_lower_bound_s_table",
    "upper_bound_mm": "generate_upper_bound_minority_table",
    "fixing":         "generate_fixing_info",
    "symmetry":          "generate_symmetry_table",           # s = l_s (infeasible regime)
    "symmetry_feasible": "generate_symmetry_feasible_table",  # s from data/instances.json (feasible regime)
    "gerrychain":     "generate_gerrychain_run",             # heuristic plans (incumbents for Table 6)
    "point_check":    "check_points_with_prescribed_model",
    "upper_bound_s":  "create_upper_bound_s_table",
    "interesting_s":  "find_interesting_s_vals_no_minority",
}

# the CSV(s) each table writes; removed at the start so a re-run produces a CLEAN
# table instead of appending to (and duplicating) a previous run's rows.
TABLE_CSV = {
    "instance_info":  ["instance_info.csv"],
    "lower_bound_s":  ["lower_bound_s_table.csv"],
    "upper_bound_mm": ["upper_bound_minority_table.csv"],
    "fixing":         ["fixing_info.csv", "fixing_info_each_pass.csv"],
    # "symmetry", "symmetry_feasible" and "point_check" are resumable (they skip
    # rows already recorded), so their CSVs are not wiped; delete
    # results/<group>/<csv> by hand to start one of them fresh.
    "upper_bound_s":  ["upper_bound_s_table.csv"],
    "interesting_s":  ["interesting_s_vals.csv"],
}


def main():
    ap = argparse.ArgumentParser(description="Regenerate one paper table.")
    ap.add_argument("--table", required=True, choices=sorted(TABLES))
    ap.add_argument("--group", required=True, choices=["black", "hispanic", "none"])
    ap.add_argument("--dataset", required=True, help="a key in data/instances.json (e.g. paper, hispanic_paper, county)")
    args = ap.parse_args()

    with open(os.path.join(DATA, "instances.json")) as f:
        data = json.load(f)
    if args.dataset not in data:
        print("Unknown dataset '%s'. Choices: %s" % (args.dataset, ", ".join(sorted(data))))
        sys.exit(1)
    reqs = data[args.dataset]

    # import here so --help works without gurobipy installed
    from comp_experiment import problem_instance

    method = TABLES[args.table]
    os.makedirs(os.path.join(RESULTS, args.group), exist_ok=True)
    # start clean: remove this table's CSV(s) so the run does not append to / dup
    # a previous run's rows
    for fn in TABLE_CSV.get(args.table, []):
        p = os.path.join(RESULTS, args.group, fn)
        if os.path.exists(p):
            os.remove(p)
            print("  (cleared stale %s)" % p)
    print("=== Table '%s' | method %s() | group=%s | dataset=%s | %d instance(s) ==="
          % (args.table, method, args.group, args.dataset, len(reqs)))

    t_all = time.time()
    last_inst = None
    for req in reqs:
        st, lvl = req["state"], req["parcel_level"]
        print("\n--- %s %s ---" % (st, lvl))
        sys.stdout.flush()
        try:
            inst = problem_instance(st, lvl, req.get("s"), args.group)
            if getattr(inst, "error_message", ""):
                print("  skipped:", inst.error_message)
                continue
            getattr(inst, method)()
            last_inst = inst
        except Exception as e:
            print("  ERROR on %s %s: %s" % (st, lvl, e))
            traceback.print_exc()
            # also persist the traceback so a failure during an unattended,
            # console-less overnight run is not lost (this is how we diagnose
            # instances that silently produce no row).
            try:
                logp = os.path.join(RESULTS, args.group, "%s_errors.log" % args.table)
                with open(logp, "a") as lf:
                    lf.write("\n=== ERROR on %s %s at %s ===\n"
                             % (st, lvl, time.strftime("%Y-%m-%d %H:%M:%S")))
                    traceback.print_exc(file=lf)
            except Exception:
                pass

    # the fixing table is written per pass; aggregate it once at the end
    if args.table == "fixing" and last_inst is not None:
        try:
            last_inst.create_fixing_csv_file()
        except Exception as e:
            print("  (fixing aggregation failed: %s)" % e)

    print("\nDone in %.1fs. Output: %s" % (time.time() - t_all, os.path.join(RESULTS, args.group)))


if __name__ == "__main__":
    main()
