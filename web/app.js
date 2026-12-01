import {installImporter} from './import-ui.js';
import {installSightDemo} from './sight-demo.js';
import {installReplay} from './replay.js';
import {installBuilder,renderSensors,renderObservations} from './builder.js';
import {installFullscreen} from './hud.js';
import {showBatch, configureBatchMethods, syncBatchDuration} from './batch.js';
const $ = (id) => document.getElementById(id);
const all = (selector, root = document) => [...root.querySelectorAll(selector)];
const node = (name, text) => {
  const el = document.createElement(name);
  if (text !== undefined) el.textContent = text;
  return el;
};
const symbols = {
  drone:'M6 6l12 12M18 6 6 18 M9 6a3 3 0 1 1-6 0 3 3 0 0 1 6 0Zm12 0a3 3 0 1 1-6 0 3 3 0 0 1 6 0ZM9 18a3 3 0 1 1-6 0 3 3 0 0 1 6 0Zm12 0a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z',
  radar:'M12 3a9 9 0 1 0 9 9 M12 7a5 5 0 1 0 5 5 M12 12l7-7',
  sliders:'M4 7h5m5 0h6M4 17h10m5 0h1 M9 4h5v6H9zM14 14h5v6h-5z',
  compare:'M5 20V9h4v11zm10 0V3h4v17z',list:'M8 6h12M8 12h12M8 18h12M4 6h.1M4 12h.1M4 18h.1',
  reset:'M4 10a8 8 0 1 1 1 7M4 4v6h6',play:'m7 4 13 8-13 8z',pause:'M7 4h3v16H7zM14 4h3v16h-3z',
  person:'M15 7a3 3 0 1 1-6 0 3 3 0 0 1 6 0ZM5 20v-2a7 7 0 0 1 14 0v2',
  coverage:'M8 3H3v5m13-5h5v5M3 16v5h5m13-5v5h-5m-8-9 3 3 6-7',
  clock:'M21 12a9 9 0 1 1-18 0 9 9 0 0 1 18 0ZM12 6v6l4 2',
  cube:'m12 2 9 5v10l-9 5-9-5V7Zm0 20V12m9-5-9 5-9-5',
  layers:'m12 3 9 5-9 5-9-5zm-9 9 9 5 9-5M3 16l9 5 9-5',
  down:'m6 9 6 6 6-6',right:'m9 5 7 7-7 7',left:'m15 5-7 7 7 7',
  overview:'M3 8V4h5m8 0h5v4m0 8v4h-5m-8 0H3v-4m3-5 6-4 6 4-6 4z',
  orbit:'M4 15c-3-4 1-8 7-10s11 0 10 4-6 8-12 9c-5 1-7 0-6-3Zm12-3a4 4 0 1 1-8 0 4 4 0 1 1 8 0Z',
  track:'M3 9V4h5m8 0h5v5m0 6v5h-5m-8 0H3v-5m12-3a3 3 0 1 1-6 0 3 3 0 0 1 6 0Z',
  video:'M3 6h12v12H3zm12 4 6-4v12l-6-4',battery:'M2 7h17v10H2zm18 3h2v4h-2M5 10v4m3-4v4m3-4v4',
  map:'m3 5 6-2 6 3 6-2v15l-6 2-6-3-6 2zm6-2v15m6-12v15',
  pulse:'M2 12h5l3-8 4 16 3-8h5',gauge:'M4 18a9 9 0 1 1 16 0ZM12 15l5-7',
  step:'m5 5 11 7-11 7zm13 0v14',folder:'M3 6h6l2 2h10v11H3z',
  download:'M12 3v11m-5-5 5 5 5-5M4 16v4h16v-4', wind:'M2 8h13a3 3 0 1 0-3-3M2 12h17a3 3 0 1 1-3 3M3 16h5',
  radio:'M9 9a4 4 0 0 0 0 6m6-6a4 4 0 0 1 0 6M6 5a9 9 0 0 0 0 14M18 5a9 9 0 0 1 0 14M12 12h.1',
  expand:'M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5',
};
function icon(name) {
  const svg = document.createElementNS('http://www.w3.org/2000/svg','svg');
  svg.setAttribute('viewBox','0 0 24 24');
  svg.setAttribute('class','ui-icon');
  svg.setAttribute('aria-hidden','true');
  const path = document.createElementNS(svg.namespaceURI,'path');
  path.setAttribute('d',symbols[name]);
  svg.append(path);
  return svg;
}
all('i[data-icon]').forEach(el => el.replaceWith(icon(el.dataset.icon)));

