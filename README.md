[![INFORMS Journal on Computing Logo](https://INFORMSJoC.github.io/logos/INFORMS_Journal_on_Computing_Header.jpg)](https://pubsonline.informs.org/journal/ijoc)

# On Diameter-Bounded Compact Political Districts with Application to Majority-Minority Redistricting

This archive is distributed in association with the [INFORMS Journal on
Computing](https://pubsonline.informs.org/journal/ijoc) under the [MIT License](LICENSE).

The software and data in this repository are a snapshot of the software and data
that were used in the research reported on in the paper
[On Diameter-Bounded Compact Political Districts with Application to Majority-Minority Redistricting](https://doi.org/10.1287/ijoc.2026.1968)
by S. Kroger, H. Validi, I. V. Hicks, and T. Perini.

## Cite

To cite the contents of this repository, please cite both the paper and this repo, using their respective DOIs.

https://doi.org/10.1287/ijoc.2026.1968

https://doi.org/10.1287/ijoc.2026.1968.cd

Below is the BibTex for citing this snapshot of the repository.

```
@misc{Kroger2026,
  author =        {Samuel Kroger and Hamidreza Validi and Illya V. Hicks and Tyler Perini},
  publisher =     {INFORMS Journal on Computing},
  title =         {{On Diameter-Bounded Compact Political Districts with Application to Majority-Minority Redistricting}},
  year =          {2026},
  doi =           {10.1287/ijoc.2026.1968.cd},
  url =           {https://github.com/INFORMSJoC/2026.1968},
  note =          {Available for download at https://github.com/INFORMSJoC/2026.1968},
}
```

## Description

This repository contains the code and data for a mixed-integer programming (MIP)
model of political districting that enforces compactness by bounding the
diameter of every district in the contiguity graph, and for its application to
maximizing the number of majority-minority (majority-Black or majority-Latino)
congressional districts. It includes the cut-based MIP formulation with
length-$s$ separator cuts, the upper bound on the number of majority-minority
districts, the lower bound on the diameter, the variable-fixing procedure, the
symmetry-breaking constraints, and the experiments of the paper and its Online
Supplement.

## Repository layout

| Folder | Contents |
|---|---|
| [src](src) | The model and algorithms: `comp_experiment.py` (class `problem_instance`), `aux_functions.py`, `fast_graph.py` (graph routines used in the separation and fixing), `gc_seed.py` (GerryChain seeding), `benchmark_run_helpers.py` and `benchmark_to_excel.py` (Table 5), and `paths.py` |
| [scripts](scripts) | One script per experiment (see [Replicating](#replicating)); `scripts/belotti/` runs the code of Belotti et al. for Table 5 (GNU GPL v3, see its README) |
| [data](data) | County and tract graphs, shapefiles, and enacted plans of all states (see [data/README.md](data/README.md)) |
| [results](results) | The results reported in the paper and the Online Supplement |

## Requirements

Python 3.10 or later with the packages in [requirements.txt](requirements.txt):

```
pip install -r requirements.txt
```

The MIPs are solved with [Gurobi](https://www.gurobi.com) (a license is needed;
academic licenses are free), the Phase 2 checks of the variable-fixing procedure
with the CP-SAT solver of [OR-Tools](https://developers.google.com/optimization),
and the heuristic plans are computed with
[GerryChain](https://github.com/mggg/GerryChain). We used Gurobi 12.0.1 on a MacBook Pro with
an M3 Max (Gurobi 13.0.1 on an Intel Core i9-13900 for Section 4.3 of the Online
Supplement and the Mississippi county-level timings of Section 7) and OR-Tools
9.11, with one thread and a one-hour limit per MIP.
The scripts can be run from any directory; the commands below assume the
repository root.

## Results

| Paper | Files in [results](results) |
|---|---|
| Table 3 | `black/instance_info.csv`, `hispanic/instance_info.csv`, and `*_FLNYCA_*.csv` (CA, FL, NY) |
| Table 4 | `none/interesting_s_vals.csv`, written in seconds by the Table 4 command in [Replicating](#replicating) |
| Table 5 | `benchmark/benchmark_combined.xlsx` (our rows: `benchmark/benchmark_results.xlsx`; plans: `benchmark/plans/`, `benchmark/belotti_*/`, `benchmark/gerrychain_*/`) |
| Figure 1 | `tradeoff/tradeoff_frontier.csv`, `figures/tradeoff_frontier.pdf` |
| Table 6 | `<group>/lower_bound_s_table.csv` ($\ell_s$), `<group>/upper_bound_minority_table.csv` ($k_m$, fixing), incumbents from `gerrychain/` and `<group>/gerrychain/*.pckl` (plans named `<ST>_<level>_(s,mm).pckl`), `<group>/point_check.csv`, and Table 5 |
| Section 7 | `black/symmetry_table.csv`, `black/ms_county_timing.csv` |
| Supplement, Section 3 (Table 4) | `bigM/bigM_comparison.csv` |
| Supplement, Section 4.1 (Table 5, Figure 2) | `<group>/fixing_info*.csv`, `excel/3_phase_tract_majority_Black.xlsx`, `excel/3_phase_tract_majority_Latino.xlsx` |
| Supplement, Section 4.2 (Table 6, Figure 3) | `<group>/symmetry_table.csv`, `<group>/symmetry_table_feasible.csv`, `black/ms_county_timing.csv` |
| Supplement, Section 4.3 | `black/feas_lb.csv`, `excel/feas_MIP_for_s_lb.xlsx` |
| Supplement, Figures 1 to 3 | `figures/` |

Here `<group>` is `black` (majority-Black) or `hispanic` (majority-Latino).
`gerrychain/gerrychain.csv` lists the Pareto frontier (diameter, number of
majority-minority districts) of each GerryChain run.

## Replicating

Each command writes the file(s) listed in [Results](#results); `--dataset` is a
key of [data/instances.json](data/instances.json). `run_table.py` clears the CSV
it writes before it runs, and `run_flny_table.py` writes the CA, FL, and NY rows
to separate `*_FLNYCA_<group>.csv` files.

**Table 3** (instances and enacted plans)
```
python scripts/run_table.py --table instance_info --group black --dataset paper
python scripts/run_table.py --table instance_info --group hispanic --dataset hispanic_paper
python scripts/run_flny_table.py --table instance_info --group black
python scripts/run_flny_table.py --table instance_info --group hispanic
```

**Table 4** (county-level plans of smallest diameter; written to `results/none/interesting_s_vals.csv`)
```
python scripts/run_table.py --table interesting_s --group none --dataset county
```
The enacted-plan columns of Tables 3 and 4 come from `--table instance_info`
(with `--dataset county` for Table 4). The enacted split counts of Alabama and
Louisiana in Table 4 were computed with an earlier version of these two plan
files; with the files in `data/enacted_plans`, the code gives 7 and 15.

**Table 6** (bounds; also run with `--group hispanic --dataset hispanic_paper` and with `run_flny_table.py`)
```
python scripts/run_table.py --table lower_bound_s --group black --dataset paper
python scripts/run_table.py --table upper_bound_mm --group black --dataset paper
python scripts/run_table.py --table gerrychain --group black --dataset paper
python scripts/run_table.py --table point_check --group black --dataset paper
```
The GerryChain runs for CA, FL, and NY (about 6 to 12 hours each) run in parallel with
```
python scripts/run_gc_one.py --state CA --group hispanic      (and FL, NY; black, hispanic)
python scripts/merge_gc.py
```

**Figure 1**
```
python scripts/add_flnyca_frontier.py --write
python scripts/make_tradeoff_figure.py
```

**Table 5** (benchmark). The Polsby-Popper-optimal and Carve-Complete-Cleanup
plans in `results/benchmark/belotti_*` were computed with the code of
[Belotti, Buchanan, and Ezazipour](https://github.com/AustinLBuchanan/Polsby_Popper_optimization)
(Operations Research 73(5):2330-2350, 2025) on our graphs, as described in
[scripts/belotti/README.md](scripts/belotti/README.md).
```
python scripts/run_gerrychain.py
python scripts/run_benchmark.py
python scripts/score_belotti_plans.py
```

**Variable fixing and symmetry breaking** (Section 7; Online Supplement, Sections 4.1 and 4.2)
```
python scripts/run_table.py --table fixing --group black --dataset paper
python scripts/run_table.py --table symmetry --group black --dataset paper
python scripts/run_table.py --table symmetry_feasible --group black --dataset symmetry_feasible
python scripts/run_ms_county_timing.py
```

**Online Supplement, Section 4.3** (lower bounds on the diameter by feasibility MIPs)
```
python scripts/run_feas_lb_all.py
python scripts/make_feas_lb_table.py
```

**Online Supplement, Sections 2 and 3**
```
python scripts/repair_connectivity.py --check
python scripts/run_bigM_comparison.py
```

**Online Supplement, Tables 1 and 2** (excluded instances). An instance is
excluded if `run_table.py` reports a disconnected graph (`NOT CONNECTED`) or a
parcel with population above the upper bound (`Parcel too large`), or if
$k_m = 0$:
```
python scripts/run_table.py --table upper_bound_mm --group black --dataset all_county
python scripts/run_table.py --table upper_bound_mm --group black --dataset all_tract
```
and the same with `--group hispanic`.
