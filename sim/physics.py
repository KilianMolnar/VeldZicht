"""Puntmassa, lokale ontwijking, optische waarneming en reproduceerbare ruis."""
from math import atan2, cos, exp, hypot, radians, sin, sqrt

from .weather import capacity_factor, drag_factor, mean_wind, rain_factor, turbulence, wind_at

DT = .25


def sample(seed, second, drone_id, subject):
    """Stateless [0,1): dezelfde exogene trekking bij dezelfde sleutel."""
    n = (seed ^ (second*0x9E3779B1) ^ (drone_id*0x85EBCA77) ^ (subject*0xC2B2AE3D)) & 0xffffffff
    n = ((n ^ (n >> 16))*0x7feb352d) & 0xffffffff
    n = ((n ^ (n >> 15))*0x846ca68b) & 0xffffffff
    return (n ^ (n >> 16)) / 4294967296


def wind_vector(config):
    return mean_wind(config)


def ground_speed(desired, max_air, ux, uz, wx, wz):
    """Winddriehoek: de drone stuurt schuin tegen zijwind in. Haalbare grondsnelheid langs (ux,uz)
    bij maximale luchtsnelheid max_air; nooit sneller dan de gevraagde kruissnelheid."""
    along = ux*wx+uz*wz
    cross2 = max(0.0, wx*wx+wz*wz-along*along)
    reachable = sqrt(max(0.0, max_air*max_air-cross2))+along
    return max(1.0, min(desired, reachable))


def effective_sensor(config, x, z, incident=None):
    a = radians(config["wind_dir"])
    smoke_offset = min(24,config["wind"]*1.7)
    dx, dz = x-smoke_offset*sin(a), z-smoke_offset*cos(a)
    if incident:
        dx-=incident['x']
        dz-=incident['z']
    concentration = config["smoke"]*.01*exp(-(dx*dx+dz*dz)/(2*32**2))
    radius = config["sensor"]*(.4+.6*config["light"]/100)*(.43+.57*min(1,config["visibility"]/235))*(1-.63*concentration)*rain_factor(config)
    return min(config["visibility"],radius), concentration


def sensed(world, config, d, second):
    slant, smoke = effective_sensor(config,d.x,d.z,world.public['wreck'])
    dz_sq = (d.y-.8)**2
    relief=bool(getattr(world,'terrain',[]))
    if d.y-world.ground(d.x,d.z)<4 or (not relief and slant*slant<=dz_sq):
        return set(), set()
    r = slant if relief else sqrt(slant*slant-dz_sq)
    bounds = d.x-r,d.z-r,d.x+r,d.z+r
    def sweep(index, observed, probabilistic):
        result = set()
        for idx,x,z in index.near(*bounds):
            if idx in observed:
                continue
            dist2 = (x-d.x)**2 + (z-d.z)**2 + ((d.y-world.ground(x,z)-.8)**2 if relief else dz_sq)
            if dist2 > slant**2:
                continue
            if probabilistic:
                p = (.97-.48*dist2/slant**2)*(1-.45*smoke)*(1-.008*max(0,config.get("gusts",0)-config["wind"]))
                if sample(config["seed"],second,d.id,idx) >= p:
                    continue
            if world.visible(d.x,d.y,d.z,x,z):
                result.add(idx)
        return result
    return sweep(world.cell_index,d.cells,False), sweep(world.person_index,d.seen,True)


def reserve(config, d):
    # Ondergrens van 12% plus voorspelling van terugweg en landing met de windcomponent richting basis.
    hx, hz = d.home[0]-d.x, d.home[1]-d.z
    dist = hypot(hx, hz)
    ux, uz = hx/max(.001,dist), hz/max(.001,dist)
    wx, wz = mean_wind(config)
    f = d.loadout['model']['frame'] if getattr(d,'loadout',None) else dict(speed=30)
    cruise = ground_speed(min(config['speed'],f['speed']), f['speed'], ux, uz, wx, wz)
    air = hypot(cruise*ux-wx, cruise*uz-wz)
    seconds = dist/cruise + max(0,d.y)/4 + 4
    if getattr(d,'loadout',None):
        from .equipment import power
        return 12+seconds*power(d.loadout,d.sensors,config,air)*1.4/3600/(f['capacity']*capacity_factor(config))*100
    return 12 + seconds*config["battery"]/60*1.4*(drag_factor(air)+turbulence(config))/capacity_factor(config)


