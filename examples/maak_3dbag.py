"""Bouw een Veldzicht-importmodel (GLB) uit echte 3D BAG-gebouwen.

Bron: 3DBAG API (api.3dbag.nl), TU Delft / 3DBAG, CC BY 4.0. Alleen standaardbibliotheek.

    py -3 examples/maak_3dbag.py --lat 51.5604 --lon 5.0838 --size 300 --naam Tilburg-Station

Assen in het model: x = oost, y = omhoog, z = noord (zelfde als de minikaart en de windrichting
van Veldzicht). Hoogte 0 = mediane maaiveldhoogte van de panden. Daardoor is het model gespiegeld
t.o.v. de glTF-conventie; de materialen zijn dubbelzijdig, dus dat is in beeld niet zichtbaar.
"""
import argparse
import json
import statistics
import struct
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://api.3dbag.nl/collections/pand/items"
ROOT = Path(__file__).resolve().parent
PALETTE = {
    "maaiveld": (0.47, 0.48, 0.46),
    "muur": (0.62, 0.50, 0.41),
    "dak": (0.30, 0.31, 0.33),
    "glasdak": (0.45, 0.62, 0.68),
}


def wgs_to_rd(lat, lon):
    """WGS84 naar Rijksdriehoek (benadering Schreutelkamp & Strang van Hees, ~1 m)."""
    dp, dl = 0.36*(lat-52.15517440), 0.36*(lon-5.38720621)
    xs = [(0, 1, 190094.945), (1, 1, -11832.228), (2, 1, -114.221), (0, 3, -32.391), (1, 0, -0.705),
          (3, 1, -2.340), (1, 3, -0.608), (0, 2, -0.008), (2, 3, 0.148)]
    ys = [(1, 0, 309056.544), (0, 2, 3638.893), (2, 0, 73.077), (1, 2, -157.984), (3, 0, 59.788),
          (0, 1, 0.433), (2, 2, -6.439), (1, 1, -0.032), (0, 4, 0.092), (1, 4, -0.054)]
    return (155000+sum(c*dp**p*dl**q for p, q, c in xs),
            463000+sum(c*dp**p*dl**q for p, q, c in ys))


def download(cx, cy, half):
    """Alle panden die het vierkant raken, pagina voor pagina."""
    query = urlencode(dict(bbox=f"{cx-half:.0f},{cy-half:.0f},{cx+half:.0f},{cy+half:.0f}", limit=100))
    url, pages = f"{API}?{query}", []
    while url:
        with urlopen(Request(url, headers={"User-Agent": "Veldzicht-importgenerator"}), timeout=60) as r:
            page = json.loads(r.read().decode("utf-8"))
        pages.append(page)
        url = next((link["href"] for link in page.get("links", []) if link.get("rel") == "next"), None)
        time.sleep(.2)
    return pages


def newell(points):
    nx = ny = nz = 0.0
    for i, (x1, y1, z1) in enumerate(points):
        x2, y2, z2 = points[(i+1) % len(points)]
        nx += (y1-y2)*(z1+z2)
        ny += (z1-z2)*(x1+x2)
        nz += (x1-x2)*(y1+y2)
    return nx, ny, nz


def bridge(outer, holes):
    """Verbind gaten met de buitenring tot één ring (voldoende voor dak- en gevelvlakken)."""
    ring = list(outer)
    for hole in sorted(holes, key=lambda h: -max(p[0] for p in h)):
        hi = max(range(len(hole)), key=lambda i: hole[i][0])
        hp = hole[hi]
        oi = min(range(len(ring)), key=lambda i: (ring[i][0]-hp[0])**2+(ring[i][1]-hp[1])**2)
        loop = hole[hi:]+hole[:hi+1]
        ring = ring[:oi+1]+loop+[ring[oi]]+ring[oi+1:]
    return ring