const intl = new Intl.NumberFormat('nl-NL',{maximumFractionDigits:1});
const n = value => Number.isFinite(value) ? intl.format(value) : '–';
const padded = value => String(value).padStart(2,'0');
const time = seconds => Number.isFinite(seconds) ? padded(Math.floor(seconds / 60))+':'+padded(Math.floor(seconds % 60)) : '–';
const statusName = {ready:'Gereed',running:'Missie actief',paused:'Gepauzeerd',finished:'Afgerond'};
const cameraName = {overview:'Overzicht',free:'Vrije camera',follow:'Volgcamera',fpv:'Dronecamera'};
const options = {routes:true,sectors:false,sensors:false,labels:true,quality:'medium'};
const measurements = [
  ['first_contacts','Eerste sensorcontacten','Unieke personen met een eerste sensorsignaal, inclusief kandidaten.'],
  ['redetections','Herdetecties','Nieuw sensorsignaal na een volledige scan buiten beeld van alle persoonsensoren.'],
  ['lost_contacts','Uit beeld geraakt','Aantal overgangen van een gevolgd contact naar buiten beeld.'],
  ['redetection_delay_s','Tijd tot herdetectie (s)','Gemiddelde tijd van eerste contact tot een herdetectie.'],
  ['visible_person_time_pct','Zichtbare persoonstijd (%)','Zichtbare persoonseconden gedeeld door alle bemonsterde persoonseconden.'],
  ['unseen_person_time_pct','Persoonstijd uit beeld (%)','Complement van het aandeel zichtbare persoonstijd.'],
  ['found','Unieke vondsten','Aantal verschillende personen dat minstens één drone heeft gedetecteerd.'],
  ['shared','Gedeelde vondsten','Unieke detecties die de basis via een verbinding hebben bereikt.'],
  ['first','Tijd tot eerste vondst','Simulatietijd in seconden totdat een drone de eerste persoon detecteert.'],
  ['coverage','Visueel op personen gescand','Aandeel grondcellen binnen een actieve optische camera en vrije zichtlijn. LiDAR en warmtebeeld tellen hier niet mee.'],
  ['terrain_coverage','Terrein in kaart','Aandeel terreincellen waargenomen door minstens één actieve sensor, inclusief LiDAR.'],
  ['inspected','Voorlopige statussen','Unieke personen met voldoende optische detailwaarnemingen voor een voorlopige status.'],
  ['energy_wh','Energie in Wh','Werkelijk verbruik volgens framevermogen, totale massa, actieve sensoren en vluchtomstandigheden.'],
  ['overlap','Overlap','Aandeel van de bekeken grondcellen dat door meer dan één drone is gezien.'],
  ['distance','Afgelegde afstand','Totale driedimensionale vliegafstand van alle drones in meters.'],
  ['energy','Energiegebruik','Totaal verbruik van alle drones, opgeteld in batterijprocentpunten (pp).'],
  ['available','Inzetbare drones','Aantal toestellen dat nog voor zoekwerk beschikbaar is.'],
];
const metricUnits = {first:' s',coverage:'%',terrain_coverage:'%',overlap:'%',distance:' m',energy:' pp',energy_wh:' Wh'};
function metricValue(key,value) {
  if (value == null) return key === 'overlap' ? 'N.v.t.' : 'Niet gemeten';
  return n(value)+(metricUnits[key] || '');
}
let schema, state, world, scene, selected=1, camera='overview';
let page='missie', worldRevision=null, activeRequest=0, busy=false, comparison=null;
let serverOnline=false, loadingSchema=null, toastTimer, lastEventKey='', fullEvents=[], nextEvent=0;
let eventRevision=null, eventsPending=false, comparePending=false, comparisonGeneration=0;
const importSizes=new Map();
const restartDraft={}, controls=new Map(), editing=new Set();
const builder=installBuilder({api,getState:()=>state,getCount:()=>restartDraft.drones??state?.config.drones??8,command,toast,onError:showError});
function print(id,value) {
  const el=$(id);
  if (el.textContent !== String(value)) el.textContent=value;
}
function toast(message) {
  clearTimeout(toastTimer);print('toast',message);$('toast').hidden=false;
  toastTimer=setTimeout(()=>$('toast').hidden=true,2800);
}
function error(message) {
  print('alert',message);$('alert').hidden=!message;
}
function connection(online) {
  serverOnline=online;
  const el=$('api-status');
  el.className='api-status '+(online?'online':'offline');
  el.lastChild.nodeValue=online?'Lokaal verbonden':'Geen verbinding';
}
async function api(path, body) {
  const method=body === undefined ? {} : {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(body)};
  const response=await fetch('/api/'+path,{...method,cache:'no-store',signal:AbortSignal.timeout(path==='import'?120000:12000)});
  const data=await response.json();
  if (!response.ok) throw new Error(data.error || 'Het verzoek is mislukt ('+response.status+').');
  return data;
}
function showError(err) { error('Verzoek mislukt. '+err.message); }
function navigate() {
  const hash=location.hash.slice(1);
  page=['dronebouwer','instellingen','vergelijken','batchsimulatie','logboek'].includes(hash)?hash:'missie';
  all('[data-page]').forEach(el=>el.hidden=el.dataset.page!==page);
  all('[data-nav]').forEach(el=>{ if(el.dataset.nav===page) el.setAttribute('aria-current','page'); else el.removeAttribute('aria-current'); });
  closeLayers();
  showBatch(page === 'batchsimulatie');
  if(page==='dronebouwer')builder.open().catch(showError);
  if(page==='instellingen')builder.refresh().catch(showError);
  if (state) {
    render();
    if (page==='logboek') refreshEvents();
    if (page==='vergelijken') refreshComparison();
    if (page==='missie') requestAnimationFrame(drawMap);
  }
  window.scrollTo(0,0);
}
window.addEventListener('hashchange',navigate);
function closeLayers() { $('layers').hidden=true;$('layer-button').setAttribute('aria-expanded','false'); }
installSightDemo(() => { closeLayers(); $('layer-button').focus(); });
$('layer-button').addEventListener('click',()=>{
  $('layers').hidden=!$('layers').hidden;
  $('layer-button').setAttribute('aria-expanded',String(!$('layers').hidden));
});
document.addEventListener('click',e=>{if(!e.target.closest('.popover-wrap')) closeLayers();});
document.addEventListener('keydown',e=>{if(e.key==='Escape'&&!$('layers').hidden){closeLayers();$('layer-button').focus();}});
for (const el of all('[data-option]')) el.addEventListener('change',()=>{ options[el.dataset.option]=el.checked;scene?.setOptions(options); });
$('quality').addEventListener('change',e=>{options.quality=e.target.value;scene?.setOptions(options);});
let truthRequest=0,truthPeople=[],truthTick=null;
$('truth-person-id').oninput=()=>drawMap();
async function syncTruth(refresh=false) {
  const request=++truthRequest;
  if(refresh!==true){truthPeople=[];scene?.setTruth(null);$('truth-stamp').hidden=true;$('truth-person').hidden=true;drawMap();}
  if (!$('truth').checked || !scene || options.explore) return;
  try {
    const data=await api('instructor/truth');
    if (request!==truthRequest) return;
    truthPeople=data.victims;truthTick=Math.floor(data.time);$('truth-person').hidden=false;$('truth-person-id').max=truthPeople.length;drawMap();
    scene.setTruth(data.victims);$('truth-stamp').hidden=false;
  } catch(err) {
    if(request===truthRequest){$('truth').checked=false;showError(err);}
  }
}
$('truth').addEventListener('change',syncTruth);
function chooseCamera(mode) {
  camera=mode; scene?.setCamera(mode);
  all('[data-camera]').forEach(el=>el.setAttribute('aria-pressed',String(el.dataset.camera===mode)));
  const name=cameraName[mode]+(['follow','fpv'].includes(mode)?' · D'+padded(selected):'');
  print('camera-stamp',name.toUpperCase());
  print('view-guide',mode==='free'?'Slepen om te draaien · Scrollen om te zoomen':'OEFENGEBIED / SAR');
}
all('[data-camera]').forEach(el=>el.addEventListener('click',()=>chooseCamera(el.dataset.camera)));
const hud=installFullscreen({panel:document.querySelector('.scene-panel'),viewport:document.querySelector('.scene-panel .viewport'),
  button:$('fullscreen-button'),onPlay:()=>$('play').click(),onError:showError});
