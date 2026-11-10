import * as T from './vendor/three.module.js';
import {GLTFExporter} from './vendor/exporters/GLTFExporter.js';
import {readSource} from './import-source.js';

const fields={scale:['Schaal (m per eenheid)',1],yaw:['Draaien om Y (°)',0],pitch:['Kantelen om X (°)',0],roll:['Kantelen om Z (°)',0],ground:['Grondcorrectie (m)',0],
  x:['Model X (m)',0],z:['Model Z (m)',0],centerX:['Zoekcentrum X (m)',0],centerZ:['Zoekcentrum Z (m)',0],size:['Gebiedszijde (m)',240],
  baseX:['Basis X vanaf zoekcentrum',-45],baseZ:['Basis Z vanaf zoekcentrum',28],wreckX:['Incident X vanaf zoekcentrum',30],wreckZ:['Incident Z vanaf zoekcentrum',20]};
const radians=T.MathUtils.degToRad;
function encoded(buffer){
  const bytes=new Uint8Array(buffer);let result='';
  for(let i=0;i<bytes.length;i+=32768)result+=String.fromCharCode(...bytes.subarray(i,i+32768));
  return btoa(result);
}
// Conservative raster of triangle footprints. Flat geometry at the reference level is traversable.
function raster(group,size){
  const terrain=Array(3600).fill(0),surface=Array(3600).fill(0),cell=size/60;
  const p=[new T.Vector3(),new T.Vector3(),new T.Vector3()];let work=0;
  group.updateMatrixWorld(true);
  group.traverse(mesh=>{
    if(!mesh.isMesh)return;
    const pos=mesh.geometry.attributes.position,ind=mesh.geometry.index;
    let terrainMesh=false;for(let o=mesh;o;o=o.parent)if(/terrain|ground|maaiveld|boden|landscape/i.test(o.name))terrainMesh=true;
    const dst=terrainMesh?terrain:surface;
    for(let i=0;i<(ind?.count??pos.count);i+=3){
      for(let j=0;j<3;j++)p[j].fromBufferAttribute(pos,ind?ind.getX(i+j):i+j).applyMatrix4(mesh.matrixWorld);
      const xs=p.map(v=>v.x),zs=p.map(v=>v.z),ys=p.map(v=>v.y);
      const top=Math.max(...ys);if(top<.1)continue;
      if(!Number.isFinite(top)||top>650)throw Error('Hoogte buiten het modelbereik (650 m). Pas de schaal aan.');
      const ix=x=>Math.floor(x/cell+30);
      const edges=p.map((a,j)=>[p[(j+1)%3].z-a.z,a.x-p[(j+1)%3].x]);
      for(let z=Math.max(0,ix(Math.min(...zs)));z<=Math.min(59,ix(Math.max(...zs)));z++){
        for(let x=Math.max(0,ix(Math.min(...xs)));x<=Math.min(59,ix(Math.max(...xs)));x++){
          if(++work>8000000)throw Error('Geometrie te complex voor de hoogtekaart. Vereenvoudig in Blender.');
          const cx=(x-29.5)*cell,cz=(z-29.5)*cell;
          const outside=edges.some(([nx,nz])=>{
            const v=p.map(a=>(a.x-cx)*nx+(a.z-cz)*nz),r=cell*(Math.abs(nx)+Math.abs(nz))/2;
            return Math.min(...v)>r||Math.max(...v)<-r;
          });
          if(!outside)dst[z*60+x]=Math.max(dst[z*60+x],Math.ceil(top*100)/100);
        }
      }
    }
  });
  for(let i=0;i<surface.length;i++)if(surface[i]<=terrain[i]+.15)surface[i]=0;
  return {terrain,surface};
}
export function installImporter(activate){
  const dialog=document.createElement('dialog');dialog.className='workshop';document.body.append(dialog);
  dialog.innerHTML=`<form method="dialog" class="dialog-head"><h2>Eigen omgeving importeren</h2><button class="button ghost" aria-label="Sluiten">Sluiten</button></form>
  <p>Maak een lokale momentopname voor vliegen, kaartontdekking en replay. Gebruik alleen bronnen die je lokaal mag opslaan.</p>
  <label>Bron<select id="imp-type"><option value="file">3D-bestand of lokaal Tiles-pakket</option><option value="url">Cesium · tileset.json-URL</option><option value="ion">Cesium ion asset</option></select></label>
  <div id="imp-filebox"><p>GLB en glTF 2.0 met BIN en PNG/JPEG. Selecteer de bijlagen samen of gebruik ZIP om submappen te behouden. Een lokaal Tiles-pakket kan als ZIP met tileset.json. Exporteer .blend in Blender via Bestand → Exporteren → glTF 2.0.</p><input id="imp-files" type="file" multiple accept=".zip,.glb,.gltf,.bin,.png,.jpg,.jpeg"></div>
  <div id="imp-net" hidden><p>Expliciete 3D Tiles 1.0/1.1 met GLB, glTF of b3dm. Laden vereist verbinding en CORS-toegang. De opgeslagen momentopname werkt offline.</p><label id="imp-source-label">Bron<input id="imp-source" autocomplete="off"></label><label>Toegangstoken<input id="imp-token" type="password" autocomplete="off"></label></div>
  <button class="button ghost" id="imp-load">Voorbeeld laden</button><p id="imp-progress" role="status"></p>
  <section id="imp-details" hidden><div id="imp-preview" aria-label="3D-voorvertoning"></div><p>Groen = basis, oranje = incident, kader = zoekgebied. Sleep om te draaien. Het model wordt vanuit het midden op het referentievlak geplaatst.</p>
  <label>Locatienaam<input id="imp-name" value="Mijn oefenterrein" maxlength="96"></label><label>Bron en licentie (naast meegeleverde credits)<input id="imp-credit" placeholder="Vermeld maker en gebruiksrecht"></label>
  <div id="imp-fields" class="field-grid"></div><details><summary>Obstakels en niet-vliegbare gebieden</summary><p>Per regel: soort (obstacle of closed), middelpunt X Z, breedte diepte hoogte in meters, gescheiden door spaties. Closed sluit het luchtruim op alle hoogtes.</p><textarea id="imp-zones" placeholder="closed 15 -20 8 12 20"></textarea></details>
  <p id="imp-stats"></p><button class="button primary" id="imp-save">Locatie opslaan en missie laden</button></section>`;
  const el=id=>dialog.querySelector('#imp-'+id);
  for(const [k,[label,initial]] of Object.entries(fields)){
    const l=document.createElement('label');l.textContent=label;
    const input=document.createElement('input');input.id='imp-'+k;input.type='number';input.step='any';input.value=initial;l.append(input);el('fields').append(l);
  }
  let renderer,scene,camera,model,previewRoot,guides,parsed,az=.6,busy=false,generation=0;
  function reset(){generation++;parsed=null;el('details').hidden=true;el('progress').textContent='';el('token').value='';
    if(renderer){scene.traverse(o=>{o.geometry?.dispose();for(const m of [].concat(o.material||[])){for(const k of Object.keys(m))if(m[k]?.isTexture)m[k].dispose();m.dispose();}});renderer.dispose();renderer.forceContextLoss();el('preview').replaceChildren();renderer=null;}}
  function mode(){reset();const local=el('type').value==='file';el('filebox').hidden=!local;el('net').hidden=local;el('source').placeholder=el('type').value==='ion'?'Numeriek asset-ID':'https://…/tileset.json';}
  el('type').onchange=mode;el('files').onchange=()=>{reset();};el('source').oninput=()=>{parsed=null;el('details').hidden=true;};
  dialog.onclose=reset;
  function settings(){return Object.fromEntries(Object.keys(fields).map(k=>{const v=el(k).valueAsNumber;if(!Number.isFinite(v))throw Error('Vul alle plaatsingsvelden in.');return [k,v];}));}
  function zones(){return el('zones').value.trim().split(/\n/).filter(Boolean).map(line=>{
    const [kind,...numbers]=line.trim().split(/\s+/);const [x,z,w,d,h]=numbers.map(Number);
    if(!['obstacle','closed'].includes(kind)||numbers.length!==5||![x,z,w,d,h].every(Number.isFinite)||Math.min(w,d,h)<=0)throw Error('Controleer de regel voor het obstakel.');
    return {kind,x,z,w,d,h};});}
  function paint(){
    if(!parsed)return;
    const s=settings();if(s.scale<=0||s.size<120||s.size>360)throw Error('Kies positieve schaal en een zoekgebied van 120–360 m.');
    previewRoot.position.set(0,0,0);previewRoot.scale.setScalar(s.scale);previewRoot.rotation.set(radians(s.pitch),radians(s.yaw),radians(s.roll),'YXZ');
    const box=new T.Box3().setFromObject(previewRoot,true),c=box.getCenter(new T.Vector3()),extent=box.getSize(new T.Vector3());
    previewRoot.position.set(s.x-s.centerX-c.x,s.ground-box.min.y,s.z-s.centerZ-c.z);
    if(guides){guides.traverse(o=>{o.geometry?.dispose();o.material?.dispose();});scene.remove(guides);}
    guides=new T.Group();scene.add(guides);guides.add(new T.GridHelper(s.size,12,0x3d6875,0x899c9e));
    function block(x,z,w,h,d,color){const m=new T.Mesh(new T.BoxGeometry(w,h,d),new T.MeshBasicMaterial({color,wireframe:false,transparent:true,opacity:.55}));m.position.set(x,h/2,z);guides.add(m);}
    block(s.baseX,s.baseZ,9,5,9,0x17bf84);block(s.wreckX,s.wreckZ,9,5,9,0xf07732);
    for(const o of zones())block(o.x,o.z,o.w,o.h,o.d,0xcc3849);
    camera.position.set(Math.sin(az)*s.size*.8,s.size*.64,Math.cos(az)*s.size*.8);camera.lookAt(0,0,0);
    const w=el('preview').clientWidth||600;renderer.setSize(w,240,false);camera.aspect=w/240;camera.updateProjectionMatrix();renderer.render(scene,camera);
    el('stats').textContent=parsed.triangles.toLocaleString('nl-NL')+' driehoeken · model '+[extent.x,extent.y,extent.z].map(n=>n.toFixed(1)).join(' × ')+' m · '+(parsed.credits||'Vul de bronvermelding in.');
  }
  function changed(){try{paint();el('progress').textContent='Voorbeeld bijgewerkt.';}catch(e){el('progress').textContent=e.message;}}
  el('fields').oninput=changed;el('zones').oninput=changed;
  el('load').onclick=async()=>{
    if(busy)return;const secret=el('token').value;reset();const gen=generation;busy=true;el('load').disabled=true;
    try{
      const type=el('type').value,source=el('source').value.trim();
      const progress=s=>{if(gen===generation)el('progress').textContent=s;};progress('Bestanden en materialen lezen…');
      if(type==='file'&&!el('files').files.length)throw Error('Selecteer eerst een GLB, glTF of ZIP.');
      const result=await readSource({files:type==='file'?[...el('files').files]:null,url:type==='url'?source:null,ion:type==='ion'?source:null,token:secret,progress});
      if(gen!==generation)return;
      parsed=result;model=parsed.group;previewRoot=new T.Group();previewRoot.add(model);
      renderer=new T.WebGLRenderer({antialias:true});scene=new T.Scene();scene.background=new T.Color(0xe7eeed);
      scene.add(new T.HemisphereLight(0xffffff,0xbbcec3,2.2),previewRoot);const light=new T.DirectionalLight(0xffffff,2);light.position.set(10,20,10);scene.add(light);
      camera=new T.PerspectiveCamera(42,2,.1,6000);el('details').hidden=false;const canvas=renderer.domElement;el('preview').replaceChildren(canvas);
      canvas.onpointerdown=e=>canvas.setPointerCapture(e.pointerId);canvas.onpointermove=e=>{if(e.buttons){az+=e.movementX*.01;changed();}};
      paint();progress('Voorbeeld gereed. Controleer schaal, basis en incidentlocatie.');
    }catch(e){if(gen===generation)el('progress').textContent='Laden mislukt. '+(e instanceof TypeError?'Controleer bron, bereikbaarheid, CORS en leesrecht.':e.message);}
    finally{busy=false;el('load').disabled=false;}
  };
  el('save').onclick=async()=>{
    if(!parsed||busy)return;busy=true;el('save').disabled=true;
    try{
      paint();const s=settings(),credit=[parsed.credits,el('credit').value.trim()].filter(Boolean).join(' · ');
      if(!credit)throw Error('Vul maker en gebruiksrecht in.');
      el('progress').textContent='Terreinhoogte, obstakels en textures verwerken…';await new Promise(r=>setTimeout(r,30));
      const layers=raster(previewRoot,s.size);
      const glb=await new GLTFExporter().parseAsync(previewRoot,{binary:true,maxTextureSize:2048});
      if(glb.byteLength>24*1024**2)throw Error('Verwerkt model groter dan 24 MiB.');
      await activate({settings:s,zones:zones(),name:el('name').value.trim(),credit,glb:encoded(glb),...layers});
      dialog.close();
    }catch(e){el('progress').textContent='Import niet toegepast. '+e.message;}
    finally{busy=false;el('save').disabled=false;}
  };
  return ()=>{
    for(const [k,[,initial]] of Object.entries(fields))el(k).value=initial;
    el('files').value='';el('type').value='file';el('source').value='';el('credit').value='';el('zones').value='';el('name').value='Mijn oefenterrein';
    mode();dialog.showModal();
  };
}

