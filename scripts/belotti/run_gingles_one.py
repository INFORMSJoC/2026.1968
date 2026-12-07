"""
run_gingles_one.py -- run the Carve-Complete-Cleanup (CCC) majority-minority
heuristic of Belotti, Buchanan, and Ezazipour
(https://github.com/AustinLBuchanan/Polsby_Popper_optimization) on one of our
instances and write the plan as GEOID20,district. Place it in the src/ folder of
that repository (see README.md here). gingles_safe() is adapted from gingles.py
of that repository and, like it, is distributed under the GNU GPL v3 (LICENSE).

It follows their gingles_experiments.ipynb (read_graph_from_json, set k, L, U,
then carve, complete, and clean up) with three changes: the number of districts
is the number of congressional districts, the population deviation is an
argument (0.01, as in our experiments), and when at most one district remains
after carving it is assigned directly (their recursive bipartition does not
handle that case, which arises for congressional k).

    python run_gingles_one.py <state> <level> <Minority> [deviation]
    e.g.  python run_gingles_one.py MS county Black 0.01
          python run_gingles_one.py NM tract Hispanic 0.01
"""
import sys
import os
import csv
import math
import pathlib
from datetime import date

# Gurobi 13 dropped gp.getsol (used, result-discarded, in hess.py); shim it in
# case any phase touches that path. Harmless no-op.
import gurobipy as _gp
if not hasattr(_gp, "getsol"):
    _gp.getsol = lambda *a, **k: None

from read import read_graph_from_json
from number_of_districts import number_of_districts
from carve import carving_heuristic
from complete import recursive_bipartition_heuristic
from cleanup import mip_local_search
from metrics import report_metrics

DATAPATH = pathlib.Path("C:/districting-data-2020-reprojection/")


def gingles_safe(G, minority, h):
    """Mirror of gingles.gingles() (same Carve, Complete, Cleanup with the same
    parameters), but with a guard for the small-k base case their
    recursive_bipartition_heuristic does not handle: when <= 1 district remains
    to complete, it tries to bipartition a single district into sizes [0,1] and
    then divides by zero. Their pipeline targets state-legislative maps (42-70
    districts); congressional k (3-8) routinely hits this. When 0 or 1 districts
    remain we assign directly instead of bipartitioning; everything else is their
    code, unchanged."""
    gingles_districts = carving_heuristic(
        G, minority, mvap_lower=0.5, mvap_upper=1.0,
        mvap_excess_penalty=0.001, polsby_popper_cutoff=0.125)
    print("Finished carving off %d Gingles districts." % len(gingles_districts))

    remaining = G._k - len(gingles_districts)
    if remaining <= 0:
        complete_plan = gingles_districts
    elif remaining == 1:
        assigned = set(i for D in gingles_districts for i in D)
        leftover = [i for i in G.nodes if i not in assigned]
        print("Only one district remains after carving; assigning the leftover "
              "cluster directly (their recursive bipartition cannot handle this "
              "base case).")
        complete_plan = gingles_districts + [leftover]
    else:
        complete_plan = recursive_bipartition_heuristic(
            G, gingles_districts=gingles_districts)

    print("\nFor completed plan:")
    report_metrics(G, complete_plan, minority)

    cleaned_plan = complete_plan.copy()
    for hops in range(1, h + 1):
        cleaned_plan = mip_local_search(G, cleaned_plan, minority=minority,
                                        h=hops, preserve_splits=True)
        print("\nFor cleaned plan (%d hops):" % hops)
        report_metrics(G, cleaned_plan, minority)
    return cleaned_plan


def main():
    if len(sys.argv) < 4:
        print("usage: python run_gingles_one.py <state> <level> <Minority> [deviation]")
        return
    state, level, minority = sys.argv[1], sys.argv[2], sys.argv[3]
    deviation = float(sys.argv[4]) if len(sys.argv) > 4 else 0.01

    G = read_graph_from_json(DATAPATH / ("%s_%s.json" % (state, level)))
    G._state = state
    G._level = level
    G._k = number_of_districts[state, "CD"]
    ideal = sum(G.nodes[i]["TOTPOP"] for i in G.nodes) / G._k
    G._L = math.ceil(ideal * (1 - deviation / 2))
    G._U = math.floor(ideal * (1 + deviation / 2))
    print("CCC for %s %s (%s): k=%d L=%d U=%d deviation=%.3f"
          % (state, level, minority, G._k, G._L, G._U, deviation))

    # h = number of cleanup hop radii (their notebook: 2 for finer levels)
    h = 2
    districts = gingles_safe(G, minority=minority, h=h)
    # NOTE: the number of MAJORITY-MINORITY districts is reported by the carve
    # phase above ("Finished carving off N Gingles districts" / "N majority-...
    # districts"); the Complete phase fills the remaining districts up to k.
    print("CCC produced %d districts total (k=%d); see the carve/cleanup report "
          "above for the majority-minority count." % (len(districts), G._k))

    # report the maximum within-district graph diameter of the plan
    import networkx as nx
    diam, connected = 0, True
    for D in districts:
        if not D:
            continue
        sub = G.subgraph(D)
        if nx.is_connected(sub):
            diam = max(diam, nx.diameter(sub))
        else:
            connected = False
    if connected:
        print("graph diameter (max within-district): %d" % diam)
    else:
        print("graph diameter: n/a (a district is disconnected)")

    # write GEOID20,district  (same folder county_main uses, so the scorer finds it)
    today = date.today().strftime("%Y_%b_%d")
    outdir = os.path.join("..", "results_" + today)
    os.makedirs(outdir, exist_ok=True)
    out = os.path.join(outdir, "%s_%s_gingles_ccc.csv" % (state, level))
    labeling = {i: j for j in range(len(districts)) for i in districts[j]}
    with open(out, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["GEOID20", "district"])
        for i in G.nodes:
            w.writerow([G.nodes[i]["GEOID20"], labeling[i]])
    print("wrote", out)


if __name__ == "__main__":
    main()
