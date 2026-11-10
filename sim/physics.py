"""Puntmassa, lokale ontwijking, optische waarneming en reproduceerbare ruis."""
from math import atan2, cos, exp, hypot, radians, sin, sqrt

DT = .25


def sample(seed, second, drone_id, subject):
    """Stateless [0,1): dezelfde exogene trekking bij dezelfde sleutel."""
    n = (seed ^ (second*0x9E3779B1) ^ (drone_id*0x85EBCA77) ^ (subject*0xC2B2AE3D)) & 0xffffffff
    n = ((n ^ (n >> 16))*0x7feb352d) & 0xffffffff
    n = ((n ^ (n >> 15))*0x846ca68b) & 0xffffffff
    return (n ^ (n >> 16)) / 4294967296


def wind_vector(config):
    a = radians(config["wind_dir"])
    return sin(a)*config["wind"], cos(a)*config["wind"]


def effective_sensor(config, x, z, incident=None):
    a = radians(config["wind_dir"])
    smoke_offset = min(24,config["wind"]*1.7)
    dx, dz = x-smoke_offset*sin(a), z-smoke_offset*cos(a)
    if incident:
        dx-=incident['x']
        dz-=incident['z']
    concentration = config["smoke"]*.01*exp(-(dx*dx+dz*dz)/(2*32**2))
    radius = config["sensor"]*(.4+.6*config["light"]/100)*(.43+.57*min(1,config["visibility"]/235))*(1-.63*concentration)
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
                p = (.97-.48*dist2/slant**2)*(1-.45*smoke)
                if sample(config["seed"],second,d.id,idx) >= p:
                    continue
            if world.visible(d.x,d.y,d.z,x,z):
                result.add(idx)
        return result
    return sweep(world.cell_index,d.cells,False), sweep(world.person_index,d.seen,True)


def reserve(config, d):
    if getattr(d,'loadout',None):
        from .equipment import power
        f=d.loadout['model']['frame']
        cruise=max(1.3,min(config['speed'],f['speed'])-.28*config['wind'])
        seconds=hypot(d.home[0]-d.x,d.home[1]-d.z)/cruise+max(0,d.y)/4+4
        return 12+seconds*power(d.loadout,d.sensors,config,cruise)*1.4/3600/f['capacity']*100
    dist = hypot(d.home[0]-d.x, d.home[1]-d.z)
    cruise = max(1.3,config["speed"]-.28*config["wind"])
    # Ondergrens van 12% plus conservatieve voorspelling van terugweg en landing.
    seconds = dist/cruise + d.y/4 + 4
    return 12 + seconds*config["battery"]/60*(1.4+.038*config["wind"])


def move(world, config, d, target, neighbours, descending):
    tx, desired_y, tz = target
    tx,tz=world.next_leg(d.x,d.z,tx,tz)
    dx, dz = tx-d.x,tz-d.z
    dist = hypot(dx,dz)
    ux, uz = dx/max(.001,dist), dz/max(.001,dist)
    wx,wz = wind_vector(config)
    frame=d.loadout['model']['frame'] if getattr(d,'loadout',None) else dict(speed=30,acceleration=4.8,turn=1.8)
    cruise = max(1.3, min(config["speed"],frame['speed'])+.28*(ux*wx+uz*wz))
    speed = min(cruise,sqrt(2*3.5*dist),dist*1.65)
    vx, vz = speed*ux, speed*uz
    # Zes meter vooruit houdt voldoende vrije hoogte voor dezelfde daken als in de kaart.
    clearance = max(world.height(d.x,d.z,1.0),
                    world.height(d.x+ux*min(7,dist),d.z+uz*min(7,dist),1.2))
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
    vy = max(-4,min(4,(desired_y-d.y)*1.8))
    d.vy += max(-3*DT,min(3*DT,vy-d.vy))
    y = max(world.ground(d.x,d.z)+.45,d.y+d.vy*DT)
    x = max(-world.size/2+.1,min(world.size/2-.1,d.x+d.vx*DT))
    z = max(-world.size/2+.1,min(world.size/2-.1,d.z+d.vz*DT))
    roof = world.height(x,z,.85)
    if world.forbidden(x,z,.7) or (roof and roof+1 > y and not (descending and dist<1)):
        x,z,d.vx,d.vz = d.x,d.z,0,0
    # Discrete separatiebewaking. Volgende drones zien de al bijgewerkte positie.
    # Stilhouden omvat ook de stijg- en daalcomponent bij een kruising.
    for other in neighbours:
        if other is not d and (x-other.x)**2 + (z-other.z)**2 + (y-other.y)**2 < 1.55**2:
            x,y,z = d.x,d.y,d.z
            d.vx = d.vy = d.vz = 0
            break
    delta = sqrt((x-d.x)**2+(z-d.z)**2+(y-d.y)**2)
    d.x,d.y,d.z = x,y,z
    d.distance += delta
    d.speed = delta/DT
    if hypot(d.vx,d.vz)>.15:
        desired = atan2(d.vx,d.vz)
        turn = atan2(sin(desired-d.heading),cos(desired-d.heading))
        d.heading += max(-frame['turn']*DT,min(frame['turn']*DT,turn))
    if getattr(d,'loadout',None):
        from .equipment import power
        wh=DT*power(d.loadout,d.sensors,config,d.speed,d.vy)/3600
        wh=min(wh,d.battery/100*frame['capacity'])
        d.energy_wh+=wh
        drain=wh/frame['capacity']*100
    else:
        drain = DT*config["battery"]/60*(1+.038*config["wind"]+.012*d.speed+.055*max(0,d.vy))
    d.battery = max(0,d.battery-drain)