function selectDrone(value) {
  if(!state?.drones.some(d=>d.id===value)) return;
  selected=value;scene?.setSelection(value);
  renderFleet();drawMap();hud.render(state,selected);
  if (['follow','fpv'].includes(camera)) chooseCamera(camera);
}
async function initScene() {
  try {
    const {createScene}=await import('./scene.js');
    scene=createScene($('scene'),selectDrone,fps=>print('fps',Math.round(fps)+' FPS'));
    if(world) scene.setWorld(world);
    if(state) scene.setState(state);
    scene.setOptions(options);scene.setSelection(selected);chooseCamera(camera);
    if($('truth').checked) syncTruth();
    $('scene-error').hidden=true;
  } catch(err) {
    print('scene-error','Het 3D-beeld kon niet starten. Gebruik een browser met WebGL 2 en ingeschakelde grafische versnelling. '+err.message);
    $('scene-error').hidden=false;
  }
}
function makeOptions(id, entries) {
  $(id).replaceChildren(...Object.entries(entries).map(([value,label])=>{
    const opt=node('option',label);opt.value=value;return opt;
  }));
}
async function loadSchema() {
  if (schema) return;
  if (!loadingSchema) loadingSchema=api('schema').then(data=>{
    if(!data.parameters?.walk_speed)throw new Error('Open Veldzicht 3.1 met Start Veldzicht.cmd op poort 8768.');
    schema=data;
    configureBatchMethods(data.batch_methods);
    makeOptions('location-select',data.locations);
    makeOptions('scenario',Object.fromEntries(Object.entries(data.scenarios).map(([k,v])=>[k,v.label])));
    makeOptions('strategy',data.strategies);
    buildControls();
    $('seed').max=2147483647;
    $('methods').replaceChildren(...measurements.map(([,label,desc])=>{
      const p=node('p');p.append(node('strong',label),desc);return p;
    }));
  }).finally(()=>loadingSchema=null);
  await loadingSchema;
}
async function applyState(data,request) {
  if (request!==activeRequest) return;
  if (worldRevision!==data.revision) {
    const map=await api('world');
    if (request!==activeRequest) return;
    world=map;scene?.setWorld(map);worldRevision=data.revision;
    comparisonGeneration++;comparison=null;
    eventRevision=null;nextEvent=0;fullEvents=[];lastEventKey='';
    Object.keys(restartDraft).forEach(k=>delete restartDraft[k]);
    $('location-select').value=data.config.location;
    $('person-dynamics').value=data.config.person_dynamics??'static';
    $('strategy').value=data.config.strategy;$('scenario').value=data.config.scenario;$('seed').value=data.config.seed;
    print('asset-credit',map.credit||'');
    print('scenario-description',schema.scenarios[data.config.scenario].description);
    $('restart-note').textContent='Instellingen met het label ‘Nieuwe missie’ worden bij het laden toegepast.';
    if (!$('truth').checked) scene?.setTruth(null); else syncTruth();
  }
  state=data;
  syncBatchDuration(data.config.time_limit);
  if(page==='missie'&&$('truth').checked&&truthPeople.length&&data.config.person_dynamics==='dynamic'&&Math.floor(data.time)!==truthTick)await syncTruth(true);
  if(page==='instellingen')builder.refresh().catch(showError);
  if (!data.drones.some(d=>d.id===selected)) {
    selected=data.drones[0]?.id||1;
    scene?.setSelection(selected);
    chooseCamera(camera);
  }
  scene?.setState(state);
  connection(true);
  if(data.error) error(data.error);
  render();
}
async function poll() {
  if (!busy) {
    const request=++activeRequest;
    try {
      await loadSchema();
      const data=await api('state');
      if(request===activeRequest && !serverOnline) error('');
      await applyState(data,request);
    } catch(err) {
      if(request===activeRequest){connection(false);error('Lokale simulatie onbereikbaar. '+err.message);renderActions();}
    }
    if(page==='logboek') refreshEvents();
    if(page==='vergelijken') refreshComparison();
  }
  setTimeout(poll,page==='missie' && !document.hidden ? 220 : 650);
}
async function command(endpoint,payload={},message='') {
  if(busy) return false;
  const request=++activeRequest;
  busy=true;renderActions();
  try {
    const data=await api(endpoint,payload);
    error('');await applyState(data,request);if(message)toast(message);return true;
  } catch(err) { showError(err);if(state) syncControls();return false; }
  finally { busy=false;renderActions(); }
}
function renderActions() {
  const playing=state?.status==='running';
  const ending=state?.status==='finished';
  const label=ending?'Missie afgerond':playing?'Pauzeren':state?.status==='paused'||state?.time>0?'Hervatten':'Start missie';
  const play=$('play');
  if(play.textContent!==label) play.replaceChildren(icon(playing?'pause':'play'),node('span',label));
  play.disabled=!serverOnline||busy||ending||!!state?.error;
  $('step').disabled=!serverOnline||busy||ending||playing||!!state?.error;
  $('reset').disabled=!serverOnline||busy;
  $('setup').querySelector('button[type=submit]').disabled=!serverOnline||busy;
  $('quick-rate').disabled=!serverOnline||busy||ending;
  for(const {el,p} of controls.values()) el.disabled=!serverOnline||busy||(!p.restart&&ending);
}
$('play').addEventListener('click',()=>command(state.status==='running'?'pause':'start'));
$('step').addEventListener('click',()=>command('step',{},'Eén tijdstap uitgevoerd ('+schema.dt.toLocaleString('nl-NL')+' s).'));
$('reset').addEventListener('click',()=>command('reset',{},'Beginstatus hersteld.'));

