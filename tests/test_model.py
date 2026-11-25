import math
import unittest
from itertools import combinations
from types import SimpleNamespace

from sim import PARAMETERS, Simulation
from sim.physics import DT, effective_sensor, sensed
from sim.world import Obstacle, SpatialIndex, World


def advance(sim, seconds):
    for _ in range(round(seconds / DT)):
        sim.step()


def finish(sim):
    while sim.status != "finished":
        sim.step()
    return sim.results()


class MissionTests(unittest.TestCase):
    def test_seed_zero_and_state_reproducibility(self):
        a = Simulation({"seed": 0})
        b = Simulation({"seed": 0})
        initial = a.state()
        self.assertEqual(a.truth(), b.truth())
        self.assertNotEqual(a.truth(), Simulation({"seed": 1}).truth())
        self.assertEqual(finish(a), finish(b))
        self.assertEqual(initial, Simulation({"seed": 0}).state())
        # Cone sensors and dwell can leave people unseen after every lane was flown.
        self.assertIn(a.reason, ("Zoekmissie voltooid", "Alle zoekbanen afgewerkt"))
        self.assertGreater(a.metrics()['found'],0)
        self.assertEqual(a.metrics()['available'],0)

    def test_two_strategies_same_world_different_actions(self):
        a = Simulation()
        b = Simulation({"strategy":"baseline"})
        self.assertEqual(a.world(), b.world())
        self.assertEqual(a.truth(), b.truth())
        advance(a, 5)
        advance(b, 5)
        self.assertNotEqual(a.drones[0].target,b.drones[0].target)
        tasks = [d.sector for d in a.drones]
        self.assertNotIn(None,tasks)
        self.assertEqual(len(tasks),len(set(tasks)))

    def test_perception_does_not_reveal_hidden_people(self):
        sim = Simulation()
        self.assertEqual(len(sim.truth()["victims"]), 500)
        self.assertNotIn("victims", sim.world())
        self.assertFalse(sim.state()["found"])
        self.assertEqual(sim.observations(1)["observed"], [])
        sim.step()
        self.assertTrue(all(d.sector for d in sim.drones))
        self.assertFalse(any(d.seen for d in sim.drones))

    def test_real_sensor_with_building_and_range(self):
        world = World.__new__(World)
        world.public={'wreck':{'x':0,'z':0}}
        world.index,world.person_index,world.cell_index = SpatialIndex(),SpatialIndex(),SpatialIndex()
        wall = Obstacle(8,0,3,12,20)
        world.index.add(wall,6,-6,10,6)
        for i,x,z in ((1,16,0),(2,-16,0),(3,100,0)):
            world.person_index.add((i,x,z),x,z,x,z)
            world.cell_index.add((i,x,z),x,z,x,z)
        d = SimpleNamespace(x=0,y=15,z=0,id=1,cells=set(),seen=set())
        config = Simulation({"smoke":0,"light":100}).config
        for second in range(1,21):
            cells,people = sensed(world,config,d,second)
            d.cells.update(cells)
            d.seen.update(people)
        self.assertEqual(d.cells,{2})
        self.assertEqual(d.seen,{2})
        self.assertTrue(world.visible(0,52,0,16,0))  # boven de muur kijken
        self.assertFalse(world.visible(0,15,0,16,0))
        d.y = 59
        self.assertEqual(sensed(world,config,d,22),(set(),set()))

    def test_weather_sensor_effects_and_lighting(self):
        cfg = Simulation().config
        initial,_ = effective_sensor(cfg,0,0)
        for patch in ({"visibility":35},{"light":10},{"smoke":100},{"sensor":25}):
            narrow,_ = effective_sensor(dict(cfg,**patch),0,0)
            self.assertLess(narrow,initial,patch)
        near,_ = effective_sensor(dict(cfg,smoke=100),0,0)
        far,_ = effective_sensor(dict(cfg,smoke=100),110,100)
        self.assertLess(near,far)

    def test_offline_buffer_reconnect_and_duplicate_accounting(self):
        s = Simulation({"drones":2, "comm":16})
        for d in s.drones:
            s.waypoint(d.id,20,28,18)
        advance(s,20)
        self.assertTrue(all(not d.connected for d in s.drones))
        self.assertGreater(s.metrics()["found"],s.metrics()["shared"])
        self.assertEqual(s.observations(1)["shared"],[])
        with self.assertRaises(ValueError):
            s.waypoint(1,1,3,16)
        s.set_params({"comm":350})
        s.step()
        union = set.union(*(d.seen for d in s.drones))
        self.assertEqual(s.metrics()["shared"],len(union))
        self.assertLess(len(union),sum(len(d.seen) for d in s.drones))
        self.assertTrue(any("weer verbinding" in e["text"] for e in s.events))

    def test_radio_noise_and_lease_expiry(self):
        s = Simulation({"scenario":"rookfront"})
        finish(s)
        self.assertEqual(s.reason, "Alle zoekbanen afgewerkt")
        self.assertLess(s.metrics()["shared"], s.config["victims"])
        self.assertTrue(any("15 s zonder" in e["text"] for e in s.events))
        self.assertTrue(any("neemt sector" in e["text"] for e in s.events))
        d = Simulation({"dropout":100})
        advance(d,1)
        self.assertFalse(any(u.connected for u in d.drones))
        d.set_params({"dropout":0})
        advance(d,4)
        self.assertTrue(all(u.connected for u in d.drones))

    def test_battery_returns_and_transfers_job(self):
        s = Simulation()
        advance(s,8)
        # A single depleted aircraft frees its task while the rest can take it over.
        s.drones[0].battery=15
        finish(s)
        self.assertTrue(any("neemt sector" in e["text"] and "lage batterij" in e["text"] for e in s.events))
        self.assertTrue(all(d.mode=="landed" and d.battery>0 for d in s.drones))
        empty=Simulation()
        advance(empty,8)
        for d in empty.drones:d.battery=15
        finish(empty)
        self.assertEqual(empty.reason,'Geen inzetbare drones meer')

    def test_wind_abort_and_time_limit(self):
        s = Simulation()
        advance(s,8)
        s.set_params({"wind_limit":4,"wind":9})
        s.step()
        self.assertTrue(all(d.mode=="return" for d in s.drones))
        finish(s)
        self.assertEqual(s.metrics()["available"],0)
        limited = Simulation({"time_limit":30})
        finish(limited)
        self.assertEqual((limited.time,limited.reason),(30,"Tijdslimiet bereikt"))

    def test_waypoint_ownership_and_settings_history(self):
        s = Simulation({"drones":1})
        s.set_params({"speed":12})
        self.assertFalse(s.modified)
        self.assertEqual(s.initial_config["speed"],12)
        s.waypoint(1,5,28,16)
        advance(s,19)
        d = s.drones[0]
        self.assertEqual(d.mode,"external")
        self.assertIsNone(d.sector)
        self.assertLess(math.dist((d.x,d.y,d.z),(5,16,28)),1)
        s.set_params({"wind":5})
        self.assertTrue(s.modified)
        self.assertEqual(s.changes[-1]["time"],19)
        self.assertEqual(s.changes[-1]["before"]["wind"],3)
        s.release(1)
        s.step()
        self.assertEqual(d.mode,"auto")
        self.assertIsNotNone(d.sector)

    def test_direction_speed_altitude_and_consumption(self):
        def flight(**params):
            sim = Simulation(dict(drones=1,**params))
            sim.waypoint(1,67,28,22)
            advance(sim,8)
            return sim.drones[0]
        self.assertGreater(flight(wind=9,wind_dir=90).x, flight(wind=9,wind_dir=270).x)
        self.assertGreater(flight(speed=14).x,flight(speed=4).x)
        # Tegenwind kost energie; meewind mag dankzij translatielift goedkoper zijn (zie weather.drag_factor).
        self.assertLess(flight(wind=9,wind_dir=270).battery,flight(wind=0).battery)
        self.assertLess(flight(battery=20).battery,flight(battery=6).battery)
        high,low = Simulation({"altitude":34}),Simulation({"altitude":9})
        advance(high,15)
        advance(low,15)
        self.assertGreater(high.drones[0].y,low.drones[0].y+15)

    def test_obstacle_clearance_and_fleet_separation(self):
        s = Simulation({"altitude":8,"drones":30,"victims":700,"time_limit":30})
        while s.status!="finished":
            s.step()
            for d in s.drones:
                self.assertGreaterEqual(d.y,s._world.height(d.x,d.z,.8))
            for d,f in combinations(s.drones,2):
                self.assertGreaterEqual(math.dist((d.x,d.y,d.z),(f.x,f.y,f.z)),1.55-1e-7)

    def test_metrics_from_real_accumulators(self):
        s = Simulation()
        self.assertIsNone(s.metrics()["overlap"])
        self.assertIsNone(s.metrics()["first"])
        advance(s,18)
        m = s.metrics()
        cells = set.union(*(d.cells for d in s.drones))
        overlaps = [c for c in cells if sum(c in d.cells for d in s.drones)>1]
        self.assertEqual(m["coverage"], round(100*len(cells)/len(s.world()["searchable_cells"]),2))
        self.assertEqual(m["overlap"], round(100*len(overlaps)/len(cells),2))
        self.assertEqual(m["distance"], round(sum(d.distance for d in s.drones),2))
        self.assertEqual(m["energy"], round(sum(100-d.battery for d in s.drones),3))
        self.assertGreater(m["first"],0)

    def test_speed_multiplier_changes_only_wall_clock(self):
        a,b = Simulation({"rate":.5}),Simulation({"rate":16})
        advance(a,12)
        advance(b,12)
        self.assertEqual(a.metrics(),b.metrics())
        self.assertEqual(a.time,12)
        self.assertEqual(a.status,"paused")
        a.start()
        a.pause()
        self.assertEqual(a.time,12)
        self.assertEqual(a.status,"paused")

    def test_input_contract_is_atomic(self):
        sim = Simulation()
        before = sim.config.copy()
        for cfg in ({"drones":31},{"seed":-1},{"victims":2.5},{"scenario":"?"},{"wind":float("nan")},
                    {"battery":True},{"seed":False},{"sensor":10**500},{"bogus":12}):
            with self.assertRaises(ValueError):
                Simulation(cfg)
        for cfg in ({"drones":8},{"speed":8,"light":0},{"seed":42}):
            with self.assertRaises(ValueError):
                sim.set_params(cfg)
            self.assertEqual(sim.config, before)
        with self.assertRaises(ValueError):
            sim.waypoint(1,float("inf"),0,15)
        b = sim.world()["buildings"][0]
        with self.assertRaises(ValueError):
            sim.waypoint(1,b["x"],b["z"],4)
        with self.assertRaises(ValueError):
            sim.observations(0)
        self.assertEqual(len(Simulation({"drones":1,"victims":300}).truth()["victims"]),300)
        self.assertTrue(all("restart" in p and "unit" in p for p in PARAMETERS.values()))


if __name__ == "__main__":
    unittest.main()
