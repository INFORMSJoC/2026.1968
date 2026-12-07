"""
benchmark_to_excel.py -- write the Table 5 benchmark results to an Excel workbook
with two sheets:

  1. "Benchmark"               one row per (instance, method): number of
                               majority-minority districts, time, gap, and the
                               average Polsby-Popper, Reock, and convex-hull scores
                               and maximum district diameter of the plan.
  2. "All feasible solutions"  one row per feasible solution found within the
                               one-hour limit, with its scores and map file.

    from benchmark_to_excel import build_workbook
    build_workbook(summary_rows, solution_rows, path)
"""
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

FONT = "Arial"
NAVY = "1F3864"; BLUE = "2E5496"; WHITE = "FFFFFF"
SHADE_A = "FFFFFF"; SHADE_B = "EDF2FB"   # alternating per-instance group shades
METHOD_FILL = {"diameter (ours, full)": "E2EFDA",
               "Belotti et al. (published, PP-optimal)": "FCE4D6"}
_thin = Side(style="thin", color="BFBFBF")
BORDER = Border(left=_thin, right=_thin, top=_thin, bottom=_thin)

COLS = [
    ("state", "State", "@"), ("level", "Level", "@"),
    ("n", "n", "#,##0"), ("k", "k", "0"),
    ("method", "Method", "@"),
    ("compact", "compactness\n(s* or PP≥τ)", "@"),
    ("mm", "# MM", "0"), ("time", "time (s)", "#,##0.0"),
    ("gap", "gap", "0.0%"), ("pp", "avg PP", "0.000"),
    ("reock", "avg Reock", "0.000"), ("chull", "avg CH", "0.000"),
    ("diam", "max diam", "0"),
]
SOL_COLS = [("state", "State", "@"), ("level", "Level", "@"), ("method", "Method", "@"),
            ("sol_index", "Sol #", "0"), ("mm", "# MM", "0"),
            ("time_found", "time found (s)", "#,##0.0"), ("gap", "gap at end", "0.0%"),
            ("pp", "avg PP", "0.000"), ("reock", "avg Reock", "0.000"),
            ("chull", "avg CH", "0.000"), ("diam", "max diam", "0"),
            ("map_file", "map file", "@")]


def _summary_sheet(ws, rows):
    ws.title = "Benchmark"
    ncol = len(COLS)
    title = ("Benchmark: our diameter model vs. the Polsby-Popper model and the "
             "Carve-Complete-Cleanup heuristic of Belotti, Buchanan & Ezazipour, and GerryChain")
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=ncol)
    c = ws.cell(1, 1, title); c.font = Font(name=FONT, bold=True, size=12, color=WHITE)
    c.fill = PatternFill("solid", fgColor=NAVY)
    c.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    ws.row_dimensions[1].height = 30
    note = ("Ours: the full optimized model (reduced formulation + parcel fixing + "
            "independent-set symmetry-breaking + clique distance cuts), maximizing #MM "
            "subject to diameter ≤ s, starting at s = ℓ_s and increasing until feasible "
            "(s*), TimeLimit = 3600 s. Other methods: plans produced with the public code "
            "of Belotti et al. and with GerryChain, scored with the same code as ours.")
    ws.merge_cells(start_row=2, start_column=1, end_row=2, end_column=ncol)
    c = ws.cell(2, 1, note); c.font = Font(name=FONT, italic=True, size=9, color="404040")
    c.alignment = Alignment(horizontal="left", vertical="center", wrap_text=True)
    ws.row_dimensions[2].height = 44
    for j, (key, header, fmt) in enumerate(COLS, start=1):
        cell = ws.cell(3, j, header); cell.font = Font(name=FONT, bold=True, size=10, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=BLUE)
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = BORDER
    ws.row_dimensions[3].height = 30
    # group rows by instance (state, level) for alternating shade
    group_idx, prev = -1, None
    for i, row in enumerate(rows):
        key = (row.get("state"), row.get("level"))
        if key != prev:
            group_idx += 1; prev = key
        shade = SHADE_A if group_idx % 2 == 0 else SHADE_B
        r = 4 + i
        for j, (k_, header, fmt) in enumerate(COLS, start=1):
            cell = ws.cell(r, j, row.get(k_)); cell.font = Font(name=FONT, size=10)
            cell.number_format = fmt
            cell.alignment = Alignment(horizontal="left" if j <= 2 or j == 5 else "center",
                                       vertical="center")
            cell.border = BORDER
            if k_ == "method" and row.get("method") in METHOD_FILL:
                cell.fill = PatternFill("solid", fgColor=METHOD_FILL[row["method"]])
            else:
                cell.fill = PatternFill("solid", fgColor=shade)
    ws.freeze_panes = "A4"
    for j, w in enumerate([7, 8, 7, 5, 34, 13, 7, 9, 7, 8, 8, 8, 9], start=1):
        ws.column_dimensions[get_column_letter(j)].width = w


def _solutions_sheet(ws, solutions):
    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(SOL_COLS))
    c = ws.cell(1, 1, "All feasible solutions found within the 1-hour time limit, with its map")
    c.font = Font(name=FONT, bold=True, size=12, color=WHITE); c.fill = PatternFill("solid", fgColor=NAVY)
    c.alignment = Alignment(horizontal="center", vertical="center"); ws.row_dimensions[1].height = 24
    for j, (k_, h, f) in enumerate(SOL_COLS, start=1):
        cell = ws.cell(2, j, h); cell.font = Font(name=FONT, bold=True, size=10, color=WHITE)
        cell.fill = PatternFill("solid", fgColor=BLUE)
        cell.alignment = Alignment(horizontal="center", vertical="center"); cell.border = BORDER
    for i, s in enumerate(solutions):
        r = 3 + i
        for j, (k_, h, f) in enumerate(SOL_COLS, start=1):
            cell = ws.cell(r, j, s.get(k_)); cell.font = Font(name=FONT, size=10); cell.number_format = f
            cell.alignment = Alignment(horizontal="center" if j > 3 else "left", vertical="center"); cell.border = BORDER
            if i % 2 == 1:
                cell.fill = PatternFill("solid", fgColor="F2F2F2")
    ws.freeze_panes = "A3"
    for j, w in enumerate([7, 8, 34, 6, 7, 13, 11, 8, 8, 8, 9, 34], start=1):
        ws.column_dimensions[get_column_letter(j)].width = w


def build_workbook(summary_rows, solution_rows, path):
    wb = Workbook()
    _summary_sheet(wb.active, summary_rows)
    _solutions_sheet(wb.create_sheet("All feasible solutions"), solution_rows)
    wb.save(path)
    return path
