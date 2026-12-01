"""Planners krijgen uitsluitend openbare kaart, eigen voortgang en radioberichten."""
from dataclasses import dataclass
from math import hypot

from .rules import score
from .world import sector_points


@dataclass(frozen=True)
class PlanningView:
    drone_id: int
    fleet_size: int
    x: float
    z: float
    sectors: dict
    own_done: frozenset
    shared_done: frozenset
    owners: dict
    shared_counts: dict


def fixed_lanes(view):
    for index, name in enumerate(view.sectors):
        if index % view.fleet_size == view.drone_id-1 and name not in view.own_done:
            return name, sector_points(view.sectors[name])
    return None


def cooperative(view,rule=None, rank=None):
    candidates = []
    for name, sector in view.sectors.items():
        if name in view.shared_done or name in view.own_done or name in view.owners:
            continue
        path = sector_points(sector)
        if hypot(path[-1][0]-view.x, path[-1][1]-view.z) < hypot(path[0][0]-view.x, path[0][1]-view.z):
            path.reverse()
        # Eén reeds bekeken grondcel staat gelijk aan vier extra meters aanvlucht.
        cost = hypot(path[0][0]-view.x, path[0][1]-view.z) + 4*view.shared_counts.get(name,0)
        if rank:
            cost = rank(hypot(path[0][0]-view.x, path[0][1]-view.z), view.shared_counts.get(name, 0))
        if rule:
            if 'path' in rule:
                path=[(sector['x']+px*sector['w'],sector['z']+pz*sector['d']) for px,pz in rule['path']]
            if rule['reverse']: path.reverse()
            cost=rule['distance']*hypot(path[0][0]-view.x,path[0][1]-view.z)+rule['seen']*view.shared_counts.get(name,0)
            if 'score' in rule:
                dx,dz=path[0][0]-view.x,path[0][1]-view.z
                cost=score(rule['score'],dict(dx=dx,dz=dz,drone=view.drone_id,afstand=hypot(dx,dz),dekking=view.shared_counts.get(name,0)))
        candidates.append((cost,name,path))
    if not candidates:
        return None
    _, name, path = min(candidates)
    return name, path
