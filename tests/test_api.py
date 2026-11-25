"""Integratie via echte HTTP-verzoeken, zonder browser of internet."""

import csv
import io
import json
import threading
import time
import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from server import Mission, Server
from sim import library


class APITest(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        store=patch.object(library,'DATA',Path(temp.name));store.start()
        self.addCleanup(store.stop)
        self.mission = Mission()
        self.server = Server(("127.0.0.1", 0), self.mission)
        self.thread = threading.Thread(target=self.server.serve_forever, daemon=True)
        self.thread.start()
        self.base = f"http://127.0.0.1:{self.server.server_port}"

    def tearDown(self):
        self.server.shutdown()
        self.server.server_close()
        self.thread.join(2)

    def call(self, path, body=None):
        data = json.dumps(body).encode() if body is not None else None
        req = Request(self.base + "/api/" + path, data=data, headers={"Content-Type": "application/json"})
        with urlopen(req, timeout=10) as res:
            return json.load(res)

    def test_mission_clock_export_and_reset(self):
        first = self.call("state")
        self.assertEqual(len(first["drones"]), 8)
        self.assertEqual(len(self.call("instructor/truth")["victims"]), 500)
        self.assertNotIn("victims", self.call("world"))
        self.assertIsNone(first["metrics"]["first"])
        self.call("params", {"rate": 8})
        self.call("start", {})
        time.sleep(.27)
        paused = self.call("pause", {})
        self.assertGreater(paused["time"], 0)
        time.sleep(.15)
        self.assertEqual(self.call("state")["metrics"], paused["metrics"])
        self.assertEqual(self.call("step", {})["time"], paused["time"] + .25)
        self.call("params", {"smoke": 83})
        saved = self.call("export.json")
        self.assertTrue(saved["modified"])
        self.assertEqual(saved["initial_config"]["smoke"], 32)
        self.assertTrue(saved["changes"])
        with urlopen(self.base + "/api/export.csv") as res:
            rows = list(csv.DictReader(io.StringIO(res.read().decode("utf-8-sig"))))
        fields = {(r["section"], r["field"]): r["value"] for r in rows}
        self.assertEqual(fields["config", "smoke"], "83")
        self.assertEqual(fields["run", "seed"], "42")
        self.assertIn(("metrics", "overlap"), fields)
        reset = self.call("reset", {})
        self.assertEqual(reset["time"], 0)
        self.assertEqual(reset["config"]["smoke"], 32)
        self.assertEqual(reset["metrics"], first["metrics"])
        self.assertGreater(reset["revision"], first["revision"])

    def test_external_commands_and_error_atomicity(self):
        initial = self.call("state")
        obs = self.call("drones/1/observations")
        self.assertNotIn("victims", obs)
        point = {"x": 8, "z": -24, "altitude": 27}
        self.call("drones/1/waypoint", point)
        for _ in range(12):
            stepped = self.call("step", {})
        drone = stepped["drones"][0]
        self.assertNotEqual((drone["x"], drone["y"], drone["z"]),
                            tuple(initial["drones"][0][k] for k in ("x","y","z")))
        self.assertTrue(stepped["modified"])
        self.call("drones/1/release", {})
        before = self.call("state")
        for path, payload in (("params", {"smoke": 0, "victims": 699}), ("reset", {"drones": -2}),
                              ("drones/1/waypoint", {**point, "altitude": -1}), ("params", {"speed": True})):
            with self.assertRaises(HTTPError) as caught:
                self.call(path, payload)
            self.assertEqual(caught.exception.code, 400)
        after = self.call("state")
        self.assertEqual(before["config"], after["config"])
        self.assertEqual(before["revision"], after["revision"])
        log = self.call("events")
        self.assertEqual(self.call("events?offset=" + str(log["next_offset"]))["events"], [])

    def test_paired_runs_ignore_live_edits_and_leave_mission_in_place(self):
        self.call("reset", {"time_limit": 30, "drones": 2})
        self.call("step", {})
        self.call("params", {"visibility": 20})
        before = self.call("state")
        self.call("compare", {})
        deadline = time.monotonic() + 45
        while time.monotonic() < deadline:
            job = self.call("compare")
            if job["status"] != "running":
                break
            time.sleep(.1)
        self.assertEqual(job["status"], "done", job)
        self.assertTrue(job["source_modified"])
        self.assertEqual([r["strategy"] for r in job["runs"]], ["baseline", "cooperative"])
        for run in job["runs"]:
            self.assertEqual(run["initial_config"]["visibility"], 360)
            self.assertFalse(run["modified"])
        self.assertEqual(self.call("state"), before)

    def test_local_origin_only_and_no_project_file_access(self):
        req = Request(self.base + "/api/start", data=b"{}",
                      headers={"Origin":"https://example.org", "Content-Type":"application/json"})
        with self.assertRaises(HTTPError) as caught:
            urlopen(req)
        self.assertEqual(caught.exception.code, 403)
        with self.assertRaises(HTTPError) as caught:
            urlopen(self.base + "/../server.py")
        self.assertEqual(caught.exception.code, 404)
        for path in ("/", "/vendor/three.module.js", "/vendor/three.core.min.js"):
            with urlopen(self.base + path) as res:
                self.assertEqual(res.status, 200)
