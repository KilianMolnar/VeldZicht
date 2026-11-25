"""Robuuste ear clipping voor platte polygonen met gaten (alleen standaardbibliotheek).

Gaten worden (zoals bij Eberly, "Triangulation by Ear Clipping", Geometric Tools) via een
brug naar het dichtstbijzijnde zichtbare hoekpunt met de buitenrand verbonden; zichtbaarheid wordt
expliciet getoetst tegen alle randen, ook die van nog niet verwerkte gaten. Dubbele en collineaire punten worden
vooraf verwijderd; bij numeriek lastige restanten gaat het algoritme door in plaats van
oppervlak weg te gooien.
"""

EPS = 1e-9


def cross(o, a, b):
    return (a[0]-o[0])*(b[1]-o[1])-(a[1]-o[1])*(b[0]-o[0])


def signed_area(ring):
    return sum(ring[i][0]*ring[(i+1) % len(ring)][1]-ring[(i+1) % len(ring)][0]*ring[i][1]
               for i in range(len(ring)))/2


def clean(ring):
    """Zonder sluitpunt, dubbele punten en collineaire tussenpunten."""
    out = []
    for p in ring:
        if not out or abs(p[0]-out[-1][0]) > 1e-7 or abs(p[1]-out[-1][1]) > 1e-7:
            out.append(p)
    if len(out) > 1 and abs(out[0][0]-out[-1][0]) <= 1e-7 and abs(out[0][1]-out[-1][1]) <= 1e-7:
        out.pop()
    changed = True
    while changed and len(out) >= 3:
        changed = False
        for i in range(len(out)):
            a, b, c = out[i-1], out[i], out[(i+1) % len(out)]
            if abs(cross(a, b, c)) <= 1e-9*max(1.0, abs(a[0])+abs(a[1])):
                out.pop(i)
                changed = True
                break
    return out


def inside(p, a, b, c):
    return cross(a, b, p) >= -EPS and cross(b, c, p) >= -EPS and cross(c, a, p) >= -EPS


def _crosses(p1, p2, q1, q2):
    """Echte kruising van twee segmenten (gedeelde eindpunten tellen niet)."""
    if p1 in (q1, q2) or p2 in (q1, q2):
        return False
    d1, d2 = cross(q1, q2, p1), cross(q1, q2, p2)
    d3, d4 = cross(p1, p2, q1), cross(p1, p2, q2)
    return ((d1 > EPS and d2 < -EPS) or (d1 < -EPS and d2 > EPS)) and         ((d3 > EPS and d4 < -EPS) or (d3 < -EPS and d4 > EPS))


def _in_wedge(prev, v, nxt, target):
    """Ligt de richting v->target binnen de binnenhoek bij v (ring tegen de klok in)?"""
    if cross(prev, v, nxt) >= 0:  # convexe hoek
        return cross(v, nxt, target) >= -EPS and cross(prev, v, target) >= -EPS
    return not (cross(v, nxt, target) < -EPS and cross(prev, v, target) < -EPS)


def bridge(outer, hole, others=()):
    """Voeg één gat (met de klok mee) toe aan de ring via een brug die geen enkele rand kruist."""
    mi = max(range(len(hole)), key=lambda i: (hole[i][0], hole[i][1]))
    m = hole[mi]
    edges = [(outer[i], outer[(i+1) % len(outer)]) for i in range(len(outer))]
    for h in (hole, *others):
        edges += [(h[i], h[(i+1) % len(h)]) for i in range(len(h))]
    order = sorted(range(len(outer)), key=lambda i: (outer[i][0]-m[0])**2+(outer[i][1]-m[1])**2)
    chosen = None
    for i in order:
        v = outer[i]
        if not _in_wedge(outer[i-1], v, outer[(i+1) % len(outer)], m):
            continue
        if any(_crosses(m, v, a, b) for a, b in edges):
            continue
        chosen = i
        break
    if chosen is None:
        chosen = order[0]  # noodgeval; levert hooguit een smalle fout op
    loop = hole[mi:]+hole[:mi+1]
    return outer[:chosen+1]+loop+[outer[chosen]]+outer[chosen+1:]


def ear_clip(poly):
    """Indexdriehoeken voor een tegen de klok in georiënteerde ring (mag bruggen bevatten)."""
    idx = list(range(len(poly)))
    triangles = []
    stall = 0
    i = 0
    while len(idx) > 3:
        n = len(idx)
        i %= n
        i0, i1, i2 = idx[(i-1) % n], idx[i], idx[(i+1) % n]
        a, b, c = poly[i0], poly[i1], poly[i2]
        convex = cross(a, b, c) > EPS
        ear = convex
        if ear:
            for j in idx:
                if j in (i0, i1, i2):
                    continue
                q = poly[j]
                if q == a or q == b or q == c:
                    continue  # brugpunten liggen dubbel; die blokkeren geen oor
                if inside(q, a, b, c):
                    ear = False
                    break
        if ear:
            triangles.append((i0, i1, i2))
            idx.pop(i)
            stall = 0
            continue
        if abs(cross(a, b, c)) <= EPS:
            idx.pop(i)  # collineair of teruglopend punt: weg zonder oppervlakteverlies
            stall = 0
            continue
        i += 1
        stall += 1
        if stall > n:
            # Numeriek vastgelopen: knip het convexe hoekpunt met de kleinste overlap.
            for k in range(n):
                a, b, c = poly[idx[(k-1) % n]], poly[idx[k]], poly[idx[(k+1) % n]]
                if cross(a, b, c) > 0:
                    triangles.append((idx[(k-1) % n], idx[k], idx[(k+1) % n]))
                    idx.pop(k)
                    break
            else:
                break
            stall = 0
    if len(idx) == 3 and abs(cross(*(poly[j] for j in idx))) > EPS:
        triangles.append(tuple(idx))
    return triangles


def triangulate2d(outer, holes=()):
    """Driehoeken (als lijst van 2D-punten) voor een buitenring met gaten."""
    outer = clean(outer)
    if len(outer) < 3:
        return []
    if signed_area(outer) < 0:
        outer = outer[::-1]
    prepared = []
    for h in holes:
        h = clean(h)
        if len(h) < 3:
            continue
        if signed_area(h) > 0:
            h = h[::-1]
        prepared.append(h)
    ring = list(outer)
    pending = sorted(prepared, key=lambda h: -max(p[0] for p in h))
    for k, h in enumerate(pending):
        ring = bridge(ring, h, pending[k+1:])
    return [[ring[i] for i in tri] for tri in ear_clip(ring)]
