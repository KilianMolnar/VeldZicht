/* Private application server and CORS source. No changes to the current mission. */
const {chromium}=require('playwright');
const fs=require('node:fs/promises'),path=require('node:path'),os=require('node:os'),http=require('node:http');
const {spawn}=require('node:child_process'),{once}=require('node:events'),assert=require('node:assert/strict');
async function main(){
 const root=path.resolve(__dirname,'..'),fixtures=process.env.VELDZICHT_FIXTURES;
 assert.ok(fixtures,'Geef het pad van de officiële testbestanden via VELDZICHT_FIXTURES.');
 const data=await fs.mkdtemp(path.join(os.tmpdir(),'veldzicht-importtest-'));
 const server=spawn(process.env.VELDZICHT_PYTHON||'python',['-u','server.py','--port','0'],{cwd:root,windowsHide:true,env:{...process.env,VELDZICHT_DATA:data}});
 server.stderr.pipe(process.stderr);let browser;
 const source=http.createServer(async(req,res)=>{
   res.setHeader('Access-Control-Allow-Origin','*');res.setHeader('Access-Control-Allow-Headers','Authorization');
   if(req.method==='OPTIONS'){res.end();return;}
   if(req.headers.authorization!=='Bearer test-geheim'){res.writeHead(403).end();return;}
   const name=req.url==='/tileset.json'?'cesium-voorbeeld.json':'0_0_0-1_1_2.glb';
   res.end(await fs.readFile(path.join(fixtures,name)));
 });
 try{
  const [line]=await once(server.stdout,'data');const url=line.toString().match(/http:\/\/127\.0\.0\.1:\d+/)[0];
  source.listen(0,'127.0.0.1');await once(source,'listening');
  browser=await chromium.launch({executablePath:process.env.VELDZICHT_BROWSER||undefined,args:['--enable-unsafe-swiftshader']});
  const p=await browser.newPage({viewport:{width:1420,height:960}});p.setDefaultTimeout(20000);
  const errors=[];p.on('pageerror',e=>errors.push(e.message));await p.goto(url);await p.waitForSelector('#play:enabled');
  const state=async()=>await (await p.request.get(url+'/api/state')).json();
  const api=async(k,b)=>{const r=await p.request.post(url+'/api/'+k,{data:b});assert.ok(r.ok(),await r.text());return r.json();};
  const edit=async()=>{await p.click('[data-nav=instellingen]');await p.click('#import-location');};
  async function load(){
    await p.click('#imp-load');await p.waitForFunction(()=>!document.querySelector('#imp-load').disabled);
    assert.ok(await p.locator('#imp-details').isVisible(),await p.textContent('#imp-progress'));
  }
  async function commit(name){
    await p.fill('#imp-name',name);await p.fill('#imp-credit','Testbron · lokale verificatie');
    await p.click('#imp-save');await p.waitForFunction(()=>!document.querySelector('#imp-save').disabled);
    assert.ok(await p.locator('#imp-details').isHidden(),await p.textContent('#imp-progress'));
    const s=await state();assert.match(s.config.location,/^[a-f0-9]{32}$/);return s;
  }
  const upload=async files=>p.setInputFiles('#imp-files',files.map(n=>path.join(fixtures,n)));
  await edit();await upload(['BoxTextured.gltf','BoxTextured0.bin']);await p.click('#imp-load');
  await p.waitForFunction(()=>document.querySelector('#imp-progress').textContent.includes('mislukt'));assert.equal((await state()).config.location,'wijk');
  await upload(['BoxTextured.gltf','BoxTextured0.bin','CesiumLogoFlat.png']);await load();await p.fill('#imp-scale','12');await commit('Textureproef');
  await edit();const blender=JSON.parse(await fs.readFile(path.join(fixtures,'IridescenceSuzanne.gltf'),'utf8'));assert.match(blender.asset.generator,/Blender/);
  await upload(['IridescenceSuzanne.gltf',...new Set([...(blender.buffers||[]),...(blender.images||[])].map(r=>r.uri).filter(Boolean))]);await load();await p.fill('#imp-scale','9');await p.click('#imp-details summary');await p.fill('#imp-zones','closed -10 -23 8 12 25');await commit('Blender-export');
  const gltfZip=path.join(data,'gltf.zip'),b3dmZip=path.join(data,'b3dm.zip');
  const makePackages=`import json,pathlib,struct,sys,zipfile
p=pathlib.Path(sys.argv[1])
with zipfile.ZipFile(sys.argv[2],'w') as z:
 for name in ('BoxTextured.gltf','BoxTextured0.bin','CesiumLogoFlat.png'):z.write(p/name,'pakket/'+name)
b=(p/'0_0_0-1_1_2.glb').read_bytes()
tile=struct.pack('<4s6I',b'b3dm',1,len(b)+48,20,0,0,0)+b'{"BATCH_LENGTH":0}  '+b
ts=json.loads((p/'cesium-voorbeeld.json').read_text())
ts['asset']['version']='1.0'
ts['root']['content']={'url':'tile.b3dm'}
with zipfile.ZipFile(sys.argv[3],'w') as z:
 z.writestr('tileset.json',json.dumps(ts));z.writestr('tile.b3dm',tile)`;
  require('node:child_process').execFileSync(process.env.VELDZICHT_PYTHON||'python',['-c',makePackages,fixtures,gltfZip,b3dmZip]);
  for(const packed of [gltfZip,b3dmZip]){await edit();await p.setInputFiles('#imp-files',packed);await load();await commit(path.basename(packed));}
  await edit();await upload(['blender.glb']);await load();await commit('GLB-test');
  for(const demo of ['Oefenwerf.glb','Oefenwerf-Tiles.zip']){
    await edit();await p.setInputFiles('#imp-files',path.join(root,'examples',demo));await load();
    await p.fill('#imp-baseX','-35');await p.fill('#imp-baseZ','-77');
    const prior=(await state()).config.location;await p.click('#imp-save');
    await p.waitForFunction(()=>document.querySelector('#imp-progress').textContent.includes('niet toegepast'));
    assert.equal((await state()).config.location,prior);
    await p.fill('#imp-baseX','-45');await p.fill('#imp-baseZ','28');await commit('Oefenwerf');
    const w=await (await p.request.get(url+'/api/world')).json();assert.ok(w.surface.some(h=>h>8));
    if(demo.endsWith('.glb')&&process.env.VELDZICHT_IMAGES){await p.waitForTimeout(600);await p.screenshot({path:path.join(process.env.VELDZICHT_IMAGES,'oefenwerf.png')});}
  }
  const zip=path.join(data,'tile-pack.zip');require('node:child_process').execFileSync(process.env.VELDZICHT_PYTHON||'python',['-c',"import sys,zipfile,pathlib; p=pathlib.Path(sys.argv[2]); z=zipfile.ZipFile(sys.argv[1],'w');z.write(p/'cesium-voorbeeld.json','tiles/tileset.json');z.write(p/'0_0_0-1_1_2.glb','tiles/0_0_0-1_1_2.glb');z.close()",zip,fixtures]);
  await edit();await p.setInputFiles('#imp-files',zip);await load();await commit('Lokaal Tiles-pakket');
  await p.route('https://api.cesium.com/v1/assets/123/endpoint',async route=>{
    assert.equal(route.request().headers().authorization,'Bearer ion-proef');
    await route.fulfill({json:{type:'3DTILES',url:'http://127.0.0.1:'+source.address().port+'/tileset.json',accessToken:'test-geheim',attributions:[{html:'CesiumGS testcredit'}]}});
  });
  await edit();await p.selectOption('#imp-type','ion');await p.fill('#imp-source','123');await p.fill('#imp-token','ion-proef');await load();const ion=await commit('Ion-contractproef');
  const ionMeta=await (await p.request.get(url+'/api/locations/'+ion.config.location)).text();assert.ok(ionMeta.includes('CesiumGS testcredit')&&!/test-geheim|ion-proef/.test(ionMeta));
  if(process.env.VELDZICHT_PUBLIEKE_TILES_URL){
    await edit();await p.selectOption('#imp-type','url');await p.fill('#imp-source',process.env.VELDZICHT_PUBLIEKE_TILES_URL);await load();
    const publicRun=await commit('Publieke CesiumGS-bron');assert.ok((await p.request.get(url+'/models/'+publicRun.config.location+'.glb')).ok());
    console.log('Publieke tileset rechtstreeks opgehaald, genormaliseerd en als locatie heropend.');
  }
  await edit();await p.selectOption('#imp-type','url');await p.fill('#imp-source','http://127.0.0.1:'+source.address().port+'/tileset.json');await p.fill('#imp-token','test-geheim');await load();await p.fill('#imp-scale','16');
  if(process.env.VELDZICHT_IMAGES)await p.screenshot({path:path.join(process.env.VELDZICHT_IMAGES,'import-preview.png')});
  const final=await commit('Cesium 3D Tiles');const world=await (await p.request.get(url+'/api/world')).json();assert.ok(world.surface.some(h=>h>5));
  const saved=await (await p.request.get(url+'/api/locations/'+final.config.location)).text();assert.ok(!saved.includes('test-geheim'));assert.ok(!(await (await p.request.get(url+'/api/export.json')).text()).includes('test-geheim'));
  await api('reset',{location:'centrum'});await api('reset',{location:final.config.location});assert.equal((await state()).config.location,final.config.location);
  assert.ok((await p.request.get(url+'/models/'+final.config.location+'.glb')).ok());
  await p.selectOption('#map-mode','explore');await api('params',{rate:16});await api('start',{});await p.waitForTimeout(800);await api('pause',{});
  const before=await state();assert.ok(before.discovered.length>0);await p.click('#abort');
  const deadline=Date.now()+60000;let stop=await state();while(stop.status!=='finished'&&Date.now()<deadline){await p.waitForTimeout(180);stop=await state();}assert.equal(stop.status,'finished',stop.error||stop.reason);
  const recordings=await (await p.request.get(url+'/api/replays')).json();assert.ok(Object.keys(recordings).length,JSON.stringify(await state()).slice(-500));
  const replayId=Object.keys(recordings)[0];const archive=path.join(data,'replays',replayId+'.zip');
  require('node:child_process').execFileSync(process.env.VELDZICHT_PYTHON||'python',['-c',"import zipfile,sys;z=zipfile.ZipFile(sys.argv[1]);assert all(b'test-geheim' not in z.read(n) and b'ion-proef' not in z.read(n) for n in z.namelist())",archive]);
  await p.click('#replays');await p.waitForSelector('.replay [data-k=play]:enabled').catch(async e=>{throw Error(e.message+' '+await p.locator('.replay').innerText());});
  const slider=p.locator('.replay [data-k=time]');await p.waitForFunction(()=>Number(document.querySelector('.replay [data-k=time]').max)>0);await slider.fill(await slider.getAttribute('max'));await p.waitForTimeout(350);
  await p.selectOption('.replay [data-k=cam]','fpv');await slider.fill('0');await p.waitForFunction(()=>document.querySelector('.replay [data-k=notice]').textContent.includes('0 gedeelde vondsten'));
  await p.click('.replay .dialog-head button');await p.click('[data-nav=instellingen]');await p.click('#algorithm-add');
  await p.fill('#alg-name','Proefpad');await p.fill('#alg-desc','Testregels');await p.click('#alg-test');await p.click('#alg-save');await p.selectOption('#location-select','bergen');await p.selectOption('#scenario','front');
  await p.click('#setup button[type=submit]');await p.waitForTimeout(500);const custom=await state();assert.match(custom.config.strategy,/^[a-f0-9]{32}$/);
  await api('step',{});assert.ok((await state()).drones[0].sector);
  await p.selectOption('#map-mode','full');await p.click('#layer-button');await p.check('#truth');await p.click('#layer-button');
  if(process.env.VELDZICHT_IMAGES)await p.screenshot({path:path.join(process.env.VELDZICHT_IMAGES,'bergdal.png')});
  await p.click('[data-nav=instellingen]');p.once('dialog',dialog=>dialog.accept());await p.click('#defaults');await p.waitForTimeout(500);
  assert.equal((await state()).config.strategy,'cooperative');assert.equal((await state()).config.location,'bergen');assert.equal((await state()).time,0);
  assert.ok(Object.keys(await (await p.request.get(url+'/api/replays')).json()).length);
  assert.deepEqual(errors,[]);console.log('Import GLB, Blender-glTF, externe texture, foutbehoud, Cesium URL + token, opname, POV, terugspoelen en eigen algoritme geslaagd.');
 }finally{if(browser)await browser.close();source.close();server.kill();}
}
main().catch(e=>{console.error(e);process.exitCode=1;});

