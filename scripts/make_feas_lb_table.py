"""
make_feas_lb_table.py -- turn results/black/feas_lb.csv (written by
run_feas_lb.py) into results/excel/feas_MIP_for_s_lb.xlsx, the file that Online
Supplement Section 4.3 points to.

Sheets
  README      what the columns mean, and the definition used
  Summary     one row per (instance, r): starting bound, final bound, outcome
  Bounds      l_base, l_fix(1), k_m for every majority-Black instance + rerun results
  All solves  every feasibility solve, in order

    python scripts/make_feas_lb_table.py     # writes the workbook, prints the summary
"""
import csv
import os
import sys
from collections import OrderedDict

import openpyxl
from openpyxl.styles import Font

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "src"))
from paths import RESULTS  # noqa: E402

SRC = os.path.join(RESULTS, "black", "feas_lb.csv")
OUT = os.path.join(RESULTS, "excel", "feas_MIP_for_s_lb.xlsx")

FIX_XLSX = os.path.join(RESULTS, "excel", "3_phase_tract_majority_Black.xlsx")
KM_CSV = [os.path.join(RESULTS, "black", "upper_bound_minority_table.csv"),
          os.path.join(RESULTS, "black", "upper_bound_minority_table_FLNYCA_black.csv")]


def load_bounds():
    """l_s (Algorithm 2), l_s^fix(1) (variable fixing) and k_m for every
    majority-Black instance, from the files behind Table 6 and Supplement 4.1."""
    info = OrderedDict()
    info["MS county"] = dict(k=4, n=82, l_base=6, l_fix=6, k_m=None)
    wb = openpyxl.load_workbook(FIX_XLSX, data_only=True)
    for name in wb.sheetnames[1:]:
        rows = list(wb[name].iter_rows(values_only=True))
        st, k, n = rows[1][0], rows[1][1], rows[1][2]
        info["%s tract" % st] = dict(k=k, n=n, l_base=rows[1][8], l_fix=rows[1][9], k_m=None)
    for path in KM_CSV:
        with open(path, newline="") as f:
            for r in csv.reader(f):
                key = "%s %s" % (r[0].strip(), r[1].strip())
                if key in info:
                    info[key]["k_m"] = int(r[5])
    return info


BOUNDS = load_bounds()
L_BASE = {key: d["l_base"] for key, d in BOUNDS.items()}
L_FIX = {key: d["l_fix"] for key, d in BOUNDS.items()}


def summarize(rows):
    by = OrderedDict()
    for d in rows:
        by.setdefault((d["state"], d["level"], d["variant"], int(d["r"])), []).append(d)
    out = []
    for (st, lv, var, r), ds in by.items():
        ds.sort(key=lambda d: int(d["s"]))
        last = ds[-1]
        start = int(ds[0]["start_s"])
        n_inf = sum(d["status"] == "infeasible" for d in ds)
        gsec = sum(float(d["gurobi_seconds"] or 0) for d in ds)
        st_ = last["status"]
        if st_ == "infeasible":
            final, outcome = int(last["s"]) + 1, "running or interrupted"
        elif st_ == "feasible":
            final, outcome = int(last["s"]), "s*(r) certified"
        elif st_ == "relaxation feasible":
            final, outcome = int(last["s"]), "relaxation feasible (bound, not s*)"
        elif st_ == "no plan up to diam(G)":
            final, outcome = None, "no plan with r districts"
        else:
            final, outcome = int(last["s"]), st_
        key = "%s %s" % (st, lv)
        out.append(dict(state=st, level=lv, variant=var, r=r,
                        l_base=L_BASE.get(key), l_fix=L_FIX.get(key), start=start,
                        l_feas=final, raised=(final is not None and final > start),
                        outcome=outcome, infeasible_solves=n_inf,
                        gurobi_seconds=round(gsec, 2)))
    return out


