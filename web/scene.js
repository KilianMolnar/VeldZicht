import * as T from './vendor/three.module.js';
import {people} from './people.js';
import {GLTFLoader} from './vendor/loaders/GLTFLoader.js';
import {buildWorld,makeDrone,smokeTexture,flameTexture} from './geometry.js';

const vec=(x=0,y=0,z=0)=>new T.Vector3(x,y,z);
const clamp=T.MathUtils.clamp;
function disposeTree(object){
  if(!object)return;
  const materials=new Set(),geometries=new Set(),textures=new Set();
  object.traverse(o=>{
    if(o.geometry)geometries.add(o.geometry);
    if(o.material)for(const m of [].concat(o.material))materials.add(m);
    if(o.isInstancedMesh)o.dispose();
  });
  materials.forEach(m=>{ if(m.map)textures.add(m.map);m.dispose(); });
  geometries.forEach(g=>g.dispose());textures.forEach(t=>t.dispose());object.removeFromParent();
}
function polyline(positions,color,opacity=1,dashed=false){
  const g=new T.BufferGeometry().setFromPoints(positions);
  const prop={color,transparent:opacity<1,opacity,depthWrite:false};
  const m=dashed?new T.LineDashedMaterial({...prop,dashSize:2.4,gapSize:1.9}):new T.LineBasicMaterial(prop);
  const line=new T.Line(g,m);
  if(dashed)line.computeLineDistances();return line;
}
function groundAt(world,x,z){
  if(!world?.terrain?.length)return 0;
  const index=v=>clamp(Math.floor((v/world.size+.5)*60),0,59);
  return world.terrain[index(z)*60+index(x)];
}
// Hoogste vaste hoogte (maaiveld of bebouwing) in een cel van de hoogtekaart; buiten het gebied 0.
function solidAt(world,x,z){
  const h=world?.size/2;
  if(!h||Math.abs(x)>=h||Math.abs(z)>=h)return 0;
  const index=v=>clamp(Math.floor((v/world.size+.5)*60),0,59),i=index(z)*60+index(x);
  return Math.max(world.terrain?.[i]||0,world.surface?.[i]||0);
}
// Hoogte waarop een camera bij (to) vrij zicht heeft op (from): boven elk obstakel ertussen.
function clearSight(world,from,to){
  let need=to.y;
  const steps=Math.max(2,Math.ceil(Math.hypot(to.x-from.x,to.z-from.z)));
  for(let i=1;i<=steps;i++){
    const t=i/steps,x=from.x+(to.x-from.x)*t,z=from.z+(to.z-from.z)*t;
    const top=solidAt(world,x,z)+1.5;
    // Lijn van drone naar camera moet op dit punt boven het obstakel liggen.
    if(from.y+(need-from.y)*t<top)need=from.y+(top-from.y)/t;
  }
  return need;
}
function boundaries(world){
  const edges=[],h=world.size/2,group=new T.Group();
  for(const s of world.sectors){
    const x=s.x-s.w/2,z=s.z-s.d/2;
    edges.push(x,.25,z,x+s.w,.25,z,x,.25,z,x,.25,z+s.d);
  }
  const g=new T.BufferGeometry().setAttribute('position',new T.Float32BufferAttribute(edges,3));
  const grid=new T.LineSegments(g,new T.LineDashedMaterial({color:0x4c9f9a,dashSize:2.1,gapSize:1.3,transparent:true,opacity:.85}));
  grid.computeLineDistances();group.add(grid);
  const perimeter=polyline([vec(-h,.32,-h),vec(h,.32,-h),vec(h,.32,h),vec(-h,.32,h),vec(-h,.32,-h)],0xffcf72,.93,true);
  return {group,perimeter};
}
function puffField(scene){
  const smoke=smokeTexture(),fire=flameTexture(),puffs=[],flames=[];
  for(let i=0;i<26;i++){
    const m=new T.SpriteMaterial({map:smoke,color:0x6e716d,transparent:true,depthWrite:false});
    const puff=new T.Sprite(m);puff.renderOrder=3;scene.add(puff);puffs.push(puff);
  }
  for(let i=0;i<5;i++){
    const m=new T.SpriteMaterial({map:fire,transparent:true,depthWrite:false,opacity:.91});
    const sprite=new T.Sprite(m);sprite.renderOrder=2;scene.add(sprite);flames.push(sprite);
  }
  return function draw(world,conf,t,quality,hidden){
    if(hidden){for(const s of [...puffs,...flames])s.visible=false;return;}
    const w=world.wreck,dir=(conf.wind_dir??60)*Math.PI/180;
    const sin=Math.sin(w.heading),cos=Math.cos(w.heading),amount=(conf.smoke??32)/100;
    const locations=[[-3.2,-5.1],[8.1,1.3]];
    function origin(index){
      const [x,z]=locations[index%2];
      return {x:w.x+x*cos+z*sin,z:w.z-x*sin+z*cos};
    }
    for(let i=0;i<puffs.length;i++){
      const s=puffs[i],p=(i/26+t*(.055+.012*(i%2)))%1, at=origin(i);
      s.visible=amount>.005 && (quality!=='low'||i%2===0);
      if(!s.visible)continue;
      const drift=p*p*(2+conf.wind*1.9);
      s.position.set(at.x+Math.sin(dir)*drift+Math.sin(4*p+i)*p,(w.y||0)+1.25+p*(6+14*amount),at.z+Math.cos(dir)*drift+Math.cos(7*p+i)*p);
      const sz=(2.8+amount*4+p*(7+amount*6))*(i%2?.75:1);
      s.scale.set(sz,sz*1.1,1);s.material.rotation=i*2.91+p*(i%2?.39:-.37);
      const fade=Math.min(1,p*10)*(1-p)**.72;
      s.material.opacity=fade*(.52+.41*amount)*Math.min(1,amount*2.5);
      s.material.color.setHSL(.1,.035,.13+.25*p);
    }
    for(let i=0;i<flames.length;i++){
      const at=origin(i),s=flames[i];s.visible=true;const phase=t*6+i*2.3,sz=(i%2?.88:1.14)*(1+.22*Math.sin(phase));
      s.position.set(at.x+Math.sin(i*7)*.56,(w.y||0)+1.13+.22*Math.sin(phase*.8),at.z+Math.cos(i*7)*.56);
      s.scale.set(sz*1.3,sz*2.8,1);s.material.rotation=.11*Math.sin(phase);
    }
  };
}
function pointMarkers() {
  // A short rescue-coloured stake and a cap read clearly at both ground and flight scale.
  const capGeometry=new T.SphereGeometry(.33,8,5),shaftGeometry=new T.CylinderGeometry(.11,.18,1.08,7);
  const markerGroup=new T.Group(),maxCount=700;
  function instances(geometry){
    const mesh=new T.InstancedMesh(geometry,new T.MeshStandardMaterial({roughness:.77}),maxCount);
    mesh.instanceMatrix.setUsage(T.DynamicDrawUsage);mesh.count=0;mesh.frustumCulled=false;markerGroup.add(mesh);return mesh;
  }
  const caps=instances(capGeometry),shafts=instances(shaftGeometry),o=new T.Object3D(),clr=new T.Color();
  return {group:markerGroup,update(known=[],truth=null){
    const shared=new Set(known.map(s=>s.id));
    const values=truth||known;
    caps.count=shafts.count=Math.min(maxCount,values.length);
    for(let i=0;i<caps.count;i++){
      const v=values[i]; if(!v)continue;
      clr.setHex(shared.has(v.id)?0x2ce2b2:0xf3a13e);
      o.position.set(v.x,1.34,v.z);o.updateMatrix();caps.setMatrixAt(i,o.matrix);caps.setColorAt(i,clr);
      o.position.y=.61;o.updateMatrix();shafts.setMatrixAt(i,o.matrix);shafts.setColorAt(i,clr);
    }
    for(const mesh of [caps,shafts]){mesh.instanceMatrix.needsUpdate=true;if(mesh.instanceColor)mesh.instanceColor.needsUpdate=true;}
  }};
}
export function createScene(container,onSelect=()=>{},onFPS=()=>{}){
  const renderer=new T.WebGLRenderer({antialias:true,alpha:false,powerPreference:'high-performance'});
  const canvas=renderer.domElement;
  canvas.tabIndex=0;canvas.setAttribute('aria-label','Driedimensionaal rampgebied. Selecteer een drone of gebruik de keuzelijst. In de vrije camera kun je slepen om te draaien en scrollen om te zoomen.');
  canvas.style.cssText='position:absolute;inset:0;display:block;width:100%;height:100%;touch-action:none;outline-offset:-3px;';
  container.append(canvas);
  const hud=document.createElement('canvas');hud.setAttribute('aria-hidden','true');hud.style.cssText='position:absolute;inset:0;width:100%;height:100%;pointer-events:none;';
  container.append(hud);const ctx=hud.getContext('2d');
  const scene=new T.Scene(),camera=new T.PerspectiveCamera(45,1,.10,1450);
  scene.background=new T.Color(0xcad3d2);scene.fog=new T.FogExp2(0xcad3d2,.0039);
  renderer.shadowMap.enabled=true;renderer.shadowMap.type=T.PCFSoftShadowMap;
  renderer.shadowMap.autoUpdate=false;renderer.toneMapping=T.ACESFilmicToneMapping;renderer.toneMappingExposure=1.06;
  const hemi=new T.HemisphereLight(0xd7e5ef,0x8f8771,1.56);scene.add(hemi);
  const sun=new T.DirectionalLight(0xffeccf,2.62);sun.position.set(-90,119,-66);sun.castShadow=true;
  Object.assign(sun.shadow.camera,{left:-165,right:165,top:161,bottom:-161,near:1,far:380});
  sun.shadow.normalBias=.10;sun.shadow.bias=-.00028;sun.shadow.mapSize.set(2048,2048);scene.add(sun);
  // A hemispheric gradient at the distant horizon, with soft directional haze.
  const sky=new T.Mesh(new T.SphereGeometry(900,32,16),new T.ShaderMaterial({side:T.BackSide,depthWrite:false,
    uniforms:{horizon:{value:new T.Color(0xced3cd)},zenith:{value:new T.Color(0x91adbf)}},
    vertexShader:'varying vec3 ray; void main(){ray=position;gl_Position=projectionMatrix*modelViewMatrix*vec4(position,1.0);}',
    fragmentShader:'varying vec3 ray;uniform vec3 horizon;uniform vec3 zenith;void main(){vec3 n=normalize(ray); float t=pow(clamp(n.y,0.0,1.0),0.46); gl_FragColor=vec4(mix(horizon,zenith,t),1.0);\n#include <colorspace_fragment>\n}'}));
  scene.add(sky);
  const smoke=puffField(scene),markers=people();scene.add(markers.group);
  const fleet=new Map(),objects=new T.Group();scene.add(objects);
  const options={routes:true,sectors:false,sensors:false,labels:true,quality:'medium'};
  let survey=null;
  let mode='overview',selected=1,world=null,state=null,truth=null,terrain,grid,perimeter;
  let W=1,H=1,screenDPR=1,frameAt=0,fpsAt=0,count=0,frame=0,picks=[],lastTime=0,lastStamp=0,knownKey='';
  const tgt=vec(-9,1.1,2),camPos=vec(),camTarget=vec().copy(tgt),followEye=vec(),viewCenter=vec();
  const free={x:-6,y:1.2,z:2,az:-.62,el:.51,distance:99};
  let camImmediate=true,lockedHeading=0;
  const point=vec(),projected=vec(),offset=vec();
  function updateSize(){
    const rect=container.getBoundingClientRect();
    if(rect.width<2||rect.height<2)return;
    W=Math.round(rect.width);H=Math.round(rect.height);
    screenDPR=Math.min(window.devicePixelRatio||1,2);
    hud.width=Math.round(W*screenDPR);hud.height=Math.round(H*screenDPR);
    renderer.setPixelRatio(Math.min(window.devicePixelRatio||1,options.quality==='high'?1.75:options.quality==='low'?.70:1.15));
    renderer.setSize(W,H,false);camera.aspect=W/H;camera.updateProjectionMatrix();
  }
  new ResizeObserver(updateSize).observe(container);updateSize();
  function setWorld(value){
    world=value;
    disposeTree(terrain);disposeTree(grid);disposeTree(perimeter);
    terrain=buildWorld(world);scene.add(terrain);
    if(world.asset){
      const target=terrain;
      new GLTFLoader().load('/models/'+world.asset+'.glb',g=>{if(target!==terrain){disposeTree(g.scene);return;}target.add(g.scene);renderer.shadowMap.needsUpdate=true;},undefined,()=>{container.dispatchEvent(new CustomEvent('sceneproblem',{detail:'Het opgeslagen 3D-model kon niet worden geopend.'}));});
    }
    disposeTree(survey);survey=new T.InstancedMesh(new T.BoxGeometry(1,1,1),new T.MeshStandardMaterial(),world.grid**2);
    survey.frustumCulled=false;survey.count=0;scene.add(survey);
    ({group:grid,perimeter}=boundaries(world));scene.add(grid,perimeter);grid.visible=options.sectors;
    state=null;refreshSurvey();truth=null;knownKey='';markers.update();camImmediate=true;
    for(const f of fleet.values())disposeTree(f.root);
    fleet.clear();renderer.shadowMap.needsUpdate=true;
  }
  function addDrone(d){
    const root=new T.Group(),{group,rotors}=makeDrone(d.loadout);
    // Static shadows are cached. A live contact shadow follows each aircraft.
    group.traverse(m=>{m.castShadow=false;});root.add(group);
    const shadow=new T.Mesh(new T.CircleGeometry(.78,20),new T.MeshBasicMaterial({color:0x33372c,transparent:true,opacity:.22,depthWrite:false}));
    shadow.rotation.x=-Math.PI/2;root.add(shadow);
    const sensor=polyline(Array.from({length:65},(_,i)=>vec(Math.sin(i*Math.PI/32),0,Math.cos(i*Math.PI/32))),0x4baea7,.91);
    root.add(sensor);
    const route=polyline([vec(),vec()],0x58c5bf,.83);root.add(route);
    objects.add(root);
    const f={root,group,rotors,shadow,sensor,route,from:vec(d.x,d.y,d.z),to:vec(d.x,d.y,d.z),start:performance.now(),duration:0,heading:d.heading||0,data:d};
    group.position.copy(f.to);group.rotation.y=f.heading;fleet.set(d.id,f);return f;
  }
  function setState(next){
    const prev=state,now=performance.now();
    const reset=prev&&(next.time<prev.time || next.config.seed!==prev.config.seed);
    state=next;
    refreshSurvey();
    if(reset){truth=null;knownKey='';camImmediate=true;}
    lastTime=next.time;lastStamp=now;
    const list=new Set();
    for(const d of next.drones){
      list.add(d.id);const f=fleet.get(d.id)||addDrone(d);
      f.data=d;
      const changed=f.to.distanceToSquared(point.set(d.x,d.y,d.z))>1e-8;
      if(changed||next.status!=='running'||reset){
        f.from.copy(f.group.position);f.to.set(d.x,d.y,d.z);
        f.start=now;f.duration=next.status==='running'&&!reset&&prev?clamp((next.time-prev.time)/next.config.rate*1000,45,400):0;
      }
      const trail=d.trail||[];
      const pts=trail.map(p=>vec(p[0],p[1]+.065,p[2]));
      pts.push(vec(d.x,d.y+.065,d.z));
      f.route.visible=options.routes&&pts.length>1;
      if(pts.length>1){f.route.geometry.dispose();f.route.geometry=new T.BufferGeometry().setFromPoints(pts);}
    }
    for(const [id,f] of fleet)if(!list.has(id)){disposeTree(f.root);fleet.delete(id);}
    const c=next.config,light=c.light/100;
    hemi.intensity=.24+1.50*light;sun.intensity=.16+2.88*light;
    scene.fog.density=1.33/Math.max(28,c.visibility);
    scene.fog.color.setHex(0xcbd1cc).multiplyScalar(.27+.83*light);
    sky.material.uniforms.horizon.value.copy(scene.fog.color);
    sky.material.uniforms.zenith.value.setHex(0x91adbf).multiplyScalar(.22+.87*light);
    const observationKey=JSON.stringify((next.found||[]).map(p=>[p.id,p.status,p.stage,p.time,p.last_seen]));
    if(knownKey!==observationKey){markers.update(next.found,truth);knownKey=observationKey;}
  }
  function refreshSurvey(){
    if(!world||!survey)return;
    const explore=!!options.explore;
    terrain.visible=!explore;survey.visible=explore;
    if(!explore)return;
    const cell=world.size/world.grid,current=new Set(state?.current||[]),o=new T.Object3D(),clr=new T.Color();
    survey.count=0;
    for(const i of state?.discovered||[]){
      const h=Math.max(.18,world.relief[i]);
      o.scale.set(cell*.99,h,cell*.99);o.position.set(((i%world.grid+.5)/world.grid-.5)*world.size,h/2,((Math.floor(i/world.grid)+.5)/world.grid-.5)*world.size);o.updateMatrix();
      survey.setMatrixAt(survey.count,o.matrix);survey.setColorAt(survey.count++,clr.setHex(current.has(i)?0x8ecabb:0x739382));
    }
    survey.instanceMatrix.needsUpdate=true;if(survey.instanceColor)survey.instanceColor.needsUpdate=true;
  }
  function setOptions(settings){
    const old=options.quality;
    Object.assign(options,settings);refreshSurvey();renderer.shadowMap.needsUpdate=true;
    if(grid)grid.visible=options.sectors;
    if(options.quality!==old){
      renderer.shadowMap.enabled=options.quality!=='low';
      sun.shadow.mapSize.setScalar(options.quality==='high'?4096:2048);
      if(sun.shadow.map){sun.shadow.map.dispose();sun.shadow.map=null;}
      renderer.shadowMap.needsUpdate=true;updateSize();
    }
  }
  function setCamera(value){
    if(value===mode)return;mode=value;camImmediate=value==='fpv';
    canvas.style.cursor=mode==='free'?'grab':'pointer';
    if(value==='free'){
      // Preserve orientation when transitioning from the overview.
      const delta=offset.copy(camera.position).sub(camTarget);
      free.x=camTarget.x;free.z=camTarget.z;free.y=Math.max(0,camTarget.y);
      free.distance=clamp(delta.length(),8,320);free.az=Math.atan2(delta.x,delta.z);free.el=clamp(Math.asin(delta.y/free.distance),.07,1.49);
    }
  }
  function cameraFrame(dt){
    const f=fleet.get(selected),aspect=camera.aspect;
    if((mode==='follow'||mode==='fpv')&&f){
      const pos=f.group.position;
      const hd=f.group.rotation.y;
      if(camImmediate)lockedHeading=hd;
      else lockedHeading+=Math.atan2(Math.sin(hd-lockedHeading),Math.cos(hd-lockedHeading))*(1-Math.exp(-4*dt));
      const s=Math.sin(lockedHeading),c=Math.cos(lockedHeading);
      if(mode==='fpv'){
        camPos.set(pos.x+s*.55,pos.y+.16,pos.z+c*.55);
        viewCenter.set(pos.x+s*28,pos.y-(pos.y>5?11:1.0),pos.z+c*28);
      }else{
        camPos.set(pos.x-s*5.4+c*2.4,Math.max(1.3,pos.y+2.5),pos.z-c*5.4-s*2.4);
        // Niet in een gevel: stijg boven alles tussen drone en camera uit (echte bebouwing).
        if(world.asset||world.surface?.some(h=>h>0))camPos.y=Math.min(pos.y+60,clearSight(world,pos,camPos));
        viewCenter.set(pos.x+s*1.4,pos.y+.04,pos.z+c*1.4);
      }
    }else if(mode==='free'){
      const {x,y,z,az,el,distance}=free;
      viewCenter.set(x,y,z);camPos.set(x+Math.sin(az)*Math.cos(el)*distance,y+Math.sin(el)*distance,z+Math.cos(az)*Math.cos(el)*distance);
      camPos.y=Math.max(camPos.y,solidAt(world,camPos.x,camPos.z)+2);
    }else{
      const b=world.base,w=options.explore?b:world.wreck;
      const x=b.x*.38+w.x*.62,z=b.z*.30+w.z*.70;
      viewCenter.set(x,1.45+(options.explore?(world.pads[0]?.y||0):groundAt(world,x,z)),z);
      const zoom=clamp(1.53/aspect,.92,1.38)*Math.max(.88,Math.hypot(w.x-b.x,w.z-b.z)/53);
      camPos.copy(viewCenter).add(offset.set(-42,34,57).multiplyScalar(zoom));
    }
    const k=camImmediate||mode==='fpv'||mode==='free'?1:1-Math.exp(-dt*(mode==='follow'?6:5));
    camera.position.lerp(camPos,k);camTarget.lerp(viewCenter,k);camera.lookAt(camTarget);camera.updateMatrixWorld();
    camImmediate=false;
  }
  function project(p){
    projected.copy(p).project(camera);
    if(projected.z<0||projected.z>1||Math.abs(projected.x)>1.06||Math.abs(projected.y)>1.07)return null;
    return {x:(projected.x*.5+.5)*W,y:(.5-projected.y*.5)*H};
  }
  function annotation(p,text,color,dx,dy){
    const v=project(p);if(!v)return;
    const x=v.x+dx,y=v.y+dy;
    if(x<6||x>W-120||y<26||y>H-19)return;
    ctx.font='600 9px Consolas, monospace';const len=ctx.measureText(text).width+15;
    ctx.strokeStyle=color;ctx.lineWidth=1;ctx.beginPath();ctx.arc(v.x,v.y,3,0,Math.PI*2);ctx.moveTo(v.x+3,v.y);ctx.lineTo(x,y);ctx.lineTo(x+8,y);ctx.stroke();
    ctx.fillStyle='rgba(21,33,33,.82)';ctx.fillRect(x+4,y-8,len,16);ctx.fillStyle=color;ctx.textBaseline='middle';ctx.fillText(text,x+11,y+.5);
  }
  function drawHUD(){
    ctx.setTransform(screenDPR,0,0,screenDPR,0,0);ctx.clearRect(0,0,W,H);picks=[];
    if(!state||!world)return;
    if(!options.explore&&options.labels&&(mode==='overview'||mode==='free')){
      annotation(point.set(world.wreck.x,(world.wreck.y||0)+2.4,world.wreck.z),({helikopter:'HELIKOPTERWRAK',oorlog:'HULPPOST',front:'VERSPERRING',aanslag:'INCIDENTZONE'}[world.scenario]||'VLIEGTUIGWRAK'),'#fae0a8',22,-27);
      if((state.time>7||state.drones.length<4)&&mode==='overview')annotation(point.set(world.base.x,(world.pads[0]?.y||0)+.4,world.base.z),'BASISPOST','#cbebe0',-13,27);
    }
    const placed=[];const sorted=[...fleet.values()].sort((a,b)=>(b.data.id===selected)-(a.data.id===selected)||a.data.id-b.data.id);
    for(const f of sorted){
      const id=f.data.id;
      if(mode==='fpv'&&id===selected)continue;
      const p=project(point.copy(f.group.position).add(offset.set(0,.40,0)));if(!p)continue;
      const active=id===selected;const text='D'+String(id).padStart(2,'0');const color=active?'#a1f1d6':f.data.connected?'#e1f4ec':'#ffc983';
      picks.push({id,x:p.x-9,y:p.y-9,w:18,h:18});
      if(!options.labels)continue;
      ctx.fillStyle=color;ctx.strokeStyle='#384a43';ctx.lineWidth=1;
      ctx.beginPath();ctx.arc(p.x,p.y,active?2.8:1.9,0,Math.PI*2);ctx.fill();ctx.stroke();
      // Fan out coincident launch-pad labels while keeping a visible anchor.
      const w=31,h=15,candidates=[[-15,-23],[-15,7],[-15,-41],[-15,25],[13,-30],[-44,-30],[13,13],[-44,13],[-15,-57]];
      let rect;
      for(const [dx,dy] of candidates){
        const x=p.x+dx,y=p.y+dy;
        if(x<1||x+w>W-1||y<1||y+h>H-1||placed.some(a=>x<a.x+w+2&&x+w+2>a.x&&y<a.y+h+2&&y+h+2>a.y))continue;
        rect={id,x,y,w,h};break;
      }
      if(!rect)continue;placed.push(rect);picks.push(rect);
      const {x,y}=rect;
      ctx.strokeStyle=active?'rgba(145,239,201,.88)':'rgba(224,239,222,.73)';
      ctx.beginPath();ctx.moveTo(p.x,p.y);ctx.lineTo(x+w/2,y+(y<p.y?h:0));ctx.stroke();
      ctx.fillStyle=active?'rgba(20,68,58,.94)':'rgba(29,43,42,.86)';ctx.fillRect(x,y,w,h);
      ctx.strokeStyle=active?'#8ce2bf':'rgba(191,216,198,.45)';ctx.strokeRect(x+.5,y+.5,w-1,h-1);
      ctx.fillStyle=color;ctx.font='600 10px Consolas, monospace';ctx.textBaseline='middle';ctx.fillText(text,x+6,y+h/2+.5);
    }
    if(mode==='fpv'){
      ctx.strokeStyle='rgba(232,246,237,.8)';ctx.lineWidth=1;
      ctx.beginPath();ctx.moveTo(W/2-9,H/2);ctx.lineTo(W/2-3,H/2);ctx.moveTo(W/2+3,H/2);ctx.lineTo(W/2+9,H/2);
      ctx.moveTo(W/2,H/2-9);ctx.lineTo(W/2,H/2-3);ctx.moveTo(W/2,H/2+3);ctx.lineTo(W/2,H/2+9);ctx.stroke();
    }
  }
  function render(now){
    requestAnimationFrame(render);
    if(!container.getClientRects().length||!world){frameAt=0;fpsAt=0;count=0;return;}
    const dt=frameAt?Math.min(.13,(now-frameAt)/1000):1/60;frameAt=now;frame++;
    const t=state?.status==='running'?lastTime+Math.min(.3,(now-lastStamp)/1000)*state.config.rate:lastTime;
    for(const [id,f] of fleet){
      const d=f.data,progress=f.duration?clamp((now-f.start)/f.duration,0,1):1;
      f.group.position.lerpVectors(f.from,f.to,progress);
      const delta=Math.atan2(Math.sin((d.heading||0)-f.heading),Math.cos((d.heading||0)-f.heading));
      f.heading+=delta*(state?.status==='running'?1-Math.exp(-dt*8):1);
      f.group.rotation.y=f.heading;f.group.visible=!(mode==='fpv'&&id===selected);
      f.rotors.forEach((r,i)=>{r.rotation.y=(i%2?1:-1)*t*44+i;});
      const pos=f.group.position;
      const ground=groundAt(world,pos.x,pos.z),height=Math.max(0,pos.y-ground);
      f.shadow.visible=!options.explore;f.shadow.position.set(pos.x+height*.12,ground+.27,pos.z+height*.08);f.shadow.material.opacity=.19/(1+height*.13);
      f.route.visible=options.routes&&!!d.trail?.length;
      f.sensor.visible=options.sensors&&height>.65;
      if(f.sensor.visible){const r=d.sensor_radius,area=d.sensor_footprints?.find(s=>s.slot===d.active_sensor);f.sensor.position.set(area?.x??pos.x,options.explore?.36:ground+.36,area?.z??pos.z);f.sensor.scale.set(r,1,r);}
    }
    if(state)smoke(world,state.config,t,options.quality,options.explore);
    cameraFrame(dt);renderer.render(scene,camera);drawHUD();
    if(!fpsAt)fpsAt=now;else {count++;if(now-fpsAt>=1500){onFPS(Math.round(count*1000/(now-fpsAt)));fpsAt=now;count=0;}}
  }
  let drag=null;
  canvas.addEventListener('pointerdown',e=>{
    canvas.focus({preventScroll:true});canvas.setPointerCapture(e.pointerId);
    drag={x:e.clientX,y:e.clientY,sx:e.clientX,sy:e.clientY,pan:e.button===2||e.shiftKey};
  });
  canvas.addEventListener('pointermove',e=>{
    if(!drag)return;
    const dx=e.clientX-drag.x,dy=e.clientY-drag.y;drag.x=e.clientX;drag.y=e.clientY;
    if(mode!=='free')return;
    if(drag.pan){
      const s=free.distance/H*1.5;
      free.x=clamp(free.x-s*(dx*Math.cos(free.az)+dy*Math.sin(free.az)),-140,140);
      free.z=clamp(free.z-s*(-dx*Math.sin(free.az)+dy*Math.cos(free.az)),-140,140);
    }else{free.az-=dx*.007;free.el=clamp(free.el+dy*.006,.065,1.49);}
  });
  canvas.addEventListener('pointerup',e=>{
    if(drag&&Math.hypot(e.clientX-drag.sx,e.clientY-drag.sy)<5){
      const r=canvas.getBoundingClientRect(),x=e.clientX-r.left,y=e.clientY-r.top;
      const hit=picks.filter(p=>x>=p.x&&x<=p.x+p.w&&y>=p.y&&y<=p.y+p.h).sort((a,b)=>Math.hypot(a.x+a.w/2-x,a.y+a.h/2-y)-Math.hypot(b.x+b.w/2-x,b.y+b.h/2-y))[0];
      if(hit)onSelect(hit.id);
    }
    drag=null;
  });
  canvas.addEventListener('pointercancel',()=>{drag=null;});
  canvas.addEventListener('contextmenu',e=>e.preventDefault());
  canvas.addEventListener('wheel',e=>{if(mode!=='free')return;e.preventDefault();free.distance=clamp(free.distance*Math.exp(clamp(e.deltaY,-160,160)*.0015),3,325);},{passive:false});
  canvas.addEventListener('keydown',e=>{
    if(mode!=='free')return;
    if(e.key==='ArrowLeft')free.az+=.07;else if(e.key==='ArrowRight')free.az-=.07;
    else if(e.key==='ArrowUp')free.el=clamp(free.el+.055,.065,1.49);else if(e.key==='ArrowDown')free.el=clamp(free.el-.055,.065,1.49);
    else if(e.key==='+'||e.key==='=')free.distance=clamp(free.distance*.90,3,325);else if(e.key==='-')free.distance=clamp(free.distance*1.1,3,325);
    else return;e.preventDefault();
  });
  requestAnimationFrame(render);
  return {setWorld,setState,setOptions,setCamera,setSelection(id){selected=Number(id);if(mode==='fpv')camImmediate=true;},
    setTruth(items){truth=items;markers.update(state?.found||[],truth);}};
}
