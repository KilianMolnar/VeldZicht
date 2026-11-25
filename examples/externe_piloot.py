"""Stuur één drone naar twee punten. Open Veldzicht om mee te kijken."""

import argparse
import json
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen


def request(base, path, body=None):
    data = None if body is None else json.dumps(body).encode("utf-8")
    req = Request(base + "/api/" + path, data=data,
                  headers={"Content-Type": "application/json"})
    try:
        with urlopen(req, timeout=10) as response:
            return json.load(response)
    except HTTPError as error:
        raise RuntimeError(json.load(error).get("error", str(error))) from error


def fly(base, drone_id=1, wait=5.0):
    # Dit voorbeeld bestuurt een nieuwe proef. De gebruiker kan dezelfde drone volgen.
    schema = request(base, "schema")
    defaults = {key: prop["default"] for key, prop in schema["parameters"].items()}
    request(base, "reset", {**defaults, "location":"wijk", "scenario": "veldmeer", "strategy": "cooperative",
                            "seed": 42, "rate": 2})
    path = f"drones/{drone_id}"
    for index, target in enumerate(({"x": -17, "z": 12, "altitude": 22},
                                    {"x": 18, "z": -22, "altitude": 25})):
        observation = request(base, path + "/observations")
        print(f"Drone {drone_id}, waarnemingsbericht: {', '.join(observation)}")
        request(base, path + "/waypoint", target)
        if index == 0:
            request(base, "start", {})
        print(f"Waypoint {index+1}: {target}. Kijk mee via de volgcamera.", flush=True)
        time.sleep(wait)
    request(base, path + "/release", {})
    print("Besturing teruggegeven aan de zoekstrategie. De missie loopt door.")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8768")
    args = parser.parse_args()
    try:
        fly(args.url.rstrip("/"))
    except (URLError, RuntimeError) as exc:
        parser.exit(1, f"De vlucht kon niet worden uitgevoerd. Start eerst Veldzicht. {exc}\n")
