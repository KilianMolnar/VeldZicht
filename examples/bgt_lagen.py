"""Straten, spoor, groen, water en bomen uit de BGT (PDOK OGC API, CC BY 4.0) als modellagen.

Lagen liggen bewust een paar centimeter boven 0: Veldzicht tekent zelf een grondvlak op hoogte 0,
en twee vlakken op exact dezelfde hoogte flikkeren (z-fighting).
"""
import json
import math
import time
from urllib.parse import urlencode
from urllib.request import Request, urlopen

API = "https://api.pdok.nl/lv/bgt/ogc/v1/collections/{}/items"
RD = "http://www.opengis.net/def/crs/EPSG/0/28992"
CREDIT = "Straten en terrein: BGT via PDOK (CC BY 4.0)"

FLAT = .12      # terreinvlakken
ROAD = .20      # wegdelen boven terrein (stoepranden zijn in werkelijkheid ook hoger)
RAIL = .38      # spoorstaven boven het ballastbed
BRIDGE = 4.5    # hoogteligging 1 (viaduct); als obstakel, niet als maaiveld
PLATFORM = .84  # NL perronhoogte (ProRail: 76-84 cm boven bovenkant spoorstaaf)
CANOPY = (4.6, 5.0)
SHED = 3.0

COLORS = {
    "asfalt": (0.20, 0.21, 0.22), "parkeren": (0.33, 0.33, 0.34), "fietspad": (0.52, 0.27, 0.24),
    "tegels": (0.64, 0.62, 0.58), "ballast": (0.40, 0.37, 0.33), "gras": (0.33, 0.46, 0.24),
    "verhard": (0.55, 0.54, 0.50), "zand": (0.72, 0.65, 0.48), "water": (0.21, 0.36, 0.43),
    "staal": (0.30, 0.29, 0.28), "stam": (0.30, 0.22, 0.14), "kroon": (0.20, 0.37, 0.19),
    "beton": (0.60, 0.60, 0.58), "perron": (0.70, 0.68, 0.63), "overkapping": (0.42, 0.45, 0.47),
}


def fetch(collection, cx, cy, half):
    query = urlencode({"f": "json", "limit": 1000, "crs": RD, "bbox-crs": RD,
                       "bbox": f"{cx-half:.0f},{cy-half:.0f},{cx+half:.0f},{cy+half:.0f}"})
    url, features = f"{API.format(collection)}?{query}", []
    while url:
        with urlopen(Request(url, headers={"User-Agent": "Veldzicht-importgenerator"}), timeout=90) as r:
            page = json.loads(r.read().decode("utf-8"))
        features += page.get("features", [])
        url = next((link["href"] for link in page.get("links", []) if link.get("rel") == "next"), None)
        time.sleep(.2)
    # Alleen de actuele toestand: historische versies hebben een einddatum.
    return [f for f in features if not f["properties"].get("eind_registratie")
            and f["properties"].get("status", "bestaand") == "bestaand"]


def download(cx, cy, half):
    names = ("wegdeel", "ondersteunendwegdeel", "begroeidterreindeel", "onbegroeidterreindeel",
             "waterdeel", "spoor", "vegetatieobject_punt", "overbruggingsdeel", "kunstwerkdeel_vlak",
             "overigbouwwerk")
    return {name: fetch(name, cx, cy, half) for name in names}


def clip(ring, half):
    """Sutherland-Hodgman tegen het vierkant [-half, half]²."""
    for axis, sign in ((0, 1), (0, -1), (1, 1), (1, -1)):
        if not ring:
            return []
        out = []
        for i, p in enumerate(ring):
            q = ring[i-1]
            pin, qin = sign*p[axis] <= half, sign*q[axis] <= half
            if pin != qin:
                t = (half*sign-q[axis])/(p[axis]-q[axis])
                out.append((q[0]+t*(p[0]-q[0]), q[1]+t*(p[1]-q[1])))
            if pin:
                out.append(p)
        ring = out
    return ring


def road_material(p):
    f = p.get("functie") or ""
    if f == "spoorbaan":
        return "ballast"
    if f == "fietspad":
        return "fietspad"
    if f.startswith("voet") or f in ("woonerf", "ruiterpad"):
        return "tegels"
    if f == "parkeervlak":
        return "parkeren"
    return "asfalt"


def terrain_material(collection, p):
    look = (p.get("fysiek_voorkomen") or "").lower()
    if collection == "waterdeel":
        return "water"
    if collection == "begroeidterreindeel" or "groen" in look or "gras" in look:
        return "gras"
    if "zand" in look:
        return "zand"
    return "verhard"


def polygons(geometry):
    if geometry["type"] == "Polygon":
        return [geometry["coordinates"]]
    if geometry["type"] == "MultiPolygon":
        return geometry["coordinates"]
    return []