def ear_clip(poly):
    """Driehoeken (indexen) voor een 2D-polygoon, tegen de klok in."""
    def area(p):
        return sum(p[i][0]*p[(i+1) % len(p)][1]-p[(i+1) % len(p)][0]*p[i][1] for i in range(len(p)))/2
    idx = list(range(len(poly)))
    if area(poly) < 0:
        idx.reverse()

    def cross(a, b, c):
        return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])

    def inside(p, a, b, c):
        return cross(a, b, p) >= 0 and cross(b, c, p) >= 0 and cross(c, a, p) >= 0

    triangles, guard = [], 0
    while len(idx) > 3 and guard < 10000:
        guard += 1
        for k in range(len(idx)):
            i0, i1, i2 = idx[k-1], idx[k], idx[(k+1) % len(idx)]
            a, b, c = poly[i0], poly[i1], poly[i2]
            if cross(a, b, c) <= 1e-12:
                continue
            if any(inside(poly[j], a, b, c) for j in idx if j not in (i0, i1, i2) and poly[j] not in (a, b, c)):
                continue
            triangles.append((i0, i1, i2))
            idx.pop(k)
            break
        else:
            break  # gedegenereerd restant: overslaan in plaats van vastlopen
    if len(idx) == 3:
        triangles.append(tuple(idx))
    return triangles


def triangulate(rings):
    outer = rings[0]
    nx, ny, nz = newell(outer)
    axis = max(range(3), key=lambda i: abs((nx, ny, nz)[i]))
    keep = [i for i in range(3) if i != axis]

    def flat(ring):
        return [(p[keep[0]], p[keep[1]]) for p in ring]
    points3 = list(outer)
    holes2 = []
    for hole in rings[1:]:
        holes2.append(flat(hole))
        points3 += hole
    lookup = {xy: p for xy, p in zip(flat(points3), points3)}
    ring2 = bridge(flat(outer), holes2) if holes2 else flat(outer)
    return [[lookup[ring2[i]] for i in tri] for tri in ear_clip(ring2)]


def buildings(pages, cx, cy, half):
    """(materiaal, driehoek) in lokale meters + mediane maaiveldhoogte."""
    out, grounds, ids = [], [], set()
    for page in pages:
        tf = page["metadata"]["transform"]
        sx, sy, sz = tf["scale"]
        tx, ty, tz = tf["translate"]
        for feature in page["features"]:
            if feature["id"] in ids:
                continue
            verts = [(x*sx+tx, y*sy+ty, z*sz+tz) for x, y, z in feature["vertices"]]
            objects = feature["CityObjects"]
            main = objects.get(feature["id"], {})
            attrs = main.get("attributes", {})
            xs = [v[0] for v in verts] or [0]
            ys = [v[1] for v in verts] or [0]
            mx, my = (min(xs)+max(xs))/2, (min(ys)+max(ys))/2
            if abs(mx-cx) > half or abs(my-cy) > half:
                continue
            ids.add(feature["id"])
            if attrs.get("b3_h_maaiveld") is not None:
                grounds.append(attrs["b3_h_maaiveld"])
            glass = bool(attrs.get("b3_is_glas_dak"))
            for obj in objects.values():
                geoms = obj.get("geometry", [])
                geom = next((g for g in geoms if str(g.get("lod")) == "2.2"), None) or \
                    next((g for g in geoms if str(g.get("lod")) == "1.2"), None)
                if not geom:
                    continue
                shells = geom["boundaries"] if geom["type"] == "Solid" else [geom["boundaries"]]
                sem = geom.get("semantics", {})
                kinds = [s.get("type") for s in sem.get("surfaces", [])]
                values = sem.get("values") or []
                if geom["type"] != "Solid":
                    values = [values]
                for si, shell in enumerate(shells):
                    for fi, surface in enumerate(shell):
                        try:
                            kind = kinds[values[si][fi]]
                        except (IndexError, TypeError):
                            kind = "WallSurface"
                        if kind == "GroundSurface":
                            continue
                        mat = ("glasdak" if glass else "dak") if kind == "RoofSurface" else "muur"
                        rings = [[verts[i] for i in ring] for ring in surface]
                        for tri in triangulate(rings):
                            out.append((mat, tri))
    ground = statistics.median(grounds) if grounds else 0.0
    return out, ground, len(ids)


