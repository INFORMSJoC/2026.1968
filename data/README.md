# Data

All input data are public U.S. Census products; we did not create them. The
county and tract graphs were built from the census data and shared with us by
Daryl DeFord; the sources of the enacted plans are given below.

| Folder / file | Contents |
|---|---|
| `county/json/<ST>_counties.json` | County contiguity graph of each state (50 states) |
| `county/shape/<ST>_counties.shp, .shx` | County boundaries, one polygon per graph node |
| `tract/json/<ST>_tracts.json` | Census-tract contiguity graph of each state (50 states) |
| `tract/shape/<ST>_tracts.shp, .shx` | Tract boundaries, one polygon per graph node |
| `enacted_plans/<ST>.shp, ...` | Enacted congressional-district plans |
| `instances.json` | The instance lists used by `scripts/run_table.py` (keys such as `paper`, `hispanic_paper`, `county`, `flnyca`) |

## Graphs

Each JSON file is a networkx adjacency graph (`networkx.readwrite.json_graph`) in
the format of Daryl DeFord's census dual graphs, built with GerryChain: node `i` is the
`i`-th county or tract of the shapefile of the same state, and two nodes are
adjacent if the units share a boundary of positive length. Node attributes
include the 2020 Census TIGER/Line geography fields (e.g., `GEOID20`, area,
boundary perimeter) and the 2020 Census Redistricting Data (Public Law 94-171)
Summary File counts; edges carry the shared perimeter. The fields used by the
code are

| Field | Meaning |
|---|---|
| `P0010001` | total population (population balance) |
| `P0030001` | voting-age population (VAP) |
| 32 fields of table P3 (`P0030004`, `P0030011`, ...) | Black VAP, any part (Black alone or in combination) |
| `P0040002` | Hispanic or Latino VAP |

Exceptions:

* The California, Florida, and New York tract graphs contain eight added
  water-crossing edges that make them connected (Online Supplement, Section 2
  and Table 3); `scripts/repair_connectivity.py` documents and adds them.
* The Nebraska, Nevada, and Wisconsin tract graphs and the Nevada county-level
  graph are Daryl DeFord's 2010 Census dual graphs
  (https://people.csail.mit.edu/ddeford/dual_graphs; the Nevada file is the
  county-subdivision graph), with the population and voting-age population
  columns renamed to the P.L. 94-171 codes. They do not have the any-part Black
  VAP fields.

Sources:

* D. DeFord. Dual Graphs for 2010 Census Units.
  https://people.csail.mit.edu/ddeford/dual_graphs
* U.S. Census Bureau (2021). 2020 Census Redistricting Data (Public Law 94-171)
  Summary File. https://www.census.gov/programs-surveys/decennial-census/about/rdo/summary-files.html
* U.S. Census Bureau (2020). TIGER/Line Shapefiles: Counties and Census Tracts.
  https://www.census.gov/geographies/mapping-files/time-series/geo/tiger-line-file.html

## Enacted plans

`enacted_plans/` holds the congressional-district plans enacted after the 2020
census (118th Congress), used for the enacted-plan columns of Tables 3 and 4 and
the enacted rows of Table 5. Their source is

* U.S. Census Bureau (2022). TIGER/Line Shapefiles: 118th Congressional Districts.
  https://www2.census.gov/geo/tiger/TIGER2022/CD/

The files with a `.dbf` were downloaded with `scripts/fetch_current_plan.py`. The
files of AR, ID, IN, KS, ME, MT, NE, NH, and WV contain only the district polygons
of the same plans; they split the same counties as the TIGER/Line files.
