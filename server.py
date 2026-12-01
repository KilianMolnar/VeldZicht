"""Loopback HTTP service for the Veldmeer search-and-rescue simulator."""

import argparse
import csv
import io
import json
import re
import socket
import threading
import time
import traceback
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import parse_qs, urlsplit
from urllib.request import urlopen

from sim import library, replay, equipment
import weerbron
from sim import PARAMETERS, SCENARIOS, Simulation
from sim.batch import Batch


ROOT = Path(__file__).resolve().parent
WEB = ROOT / "web"
DT = Simulation.dt
STRATEGIES = {"cooperative": "Dynamische taakverdeling", "baseline": "Vaste zoekbanen"}
MIME = {".html": "text/html; charset=utf-8", ".js": "text/javascript; charset=utf-8",
        ".css": "text/css; charset=utf-8", ".svg": "image/svg+xml", ".png": "image/png",
        ".ico": "image/x-icon", ".woff2": "font/woff2"}


class Conflict(ValueError):
    pass


def checked_keys(data, allowed, required=()):
    extra = data.keys() - set(allowed)
    missing = set(required) - data.keys()
    if extra:
        raise ValueError("Onbekende velden: " + ", ".join(sorted(extra)))
    if missing:
        raise ValueError("Ontbrekende velden: " + ", ".join(sorted(missing)))


