"""Cone sensors and cue-only, provisional classification. No health field is read here."""
from math import cos, sin, radians, sqrt, acos, tan
from .physics import effective_sensor, sample
from .weather import rain_factor, thermal_contrast

POD_SATURATED=.999  # zoekinspanning per plek: hoger telt niet meer mee
LABELS={'unknown':'Persoon gedetecteerd, status onbekend','alive':'Levend, geen zichtbaar letsel','injured':'Mogelijk gewond','deceased':'Mogelijk overleden'}


def classify(cues):
    """Only resolved visual features; stillness/absence of heat is never diagnostic."""
    if cues.get('exercise_death_marker') and cues.get('posture')=='lying':
        return 'deceased','Liggende houding en zichtbaar oefenkenmerk voor overlijden; voorlopige simulatie-inschatting.'
    if cues.get('injury_marker'):
        return 'injured','Zichtbare gesimuleerde letselmarkering in detailwaarneming.'
    if cues.get('movement') and cues.get('injury_marker') is False:
        return 'alive','Beweging waargenomen; geen zichtbare letselmarkering in deze opname.'
    return 'unknown','Onvoldoende onderscheidende zichtbare kenmerken.'


def optics(world,config,d,s):
    spec=d.loadout['model']['sensors'][s['type']]
    _,smoke=effective_sensor(config,d.x,d.z,world.public['wreck'])
    factor=(1-spec['light']*(1-config['light']/100))*(1-spec['smoke']*smoke)*rain_factor(config)
    if spec['function']=='heat':factor*=thermal_contrast(config)
    reach=min(config['visibility'],spec['range']*config['sensor']/42)*factor
    yaw=d.heading+radians(s['yaw']);tilt=radians(s['tilt'])
    axis=(sin(yaw)*sin(tilt),-cos(tilt),cos(yaw)*sin(tilt))
    return spec,reach,factor,axis


def sees(world,d,x,z,y,spec,reach,axis):
    dx,dy,dz=x-d.x,y-d.y,z-d.z
    dist=sqrt(dx*dx+dy*dy+dz*dz)
    if dist>reach or dist<.01:return None
    angle=acos(max(-1,min(1,(dx*axis[0]+dy*axis[1]+dz*axis[2])/dist)))
    if angle>radians(spec['fov']/2):return None
    if not world.visible(d.x,d.y,d.z,x,z,target_height=y-world.ground(x,z)):return None
    return dist


def footprint(world,config,d,s):
    spec,reach,factor,axis=optics(world,config,d,s)
    h=max(0,d.y-world.ground(d.x,d.z))
    r=min(h*tan(radians(spec['fov']/2)),sqrt(max(0,reach*reach-h*h))) if s['enabled'] and h>=4 else 0
    return dict(slot=s['slot'],type=s['type'],radius=round(r,2),x=round(d.x+h*axis[0]/max(.5,-axis[1]),2),z=round(d.z+h*axis[2]/max(.5,-axis[1]),2),range=round(reach,1),fov=spec['fov'])


def merge(target,source):
    for key,value in source.items():
        previous=target.get(key)
        if previous is None:
            target[key]=value.copy()
        elif 'last_seen' in value:
            newer_position=value['last_seen']>previous['last_seen']
            stronger=value['rank']>previous['rank'] or (value['rank']==previous['rank'] and value['time']>previous['time'])
            if not (newer_position or stronger):
                continue
            evidence=value if stronger else previous
            position=value if newer_position else previous
            target[key]=dict(evidence,**{k:position[k] for k in ('x','y','z','last_seen','position_sensor')})
        elif (value['rank'],value['time'])>(previous['rank'],previous['time']):
            target[key]=value.copy()


