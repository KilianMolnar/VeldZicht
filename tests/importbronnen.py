"""Download de openbare proefmodellen voor tests/imports.cjs. Geen account nodig."""
import argparse
import hashlib
from pathlib import Path
from urllib.request import urlopen

KHRONOS = "https://raw.githubusercontent.com/KhronosGroup/glTF-Sample-Assets/main/Models/"
CESIUM = "https://raw.githubusercontent.com/CesiumGS/3d-tiles-samples/main/1.1/BoundingBoxTests/0_0_0-1_1_2/"
FILES = {
    "IridescenceSuzanne.gltf": (KHRONOS+"IridescenceSuzanne/glTF/IridescenceSuzanne.gltf","563BD85845396DEDE6FD35DB93EEA20FAD4E11FD07CF15BF45419201AFBE050E"),
    "IridescenceSuzanne.bin": (KHRONOS+"IridescenceSuzanne/glTF/IridescenceSuzanne.bin","C95D04BCE8EE05EB28EF4848B9F266A06969FB173F5893CD076AA488BC42B7AD"),
    "noise.png": (KHRONOS+"IridescenceSuzanne/glTF/noise.png","ED92D3FE28072845A96CB23282C53E71304C322302FD10406F0D110AA19F29E3"),
    "blender.glb": (KHRONOS+"IridescenceSuzanne/glTF-Binary/IridescenceSuzanne.glb","866762602D60A0942B7608BFABF4E8686A29033636224F4B55C5E56ABE8ABF8F"),
    "BoxTextured.gltf": (KHRONOS+"BoxTextured/glTF/BoxTextured.gltf","1E9003A4A2A8822FF60DA529357BD8E4DEC4A59B1A479017993E7E2AD5FCEBEF"),
    "BoxTextured0.bin": (KHRONOS+"BoxTextured/glTF/BoxTextured0.bin","2E8C0483FA6665C686EC345F89DCBB2A694A587442584D09F8A83A59633327BC"),
    "CesiumLogoFlat.png": (KHRONOS+"BoxTextured/glTF/CesiumLogoFlat.png","9C22B05C5B136D03C5621A8765E50A8322BE6C35B9DE53E9FE22685840D7F469"),
    "cesium-voorbeeld.json": (CESIUM+"tileset.json","DF9F184FD179048754E0814C433FE9FAA177BF553BB91A3436F4711C590906AC"),
    "0_0_0-1_1_2.glb": (CESIUM+"0_0_0-1_1_2.glb","01BA72CD57E8C882F721306C82111CDA9CE23CEF29A4D23F94B5F539240BA7B1")
}

if __name__ == "__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("map",type=Path)
    target=parser.parse_args().map
    target.mkdir(parents=True,exist_ok=True)
    for name,(url,expected) in FILES.items():
        out=target/name
        raw=out.read_bytes() if out.is_file() else b""
        if hashlib.sha256(raw.rstrip() if name.endswith('.json') else raw).hexdigest().upper()!=expected:
            with urlopen(url,timeout=30) as response:
                raw=response.read(2_000_000)
            if hashlib.sha256(raw.rstrip() if name.endswith('.json') else raw).hexdigest().upper()!=expected:
                raise SystemExit(f"De upstreamversie van {name} wijkt af van de geteste inhoud.")
            out.write_bytes(raw)
        print(name)

