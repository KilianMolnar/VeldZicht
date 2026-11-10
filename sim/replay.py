"""Immutable, independently compressed telemetry frames. Reads are random-access."""
import json
import shutil
import tempfile
import uuid
import zipfile
from datetime import datetime

from . import library


class Recorder:
    def __init__(self,sim):
        self.stream=tempfile.TemporaryFile()
        self.archive=zipfile.ZipFile(self.stream,"w",zipfile.ZIP_DEFLATED,compresslevel=1)
        self.times=[]
        self.store("world",sim.world())
        self.capture(sim)

    def store(self,key,value):
        self.archive.writestr(str(key),json.dumps(value,ensure_ascii=False,separators=(",",":")).encode())

    def capture(self,sim):
        if self.archive is None:return
        frame=sim.state()
        for d in frame['drones']:d['trail']=d['trail'][-24:]
        frame['lokale_waarnemingen']={d.id:list(d.observations.values()) for d in sim.drones}
        frame['changes']=list(sim.changes)
        self.store(len(self.times),frame)
        self.times.append(sim.time)
        if sim.status!="finished":return
        key=uuid.uuid4().hex
        info=dict(name=datetime.now().strftime("%Y-%m-%d %H:%M:%S")+" · "+sim.reason,times=self.times,config=sim.initial_config,
                  algorithm_version=frame['algorithm_version'],reason=sim.reason,model_version=sim.model_version)
        self.store("results",sim.results())
        self.archive.close()
        self.archive=None
        self.stream.seek(0)
        target=library.path("replays",key,".zip")
        target.parent.mkdir(parents=True,exist_ok=True)
        with target.open('xb') as dest:shutil.copyfileobj(self.stream,dest)
        self.stream.close()
        library.save("replays",info,key)

    def close(self):
        if self.archive:self.archive.close()
        self.stream.close()


def frame(key,entry):
    with zipfile.ZipFile(library.path("replays",key,".zip")) as archive:
        return json.loads(archive.read(entry))

