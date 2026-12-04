"""Add a country name and ISO code to every meteorite by checking which country border its point falls inside.

Run once:  python add_country.py
Reads:     Meteorite_Landings.csv, world_country_boundaries.csv (WKT border polygons, one row per country)
Writes:    Meteorite_Landings_with_country.csv  (same rows + `country` and `iso_a3` columns)
Needs:     pip install pandas shapely
"""
import pandas as pd
from shapely import wkt, points, STRtree

NEAR_DEG = 0.5  # a point just off the coast (borders are simplified) still counts if within ~50 km

meteors = pd.read_csv("Meteorite_Landings.csv")
borders = pd.read_csv("world_country_boundaries.csv")

shapes = [wkt.loads(w) for w in borders["boundary_wkt"]]
tree = STRtree(shapes)

# only rows with a real location (missing, or exactly (0, 0), are left blank)
ok = meteors["reclat"].notna() & meteors["reclong"].notna() & ~((meteors["reclat"] == 0) & (meteors["reclong"] == 0))
pts = points(meteors.loc[ok, "reclong"].to_numpy(), meteors.loc[ok, "reclat"].to_numpy())  # x = longitude, y = latitude

# 1) exact match: which border polygon contains the point
pt_idx, shape_idx = tree.query(pts, predicate="within")
match = pd.Series(-1, index=range(len(pts)))
match.loc[pt_idx] = shape_idx  # if borders overlap, the last one wins

# 2) points that matched nothing: nearest border, but only if it is very close
miss = match.index[match == -1]
near_pt, near_shape = tree.query_nearest(pts[miss], max_distance=NEAR_DEG)
match.loc[miss[near_pt]] = near_shape

meteors["country"] = None
meteors["iso_a3"] = None
located = meteors.index[ok]
has = match.to_numpy() >= 0
meteors.loc[located[has], "country"] = borders["country"].to_numpy()[match.to_numpy()[has]]
meteors.loc[located[has], "iso_a3"] = borders["iso_a3"].to_numpy()[match.to_numpy()[has]]

meteors.to_csv("Meteorite_Landings_with_country.csv", index=False)
print(f"{ok.sum():,} meteorites have a location; {has.sum():,} matched a country; {(~has).sum():,} are in open ocean or too far from a border.")
print(meteors["country"].value_counts().head(12))
