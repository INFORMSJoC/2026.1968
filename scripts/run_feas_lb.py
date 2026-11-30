"""
run_feas_lb.py -- representation-conditioned lower bounds l_s(r) on the
diameter by feasibility MIPs (Online Supplement, Section 4.3).

For one instance and one or more representation targets r (ascending), start at
a valid lower bound on s*(r) and solve the feasibility variant of formulation (2)
that asks for AT LEAST r majority-minority districts, raising s while the model
is infeasible:

    infeasible at s   ->  s*(r) > s, so l_s(r) = s + 1; try s + 1
    feasible   at s   ->  s*(r) = s exactly (every smaller s is already excluded)
    time / memory limit at s  ->  l_s(r) = s; stop this r

Bounds carry across r because s*(r) is nondecreasing in r: a plan with r + 1
majority-minority districts also has r of them. So r + 1 starts where r ended.

--start must itself be a valid lower bound on s*(r) for the first r requested.
Anything up to the variable-fixing bound l_s^fix(1) qualifies, since
s*(r) >= s*(1) >= l_s^fix(1) for every r >= 1.

--xz-only drops the non-majority-minority districts (used on the largest
tracts). That is a relaxation: infeasibility still proves the bound, but a
feasible answer does NOT certify s*(r); it only means this relaxation cannot
push the bound further, and is recorded as 'relaxation feasible'.

Every solve is appended to the CSV as soon as it finishes, so an interrupted run
resumes where it stopped: rerun the same command.

Usage:
    python scripts/run_feas_lb.py --state NC --level tract --r 1,2,3 --start 15
    python scripts/run_feas_lb.py --state TX --level tract --r 1,2,3 --start 15 --xz-only

Writes results/<group>/feas_lb.csv.
"""
import argparse
import csv
import datetime
import os
import sys
import time
import traceback

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from paths import RESULTS  # noqa: E402

FIELDS = ["state", "level", "group", "variant", "r", "s", "status",
          "gurobi_seconds", "wall_seconds", "start_s", "note", "timestamp"]

# Gurobi status codes we act on
OPTIMAL, INFEASIBLE, INF_OR_UNBD, TIME_LIMIT, MEM_LIMIT = 2, 3, 4, 9, 17


def read_rows(path, state, level, group, variant):
    if not os.path.exists(path):
        return []
    with open(path, newline="") as f:
        return [row for row in csv.DictReader(f)
                if row["state"] == state and row["level"] == level
                and row["group"] == group and row["variant"] == variant]


def append_row(path, row):
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)
        f.flush()
        os.fsync(f.fileno())


TERMINAL = {"feasible", "relaxation feasible", "time limit", "memory limit",
            "error", "no plan up to diam(G)"}