def main(out=OUT):
    with open(SRC, newline="") as f:
        rows = list(csv.DictReader(f))
    summ = summarize(rows)

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "README"
    for line in [
        "Lower bounds on s from feasibility MIPs (Online Supplement, Section 4.3), majority-Black",
        "Black voting-age population is any-part (Black alone or in combination), as in the paper.",
        "",
        "For each target r the run starts at a valid lower bound on s*(r) (column 'start') and solves the",
        "feasibility variant of formulation (2), which asks for at least r majority-minority districts,",
        "raising s while the model is infeasible; each solve has a one-hour limit and one thread.",
        "Because s*(r) is nondecreasing in r, the run for r starts from the bound proved for r - 1.",
        "  l_base   unconditional bound l_s (Algorithm 2 of the main paper)",
        "  l_fix    variable-fixing bound l_s^fix(1) (Online Supplement, Section 4.1)",
        "  l_feas   bound after this procedure; equals s*(r) when the outcome is 's*(r) certified'",
        "TX uses only the x and z variables: a relaxation, so infeasibility still proves the bound but a",
        "feasible answer does not certify s*(r).",
        "",
        "Sheets: Summary (one row per instance and target r), Bounds (l_base, l_fix(1) and k_m for every",
        "majority-Black instance, with the feasibility results where available), All solves (every solve).",
        "Majority-Latino bounds: see 3_phase_tract_majority_Latino.xlsx and Table 6 of the paper.",
    ]:
        ws.append([line])
    ws["A1"].font = Font(bold=True)

    ws = wb.create_sheet("Summary")
    cols = ["state", "level", "variant", "r", "l_base", "l_fix", "start", "l_feas",
            "outcome", "infeasible_solves", "gurobi_seconds"]
    ws.append(cols)
    for c in ws[1]:
        c.font = Font(bold=True)
    for d in summ:
        ws.append([d[c] if d[c] is not None else "-" for c in cols])

    ws = wb.create_sheet("Bounds")
    ws.append(["state", "level", "k", "n", "k_m", "l_base", "l_fix(1)",
               "l_feas by target r ('-' = not run)"])
    for c in ws[1]:
        c.font = Font(bold=True)
    for key, d in BOUNDS.items():
        st, lv = key.split()
        feas = ", ".join("r=%d: %s%s" % (x["r"], x["l_feas"] if x["l_feas"] is not None else "none",
                                         "" if x["outcome"] == "s*(r) certified" else
                                         (" (lower bound)" if x["l_feas"] is not None else ""))
                         for x in summ if x["state"] == st and x["level"] == lv) or "-"
        ws.append([st, lv, d["k"], d["n"], d["k_m"], d["l_base"], d["l_fix"], feas])

    ws = wb.create_sheet("All solves")
    fields = list(rows[0].keys()) if rows else []
    ws.append(fields)
    for c in ws[1]:
        c.font = Font(bold=True)
    for d in rows:
        ws.append([d[k] for k in fields])
    wb.save(out)

    print("wrote %s\n" % out)
    print("%-4s %-6s %-9s %2s %6s %5s %5s %6s  %s" % (
        "inst", "level", "variant", "r", "l_base", "l_fix", "start", "l_feas", "outcome"))
    for d in summ:
        print("%-4s %-6s %-9s %2d %6s %5s %5d %6s  %s%s" % (
            d["state"], d["level"], d["variant"], d["r"], d["l_base"], d["l_fix"],
            d["start"], d["l_feas"] if d["l_feas"] is not None else "-", d["outcome"],
            "   <- raised" if d["raised"] else ""))
    print("\nLaTeX list for Supplement 4.3:\n" + latex_snippet(summ))


def latex_snippet(summ):
    """The 'raises the bound' list of Online Supplement Section 4.3, e.g.
    'NC from 15 to 17, 18, and 25 ($r=1,2,3$)'. Only targets whose bound was
    raised are listed; consecutive targets with the same final bound are
    merged as in the original text ('$r\\in\\{2,3\\}$')."""
    order, by = [], OrderedDict()
    for d in summ:
        if d["level"] != "tract":
            continue
        key = d["state"]
        if key not in by:
            order.append(key)
            by[key] = dict(start=d["start"], items=[])
        if d["l_feas"] is not None and d["l_feas"] > by[key]["start"]:
            by[key]["items"].append((d["r"], d["l_feas"]))
    parts = []
    for st in order:
        items = by[st]["items"]
        if not items:
            continue
        groups = []                      # merge equal bounds: [(bound, [r...])]
        for r, b in items:
            if groups and groups[-1][0] == b:
                groups[-1][1].append(r)
            else:
                groups.append((b, [r]))
        vals = [str(b) for b, _ in groups]
        if len(vals) == 1:
            vtxt = vals[0]
        elif len(vals) == 2:
            vtxt = "%s and %s" % tuple(vals)
        else:
            vtxt = ", ".join(vals[:-1]) + ", and " + vals[-1]

        def rtxt(rs):
            return "r=%d" % rs[0] if len(rs) == 1 else "r\\in\\{%s\\}" % ",".join(map(str, rs))
        if all(len(rs) == 1 for _, rs in groups) and len(groups) > 1:
            rpart = "$r=%s$" % ",".join(str(rs[0]) for _, rs in groups)
        else:
            rpart = " and ".join("$%s$" % rtxt(rs) for _, rs in groups)
        first_start = by[st]["start"]
        parts.append("%s from %d to %s (%s)" % (st, first_start, vtxt, rpart))
    if len(parts) > 1:
        return ", ".join(parts[:-1]) + ", and " + parts[-1]
    return parts[0] if parts else "(none)"


if __name__ == "__main__":
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        sys.exit(0)
    import sys
    main(sys.argv[1] if len(sys.argv) > 1 else OUT)
