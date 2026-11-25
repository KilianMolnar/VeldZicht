import {createScene} from './scene.js';
import {renderObservations} from './builder.js';
export function installReplay(api){
  const d=document.createElement('dialog');d.className='workshop replay';document.body.append(d);
  d.innerHTML=`<form method="dialog" class="dialog-head"><h2>Missiereplay</h2><button class="button ghost">Sluiten</button></form><label>Opgeslagen missies<select data-k="runs"></select></label><button data-k="refresh" class="button ghost">Opnamelijst bijwerken</button>
  <p data-k="notice" role="status"></p><div data-k="image" class="replay-image"></div><p data-k="credit"></p>
  <div class="field-grid"><label>Drone<select data-k="drone"></select></label><label>Camera<select data-k="cam"><option value="overview">Overzicht</option><option value="follow">Volgen</option><option value="fpv">Drone-POV</option></select></label><label>Kaart<select data-k="map"><option value="full">Volledig</option><option value="explore">Verkenningskaart</option></select></label><label>Afspeelsnelheid<select data-k="rate"><option>1</option><option>2</option><option>4</option><option>8</option></select></label></div>
  <label>Tijdlijn<input disabled data-k="time" type="range" min="0" value="0"></label><button disabled data-k="play" class="button primary">Afspelen</button><p data-k="info"></p><p data-k="equipment" class="micro"></p><p data-k="events"></p><details><summary>Waarnemingen op dit tijdstip</summary><ol data-k="observations" class="observation-list"></ol></details>`;
  const e=k=>d.querySelector('[data-k="'+k+'"]');let viewer,info,key,seq=0,run=0,playing=false,timer,state;
  function pause(){playing=false;clearTimeout(timer);e('play').textContent='Afspelen';}
  function select(i){e('drone').value=i;viewer.setSelection(+i);if(state){const u=state.drones.find(x=>x.id===+i);e('info').textContent=u?'Drone '+u.id+' · '+u.task+' · '+u.battery+'% batterij · '+u.detections+' eigen detecties':'';
    e('equipment').textContent=u?.loadout?u.loadout.name+' · '+u.loadout.model.frame.name+' · '+u.sensors.map(s=>u.loadout.model.sensors[s.type].name+': '+(s.enabled?'aan':'uit')+(s.slot===u.active_sensor?' (geselecteerd)':'')+' / '+s.yaw+'° richting, '+s.tilt+'° kanteling').join(' · '):'Oudere opname: geen droneconfiguratie vastgelegd.';
    renderObservations(e('observations'),u?.observations||[],state.time);
  }}
  async function seek(index){
    const s=++seq;clearTimeout(timer);
    try{
      const frame=await api('replays/'+key+'/'+index);if(seq!==s||!d.open)return;
      state=frame;viewer.setState({...frame,status:'paused'});select(e('drone').value);e('time').value=index;
      e('notice').textContent='REPLAY · '+frame.time+' s · '+frame.metrics.shared+' gedeelde vondsten · '+frame.metrics.coverage+'% dekking';
      e('events').textContent=frame.events.slice(-2).map(v=>v.time+' s — '+v.text).join(' / ');
      if(playing&&index<info.times.length-1)timer=setTimeout(()=>seek(index+1),Math.max(30,1000*(info.times[index+1]-info.times[index])/Number(e('rate').value)));
      else pause();
    }catch(err){if(seq===s){pause();e('notice').textContent=err.message;}}
  }
  async function load(){
    pause();const n=++run;++seq;key=e('runs').value;e('play').disabled=e('time').disabled=true;state=null;
    if(!key){e('notice').textContent='Voltooi een missie of laat de drones na afbreken terugkeren om een opname te bewaren.';return;}
    try{
      const [meta,world]=await Promise.all([api('replays/'+key),api('replays/'+key+'/world')]);if(run!==n||!d.open)return;
      info=meta;viewer.setWorld(world);e('credit').textContent=world.credit||'';
      e('drone').replaceChildren(...Array.from({length:meta.config.drones},(_,i)=>new Option('Drone '+(i+1),i+1)));
      e('time').max=meta.times.length-1;
      await seek(0);if(run===n)e('play').disabled=e('time').disabled=false;
    }catch(err){e('notice').textContent=err.message;}
  }
  e('image').addEventListener('sceneproblem',event=>{e('credit').textContent=(e('credit').textContent||'')+' · '+event.detail;});
  e('runs').onchange=load;e('drone').onchange=()=>select(e('drone').value);e('cam').onchange=()=>viewer.setCamera(e('cam').value);
  e('map').onchange=()=>viewer.setOptions({explore:e('map').value==='explore'});
  e('play').onclick=()=>{if(playing)return pause();playing=true;e('play').textContent='Pauzeren';const i=+e('time').value;seek(i>=info.times.length-1?0:i);};
  e('time').oninput=()=>{pause();seek(+e('time').value);};d.onclose=()=>{pause();++seq;++run;};
  async function listRuns(){pause();e('play').disabled=e('time').disabled=true;try{
    viewer??=createScene(e('image'),i=>select(i));
    const list=await api('replays');e('runs').replaceChildren(...Object.entries(list).sort((a,b)=>b[1].localeCompare(a[1])).map(([k,v])=>new Option(v,k)));if(e('runs').options.length)e('runs').selectedIndex=0;await load();
  }catch(err){e('notice').textContent=err.message;}}
  e('refresh').onclick=listRuns;
  return ()=>{d.showModal();listRuns();};
}

