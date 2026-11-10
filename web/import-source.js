import * as T from './vendor/three.module.js';
import {GLTFLoader} from './vendor/loaders/GLTFLoader.js';
import {unzipSync} from './vendor/libs/fflate.module.js';

const MB=1024*1024, LIMIT=24*MB;
const decoder=new TextDecoder();
const fail=message=>{throw new Error(message);};
const localOrigin='https://pakket.invalid/';
function address(value,base){
  const u=new URL(value,base);
  if(u.username||u.password||!(u.protocol==='https:'||u.protocol==='http:'&&['localhost','127.0.0.1','[::1]'].includes(u.hostname)))
    fail('Gebruik HTTPS of een lokale HTTP-testserver.');
  return u;
}
function decodeGLB(bytes){
  const v=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  if(bytes.length<20||v.getUint32(4,true)!==2||v.getUint32(8,true)!==bytes.length)fail('Ongeldige GLB 2.0-header.');
  const n=v.getUint32(12,true);
  if(n>bytes.length-20||v.getUint32(16,true)!==0x4e4f534a)fail('GLB bevat geen geldige JSON-sectie.');
  return {doc:JSON.parse(decoder.decode(bytes.subarray(20,20+n))),bin:bytes.subarray(28+n)};
}
function unpackTile(bytes){
  const view=new DataView(bytes.buffer,bytes.byteOffset,bytes.byteLength);
  if(bytes.length<28||view.getUint32(4,true)!==1||view.getUint32(8,true)!==bytes.length)fail('Ongeldige b3dm-tegel.');
  const sizes=[12,16,20,24].map(i=>view.getUint32(i,true));
  const ft=sizes[0]?JSON.parse(decoder.decode(bytes.slice(28,28+sizes[0]))):{};
  return [bytes.subarray(28+sizes.reduce((a,b)=>a+b,0)),ft.RTC_CENTER||[0,0,0]];
}
export async function readSource({files,url,ion,token,progress}){
  const resources=new Map(), credits=new Set(),blobs=[];
  let instances=0,drawn=0,total=0,tiles=0,triangles=0,vertices=0,origin=null,credential=token,endpoint=null;
  const count=n=>{total+=n;if(total>LIMIT)fail('Pakket te zwaar. Maximaal 24 MiB aan bronbestanden.');};
  async function remote(u,auth){
    const response=await fetch(u,{credentials:'omit',referrerPolicy:'no-referrer',signal:AbortSignal.timeout(25000),
      headers:auth?{Authorization:'Bearer '+auth}:{},redirect:auth?'error':'follow'});
    if(!response.ok)fail('Bron niet bereikbaar of geen toegang (HTTP '+response.status+').');
    if(Number(response.headers.get('Content-Length'))>LIMIT)fail('Bronbestand groter dan 24 MiB.');
    const reader=response.body.getReader(),parts=[];let length=0;
    try {while(true){const {done,value}=await reader.read();if(done)break;count(value.length);length+=value.length;parts.push(value);}}
    catch(e){await reader.cancel();throw e;}
    const out=new Uint8Array(length);let i=0;for(const part of parts){out.set(part,i);i+=part.length;}return out;
  }
  let root;
  if(files?.length){
    const entries=new Map();let unzipped=0,entryCount=0;
    if(files.length>500||files.reduce((n,f)=>n+f.size,0)>LIMIT)fail('Maximaal 500 bestanden en 24 MiB per pakket.');
    for(const file of files){
      if(file.size>LIMIT)fail('Bestand groter dan 24 MiB.');
      if(/\.zip$/i.test(file.name)){
        const parts=unzipSync(new Uint8Array(await file.arrayBuffer()),{filter:f=>{
          if(++entryCount>1000)fail('Te veel bestanden in het ZIP-pakket.');
          unzipped+=f.originalSize;
          if(unzipped>LIMIT)fail('Uitgepakt pakket groter dan 24 MiB.');
          return !f.name.endsWith('/')&&!f.name.startsWith('__MACOSX/');
        }});
        for(const [k,data] of Object.entries(parts))entries.set(k,data);
      }else entries.set(file.webkitRelativePath||file.name,new Uint8Array(await file.arrayBuffer()));
    }
    for(const [k,v] of entries){
      if(k.startsWith('/')||k.includes('..')||k.includes('\\'))fail('Ongeldig pad in pakket.');
      count(v.length);resources.set(new URL(k,localOrigin).href,v);
    }
    const names=[...resources.keys()];
    root=names.filter(n=>n.endsWith('/tileset.json')).sort((a,b)=>a.length-b.length)[0];
    if(!root){const models=names.filter(n=>/\.(glb|gltf)$/i.test(n));if(models.length!==1)fail('Selecteer één GLB/glTF-model met de bijlagen, of een ZIP met één hoofdmodel of tileset.json.');root=models[0];}
  }else if(ion){
    if(!/^\d+$/.test(ion)||!token)fail('Vul een numeriek ion asset-ID en een token met leesrecht in.');
    const meta=JSON.parse(decoder.decode(await remote('https://api.cesium.com/v1/assets/'+ion+'/endpoint',token)));
    if(meta.type!=='3DTILES'||!meta.url)fail('Dit ion asset is geen ondersteunde 3D Tiles-bron.');
    root=address(meta.url).href;credential=meta.accessToken;endpoint=new URL(root).origin;
    for(const a of meta.attributions||[]){
      const doc=new DOMParser().parseFromString(a.html||'','text/html');
      if(doc.querySelector('img,svg,video,style'))fail('Deze bron vereist een grafische bronvermelding. Gebruik een bron met tekstuele credits of regel een passende licentie.');
      credits.add(doc.body.textContent+' '+[...doc.querySelectorAll('a')].map(x=>x.getAttribute('href')).filter(x=>/^https?:\/\//.test(x)&&!x.includes('?')).join(' '));
    }
  }else{
    const src=address(url);
    if(src.search||src.hash)fail('Gebruik een bron-URL zonder token of queryparameters. Vul een token in het afgeschermde veld in.');
    root=src.href;endpoint=src.origin;
  }
  async function get(uri,base){
    const u=address(uri,base).href;
    if(resources.has(u))return resources.get(u);
    if(files?.length)fail('Bestand of texture ontbreekt in het pakket: '+decodeURIComponent(new URL(u).pathname.split('/').pop()));
    const b=await remote(u,new URL(u).origin===endpoint?credential:null);resources.set(u,b);return b;
  }
  function objectURL(bytes,type){const b=URL.createObjectURL(new Blob([bytes],{type}));blobs.push(b);return b;}
  async function model(bytes,base){
    const isBinary=decoder.decode(bytes.subarray(0,4))==='glTF';
    const {doc,bin}=isBinary?decodeGLB(bytes):{doc:JSON.parse(decoder.decode(bytes))};
    if((doc.nodes?.length||0)>4000)fail('Te veel objecten. Voeg kleine meshes samen in de 3D-editor.');
    if(doc.asset?.version!=='2.0'||doc.skins?.length||doc.animations?.length)fail('Gebruik een statische glTF 2.0-scène.');
    if(doc.asset.copyright)credits.add(doc.asset.copyright);
    if(doc.extensionsRequired?.some(k=>!['KHR_materials_unlit','KHR_texture_transform','KHR_mesh_quantization','KHR_materials_iridescence'].includes(k)))fail('Dit model vereist een niet-ondersteunde glTF-extensie of decoder.');
    for(const mesh of doc.meshes||[])for(const p of mesh.primitives){
      if(p.mode!==undefined&&p.mode!==4||p.extensions?.KHR_draco_mesh_compression)fail('Alleen ongecomprimeerde driehoeksmeshes worden ondersteund.');
      const v=doc.accessors[p.attributes.POSITION]?.count||0;
      triangles+=(p.indices===undefined?v:doc.accessors[p.indices].count)/3;vertices+=v;
      if(!v||triangles>220000||vertices>650000)fail('Het model overschrijdt de limiet van 220.000 driehoeken of 650.000 punten.');
    }
    for(const b of doc.buffers||[]){
      if(b.byteLength>LIMIT)fail('Te grote geometriebuffer.');
      if(!b.uri && bin)b.uri=objectURL(bin,'application/octet-stream');
      else if(!b.uri?.startsWith('data:'))b.uri=objectURL(await get(b.uri,base),'application/octet-stream');
    }
    for(const im of doc.images||[])if(im.uri&&!im.uri.startsWith('data:'))im.uri=objectURL(await get(im.uri,base),im.mimeType||(/\.png$/i.test(im.uri)?'image/png':'image/jpeg'));
    const manager=new T.LoadingManager();
    manager.setURLModifier(u=>{if(!u.startsWith('data:')&&!u.startsWith('blob:'))fail('Onverwachte externe verwijzing.');return u;});
    let missing=false;manager.onError=()=>{missing=true;};
    const result=await new GLTFLoader(manager).parseAsync(JSON.stringify(doc),'');
    if(missing)fail('Een texture of buffer kon niet worden gelezen.');
    result.scene.traverse(o=>{
      o.userData={};if(!o.isMesh)return;
      const copies=o.isInstancedMesh?o.count:1;
      drawn+=(o.geometry.index?.count??o.geometry.attributes.position.count)/3*copies;instances+=copies;
      if(o.isInstancedMesh||instances>4000||drawn>220000)fail('Te veel meshkopieën of een niet-ondersteunde instancing-extensie.');
      o.castShadow=o.receiveShadow=true;
    });
    return result.scene;
  }
  const group=new T.Group(),up=new T.Matrix4().makeRotationX(Math.PI/2);
  async function tile(t,base,parent,depth,axis,refine){
    if(++tiles>160||depth>18)fail('Tileset te groot of cyclisch (maximaal 160 onderdelen).');
    if(t.implicitTiling||t.extensions?.['3DTILES_implicit_tiling'])fail('Impliciete tegels worden niet ondersteund.');
    const matrix=parent.clone();if(t.transform)matrix.multiply(new T.Matrix4().fromArray(t.transform));
    const children=t.children||[];refine=(t.refine||refine||'REPLACE').toUpperCase();
    for(const c of (!children.length||refine==='ADD'?(t.contents||[t.content].filter(Boolean)):[])){
      const u=address(c.uri||c.url,base).href;progress('Tegel '+tiles+' lezen…');
      let bytes=await get(u,base);let rtc=[0,0,0];
      const magic=decoder.decode(bytes.slice(0,4));
      if(magic==='b3dm')[bytes,rtc]=unpackTile(bytes);
      else if(magic!=='glTF'&&!/\.gltf(?:\?|$)/i.test(u)){
        let nested;try{nested=JSON.parse(decoder.decode(bytes));}catch{fail('Deze tegel bevat geen glTF, GLB of b3dm.');}
        if(!nested.root)fail('Onbekend tegeltype.');
        if(nested.asset?.copyright)credits.add(nested.asset.copyright);
        await tile(nested.root,u,matrix,depth+1,nested.asset?.gltfUpAxis||'Y',null);continue;
      }
      const obj=await model(bytes,u);
      const m=matrix.clone().multiply(new T.Matrix4().makeTranslation(...rtc));
      if(!origin){
        const pos=new T.Vector3().setFromMatrixPosition(m);
        if(pos.length()>6000000){
          const vertical=new T.Vector3(pos.x,pos.y,pos.z/0.99330562).normalize();
          const east=new T.Vector3(-pos.y,pos.x,0).normalize(),north=new T.Vector3().crossVectors(vertical,east);
          origin=new T.Matrix4().makeBasis(east,vertical,north.negate()).setPosition(pos).invert();
          origin.premultiply(new T.Matrix4().makeScale(1,1,-1));
        }else origin=new T.Matrix4().makeRotationX(-Math.PI/2);
      }
      if(axis==='Y')m.multiply(up);else if(axis!=='Z')fail('Niet-ondersteunde verticale tegelas.');
      obj.applyMatrix4(origin.clone().multiply(m));group.add(obj);
    }
    for(const child of children)await tile(child,base,matrix,depth+1,axis,refine);
  }
  try{
    const first=await get(root,root);
    if(!files?.length||root.endsWith('/tileset.json')){
      const ts=JSON.parse(decoder.decode(first));if(!ts.root||!['1.0','1.1'].includes(ts.asset?.version))fail('Verwacht een expliciete 3D Tiles 1.0/1.1-tileset.');
      if(ts.asset.copyright)credits.add(ts.asset.copyright);
      await tile(ts.root,root,new T.Matrix4(),0,ts.asset.gltfUpAxis||'Y',null);
    }else group.add(await model(first,root));
    if(!triangles||!group.children.length)fail('Geen bruikbare driehoeken aangetroffen.');
    return {group,credits:[...credits].join(' · '),triangles:drawn};
  }finally{for(const b of blobs)URL.revokeObjectURL(b);}
}

