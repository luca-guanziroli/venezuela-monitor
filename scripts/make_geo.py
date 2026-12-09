"""One-off: builds data/geo.json (Venezuelan states as SVG paths) from Natural Earth
admin-1 boundaries (public domain, 1:10m). Usage: python3 scripts/make_geo.py ne_10m_admin_1_states_provinces.geojson
Internationally recognised boundaries; the Guayana Esequiba claim is not drawn."""
import json, math, pathlib, sys

ROOT = pathlib.Path(__file__).resolve().parent.parent
NAMES = {"Vargas": "La Guaira"}
src = json.load(open(sys.argv[1], encoding="utf-8"))
feats = [f for f in src["features"] if f["properties"].get("adm0_a3") == "VEN" and f["properties"].get("name")]
K, LAT0 = 60.0, math.cos(math.radians(7))
LON_MIN, LAT_MAX = -73.45, 12.25


def proj(p):
    return ((p[0] - LON_MIN) * LAT0 * K, (LAT_MAX - p[1]) * K)


def dp(pts, eps):
    if len(pts) < 3:
        return pts
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    dx, dy = x2 - x1, y2 - y1
    n = math.hypot(dx, dy) or 1e-9
    dmax, idx = 0, 0
    for i in range(1, len(pts) - 1):
        d = abs(dy * pts[i][0] - dx * pts[i][1] + x2 * y1 - y2 * x1) / n
        if d > dmax:
            dmax, idx = d, i
    if dmax > eps:
        return dp(pts[:idx + 1], eps)[:-1] + dp(pts[idx:], eps)
    return [pts[0], pts[-1]]


def area(r):
    return abs(sum(r[i][0] * r[i - 1][1] - r[i - 1][0] * r[i][1] for i in range(len(r)))) / 2


states = []
for f in feats:
    g = f["geometry"]
    polys = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
    rings = [[proj(p) for p in poly[0]] for poly in polys]
    rings.sort(key=area, reverse=True)
    keep = [r for i, r in enumerate(rings) if i == 0 or area(r) > 1.5]
    d = ""
    for r in keep:
        far = max(range(len(r)), key=lambda i: (r[i][0] - r[0][0]) ** 2 + (r[i][1] - r[0][1]) ** 2)
        s = dp(r[:far + 1], 0.6)[:-1] + dp(r[far:], 0.6)
        if len(s) < 4:
            s = r
        d += "M" + "L".join(f"{x:.1f},{y:.1f}" for x, y in s[:-1]) + "Z"
    big = rings[0]
    a = area(big) or 1
    cx = sum(x for x, _ in big) / len(big)
    cy = sum(y for _, y in big) / len(big)
    p = f["properties"]
    states.append({"id": p["iso_3166_2"], "name": NAMES.get(p["name"], p["name"]), "d": d,
                   "cx": round(cx, 1), "cy": round(cy, 1)})
W = round((-59.75 - LON_MIN) * LAT0 * K)
H = round((LAT_MAX - 0.6) * K)
out = {"source": "Natural Earth admin-1 (public domain), simplified", "viewBox": f"0 0 {W} {H}",
       "states": sorted(states, key=lambda s: s["name"])}
(ROOT / "data" / "geo.json").write_text(json.dumps(out, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
print(len(states), "states", (ROOT / "data" / "geo.json").stat().st_size, "bytes")
