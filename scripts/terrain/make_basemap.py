"""One-off: cut the Midwest state outlines out of us-atlas for the terrain map.

    python3 scripts/terrain/make_basemap.py path/to/us-atlas/states-10m.json

us-atlas 3.0.1 (ISC licence, from the US Census Bureau cartographic boundary
files): https://www.npmjs.com/package/us-atlas. Writes
scripts/terrain/basemap_midwest.json: {"bbox": [lon0, lat0, lon1, lat1],
"states": [{"name": ..., "rings": [[[lon, lat], ...], ...]}]}. Modern state
lines; the 1880s-90s ones differ only in the Dakotas (one territory to 1889).
"""
import json
import sys
from pathlib import Path

BBOX = (-99.5, 35.5, -79.5, 49.5)   # lon0, lat0, lon1, lat1
OUT = Path(__file__).with_name("basemap_midwest.json")


def decode_arcs(topo):
    sx, sy = topo["transform"]["scale"]
    tx, ty = topo["transform"]["translate"]
    arcs = []
    for arc in topo["arcs"]:
        x = y = 0
        pts = []
        for dx, dy in arc:
            x += dx
            y += dy
            pts.append((x * sx + tx, y * sy + ty))
        arcs.append(pts)
    return arcs


def ring(arcs, idx):
    pts = []
    for i in idx:
        a = arcs[i] if i >= 0 else arcs[~i][::-1]
        pts.extend(a if not pts else a[1:])
    return pts


def main(path):
    topo = json.loads(Path(path).read_text())
    arcs = decode_arcs(topo)
    out = []
    for g in topo["objects"]["states"]["geometries"]:
        polys = g["arcs"] if g["type"] == "MultiPolygon" else [g["arcs"]]
        rings = []
        for poly in polys:
            for r in poly:
                pts = ring(arcs, r)
                if not any(BBOX[0] - 1 < x < BBOX[2] + 1 and BBOX[1] - 1 < y < BBOX[3] + 1 for x, y in pts):
                    continue
                # thin to ~0.02 degree steps
                thin = [pts[0]]
                for x, y in pts[1:]:
                    if abs(x - thin[-1][0]) + abs(y - thin[-1][1]) > 0.02:
                        thin.append((x, y))
                if len(thin) > 3:
                    rings.append([[round(x, 3), round(y, 3)] for x, y in thin])
        if rings:
            out.append({"name": g["properties"]["name"], "rings": rings})
    OUT.write_text(json.dumps({"bbox": BBOX, "source": "us-atlas 3.0.1 states-10m (ISC); US Census Bureau",
                               "states": out}, separators=(",", ":")))
    print(OUT, len(out), "states", OUT.stat().st_size, "bytes")


if __name__ == "__main__":
    main(sys.argv[1])
