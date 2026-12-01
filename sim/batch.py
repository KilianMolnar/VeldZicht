"""Gepaarde reddingssimulaties in onafhankelijke lokale werkprocessen."""
import multiprocessing
import os
import threading
from functools import partial
from copy import deepcopy
from time import monotonic
from uuid import uuid4

from .mission import Simulation
from .sector_models import sector_cost


METHODS = {
    "baseline": "Vaste zoekbanen", "cooperative": "Dynamische taakverdeling",
    "nearest": "Dichtstbijzijnde sector", "least_seen": "Minst bekeken sector",
    "linear": "Lineaire regressie", "mlp": "Neuraal netwerk (5 neuronen)",
}


def simulate(task):
    config, seed, iteration, method = task
    observation_seed = (seed + (iteration - 1) * 2654435761) & 0xffffffff
    builtin = method in ("baseline", "cooperative")
    trial = Simulation(dict(config, seed=seed, strategy=method if builtin else "cooperative"),
                       observation_seed=observation_seed,
                       sector_rank=None if builtin else partial(sector_cost, method))
    trial.start()
    while trial.status != "finished":
        trial.step()
    metrics = trial.metrics()
    return dict(seed=seed, iteration=iteration, observation_seed=observation_seed,
                method=method, found=metrics["found"], coverage=metrics["coverage"],
                energy=metrics["energy_wh"], time=trial.time, reason=trial.reason)


class Batch:
    def __init__(self, shutdown):
        self.shutdown = shutdown
        self.lock = threading.Lock()
        self.cancel = threading.Event()
        self.job = dict(id=None, status="idle", total=0)
        self.rows = []
        self.started_at = None
        self.finished_at = None

    def snapshot(self, job_id="", offset=0):
        with self.lock:
            start = offset if job_id == self.job["id"] and 0 <= offset <= len(self.rows) else 0
            completed = len(self.rows)
            elapsed = None if self.started_at is None else (
                (self.finished_at if self.finished_at is not None else monotonic()) - self.started_at)
            rate = completed / elapsed if completed and elapsed and elapsed > 0 else None
            remaining = None
            if self.job["status"] == "done":
                remaining = 0
            elif self.job["status"] == "running" and rate:
                remaining = (self.job["total"] - completed) / rate
            return dict(self.job, methods=METHODS, offset=start, rows=self.rows[start:],
                        completed=completed, iterations_per_second=rate, remaining_seconds=remaining)

    def start(self, data, mission_config):
        methods = data.get("methods")
        n, worlds, duration = (data.get(key) for key in ("iterations", "worlds", "duration"))
        seed = mission_config["seed"]
        if not isinstance(methods, list) or not methods or any(
                not isinstance(m, str) or m not in METHODS for m in methods) or len(set(methods)) != len(methods):
            raise ValueError("Selecteer één of meer verschillende methoden.")
        if type(n) != int or not 1 <= n <= 1000:
            raise ValueError("Kies 1 tot 1000 iteraties per methode.")
        if type(worlds) != int or not 1 <= worlds <= 1000:
            raise ValueError("Kies 1 tot 1000 wereldseeds.")
        if worlds*n > 1000:
            raise ValueError("Kies maximaal 1000 combinaties van wereldseed en iteratie per methode.")
        if seed + worlds > 2147483648:
            raise ValueError("De gekozen reeks seeds valt buiten het toegestane bereik.")
        if type(duration) not in (int, float) or not 30 <= duration <= 1800:
            raise ValueError("Kies een missieduur tussen 30 en 1800 seconden.")
        with self.lock:
            if self.job["status"] in ("running", "stopping"):
                raise ValueError("Er loopt al een reeks.")
            self.rows = []
            self.started_at = monotonic()
            self.finished_at = None
            self.cancel.clear()
            config = deepcopy(mission_config)
            config["time_limit"] = duration
            settings = dict(methods=methods, iterations=n, worlds=worlds, duration=duration,
                            seed=seed, scenario=config["scenario"], config=config)
            self.job = dict(id=uuid4().hex, status="running", total=worlds*n*len(methods), settings=settings)
            tasks = ((config, s, i, m) for s in range(seed, seed+worlds)
                     for i in range(1, n+1) for m in methods)
            threading.Thread(target=self._run, args=(tasks, self.job["total"]), daemon=True).start()
        return self.snapshot()

    def stop(self):
        with self.lock:
            if self.job["status"] == "running":
                self.job["status"] = "stopping"
                self.cancel.set()
        return self.snapshot()

    def _run(self, tasks, count):
        try:
            workers = min(4, max(1, (os.cpu_count() or 2)-1), count)
            with multiprocessing.get_context("spawn").Pool(workers) as pool:
                results = pool.imap_unordered(simulate, tasks)
                while len(self.rows) < count and not (self.cancel.is_set() or self.shutdown.is_set()):
                    try:
                        row = results.next(timeout=0.25)
                    except multiprocessing.TimeoutError:
                        continue
                    with self.lock:
                        self.rows.append(row)
            with self.lock:
                self.finished_at = monotonic()
                self.job["status"] = "done" if len(self.rows) == count else "stopped"
        except Exception as exc:
            with self.lock:
                self.finished_at = monotonic()
                self.job.update(status="error", error=str(exc))
