"""Statische scenariogeometrie, ruimtelijke index en afgeschermde doelverdeling."""
from collections import defaultdict
from math import cos, floor, sin, exp, hypot, ceil
from heapq import heappush, heappop
from .library import LOCATIONS, read
from random import Random

SIZE = 240
GRID = 24
BASE = {"x": -45, "z": 28}


class SpatialIndex:
    """Grove buckets begrenzen het aantal geometrie- en sensortests."""
    def __init__(self, cell=24):
        self.cell = cell
        self.buckets = defaultdict(list)

    def _keys(self, x0, z0, x1, z1):
        for i in range(floor(x0/self.cell), floor(x1/self.cell)+1):
            for j in range(floor(z0/self.cell), floor(z1/self.cell)+1):
                yield (i, j)

    def add(self, value, x0, z0, x1, z1):
        for key in self._keys(x0, z0, x1, z1):
            self.buckets[key].append(value)

    def near(self, x0, z0, x1, z1):
        return (v for key in self._keys(x0, z0, x1, z1) for v in self.buckets.get(key, ()))


class Obstacle:
    """Verticale georiënteerde doos, lokaal assenstelsel met lengte in z."""
    def __init__(self, x, z, w, d, h, angle=0):
        self.x, self.z, self.h = x, z, h
        self.hw, self.hd = w/2, d/2
        self.c, self.s = cos(angle), sin(angle)
        self.bx = abs(self.c)*self.hw + abs(self.s)*self.hd
        self.bz = abs(self.s)*self.hw + abs(self.c)*self.hd

    def local(self, x, z):
        dx, dz = x-self.x, z-self.z
        return self.c*dx-self.s*dz, self.s*dx+self.c*dz

    def contains(self, x, z, margin=0):
        a, b = self.local(x, z)
        return abs(a) < self.hw+margin and abs(b) < self.hd+margin

    def blocks(self, ax, az, ay, bx, bz, by):
        """Exact intervalsnijpunt van een 3D-lijnstuk en een obstakeldoos."""
        if min(ay, by) > self.h:
            return False
        a, b = self.local(ax, az)
        c, d = self.local(bx, bz)
        lo, hi = 0.0, 1.0
        for start, end, lower, upper in ((a, c, -self.hw, self.hw),
                                        (b, d, -self.hd, self.hd), (ay, by, 0, self.h)):
            delta = end-start
            if abs(delta) < 1e-9:
                if not lower <= start <= upper:
                    return False
            else:
                u, v = (lower-start)/delta, (upper-start)/delta
                if u > v:
                    u, v = v, u
                lo, hi = max(lo, u), min(hi, v)
                if hi < lo:
                    return False
        return True


def sector_points(sector):
    x, z = sector["x"], sector["z"]
    a,b=.275*sector['w'],.35*sector['d']
    return [(x-a,z-b),(x-a,z+b),(x+a,z+b),(x+a,z-b)]


