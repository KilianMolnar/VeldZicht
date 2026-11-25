import * as T from './vendor/three.module.js';
import {makeDrone} from './geometry.js';

const $=id=>document.getElementById(id), clone=v=>structuredClone(v);
const esc=v=>String(v).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const slots={front:'Voorzijde',belly:'Onderzijde',rear:'Achterzijde'};
const functions={person:'Breed zoeken naar personen',detail:'Gerichte detailinspectie',heat:'Warmtebronnen bij weinig licht',terrain:'Terrein en obstakels meten'};
const limitations={wide:'Minder detail op afstand; licht, rook en obstakels beperken het beeld.',zoom:'Smal beeld; detail vereist een rustige, gerichte waarneming.',thermal:'Warmte bevestigt geen identiteit, letsel of overlijden.',lidar:'Terreindekking telt niet als visueel doorzocht op personen.'};
const fmt=(v,unit='')=>Number(v).toLocaleString('nl-NL',{maximumFractionDigits:2})+unit;

export function installBuilder({api,getState,getCount,command,toast,onError}){
  let catalog,current='scout',draft,valid=false,revision=null,assignments=[],assignedCount=0,previewId=0,previewScene,opened=false,libraryDirty=false;
  const page=$('page-dronebouwer');
  page.innerHTML=`<div class="intro"><div><div class="eyebrow"><span class="accent-line"></span>DRONETEAM SAMENSTELLEN</div><h1>Dronebouwer</h1><p class="subtitle">Kies de uitrusting die past bij je zoekmissie.</p></div><a class="button ghost" href="#instellingen">Toewijzen aan een missie</a></div>
    <div class="builder-library panel"><label>Configuratie<select id="build-library"></select></label><label>Naam<input id="build-name" maxlength="80"></label><div class="builder-actions"><button class="button primary" id="build-save">Opslaan</button><button class="button ghost" id="build-copy">Dupliceren</button><button class="button ghost" id="build-delete">Verwijderen</button></div><p id="build-feedback" role="status" class="micro"></p></div>
    <div class="builder-layout"><div class="builder-controls">
      <section class="panel"><div class="panel-head"><h2><span class="step-number">1</span>Frame kiezen</h2></div><div id="build-frames" class="frame-options"></div></section>
      <section class="panel"><div class="panel-head"><h2><span class="step-number">2</span>Sensoren monteren</h2></div><div class="builder-padding"><p class="micro">Kijkrichting is relatief aan de neus; kanteling 0° kijkt recht omlaag. Onderstaande waarden zijn modelaannames.</p><div id="build-mounts"></div></div></section>
    </div><div class="builder-preview-column"><section class="panel"><div class="panel-head"><h2>Jouw drone</h2><span class="micro">3D-voorbeeld</span></div><div id="build-preview" aria-label="Draaibaar model van het gekozen frame en de gemonteerde sensoren"></div><p class="preview-hint">Sleep om te draaien · scroll om te zoomen · pijltjestoetsen om te draaien</p></section>
      <section class="panel"><div class="panel-head"><h2><span class="step-number">3</span>Configuratie controleren</h2></div><div class="builder-padding"><p id="build-validation" role="status"></p><dl id="build-summary" class="summary"></dl><p id="build-conditions" class="micro"></p><p class="micro">Vliegtijd is een schatting tot een lege batterij bij constante omstandigheden. De missie houdt een terugkeerreserve aan.</p></div></section>
    </div></div>
    <section class="panel builder-comparison"><div class="panel-head"><h2>Configuraties vergelijken</h2></div><div class="builder-padding"><div class="comparison-pickers"><label>Configuratie A<select id="build-compare-a"></select></label><label>Configuratie B<select id="build-compare-b"></select></label></div><p id="build-compare-context" class="micro"></p><div class="table-scroll"><table id="build-comparison"><caption>Verwachte prestaties bij dezelfde omstandigheden</caption><thead><tr><th>Eigenschap</th><th>A</th><th>B</th></tr></thead><tbody></tbody></table></div><p class="micro">Scangebied: benadering boven vlak terrein, met rook op de opgegeven intensiteit. Werkelijke dekking wordt tijdens de missie bepaald door kijkrichting, terrein en zichtlijnen. Schattingen zijn geen detectiegarantie.</p></div></section>`;
  $('loadout-assignments').innerHTML=`<h3>Drone-uitrusting</h3><p class="micro">Per drone kiezen of aanvinken en samen toewijzen. Wordt toegepast bij ‘Nieuwe missie laden’. Dezelfde seed en omstandigheden blijven behouden zolang je ze niet wijzigt.</p><div class="bulk-loadout"><label>Configuratie<select id="fleet-loadout"></select></label><button type="button" class="button ghost" id="fleet-apply">Aan aangevinkte drones toewijzen</button></div><div id="fleet-assignments"></div><a class="text-link" href="#dronebouwer">Open de Dronebouwer</a>`;
  function entries(){return {...catalog?.presets,...catalog?.saved};}
  function options(select,selected){select.replaceChildren(...Object.entries(entries()).map(([id,c])=>{const o=document.createElement('option');o.value=id;o.textContent=c.name+(catalog.presets[id]?' · voorbeeld':'');return o;}));if(entries()[selected])select.value=selected;}
  async function load(){if(!catalog){catalog=await api('equipment');refreshLibrary();choose('scout');}return catalog;}
  function refreshLibrary(){for(const id of ['build-library','build-compare-a','build-compare-b','fleet-loadout']){const el=$(id);options(el,el.value|| (id==='build-compare-b'?'inspect':current));}libraryDirty=true;}
  function choose(id){current=id;draft=clone(entries()[id]);$('build-library').value=id;$('build-name').value=draft.name;$('build-delete').disabled=!catalog.saved[id];renderFrames();renderMounts();update();}
  function renderFrames(){
    $('build-frames').innerHTML=Object.entries(catalog.frames).map(([id,f])=>`<label class="frame-card"><input type="radio" name="build-frame" value="${id}" ${draft.frame===id?'checked':''}><span><strong>${esc(f.name)}</strong><small>${f.slots.length} montageplaats${f.slots.length>1?'en':''} · ${fmt(f.payload,' kg sensorlast')}</small><small>${f.capacity} Wh · ${f.speed} m/s · ${fmt(f.acceleration,' m/s² versnelling')}</small></span></label>`).join('');
    $('build-frames').querySelectorAll('input').forEach(el=>el.onchange=()=>{draft.frame=el.value;renderMounts();update();});
  }
  function renderMounts(){
    // Keep incompatible mounts visible so the user can resolve them explicitly.
    const places=[...new Set([...catalog.frames[draft.frame].slots,...draft.sensors.map(s=>s.slot)])];
    $('build-mounts').innerHTML=places.map(slot=>{const s=draft.sensors.find(s=>s.slot===slot);return `<div class="mount-row" data-slot="${slot}"><label>${slots[slot]}${!catalog.frames[draft.frame].slots.includes(slot)?' · niet op dit frame':''}<select data-mount="${slot}"><option value="">Geen sensor</option>${Object.entries(catalog.sensors).map(([id,c])=>`<option value="${id}" ${s?.type===id?'selected':''}>${esc(c.name)} · ${fmt(c.mass,' kg')}${!c.slots.includes(slot)?' (ongeschikt)':''}</option>`).join('')}</select></label><div class="mount-properties" ${s?'':'hidden'}><label><input type="checkbox" data-enabled="${slot}" ${s?.enabled!==false?'checked':''}> Actief bij start</label><label>Kijkrichting °<input type="number" data-yaw="${slot}" min="-180" max="180" value="${s?.yaw||0}"></label><label>Kanteling °<input type="number" data-tilt="${slot}" min="0" max="60" value="${s?.tilt||0}"></label></div><p class="micro">${s?sensorText(s.type):'Vrije montageplaats'}</p></div>`;}).join('');
    $('build-mounts').querySelectorAll('[data-mount]').forEach(el=>el.onchange=()=>{draft.sensors=draft.sensors.filter(s=>s.slot!==el.dataset.mount);if(el.value)draft.sensors.push({slot:el.dataset.mount,type:el.value,enabled:true,yaw:0,tilt:0});renderMounts();update();});
    for(const key of ['enabled','yaw','tilt'])$('build-mounts').querySelectorAll('[data-'+key+']').forEach(el=>el.onchange=()=>{const s=draft.sensors.find(s=>s.slot===el.dataset[key]);s[key]=key==='enabled'?el.checked:Number(el.value);update();});
  }
  function sensorText(id){const s=catalog.sensors[id];return esc(`${s.power} W · beeldhoek ${s.fov}° · bereik ${s.range} m · detail ${s.detail} m · kijktijd ${s.dwell} s. ${limitations[id]}`);}
  function conditions(){const c=getState()?.config||{};return Object.fromEntries(['altitude','light','visibility','smoke','wind','speed','battery','sensor'].filter(k=>k in c).map(k=>[k,c[k]]));}
  function conditionText(e){const c=e.conditions;return `Berekend bij ${c.altitude} m hoogte, ${c.light}% licht, ${c.visibility} m zicht, ${c.smoke}% rook, ${c.wind} m/s wind, ${c.speed} m/s gevraagde snelheid en verbruiksindex ${c.battery}.`;}
  async function update(){
    draft.name=$('build-name').value;const id=++previewId;valid=false;$('build-save').disabled=$('build-copy').disabled=true;
    if(opened){try{previewScene ||= createPreview($('build-preview'));previewScene.set(draft);}catch(e){$('build-preview').textContent='3D-voorbeeld niet beschikbaar: '+e.message;}}
    try{const result=await api('equipment/preview',{loadout:draft,conditions:conditions()});if(id!==previewId)return;valid=true;
      $('build-validation').textContent='Geldige configuratie · '+draft.sensors.length+' van '+catalog.frames[draft.frame].slots.length+' montageplaatsen bezet';$('build-validation').className='validation-ok';
      const e=result.estimate;const rows=[['Totaalgewicht',fmt(e.mass,' kg')],['Verbruik in vlucht',fmt(e.power,' W')],['Geschatte vliegtijd',fmt(e.minutes,' min')],['Begrensde kruissnelheid',fmt(e.speed,' m/s')],['Waarnemingen',draft.sensors.filter(s=>s.enabled!==false).map(s=>functions[catalog.sensors[s.type].function]).join(' · ')||'Alle sensoren uit']];
      $('build-summary').innerHTML=rows.map(([a,b])=>`<div><dt>${a}</dt><dd>${esc(b)}</dd></div>`).join('');$('build-conditions').textContent=conditionText(e);
    }catch(err){if(id!==previewId)return;$('build-validation').textContent=err.message;$('build-validation').className='validation-error';$('build-summary').replaceChildren();$('build-conditions').textContent='Pas de combinatie aan om een schatting te berekenen.';}
    if(id===previewId)$('build-save').disabled=$('build-copy').disabled=!valid;
  }
  async function persist(duplicate){if(!valid)return;try{const item=await api('equipment/save',{...draft,name:duplicate?draft.name.slice(0,70)+' (kopie)':draft.name,...(!duplicate&&catalog.saved[current]?{id:current}:{})});catalog=await api('equipment');current=item.id;refreshLibrary();choose(current);$('build-feedback').textContent=duplicate?'Kopie opgeslagen.':'Configuratie opgeslagen. Bestaande missies behouden hun oorspronkelijke uitrusting.';refreshAssignments(true);await compare();}catch(err){onError(err);}}
  $('build-save').onclick=()=>persist(false);$('build-copy').onclick=()=>persist(true);
  $('build-delete').onclick=async()=>{try{await api('equipment/delete',{id:current});assignments=assignments.map(a=>a===current?clone(draft):a);catalog=await api('equipment');current='scout';refreshLibrary();choose(current);refreshAssignments(true);$('build-feedback').textContent='Verwijderd uit de bibliotheek. Missies, voorbereide toewijzingen en replays behouden hun momentopname.';await compare();}catch(err){onError(err);}};
  $('build-library').onchange=e=>choose(e.target.value);$('build-name').oninput=()=>update();
  async function compare(){if(!catalog)return;try{const [a,b]=await Promise.all(['build-compare-a','build-compare-b'].map(id=>api('equipment/preview',{loadout:$(id).value,conditions:conditions()})));const rows=[['Naam',a.loadout.name,b.loadout.name],['Totaalgewicht',... [a,b].map(v=>fmt(v.estimate.mass,' kg'))],['Verbruik',...[a,b].map(v=>fmt(v.estimate.power,' W'))],['Geschatte vliegtijd',...[a,b].map(v=>fmt(v.estimate.minutes,' min'))],['Scanbreedte per sensor',...[a,b].map(v=>v.estimate.footprints.map(f=>f.sensor+': '+fmt(f.width,' m')).join(' · '))],['Scangebied per sensor',...[a,b].map(v=>v.estimate.footprints.map(f=>f.sensor+': '+fmt(f.area,' m²')).join(' · '))],['Mogelijke waarnemingen',...[a,b].map(v=>v.estimate.footprints.filter(f=>f.area>0).map(f=>functions[f.function]).join(' · '))]];$('build-comparison').querySelector('tbody').innerHTML=rows.map(row=>'<tr>'+row.map((v,i)=>`<${i?'td':'th'}>${esc(v)}</${i?'td':'th'}>`).join('')+'</tr>').join('');$('build-compare-context').textContent=conditionText(a.estimate);}catch(err){onError(err);}}
  $('build-compare-a').onchange=$('build-compare-b').onchange=compare;
  function refreshAssignments(force=false){
    const state=getState();if(!state||!catalog)return;
    if(revision!==state.revision){revision=state.revision;assignments=clone(state.config.fleet);force=true;}
    const count=getCount();if(!force&&!libraryDirty&&count===assignedCount)return;assignedCount=count;libraryDirty=false;
    while(assignments.length<count)assignments.push('scout');
    const container=$('fleet-assignments');container.replaceChildren();
    for(let i=0;i<count;i++){
      const row=document.createElement('div');row.className='assignment-row';const box=document.createElement('input');box.type='checkbox';box.checked=true;box.dataset.drone=i;box.ariaLabel='Drone '+(i+1)+' meenemen in toewijzing';const label=document.createElement('label');label.textContent='Drone '+(i+1);const sel=document.createElement('select');sel.ariaLabel='Configuratie voor Drone '+(i+1);options(sel,typeof assignments[i]==='string'?assignments[i]:'');
      if(typeof assignments[i]==='object'){const o=document.createElement('option');o.value='snapshot';o.textContent=assignments[i].name+' · momentopname';sel.append(o);sel.value='snapshot';}
      sel.onchange=()=>{if(sel.value!=='snapshot')assignments[i]=sel.value;};label.append(sel);row.append(box,label);container.append(row);
    }
  }
  $('fleet-apply').onclick=()=>{const id=$('fleet-loadout').value;const checked=[...$('fleet-assignments').querySelectorAll('input:checked')];for(const b of checked)assignments[Number(b.dataset.drone)]=id;refreshAssignments(true);toast(checked.length+' drones toegewezen. Laad de nieuwe missie om dit toe te passen.');};
  return {async open(){opened=true;await load();catalog=await api('equipment');refreshLibrary();await update();await compare();},async refresh(){await load();refreshAssignments();},fleet(){refreshAssignments();return clone(assignments.slice(0,getCount()));}};
}

