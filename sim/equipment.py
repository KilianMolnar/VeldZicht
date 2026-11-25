"""Droneonderdelen, validatie en reproduceerbare missiemomentopnamen. SI-eenheden."""
from copy import deepcopy
from hashlib import sha256
import json
from math import radians, tan, sqrt, pi
from pathlib import Path

from . import library
from .weather import capacity_factor, drag_factor, rain_factor, thermal_contrast, turbulence

VERSION = '1.0'


def content_version(value):
    # JavaScript serializes 1.0 as 1. Normalize numbers before hashing so a JSON
    # round trip through the browser does not invalidate a genuine snapshot.
    def normalized(item):
        if isinstance(item,dict):return {k:normalized(v) for k,v in item.items()}
        if isinstance(item,list):return [normalized(v) for v in item]
        if type(item) is float and item.is_integer():return int(item)
        return item
    return sha256(json.dumps(normalized(value),sort_keys=True).encode()).hexdigest()[:16]

FRAMES = {
    'light': dict(name='Licht verkenningsframe', mass=1.2, payload=.36, capacity=45, speed=16, acceleration=6, turn=2.4, power=110, slots=['front']),
    'medium': dict(name='Middelgroot multirotorframe', mass=2.8, payload=1.0, capacity=110, speed=11, acceleration=4.8, turn=1.8, power=230, slots=['front', 'belly']),
    'heavy': dict(name='Zwaar draagframe', mass=5.2, payload=2.5, capacity=180, speed=8, acceleration=2.8, turn=.9, power=420, slots=['front', 'belly', 'rear']),
}
SENSORS = {
    'wide': dict(name='Groothoekcamera', mass=.18, power=6, fov=112, range=48, detail=13, dwell=1, light=.9, smoke=.65, slots=['front','belly','rear'], function='person'),
    'zoom': dict(name='Zoomcamera', mass=.32, power=11, fov=28, range=75, detail=38, dwell=2, light=.85, smoke=.65, slots=['front','belly','rear'], function='detail'),
    'thermal': dict(name='Warmtebeeldcamera', mass=.48, power=14, fov=70, range=60, detail=0, dwell=1, light=0, smoke=.3, slots=['belly','rear'], function='heat'),
    'lidar': dict(name='LiDAR', mass=.75, power=18, fov=100, range=80, detail=0, dwell=1, light=0, smoke=.5, slots=['belly','rear'], function='terrain'),
}
PRESETS = {
    'scout': dict(name='Snelle verkenner', frame='light', sensors=[dict(slot='front',type='wide')]),
    'night': dict(name='Zoeken bij weinig licht', frame='medium', sensors=[dict(slot='front',type='wide'),dict(slot='belly',type='thermal')]),
    'inspect': dict(name='Inspectie van dichtbij', frame='medium', sensors=[dict(slot='front',type='zoom'),dict(slot='belly',type='wide')]),
}


def validate(data,frames=None,specs=None):
    frames=FRAMES if frames is None else frames
    specs=SENSORS if specs is None else specs
    if not isinstance(data,dict): raise ValueError('Een droneconfiguratie moet een object zijn.')
    name=library.cleantext(data.get('name'),80)
    frame=data.get('frame')
    if not isinstance(frame,str) or frame not in frames: raise ValueError('Kies een beschikbaar frame.')
    sensors=data.get('sensors')
    if not isinstance(sensors,list) or not 1<=len(sensors)<=len(frames[frame]['slots']):
        raise ValueError(f"Dit frame heeft {len(frames[frame]['slots'])} montageplaats(en). Verwijder een sensor of kies een groter frame; monteer minimaal één sensor.")
    result=[];occupied=set()
    for sensor in sensors:
        if not isinstance(sensor,dict): raise ValueError('Ongeldige sensor.')
        kind,slot=sensor.get('type'),sensor.get('slot')
        if not isinstance(kind,str) or kind not in specs: raise ValueError('Kies een beschikbare sensor.')
        if not isinstance(slot,str) or slot not in frames[frame]['slots'] or slot not in specs[kind]['slots'] or slot in occupied:
            raise ValueError('Ongeschikte of bezette montageplaats. Kies een vrije, geschikte plaats of een ander frame.')
        occupied.add(slot)
        enabled=sensor.get('enabled',True)
        if type(enabled) is not bool: raise ValueError('Actief moet true of false zijn.')
        yaw=library.numeric(sensor.get('yaw',0),-180,180)
        tilt=library.numeric(sensor.get('tilt',0),0,60)
        result.append(dict(type=kind,slot=slot,enabled=enabled,yaw=yaw,tilt=tilt))
    mass=sum(specs[s['type']]['mass'] for s in result)
    if mass>frames[frame]['payload']:
        raise ValueError(f"Sensorlast {mass:.2f} kg overschrijdt {frames[frame]['payload']:.2f} kg. Verwijder een sensor of kies een zwaarder frame.")
    return dict(name=name,frame=frame,sensors=result)


