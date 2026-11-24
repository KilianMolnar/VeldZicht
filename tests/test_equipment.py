"""Dronebouwer: modelcontracten, waarnemingen, bibliotheek en historische replays."""
from copy import deepcopy
import tempfile
import json
from pathlib import Path
import unittest
from unittest.mock import patch

from sim import Simulation, equipment, perception, library, replay
from sim.mission import Drone
from sim.world import World, SpatialIndex, Obstacle
from sim.config import configuration
from server import Mission


def loadout(kind,frame='medium',slot='front'):
    return dict(name='Proef '+kind,frame=frame,sensors=[dict(slot=slot,type=kind)])


def flat():
    w=World.__new__(World);w.size=120;w.terrain=[];w.surface=[];w.index=SpatialIndex();w.closed=[]
    w.public={'wreck':{'x':0,'z':0},'scenario':'aanslag'}
    w.cells={i:(x,z) for i,(x,z) in enumerate((x,z) for x in range(-30,31,5) for z in range(-30,31,5))}
    w.cell_points={i:[p] for i,p in w.cells.items()}
    w.terrain_index=SpatialIndex();w.cell_index=w.terrain_index
    for i,(x,z) in w.cells.items():w.terrain_index.add((i,x,z),x,z,x,z)
    w.victims={1:dict(id=1,x=0,z=0,health='overleden',features=dict(movement=True,injury_marker=False))}
    w.person_index=SpatialIndex();w.person_index.add((1,0,0),0,0,0,0)
    return w


def drone(kind,altitude=20):
    d=Drone(1,0,0,(0,0));d.y=altitude
    d.loadout=equipment.snapshot(loadout(kind,slot='belly' if kind in ('thermal','lidar') else 'front'))
    d.sensors=deepcopy(d.loadout['sensors']);d.active_sensor=d.sensors[0]['slot']
    return d


def look(w,c,d,t):
    terrain,cells,found,updates=perception.scan(w,c,d,t)
    d.surveyed.update(terrain);d.cells.update(cells);d.seen.update(found)
    return terrain,cells,found,updates