function bounds(input,p) { input.min=p.min;input.max=p.max;input.step=p.step; }
function formattedParam(p,v) { return n(Number(v))+(p.unit==='°'||p.unit==='%'?'':' ')+p.unit; }
const parameterGroups=[
  ['Persoonsmodel · simulatieaannames','person',['weight_deceased','weight_injured','weight_healthy','weight_shelter','walk_speed','crawl_speed','decision_interval','rest_chance','social_radius','shelter_preference','motion_noise']],
  ['Scenario en vloot','drone',['drones','victims','area','time_limit']],
  ['Weer en zicht','wind',['wind','gusts','wind_dir','wind_limit','temperature','rain','rain_limit','visibility','smoke','light']],
  ['Vlucht en sensor','track',['altitude','speed','sensor','battery']],
  ['Communicatie en tijd','radio',['comm','dropout','rate']],
];
function buildControls() {
  for (const [title,glyph,keys] of parameterGroups) {
    const section=node('section');section.className='panel';
    const head=node('div');head.className='panel-head';const h=node('h2');h.append(icon(glyph),title);head.append(h);
    const grid=node('div');grid.className='control-grid';
    section.append(head,grid);$('parameters').append(section);
    if(keys.includes('wind'))section.insertBefore(liveWeather(),grid);
    for (const key of keys) {
      const p=schema.parameters[key];if(!p)continue;
      const row=node('div');row.className='control';
      const top=node('div');top.className='control-top';
      const label=node('label',p.label);label.htmlFor='p-'+key;
      const out=node('output');out.htmlFor='p-'+key;
      const el=node('input');el.id='p-'+key;el.type='range';bounds(el,p);
      const bottom=node('div');bottom.className='control-bottom';
      const timing=node('span',p.restart?'Nieuwe missie':'Direct');timing.className='control-timing '+(p.restart?'restart':'');
      bottom.append(node('span',formattedParam(p,p.min)+' – '+formattedParam(p,p.max)),timing);
      const desc=node('p',p.help);desc.id='help-'+key;desc.className='micro';el.setAttribute('aria-describedby',desc.id);
      top.append(label,out);row.append(top,el,bottom,desc);grid.append(row);controls.set(key,{el,p,out});
      el.addEventListener('input',()=>{editing.add(key);out.value=formattedParam(p,el.value);});
      el.addEventListener('change',async()=>{
        const value=Number(el.value);
        if(p.restart) {
          restartDraft[key]=value;
          print('restart-note','Er staan wijzigingen klaar. Kies ‘Nieuwe missie laden’ om ze toe te passen.');
        } else {
          await command('params',{[key]:value},p.label+' aangepast.');
        }
        editing.delete(key);syncControls();if(key==='drones')builder.refresh().catch(showError);
      });
    }
  }
  const rate=$('quick-rate'), p=schema.parameters.rate;
  bounds(rate,p);print('rate-hint',formattedParam(p,p.min)+' – '+formattedParam(p,p.max)+' · werkt direct.');
  rate.addEventListener('input',()=>{editing.add('quick');$('quick-rate-output').value=formattedParam(p,rate.value);});
  rate.addEventListener('change',async()=>{
    await command('params',{rate:Number(rate.value)},'Simulatiesnelheid aangepast.');
    editing.delete('quick');syncControls();
  });
}
function liveWeather() {
  // Haalt actueel weer op via de lokale server (Open-Meteo) en past het direct toe op de missie.
  const box=node('div');box.className='control live-weather';
  const row=node('div');row.className='control-top';
  const field=(label,value,min,max)=>{const el=node('input');el.type='number';el.step='0.0001';el.min=min;el.max=max;el.value=value;el.setAttribute('aria-label',label);el.style.width='7.5em';return el;};
  let saved=null;try{saved=JSON.parse(localStorage.getItem('veldzicht-weerlocatie')||'null');}catch{}
  const lat=field('Breedtegraad',saved?.lat??51.4416,-90,90), lon=field('Lengtegraad',saved?.lon??5.4697,-180,180);
  const button=node('button','Actueel weer ophalen');button.type='button';button.className='button ghost';
  const here=node('button','Mijn locatie');here.type='button';here.className='button ghost';
  const note=node('p','Locatie voor het weer (standaard Eindhoven). Wind, windstoten, richting, temperatuur, neerslag, zicht en licht worden overgenomen.');note.className='micro';
  row.append(lat,lon,here,button);box.append(row,note);
  here.addEventListener('click',()=>{
    if(!navigator.geolocation)return showError(new Error('Deze browser deelt geen locatie.'));
    navigator.geolocation.getCurrentPosition(p=>{lat.value=p.coords.latitude.toFixed(4);lon.value=p.coords.longitude.toFixed(4);},e=>showError(new Error('Locatie niet beschikbaar: '+e.message)),{timeout:8000});
  });
  button.addEventListener('click',async()=>{
    button.disabled=true;note.textContent='Weer ophalen…';
    try{
      const w=await api('weather?lat='+encodeURIComponent(lat.value)+'&lon='+encodeURIComponent(lon.value));
      try{localStorage.setItem('veldzicht-weerlocatie',JSON.stringify({lat:lat.value,lon:lon.value}));}catch{}
      const m=w.measured, t=(w.time||'').replace('T',' ');
      if(await command('params',w.parameters,'Actueel weer toegepast.'))
        note.textContent=`${w.source} · ${t} (${w.location.timezone}): ${n(m.temperature_2m)} °C, wind ${n(m.wind_speed_10m)} m/s uit ${Math.round(m.wind_direction_10m)}°, stoten ${n(m.wind_gusts_10m)} m/s, neerslag ${n(m.precipitation)} mm, zicht ${n(Math.round(m.visibility))} m.`;
      else note.textContent='Weer opgehaald maar niet toegepast; zie de foutmelding.';
    }catch(err){showError(err);note.textContent='Ophalen mislukt.';}
    finally{button.disabled=false;}
  });
  return box;
}
function syncControls() {
  if(!state) return;
  for(const [key,{el,p,out}] of controls) {
    if(editing.has(key))continue;
    const customArea=key==='area'&&!['wijk','centrum','bergen'].includes($('location-select').value);
    if(key==='area'){el.disabled=customArea;print('help-area',customArea?'De gebiedsmaat is vastgelegd bij het importeren van deze locatie.':p.help);}
    const value=customArea?(importSizes.get($('location-select').value)??state.config.area):(restartDraft[key]??state.config[key]);
    if(el.value!==String(value)) el.value=value;
    out.value=formattedParam(p,value)+(key==='area'?' · '+n(value*value/10000)+' ha':'');
  }
  if(!editing.has('quick')) {
    $('quick-rate').value=state.config.rate;
    $('quick-rate-output').value=formattedParam(schema.parameters.rate,state.config.rate);
  }
}
$('location-select').addEventListener('change',async()=>{
  const id=$('location-select').value;
  if(!['wijk','centrum','bergen'].includes(id)&&!importSizes.has(id)){
    try{importSizes.set(id,(await api('locations/'+id)).settings.size);}catch(err){showError(err);}
  }
  syncControls();
});
$('scenario').addEventListener('change',()=>print('scenario-description',schema.scenarios[$('scenario').value].description));
$('setup').addEventListener('submit',async event=>{
  event.preventDefault();
  // A new mission with the same preset should use the conditions currently shown.
  const same=$('scenario').value===state.config.scenario;
  const config={...(same?state.config:{}),...restartDraft,location:$('location-select').value,scenario:$('scenario').value,strategy:$('strategy').value,seed:Number($('seed').value)};
  config.person_dynamics=$('person-dynamics').value;
  config.fleet=builder.fleet();
  if(schema.locations[config.location]&&!['wijk','centrum','bergen'].includes(config.location)){
    const meta=await api('locations/'+config.location);config.area=meta.settings.size;
  }
  if(await command('reset',config,'Nieuwe missie geladen.')) location.hash='missie';
});
function render() {
  if(!state||!schema) return;
  renderActions();
  if(page==='missie'){
    const {config,metrics:m}=state;
    const scenario=schema.scenarios[config.scenario];
    const title=({veldmeer:'Vliegtuigcrash',rookfront:'Vliegtuigcrash'}[config.scenario]||scenario.label);
    $('page-missie').querySelector('h1').textContent=title+' / '+world.location_name;
    $('abort').disabled=busy||state.aborted||['ready','finished'].includes(state.status);
    $('legend-copy').textContent='Oranje = online drone, ring = geselecteerd. Wit = basis. Donker = onbekend terrein, grijsgroen = terrein gemeten, groen = visueel op personen gescand. Neutraal met ? = kandidaat of status onbekend. ~ = voorlopige inschatting; groen: levend zonder zichtbaar letsel, oranje: mogelijk gewond, rood: mogelijk overleden. Alleen de instructeursweergave toont de scenariowaarheid.';
    print('scenario-name',config.scenario==='veldmeer'?'Standaardscenario':scenario.label);
    print('strategy-name',schema.strategies[config.strategy]);
    print('m-found',n(m.found));print('m-victims','/ '+n(config.victims));
    print('m-shared',n(m.shared)+' gedeeld met de basis');
    print('m-coverage',n(m.coverage));$('coverage-bar').style.width=(m.coverage||0)+'%';
    print('sensor-map-coverage','Terrein in kaart: '+n(m.terrain_coverage)+'% · Visueel gescand: '+n(m.coverage)+'% · Nader beoordeeld: '+n(m.inspected));
    print('m-available',n(m.available));print('m-fleet','/ '+n(config.drones));
    print('m-time',time(state.time));print('m-rate',n(config.rate)+'×');
    $('m-time').title=state.time.toLocaleString('nl-NL')+' simulatieseconden';
    const status=statusName[state.status]||state.status;
    print('run-status',status);$('run-status').className='pill '+({running:'active',paused:'warn'}[state.status]||'');
    print('phase',state.reason || ({ready:'Klaar voor taakverdeling',paused:'Missie staat stil',running:m.available?'Zoekmissie in uitvoering':'Terugkeer naar basis'}[state.status]||status));
    renderFleet();drawMap();syncControls();hud.render(state,selected);
    const events=state.events.slice(-3).reverse();
    const key=JSON.stringify(events);
    if(key!==lastEventKey){renderEventList($('events-mini'),events);lastEventKey=key;}
  } else if(page==='instellingen') syncControls();
  else if(page==='logboek') {
    $('modified').className='pill '+(state.modified?'warn':'');
    print('modified',state.modified?'Handmatig gewijzigde run':'Geen ingrepen tijdens vlucht');
    print('log-identity',schema.strategies[state.config.strategy]+' · Seed '+state.config.seed+' · '+schema.scenarios[state.config.scenario].label);
    $('all-metrics').replaceChildren(...measurements.map(([k,l])=>{const div=node('div');div.append(node('dt',l),node('dd',metricValue(k,state.metrics[k])));return div;}));
    $('equipment-results').querySelector('tbody').replaceChildren(...state.drones.map(d=>{const row=node('tr');for(const value of ['D'+d.id+' · '+d.loadout.name,n(d.terrain_m2),n(d.searched_m2),n(d.detections),n(d.assessments),n(d.energy_wh)])row.append(node('td',value));return row;}));
  }
}
function renderFleet() {
  if(!state)return;
  const fleet=$('fleet');
  if(fleet.childElementCount!==state.drones.length){
    fleet.replaceChildren(...state.drones.map(d=>{
      const button=node('button');button.append(icon('drone'),padded(d.id));
      button.addEventListener('click',()=>selectDrone(d.id));return button;
    }));
  }
  state.drones.forEach((d,i)=>{
    const el=fleet.children[i];el.classList.toggle('offline',!d.connected);
    el.setAttribute('aria-pressed',String(d.id===selected));
    el.title=el.ariaLabel='Drone '+d.id+' · '+d.loadout.name+' · '+d.loadout.model.frame.name+' · '+d.sensors.map(s=>d.loadout.model.sensors[s.type].name).join(', ')+' · '+d.task;
  });
  const d=state.drones.find(dr=>dr.id===selected);
  if(!d)return;
  print('team-count',padded(state.drones.length)+' TOESTELLEN');
  print('drone-name','Drone '+padded(d.id));print('link',d.connected?'Verbonden':'Geen verbinding');$('link').classList.toggle('offline',!d.connected);
  print('drone-task',d.task);print('d-height',n(d.y)+' m');print('d-speed',n(d.speed)+' m/s');
  print('d-sector',d.sector||'Geen');print('d-found',n(d.detections));
  print('d-battery',n(d.battery)+'%');$('battery-bar').style.width=d.battery+'%';
  $('battery-bar').style.background=d.battery<22?'#c88037':'';
  renderSensors($('drone-sensors'),d,data=>command('drones/'+d.id+'/sensor',data,'Sensorinstelling toegepast.'));
  renderObservations($('drone-observations'),d.observations,state.time);
  const table=$('fleet-equipment'),key=JSON.stringify([selected,...state.drones.map(d=>[d.loadout.version,d.sensors.map(s=>s.enabled)])]);
  if(table.dataset.key!==key){
    table.dataset.key=key;
    const role={wide:'Breed zoeken',zoom:'Detailinspectie',thermal:'Warmtebronnen zoeken',lidar:'Terrein meten'};
    table.querySelector('tbody').replaceChildren(...state.drones.map(d=>{
      const row=node('tr'),pick=node('button','D'+padded(d.id));pick.className='button ghost small';pick.ariaLabel='Selecteer Drone '+d.id;pick.setAttribute('aria-pressed',String(d.id===selected));pick.onclick=()=>selectDrone(d.id);const cell=node('td');cell.append(pick);row.append(cell);
      for(const text of [d.loadout.name,d.loadout.model.frame.name,d.sensors.map(s=>d.loadout.model.sensors[s.type].name+(s.enabled?'':' (uit)')).join(' · '),d.sensors.filter(s=>s.enabled).map(s=>role[s.type]).join(' · ')||'Sensoren uit'])row.append(node('td',text));
      return row;
    }));
  }
}
function drawMap() {
  if(!world||!state||page!=='missie')return;
  const canvas=$('map'),rw=canvas.clientWidth,rh=canvas.clientHeight;
  if(!rw||!rh)return;
  const ratio=Math.min(devicePixelRatio||1,2);
  const w=Math.floor(rw*ratio),h=Math.floor(rh*ratio);
  if(canvas.width!==w||canvas.height!==h){canvas.width=w;canvas.height=h;}
  const ctx=canvas.getContext('2d');ctx.setTransform(ratio,0,0,ratio,0,0);
  ctx.fillStyle='#223b34';ctx.fillRect(0,0,rw,rh);
  const scale=Math.min((rh-8)/world.size,(rw-12)/world.size);
  const px=x=>rw/2+x*scale,pz=z=>rh/2-z*scale;
  const rect=(o)=>ctx.fillRect(px(o.x-o.w/2),pz(o.z+o.d/2),o.w*scale,o.d*scale);
  ctx.fillStyle='#304d3e';ctx.fillRect(px(-world.size/2),pz(world.size/2),world.size*scale,world.size*scale);
  ctx.fillStyle='#4b5a4d';if(!options.explore)world.roads.forEach(rect);
  const cell=world.size/world.grid;
  if(!options.explore && world.relief)world.relief.forEach((h,i)=>{if(h>0){ctx.fillStyle='hsl(72 12% '+Math.min(76,32+h/2)+'%)';ctx.fillRect(px((i%world.grid/world.grid-.5)*world.size),pz(((Math.floor(i/world.grid)+1)/world.grid-.5)*world.size),cell*scale,cell*scale);}});
  const current=new Set(state.current);state.discovered.forEach(i=>{
    const relief=world.relief[i]||0;ctx.fillStyle=options.explore&&relief>1?'hsl(155 24% '+Math.min(78,(current.has(i)?58:40)+relief*.22)+'%)':current.has(i)?'#9edac1':'#67947e';
    const x=-world.size/2+(i%world.grid)*cell,z=-world.size/2+(Math.floor(i/world.grid)+1)*cell;
    ctx.fillRect(px(x),pz(z),cell*scale,cell*scale);
  });
  ctx.fillStyle='#70af8d';for(const i of state.coverage){const x=-world.size/2+(i%world.grid)*cell,z=-world.size/2+(Math.floor(i/world.grid)+1)*cell;ctx.fillRect(px(x),pz(z),cell*scale,cell*scale);}
  ctx.fillStyle='#808875';if(!options.explore){world.buildings.forEach(rect);ctx.fillStyle='#98524f';world.closed?.forEach(rect);}
  if(options.sectors){ctx.strokeStyle='#a5b5a36a';ctx.setLineDash([2,2]);for(const s of world.sectors)ctx.strokeRect(px(s.x-s.w/2),pz(s.z+s.d/2),s.w*scale,s.d*scale);ctx.setLineDash([]);}
  if(!options.explore){ctx.fillStyle='#e7b470';ctx.fillRect(px(world.wreck.x)-2,pz(world.wreck.z)-2,4,4);}
  ctx.strokeStyle='#a5b5a377';ctx.lineWidth=.7;
  ctx.strokeRect(px(-world.size/2),pz(world.size/2),world.size*scale,world.size*scale);
  ctx.fillStyle='#8fe9d5';
  const moving=state.config.person_dynamics==='dynamic';
  print('track-age',moving?'Laatst gemelde posities. Vervaagde markeringen zijn minstens 5 s oud.':'');
  for(const person of state.found){ctx.globalAlpha=moving&&state.time-(person.last_seen??person.time)>=5?.45:1;ctx.fillStyle=({levend:'#64bd76',gewond:'#ffa648',overleden:'#d86354'}[person.health]||'#bcc9d7');ctx.fillRect(px(person.x)-.8,pz(person.z)-.8,1.6,1.6);if(person.rank===3){ctx.strokeStyle=ctx.fillStyle;ctx.strokeRect(px(person.x)-2,pz(person.z)-2,4,4);}}
  ctx.globalAlpha=1;
  if($('truth').checked&&truthPeople.length){
    const p=truthPeople.find(p=>p.id===Number($('truth-person-id').value));
    if(p){
      print('truth-person-info','Profiel '+({deceased:'overleden',injured:'gewond',healthy:'lopend',shelter:'schuilplaatszoekend'}[p.profile]||'onbekend')+' · x '+n(p.x)+' m · z '+n(p.z)+' m. Geel spoor en huidig doel op de kaart.');
      ctx.strokeStyle='#ffe479';ctx.lineWidth=2;ctx.beginPath();
      (p.route||[]).forEach(([x,z],i)=>i?ctx.lineTo(px(x),pz(z)):ctx.moveTo(px(x),pz(z)));ctx.stroke();
      ctx.fillStyle='#ffe479';ctx.fillRect(px(p.x)-2,pz(p.z)-2,4,4);
      if(p.target){ctx.setLineDash([3,3]);ctx.beginPath();ctx.moveTo(px(p.x),pz(p.z));ctx.lineTo(px(p.target[0]),pz(p.target[1]));ctx.stroke();ctx.setLineDash([]);}
    }else print('truth-person-info','Kies een bestaand persoonsnummer.');
  }
  if(options.sensors){const d=state.drones.find(d=>d.id===selected),s=d?.sensors.find(s=>s.slot===d.active_sensor);if(s?.enabled){ctx.strokeStyle='#8ee7f0';ctx.lineWidth=.6;for(const i of s.visible_cells||[]){const x=-world.size/2+(i%world.grid)*cell,z=-world.size/2+(Math.floor(i/world.grid)+1)*cell;ctx.strokeRect(px(x),pz(z),cell*scale,cell*scale);}}}
  ctx.fillStyle='#e4f1e2';ctx.fillRect(px(world.base.x)-2,pz(world.base.z)-2,4,4);
  for (const d of state.drones){
    if(!d.connected)continue;
    ctx.beginPath();ctx.fillStyle=d.id===selected?'#ffd39a':'#e6a55d';ctx.arc(px(d.x),pz(d.z),d.id===selected?3:1.8,0,2*Math.PI);ctx.fill();
    if(d.id===selected){ctx.strokeStyle='#172f27';ctx.lineWidth=1;ctx.stroke();}
  }
  ctx.font='9px Consolas, monospace';ctx.fillStyle='#c1d1c3';ctx.fillText('N',8,16);
  ctx.beginPath();ctx.moveTo(11,20);ctx.lineTo(8,28);ctx.lineTo(14,28);ctx.fill();
  const length=50*scale;
  ctx.strokeStyle='#b2c2b0';ctx.beginPath();ctx.moveTo(8,rh-10);ctx.lineTo(8+length,rh-10);ctx.stroke();ctx.fillText('50 m',8,rh-14);
}
function renderEventList(el,events) {
  if(!events.length){const li=node('li','Nog geen gebeurtenissen.');li.className='empty';el.replaceChildren(li);return;}
  el.replaceChildren(...events.map(e=>{const li=node('li');li.append(node('time',time(e.time)),node('i'),node('span',e.text));return li;}));
}
async function refreshEvents() {
  if(eventsPending||!state)return;
  eventsPending=true;
  try {
    const rev=worldRevision;
    const data=await api('events?offset='+(eventRevision===rev?nextEvent:0));
    if(data.revision!==worldRevision || rev!==worldRevision) return;
    const reset=eventRevision!==rev;
    if(reset)fullEvents=[];
    fullEvents.push(...data.events);eventRevision=rev;nextEvent=data.next_offset;
    if(reset||data.events.length)renderEventList($('events-full'),[...fullEvents].reverse());
  }catch(err){showError(err);}finally{eventsPending=false;}
}
$('person-study').onclick=async()=>{
  try{
    const report=await api('person-study');
    const table=$('person-study-table');
    table.tBodies[0].replaceChildren(...Object.entries(report.statistics).map(([key,data])=>{
      const values=data.found,delta=values.dynamic_minus_static,row=node('tr');
      for(const value of [schema.strategies[key],n(values.static.mean),n(values.dynamic.mean),n(delta.mean),n(delta.median),n(delta.sd),n(delta.p10)+' – '+n(delta.p90)])row.append(node('td',value));
      return row;
    }));
    table.hidden=false;
  }catch(err){showError(err);}
};
function renderComparison(job) {
  comparison=job;
  const status={idle:'Gereed',running:'Bezig',done:'Afgerond',error:'Mislukt'};
  print('compare-status',status[job.status]||job.status);
  $('compare').disabled=job.status==='running'||!serverOnline;
  $('compare-export').hidden=job.status!=='done';
  $('compare-bar').style.width=(job.progress||0)+'%';
  const cfg=job.initial_config;
  print('comparison-context',cfg?'Seed '+cfg.seed+' · '+cfg.drones+' drones · '+cfg.victims+' personen'+(job.source_modified?' · De zichtbare missie was gewijzigd. De proef gebruikt de oorspronkelijke begincondities.':''):'');
  print('compare-msg',job.error || (job.status==='idle'?'Start de vergelijking om de meetresultaten te bekijken.':job.status==='running'?'Beide strategieën worden doorgerekend · '+job.progress+'%':'Beide missies zijn afgerond.'));
  const table=$('compare-table');table.hidden=!job.runs.length;
  if(job.runs.length){
    const header=node('tr');header.append(node('th','Meting'),...job.runs.map(r=>node('th',schema.strategies[r.strategy])));
    table.tHead.replaceChildren(header);
    const rows=measurements.map(([k,l])=>{const tr=node('tr');tr.append(node('th',l),...job.runs.map(r=>node('td',metricValue(k,r.metrics[k]))));return tr;});
    for (const [key,label] of [['time','Missietijd'],['reason','Eindreden']]){
      const tr=node('tr');tr.append(node('th',label),...job.runs.map(r=>node('td',key==='time'?time(r.time):r.reason)));rows.push(tr);
    }
    table.tBodies[0].replaceChildren(...rows);
  }
}
async function refreshComparison() {
  if(comparePending||!state)return;
  const generation=comparisonGeneration;
  comparePending=true;
  try {const job=await api('compare');if(generation===comparisonGeneration)renderComparison(job);}catch(err){showError(err);}finally{comparePending=false;}
}
$('compare').addEventListener('click',async()=>{
  const generation=++comparisonGeneration;
  $('compare').disabled=true;
  try {const job=await api('compare',{});if(generation===comparisonGeneration){error('');renderComparison(job);}}
  catch(err){showError(err);$('compare').disabled=false;}
});
$('compare-export').addEventListener('click',()=>{
  if(comparison?.status!=='done')return;
  const url=URL.createObjectURL(new Blob([JSON.stringify(comparison,null,2)],{type:'application/json'}));
  const link=node('a');link.href=url;link.download='veldmeer-proefpaar-'+comparison.initial_config.seed+'.json';link.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
});
$('map-mode').onchange=()=>{options.explore=$('map-mode').value==='explore';$('truth').disabled=options.explore;if(options.explore)$('truth').checked=false;syncTruth();scene?.setOptions(options);drawMap();};
$('scene').addEventListener('sceneproblem',e=>error(e.detail));
$('abort').onclick=()=>command('abort',{},'Terugkeer aangevraagd.');
$('replays').onclick=installReplay(api);
$('defaults').onclick=async()=>{
  if(state.time>0&&!confirm('De huidige missie resetten en alle standaardinstellingen van deze locatie en dit scenario herstellen?'))return;
  if(await command('defaults',{},'Missieparameters en beeldinstellingen hersteld.')){
    for(const input of all('[data-option]')){input.checked=['routes','labels'].includes(input.dataset.option);input.dispatchEvent(new Event('change'));}
    $('quality').value='medium';$('quality').dispatchEvent(new Event('change'));$('truth').checked=false;$('map-mode').value='full';$('map-mode').onchange();selectDrone(1);chooseCamera('overview');
  }
};
$('import-location').onclick=installImporter(async data=>{
  const next=await api('import',data);schema=await api('schema');makeOptions('location-select',schema.locations);
  await applyState(next,++activeRequest);location.hash='missie';toast('Locatie opgeslagen en geladen.');
});
const editor=document.createElement('dialog');editor.className='workshop';document.body.append(editor);
editor.innerHTML='<form method="dialog" class="dialog-head"><h2>Eigen zoekalgoritme</h2><button class="button ghost">Sluiten</button></form><p>Schrijf een lokale scorefunctie met gewichten. De laagste score krijgt de vrije sector. De invoer bestaat uit afstand tot het eerste waypoint (m) en eerder gedeelde celdekking. De optionele score gebruikt afstand, dekking, dx, dz en drone met +, - en *. Path geeft 1–12 [x,z]-waypoints als fracties van de sector (-0,48 tot 0,48). Reverse draait het pad om. De interpreter heeft geen bestands- of netwerkopdrachten.</p><label>Naam<input id="alg-name"></label><label>Beschrijving<input id="alg-desc"></label><label>Regels (JSON)<textarea id="alg-rule">{"distance":1,"seen":8,"reverse":false,"score":"afstand + 8 * dekking","path":[[-0.3,-0.3],[0.3,0],[0,0.3]]}</textarea></label><button class="button ghost" id="alg-test">Test algoritme</button> <button class="button primary" id="alg-save" disabled>Toevoegen</button><p id="alg-msg" role="status"></p>';
$('algorithm-add').onclick=()=>editor.showModal();editor.oninput=()=>{$('alg-save').disabled=true;};
for(const action of ['test','save'])$('alg-'+action).onclick=async()=>{try{
 const data={name:$('alg-name').value,description:$('alg-desc').value,rule:JSON.parse($('alg-rule').value)};
 const result=await api('algorithms/'+(action==='test'?'test':'add'),data);
 $('alg-msg').textContent='Proefopdracht: sector '+result.sector+' · '+result.waypoints.length+' waypoints · versie '+result.version;$('alg-save').disabled=false;
 if(action==='save'){schema=await api('schema');makeOptions('strategy',schema.strategies);$('strategy').value=result.id;editor.close();}
}catch(e){$('alg-msg').textContent=e.message;$('alg-save').disabled=true;}};
new ResizeObserver(drawMap).observe($('map'));
navigate();initScene();poll();