class Mission:
    def __init__(self, config=None):
        self.sim = Simulation(config)
        self.recorder=replay.Recorder(self.sim)
        self.lock = threading.RLock()
        self.shutdown = threading.Event()
        self.batch = Batch(self.shutdown)
        self.revision = 1
        self.error = None
        self.last_clock = time.monotonic()
        self.accumulated = 0.0
        self.comparison = self.empty_comparison()
        self.clock = threading.Thread(target=self._clock, daemon=True, name="mission-clock")
        self.clock.start()

    @staticmethod
    def empty_comparison():
        return {"status": "idle", "progress": 0, "runs": []}

    def state(self):
        return dict(self.sim.state(), revision=self.revision, error=self.error)

    def _clock(self):
        while not self.shutdown.wait(0.02):
            with self.lock:
                now = time.monotonic()
                elapsed = now - self.last_clock
                self.last_clock = now
                if self.sim.status != "running":
                    continue
                # Sleep/resume of the host should never skip a whole mission.
                self.accumulated += min(elapsed, 1.0) * self.sim.config["rate"]
                try:
                    while self.accumulated >= DT and self.sim.status == "running":
                        self.advance()
                        self.accumulated -= DT
                except Exception:
                    traceback.print_exc()
                    self.sim.pause()
                    self.error = "Model gestopt door een interne fout. Bekijk het terminalvenster en reset de missie."

    def advance(self):
        self.sim.step()
        if self.sim.tick%4==0 or self.sim.status=="finished":
            self.recorder.capture(self.sim)

    def replace(self,new):
        recorder=replay.Recorder(new)
        self.recorder.close()
        self.recorder=recorder
        self.sim=new
        self.revision+=1
        self.error=None
        self.comparison=self.empty_comparison()
        self.accumulated=0
        self.last_clock=time.monotonic()

    def command(self, path, data):
        if path == "/api/batch":
            return self.batch.start(data, self.sim.config)
        if path == "/api/batch/stop":
            return self.batch.stop()
        # Caller serializes reads and writes. Replace a world only after validation.
        if path=='/api/equipment/save':
            return equipment.save(data)
        elif path=='/api/equipment/delete':
            checked_keys(data,('id',),('id',))
            library.read('loadouts',data['id'])
            library.path('loadouts',data['id']).unlink()
            return dict(deleted=True)
        elif path=='/api/equipment/preview':
            checked_keys(data,('loadout','conditions'),('loadout',))
            from sim.config import configuration
            config=configuration(data.get('conditions',{}))
            loadout=equipment.snapshot(data['loadout'])
            return dict(loadout=loadout,estimate=equipment.estimate(loadout,config))
        elif path=="/api/import":
            key,item,raw=library.imported(data)
            config={**self.sim.initial_config,"location":key,"area":item["settings"]["size"]}
            new=Simulation(config,imported=item)
            library.write(library.path("locations",key,".glb"),raw)
            library.save("locations",item,key)
            self.replace(new)
        elif path=="/api/defaults":
            config={"location":self.sim.config["location"],"scenario":self.sim.config["scenario"]}
            if config["location"] not in library.LOCATIONS:config["area"]=self.sim.config["area"]
            self.replace(Simulation(config))
        elif path=="/api/abort":
            self.sim.abort();self.last_clock=time.monotonic()
            self.recorder.capture(self.sim)
        elif path in ("/api/algorithms/test","/api/algorithms/add"):
            item=library.algorithm(data)
            from sim.strategies import PlanningView,cooperative
            view=PlanningView(1,1,0,0,self.sim._world.sectors,frozenset(),frozenset(),{}, {})
            name,points=cooperative(view,item['rule'])
            result=dict(sector=name,waypoints=points,version=item['version'])
            if path.endswith("/add"):result['id']=library.save("algorithms",item)
            return result
        elif path == "/api/reset":
            if "scenario" in data and data["scenario"] != self.sim.config["scenario"]:
                config = data
            else:
                config = {**self.sim.initial_config, **data}
            new = Simulation(config)
            self.replace(new)
        elif path == "/api/params":
            self.sim.set_params(data)
        elif path == "/api/compare":
            checked_keys(data, ())
            return self._compare()
        elif path in ("/api/start", "/api/pause", "/api/step"):
            checked_keys(data, ())
            if path == "/api/start":
                if self.error or self.sim.status == "finished":
                    raise Conflict("Reset eerst de missie.")
                self.sim.start()
                self.last_clock = time.monotonic()
            elif path == "/api/pause":
                self.sim.pause()
            else:
                if self.sim.status in ("running", "finished"):
                    raise Conflict("Doorstappen kan alleen voor de start of tijdens pauze.")
                self.advance()
        else:
            match = re.fullmatch(r"/api/drones/([1-9][0-9]*)/(waypoint|release|sensor)", path)
            if not match:
                raise KeyError
            drone_id, action = int(match[1]), match[2]
            if self.sim.status == "finished":
                raise Conflict("Deze missie is beëindigd.")
            if action == "waypoint":
                checked_keys(data, ("x", "z", "altitude"), ("x", "z", "altitude"))
                self.sim.waypoint(drone_id, data["x"], data["z"], data["altitude"])
            elif action=='sensor':
                self.sim.sensor(drone_id,data)
            else:
                checked_keys(data, ())
                self.sim.release(drone_id)
        if path not in ('/api/reset','/api/defaults','/api/import','/api/step','/api/abort'):
            self.recorder.capture(self.sim)
        return self.state()

    def _compare(self):
        if self.comparison["status"] == "running":
            raise Conflict("Er wordt al een vergelijking uitgevoerd.")
        job = {"status": "running", "progress": 0, "runs": [],
               "initial_config": dict(self.sim.initial_config),
               "source_modified": self.sim.state()["modified"]}
        self.comparison = job
        threading.Thread(target=self._run_pair, args=(job,), daemon=True,
                         name="strategy-comparison").start()
        return dict(job)

    def _run_pair(self, job):
        try:
            for i, strategy in enumerate(("baseline", "cooperative")):
                trial = Simulation({**job["initial_config"], "strategy": strategy})
                trial.start()
                while trial.status != "finished":
                    for _ in range(32):
                        trial.step()
                        if trial.status == "finished":
                            break
                    with self.lock:
                        if self.shutdown.is_set() or self.comparison is not job:
                            return
                        job["progress"] = int(50 * (i + trial.time / trial.config["time_limit"]))
                    time.sleep(0.001)
                result = trial.results()
                with self.lock:
                    job["runs"].append({k: result[k] for k in (
                        "strategy", "time", "reason", "metrics", "seed", "model_version",
                        "initial_config", "modified")})
            with self.lock:
                job.update(status="done", progress=100)
        except Exception as exc:
            traceback.print_exc()
            with self.lock:
                job.update(status="error", error=str(exc))


def result_csv(result):
    """Long format keeps units, empty measurements, and nested change records."""
    stream = io.StringIO(newline="")
    writer = csv.writer(stream)
    writer.writerow(["section", "id", "time_s", "field", "value", "unit"])
    units = {"time": "s", "first": "s", "distance": "m", "energy": "procentpunt",
             "coverage": "%", "overlap": "%"}
    def row(section, who, at, key, value, unit=""):
        if isinstance(value, (dict, list, tuple, bool)):
            value = json.dumps(value, ensure_ascii=False, allow_nan=False)
        writer.writerow([section, who, at, key, value, unit])
    for key in ("strategy", "seed", "model_version", "dt", "scenario", "status", "reason", "modified", "time"):
        row("run", "", "", key, result.get(key), "s" if key in ("dt", "time") else "")
    for section in ("initial_config", "config", "metrics"):
        for key, value in result[section].items():
            unit = units.get(key, "") if section == "metrics" else PARAMETERS.get(key, {}).get("unit", "")
            row(section, "", "", key, value, unit)
    for d in result["drones"]:
        for key, value in d.items():
            row("drone", d["id"], result["time"], key, value)
    for key in ("shared_ids", "observed_ids"):
        row("findings", "", result["time"], key, result[key])
    for profile, values in result.get("person_profiles",{}).items():
        for key,value in values.items():row("person_profiles",profile,result["time"],key,value)
    for section in ("changes", "events", "sensor_events", "person_events"):
        for i, record in enumerate(result[section]):
            for key, value in record.items():
                if key != "time":
                    row(section, i, record.get("time", ""), key, value)
    return stream.getvalue().encode("utf-8-sig")