def snapshot(value='scout'):
    # Snapshots contain their own frozen model, verified by a content digest, not library lookups.
    if isinstance(value,dict) and 'model' in value:
        copy=deepcopy(value);digest=copy.pop('version',None)
        if digest!=content_version(copy):
            raise ValueError('De drone-momentopname is gewijzigd. Kies de configuratie opnieuw in de Dronebouwer.')
        try:
            model=copy['model'];frame=model['frame'];specs=model['sensors']
            if copy['frame'] not in FRAMES or set(frame)!=set(FRAMES[copy['frame']]) or not isinstance(model['version'],str):raise ValueError()
            if set(specs)!={s['type'] for s in copy['sensors']}:raise ValueError()
            if len(frame['slots'])!={'light':1,'medium':2,'heavy':3}[copy['frame']]:raise ValueError()
            for kind,spec in specs.items():
                if kind not in SENSORS or set(spec)!=set(SENSORS[kind]) or spec['function']!=SENSORS[kind]['function']:raise ValueError()
            for item in [frame,*specs.values()]:
                library.cleantext(item['name'],80)
                if not isinstance(item['slots'],list) or not item['slots'] or len(set(item['slots']))!=len(item['slots']) or set(item['slots'])-{'front','belly','rear'}:raise ValueError()
        except (KeyError,TypeError,ValueError,AttributeError) as exc:
            raise ValueError('Onvolledige of ongeldige modelwaarden in de drone-momentopname.') from exc
        # Model values are bounded separately so an API snapshot cannot inject unsafe values.
        for key,lo,hi in [('mass',.1,100),('payload',.1,100),('capacity',1,10000),('power',1,100000),('speed',1,30),('acceleration',.1,20),('turn',.1,10)]:
            library.numeric(copy['model']['frame'][key],lo,hi)
        for spec in copy['model']['sensors'].values():
            for key,lo,hi in [('mass',0,100),('power',0,10000),('fov',1,150),('range',1,200),('detail',0,200),('dwell',.25,30),('light',0,1),('smoke',0,1)]: library.numeric(spec[key],lo,hi)
        validate(copy,{copy['frame']:copy['model']['frame']},copy['model']['sensors'])
        copy['version']=digest
        return copy
    if isinstance(value,str):
        value=PRESETS[value] if value in PRESETS else library.read('loadouts',value)
    clean=validate(value)
    clean['model']=dict(version=VERSION,frame=deepcopy(FRAMES[clean['frame']]),sensors={s['type']:deepcopy(SENSORS[s['type']]) for s in clean['sensors']})
    clean['version']=content_version(clean)
    return clean


def fleet(values,count):
    if values is None: values=[]
    if not isinstance(values,list) or len(values)>30: raise ValueError('Gebruik maximaal 30 droneconfiguraties.')
    return [snapshot(values[i] if i<len(values) else 'scout') for i in range(count)]


def catalog():
    return dict(version=VERSION,frames=FRAMES,sensors=SENSORS,presets=PRESETS,saved={key:library.read('loadouts',key) for key in library.catalog('loadouts')})


