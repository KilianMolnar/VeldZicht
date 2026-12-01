import threading
import unittest
from unittest.mock import patch

from sim import Simulation
from sim.batch import Batch, simulate


class BatchSettingsTest(unittest.TestCase):
    def test_paired_runs_use_applied_mission_settings(self):
        mission = Simulation(dict(scenario="rookfront", seed=77, drones=2, time_limit=90))
        mission.set_params({"wind": 8.5})
        batch = Batch(threading.Event())
        options = dict(methods=["baseline", "linear"], worlds=2, iterations=2, duration=30)
        with patch("sim.batch.threading.Thread") as thread:
            snapshot = batch.start(options, mission.config)
            tasks = list(thread.call_args.kwargs["args"][0])
        self.assertEqual(snapshot["total"], 8)
        mission.set_params({"wind": 3})
        config = snapshot["settings"]["config"]
        self.assertEqual((config["scenario"], config["wind"], config["drones"]), ("rookfront", 8.5, 2))
        self.assertEqual(config["fleet"], mission.config["fleet"])
        self.assertEqual((config["time_limit"], mission.config["time_limit"]), (30, 90))
        self.assertEqual([(s,i,m) for _,s,i,m in tasks],
                         [(s,i,m) for s in (77,78) for i in (1,2) for m in options["methods"]])
        first, other_method, next_iteration = map(simulate, tasks[:3])
        self.assertEqual(first["observation_seed"], other_method["observation_seed"])
        self.assertNotEqual(first["observation_seed"], next_iteration["observation_seed"])
        self.assertEqual(first, simulate(tasks[0]))