def verify_plan(inst, s, r, xz_only):
    """Independent check of the plan Gurobi returned, without the model:
    every district has population in [L, U], is connected, and has induced
    diameter <= s; the r majority-minority districts have minority VAP share
    >= f; the districts are disjoint (and, for the full model, cover V).
    Returns '' if the plan is valid, otherwise the first problem found."""
    from collections import deque
    G = inst.G
    dists = [list(d) for d in (inst.minority_districts if xz_only else inst.districts)]
    mm = [list(d) for d in inst.minority_districts]
    if len(mm) < r:
        return "only %d majority-minority districts returned" % len(mm)
    seen = set()
    for d in dists:
        if seen & set(d):
            return "districts overlap"
        seen |= set(d)
    if not xz_only and len(seen) != G.number_of_nodes():
        return "plan does not cover every parcel"
    for d in dists:
        if not d:
            return "empty district"
        p = sum(inst.population[v] for v in d)
        if not (inst.L <= p <= inst.U):
            return "district population %d outside [%d, %d]" % (p, inst.L, inst.U)
        S = set(d)
        for a in d:                                   # induced BFS from every vertex
            dist = {a: 0}
            q = deque([a])
            while q:
                u = q.popleft()
                for w in G.neighbors(u):
                    if w in S and w not in dist:
                        dist[w] = dist[u] + 1
                        q.append(w)
            if len(dist) < len(S):
                return "district not connected"
            if max(dist.values()) > s:
                return "district diameter %d > s=%d" % (max(dist.values()), s)
    for d in mm:
        vap = sum(inst.voting_age_population[v] for v in d)
        mvap = sum(inst.minority_population[v] for v in d)
        if mvap < inst.f * vap:
            return "minority share %.4f < f" % (mvap / vap)
    return ""


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--state", required=True)
    ap.add_argument("--level", default="tract", choices=["tract", "county"])
    ap.add_argument("--group", default="black", choices=["black", "hispanic"])
    ap.add_argument("--r", required=True, help="comma list, e.g. 1,2,3")
    ap.add_argument("--start", required=True, type=int,
                    help="valid lower bound on s*(r) for the first r")
    ap.add_argument("--xz-only", action="store_true")
    ap.add_argument("--time-limit", type=float, default=3600.0,
                    help="seconds per solve (the paper's one-hour limit)")
    ap.add_argument("--mem-gb", type=float,
                    default=float(os.environ.get("FEAS_MEM_GB", "12")),
                    help="Gurobi SoftMemLimit per process, GB")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()

    variant = "x,z only" if args.xz_only else "full"
    out = args.out or os.path.join(RESULTS, args.group, "feas_lb.csv")
    os.makedirs(os.path.dirname(out), exist_ok=True)
    r_list = sorted(int(x) for x in args.r.split(","))

    import gurobipy as gp
    import networkx as nx
    # One thread per solve, as everywhere else in the paper. The memory guard
    # makes a too-large model stop cleanly with MEM_LIMIT instead of taking the
    # whole machine down when several instances run side by side.
    gp.setParam("Threads", 1)
    try:
        gp.setParam("SoftMemLimit", args.mem_gb)
    except gp.GurobiError:
        print("  (this Gurobi has no SoftMemLimit; running without a memory guard)")

    from comp_experiment import problem_instance
    inst = problem_instance(args.state, args.level, None, args.group)
    if getattr(inst, "error_message", ""):
        sys.exit("instance error: %s" % inst.error_message)

    ell_s = int(inst.lower_bound_s)
    if args.start < ell_s:
        print("  note: --start %d is below l_s = %d; using l_s" % (args.start, ell_s))
    start = max(args.start, ell_s)
    diam = nx.diameter(inst.G)
    inst.model_time_limit = args.time_limit
    k_m = int(inst.k_minority)
    print("=== %s %s (%s) | n=%d k=%d l_s=%d diam=%d k_m=%d | r=%s | start=%d | %s ==="
          % (args.state, args.level, args.group, inst.G.number_of_nodes(), inst.k,
             ell_s, diam, k_m, r_list, start, variant), flush=True)
    bad = [r for r in r_list if r > k_m or r < 1]
    if bad:
        sys.exit("r %s outside 1..k_m=%d" % (bad, k_m))

    done = read_rows(out, args.state, args.level, args.group, variant)
    s_carry = start

    for r in r_list:
        mine = [d for d in done if int(d["r"]) == r]
        term = [d for d in mine if d["status"] in TERMINAL]
        if term:
            s_carry = max(s_carry, int(term[-1]["s"]))
            print("  r=%d already finished (%s at s=%s); carrying s=%d"
                  % (r, term[-1]["status"], term[-1]["s"], s_carry), flush=True)
            continue
        s = s_carry
        infeas = [int(d["s"]) for d in mine if d["status"] == "infeasible"]
        if infeas:
            s = max(s, max(infeas) + 1)
            print("  r=%d resuming at s=%d" % (r, s), flush=True)
        start_r = int(mine[0]["start_s"]) if mine else s

        while True:
            row = dict(state=args.state, level=args.level, group=args.group,
                       variant=variant, r=r, s=s, start_s=start_r, note="",
                       gurobi_seconds="", wall_seconds="")
            if s > diam:
                # every s up to diam(G) is infeasible, and beyond diam(G) the
                # diameter bound no longer binds: no plan has r such districts
                row.update(status="no plan up to diam(G)",
                           timestamp=datetime.datetime.now().isoformat(timespec="seconds"))
                append_row(out, row)
                print("  r=%d: infeasible for every s <= diam(G)=%d" % (r, diam), flush=True)
                break

            inst.s = s
            inst.k_minority = r
            inst.minority_district_range = range(r)
            inst.majority_district_range = range(r, inst.k)
            inst.gurobi_error = None
            inst.model_runtime = ""          # never report a previous solve's time
            t0 = time.time()
            print("  r=%d s=%d ..." % (r, s), flush=True)
            try:
                inst.prescribed_labeling_model(
                    symmetry_breaking_constraint=not args.xz_only,
                    include_majority_variables=not args.xz_only)
                code = inst.m.status if inst.m is not None else None
            except Exception as e:                      # keep the sweep alive
                traceback.print_exc()
                code, inst.gurobi_error = None, str(e)
            wall = time.time() - t0
            gsec = getattr(inst, "model_runtime", "") or ""

            if getattr(inst, "gurobi_error", None):
                status, note = "error", inst.gurobi_error[:120]
                if "memory" in note.lower():
                    status = "memory limit"
            elif code == OPTIMAL:
                status = "relaxation feasible" if args.xz_only else "feasible"
                problem = verify_plan(inst, s, r, args.xz_only)
                note = "plan verified" if not problem else "PLAN FAILED CHECK: " + problem
                if problem:
                    status = "error"                  # never certify an invalid plan
            elif code in (INFEASIBLE, INF_OR_UNBD):
                # the objective is a constant, so the model cannot be unbounded:
                # INF_OR_UNBD here means infeasible
                status = "infeasible"
                note = "" if code == INFEASIBLE else "INF_OR_UNBD (constant objective)"
            elif code == TIME_LIMIT:
                status, note = "time limit", ""
            elif code == MEM_LIMIT:
                status, note = "memory limit", ""
            else:
                status, note = "error", "gurobi status %s" % code

            row.update(status=status, note=note,
                       gurobi_seconds=("%.2f" % gsec) if gsec != "" else "",
                       wall_seconds="%.2f" % wall,
                       timestamp=datetime.datetime.now().isoformat(timespec="seconds"))
            append_row(out, row)
            print("  r=%d s=%d -> %s (%s s gurobi, %.0f s wall)"
                  % (r, s, status, row["gurobi_seconds"] or "?", wall), flush=True)

            if status == "infeasible":
                s += 1
                continue
            s_carry = s
            break

    print("=== done %s %s ===" % (args.state, args.level), flush=True)


if __name__ == "__main__":
    main()
