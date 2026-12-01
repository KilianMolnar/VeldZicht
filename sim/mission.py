"""Gezaghebbende vaste-stapmissie. Geen klok, HTTP, threads of weergave in het model."""
from collections import Counter, deque
from copy import deepcopy
from dataclasses import dataclass, field
from math import hypot, isfinite, sqrt

from .config import PARAMETERS, configuration, validate
from .physics import DT, effective_sensor, move, reserve, sample, sensed
from .weather import capacity_factor, peak_wind
from .strategies import PlanningView, cooperative, fixed_lanes
from .world import GRID, World
from .library import read
from . import equipment, perception

from .pedestrians import Crowd, PROFILES
from .tracking import Tracking

MODEL_VERSION = "3.1.0"


NAZOEK = "nazoek"      # pseudo-sector voor de nazoekronde, telt niet als zoekvak
NAZOEK_BATCH = 6       # cellen per nazoekopdracht
NAZOEK_SPEED = 4.0     # m/s tijdens nazoek
NAZOEK_VISITS = 2      # hoe vaak een cel maximaal wordt nagezocht
POD_TARGET = .99       # gewenste geschatte detectiekans per cel
NAZOEK_MARGIN = 25     # s reserve voor stijgen, dalen en landen


@dataclass
class Drone:
    id: int
    x: float
    z: float
    home: tuple
    y: float = .45
    heading: float = 0
    vx: float = 0
    vy: float = 0
    vz: float = 0
    speed: float = 0
    airspeed: float = 0
    distance: float = 0
    battery: float = 100
    mode: str = "auto"
    task: str = "Gereed op de basis"
    sector: str | None = None
    route: deque = field(default_factory=deque)
    target: tuple | None = None
    external: tuple | None = None
    connected: bool = True
    outage_until: int = 0
    seen: set = field(default_factory=set)
    surveyed: set = field(default_factory=set)
    scan: set = field(default_factory=set)
    cells: set = field(default_factory=set)
    done: set = field(default_factory=set)
    pod: dict = field(default_factory=dict)         # geschatte detectiekans per grondcel
    cell_dwell: dict = field(default_factory=dict)  # aaneengesloten kijktijd per (sensor, cel)
    claim: list = field(default_factory=list)   # nazoekcellen in routevolgorde
    trail: deque = field(default_factory=lambda: deque(maxlen=80))
    loadout: dict = field(default_factory=dict)
    sensors: list = field(default_factory=list)
    active_sensor: str = 'front'
    observations: dict = field(default_factory=dict)
    knowledge: dict = field(default_factory=dict)
    dwell: dict = field(default_factory=dict)
    inspection: dict | None = None
    attempted: set = field(default_factory=set)
    sensor_visible: set = field(default_factory=set)
    sensor_hits: set = field(default_factory=set)
    energy_wh: float = 0