function createPreview(container){
  const renderer=new T.WebGLRenderer({antialias:true});renderer.setPixelRatio(Math.min(devicePixelRatio,1.7));renderer.setClearColor(0xe9eef3);renderer.toneMapping=T.ACESFilmicToneMapping;container.append(renderer.domElement);renderer.domElement.tabIndex=0;renderer.domElement.ariaLabel='Dronevoorbeeld. Pijltjestoetsen draaien, plus en min zoomen.';
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(38,1,.1,60);scene.add(new T.HemisphereLight(0xffffff,0x51677a,2.4));const sun=new T.DirectionalLight(0xffffff,3);sun.position.set(3,5,4);scene.add(sun);
  const grid=new T.GridHelper(8,16,0xadbcc9,0xd1dce5);grid.position.y=-.65;scene.add(grid);
  let group,az=.7,el=.35,distance=3.8,drag=null;
  function draw(){if(!container.clientWidth||!container.clientHeight)return;camera.position.set(Math.sin(az)*Math.cos(el)*distance,Math.sin(el)*distance,Math.cos(az)*Math.cos(el)*distance);camera.lookAt(0,0,0);renderer.render(scene,camera);}
  const resize=new ResizeObserver(()=>{renderer.setSize(container.clientWidth,container.clientHeight);camera.aspect=container.clientWidth/Math.max(1,container.clientHeight);camera.updateProjectionMatrix();draw();});resize.observe(container);
  renderer.domElement.onpointerdown=e=>{drag=[e.clientX,e.clientY];e.target.setPointerCapture(e.pointerId);};renderer.domElement.onpointermove=e=>{if(!drag)return;az-=(e.clientX-drag[0])*.01;el=Math.max(-.5,Math.min(1.3,el+(e.clientY-drag[1])*.01));drag=[e.clientX,e.clientY];draw();};renderer.domElement.onpointerup=renderer.domElement.onpointercancel=()=>drag=null;
  renderer.domElement.addEventListener('wheel',e=>{e.preventDefault();distance=Math.max(2.4,Math.min(9,distance+e.deltaY*.004));draw();},{passive:false});renderer.domElement.onkeydown=e=>{if(!['ArrowLeft','ArrowRight','ArrowUp','ArrowDown','+','-'].includes(e.key))return;e.preventDefault();az+=e.key==='ArrowLeft'?.15:e.key==='ArrowRight'?-.15:0;el=Math.max(-.5,Math.min(1.3,el+(e.key==='ArrowUp'?.1:e.key==='ArrowDown'?-.1:0)));distance=Math.max(2.4,Math.min(9,distance+(e.key==='+'?-.3:e.key==='-'?.3:0)));draw();};
  return {set(loadout){if(group){scene.remove(group);group.traverse(o=>{o.geometry?.dispose();if(o.material)for(const m of [].concat(o.material))m.dispose();});}group=makeDrone(loadout).group;scene.add(group);draw();}};
}

