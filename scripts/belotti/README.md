# Plans of Belotti, Buchanan, and Ezazipour (Table 5)

The Polsby-Popper-optimal and Carve-Complete-Cleanup (CCC) plans in
`results/benchmark/belotti_*` were computed with the code of

P. Belotti, A. Buchanan, and S. Ezazipour (2025). Political districting to
optimize the Polsby-Popper compactness score with application to voting rights.
Operations Research 73(5):2330-2350.
https://github.com/AustinLBuchanan/Polsby_Popper_optimization

on our graphs. That code is not included here; it is distributed under the GNU
General Public License v3, as are the two wrappers in this folder that run inside
it ([LICENSE](LICENSE)).

1. Write our graphs in their input format (default folder
   `C:\districting-data-2020-reprojection`, which their `read.py` expects):
   ```
   python scripts/belotti/build_belotti_data.py
   ```
2. Copy `run_belotti_one.py` and `run_gingles_one.py` into the `src/` folder of
   their repository and, from that folder, run for each instance
   (MS, AL, LA, SC county; NM, MS, SC, LA, CO tract):
   ```
   python run_belotti_one.py MS county invpp lcut timelimit=3600
   python run_gingles_one.py MS county Black 0.01        (Hispanic for NM and CO)
   ```
   The plans and `summary.csv` are written to `results_<date>/` of their
   repository; copy them to `results/benchmark/belotti_<date>/`.
3. Score them with `python scripts/score_belotti_plans.py`.
