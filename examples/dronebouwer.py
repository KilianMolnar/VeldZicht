"""Start een proef met eigen drone-uitrusting en schakel een sensor via de API."""
import argparse
import time
from urllib.error import URLError
from externe_piloot import request


def demonstrate(base,wait=3):
    saved=request(base,'equipment/save',dict(name='Python inspectiedrone',frame='medium',sensors=[
        dict(type='zoom',slot='front',enabled=True,yaw=0,tilt=0),
        dict(type='thermal',slot='belly',enabled=True,yaw=0,tilt=0)]))
    # Starts a NEW mission; all other drones receive the normal default configuration.
    initial=request(base,'reset',dict(location='wijk',scenario='aanslag',seed=42,drones=4,time_limit=60,rate=4,fleet=[saved['id'],'night','scout','scout']))
    request(base,'drones/1/waypoint',dict(x=15,z=28,altitude=18))
    request(base,'start',{})
    print('Drone 1 vliegt naar een extern inspectiepunt. Open Volgen of Meekijken.',flush=True)
    time.sleep(wait)
    request(base,'pause',{})
    before=request(base,'drones/1/observations')
    request(base,'drones/1/sensor',dict(slot='belly',enabled=False,select=True))
    after=request(base,'drones/1/observations')
    print('Warmtebeeld uit; opname legt de wijziging vast. Vermogen vóór/na:',before['drone']['power_w'],after['drone']['power_w'],'W')
    print('Bekende waarnemingen:',len(after['observed']))
    assert not after['drone']['sensors'][1]['enabled']
    assert after['drone']['power_w']<before['drone']['power_w']
    request(base,'drones/1/release',{})
    # Library deletion never changes the active mission's immutable hardware snapshot.
    request(base,'equipment/delete',dict(id=saved['id']))
    assert request(base,'state')['config']['fleet']==initial['config']['fleet']
    print('Configuratie uit bibliotheek verwijderd; missie behoudt haar momentopname. Missie staat gepauzeerd.')


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--url',default='http://127.0.0.1:8768')
    parser.add_argument('--wait',type=float,default=3)
    args=parser.parse_args()
    try:demonstrate(args.url.rstrip('/'),max(0,args.wait))
    except (URLError,RuntimeError) as exc:parser.exit(1,'Start eerst Veldzicht 3. '+str(exc)+'\n')
