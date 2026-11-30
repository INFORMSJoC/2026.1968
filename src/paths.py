"""Locations of the input data and the results, relative to the repository root.

Every module and script builds its file paths from these constants, so the code
runs from any working directory.
"""
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
RESULTS = os.path.join(ROOT, "results")

# per-group result folders and the per-instance caches written inside them
GROUP_SUBDIRS = ["lower_bound_s", "upper_bound_s", "upper_bound_minority_districts",
                 "max_independent_set", "interesting_s_vals", "gerrychain",
                 "fixing/txt", "fixing/img", "images"]


def results_dir(group, *parts):
    """results/<group>/<parts...>, e.g. results_dir('black', 'instance_info.csv')."""
    return os.path.join(RESULTS, group, *parts)


def ensure_dirs(group):
    for sub in GROUP_SUBDIRS:
        os.makedirs(results_dir(group, sub), exist_ok=True)
