"""Beweging, contactepisodes, kennisgrenzen en regressie van de statische missie."""
from math import atan2, cos, hypot, pi, sin
import unittest

from sim import Simulation
from sim.physics import DT
from sim.tracking import Tracking
from sim import perception
from types import SimpleNamespace


class PersonDynamicsTests(unittest.TestCase):
    def test_static_and_paired_initial_conditions(self):
        a=Simulation({'seed':7})
        b=Simulation({'seed':7,'person_dynamics':'static'})
        c=Simulation({'seed':7,'person_dynamics':'dynamic'})
        truth=a.truth()['victims']
        self.assertEqual(truth,c.truth()['victims'])
        for _ in range(48):
            a.step();b.step();c.step()
        self.assertEqual(a.truth()['victims'],truth)
        self.assertEqual(a.results(),b.results())
        self.assertNotEqual(c.truth()['victims'],truth)

    def test_reproducibility_and_observation_boundary(self):
        sims=[Simulation(dict(seed=33,person_dynamics='dynamic',comm=400)) for _ in range(2)]
        for s in sims:
            for _ in range(60):s.step()
        a,b=sims
        self.assertEqual(a.truth(),b.truth())
        self.assertEqual(a.results(),b.results())
        self.assertTrue(a.shared_observations)
        for p in a.observations(1)['shared']:
            self.assertTrue({'profile','target','route','features','side'}.isdisjoint(p))
            self.assertLessEqual(p['last_seen'],a.time)
        # Optical knowledge remains at the last measured location after all sensors go dark.
        for d in a.drones:
            for sensor in d.sensors:sensor['enabled']=False
        old=a.state()['found']
        for _ in range(20):a.step()
        self.assertEqual(old,a.state()['found'])
        positions={p['id']:(p['x'],p['z']) for p in a.truth()['victims']}
        self.assertTrue(any(positions[p['id']]!=(p['x'],p['z']) for p in old))

    def test_limits_clearance_and_immobility(self):
        for location in ['wijk','bergen']:
            s=Simulation(dict(person_dynamics='dynamic',area=120,victims=700,walk_speed=1.8,crawl_speed=.45,location=location))
            crowd=s.crowd
            for tick in range(1,81):
                before=[(p.x,p.z,p.speed,p.heading) for p in crowd.walkers]
                crowd.advance(tick*DT)
                for p,(x,z,speed,heading) in zip(crowd.walkers,before):
                    self.assertFalse(s._world.solid(p.x,p.z))
                    self.assertLess(max(abs(p.x),abs(p.z)),s._world.size/2)
                    if p.profile=='deceased':
                        self.assertEqual((x,z),(p.x,p.z))
                        continue
                    injured=p.profile=='injured'
                    self.assertLessEqual(p.speed,.45 if injured else 1.8)
                    self.assertAlmostEqual(p.speed*DT,hypot(p.x-x,p.z-z),places=8)
                    self.assertLessEqual(abs(p.heading-heading),(.8 if injured else 1.6)*DT+1e-8)
                    dv=hypot(p.speed*sin(p.heading)-speed*sin(heading),p.speed*cos(p.heading)-speed*cos(heading))
                    self.assertLessEqual(dv,(.45 if injured else 1.4)*DT+1e-8)
                    for n in crowd.grid.near(p.x,p.z,.5):
                        if n.id!=p.id:self.assertGreaterEqual(hypot(n.x-p.x,n.z-p.z)+1e-8,n.radius+p.radius)
            for key in ('injured','healthy','shelter'):self.assertGreater(crowd.totals[key],0)

    def test_events_distinguish_miss_from_lost_line_of_sight(self):
        tracker=Tracking()
        drone=SimpleNamespace(sensor_visible={3},sensor_hits={3})
        tracker.record(1,[drone])
        drone.sensor_hits.clear();tracker.record(2,[drone])
        self.assertFalse(tracker.lost)
        drone.sensor_visible.clear();tracker.record(3,[drone])
        self.assertEqual(tracker.lost,{3})
        drone.sensor_visible={3};drone.sensor_hits={3};tracker.record(4,[drone])
        self.assertEqual([r['kind'] for r in tracker.events],['first_contact','lost','reacquired'])
        self.assertEqual(tracker.metrics(1)['redetection_delay_s'],3)
        self.assertEqual(tracker.metrics(1)['visible_person_time_pct'],75)

    def test_shelter_has_no_visibility_override(self):
        from test_equipment import flat, drone, look
        from sim.world import Obstacle
        from sim.config import configuration
        world=flat();world.victims[1]['profile']='shelter'
        d=drone('wide',18);d.x=-12
        c=configuration(dict(light=100,smoke=0,person_dynamics='dynamic'))
        look(world,c,d,1);self.assertIn(1,d.sensor_visible)
        wall=Obstacle(-6,0,2,8,24)
        world.index.add(wall,-7,-4,-5,4)
        d.sensor_visible.clear();look(world,c,d,2);self.assertNotIn(1,d.sensor_visible)
        self.assertIn(1,world.victims)
        world.index.buckets.clear();look(world,c,d,3);self.assertIn(1,d.sensor_visible)

    def test_large_mission_completes(self):
        s=Simulation(dict(person_dynamics='dynamic',drones=30,victims=700,time_limit=30))
        while s.status!='finished':s.step()
        self.assertEqual(s.time,30)
        self.assertEqual(sum(p['count'] for p in s.results()['person_profiles'].values()),700)
        self.assertGreater(s.metrics()['found'],0)