def scan(world,config,d,second,observation_seed=None):
    if observation_seed is None:
        observation_seed = config['seed']
    terrain=set();person_cells=set();new=set();updates=[]
    if d.y-world.ground(d.x,d.z)<4:
        d.dwell.clear();return terrain,person_cells,new,updates
    for s in d.sensors:
        if not s['enabled']:continue
        spec,reach,factor,axis=optics(world,config,d,s)
        bounds=(d.x-reach,d.z-reach,d.x+reach,d.z+reach)
        valid_cells=set()
        optical=s['type'] in ('wide','zoom')
        for idx,x,z in world.terrain_index.near(*bounds):
            if idx in valid_cells:continue
            y=world.height(x,z)+.3
            if sees(world,d,x,z,y,spec,reach,axis) is not None:
                terrain.add(idx);valid_cells.add(idx)
            if idx in world.cells and optical:
                # Kijk naar de vrije plekken van de cel, niet naar het midden (dat kan een dak zijn).
                # Punt 0 (het zoekpunt) bepaalt de dekking; alle punten tellen voor de zoekinspanning.
                for k,(px,pz) in enumerate(world.cell_points[idx]):
                    # Een plek die deze drone al ruim boven het doel heeft, hoeft niet opnieuw doorgerekend.
                    if k and d.pod.get((idx,k),0.0)>=POD_SATURATED:continue
                    dist=sees(world,d,px,pz,world.ground(px,pz)+.8,spec,reach,axis)
                    if dist is None:continue
                    if k==0:person_cells.add(idx)
                    _search_effort(config,d,s,spec,(idx,k),dist,reach,factor,second)
        s['visible_cells']=sorted(valid_cells)
        if valid_cells:s['last']=dict(time=second,text=f'{len(valid_cells)} terreincellen gemeten')
        if s['type']=='lidar':continue
        visited=set()
        for idx,x,z in world.person_index.near(*bounds):
            if idx in visited:continue
            visited.add(idx)
            dist=sees(world,d,x,z,world.ground(x,z)+.8,spec,reach,axis)
            if dist is None:continue
            if hasattr(d,'sensor_visible'):d.sensor_visible.add(idx)
            key=(s['slot'],idx)
            last,duration=d.dwell.get(key,(-2,0))
            duration=(duration if last==second-1 else 0)+1/(1+d.speed/5)
            d.dwell[key]=(second,duration)
            if duration<spec['dwell']:continue
            # Vlagen laten het beeld trillen: iets minder trefkans per m/s stootoverschot.
            probability=(.98-.35*(dist/max(1,reach))**2)*factor*shake(config)
            if sample(observation_seed,second,d.id,idx)>=probability:continue
            if hasattr(d,'sensor_hits'):d.sensor_hits.add(idx)
            previous=d.observations.get(idx)
            shared=d.knowledge.get(idx)
            if shared and (not previous or shared['rank']>previous['rank']):previous=shared
            optical=s['type'] in ('wide','zoom')
            stage='person' if optical and previous else 'candidate'
            status='unknown';reason='Mogelijke persoon; een volgende visuele waarneming moet dit bevestigen.' if optical else 'Warmtebron waargenomen. Identiteit en gezondheid zijn onbekend.'
            if previous and previous['stage']=='person' and (optical or config.get('person_dynamics')!='dynamic'):stage='person'
            if stage=='person':reason='Persoon visueel bevestigd; onvoldoende detail voor een statusinschatting.'
            rank=1 if stage=='candidate' else 2
            # A detail look requires a previous confirmation and consecutive dwell, including speed and view angle.
            if optical and previous and previous['stage']=='person' and world.public.get('scenario') in ('front','oorlog','aanslag') and dist<=spec['detail']*factor and duration>=spec['dwell']+1 and d.speed<=3 and s['tilt']<=45:
                status,reason=classify(world.victims[idx].get('features',{}))
                if status!='unknown':rank=3
            own=d.observations.get(idx)
            if own and own['rank']>=rank:
                if config.get('person_dynamics')=='dynamic':
                    d.observations[idx]=dict(own,x=x,z=z,y=world.ground(x,z),last_seen=second,position_sensor=spec['name'])
                continue
            if previous and previous['rank']>rank and config.get('person_dynamics')!='dynamic':continue
            obs=dict(id=idx,x=x,z=z,y=world.ground(x,z),stage=stage,status=status,label=LABELS[status] if stage=='person' else 'Mogelijke persoon · onbevestigd',
                     health={'alive':'levend','injured':'gewond','deceased':'overleden'}.get(status,'onbekend'),provisional=True,sensor=spec['name'],sensor_type=s['type'],drone=d.id,time=second,reason=reason,rank=rank)
            if config.get('person_dynamics')=='dynamic':obs.update(last_seen=second,position_sensor=spec['name'])
            d.observations[idx]=obs;updates.append(obs)
            s['last']=dict(time=second,text=obs['label']+f' · vondst {idx}')
            if stage=='person' and idx not in d.seen:new.add(idx)
    d.dwell={k:v for k,v in d.dwell.items() if v[0]>=second-1}
    d.cell_dwell={k:v for k,v in d.cell_dwell.items() if v[0]>=second-1}
    return terrain,person_cells-d.cells,new,updates


def shake(config):
    """Windstoten laten het beeld trillen: iets minder trefkans per m/s stootoverschot."""
    return 1-.008*max(0,config.get('gusts',0)-config['wind'])


def _search_effort(config,d,s,spec,point,dist,reach,factor,second):
    """Zoekinspanning per grondcel (POD, probability of detection, zoals in IAMSAR).
    Dezelfde dwell- en trefkansregels als voor een persoon in die cel, zonder te weten of er
    iemand ligt. Onafhankelijke kansen stapelen: POD = 1 - (1-POD)(1-p)."""
    key=(s['slot'],point)
    last,duration=d.cell_dwell.get(key,(-2,0))
    duration=(duration if last==second-1 else 0)+1/(1+d.speed/5)
    d.cell_dwell[key]=(second,duration)
    if duration<spec['dwell']:return
    p=max(0.0,(.98-.35*(dist/max(1,reach))**2)*factor*shake(config))
    d.pod[point]=1-(1-d.pod.get(point,0.0))*(1-p)
