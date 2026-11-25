"""Meet 30 s inclusief echte replay-opname en vier statusserialisaties per simseconde."""
import json
from pathlib import Path
import platform
import sys
import tempfile
from time import perf_counter
from unittest.mock import patch
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from sim import Simulation, library, replay

def run():
    with tempfile.TemporaryDirectory() as folder, patch.object(library,'DATA',Path(folder)):
        sim=Simulation(dict(drones=30,victims=700,time_limit=30,person_dynamics='dynamic'))
        recorder=replay.Recorder(sim)
        timings=[]
        try:
            while sim.status!='finished':
                start=perf_counter()
                sim.step()
                if sim.tick%4==0:recorder.capture(sim)
                json.dumps(sim.state(),separators=(',',':'))
                timings.append(perf_counter()-start)
        finally:
            recorder.close()
        return dict(python=platform.python_version(),platform=platform.platform(),processor=platform.processor(),
                    seconds_simulated=sim.time,elapsed_s=round(sum(timings),3),steps=len(timings),
                    p95_step_ms=round(sorted(timings)[int(.95*len(timings))]*1000,2),
                    max_step_ms=round(max(timings)*1000,2),realtime_factor=round(sim.time/sum(timings),2))

if __name__=='__main__':
    print(json.dumps(run(),indent=2))
