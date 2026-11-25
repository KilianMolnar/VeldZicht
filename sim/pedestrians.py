"""Fictieve voetgangers. Doelkeuze kent uitsluitend lokale voetgangers en terrein."""
from collections import Counter, defaultdict, deque
from dataclasses import dataclass, field
from math import atan2, ceil, cos, floor, hypot, pi, sin, sqrt
from random import Random

from .physics import DT
from .world import SpatialIndex

PROFILES = ('deceased', 'injured', 'healthy', 'shelter')


@dataclass
class Walker:
    id: int
    profile: str
    x: float
    z: float
    heading: float
    radius: float = .20
    speed: float = 0
    reserve: float = 0
    distance: float = 0
    target: tuple | None = None
    decide_at: float = 0
    trace: deque = field(default_factory=lambda: deque(maxlen=32))


class Neighbours:
    def __init__(self):
        self.cells = defaultdict(dict)

    def key(self, x, z):
        return floor(x/4), floor(z/4)

    def insert(self, p):
        self.cells[self.key(p.x,p.z)][p.id] = p

    def near(self, x, z, r):
        a,b = self.key(x-r,z-r)
        c,d = self.key(x+r,z+r)
        for col in range(a,c+1):
            for row in range(b,d+1):
                yield from self.cells.get((col,row), {}).values()