def glb(triangles, ground, cx, cy, half, credit):
    groups = {}
    for mat, tri in triangles:
        groups.setdefault(mat, []).extend((x-cx, max(0.0, z-ground), y-cy) for x, y, z in tri)
    groups["maaiveld"] = [(-half, 0, -half), (half, 0, half), (half, 0, -half),
                          (-half, 0, -half), (-half, 0, half), (half, 0, half)]
    names = {"maaiveld": "Terrain", "muur": "Gebouwen_gevels", "dak": "Gebouwen_daken", "glasdak": "Gebouwen_glasdaken"}
    binary = bytearray()
    doc = {"asset": {"version": "2.0", "generator": "Veldzicht 3D BAG-generator", "copyright": credit},
           "scenes": [{"nodes": []}], "scene": 0, "nodes": [], "meshes": [], "materials": [],
           "accessors": [], "bufferViews": []}
    for mat, rgb in PALETTE.items():
        doc["materials"].append({"name": mat, "doubleSided": True, "pbrMetallicRoughness": {
            "baseColorFactor": [*rgb, 1], "metallicFactor": .05 if mat != "glasdak" else .4,
            "roughnessFactor": .85 if mat != "glasdak" else .3}})
    for mat, points in groups.items():
        if not points:
            continue
        i = len(doc["nodes"])
        offset = len(binary)
        for p in points:
            binary.extend(struct.pack("<3f", *p))
        doc["bufferViews"].append({"buffer": 0, "byteOffset": offset, "byteLength": len(binary)-offset, "target": 34962})
        doc["accessors"].append({"bufferView": i, "componentType": 5126, "count": len(points), "type": "VEC3",
                                 "min": list(map(min, zip(*points))), "max": list(map(max, zip(*points)))})
        doc["meshes"].append({"primitives": [{"attributes": {"POSITION": i}, "material": list(PALETTE).index(mat)}]})
        doc["nodes"].append({"name": names[mat], "mesh": i})
        doc["scenes"][0]["nodes"].append(i)
    doc["buffers"] = [{"byteLength": len(binary)}]
    meta = json.dumps(doc, separators=(",", ":")).encode()
    meta += b" "*(-len(meta) % 4)
    binary += b"\0"*(-len(binary) % 4)
    return struct.pack("<4sIIII", b"glTF", 2, 28+len(meta)+len(binary), len(meta), 0x4e4f534a) + meta + \
        struct.pack("<II", len(binary), 0x004e4942) + binary


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--size", type=int, default=300, help="zijde van het zoekvierkant in m (120-360)")
    ap.add_argument("--naam", default="3DBAG")
    ap.add_argument("--cache", type=Path, help="JSON-bestand om de download te bewaren/hergebruiken")
    args = ap.parse_args()
    if not 120 <= args.size <= 360:
        ap.error("--size moet tussen 120 en 360 liggen")
    cx, cy = wgs_to_rd(args.lat, args.lon)
    half = args.size/2
    if args.cache and args.cache.is_file():
        pages = json.loads(args.cache.read_text(encoding="utf-8"))
    else:
        pages = download(cx, cy, half+60)
        if args.cache:
            args.cache.write_text(json.dumps(pages), encoding="utf-8")
    triangles, ground, count = buildings(pages, cx, cy, half)
    credit = f"Gebouwen: 3DBAG (TU Delft / 3DBAG, CC BY 4.0, 3dbag.nl), {args.naam}, RD {cx:.0f},{cy:.0f}"
    data = glb(triangles, ground, cx, cy, half, credit)
    target = ROOT/f"{args.naam}.glb"
    target.write_bytes(data)
    print(f"{count} panden, {len(triangles)} driehoeken, maaiveld {ground:.2f} m NAP, "
          f"{len(data)/1024**2:.1f} MiB -> {target}")


if __name__ == "__main__":
    main()