class Simulation:
    dt = DT
    model_version = MODEL_VERSION

    def __init__(self, config=None, imported=None, sector_rank=None, observation_seed=None):
        self.sector_rank = sector_rank
        self.config = configuration(config)
        self.observation_seed = self.config["seed"] if observation_seed is None else observation_seed
        self.config['fleet']=equipment.fleet(self.config.get('fleet'),self.config['drones'])
        self.initial_config = deepcopy(self.config)
        self._world = World(self.config["seed"], self.config["victims"], self.config['drones'], self.config, imported)
        self.crowd = Crowd(self._world, self.config)
        self.tracking = Tracking()
        self.drones = []
        for i, pad in enumerate(self._world.public["pads"], 1):
            d = Drone(i,pad["x"],pad["z"],(pad["x"],pad["z"]))
            d.y+=pad['y']
            d.loadout=deepcopy(self.config['fleet'][i-1])
            d.sensors=deepcopy(d.loadout['sensors'])
            d.active_sensor=d.sensors[0]['slot']
            d.trail.append((d.x,d.y,d.z))
            self.drones.append(d)
        self.status, self.reason = "ready", None
        self.tick = 0
        self.events, self.changes = [], []
        self.modified = False
        self.first = None
        self.local_seen, self.shared_seen = set(), set()
        self.shared_observations={}
        self.sensor_events=[]
        self.cell_visits, self.shared_cells = Counter(), set()
        self.shared_done, self.shared_counts = set(), Counter()
        self.nazoek_tried, self.nazoek_logged = Counter(), False
        self.owners, self.previous = {}, {}
        self.started = False
        self.aborted=False
        self.discovered=set();self.current=set()
        self.policy=read('algorithms',self.config['strategy']) if self.config['strategy'] not in ('baseline','cooperative') else None
        self.log(self.world()['location_name']+' geladen. De dronegroep staat klaar op de basis.')

    @property
    def time(self):
        return self.tick*DT

    def log(self, text):
        self.events.append(dict(time=self.time,text=text))

    def world(self):
        return self._world.public

    def truth(self):
        return dict(time=self.time, victims=self.crowd.truth())

    def drone(self, drone_id):
        if type(drone_id) is not int or not 1 <= drone_id <= len(self.drones):
            raise ValueError("Onbekend drone-ID.")
        return self.drones[drone_id-1]

    def _ensure_open(self):
        if self.status == "finished":
            raise ValueError("De missie is beëindigd. Reset de simulatie.")

    def _begin(self):
        if not self.started:
            self.started = True
            self.log("De basis verdeelt vrije zoeksectoren." if self.config["strategy"]=="cooperative"
                     else "De groep start met vooraf vastgelegde zoekbanen.")

    def start(self):
        self._ensure_open()
        self._begin()
        self.status = "running"

    def pause(self):
        if self.status == "running":
            self.status = "paused"

    def _change(self, kind, details):
        self.changes.append(dict(time=self.time,kind=kind,**details))
        self.modified = True

    def set_params(self, changes):
        self._ensure_open()
        validate(changes,live=True)
        applied = {k:v for k,v in changes.items() if self.config[k] != v}
        if not applied:
            return
        before = {k:self.config[k] for k in applied}
        self.config.update(applied)
        if self.started:
            self._change("parameters",dict(before=before,after=applied))
        else:
            self.initial_config.update(applied)
        edits = ", ".join(f"{PARAMETERS[k]['label']} {v} {PARAMETERS[k]['unit']}" for k,v in applied.items())
        self.log("Instellingen gewijzigd. " + edits + ".")

    def _vacate(self,d,why):
        d.inspection=None
        name = d.sector
        if name and d.connected and self.owners.get(name, (None,))[0] == d.id:
            self.owners.pop(name)
            self.previous[name] = (d.id, why)
        d.sector = None
        d.route.clear()
        d.claim = []

    def waypoint(self, drone_id, x, z, altitude):
        self._ensure_open()
        d = self.drone(drone_id)
        if d.mode not in ("auto","external") or not d.connected:
            raise ValueError("Drone niet beschikbaar voor een waypoint.")
        if any(type(v) not in (int,float) or (type(v) is float and not isfinite(v)) for v in (x,z,altitude)):
            raise ValueError("Waypointcoördinaten moeten eindige getallen zijn.")
        limit=self._world.size/2-1
        if self._world.forbidden(x,z,1) or not (-limit <= x <= limit and -limit <= z <= limit and 4 <= altitude <= 650):
            raise ValueError("Waypoint buiten het zoekgebied, in verboden luchtruimte of buiten 4–650 m hoogte.")
        if altitude <= self._world.height(x,z,1)+1:
            raise ValueError("Waypoint ligt in een obstakel of te dicht bij het dak.")
        self._vacate(d,"extern wordt aangestuurd")
        d.mode,d.task,d.external = "external","Extern waypoint",(x,altitude,z)
        d.target = d.external
        self._change("waypoint",dict(drone=d.id,x=x,z=z,altitude=altitude))
        self.log(f"Drone {d.id} volgt het externe waypoint en houdt daar positie.")

    def release(self, drone_id):
        self._ensure_open()
        d = self.drone(drone_id)
        if d.mode != "external" or not d.connected:
            raise ValueError("Drone heeft geen bereikbare externe besturing.")
        d.mode,d.external,d.target,d.task = "auto",None,None,"Wacht op zoektaak"
        self._change("release",dict(drone=d.id))
        self.log(f"Drone {d.id} is vrijgegeven aan de zoekstrategie.")

    def sensor(self,drone_id,data):
        self._ensure_open()
        d=self.drone(drone_id)
        if not d.connected or d.mode in ('landed','failed'):raise ValueError('Drone is niet bereikbaar of niet inzetbaar.')
        if not isinstance(data,dict) or set(data)-{'slot','enabled','yaw','tilt','select'}:raise ValueError('Gebruik slot, enabled, yaw, tilt en/of select.')
        s=next((s for s in d.sensors if s['slot']==data.get('slot')),None)
        if s is None:raise ValueError('Geen sensor op deze montageplaats.')
        candidate={**s,**{k:v for k,v in data.items() if k in ('enabled','yaw','tilt')}}
        equipment.validate({**d.loadout,'sensors':[candidate if r is s else r for r in d.sensors]},
                           {d.loadout['frame']:d.loadout['model']['frame']},d.loadout['model']['sensors'])
        if 'select' in data and type(data['select']) is not bool:raise ValueError('select moet true of false zijn.')
        before=deepcopy(s);s.update(candidate)
        s['visible_cells']=[]
        if data.get('select'):d.active_sensor=s['slot']
        d.dwell={k:v for k,v in d.dwell.items() if k[0]!=s['slot']}
        self._change('sensor',dict(drone=d.id,before=before,after=deepcopy(s),active_sensor=d.active_sensor))
        self.log(f"Drone {d.id}: {d.loadout['model']['sensors'][s['type']]['name']} {'actief' if s['enabled'] else 'uitgeschakeld'}, kijkrichting {s['yaw']}°, kanteling {s['tilt']}°.")

    def _return(self,d,reason):
        self._vacate(d,"terugkeert ("+reason+")")
        d.mode,d.external,d.task = "return",None,"Terug naar basis"
        self.log(f"Drone {d.id} keert terug wegens {reason}.")

    def abort(self):
        self._ensure_open()
        self.start()
        if not self.aborted:
            self.aborted=True
            self._change('abort',{})
            for d in self.drones:
                if d.mode in ('auto','external'):self._return(d,'afbreken door de gebruiker')

    def _radio(self, d, second, noise):
        BASE=self._world.public['base']
        cfg = self.config
        if noise and d.outage_until <= second and sample(cfg["seed"],second,d.id,0) < cfg["dropout"]/100:
            d.outage_until = second+4
        in_range = sqrt((d.x-BASE["x"])**2+(d.y-2)**2+(d.z-BASE["z"])**2) <= cfg["comm"]
        connected = in_range and second >= d.outage_until
        if connected != d.connected:
            if connected:
                pending = len(d.seen-self.shared_seen)
                self.log(f"Drone {d.id} heeft weer verbinding en deelt {pending} nog onbekende vondsten.")
            else:
                self.log(f"Drone {d.id} verliest verbinding en bewaart waarnemingen lokaal.")
        d.connected = connected

    def _broadcast(self,d):
        if not d.connected:
            return
        before = len(self.shared_seen)
        self.shared_seen.update(d.seen)
        perception.merge(self.shared_observations,d.observations)
        perception.merge(d.knowledge,self.shared_observations)
        after = len(self.shared_seen)
        if after > before and (before == 0 or after // 50 > before // 50):
            self.log(f"Drone {d.id} deelt {after-before} nieuwe vondsten. Samen zijn {after} personen bevestigd.")
        self.shared_done.update(d.done)
        for cell in d.cells-self.shared_cells:
            self.shared_counts[f"{'ABCDEF'[cell//GRID//4]}{cell%GRID//4+1}"] += 1
        self.shared_cells.update(d.cells)
        self.discovered.update(d.surveyed)
        if self.config["strategy"] == "baseline" or not d.sector or d.sector == NAZOEK:
            return
        owner = self.owners.get(d.sector)
        if d.sector in self.shared_done or (owner and owner[0] != d.id):
            self.log(f"Drone {d.id} verlaat sector {d.sector} na ontvangst van de bijgewerkte taakkaart.")
            self._vacate(d,"een nieuwe taak krijgt")
        else:
            self.owners[d.sector] = (d.id,self.time)

    def _dispatch(self,d):
        if self.config["strategy"] != "baseline" and not d.connected:
            d.task = "Zoekt radioverbinding"
            d.target = (d.home[0], self.config["altitude"], d.home[1])
            return
        view = PlanningView(d.id,len(self.drones),d.x,d.z,self._world.sectors, frozenset(d.done),
                            frozenset(self.shared_done), {n:v[0] for n,v in self.owners.items()}, self.shared_counts.copy())
        coop = self.config["strategy"] != "baseline"
        choice = cooperative(view,self.policy['rule'] if self.policy else None, self.sector_rank) if coop else fixed_lanes(view)
        if choice:
            name,path = choice
            path=[p for p in path if not self._world.forbidden(*p,2)]
            if not path:
                d.done.add(name)
                if d.connected:self.shared_done.add(name)
                return
            d.sector,d.route,d.task = name,deque(path),'Doorzoekt sector'
            if coop:
                self.owners[name] = (d.id,self.time)
            previous = self.previous.pop(name,None)
            if previous and previous[0] != d.id:
                self.log(f"Drone {d.id} neemt sector {name} over omdat Drone {previous[0]} {previous[1]}.")
            else:
                self.log(f"Drone {d.id} krijgt sector {name}" + (" op basis van afstand, gedeelde dekking en vrije taken." if coop else " volgens het vaste baanplan."))
        elif (not coop or len(self.shared_done) == len(self._world.sectors)) and self._nazoek(d):
            pass
        elif not coop or len(self.shared_done) == len(self._world.sectors):
            self._return(d,"voltooiing van de zoekbanen")
        else:
            d.task = "Beschikbaar voor taakovername"

    def _nazoek(self,d):
        """Na de zoekbanen: vrije grondcellen die nog niemand in de kern van een camerabeeld zag,
        recht van boven en langzaam naloppen. Gebruikt alleen eigen waarnemingen, nooit de
        verborgen slachtofferposities. Doel: geschatte detectiekans (POD) per cel >= POD_TARGET."""
        pod = self.cell_pod()
        claimed = {c for o in self.drones if o is not d and o.sector == NAZOEK for c in o.claim}
        cells = self._world.cells
        # Nazoek mikt op de slechtst bekeken vrije plek van elke cel.
        spot = {c: pod[c][1] for c in cells}
        open_cells = [c for c in cells if pod[c][0] < POD_TARGET and self.nazoek_tried[c] < NAZOEK_VISITS
                      and c not in claimed and not self._world.forbidden(*spot[c], 2)]
        if not open_cells:
            return False
        route, x, z, length = [], d.x, d.z, 0.0
        while open_cells and len(route) < NAZOEK_BATCH:
            c = min(open_cells, key=lambda c: (hypot(spot[c][0]-x, spot[c][1]-z), c))
            open_cells.remove(c)
            route.append(c)
            length += hypot(spot[c][0]-x, spot[c][1]-z)
            x, z = spot[c]
        # Alleen beginnen als nazoek, terugvlucht en landing binnen de missietijd passen;
        # anders landt de drone niet meer op tijd en hangt hij bij het einde in de lucht.
        home = hypot(d.home[0]-x, d.home[1]-z)/max(2.0, min(self.config["speed"], d.loadout['model']['frame']['speed']))
        if self.time + length/NAZOEK_SPEED + home + NAZOEK_MARGIN > self.config["time_limit"]:
            return False
        d.sector, d.claim, d.route = NAZOEK, route, deque(spot[c] for c in route)
        d.task = "Nazoek: plekken die nog niet goed in beeld waren"
        if not self.nazoek_logged:
            self.nazoek_logged = True
            self.log(f"Zoekbanen afgewerkt. Nazoek van {len(open_cells)+len(route)} cellen met een geschatte "
                     f"detectiekans onder {POD_TARGET:.0%}.")
        return True

    def cell_pod(self):
        """Per cel: (detectiekans van de slechtst bekeken vrije plek, die plek). Waarnemingen van
        verschillende drones zijn onafhankelijk en stapelen; een cel is pas goed doorzocht als
        al haar vrije plekken dat zijn."""
        miss = {}
        for o in self.drones:
            for point, p in o.pod.items():
                miss[point] = miss.get(point, 1.0)*(1-p)
        out = {}
        for c, points in self._world.cell_points.items():
            worst = min(range(len(points)), key=lambda k: (1-miss.get((c, k), 1.0), k))
            out[c] = (1-miss.get((c, worst), 1.0), points[worst])
        return out

    def _navigate(self,d):
        if d.mode in ("landed","failed"):
            return
        if d.mode != "return":
            if peak_wind(self.config) > self.config["wind_limit"]:
                self._return(d,"overschrijding van de windgrens")
            elif self.config.get("rain",0) > self.config.get("rain_limit",99):
                self._return(d,"neerslag boven de regengrens")
            elif d.battery <= reserve(self.config,d):
                self._return(d,"lage batterij")
        if d.mode=='auto' and d.connected and self.config['strategy']=='cooperative':
            self._inspect(d)
        if d.mode == "auto" and not d.route and not d.inspection:
            self._dispatch(d)
        altitude = self.config["altitude"] + .45*((d.id-1)%4)
        altitude+=self._world.ground(d.x,d.z)
        home_y=self._world.ground(*d.home)
        returning = d.mode == "return"
        if returning:
            dest = hypot(d.home[0]-d.x,d.home[1]-d.z)
            d.target = (d.home[0], home_y+.45 if dest < 1.0 else altitude, d.home[1])
        elif d.mode == "external":
            d.target = d.external
        elif d.inspection:
            p=d.inspection
            d.target=(p['x'],self._world.ground(p['x'],p['z'])+min(20,self.config['altitude'])+.5*((d.id-1)%4),p['z'])
        elif d.route:
            x,z = d.route[0]
            d.target = (x,altitude,z)
        else:
            # Wachten houdt de bestaande positie vast. Ook zweven kost energie.
            if d.target is None:
                d.target = (d.x,altitude,d.z)
        # Nazoek langzaam, zodat de camera lang genoeg op dezelfde plek kijkt.
        cfg = {**self.config, "speed": min(self.config["speed"], NAZOEK_SPEED)} if d.sector == NAZOEK and not returning else self.config
        move(self._world,cfg,d,d.target,self.drones,returning,self.time)
        if returning and hypot(d.x-d.home[0],d.z-d.home[1]) < 1.0 and d.y < home_y+.75:
            d.mode,d.task,d.target = "landed","Geland op basis",None
            d.vx = d.vy = d.vz = d.speed = 0
            self.log(f"Drone {d.id} is geland op de basis.")
        elif d.battery == 0:
            self._vacate(d,"geen energie meer heeft")
            d.mode,d.task,d.target = "failed","Uitgevallen",None
            d.connected = False
            d.speed = d.vx = d.vy = d.vz = 0
            self.log(f"Drone {d.id} is uitgevallen door een lege batterij.")
        elif d.mode == "auto" and not d.inspection and d.route and hypot(d.x-d.target[0],d.z-d.target[2]) < 2.3 and d.y >= min(7,altitude):
            d.route.popleft()
            if d.sector == NAZOEK:
                if d.claim:
                    self.nazoek_tried[d.claim.pop(0)] += 1
                if not d.route:
                    d.sector, d.target = None, None
            elif not d.route:
                d.done.add(d.sector)
                if d.connected:
                    self.shared_done.add(d.sector)
                    if self.owners.get(d.sector,(None,))[0] == d.id:
                        self.owners.pop(d.sector)
                d.sector,d.target = None,None

    def _inspect(self,d):
        if d.inspection:
            p=d.inspection;known=self.shared_observations.get(p['id'],p)
            needed=3 if self.config['scenario'] in ('front','oorlog','aanslag') else 2
            if known['rank']>=needed or self.time>=p['deadline']:
                d.attempted.add(p['id']);d.inspection=None;d.target=None
            else:return
        if not any(s['enabled'] and s['type']=='zoom' for s in d.sensors):return
        busy={other.inspection['id'] for other in self.drones if other.inspection}
        candidates=[p for p in self.shared_observations.values() if p['rank']< (3 if self.config['scenario'] in ('front','oorlog','aanslag') else 2) and p['id'] not in busy|d.attempted]
        if not candidates:return
        p=min(candidates,key=lambda p:(hypot(p['x']-d.x,p['z']-d.z),p['id']))
        self._vacate(d,'een gedeelde vondst nader inspecteert')
        last=p.get('last_seen',p['time'])
        if self.crowd.dynamic and self.time-last>=5:
            self.tracking.events.append(dict(time=self.time,kind='stale_search',id=p['id'],drone=d.id,last_seen=last))
            self.log(f"Drone {d.id} zoekt bij een positie van {self.time-last:.0f} s geleden.")
        d.inspection={**p,'deadline':self.time+hypot(p['x']-d.x,p['z']-d.z)/max(2,min(self.config['speed'],d.loadout['model']['frame']['speed']))+16}
        d.task=f"Inspecteert gedeelde vondst {p['id']} met zoomcamera"
        self.log(f"Drone {d.id} inspecteert vondst {p['id']} na een melding van Drone {p['drone']}.")

    def step(self):
        self._ensure_open()
        self._begin()
        if self.status == "ready":
            self.status = "paused"
        self.tick += 1
        second = int(self.time)
        whole = self.tick % 4 == 0
        self.crowd.advance(self.time)
        if whole:
            self.current=set()
            for d in self.drones:
                d.sensor_visible.clear()
                d.sensor_hits.clear()
        for d in self.drones:
            if d.mode != "failed":
                self._radio(d,second,whole)
            self._broadcast(d)
        for name,(owner,last) in list(self.owners.items()):
            if self.time-last >= 15:
                self.owners.pop(name)
                self.previous[name] = (owner,"al 15 s geen taakstatus heeft gedeeld")
                self.log(f"Sector {name} is vrijgegeven na 15 s zonder statusbericht van Drone {owner}.")
        for d in self.drones:
            self._navigate(d)
            if not whole or d.mode in ("failed","landed"):
                continue
            d.trail.append((round(d.x,2),round(d.y,2),round(d.z,2)))
            d.scan,cells,people,updates=perception.scan(self._world,self.config,d,second,self.observation_seed)
            d.surveyed.update(d.scan)
            self.sensor_events.extend(deepcopy(updates))
            if updates:
                statuses=sum(p['rank']==3 for p in updates)
                if statuses:self.log(f'Drone {d.id} meldt {statuses} voorlopige statusinschattingen na detailwaarnemingen.')
            self.cell_visits.update(cells)
            d.cells.update(cells)
            d.seen.update(people)
            if people and self.first is None:
                self.first = self.time
                self.log(f"Drone {d.id} doet de eerste lokale vondst.")
            self.local_seen.update(people)
            self._broadcast(d)
        if whole:self.tracking.record(second,self.drones)
        self.current=set().union(*(d.scan for d in self.drones if d.connected and d.mode not in ('landed','failed')))
        self.discovered.update(self.current)
        self.discovered.update(self.shared_cells)
        if not self.aborted and self.time >= self.config["time_limit"]:
            self._finish("Tijdslimiet bereikt")
        elif len(self.shared_seen) == self.config["victims"] and not self._all_returning():
            for d in self.drones:
                if d.connected and d.mode in ("auto","external"):
                    self._return(d,"bevestiging van alle personen")
        if self.status != "finished" and all(d.mode in ("landed","failed") for d in self.drones):
            if self.aborted:
                self._finish("Afgebroken door gebruiker")
            elif len(self.shared_seen) == self.config["victims"]:
                self._finish("Zoekmissie voltooid")
            elif len(self.shared_done) == len(self._world.sectors):
                self._finish("Alle zoekbanen afgewerkt")
            else:
                self._finish("Geen inzetbare drones meer")

    def _all_returning(self):
        return all(d.mode in ("return","failed","landed") for d in self.drones)

    def _finish(self,reason):
        self.reason,self.status = reason,"finished"
        self.log(reason + ".")

    def _telemetry(self,d):
        footprints=[perception.footprint(self._world,self.config,d,s) for s in d.sensors]
        selected=next(p for p in footprints if p['slot']==d.active_sensor)
        watts=equipment.power(d.loadout,d.sensors,self.config,d.airspeed,d.vy)
        return dict(id=d.id,x=round(d.x,3),y=round(d.y,3),z=round(d.z,3),heading=round(d.heading,4),
                    speed=round(d.speed,2),battery=round(d.battery,2),distance=round(d.distance,2),
                    connected=d.connected,sector=d.sector,task=d.task,mode=d.mode,detections=len(d.seen),
                    sensor_radius=selected['radius'],sensor_footprints=footprints,active_sensor=d.active_sensor,sensors=deepcopy(d.sensors),loadout=deepcopy(d.loadout),
                    remaining_minutes=round(d.battery/100*d.loadout['model']['frame']['capacity']*capacity_factor(self.config)/watts*60,1) if d.mode not in ('landed','failed') else None,
                    energy_wh=round(d.energy_wh,3),power_w=round(watts,1),terrain_m2=round(len(d.surveyed)*(self._world.size/GRID)**2,1),searched_m2=round(len(d.cells)*(self._world.size/GRID)**2,1),assessments=sum(p['rank']==3 for p in d.observations.values()),
                    observations=sorted(d.observations.values(),key=lambda p:(p['time'],p['id']),reverse=True)[:20],
                    target=list(d.target) if d.target else None,trail=list(d.trail))

    def _people(self, ids):
        return [self.shared_observations[i].copy() for i in sorted(ids) if i in self.shared_observations]

    def observations(self, drone_id):
        d = self.drone(drone_id)
        return dict(time=self.time,drone=self._telemetry(d),observed=list(d.observations.values()),
                    coverage=sorted(d.cells),shared=list(self.shared_observations.values()) if d.connected else [],
                    shared_coverage=sorted(self.shared_cells) if d.connected else [],
                    shared_available=d.connected)

    def metrics(self):
        seen = len(self.cell_visits)
        return dict(**self.tracking.metrics(self.config['victims']),found=len(self.local_seen), shared=len(self.shared_seen), first=self.first,
                    terrain_coverage=round(len(set().union(*(d.surveyed for d in self.drones)))*100/(GRID*GRID),2),
                    inspected=len({p['id'] for d in self.drones for p in d.observations.values() if p['rank']==3}),
                    energy_wh=round(sum(d.energy_wh for d in self.drones),3),
                    coverage=round(seen*100/len(self._world.cells),2),
                    overlap=round(sum(n>1 for n in self.cell_visits.values())*100/seen,2) if seen else None,
                    distance=round(sum(d.distance for d in self.drones),2),
                    energy=round(sum(100-d.battery for d in self.drones),3),
                    available=sum(d.mode in ("auto","external") for d in self.drones))

    def state(self):
        return dict(time=self.time,status=self.status,reason=self.reason,config=self.config.copy(),aborted=self.aborted,discovered=sorted(self.discovered),current=sorted(self.current),algorithm_version=self.policy['version'] if self.policy else MODEL_VERSION,
                    metrics=self.metrics(),drones=[self._telemetry(d) for d in self.drones],
                    events=self.events[-50:], coverage=sorted(self.shared_cells),found=list(self.shared_observations.values()),
                    modified=self.modified,model_version=MODEL_VERSION)

    def results(self):
        return dict(algorithm_version=self.policy['version'] if self.policy else MODEL_VERSION,model_version=MODEL_VERSION,dt=DT,seed=self.config["seed"],strategy=self.config["strategy"],
                    scenario=self.config["scenario"],initial_config=self.initial_config.copy(),config=self.config.copy(),
                    changes=list(self.changes),modified=self.modified,status=self.status,time=self.time,reason=self.reason,
                    metrics=self.metrics(),events=list(self.events),drones=[self._telemetry(d) for d in self.drones],
                    person_events=list(self.tracking.events),person_profiles={name:dict(count=self.crowd.counts[name],distance_m=round(self.crowd.totals[name],3)) for name in PROFILES},
                    sensor_events=deepcopy(self.sensor_events),observations=list(self.shared_observations.values()),shared_ids=sorted(self.shared_seen),observed_ids=sorted(self.local_seen))