class Crowd:
    def __init__(self, world, config):
        self.world, self.config = world, config
        self.rng = Random(config['seed'] ^ 0xDA71)
        self.grid = Neighbours()
        self.walkers = []
        self.dynamic = config['person_dynamics']=='dynamic'
        self.clearance_cache = {}
        self.totals = Counter()
        self.counts = Counter()
        ids = list(world.victims)
        self.rng.shuffle(ids)
        weights = [config['weight_'+name] for name in PROFILES]
        if not sum(weights):
            raise ValueError('Geef minstens één persoonsprofiel een positief gewicht.')
        # Preserve the original clinical cues in the default status scenarios.
        legacy = weights == [1,1,.75,.25] and 'health' in world.victims[ids[0]]
        ends = [round(len(ids)*sum(weights[:i])/sum(weights)) for i in range(1,5)]
        for j,idx in enumerate(ids):
            truth = world.victims[idx]
            profile = next(name for end,name in zip(ends, PROFILES) if j<end)
            if legacy:
                profile = {'levend':'shelter' if j%4==0 else 'healthy','gewond':'injured','overleden':'deceased'}[truth['health']]
            elif 'health' in truth:
                health = {'injured':'gewond','deceased':'overleden'}.get(profile,'levend')
                truth.update(health=health,features=dict(movement=health=='levend',posture='standing' if health=='levend' else 'lying',
                    injury_marker=health=='gewond',exercise_death_marker=health=='overleden' and idx%5!=0))
            p = Walker(idx,profile,truth['x'],truth['z'],self.rng.uniform(-pi,pi))
            # Preserve historical spawn coordinates, including very close pairs.
            for n in self.grid.near(p.x,p.z,1):
                radius = hypot(n.x-p.x,n.z-p.z)*.49
                n.radius = min(n.radius,radius)
                p.radius = min(p.radius,radius)
            self.grid.insert(p)
            self.walkers.append(p)
            self.counts[profile] += 1
            p.trace.append((p.x,p.z))
        self.walkers.sort(key=lambda p:p.id)
        self.rally = (world.public['base']['x'],world.public['base']['z'])
        self.shelter = min(world.cells.values(),key=lambda pt:hypot(pt[0]-self.rally[0]-12,pt[1]-self.rally[1]-8))

    def terrain_gap(self,x,z):
        # Lower bound on clearance over a cached 0.5 m tile (distance is 1-Lipschitz).
        key = floor(x*2),floor(z*2)
        if key in self.clearance_cache:
            return self.clearance_cache[key]
        cx,cz=(key[0]+.5)/2,(key[1]+.5)/2
        w=self.world
        gap=min(4,w.size/2-abs(cx),w.size/2-abs(cz))
        for o in w.index.near(cx-5,cz-5,cx+5,cz+5):
            a,b=o.local(cx,cz)
            gap=min(gap,hypot(max(0,abs(a)-o.hw),max(0,abs(b)-o.hd)))
        for o in w.closed:
            gap=min(gap,hypot(max(0,abs(cx-o['x'])-o['w']/2),max(0,abs(cz-o['z'])-o['d']/2)))
        if w.surface or w.terrain:
            pitch=w.size/60
            col,row=floor(cx/pitch+30),floor(cz/pitch+30)
            span=ceil(5/pitch)
            for i in range(max(0,col-span),min(60,col+span+1)):
                for j in range(max(0,row-span),min(60,row+span+1)):
                    k=j*60+i
                    if (w.surface and w.surface[k]>0) or (w.terrain and abs(w.terrain[k]-w.ground(cx,cz))>1.2):
                        gap=min(gap,hypot(max(0,abs(cx-(i-29.5)*pitch)-pitch/2),max(0,abs(cz-(j-29.5)*pitch)-pitch/2)))
        result=max(0,gap-.354)
        self.clearance_cache[key]=result
        return result

    def choose(self,p,t):
        c=self.config
        p.decide_at=t+c['decision_interval']*(1+self.rng.random()*.25)
        injured=p.profile=='injured'
        rest=c['rest_chance']/100*(1 if injured else .12)
        if self.rng.random()<rest:
            p.target=None
            return
        if injured and p.target and hypot(p.target[0]-p.x,p.target[1]-p.z)>.5 and self.rng.random()>.10:
            return
        goal=self.shelter if p.profile=='shelter' else self.rally
        best=-float('inf')
        chosen=None
        for _ in range(8):
            angle=p.heading+self.rng.uniform(-pi,pi)
            length=self.rng.uniform(1.0,4 if injured else 10)
            x,z=p.x+sin(angle)*length,p.z+cos(angle)*length
            steps=ceil(length/.6)
            if any(self.terrain_gap(p.x+(x-p.x)*i/steps,p.z+(z-p.z)*i/steps)<p.radius+.32 for i in range(1,steps+1)):
                continue
            radius=c['social_radius']
            neighbours=sum(1 for n in self.grid.near(x,z,radius) if n.id!=p.id and hypot(n.x-x,n.z-z)<radius)
            progress=hypot(goal[0]-p.x,goal[1]-p.z)-hypot(goal[0]-x,goal[1]-z)
            weight=c['shelter_preference']/100 if p.profile=='shelter' else .55
            score=weight*progress+.45*cos(angle-p.heading)-.15*length+.18*min(neighbours,3)
            score-=abs(self.world.ground(x,z)-self.world.ground(p.x,p.z))
            score+=self.rng.uniform(-.4,.4)*c['motion_noise']/100
            if score>best:
                best,chosen=score,(x,z)
        p.target=chosen

    def advance(self,t):
        if not self.dynamic:return
        for p in self.walkers:
            if p.profile=='deceased':continue
            if t>=p.decide_at:self.choose(p,t)
            self.move(p,t)
        if int(t)==t:
            index=SpatialIndex()
            for p in self.walkers:
                v=self.world.victims[p.id]
                v.update(x=p.x,z=p.z,y=self.world.ground(p.x,p.z))
                index.add((p.id,p.x,p.z),p.x,p.z,p.x,p.z)
                if p.trace[-1]!=(p.x,p.z):p.trace.append((p.x,p.z))
            self.world.person_index=index

    def move(self,p,t):
        injured=p.profile=='injured'
        vmax=self.config['crawl_speed' if injured else 'walk_speed']
        accel=.45 if injured else 1.4
        turn=.8 if injured else 1.6
        tx,tz=p.target or (p.x,p.z)
        dx,dz=tx-p.x,tz-p.z
        distance=hypot(dx,dz)
        if p.target and distance<.45:
            p.target=None
            p.decide_at=max(p.decide_at,t+2)
        speed=min(vmax,distance/.8) if p.target else 0
        ux,uz=sin(p.heading),cos(p.heading)
        fx=(speed*dx/max(.01,distance)-p.speed*ux)/.8
        fz=(speed*dz/max(.01,distance)-p.speed*uz)/.8
        gap=self.terrain_gap(p.x,p.z)-p.radius
        if gap<1.3:
            fx+=self.terrain_gap(p.x+.5,p.z)-self.terrain_gap(p.x-.5,p.z)
            fz+=self.terrain_gap(p.x,p.z+.5)-self.terrain_gap(p.x,p.z-.5)
        for n in self.grid.near(p.x,p.z,8):
            if n.id==p.id:continue
            sx,sz=p.x-n.x,p.z-n.z
            sep=hypot(sx,sz)
            free=max(0,sep-p.radius-n.radius)
            gap=min(gap,free-n.reserve)
            if sep and free<1:
                fx+=(1-free)*sx/sep
                fz+=(1-free)*sz/sep
        noise=self.config['motion_noise']*.001
        lateral=self.rng.uniform(-noise,noise) if speed else 0
        vx=p.speed*ux+DT*(fx+lateral*uz)
        vz=p.speed*uz+DT*(fz-lateral*ux)
        desired=atan2(vx,vz)
        # Half of the acceleration budget for turning, half for changing speed.
        angle_limit=min(turn*DT,accel*.5*DT/max(.01,p.speed))
        delta=(desired-p.heading+pi)%(2*pi)-pi
        p.heading+=max(-angle_limit,min(angle_limit,delta))
        dv=accel*.5*DT
        speed=min(vmax,max(p.speed-dv,min(p.speed+dv,hypot(vx,vz)))) if p.target else max(0,p.speed-dv)
        # Reserve a disjoint stopping disc. The step plus the next disc must fit.
        # At least one legal alternative always remains: brake inside the old disc.
        braking=accel*.5
        cap=sqrt((braking*DT)**2+2*braking*max(0,gap))-braking*DT
        speed=max(0,p.speed-dv,min(speed,cap))
        p.reserve=speed*speed/(2*braking)
        old=self.grid.key(p.x,p.z)
        step=speed*DT
        p.speed=speed
        p.x+=sin(p.heading)*step
        p.z+=cos(p.heading)*step
        if old!=self.grid.key(p.x,p.z):
            del self.grid.cells[old][p.id]
            self.grid.insert(p)
        p.distance+=step
        self.totals[p.profile]+=step

    def truth(self):
        return [dict(self.world.victims[p.id],x=p.x,z=p.z,y=self.world.ground(p.x,p.z),
                     profile=p.profile,route=list(p.trace),target=p.target) for p in self.walkers]
