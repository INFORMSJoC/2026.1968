"""
run_feas_lb_all.py -- run run_feas_lb.py for every instance of Online Supplement
Section 4.3, a few at a time, then print a summary.

    python scripts/run_feas_lb_all.py              # run everything, then summarize
    python scripts/run_feas_lb_all.py --summary    # only print the summary

Finished jobs are skipped (run_feas_lb.py resumes from results/black/feas_lb.csv),
so after an interruption just run it again. FEAS_PAR (default 3) jobs run at
once, each single-threaded with a Gurobi memory guard of FEAS_MEM_GB GB.
Logs go to results/logs/.
"""
import csv
import os
import subprocess
import sys
import time
from collections import OrderedDict

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src"))
from paths import RESULTS  # noqa: E402

OUT = os.path.join(RESULTS, "black", "feas_lb.csv")
LOGDIR = os.path.join(RESULTS, "logs")

# (state, level, r list, start, xz_only)
# start = a valid lower bound on s*(r) for the first r:
#   l_s from Algorithm 2, raised to the any-part variable-fixing bound l_s^fix(1)
#   where fixing is stronger (MI 15, NC 15, OH 16, TX 15). Ordered longest first.
JOBS = [
    ("TN", "tract",  "2",     14, False),
    ("NC", "tract",  "1,2,3", 15, False),
    ("OH", "tract",  "1,2",   16, False),
    ("VA", "tract",  "2",     13, False),
    ("TX", "tract",  "1,2,3", 15, True),    # x and z variables only
    ("LA", "tract",  "3",     14, False),
    ("SC", "tract",  "2",     13, False),
    ("MI", "tract",  "2",     15, False),
    ("GA", "tract",  "7",     14, False),
    ("MS", "county", "1",      6, False),
]


def job_finished(state, level, r_list, xz):
    """True when every requested r already has a terminal row."""
    if not os.path.exists(OUT):
        return False
    variant = "x,z only" if xz else "full"
    terminal = {"feasible", "relaxation feasible", "time limit", "memory limit",
                "error", "no plan up to diam(G)"}
    with open(OUT, newline="") as f:
        rows = [d for d in csv.DictReader(f)
                if d["state"] == state and d["level"] == level
                and d["group"] == "black" and d["variant"] == variant]
    want = {int(x) for x in r_list.split(",")}
    have = {int(d["r"]) for d in rows if d["status"] in terminal}
    return want <= have


def summarize():
    if not os.path.exists(OUT):
        print("no results yet (%s missing)" % OUT)
        return
    with open(OUT, newline="") as f:
        rows = list(csv.DictReader(f))
    by = OrderedDict()
    for d in rows:
        by.setdefault((d["state"], d["level"], d["variant"], int(d["r"])), []).append(d)
    print("\n%-4s %-6s %-9s %2s  %5s  %-26s %s" % (
        "inst", "level", "variant", "r", "start", "outcome", "l_s(r)  [solves; gurobi s]"))
    print("-" * 92)
    for (st, lv, var, r), ds in by.items():
        ds.sort(key=lambda d: int(d["s"]))
        last = ds[-1]
        n_inf = sum(d["status"] == "infeasible" for d in ds)
        gs = sum(float(d["gurobi_seconds"] or 0) for d in ds)
        start = int(ds[0]["start_s"])
        if last["status"] == "infeasible":
            outcome, lb = "running / interrupted", int(last["s"]) + 1
        elif last["status"] == "feasible":
            outcome, lb = "s*(r) = %s certified" % last["s"], int(last["s"])
        elif last["status"] == "relaxation feasible":
            outcome, lb = "relaxation feasible at %s" % last["s"], int(last["s"])
        elif last["status"] == "no plan up to diam(G)":
            outcome, lb = "no plan with r districts", None
        else:
            outcome, lb = "%s at s=%s" % (last["status"], last["s"]), int(last["s"])
        print("%-4s %-6s %-9s %2d  %5d  %-26s %s  [%d infeasible; %.0f s]"
              % (st, lv, var, r, start, outcome,
                 "-" if lb is None else ("%d" % lb), n_inf, gs))


def main():
    if "--summary" in sys.argv:
        summarize()
        return
    par = int(os.environ.get("FEAS_PAR", "3"))
    os.makedirs(LOGDIR, exist_ok=True)
    queue = [j for j in JOBS if not job_finished(j[0], j[1], j[2], j[4])]
    skipped = len(JOBS) - len(queue)
    print("Supplement Section 4.3: %d job(s) to run, %d already finished, "
          "%d at a time" % (len(queue), skipped, par), flush=True)

    running = []
    while queue or running:
        while queue and len(running) < par:
            st, lv, rs, start, xz = queue.pop(0)
            cmd = [sys.executable, os.path.join(HERE, "run_feas_lb.py"), "--state", st, "--level", lv,
                   "--r", rs, "--start", str(start)] + (["--xz-only"] if xz else [])
            log = open(os.path.join(LOGDIR, "feas_%s_%s.log" % (st, lv)), "a")
            log.write("\n\n##### %s  %s\n" % (time.strftime("%Y-%m-%d %H:%M:%S"), " ".join(cmd)))
            log.flush()
            p = subprocess.Popen(cmd, stdout=log, stderr=subprocess.STDOUT)
            running.append((p, log, st, lv))
            print("  %s  started %s %s (r=%s, start=%d%s)"
                  % (time.strftime("%H:%M:%S"), st, lv, rs, start,
                     ", x,z only" if xz else ""), flush=True)
        time.sleep(15)
        still = []
        for p, log, st, lv in running:
            if p.poll() is None:
                still.append((p, log, st, lv))
            else:
                log.close()
                print("  %s  finished %s %s (exit %s)"
                      % (time.strftime("%H:%M:%S"), st, lv, p.returncode), flush=True)
        running = still

    summarize()
    print("\nDone.", flush=True)


if __name__ == "__main__":
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        sys.exit(0)
    main()
