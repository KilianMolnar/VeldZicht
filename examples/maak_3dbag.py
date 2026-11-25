"""Bouw een Veldzicht-importmodel (GLB) uit echte 3D BAG-gebouwen.

Bron: 3DBAG API (api.3dbag.nl), TU Delft / 3DBAG, CC BY 4.0. Alleen standaardbibliotheek.

    py -3 examples/maak_3dbag.py --lat 51.5604 --lon 5.0838 --size 300 --naam Tilburg-Station

Met BGT-lagen (straten, spoor, groen, water, bomen) uit examples/bgt_lagen.py, tenzij --zonder-bgt,
en een PDOK-luchtfoto op grond en daken (examples/luchtfoto.py), tenzij --zonder-luchtfoto.

Assen in het model: x = oost, y = omhoog, z = noord (zelfde als de minikaart en de windrichting
van Veldzicht). Hoogte 0 = mediane maaiveldhoogte van de panden. Daardoor is het model gespiegeld
t.o.v. de glTF-conventie; de materialen zijn dubbelzijdig, dus dat is in beeld niet zichtbaar.
"""
import argparse
import json
import statistics
import struct
import sys
import time
from pathlib import Path
from urllib.parse import urlencode
from urllib.request import Request, urlopen

sys.path.insert(0, str(Path(__file__).resolve().parent))

API = "https://api.3dbag.nl/collections/pand/items"
ROOT = Path(__file__).resolve().parent
PALETTE = {
    "muur": (0.62, 0.50, 0.41),
    "dak": (0.30, 0.31, 0.33),
    "glasdak": (0.45, 0.62, 0.68),
}
NAMES = {"muur": "Gebouwen_gevels", "dak": "Gebouwen_daken", "glasdak": "Gebouwen_glasdaken"}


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


def triangulate(rings):
    """3D-vlak (buitenring + gaten) -> driehoeken, via projectie op het vlak met de grootste normaalcomponent."""
    from driehoeken import triangulate2d
    nx, ny, nz = newell(rings[0])
    axis = max(range(3), key=lambda i: abs((nx, ny, nz)[i]))
    keep = [i for i in range(3) if i != axis]
    lookup = {}

    def flat(ring):
        out = []
        for p in ring:
            xy = (p[keep[0]], p[keep[1]])
            lookup.setdefault(xy, p)
            out.append(xy)
        return out
    outer = flat(rings[0])
    holes = [flat(r) for r in rings[1:]]
    return [[lookup[xy] for xy in tri] for tri in triangulate2d(outer, holes)]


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
            # Elk pand dat het vierkant raakt; building_groups knipt het daarna precies af.
            if max(xs) < cx-half or min(xs) > cx+half or max(ys) < cy-half or min(ys) > cy+half:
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


def clip3d(points, half):
    """Knip een vlakke 3D-polygoon (x, y, z) af op |x|, |z| <= half; y wordt meegeïnterpoleerd."""
    for axis, sign in ((0, 1), (0, -1), (2, 1), (2, -1)):
        if not points:
            return []
        out = []
        for i, p in enumerate(points):
            q = points[i-1]
            pin, qin = sign*p[axis] <= half, sign*q[axis] <= half
            if pin != qin:
                t = (half*sign-q[axis])/(p[axis]-q[axis])
                out.append(tuple(q[k]+t*(p[k]-q[k]) for k in range(3)))
            if pin:
                out.append(p)
        points = out
    return points


def building_groups(triangles, ground, cx, cy):
    groups = {}
    for mat, tri in triangles:
        groups.setdefault((NAMES[mat], mat), []).extend((x-cx, max(0.0, z-ground), y-cy) for x, y, z in tri)
    return groups


def clip_groups(groups, half):
    """Alles precies op de rand van het vierkant afknippen. De importer centreert op het midden van
    de modelomvang; zonder deze stap schuift de kaart als iets aan één kant uitsteekt."""
    out = {}
    for key, pts in groups.items():
        kept = []
        for t in range(0, len(pts), 3):
            tri = pts[t:t+3]
            if all(abs(p[0]) <= half and abs(p[2]) <= half for p in tri):
                kept.extend(tri)
                continue
            poly = clip3d(tri, half)
            for i in range(1, len(poly)-1):
                kept.extend((poly[0], poly[i], poly[i+1]))
        out[key] = kept
    return out


