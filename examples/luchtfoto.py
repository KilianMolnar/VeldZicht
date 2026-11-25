"""Luchtfoto (PDOK Beeldmateriaal Nederland, CC BY 4.0) als textuur op grond en daken.

De foto wordt van bovenaf geprojecteerd: u loopt van west naar oost, v van noord naar zuid.
Alleen vlakken die naar boven wijzen krijgen de foto; gevels blijven effen, want een
luchtfoto bevat geen gevelinformatie.
"""
from urllib.parse import urlencode
from urllib.request import Request, urlopen

WMS = "https://service.pdok.nl/hwh/luchtfotorgb/wms/v1_0"
LAYER = "Actueel_orthoHR"
CREDIT = "Luchtfoto: Beeldmateriaal Nederland via PDOK (CC BY 4.0)"
MATERIAL = "luchtfoto"
GROUND = .12  # boven het eigen grondvlak van Veldzicht (0), tegen z-fighting
# Knopen waarvan de bovenkant de foto krijgt. Bomen, gevels en spoorstaven niet.
TOP_TEXTURED = ("Gebouwen_daken", "Gebouwen_glasdaken", "Terrain_bgt_perrons", "Overkappingen",
                "Viaducten", "Overige_bouwwerken")


def fetch(cx, cy, half, pixels=2048):
    """JPEG van het vierkant rond (cx, cy) in RD. PDOK staat maximaal 2500 px per zijde toe."""
    if not 256 <= pixels <= 2500:
        raise ValueError("Kies 256-2500 pixels voor de luchtfoto.")
    query = urlencode({"service": "WMS", "version": "1.3.0", "request": "GetMap", "layers": LAYER,
                       "styles": "", "crs": "EPSG:28992", "format": "image/jpeg",
                       "bbox": f"{cx-half},{cy-half},{cx+half},{cy+half}", "width": pixels, "height": pixels})
    with urlopen(Request(f"{WMS}?{query}", headers={"User-Agent": "Veldzicht-importgenerator"}), timeout=120) as r:
        data, kind = r.read(), r.headers.get("Content-Type", "")
    if not kind.startswith("image/jpeg") or data[:2] != b"\xff\xd8":
        raise ConnectionError(f"PDOK gaf geen JPEG terug ({kind}): {data[:200]!r}")
    return data


def ground(half):
    """Eén vlak over het hele vierkant; draagt de foto en telt als maaiveld (naam begint met Terrain)."""
    a, b, c, d = (-half, GROUND, -half), (half, GROUND, -half), (half, GROUND, half), (-half, GROUND, half)
    return {("Terrain_luchtfoto", MATERIAL): [a, b, c, a, c, d]}


def drape(groups):
    """Verplaats naar boven wijzende driehoeken van TOP_TEXTURED-knopen naar het fotomateriaal."""
    out = {}
    for (name, mat), pts in groups.items():
        if name not in TOP_TEXTURED:
            out.setdefault((name, mat), []).extend(pts)
            continue
        for t in range(0, len(pts), 3):
            a, b, c = pts[t:t+3]
            ux, uy, uz = b[0]-a[0], b[1]-a[1], b[2]-a[2]
            vx, vy, vz = c[0]-a[0], c[1]-a[1], c[2]-a[2]
            nx, ny, nz = uy*vz-uz*vy, uz*vx-ux*vz, ux*vy-uy*vx
            length = (nx*nx+ny*ny+nz*nz)**.5 or 1
            # Oriëntatie van de driehoek is niet betrouwbaar (gespiegelde assen), dus |ny|.
            key = (name, MATERIAL) if abs(ny)/length > .35 else (name, mat)
            out.setdefault(key, []).extend((a, b, c))
    return out


def uv(point, half):
    x, _, z = point
    return (x+half)/(2*half), (half-z)/(2*half)