def save(data):
    key=data.get('id')
    if key is not None: library.read('loadouts',key)
    clean=validate(data)
    return dict(id=library.save('loadouts',clean,key),**clean)


def power(loadout,states,config,speed=0,climb=0):
    f=loadout['model']['frame'];sensors=loadout['model']['sensors']
    payload=sum(sensors[s['type']]['mass'] for s in states)
    propulsion=f['power']*(1+payload/f['mass'])**1.5
    active=sum(sensors[s['type']]['power'] for s in states if s['enabled'])
    # speed is de luchtsnelheid; zie weather.drag_factor voor de vermogenscurve van een multirotor.
    return (propulsion*(drag_factor(speed)+turbulence(config)+.055*max(0,climb))+active)*config['battery']/7


def estimate(loadout,config):
    f=loadout['model']['frame'];specs=loadout['model']['sensors'];states=loadout['sensors']
    p=power(loadout,states,config,min(config['speed'],f['speed']))
    footprints=[]
    for s in states:
        spec=specs[s['type']]
        reach=min(config['visibility'],spec['range']*config['sensor']/42)*(1-spec['light']*(1-config['light']/100))*(1-spec['smoke']*config['smoke']/100)*rain_factor(config)*(thermal_contrast(config) if spec['function']=='heat' else 1)
        r=min(config['altitude']*tan(radians(spec['fov']/2)),sqrt(max(0,reach**2-config['altitude']**2))) if s['enabled'] else 0
        footprints.append(dict(sensor=spec['name'],width=round(2*r,1),area=round(pi*r*r),function=spec['function']))
    return dict(mass=round(f['mass']+sum(specs[s['type']]['mass'] for s in states),2),power=round(p,1),minutes=round(f['capacity']*capacity_factor(config)/p*60,1),speed=min(config['speed'],f['speed']),footprints=footprints,
                conditions={k:config[k] for k in ('altitude','light','visibility','smoke','wind','gusts','temperature','rain','speed','battery')})


def configure():
    """Optional local model file; no network source and no executable expressions."""
    path=Path(__file__).resolve().parents[1]/'scenarios'/'droneonderdelen.json'
    if not path.is_file():return
    try:
        data=json.loads(path.read_text(encoding='utf-8-sig'))
        if set(data)!= {'frames','sensors'} or set(data['frames'])!=set(FRAMES) or set(data['sensors'])!=set(SENSORS):raise ValueError('Behoud de frame- en sensortypen.')
        for group,reference in [(data['frames'],FRAMES),(data['sensors'],SENSORS)]:
            for key,item in group.items():
                if set(item)!=set(reference[key]):raise ValueError('Onvolledige onderdeelwaarden.')
                library.cleantext(item['name'],80)
                if not isinstance(item['slots'],list) or not item['slots'] or len(set(item['slots']))!=len(item['slots']) or set(item['slots'])-{'front','belly','rear'}:raise ValueError('Ongeldige montageplaatsen.')
        for key,frame in data['frames'].items():
            for name,lo,hi in [('mass',.1,100),('payload',.1,100),('capacity',1,10000),('power',1,100000),('speed',1,30),('acceleration',.1,20),('turn',.1,10)]:library.numeric(frame[name],lo,hi)
            if len(frame['slots'])!={'light':1,'medium':2,'heavy':3}[key]:raise ValueError('Behoud 1, 2 en 3 montageplaatsen.')
        for key,spec in data['sensors'].items():
            if spec['function']!=SENSORS[key]['function']:raise ValueError('Behoud de sensorfunctie.')
            for name,lo,hi in [('mass',0,100),('power',0,10000),('fov',1,150),('range',1,200),('detail',0,200),('dwell',.25,30),('light',0,1),('smoke',0,1)]:library.numeric(spec[name],lo,hi)
        for preset in PRESETS.values():validate(preset,data['frames'],data['sensors'])
        FRAMES.update(data['frames']);SENSORS.update(data['sensors'])
    except (ValueError,KeyError,TypeError) as exc:raise ValueError('Controleer scenarios/droneonderdelen.json: '+str(exc)) from exc


configure()
