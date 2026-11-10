"""Bouw twee offline importvoorbeelden uit dezelfde eigen, fictieve havenwerf."""
import json
import math
import struct
import zipfile
from collections import defaultdict
from pathlib import Path

ROOT=Path(__file__).resolve().parent
CREDIT="Oefenwerf · procedureel gemaakt voor Veldzicht · CC0 1.0"
surfaces=defaultdict(list)
palette={"weide":(0.28,0.37,0.23),"asfalt":(0.19,0.22,0.23),"beton":(0.55,0.55,0.51),
         "staal":(0.26,0.37,0.39),"baksteen":(0.52,0.28,0.17),"dak":(0.20,0.24,0.25),
         "glas":(0.27,0.53,0.59),"krijt":(0.88,0.86,0.69),"schors":(0.30,0.22,0.14),"blad":(0.19,0.35,0.22)}

def quad(name,mat,a,b,c,d):
    surfaces[name,mat].extend((a,b,c,a,c,d))

def slab(name,mat,x,z,w,d,base,top):
    bottom=[(x+i*w/2,base,z+j*d/2) for i,j in [(-1,-1),(-1,1),(1,1),(1,-1)]]
    roof=[(a,top,c) for a,_,c in bottom]
    quad(name,mat,*roof)
    for i in range(4):
        j=(i+1)%4
        quad(name,mat,bottom[i],bottom[j],roof[j],roof[i])

def hangar(name,x,z,w,d):
    slab(name,"baksteen",x,z,w,d,0,8)
    for side in (-1,1):
        eave=x+side*w*.53
        quad(name,"dak",(eave,8,z-d*.52),(eave,8,z+d*.52),(x,11,z+d*.52),(x,11,z-d*.52))
        for k in range(6):
            slab(name,"glas",x+side*(w/2+.04),z+d*(k-2.5)/7,.12,d*.10,4.3,6.2)
    for sign in (-1,1):
        edge=z+sign*d/2
        surfaces[name,"staal"].extend([(x-w/2,8,edge),(x+w/2,8,edge),(x,11,edge)])
        slab(name,"staal",x,edge+sign*.08,w*.55,.16,0,6.9)

def tree(x,z):
    slab("Bomen","schors",x,z,.6,.6,0,4.7)
    points=[(x+3*math.cos(i*math.pi/4),5,z+3*math.sin(i*math.pi/4)) for i in range(8)]
    for i,a in enumerate(points):
        b=points[(i+1)%8]
        surfaces["Bomen","blad"].extend((a,b,(x,9,z),(x,3.2,z),b,a))

def build():
    slab("Terrain_werf","weide",0,0,240,240,0,.02)
    for x in (-67,66):
        slab("Terrain_weg","asfalt",x,0,9,234,.02,.06)
        for z in range(-112,112,12):slab("Terrain_belijning","krijt",x,z,.16,4,.06,.08)
    slab("Terrain_kade","beton",0,-49,231,13,.02,.05)
    for i,(x,z,w,d) in enumerate([(-93,-80,19,30),(-35,-77,28,26),(27,-77,29,24),(93,69,19,36),(-91,75,22,31)]):
        hangar("Loods"+str(i+1),x,z,w,d)
    for z in (-29,-19,-9):
        for x in (78,83,88):slab("Containers","staal",x,z,3,8,0,3.4)
    for x in range(-99,100,14):tree(x,99)
    for z in (-28,-13,5,22,40):tree(-104,z)
    binary=bytearray()
    doc={"asset":{"version":"2.0","generator":"Veldzicht oefenwerfgenerator","copyright":CREDIT},"scenes":[{"nodes":[]}],"scene":0,
         "nodes":[],"meshes":[],"materials":[],"accessors":[],"bufferViews":[]}
    for mat,rgb in palette.items():
        doc["materials"].append({"name":mat,"doubleSided":True,"pbrMetallicRoughness":{"baseColorFactor":[*rgb,1],"metallicFactor":.06,"roughnessFactor":.8}})
    for (name,mat),points in surfaces.items():
        i=len(doc["nodes"])
        # Elke sectie bestaat uit losse driehoeken, zodat schuine daken scherpe breuklijnen behouden.
        offset=len(binary)
        for point in points:binary.extend(struct.pack("<3f",*point))
        doc["bufferViews"].append({"buffer":0,"byteOffset":offset,"byteLength":len(binary)-offset,"target":34962})
        doc["accessors"].append({"bufferView":i,"componentType":5126,"count":len(points),"type":"VEC3",
                                 "min":list(map(min,zip(*points))),"max":list(map(max,zip(*points)))})
        doc["meshes"].append({"primitives":[{"attributes":{"POSITION":i},"material":list(palette).index(mat)}]})
        doc["nodes"].append({"name":name,"mesh":i})
        doc["scenes"][0]["nodes"].append(i)
    doc["buffers"]=[{"byteLength":len(binary)}]
    meta=json.dumps(doc,separators=(",",":")).encode()
    meta+=b" "*(-len(meta)%4)
    return struct.pack("<4sIIII",b"glTF",2,28+len(meta)+len(binary),len(meta),0x4e4f534a)+meta+struct.pack("<II",len(binary),0x004e4942)+binary

if __name__=="__main__":
    glb=build()
    (ROOT/"Oefenwerf.glb").write_bytes(glb)
    tiles={"asset":{"version":"1.1","copyright":CREDIT},"geometricError":0,"root":{"boundingVolume":{"box":[0,0,6,120,0,0,0,120,0,0,0,6]},
           "geometricError":0,"refine":"REPLACE","content":{"uri":"werf.glb"}}}
    with zipfile.ZipFile(ROOT/"Oefenwerf-Tiles.zip","w",zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("tileset.json",json.dumps(tiles))
        archive.writestr("werf.glb",glb)