export function renderSensors(container,d,onCommand){
  const key=JSON.stringify([d.id,d.sensors,d.active_sensor,d.connected,d.mode]);
  if(container.dataset.key===key)return;
  // Do not interrupt an orientation edit when fresh telemetry arrives.
  if(container.contains(document.activeElement))return;
  container.dataset.key=key;
  const unavailable=!d.connected||['landed','failed'].includes(d.mode);
  container.innerHTML=`<p class="micro"><strong>${esc(d.loadout.name)}</strong><br>${esc(d.loadout.model.frame.name)} · ${d.loadout.sensors.map(s=>esc(d.loadout.model.sensors[s.type].name)).join(' + ')}</p><p class="micro">Rol: ${[...new Set(d.loadout.sensors.map(s=>functions[d.loadout.model.sensors[s.type].function]))].join(' · ')}</p><p class="micro">Resterend bij huidig verbruik: ${d.remaining_minutes===null?'n.v.t.':fmt(d.remaining_minutes,' min')} · ${fmt(d.power_w,' W')}</p><label>Waarnemingsgebied van<select class="sensor-select" ${unavailable?'disabled':''}>${d.sensors.map(s=>`<option value="${s.slot}" ${s.slot===d.active_sensor?'selected':''}>${esc(d.loadout.model.sensors[s.type].name)} · ${slots[s.slot]}</option>`).join('')}</select></label><p class="micro">Beeldlaag ‘Detectiegebieden’ toont een schatting op vlak terrein; kaartcellen tonen de werkelijke scan.</p>${d.sensors.map(s=>`<div class="live-sensor"><label><input type="checkbox" data-slot="${s.slot}" ${s.enabled?'checked':''} ${unavailable?'disabled':''}> ${esc(d.loadout.model.sensors[s.type].name)}</label><small>${s.last?esc(fmt(s.last.time,' s')+' · '+s.last.text):'Nog geen bruikbare waarneming'}</small></div>`).join('')}<div class="sensor-pointing"><label>Kijkrichting °<input type="number" min="-180" max="180" class="sensor-yaw" value="${d.sensors.find(s=>s.slot===d.active_sensor).yaw}" ${unavailable?'disabled':''}></label><label>Kanteling °<input type="number" min="0" max="60" class="sensor-tilt" value="${d.sensors.find(s=>s.slot===d.active_sensor).tilt}" ${unavailable?'disabled':''}></label></div>`;
  container.querySelector('.sensor-select').onchange=e=>onCommand({slot:e.target.value,select:true});
  container.querySelectorAll('input[type=checkbox]').forEach(el=>el.onchange=()=>onCommand({slot:el.dataset.slot,enabled:el.checked}));
  for(const key of ['yaw','tilt'])container.querySelector('.sensor-'+key).onchange=e=>onCommand({slot:d.active_sensor,[key]:Number(e.target.value)});
}

export function renderObservations(container,observations=[],now=0){
  const key=JSON.stringify(observations)+Math.floor(now);if(container.dataset.key===key)return;container.dataset.key=key;
  container.innerHTML=observations.length?observations.map(p=>`<li class="observation ${esc(p.status)}"><strong>${p.stage==='candidate'?'?':'~'} ${esc(p.label)} · ${p.id}</strong><span>${esc(p.sensor)} · D${p.drone} · ${fmt(p.time,' s')}</span><p>${esc(p.reason)}${p.last_seen==null?'':' Laatste positie: '+fmt(now-p.last_seen,' s')+' geleden ('+esc(p.position_sensor)+').'}</p></li>`).join(''):'<li class="micro">Nog geen bruikbare persoonswaarneming.</li>';
}