def layers(data, cx, cy, half, triangulate, photo=False):
    """{(knoopnaam, materiaal): [driehoekspunten]} in modelassen (x oost, y omhoog, z noord).

    Met photo=True vervallen de platte vlakken (terrein, wegen) en de spoorstaven: die staan al
    op de luchtfoto. Alles met hoogte (perrons, overkappingen, viaducten, bouwwerken, bomen) blijft."""
    groups = {}

    def add(name, mat, pts):
        groups.setdefault((name, mat), []).extend(pts)

    def flat_polygon(name, mat, rings, y):
        local = [clip([(x-cx, yy-cy) for x, yy, *_ in ring], half) for ring in rings]
        local = [r for r in local if len(r) >= 3]
        if not local:
            return
        rings3 = [[(x, y, z) for x, z in r] for r in local]
        for tri in triangulate(rings3):
            add(name, mat, tri)

    def prism(name, mat, rings, base, top, underside=False):
        """Extrusie van een vlak: bovenkant, zijwanden en eventueel onderkant."""
        local = [clip([(x-cx, yy-cy) for x, yy, *_ in ring], half) for ring in rings]
        local = [r for r in local if len(r) >= 3]
        if not local:
            return
        for y in ((top, base) if underside else (top,)):
            for tri in triangulate([[(x, y, z) for x, z in r] for r in local]):
                add(name, mat, tri)
        for r in local:
            for i in range(len(r)):
                (x1, z1), (x2, z2) = r[i-1], r[i]
                if abs(x1-x2) < 1e-6 and abs(z1-z2) < 1e-6:
                    continue
                if abs(x1) >= half-1e-6 and abs(x1-x2) < 1e-6 or abs(z1) >= half-1e-6 and abs(z1-z2) < 1e-6:
                    continue  # geen wand langs de afsnijrand van het gebied
                add(name, mat, [(x1, base, z1), (x2, base, z2), (x2, top, z2),
                                (x1, base, z1), (x2, top, z2), (x1, top, z1)])

    def slab(name, mat, x, z, w, d, base, top, angle=0.0):
        c, s = math.cos(angle), math.sin(angle)
        corners = [(x+c*u-s*v, z+s*u+c*v) for u, v in ((-w/2, -d/2), (w/2, -d/2), (w/2, d/2), (-w/2, d/2))]
        lo = [(a, base, b) for a, b in corners]
        hi = [(a, top, b) for a, b in corners]
        add(name, mat, [hi[0], hi[1], hi[2], hi[0], hi[2], hi[3]])
        for i in range(4):
            j = (i+1) % 4
            add(name, mat, [lo[i], lo[j], hi[j], lo[i], hi[j], hi[i]])

    for col in () if photo else ("begroeidterreindeel", "onbegroeidterreindeel", "waterdeel", "ondersteunendwegdeel"):
        for f in data.get(col, []):
            p = f["properties"]
            mat = terrain_material(col, p)
            for rings in polygons(f["geometry"]):
                flat_polygon("Terrain_bgt_"+col, mat, rings, FLAT)
    for f in data.get("wegdeel", []):
        p = f["properties"]
        level = p.get("relatieve_hoogteligging") or 0
        for rings in polygons(f["geometry"]):
            if level > 0:
                flat_polygon("Viaducten", "beton", rings, BRIDGE*level)
            elif not photo:
                flat_polygon("Terrain_bgt_wegen", road_material(p), rings, ROAD)
    for f in data.get("overbruggingsdeel", []):
        if (f["properties"].get("relatieve_hoogteligging") or 0) > 0:
            for rings in polygons(f["geometry"]):
                flat_polygon("Viaducten", "beton", rings, BRIDGE-.2)
    for f in data.get("kunstwerkdeel_vlak", []):
        if (f["properties"].get("type") or f["properties"].get("bgt_type")) == "perron":
            for rings in polygons(f["geometry"]):
                prism("Terrain_bgt_perrons", "perron", rings, 0, PLATFORM)
    for f in data.get("overigbouwwerk", []):
        kind = f["properties"].get("type") or f["properties"].get("bgt_type")
        for rings in polygons(f["geometry"]):
            if kind == "overkapping":
                prism("Overkappingen", "overkapping", rings, *CANOPY, underside=True)
            else:
                prism("Overige_bouwwerken", "beton", rings, 0, SHED)
    for f in [] if photo else data.get("spoor", []):
        g = f["geometry"]
        lines = [g["coordinates"]] if g["type"] == "LineString" else g.get("coordinates", [])
        for line in lines:
            pts = [(x-cx, y-cy) for x, y, *_ in line]
            for (x1, z1), (x2, z2) in zip(pts, pts[1:]):
                mx, mz = (x1+x2)/2, (z1+z2)/2
                length = math.hypot(x2-x1, z2-z1)
                if length < .05 or abs(mx) > half or abs(mz) > half:
                    continue
                # BGT-spoor is de as van één spoorstaaf; teken een smalle stalen staaf.
                slab("Terrain_bgt_spoor", "staal", mx, mz, length+.05, .12, ROAD, RAIL,
                     math.atan2(z2-z1, x2-x1))
    for f in data.get("vegetatieobject_punt", []):
        if f["properties"].get("plus_type") not in (None, "boom"):
            continue
        x, y = f["geometry"]["coordinates"][:2]
        x, z = x-cx, y-cy
        if abs(x) > half-1 or abs(z) > half-1:
            continue
        h = 7+(abs(hash((round(x), round(z)))) % 50)/10  # 7-12 m, vast per plek
        slab("Bomen", "stam", x, z, .45, .45, 0, h*.45)
        r = h*.28
        ring = [(x+r*math.cos(i*math.pi/4), h*.62, z+r*math.sin(i*math.pi/4)) for i in range(8)]
        for i, a in enumerate(ring):
            b = ring[(i+1) % 8]
            add("Bomen", "kroon", [a, b, (x, h, z), (x, h*.38, z), b, a])
    return groups