class EquipmentTests(unittest.TestCase):
    def test_validation_mounts_payload_and_defaults(self):
        for preset in equipment.PRESETS:equipment.snapshot(preset)
        self.assertEqual(len(equipment.snapshot('scout')['sensors']),1)
        invalid=[dict(name='dubbel',frame='light',sensors=[dict(type='wide',slot='front'),dict(type='zoom',slot='front')]),
                 loadout('thermal','light'),
                 dict(name='te zwaar',frame='medium',sensors=[dict(type='thermal',slot='front'),dict(type='lidar',slot='belly')]),
                 dict(name='te zwaar',frame='medium',sensors=[dict(type='zoom',slot='front'),dict(type='lidar',slot='belly'),dict(type='wide',slot='rear')])]
        for value in invalid:
            with self.assertRaises(ValueError):equipment.snapshot(value)
        with self.assertRaisesRegex(ValueError,'Sensorlast'):equipment.snapshot(dict(name='last',frame='medium',sensors=[dict(type='zoom',slot='front'),dict(type='lidar',slot='belly')]))
        with self.assertRaises(ValueError):equipment.snapshot(loadout('zoom')|{'sensors':[dict(type='zoom',slot='front',tilt=float('nan'))]})
        s=Simulation();self.assertEqual(len(s.config['fleet']),8)

    def test_wide_footprint_zoom_details_and_no_truth_shortcut(self):
        w=flat();c=configuration(dict(smoke=0,light=100,wind=0));wide=drone('wide');zoom=drone('zoom')
        self.assertGreater(perception.footprint(w,c,wide,wide.sensors[0])['radius'],perception.footprint(w,c,zoom,zoom.sensors[0])['radius'])
        for t in range(1,18):look(w,c,wide,t);look(w,c,zoom,t)
        self.assertGreater(len(wide.cells),len(zoom.cells))
        self.assertEqual(wide.observations[1]['status'],'unknown')
        self.assertEqual(zoom.observations[1]['status'],'alive') # hidden health is deliberately contradictory
        self.assertNotIn('features',zoom.observations[1]);self.assertEqual(len(zoom.seen),1)

    def test_candidate_confirmation_detail_and_unique_identity(self):
        w=flat();c=configuration(dict(smoke=0,light=100));d=drone('zoom');stages=[]
        for t in range(1,18):
            *_,updates=look(w,c,d,t);stages.extend((u['stage'],u['status']) for u in updates)
        self.assertEqual(stages,[('candidate','unknown'),('person','unknown'),('person','alive')])
        self.assertEqual(d.seen,{1})
        self.assertEqual(perception.classify({'movement':False,'posture':'lying'})[0],'unknown')
        self.assertEqual(perception.classify({'posture':'lying','exercise_death_marker':True})[0],'deceased')
        self.assertEqual(perception.classify({'injury_marker':True})[0],'injured')
        w.public['scenario']='veldmeer';d=drone('zoom')
        for t in range(1,18):look(w,c,d,t)
        self.assertEqual(d.observations[1]['status'],'unknown')

    def test_low_light_thermal_never_health_and_optical_confirmation(self):
        w=flat();c=configuration(dict(light=5,smoke=0));thermal=drone('thermal');wide=drone('wide')
        for t in range(1,16):look(w,c,thermal,t);look(w,c,wide,t)
        self.assertIn(1,thermal.observations);self.assertFalse(wide.observations)
        self.assertFalse(thermal.seen);self.assertEqual(thermal.observations[1]['status'],'unknown')
        self.assertFalse(thermal.cells)
        zoom=drone('zoom');perception.merge(zoom.knowledge,thermal.observations)
        for t in range(1,16):look(w,configuration(dict(light=100,smoke=0)),zoom,t)
        shared={};perception.merge(shared,thermal.observations);perception.merge(shared,zoom.observations)
        self.assertEqual(len(shared),1);self.assertEqual(shared[1]['status'],'alive')

    def test_building_and_mountain_los_lidar_and_off(self):
        w=flat();c=configuration(dict(smoke=0,light=100));d=drone('lidar');
        for t in range(1,5):look(w,c,d,t)
        self.assertTrue(d.surveyed);self.assertFalse(d.cells);self.assertFalse(d.observations)
        d.sensors[0]['enabled']=False
        self.assertEqual(look(w,c,d,5),(set(),set(),set(),[]))
        wide=drone('wide',15);s=wide.sensors[0];spec,reach,_,axis=perception.optics(w,c,wide,s)
        self.assertIsNotNone(perception.sees(w,wide,16,0,.8,spec,reach,axis))
        wall=Obstacle(8,0,3,12,20);w.index.add(wall,6,-6,10,6)
        self.assertIsNone(perception.sees(w,wide,16,0,.8,spec,reach,axis))
        w.index=SpatialIndex();w.terrain=[0]*3600
        for z in range(60):w.terrain[z*60+34]=25
        self.assertIsNone(perception.sees(w,wide,16,0,.8,spec,reach,axis))

    def test_direction_speed_and_dwell(self):
        w=flat();c=configuration(dict(smoke=0,light=100));d=drone('zoom');d.sensors[0]['tilt']=60
        for t in range(1,8):look(w,c,d,t)
        self.assertFalse(d.observations)
        d.sensors[0]['tilt']=0;d.speed=10
        for t in range(8,15):look(w,c,d,t)
        self.assertNotEqual(d.observations.get(1,{}).get('rank'),3)
        d.speed=0
        for t in range(15,25):look(w,c,d,t)
        self.assertEqual(d.observations[1]['rank'],3)

    def test_weight_active_power_frame_speed_and_frozen_snapshot(self):
        c=configuration({});light=equipment.snapshot(loadout('wide'));heavy=equipment.snapshot(dict(name='Extra',frame='medium',sensors=[dict(type='wide',slot='front'),dict(type='lidar',slot='belly')]))
        off=deepcopy(heavy['sensors']);off[1]['enabled']=False
        self.assertGreater(equipment.power(heavy,off,c),equipment.power(light,light['sensors'],c))
        self.assertGreater(equipment.power(heavy,heavy['sensors'],c),equipment.power(heavy,off,c))
        self.assertLess(equipment.estimate(heavy,c)['minutes'],equipment.estimate(light,c)['minutes'])
        original=deepcopy(light)
        browser_roundtrip=json.loads(json.dumps(light),parse_float=lambda s:int(float(s)) if float(s).is_integer() else float(s))
        self.assertEqual(equipment.snapshot(browser_roundtrip),original)
        with patch.dict(equipment.FRAMES['medium'],power=999):self.assertEqual(equipment.snapshot(light),original)
        broken=deepcopy(light);broken['model']['frame']['speed']=100
        with self.assertRaises(ValueError):equipment.snapshot(broken)
        a=Simulation({'drones':1,'fleet':['scout'],'speed':18});b=Simulation({'drones':1,'fleet':[loadout('wide','heavy')],'speed':18})
        for s in (a,b):
            s.waypoint(1,67,28,22)
            for _ in range(40):s.step()
        self.assertGreater(a.drones[0].distance,b.drones[0].distance)

    def test_saved_assignment_edits_deletion_replay_sensor_state(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(library,'DATA',Path(tmp)):
            m=Mission({'drones':1,'time_limit':30});m.shutdown.set()
            try:
                saved=m.command('/api/equipment/save',loadout('zoom'));key=saved['id']
                m.command('/api/reset',{'fleet':[key]})
                initial=deepcopy(m.sim.config['fleet'])
                m.command('/api/equipment/save',{'id':key,**loadout('wide')})
                m.command('/api/equipment/delete',{'id':key})
                self.assertEqual(m.sim.config['fleet'],initial)
                for _ in range(16):m.command('/api/step',{})
                m.command('/api/drones/1/sensor',dict(slot='front',enabled=False,select=True,yaw=45))
                while m.sim.status!='finished':m.command('/api/step',{})
                rid=next(iter(library.catalog('replays')));info=library.read('replays',rid)
                self.assertEqual(info['config']['fleet'],initial)
                self.assertTrue(replay.frame(rid,'0')['drones'][0]['sensors'][0]['enabled'])
                last=replay.frame(rid,str(len(info['times'])-1))
                self.assertFalse(last['drones'][0]['sensors'][0]['enabled']);self.assertEqual(last['drones'][0]['sensors'][0]['yaw'],45)
                self.assertEqual(last['config']['fleet'],initial)
                self.assertEqual(Simulation(info['config']).config['fleet'],initial)
                before=m.sim.state()
                with self.assertRaises(ValueError):m.command('/api/reset',{'fleet':[loadout('thermal','light')]})
                self.assertEqual(before,m.sim.state())
            finally:m.recorder.close()

    def test_live_sensor_toggle_affects_actual_energy_and_mapping(self):
        config={'drones':1,'fleet':[loadout('lidar',slot='belly')],'light':100,'smoke':0,'wind':0}
        a,b=Simulation(config),Simulation(config)
        for s in (a,b):
            s.waypoint(1,67,28,22)
            for _ in range(20):s.step()
        prior=set(b.drones[0].surveyed)
        b.sensor(1,dict(slot='belly',enabled=False))
        before=b.state()
        with self.assertRaises(ValueError):b.sensor(1,dict(slot='belly',enabled=True,tilt=90))
        self.assertEqual(before,b.state())
        for _ in range(40):a.step();b.step()
        self.assertGreater(a.drones[0].energy_wh,b.drones[0].energy_wh)
        self.assertEqual(b.drones[0].surveyed,prior)
        self.assertGreater(len(a.drones[0].surveyed),len(prior))
        self.assertEqual(a.metrics()['found'],0);self.assertEqual(a.metrics()['coverage'],0)
        self.assertEqual(b.changes[-1]['kind'],'sensor')

    def test_cooperative_inspection_receives_only_shared_candidates(self):
        s=Simulation({'drones':2,'scenario':'aanslag','comm':400,'light':100,'smoke':0,'fleet':['night','inspect']})
        s.step();s.shared_observations={}
        s._inspect(s.drones[1]);self.assertIsNone(s.drones[1].inspection)
        known=dict(id=999,x=15,z=28,rank=1,drone=1,time=1,stage='candidate',status='unknown')
        s.drones[0].observations[999]=known;s.drones[0].connected=False;s._broadcast(s.drones[0]);self.assertNotIn(999,s.shared_observations)
        s.drones[0].connected=True;s._broadcast(s.drones[0]);s._inspect(s.drones[1])
        self.assertEqual(s.drones[1].inspection['id'],999) # nonexistent truth target proves no omniscient route lookup
        self.assertTrue(any('na een melding van Drone 1' in e['text'] for e in s.events))


if __name__=='__main__':unittest.main()