def glb(groups, palette, credit, texture=None, half=None):
    """groups: {(knoopnaam, materiaal): [punten]}; elke drie punten vormen een driehoek.
    texture: JPEG voor materiaal luchtfoto.MATERIAL, van bovenaf geprojecteerd over [-half, half]²."""
    import luchtfoto
    binary = bytearray()
    doc = {"asset": {"version": "2.0", "generator": "Veldzicht 3D BAG-generator", "copyright": credit},
           "scenes": [{"nodes": []}], "scene": 0, "nodes": [], "meshes": [], "materials": [],
           "accessors": [], "bufferViews": []}

    def view(data, target=None):
        binary.extend(b"\0"*(-len(binary) % 4))
        entry = {"buffer": 0, "byteOffset": len(binary), "byteLength": len(data)}
        if target:
            entry["target"] = target
        binary.extend(data)
        doc["bufferViews"].append(entry)
        return len(doc["bufferViews"])-1

    materials = list(palette)
    for mat, rgb in palette.items():
        doc["materials"].append({"name": mat, "doubleSided": True, "pbrMetallicRoughness": {
            "baseColorFactor": [*rgb, 1], "metallicFactor": .05 if mat != "glasdak" else .4,
            "roughnessFactor": .85 if mat != "glasdak" else .3}})
    if texture:
        image = view(texture)
        doc["images"] = [{"bufferView": image, "mimeType": "image/jpeg", "name": "luchtfoto"}]
        doc["samplers"] = [{"magFilter": 9729, "minFilter": 9987, "wrapS": 33071, "wrapT": 33071}]
        doc["textures"] = [{"sampler": 0, "source": 0}]
        materials.append(luchtfoto.MATERIAL)
        doc["materials"].append({"name": luchtfoto.MATERIAL, "doubleSided": True, "pbrMetallicRoughness": {
            "baseColorTexture": {"index": 0}, "metallicFactor": 0, "roughnessFactor": 1}})
    for (name, mat), points in groups.items():
        if not points:
            continue
        pos = view(b"".join(struct.pack("<3f", *p) for p in points), 34962)
        doc["accessors"].append({"bufferView": pos, "componentType": 5126, "count": len(points), "type": "VEC3",
                                 "min": list(map(min, zip(*points))), "max": list(map(max, zip(*points)))})
        attributes = {"POSITION": len(doc["accessors"])-1}
        if mat == luchtfoto.MATERIAL:
            if not texture:
                raise ValueError("Fotomateriaal zonder luchtfoto.")
            coords = [luchtfoto.uv(p, half) for p in points]
            uvs = view(b"".join(struct.pack("<2f", *c) for c in coords), 34962)
            doc["accessors"].append({"bufferView": uvs, "componentType": 5126, "count": len(coords), "type": "VEC2"})
            attributes["TEXCOORD_0"] = len(doc["accessors"])-1
        doc["meshes"].append({"primitives": [{"attributes": attributes, "material": materials.index(mat)}]})
        doc["nodes"].append({"name": name, "mesh": len(doc["meshes"])-1})
        doc["scenes"][0]["nodes"].append(len(doc["nodes"])-1)
    binary.extend(b"\0"*(-len(binary) % 4))
    doc["buffers"] = [{"byteLength": len(binary)}]
    meta = json.dumps(doc, separators=(",", ":")).encode()
    meta += b" "*(-len(meta) % 4)
    return struct.pack("<4sIIII", b"glTF", 2, 28+len(meta)+len(binary), len(meta), 0x4e4f534a) + meta +         struct.pack("<II", len(binary), 0x004e4942) + binary


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--lat", type=float, required=True)
    ap.add_argument("--lon", type=float, required=True)
    ap.add_argument("--size", type=int, default=300, help="zijde van het zoekvierkant in m (120-360)")
    ap.add_argument("--naam", default="3DBAG")
    ap.add_argument("--cache", type=Path, help="JSON-bestand om de download te bewaren/hergebruiken")
    ap.add_argument("--zonder-bgt", action="store_true", help="alleen gebouwen, geen straten/spoor/groen/bomen")
    ap.add_argument("--zonder-luchtfoto", action="store_true", help="BGT-kleurvlakken i.p.v. luchtfoto op grond en daken")
    ap.add_argument("--pixels", type=int, default=2048, help="zijde van de luchtfoto in pixels (256-2500)")
    args = ap.parse_args()
    if not 120 <= args.size <= 360:
        ap.error("--size moet tussen 120 en 360 liggen")
    cx, cy = wgs_to_rd(args.lat, args.lon)
    half = args.size/2
    cache = json.loads(args.cache.read_text(encoding="utf-8")) if args.cache and args.cache.is_file() else {}
    if isinstance(cache, list):  # oud cacheformaat: alleen 3D BAG-pagina's
        cache = {"3dbag": cache}
    sys.path.insert(0, str(ROOT))
    import bgt_lagen
    import luchtfoto
    photo = not args.zonder_luchtfoto
    texture = None
    if photo:
        texture = luchtfoto.fetch(cx, cy, half, args.pixels)
    if "3dbag" not in cache:
        cache["3dbag"] = download(cx, cy, half+60)
    if not args.zonder_bgt and "bgt" not in cache:
        cache["bgt"] = bgt_lagen.download(cx, cy, half)
    if args.cache:
        args.cache.write_text(json.dumps(cache), encoding="utf-8")
    triangles, ground, count = buildings(cache["3dbag"], cx, cy, half)
    groups = building_groups(triangles, ground, cx, cy)
    palette = dict(PALETTE)
    credit = f"Gebouwen: 3DBAG (TU Delft / 3DBAG, CC BY 4.0, 3dbag.nl)"
    if not args.zonder_bgt:
        groups.update(bgt_lagen.layers(cache["bgt"], cx, cy, half, triangulate, photo=photo))
        palette.update(bgt_lagen.COLORS)
        credit += " · " + bgt_lagen.CREDIT
    if photo:
        groups.update(luchtfoto.ground(half))
        groups = luchtfoto.drape(groups)
        credit += " · " + luchtfoto.CREDIT
    groups = clip_groups(groups, half)
    data = glb(groups, palette, f"{credit} · {args.naam}, RD {cx:.0f},{cy:.0f}", texture, half)
    target = ROOT/f"{args.naam}.glb"
    target.write_bytes(data)
    total = sum(len(v) for v in groups.values())//3
    print(f"{count} panden, {total} driehoeken in {len(groups)} lagen, maaiveld {ground:.2f} m NAP, "
          f"{len(data)/1024**2:.1f} MiB -> {target}")
    for (name, mat), pts in sorted(groups.items()):
        print(f"  {name:28s} {mat:10s} {len(pts)//3:7d}")


if __name__ == "__main__":
    main()
