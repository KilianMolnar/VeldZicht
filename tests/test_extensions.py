import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from sim import Simulation, SCENARIOS
from sim import library, replay
from sim.rules import score


class ExtensionTests(unittest.TestCase):
    def test_locations_and_scenarios(self):
        signatures=[]
        for location in library.LOCATIONS:
            s=Simulation(dict(location=location,drones=2,time_limit=30))
            signatures.append((len(s.world()['buildings']),max(s.world()['relief'])))
            for scenario in SCENARIOS:
                s=Simulation(dict(location=location,scenario=scenario,drones=2,time_limit=30))
                while s.status!='finished':s.step()
                self.assertGreater(s.metrics()['distance'],0)
                for p in s.truth()['victims']:
                    self.assertEqual('health' in p,scenario in ('oorlog','front','aanslag'))
                    self.assertEqual('side' in p,scenario in ('oorlog','front'))
                    self.assertEqual(p['y'],s._world.ground(p['x'],p['z']))
        self.assertEqual(len(set(signatures)),3)

    def test_bundled_tilburg_location(self):
        key='2fb3857b65d849588d69a6cddc7894c5'
        with tempfile.TemporaryDirectory() as tmp, patch.object(library,'DATA',Path(tmp)):
            self.assertIn(key,library.catalog('locations'))
            self.assertTrue(library.find('locations',key,'.glb').is_file())
            for dynamics in ('static','dynamic'):
                s=Simulation(dict(location=key,area=360,drones=2,time_limit=30,person_dynamics=dynamics))
                self.assertEqual(s.world()['location_name'],'Tilburg Station 360 m (luchtfoto)')
                while s.status!='finished':s.step()
                self.assertGreater(s.metrics()['distance'],0)
                for p in s.truth()['victims']:
                    self.assertEqual(p['y'],s._world.ground(p['x'],p['z']))

    def test_area_changes_sectors_and_positions(self):
        a,b=(Simulation(dict(area=n)) for n in (120,360))
        self.assertNotEqual(a.world()['sectors'],b.world()['sectors'])
        self.assertNotEqual(a.truth(),b.truth())
        self.assertTrue(all(max(abs(p['x']),abs(p['z']))<=59 for p in a.truth()['victims']))

    def test_closed_area_and_terrain(self):
        item=dict(name='Test',credit='Eigen test',settings=dict(size=240,baseX=-45,baseZ=28,wreckX=35,wreckZ=32),
                  terrain=[0]*3600,surface=[0]*3600,zones=[dict(kind='closed',x=-20,z=21,w=6,d=16,h=10)])
        for j in range(60):
            for i in range(45,48):item['terrain'][j*60+i]=40
        s=Simulation(dict(drones=1,location='a'*32),imported=item)
        self.assertFalse(s._world.visible(53,18,5,87,6))
        s.waypoint(1,10,21,18)
        for _ in range(200):
            s.step();d=s.drones[0];self.assertFalse(s._world.forbidden(d.x,d.z))
        self.assertAlmostEqual(s.drones[0].x,10,delta=2)
        with self.assertRaises(ValueError):s.waypoint(1,-20,21,55)

    def test_recorder_seek_abort_and_policy(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(library,'DATA',Path(tmp)):
            policy=library.algorithm(dict(name='Zigzag',description='Drie keerpunten',rule=dict(distance=1,seen=2,
                    score='afstand + 2 * dekking - dx',path=[[0,.3],[.3,0],[-.3,-.2]],reverse=False)))
            k=library.save('algorithms',policy)
            s=Simulation(dict(strategy=k,drones=2))
            r=replay.Recorder(s)
            try:
                for _ in range(40):s.step()
                r.capture(s);s.pause();s.abort()
                self.assertEqual(s.status,'running')
                while s.status!='finished':s.step()
                r.capture(s)
                key=next(iter(library.catalog('replays')))
                self.assertEqual(replay.frame(key,'0')['discovered'],[])
                self.assertGreater(len(replay.frame(key,'1')['discovered']),0)
                self.assertTrue(replay.frame(key,'2')['aborted'])
                self.assertEqual(replay.frame(key,'2')['algorithm_version'],policy['version'])
                self.assertTrue(all(d.mode=='landed' for d in s.drones))
            finally:r.close()
        with self.assertRaises(ValueError):score('__import__("os")',{})