class World:
    def __init__(self, seed, count, fleet, config=None, imported=None):
        config=config or {}
        location=config.get('location','wijk')
        scenario=config.get('scenario','veldmeer')
        custom=imported if imported is not None else (None if location in LOCATIONS else read('locations',location))
        size=config.get('area',240)
        self.size=size
        self.closed=[]
        self.terrain=[]
        self.surface=[]
        rng = Random(seed)
        roads = ([dict(x=x,z=0,w=9,d=SIZE) for x in (-75,75)] +
                 [dict(x=0,z=z,w=SIZE,d=7 if abs(z)>100 else 8) for z in (-104,-44,44,104)])
        buildings = []
        for z in (-89,-60,0,59,88):
            for x in (-105,-55,-27,0,27,55,105):
                if z == 0 and abs(x) < 90:
                    continue
                kind = "flat" if rng.random() < .18 else "house"
                buildings.append(dict(x=x+rng.randint(-3,3), z=z+rng.randint(-2,2), w=rng.randint(10,18),
                                      d=rng.randint(9,15), h=rng.randint(12,17) if kind == "flat" else rng.randint(6,10),
                                      style=rng.randrange(6), kind=kind))
        debris = [dict(x=x, z=z, w=w, d=d, h=h) for x,z,w,d,h in
                  ((-9,-20,3,4,2.5),(21,11,3,5,2),(-17,9,4,3,1.8),(11,-14,3,5,2.3))]
        sectors = [dict(id=f"{'ABCDEF'[r]}{c+1}", x=-100+c*40,z=-100+r*40,w=40,d=40)
                   for r in range(6) for c in range(6)]
        pads = [dict(x=BASE["x"]+(i%6-2.5)*3.5, z=BASE["z"]+(i//6-2)*3.5) for i in range(fleet)]
        wreck = dict(x=0,z=0,heading=.58,length=35,span=30)
        factor=size/SIZE
        for o in buildings+roads+sectors+debris:
            for k in ('x','z','w','d'): o[k]*=factor
        base={k:v*factor for k,v in BASE.items()}
        if location=='centrum':
            for b in buildings: b.update(kind='flat',h=rng.randint(28,68))
        if location=='bergen':
            roads=[]; buildings=[]
            self.terrain=[round(38*exp(-((x-45)**2+(z-32)**2)/1100)+29*exp(-((x+53)**2+(z+51)**2)/1350),2)
                          for j in range(60) for i in range(60)
                          for x,z in [(((i+.5)/60-.5)*240,((j+.5)/60-.5)*240)]]
        if custom:
            settings=custom['settings']
            if size!=settings['size']:raise ValueError('Gebruik de zoekgebiedmaat van de opgeslagen import.')
            roads=[];buildings=[];debris=[]
            base=dict(x=settings['baseX'],z=settings['baseZ'])
            wreck.update(x=settings['wreckX'],z=settings['wreckZ'])
            self.terrain=custom['terrain'];self.surface=custom['surface']
            for zone in custom['zones']:
                (self.closed if zone['kind']=='closed' else buildings).append(dict(zone))
        self.exclusions=[Obstacle(o['x'],o['z'],o['w']+2.4,o['d']+2.4,1) for o in self.closed]
        if scenario in ('front','oorlog','aanslag','helikopter'):
            debris=[]
            layout={'oorlog':[(-10,-8,9,5,3),(8,7,6,4,2)],'front':[(i,0,9,2,2) for i in (-20,-7,7,20)],
                    'aanslag':[(-6,-4,4,8,2),(8,4,3,6,1.5)],'helikopter':[(-7,-7,3,2,2),(5,3,2,3,1)]}
            debris=[dict(x=wreck['x']+x,z=wreck['z']+z,w=w,d=d,h=h) for x,z,w,d,h in layout[scenario]]
        pads=[dict(x=base['x']+(i%6-2.5)*3.5,z=base['z']+(i//6-2)*3.5) for i in range(fleet)]
        for pad in pads:pad['y']=self.ground(pad['x'],pad['z'])
        wreck['y']=self.ground(wreck['x'],wreck['z'])
        self.public = dict(location=location,location_name=custom['name'] if custom else LOCATIONS[location],scenario=scenario,
                           terrain=self.terrain,surface=self.surface,closed=self.closed,credit=custom['credit'] if custom else '',
                           asset=location if custom else None,size=size, grid=GRID, base=base, pads=pads, buildings=buildings, roads=roads,
                           debris=debris, sectors=sectors, wreck=wreck)
        if custom and hypot(base['x']-wreck['x'],base['z']-wreck['z'])<22:raise ValueError('Plaats basis en incident minimaal 22 m uit elkaar.')
        self.sectors = {s["id"]:s for s in sectors}
        self.index = SpatialIndex()
        for b in buildings+debris:b['ground']=self.ground(b['x'],b['z'])
        obstacles = [Obstacle(b["x"], b["z"], b["w"], b["d"], b["h"]+b['ground']) for b in buildings+debris]
        if scenario in ('veldmeer','rookfront','helikopter'):
            wx,wz=wreck['x'],wreck['z']
            length=12 if scenario=='helikopter' else 30
            obstacles.append(Obstacle(wx,wz,4.5,length,wreck['y']+3.7,.58))
            if length==30:obstacles.append(Obstacle(wx,wz,28,3.8,wreck['y']+1.8,.58))
        for o in obstacles:
            self.index.add(o,o.x-o.bx,o.z-o.bz,o.x+o.bx,o.z+o.bz)
        if custom and any(self.solid(p['x'],p['z'],1) or self.forbidden(p['x'],p['z'],1) for p in pads):
            raise ValueError('Startplaatsen overlappen obstakels. Verplaats de basis.')
        if custom and (self.layer(self.surface,wreck['x'],wreck['z']) or self.forbidden(wreck['x'],wreck['z']) or any(abs(wreck['x']-b['x'])<b['w']/2+2 and abs(wreck['z']-b['z'])<b['d']/2+2 for b in buildings)):
            raise ValueError('Kies een vrije scenariopositie.')
        self.cells = {}
        self.cell_points = {}   # per cel: zoekpunt + vrije plek nabij elke hoek (voor zoekinspanning)
        self.cell_index = SpatialIndex()
        self.terrain_index = SpatialIndex()
        for row in range(GRID):
            for col in range(GRID):
                x, z = (-.5+(col+.5)/GRID)*size,(-.5+(row+.5)/GRID)*size
                self.terrain_index.add((row*GRID+col,x,z),x,z,x,z)
                # Een cel is zoekbaar zodra er ergens vrije grond in ligt, niet alleen in het midden:
                # in een binnenstad staat het midden vaak op een dak terwijl de straat ernaast vrij is.
                # Het zoekpunt is het vrije punt het dichtst bij het midden.
                step = size/GRID
                free = [(x+u*step, z+v*step) for u in (0,-.2,.2,-.4,.4) for v in (0,-.2,.2,-.4,.4)
                        if not self.solid(x+u*step, z+v*step) and not self.forbidden(x+u*step, z+v*step)]
                if free:
                    idx = row*GRID+col
                    px, pz = min(free, key=lambda p: ((p[0]-x)**2+(p[1]-z)**2, p))
                    self.cells[idx] = (px,pz)
                    self.cell_index.add((idx,px,pz),px,pz,px,pz)
                    # Een persoon kan overal in de cel liggen; daarom ook de vrije plek het dichtst
                    # bij elke hoek, zodat zoekinspanning niet alleen op het zoekpunt wordt geschat.
                    points = [(px,pz)]
                    for su, sv in ((-1,-1),(1,-1),(-1,1),(1,1)):
                        corner = [p for p in free if (p[0]-x)*su > 0 and (p[1]-z)*sv > 0]
                        if corner:
                            q = max(corner, key=lambda p: ((p[0]-x)*su+(p[1]-z)*sv, p))
                            if q not in points:points.append(q)
                    self.cell_points[idx] = points
        if not self.cells:raise ValueError('Het zoekgebied bevat geen vrije grond.')
        self.public['relief']=[round(self.height(((i%GRID+.5)/GRID-.5)*size,((i//GRID+.5)/GRID-.5)*size),2) for i in range(GRID*GRID)]
        self.public["searchable_cells"] = sorted(self.cells)
        self.victims = {}
        self.person_index = SpatialIndex()
        people_rng = Random(seed ^ 0x49F1163)
        tries=0
        while len(self.victims) < count:
            tries+=1
            if tries>count*120:raise ValueError('Onvoldoende vrije ruimte voor personen.')
            if people_rng.random() < .40:
                x, z = people_rng.gauss(wreck['x']+factor,34*factor), people_rng.gauss(wreck['z']-2*factor,31*factor)
            else:
                x, z = people_rng.uniform(1-size/2,size/2-1), people_rng.uniform(1-size/2,size/2-1)
            x, z = round(x,2), round(z,2)
            if max(abs(x),abs(z)) > size/2-1 or self.solid(x,z,.45) or self.forbidden(x,z) or (abs(x-base['x'])<12 and abs(z-base['z'])<10):
                continue
            i = len(self.victims)+1
            self.victims[i] = {"id":i,"x":x,"z":z}
            self.victims[i]['y']=self.ground(x,z)
            if scenario in ('front','oorlog','aanslag'):
                self.victims[i]['health']=('levend','gewond','overleden')[i%3]
                # Synthetic, observable exercise cues, separate from the hidden health label.
                # Missing cues deliberately leave some cases undecidable.
                self.victims[i]['features']=dict(movement=i%3==0,posture='standing' if i%3==0 else 'lying',
                    injury_marker=i%3==1,exercise_death_marker=i%3==2 and i%5!=0)
                if scenario!='aanslag':self.victims[i]['side']=('eigen','tegenpartij','burger','onbekend')[(i//3)%4]
            self.person_index.add((i,x,z),x,z,x,z)

    def scan(self,config,d):
        from .physics import effective_sensor
        if d.y-self.ground(d.x,d.z)<4:return
        radius,_=effective_sensor(config,d.x,d.z,self.public['wreck'])
        size=self.size
        for row in range(max(0,int((d.z-radius)/size*GRID+GRID/2)),min(GRID,int((d.z+radius)/size*GRID+GRID/2)+1)):
            for col in range(max(0,int((d.x-radius)/size*GRID+GRID/2)),min(GRID,int((d.x+radius)/size*GRID+GRID/2)+1)):
                x=((col+.5)/GRID-.5)*size;z=((row+.5)/GRID-.5)*size
                top=self.height(x,z)+.8
                if (x-d.x)**2+(z-d.z)**2+(top-d.y)**2<=radius**2 and self.visible(d.x,d.y,d.z,x,z,top-self.ground(x,z)):
                    yield row*GRID+col

    def layer(self,grid,x,z):
        if not grid:return 0
        i=max(0,min(59,int((x/self.size+.5)*60)))
        j=max(0,min(59,int((z/self.size+.5)*60)))
        return grid[j*60+i]

    def ground(self,x,z):
        return self.layer(getattr(self,'terrain',[]),x,z)

    def forbidden(self,x,z,margin=0):
        return any(abs(x-o['x'])<=o['w']/2+margin and abs(z-o['z'])<=o['d']/2+margin for o in self.closed)

    def next_leg(self,x,z,tx,tz):
        """Find a horizontal detour around full-height exclusion zones."""
        if not self.closed:return tx,tz
        def clear(a,b):
            return not any(o.blocks(a[0],a[1],0,b[0],b[1],0) for o in self.exclusions)
        start,end=(x,z),(tx,tz)
        if clear(start,end):return end
        corners=[]
        for o in self.closed:
            for dx in (-1,1):
                for dz in (-1,1):
                    p=(o['x']+dx*(o['w']/2+3),o['z']+dz*(o['d']/2+3))
                    if max(map(abs,p))<self.size/2-1 and not self.forbidden(*p,1.2):corners.append(p)
        queue=[(0,start,None)];visited=set()
        while queue:
            dist,a,first=heappop(queue)
            if a in visited:continue
            visited.add(a)
            if a==end:return first or end
            for b in [end,*corners]:
                if b not in visited and clear(a,b):
                    heappush(queue,(dist+hypot(a[0]-b[0],a[1]-b[1]),b,first or b))
        return start

    def height(self,x,z,margin=0):
        return max(self.ground(x,z),self.solid(x,z,margin))

    def solid(self, x, z, margin=0):
        candidates = self.index.near(x-margin,z-margin,x+margin,z+margin)
        return max(self.layer(self.surface,x,z),max((o.h for o in candidates if o.contains(x,z,margin)), default=0))

    def visible(self, x, y, z, tx, tz, target_height=0.8):
        if getattr(self,'terrain',[]) or getattr(self,'surface',[]):
            target_height+=self.ground(tx,tz)
            steps=max(1,ceil(hypot(tx-x,tz-z)/(self.size/120)))
            for n in range(1,steps+1):
                u=n/steps; xx=x+(tx-x)*u; zz=z+(tz-z)*u
                if max(self.ground(xx,zz),self.layer(self.surface,xx,zz))>=y+(target_height-y)*u:return False
        obstacles = self.index.near(min(x,tx),min(z,tz),max(x,tx),max(z,tz))
        return not any(o.blocks(x,z,y,tx,tz,target_height) for o in obstacles)
