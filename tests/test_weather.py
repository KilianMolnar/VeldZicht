import os
import sys
import unittest
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import weerbron
from sim import Simulation
from sim.config import configuration
from sim.physics import effective_sensor, ground_speed
from sim.weather import capacity_factor, drag_factor, thermal_contrast, wind_at


def advance(sim, seconds):
    for _ in range(int(seconds/Simulation.dt)):
        sim.step()


class WindTests(unittest.TestCase):
    def test_crosswind_costs_ground_speed_and_tailwind_never_exceeds_cruise(self):
        calm = ground_speed(10, 16, 1, 0, 0, 0)
        cross = ground_speed(10, 12, 1, 0, 0, 9)
        head = ground_speed(10, 16, 1, 0, -9, 0)
        tail = ground_speed(10, 16, 1, 0, 9, 0)
        self.assertEqual(calm, 10)
        self.assertLess(cross, 10)
        self.assertLess(head, cross+3)
        self.assertEqual(tail, 10)
        self.assertGreaterEqual(ground_speed(10, 5, 1, 0, -20, 0), 1.0)

    def test_gusts_are_reproducible_and_bounded(self):
        cfg = configuration(dict(wind=6, gusts=14))
        speeds = [wind_at(cfg, t/4)[2] for t in range(2000)]
        self.assertEqual(speeds, [wind_at(cfg, t/4)[2] for t in range(2000)])
        self.assertGreaterEqual(min(speeds), 6-1e-9)
        self.assertLessEqual(max(speeds), 14+1e-9)
        self.assertGreater(max(speeds)-min(speeds), 4)
        steady = configuration(dict(wind=6, gusts=0))
        self.assertTrue(all(abs(wind_at(steady, t)[2]-6) < 1e-9 for t in range(100)))

    def test_power_curve_has_translational_lift_and_drag(self):
        self.assertLess(drag_factor(8), drag_factor(0))
        self.assertGreater(drag_factor(18), drag_factor(8))

    def test_gust_peak_triggers_wind_limit(self):
        s = Simulation(dict(drones=2))
        s.start()
        advance(s, 3)
        s.set_params(dict(wind=5, gusts=20, wind_limit=16))
        advance(s, 1)
        self.assertTrue(all(d.mode in ("return", "landed") for d in s.drones))


class RainTemperatureTests(unittest.TestCase):
    def test_rain_shrinks_sensor_and_triggers_rain_limit(self):
        dry, _ = effective_sensor(configuration({}), 0, 0)
        wet, _ = effective_sensor(configuration(dict(rain=8)), 0, 0)
        self.assertLess(wet, dry*.75)
        s = Simulation(dict(drones=2))
        s.start()
        advance(s, 3)
        s.set_params(dict(rain=6, rain_limit=4))
        advance(s, 1)
        self.assertTrue(all(d.mode in ("return", "landed") for d in s.drones))

    def test_cold_reduces_battery_and_heat_reduces_thermal_contrast(self):
        self.assertEqual(capacity_factor(dict(temperature=25)), 1)
        self.assertAlmostEqual(capacity_factor(dict(temperature=0)), .76)
        self.assertEqual(capacity_factor(dict(temperature=-40)), .45)
        self.assertLess(thermal_contrast(dict(temperature=35)), thermal_contrast(dict(temperature=10)))

        def flight(**params):
            sim = Simulation(dict(drones=1, **params))
            sim.waypoint(1, 67, 28, 22)
            advance(sim, 8)
            return sim.drones[0].battery
        self.assertLess(flight(temperature=-5), flight(temperature=20))


class LiveWeatherTests(unittest.TestCase):
    def test_open_meteo_mapping_clamps_and_flips_direction(self):
        current = dict(temperature_2m=6.1, precipitation=.1, wind_speed_10m=2.2, wind_direction_10m=53,
                       wind_gusts_10m=4.5, visibility=17980.0, is_day=1, shortwave_radiation=9.0)
        p = weerbron.to_parameters(current)
        self.assertEqual(p["wind"], 2.0)
        self.assertEqual(p["gusts"], 4.5)
        self.assertEqual(p["wind_dir"], 233)
        self.assertEqual(p["visibility"], 600)
        self.assertEqual(p["rain"], .1)
        self.assertTrue(30 <= p["light"] <= 45)
        storm = weerbron.to_parameters(dict(current, wind_speed_10m=40, wind_gusts_10m=None, is_day=0, temperature_2m=-30))
        self.assertEqual((storm["wind"], storm["gusts"], storm["light"], storm["temperature"]), (24, 35, 8, -20))
        configuration(p)  # binnen alle parametergrenzen

    def test_invalid_coordinates_are_rejected(self):
        for lat, lon in (("x", 5), (91, 5), (52, 181)):
            with self.assertRaises(ValueError):
                weerbron.coordinates(lat, lon)


class DeconflictionTests(unittest.TestCase):
    def test_head_on_drones_pass_each_other_instead_of_freezing(self):
        """Regressie: twee drones die frontaal op 1,55 m van elkaar kwamen, bevroren voorgoed."""
        for dy in (0.0, -0.42, 0.42):
            s = Simulation(dict(drones=2, wind=0, gusts=0))
            w = s._world
            z = next(z for z in range(-100, 101, 5) if max(w.height(x, z, 2) for x in range(-40, 41)) < 20)
            a, b = s.drones
            s.waypoint(1, 35, z, 30)
            s.waypoint(2, -35, z, 30)
            a.x, a.y, a.z = -2.0, 30.0, float(z)
            b.x, b.y, b.z = 2.0, 30.0+dy, float(z)+.3
            advance(s, 25)
            self.assertGreater(a.x, 25, f"drone 1 kwam niet langs (dy={dy})")
            self.assertLess(b.x, -25, f"drone 2 kwam niet langs (dy={dy})")


class SearchCompletenessTests(unittest.TestCase):
    def test_dense_city_search_finds_nearly_everyone_and_lands(self):
        """Regressie: in dichte bebouwing bleef tot 12% onontdekt (cellen met een dak in het midden
        telden niet als zoekbaar, en zonder nazoek kreeg een korte blik maar één kans)."""
        s = Simulation(dict(location="centrum", seed=42))
        s.start()
        while s.status == "running":
            s.step()
        self.assertGreaterEqual(len(s.local_seen), .99*s.config["victims"])
        self.assertTrue(all(d.mode in ("landed", "failed") for d in s.drones))
        self.assertTrue(any("Nazoek" in e["text"] for e in s.events) or s.reason == "Zoekmissie voltooid")


if __name__ == "__main__":
    unittest.main()
