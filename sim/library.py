"""Local project library. Identifiers, never user-provided paths, address saved assets."""
import base64
import hashlib
import json
import math
import os
import re
import struct
import uuid
from pathlib import Path

DATA = Path(os.environ.get("VELDZICHT_DATA", Path(__file__).resolve().parents[1] / "gegevens"))
# Meegeleverde omgevingen (in git), zoals Tilburg Station. Alleen-lezen; eigen imports blijven in DATA.
BUNDLED = {"locations": Path(__file__).resolve().parents[1] / "omgevingen"}
LOCATIONS = {"wijk": "Woonwijk met flats", "centrum": "Stadscentrum", "bergen": "Bergdal"}
ID = re.compile(r"[a-f0-9]{32}\Z")


def path(kind, key, suffix=".json"):
    if not isinstance(key,str) or not ID.fullmatch(key):
        raise ValueError("Ongeldig bibliotheek-ID.")
    return DATA / kind / (key + suffix)


def find(kind, key, suffix=".json"):
    """Pad om te lezen: eerst de lokale bibliotheek, dan de meegeleverde omgevingen."""
    p=path(kind,key,suffix)
    if not p.is_file() and kind in BUNDLED:
        bundled=BUNDLED[kind] / (key + suffix)
        if bundled.is_file():return bundled
    return p


def read(kind,key):
    p=find(kind,key)
    if not p.is_file():
        raise ValueError("Dit onderdeel ontbreekt in de lokale bibliotheek.")
    return json.loads(p.read_text(encoding="utf-8"))


def write(p, data):
    p.parent.mkdir(parents=True,exist_ok=True)
    tmp=p.with_name(p.name+"."+uuid.uuid4().hex+".tmp")
    try:
        tmp.write_bytes(data)
        tmp.replace(p)
    finally:
        tmp.unlink(missing_ok=True)


def save(kind, item, key=None):
    key=key or uuid.uuid4().hex
    write(path(kind,key),json.dumps(item,ensure_ascii=False,allow_nan=False).encode())
    return key


def catalog(kind):
    folders=([BUNDLED[kind]] if kind in BUNDLED else [])+[DATA/kind]
    return {p.stem:read(kind,p.stem)["name"] for folder in folders for p in sorted(folder.glob("*.json")) if ID.fullmatch(p.stem)}


def numeric(value,low,high):
    if type(value) not in (int,float) or not low<=value<=high or not math.isfinite(value):
        raise ValueError(f"Verwacht een getal tussen {low} en {high}.")
    return value


def cleantext(v, limit):
    if not isinstance(v,str) or not v.strip() or len(v)>limit:
        raise ValueError("Controleer naam, bronvermelding of beschrijving.")
    return v.strip()


def imported(data):
    name=cleantext(data.get("name"),96)
    attribution=cleantext(data.get("credit"),2000)
    options=data["settings"]
    allowed={"scale","yaw","pitch","roll","ground","x","z","centerX","centerZ","baseX","baseZ","wreckX","wreckZ","size"}
    if set(options)!=allowed:
        raise ValueError("Onvolledige plaatsingsinstellingen.")
    for k,v in options.items():
        numeric(v,.00001 if k=="scale" else -100000,100000)
    size=numeric(options["size"],120,360)
    if size!=int(size):raise ValueError("Kies een hele gebiedsmaat.")
    for k in ("baseX","baseZ","wreckX","wreckZ"):
        numeric(options[k],-size/2+12,size/2-12)
    arrays={}
    for k in ("terrain","surface"):
        values=data.get(k)
        if not isinstance(values,list) or len(values)!=3600:
            raise ValueError("Hoogtekaart moet 60 bij 60 cellen bevatten.")
        arrays[k]=[numeric(v,0,650) for v in values]
    zones=data.get("zones",[])
    if not isinstance(zones,list) or len(zones)>100:raise ValueError("Te veel aanvullende zones.")
    for o in zones:
        if set(o)!={"x","z","w","d","h","kind"} or o["kind"] not in ("obstacle","closed"):
            raise ValueError("Ongeldige obstakelzone.")
        for k in ("x","z"):numeric(o[k],-size/2,size/2)
        for k in ("w","d","h"):numeric(o[k],.1,650)
    raw=base64.b64decode(data["glb"],validate=True)
    if len(raw)<24 or len(raw)>24*1024**2 or raw[:4]!=b"glTF" or struct.unpack_from("<II",raw,4)!=(2,len(raw)):
        raise ValueError("Ongeldig of te groot GLB-bestand.")
    n,tag=struct.unpack_from("<II",raw,12)
    if tag!=0x4e4f534a or n>len(raw)-20:raise ValueError("Ongeldige GLB-inhoud.")
    doc=json.loads(raw[20:20+n])
    if any("uri" in r for k in ("buffers","images") for r in doc.get(k,[])):
        raise ValueError("De opgeslagen locatie moet alle bronnen intern bevatten.")
    if not doc.get("meshes"):raise ValueError("Het model bevat geen geometrie.")
    key=uuid.uuid4().hex
    return key,dict(name=name,credit=attribution,settings=options,zones=zones,**arrays),raw


def algorithm(data):
    name=cleantext(data.get("name"),80)
    description=cleantext(data.get("description"),500)
    # A bounded declarative language, interpreted locally, without executable user code.
    rule=data["rule"]
    if not isinstance(rule,dict) or set(rule)-{"distance","seen","reverse","score","path"} or not {'distance','seen','reverse'}<=rule.keys() or type(rule.get('reverse')) is not bool:
        raise ValueError("Gebruik distance, seen en reverse volgens het contract.")
    for k in ("distance","seen"):numeric(rule[k],-100,100)
    if 'score' in rule:
        from .rules import expression
        expression(rule['score'])
    if 'path' in rule:
        points=rule['path']
        if not isinstance(points,list) or not 1<=len(points)<=12:raise ValueError("Gebruik 1 tot 12 lokale waypointparen.")
        for point in points:
            if not isinstance(point,list) or len(point)!=2:raise ValueError("Een waypoint is [x,z].")
            for v in point:numeric(v,-.48,.48)
    version=hashlib.sha256(json.dumps(rule,sort_keys=True).encode()).hexdigest()[:12]
    return dict(name=name,description=description,rule=rule,version=version)