def move(world, config, d, target, neighbours, descending, t=None):
    tx, desired_y, tz = target
    tx,tz=world.next_leg(d.x,d.z,tx,tz)
    dx, dz = tx-d.x,tz-d.z
    dist = hypot(dx,dz)
    ux, uz = dx/max(.001,dist), dz/max(.001,dist)
    wx,wz = mean_wind(config)
    gx,gz,_ = wind_at(config,t) if t is not None else (wx,wz,0)
    frame=d.loadout['model']['frame'] if getattr(d,'loadout',None) else dict(speed=30,acceleration=4.8,turn=1.8)
    cruise = ground_speed(min(config["speed"],frame['speed']), frame['speed'], ux, uz, wx, wz)
    speed = min(cruise,sqrt(2*3.5*dist),dist*1.65)
    vx, vz = speed*ux, speed*uz
    # Het hele stuk tot 8 m vooruit aftasten (per meter, met minstens de botsingsmarge). Eén punt
    # vooruit mist bij echte daken een hogere gevel ertussen: de drone mag dan niet vooruit en
    # krijgt ook geen opdracht om te stijgen, en blijft eeuwig hangen.
    reach = min(8, dist)
    clearance = max([world.height(d.x,d.z,1.0)] +
                    [world.height(d.x+ux*s,d.z+uz*s,1.2) for s in [i*.5+.5 for i in range(int(reach*2))] if s <= reach])
    if clearance and not (descending and dist<1):
        desired_y = max(desired_y,clearance+2)
    for other in neighbours:
        if other is d or abs(other.y-d.y)>3.8:
            continue
        sx, sz = d.x-other.x, d.z-other.z
        separation = hypot(sx,sz)
        if 0.01 < separation < 4:
            repel = (4-separation)*2.0
            vx += repel*sx/separation
            vz += repel*sz/separation
            # Een tegemoetkomend paar wijkt ieder aan zijn eigen rechterkant uit.
            if vx*sx + vz*sz < 0:
                vx += repel*sz/separation*.55
                vz -= repel*sx/separation*.55
    if d.y < min(4.5,desired_y-.8) and not descending:
        vx = vz = 0
    dvx,dvz = vx-d.vx,vz-d.vz
    k = min(1,frame['acceleration']*DT/max(.00001,hypot(dvx,dvz)))
    d.vx += dvx*k
    d.vz += dvz*k
    if d.y-world.ground(d.x,d.z) > 1:
        # Een windstoot duwt de drone even uit koers; de regelaar corrigeert in de volgende stappen.
        d.vx += .12*(gx-wx)
        d.vz += .12*(gz-wz)
    vy = max(-4,min(4,(desired_y-d.y)*1.8))
    d.vy += max(-3*DT,min(3*DT,vy-d.vy))
    y = max(world.ground(d.x,d.z)+.45,d.y+d.vy*DT)
    x = max(-world.size/2+.1,min(world.size/2-.1,d.x+d.vx*DT))
    z = max(-world.size/2+.1,min(world.size/2-.1,d.z+d.vz*DT))
    roof = world.height(x,z,.85)
    if world.forbidden(x,z,.7) or (roof and roof+1 > y and not (descending and dist<1)):
        x,z,d.vx,d.vz = d.x,d.z,0,0
    # Discrete separatiebewaking. Volgende drones zien de al bijgewerkte positie.
    # Stilhouden omvat ook de stijg- en daalcomponent bij een kruising. Alleen een stap die de
    # afstand verkleint wordt tegengehouden; uitwijken mag, anders bevriezen twee drones die op
    # de grens van 1,55 m staan elkaar voorgoed (deadlock). Bij een frontale ontmoeting wijkt
    # de hoogste van de twee verder omhoog uit (bij gelijke hoogte het hoogste nummer), zoals bij
    # hoogtescheiding in de luchtvaart; de ander wacht. Stijgen vergroot dan altijd de afstand.
    for other in neighbours:
        if other is d:
            continue
        after = (x-other.x)**2 + (z-other.z)**2 + (y-other.y)**2
        before = (d.x-other.x)**2 + (d.z-other.z)**2 + (d.y-other.y)**2
        if after < 1.55**2 and after <= before:
            x,y,z = d.x,d.y,d.z
            d.vx = d.vz = 0
            d.vy = 0
            if d.y > other.y+.05 or (abs(d.y-other.y) <= .05 and d.id > other.id):
                d.vy = 2.0
                y = d.y+d.vy*DT
            break
    delta = sqrt((x-d.x)**2+(z-d.z)**2+(y-d.y)**2)
    d.x,d.y,d.z = x,y,z
    d.distance += delta
    d.speed = delta/DT
    d.airspeed = hypot(d.vx-gx, d.vz-gz)
    if hypot(d.vx,d.vz)>.15:
        desired = atan2(d.vx,d.vz)
        turn = atan2(sin(desired-d.heading),cos(desired-d.heading))
        d.heading += max(-frame['turn']*DT,min(frame['turn']*DT,turn))
    if getattr(d,'loadout',None):
        from .equipment import power
        usable=frame['capacity']*capacity_factor(config)
        wh=DT*power(d.loadout,d.sensors,config,d.airspeed,d.vy)/3600
        wh=min(wh,d.battery/100*usable)
        d.energy_wh+=wh
        drain=wh/usable*100
    else:
        drain = DT*config["battery"]/60*(drag_factor(d.airspeed)+turbulence(config)+.055*max(0,d.vy))/capacity_factor(config)
    d.battery = max(0,d.battery-drain)