class Server(ThreadingHTTPServer):
    daemon_threads = True
    allow_reuse_address = not hasattr(socket, "SO_EXCLUSIVEADDRUSE")

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

    def __init__(self, address, mission):
        self.mission = mission
        super().__init__(address, Handler)

    def server_close(self):
        self.mission.shutdown.set()
        with self.mission.lock:self.mission.recorder.close()
        super().server_close()


class Handler(BaseHTTPRequestHandler):
    server_version = "Veldzicht/3.1"

    def log_message(self, fmt, *args):
        if len(args) > 1 and str(args[1]).startswith(("4", "5")):
            super().log_message(fmt, *args)

    def reply(self, content, status=200, mime="application/json; charset=utf-8", filename=None):
        if not isinstance(content, bytes):
            content = json.dumps(content, ensure_ascii=False, allow_nan=False,
                                 separators=(",", ":")).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", mime)
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-cache")
        self.send_header("X-Content-Type-Options", "nosniff")
        if filename:
            self.send_header("Content-Disposition", f'attachment; filename="{filename}"')
        self.end_headers()
        self.wfile.write(content)

    def do_GET(self):
        self.dispatch(False)

    def do_POST(self):
        self.dispatch(True)

    def dispatch(self, post):
        try:
            host = self.headers.get("Host", "")
            allowed = {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"}
            if host not in allowed:
                return self.reply({"error": "Gebruik het lokale adres van deze toepassing."}, 403)
            origin = self.headers.get("Origin")
            if post and origin and origin != "http://" + host:
                return self.reply({"error": "Alleen verzoeken vanuit de lokale toepassing zijn toegestaan."}, 403)
            parsed = urlsplit(self.path)
            if not parsed.path.startswith("/api/"):
                if post:
                    return self.reply({"error": "Deze route ondersteunt alleen GET."}, 405)
                return self.static_file(parsed.path)
            if parsed.path == "/api/weather":
                if post:
                    return self.reply({"error": "Deze route ondersteunt alleen GET."}, 405)
                # Buiten de missielock: een trage weerdienst mag de simulatie niet ophouden.
                query = parse_qs(parsed.query)
                lat = query.get("lat", [weerbron.DEFAULT_LOCATION[0]])[0]
                lon = query.get("lon", [weerbron.DEFAULT_LOCATION[1]])[0]
                return self.reply(weerbron.fetch(lat, lon))
            mission = self.server.mission
            data = self.body() if post else None
            # Encode under the lock, then write to client without holding it.
            mime, filename = "application/json; charset=utf-8", None
            with mission.lock:
                if post:
                    result = mission.command(parsed.path, data)
                else:
                    result = self.read_api(mission, parsed)
                if parsed.path == "/api/export.csv":
                    payload, mime, filename = result_csv(result), "text/csv; charset=utf-8", "veldmeer-resultaten.csv"
                else:
                    payload = json.dumps(result, ensure_ascii=False, allow_nan=False,
                                         separators=(",", ":")).encode("utf-8")
                    if parsed.path == "/api/export.json":
                        filename = "veldmeer-resultaten.json"
            self.reply(payload, mime=mime, filename=filename)
        except Conflict as exc:
            self.reply({"error": str(exc)}, 409)
        except (ValueError, TypeError, IndexError, OverflowError) as exc:
            self.reply({"error": str(exc)}, 400)
        except KeyError:
            self.reply({"error": "Onbekende route of drone."}, 404)
        except ConnectionError as exc:
            self.reply({"error": str(exc)}, 502)
        except (BrokenPipeError, ConnectionResetError, ConnectionAbortedError):
            pass
        except Exception:
            traceback.print_exc()
            self.reply({"error": "Interne fout. Bekijk het terminalvenster."}, 500)

    def body(self):
        length = int(self.headers.get("Content-Length", 0))
        limit=35*1024**2 if self.path=='/api/import' else 512*1024
        if not 0 <= length <= limit:
            raise ValueError("Verzoek is te groot.")
        if length and self.headers.get_content_type() != "application/json":
            raise ValueError("Gebruik Content-Type: application/json.")
        data = json.loads(self.rfile.read(length)) if length else {}
        if not isinstance(data, dict):
            raise ValueError("Verwacht een JSON-object.")
        return data

    def read_api(self, mission, parsed):
        path, sim = parsed.path, mission.sim
        if path == "/api/batch":
            query = parse_qs(parsed.query)
            snapshot = mission.batch.snapshot(query.get("id", [""])[0], int(query.get("offset", [0])[0]))
            return dict(snapshot, mission_duration=sim.config["time_limit"])
        if path == "/api/schema":
            from sim.batch import METHODS
            return {"parameters":PARAMETERS,"scenarios":SCENARIOS,"batch_methods":METHODS,"strategies":{**STRATEGIES,**library.catalog("algorithms")},"locations":{**library.LOCATIONS,**library.catalog("locations")},"dt":DT,"equipment_version":equipment.VERSION}
        if path=='/api/equipment':return equipment.catalog()
        if path=='/api/person-study':
            return json.loads((ROOT/'docs'/'persoonsproef.json').read_text(encoding='utf-8'))
        if path=="/api/replays":return library.catalog("replays")
        m=re.fullmatch(r"/api/replays/([a-f0-9]{32})(?:/(world|results|[0-9]+))?",path)
        if m:return replay.frame(m[1],m[2]) if m[2] else library.read("replays",m[1])
        m=re.fullmatch(r"/api/locations/([a-f0-9]{32})",path)
        if m:return library.read("locations",m[1])
        if path == "/api/state":
            return mission.state()
        if path == "/api/world":
            return sim.world()
        if path == "/api/instructor/truth":
            return sim.truth()
        if path == "/api/events":
            offset = int(parse_qs(parsed.query).get("offset", ["0"])[0])
            if offset < 0:
                raise ValueError("offset moet minimaal nul zijn.")
            return {"events": sim.events[offset:], "next_offset": len(sim.events), "revision": mission.revision}
        if path in ("/api/results", "/api/export.json", "/api/export.csv"):
            return sim.results()
        if path == "/api/compare":
            return mission.comparison
        match = re.fullmatch(r"/api/drones/([1-9][0-9]*)/observations", path)
        if match:
            return sim.observations(int(match[1]))
        raise KeyError

    def static_file(self, path):
        model=re.fullmatch(r"/models/([a-f0-9]{32})\.glb",path)
        if model:
            file=library.find("locations",model[1],".glb")
            if not file.is_file():raise KeyError
            return self.reply(file.read_bytes(),mime="model/gltf-binary")
        relative = "index.html" if path == "/" else path.lstrip("/")
        target = (WEB / relative).resolve()
        if WEB not in target.parents or target.suffix not in MIME or not target.is_file():
            return self.reply({"error": "Bestand niet gevonden."}, 404)
        return self.reply(target.read_bytes(), mime=MIME[target.suffix])


def main():
    parser = argparse.ArgumentParser(description="Lokale DSCE-dronesimulatie")
    parser.add_argument("--port", type=int, default=8768)
    parser.add_argument("--open", action="store_true", help="Open het bedieningsscherm in de standaardbrowser")
    parser.add_argument("--scenario", type=Path, help="Pad naar een JSON-configuratie of eerdere JSON-export")
    args = parser.parse_args()
    if not 0 <= args.port <= 65535:
        parser.error("De poort moet tussen 0 en 65535 liggen.")
    # A second double-click should open the running control room and preserve its mission.
    if args.open and args.port and not args.scenario:
        url = f"http://127.0.0.1:{args.port}/"
        try:
            with urlopen(url + "api/schema", timeout=0.6) as response:
                if response.headers.get("Server", "").startswith(Handler.server_version + " "):
                    print("De bestaande missie is geopend.", flush=True)
                    webbrowser.open(url)
                    return
        except OSError:
            pass
    try:
        source = json.loads(args.scenario.read_text(encoding="utf-8-sig")) if args.scenario else {}
        if not isinstance(source, dict):
            raise ValueError("Een scenario moet een JSON-object zijn.")
        mission = Mission(source.get("initial_config", source))
    except (ValueError, OSError) as exc:
        parser.exit(1, f"Scenario laden mislukt: {exc}\n")
    try:
        with Server(("127.0.0.1", args.port), mission) as server:
            url = f"http://127.0.0.1:{server.server_port}/"
            print(f"Veldzicht | Dronesimulatie\nOpen {url} in je browser. Stop met Ctrl+C.", flush=True)
            if args.open:
                webbrowser.open(url)
            server.serve_forever()
    except OSError as exc:
        parser.exit(1, f"Starten mislukt: {exc}. Kies eventueel --port 8769.\n")
    except KeyboardInterrupt:
        pass
    finally:
        mission.shutdown.set()


if __name__ == "__main__":
    main()
