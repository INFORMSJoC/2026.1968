"""
build_belotti_data.py -- write our graphs in the input format of the code of
Belotti, Buchanan, and Ezazipour (https://github.com/AustinLBuchanan/Polsby_Popper_optimization),
used to produce the Polsby-Popper-optimal and Carve-Complete-Cleanup plans of Table 5
(results/benchmark/belotti_*; see README.md here).

Their read.py loads <dir>/<state>_<level>.json and rescales the geometry from
meters to units of 100 km. Our graphs already use 100 km units, so this script
multiplies the geometry back to meters; after their rescaling, both methods run
on identical graphs.

    python scripts/belotti/build_belotti_data.py [output_dir]   (default C:\districting-data-2020-reprojection,
                                                          the folder their read.py expects)
"""
import json, os, sys

HT = 1e5  # meters -> 100 km, matching their read.py

# our instance set: (state, level, our-plural-filename)
INSTANCES = [
    ("MS", "county", "counties"), ("AL", "county", "counties"),
    ("LA", "county", "counties"), ("SC", "county", "counties"),
    ("NM", "tract", "tracts"), ("MS", "tract", "tracts"),
    ("SC", "tract", "tracts"), ("LA", "tract", "tracts"),
    ("CO", "tract", "tracts"),
]

HERE = os.path.dirname(os.path.abspath(__file__))
SRC_ROOT = os.path.normpath(os.path.join(HERE, "..", "..", "data"))
OUT_DIR = r"C:\districting-data-2020-reprojection"


def convert(src_path):
    with open(src_path) as f:
        d = json.load(f)
    for nd in d["nodes"]:
        if nd.get("area") is not None:
            nd["area"] = nd["area"] * HT * HT
        if nd.get("boundary_node") and nd.get("boundary_perim") is not None:
            nd["boundary_perim"] = nd["boundary_perim"] * HT
    for nbrs in d["adjacency"]:
        for e in nbrs:
            if e.get("shared_perim") is not None:
                e["shared_perim"] = e["shared_perim"] * HT
    return d


def main():
    out_dir = sys.argv[1] if len(sys.argv) > 1 else OUT_DIR
    os.makedirs(out_dir, exist_ok=True)
    print("Writing Belotti-format data to:", out_dir)
    print("Reading our graphs from      :", SRC_ROOT)
    ok = 0
    for state, level, plural in INSTANCES:
        src = os.path.join(SRC_ROOT, level, "json", "%s_%s.json" % (state, plural))
        dst = os.path.join(out_dir, "%s_%s.json" % (state, level))
        if not os.path.exists(src):
            print("  [skip] source missing:", src)
            continue
        d = convert(src)
        with open(dst, "w") as f:
            json.dump(d, f)
        nb = sum(1 for nd in d["nodes"] if nd.get("boundary_node"))
        print("  [ok] %-12s n=%-5d boundary=%-4d -> %s"
              % ("%s_%s" % (state, level), len(d["nodes"]), nb, dst))
        ok += 1
    print("Done. Wrote %d/%d files." % (ok, len(INSTANCES)))


if __name__ == "__main__":
    if any(a in ("-h", "--help") for a in sys.argv[1:]):
        print(__doc__)
        sys.exit(0)
    main()
