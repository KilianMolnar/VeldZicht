import * as T from './vendor/three.module.js';

// All geometry, materials and texture pixels are generated locally. Metres, Y up.
export function randomSource(seed) {
  let n = seed >>> 0;
  return () => { n = (Math.imul(1664525, n) + 1013904223) >>> 0; return n / 4294967296; };
}
function canvasTexture(w, h, draw) {
  const canvas = document.createElement('canvas');
  canvas.width = w; canvas.height = h;
  draw(canvas.getContext('2d'), w, h);
  const texture = new T.CanvasTexture(canvas);
  texture.colorSpace = T.SRGBColorSpace;
  texture.wrapS = texture.wrapT = T.RepeatWrapping;
  texture.anisotropy = 4;
  return texture;
}
function faceGeometry(triangles, colors) {
  const g = new T.BufferGeometry();
  g.setAttribute('position', new T.Float32BufferAttribute(triangles.flat(2), 3));
  if (colors) g.setAttribute('color', new T.Float32BufferAttribute(colors, 3));
  g.computeVertexNormals();
  return g;
}
const mat = (props = {}) => new T.MeshStandardMaterial({ roughness: .88, ...props });
const v = (x,y,z) => new T.Vector3(x,y,z);
const up = v(0,1,0);
const white = 0xffffff;

function roofParts() {
  const a=[-.5,0,-.5], b=[.5,0,-.5], c=[0,1,-.5], d=[-.5,0,.5], e=[.5,0,.5], f=[0,1,.5];
  const roof=faceGeometry([[a,d,c],[c,d,f],[c,f,b],[b,f,e]]);
  roof.setAttribute('uv',new T.Float32BufferAttribute([0,0,0,1,1,0,1,0,0,1,1,1,0,0,0,1,1,0,1,0,0,1,1,1],2));
  return [roof, faceGeometry([[a,c,b],[d,e,f]])];
}
function makeMaterials() {
  const rnd=randomSource(1431);
  const roofTexture=canvasTexture(256,256,(c,w,h)=>{
    c.fillStyle='#e0d9d3'; c.fillRect(0,0,w,h);
    for(let x=0; x<w; x+=16) for(let y=-12; y<h; y+=12){
      const off=(x/16%2)*5;
      c.fillStyle='rgba(49,39,34,'+(.045+rnd()*.14)+')'; c.fillRect(x,y+off,15,10);
      c.fillStyle='rgba(25,25,24,.22)'; c.fillRect(x,y+off,2,11);
      c.fillStyle='rgba(255,255,255,.26)'; c.fillRect(x+2,y+off,2,11);
    }
  });
  const grassTexture=canvasTexture(512,512,(c,w,h)=>{
    c.fillStyle='#818d69';c.fillRect(0,0,w,h);
    for(let i=0;i<1250;i++){
      const x=rnd()*w,y=rnd()*h,r=2+rnd()*50;
      const g=c.createRadialGradient(x,y,0,x,y,r);
      g.addColorStop(0,i%3?'rgba(82,103,64,.16)':'rgba(187,173,126,.24)');
      g.addColorStop(1,'rgba(128,138,96,0)'); c.fillStyle=g;c.fillRect(x-r,y-r,r*2,r*2);
    }
    for(let i=0;i<19000;i++) {
      c.fillStyle=i%3?'rgba(54,66,38,.11)':'rgba(227,219,173,.24)';
      c.fillRect(rnd()*w,rnd()*h,.5+rnd()*2,1+rnd()*2);
    }
  });
  grassTexture.repeat.set(33,33);
  const roadTexture=canvasTexture(128,128,(c,w,h)=>{
    c.fillStyle='#7c7d77';c.fillRect(0,0,w,h);
    for(let i=0;i<9500;i++){
      c.fillStyle=i%2?'rgba(11,14,16,.11)':'rgba(221,207,189,.14)';
      c.fillRect(rnd()*w,rnd()*h,1,1);
    }
  });
  return {
    body:mat(),leaf:mat({vertexColors:true}),stone:mat(),metal:mat({metalness:.35,roughness:.49}),
    roof:mat({map:roofTexture,side:T.DoubleSide}),gable:mat({side:T.DoubleSide}),
    glass:mat({metalness:.46,roughness:.28}),grass:mat({map:grassTexture}),
    road:mat({map:roadTexture}), signal: new T.MeshBasicMaterial(), 
  };
}

// Batched instances share buffers and material programs, including thousands of facade details.
class Parts {
  constructor(parent) {
    this.parent=parent; this.items=new Map(); this.m=makeMaterials(); this.r=randomSource(519);
    const [roof,gable]=roofParts();
    this.g={box:new T.BoxGeometry(1,1,1),cylinder:new T.CylinderGeometry(.5,.5,1,12),
      sphere:new T.SphereGeometry(.5,14,8),leaf:new T.IcosahedronGeometry(.5,2),
      roof,gable,pole:new T.CylinderGeometry(.5,.5,1,7),grass:new T.PlaneGeometry(1,1)};
    // Irregular lobes plus lighter leaf tips make broadleaf crowns read in silhouette and shadow.
    const geo=this.g.leaf, pos=geo.getAttribute('position'), colors=[],normals=[];
    for(let i=0;i<pos.count;i++){
      const x=pos.getX(i),y=pos.getY(i),z=pos.getZ(i);
      const wave = Math.sin(x*19+y*13+z*17)*Math.cos(x*27-z*14);
      const s=1+wave*.21; pos.setXYZ(i,x*s,y*s,z*s);
      const normal=v(x+wave*.09,y+wave*.04,z).normalize();normals.push(normal.x,normal.y,normal.z);
      const tone=.49+.40*(y+.5)+wave*.15; colors.push(tone,tone*.99,tone*.90);
    }
    geo.setAttribute('color',new T.Float32BufferAttribute(colors,3));geo.setAttribute('normal',new T.Float32BufferAttribute(normals,3));
    this.tmp=new T.Object3D();this.col=new T.Color();
  }
  add(type,x,y,z,w,h,d,color,material='body',rx=0,ry=0,rz=0) {
    const o=this.tmp; o.position.set(x,y,z);o.rotation.set(rx,ry,rz,'YXZ');o.scale.set(w,h,d);o.updateMatrix();
    this.put(type,material,o.matrix,color);
  }
  put(type,material,matrix,color) {
    const key=type+'|'+material;
    if(!this.items.has(key))this.items.set(key,{type,material,matrices:[],colors:[]});
    const bucket=this.items.get(key);bucket.matrices.push(matrix.clone());bucket.colors.push(color);
  }
  rod(a,b,width,color,material='metal'){
    const delta=b.clone().sub(a), o=this.tmp;
    o.position.copy(a).addScaledVector(delta,.5);o.quaternion.setFromUnitVectors(up,delta.clone().normalize());
    o.scale.set(width,delta.length(),width);o.updateMatrix();this.put('pole',material,o.matrix,color);
  }
  finish(){
    for(const {type,material,matrices,colors} of this.items.values()){
      const mesh=new T.InstancedMesh(this.g[type],this.m[material],matrices.length);
      matrices.forEach((matrix,i)=>{mesh.setMatrixAt(i,matrix);mesh.setColorAt(i,this.col.setHex(colors[i]));});
      mesh.castShadow=type!=='grass';mesh.receiveShadow=true; mesh.computeBoundingSphere();this.parent.add(mesh);
    }
    this.items.clear();
  }
}
function house(p,b,i) {
  const {x,z,w,d,h}=b, style=b.style??i%6;
  const walls=[0xaba398,0xb8a18a,0xb79a85,0xc9c3ad,0xb7b4a6,0xb18a78];
  const roofs=[0x77554a,0x586266,0x8b5b48,0x626260,0x845a4c,0x5d6769];
  const wall=walls[style%6], flat=b.kind==='flat', eave=flat?h-.32:h*.73;
  p.add('box',x,.13,z,w+1,.26,d+1,0xa8aaa0);
  const driveSide=i%2?1:-1;
  p.add('box',x+driveSide*(w*.5+.8),.039,z+1,2.4,.077,d+5,0xb2ad97);
  p.add('box',x+(w-2.6)*.5,.062,z+d*.5+1.6,1.35,.12,3.6,0xb7b5a4);
  // Suburban gardens, fences and a hedge break up the regular roof rows.
  for(let j=0;j<5;j++) {
    const hx=x-w*.53+j*w*.255,hz=z-d/2-2;
    p.add('leaf',hx,.95,hz,w*.30,1.8,1.45,0x6b7753,'leaf',0,j*.91);
    p.add('pole',x-driveSide*(w/2+1.6),.64,z+(j/4-.5)*d,.12,1.28,.12,0x756b55);
  }
  for(const yy of [.42,.86])p.add('box',x-driveSide*(w/2+1.6),yy,z,.09,.12,d+.23,0x9a927b);
  p.add('box',x,eave/2,z,w,eave,d,wall);
  if(flat){
    p.add('box',x,h-.19,z,w+.38,.38,d+.38,0x707777);
    p.add('box',x+w*.22,h+.25,z-d*.25,w*.21,.5,d*.15,0x909791);
  } else {
    p.add('gable',x,eave,z,w,h-eave,d,wall,'gable');
    p.add('roof',x,eave-.06,z,w+.7,h-eave+.06,d+.72,roofs[style%6],'roof');
    p.add('box',x,h+.03,z,.18,.15,d+.8,0x60534a);
    p.add('box',x+w*.18,h-.38,z-d*.24,.78,1.95,.8,0x886e5c);
    p.add('box',x+w*.18,h+.62,z-d*.24,.99,.15,1.01,0x5f6059);
    p.add('box',x+w*.50,eave-.08,z,.32,.24,d+.54,0xcbc6b6);
    p.add('box',x-w*.50,eave-.08,z,.32,.24,d+.54,0xcbc6b6);
  }
  const floors=Math.max(1,Math.round(eave/3.2)), count=Math.max(2,Math.floor(w/3.3));
  for(let side of [-1,1]) for(let floor=0;floor<floors;floor++){
    const yy=.62+(floor+.5)*(eave-.72)/floors;
    for(let j=0;j<count;j++){
      const wx=x+(j+.5-count/2)*w/count, wz=z+side*(d/2+.025);
      if(floor===0 && j===count-1 && side===1){
        p.add('box',wx,1.05,wz,1.08,2.1,.12,0x62665d);
        p.add('box',wx,1.55,wz+side*.08,.52,.58,.045,0x435454,'glass');
        p.add('box',wx,.14,wz+.49,1.65,.24,1.12,0xb9b4a8);continue;
      }
      const width=Math.min(1.65,w/count*.55), ht=Math.min(1.42,eave/floors*.44);
      p.add('box',wx,yy,wz,width+.18,ht+.18,.13,0xd2cfc1);
      p.add('box',wx,yy,wz+side*.09,width,ht,.065,(j+floor+i)%4?0x425357:0x777b70,'glass');
      p.add('box',wx,yy,wz+side*.13,.068,ht,.04,0xb7b8ad);
      p.add('box',wx,yy-ht/2,wz+side*.11,width+.32,.12,.25,0xbcbeb0);
    }
    for(let j=0;j<Math.max(2,Math.floor(d/4));j++){
      const wz=z+(j+.5)*d/Math.max(2,Math.floor(d/4))-d/2;
      p.add('box',x+side*(w/2+.03),yy,wz,.1,1.46,1.32,0xc3c0af);
      p.add('box',x+side*(w/2+.10),yy,wz,.06,1.2,1.09,0x4d5b5c,'glass');
    }
  }
}
const leafColors=[0x819262,0x678359,0x819368,0x8a895f,0x748452,0x94a36c,0x958d5c];
function tree(p,x,z,scale,rnd){
  const c=leafColors[Math.floor(rnd()*leafColors.length)],h=scale, ang=rnd()*Math.PI*2;
  p.add('pole',x,h*.30,z,h*.047,h*.6,h*.047,0x655e4e);
  for(let i=0;i<9;i++){
    const a=ang+i*2.399,r=(.15+rnd()*.13)*h, xx=x+Math.cos(a)*r,zz=z+Math.sin(a)*r;
    const yy=h*(.48+i*.044);
    p.rod(v(x,h*.27,z),v(xx,yy,zz),h*.024,0x635e4e,'body');
    p.add('leaf',xx,yy,zz,h*(.30+rnd()*.18),h*(.34+rnd()*.15),h*(.30+rnd()*.17),c,'leaf',.13,a,.18);
  }
  p.add('leaf',x,h*.86,z,h*.47,h*.38,h*.46,c,'leaf',0,ang);
}
function road(p,r) {
  const {x,z,w,d}=r;const alongZ=d>w;
  p.add('box',x,.065,z,w+(alongZ?2.4:0),.13,d+(!alongZ?2.4:0),0xb6b5a6);
  p.add('box',x,.145,z,w,.037,d,0x8b8d8c,'road');
  const len=alongZ?d:w;
  for(let t=-len/2+4;t<len/2;t+=7.1)
    p.add('box',x+(alongZ?0:t),.178,z+(alongZ?t:0),alongZ?.12:2.6,.024,alongZ?2.6:.12,0xc6c5b0);
}
function car(p,x,z,angle,color,van=false) {
  function box(dx,y,dz,w,h,d,c,mt='body') { p.add('box',x+dx*Math.cos(angle)+dz*Math.sin(angle),y,z-dx*Math.sin(angle)+dz*Math.cos(angle),w,h,d,c,mt,0,angle); }
  box(0,.61,0,van?2.0:1.77,.67,van?4.65:3.99,color);
  box(0,van?1.37:1.03,-.34,van?1.92:1.52,van?1.07:.54,van?3.43:2.02,color);
  const frontZ=van?1.50:.84;
  p.add('box',x+frontZ*Math.sin(angle),van?1.40:1.10,z+frontZ*Math.cos(angle),van?1.78:1.40,van?.90:.53,.12,0x506268,'glass',-.43,angle);
  box(0,.61,van?2.34:2.02,.79,.22,.07,0x494b44);
  box(0,.45,van?2.36:2.03,.53,.11,.05,0xc5ae70);
  box(0,.38,van?-2.34:-2.01,van?1.86:1.69,.14,.10,0x555d57);
  for(const side of [-1,1]){
    box(side*(van?.968:.77),van?1.39:1.10,.51,.05,van?.58:.37,van?1.23:1.36,0x4c5a5b,'glass');
    for(const j of [-1,1]){
      const xx=side*(van?.96:.855),zz=j*(van?1.44:1.20),cx=x+xx*Math.cos(angle)+zz*Math.sin(angle),cz=z-xx*Math.sin(angle)+zz*Math.cos(angle);
      p.add('cylinder',cx,.35,cz,.65,.26,.65,0x303433,'body',0,angle,Math.PI/2);
      p.add('cylinder',cx+side*.14*Math.cos(angle),.35,cz-side*.14*Math.sin(angle),.33,.024,.33,0x90938d,'metal',0,angle,Math.PI/2);
    }
    if(van) box(side*1.015,.87,0,.042,.18,4.38,0xbd7148);
    if(van){
      box(side*.984,1.40,-1.15,.05,.54,1.04,0x45575c,'glass');
      box(side*.994,1.15,-.03,.06,.065,.27,0x74776d);
      box(side*1.10,1.27,.94,.19,.21,.34,0x47514f);
      box(side*.83,.77,-2.34,.18,.30,.07,0xa44c36);
    }
    box(side*.60,.65,van?2.34:2.02,.32,.15,.055,0xe1dbc0);
  }
  if(van){
    box(0,1.96,.44,1.20,.15,.30,0x526365);
    for(const side of [-1,1])box(side*.49,2.055,.44,.24,.12,.26,0x589eb3);
  }
}
function station(p,world){
  const {x,z}=world.base;
  const pads=world.pads?.length?world.pads:[{x,z}];
  const minX=Math.min(...pads.map(a=>a.x)),maxX=Math.max(...pads.map(a=>a.x));
  const minZ=Math.min(...pads.map(a=>a.z)),maxZ=Math.max(...pads.map(a=>a.z));
  p.add('box',(minX+maxX)/2,.09,(minZ+maxZ)/2,maxX-minX+4,.18,maxZ-minZ+4,0x878b7d);
  for(const a of pads){
    p.add('cylinder',a.x,.202,a.z,2.4,.05,2.4,0x444d4d);
    for(const side of [-1,1])p.add('box',a.x+side*.36,.244,a.z,.13,.022,1.10,0xd9d8bd);
    p.add('box',a.x,.247,a.z,.75,.022,.13,0xd9d8bd);
  }
  car(p,minX-3.5,minZ+2,.14,0xe0ded0,true);
  car(p,minX-6.8,minZ+1,-.10,0xb9bea9,true);
  const mastX=minX-4,mastZ=maxZ+1;
  p.add('pole',mastX,3.5,mastZ,.15,7,.15,0x848c85,'metal');
  for(let i=-1;i<=1;i++)p.add('pole',mastX+i*.38,6.78,mastZ,.046,.97,.046,0x535e60,'metal');
  p.add('box',mastX,6.38,mastZ,1.30,.09,.10,0xb0b3a5,'metal');
  for(let i=0;i<5;i++)p.add('box',maxX+2+(i%2)*.87,.33,maxZ-1+Math.floor(i/2)*.85,.83,.65,.7,0x777a5f);
}
function crashScar() {
  const rnd=randomSource(421);
  const texture=canvasTexture(512,512,(c,w,h)=>{
    c.translate(w/2,h/2);
    for(let i=0;i<4200;i++){
      const t=(rnd()-.5)*2;
      const xx=(rnd()+rnd()+rnd()-1.5)*55*(1-Math.abs(t)*.66)+Math.sin(t*3)*7;
      const yy=t*210+(rnd()-.5)*20,rad=2+rnd()*13;
      const g=c.createRadialGradient(xx,yy,0,xx,yy,rad);
      g.addColorStop(0,i%3?'rgba(57,48,39,.32)':'rgba(127,99,71,.34)');
      g.addColorStop(1,'rgba(70,50,35,0)');c.fillStyle=g;c.fillRect(xx-rad,yy-rad,rad*2,rad*2);
    }
    for (let i=0;i<600;i++){c.fillStyle='rgba(94,77,51,.29)';c.fillRect((rnd()+rnd()-1)*80,(rnd()-.5)*460,1+rnd()*3,4+rnd()*15);}
  });
  const mesh=new T.Mesh(new T.PlaneGeometry(87,88),new T.MeshStandardMaterial({map:texture,transparent:true,depthWrite:false,roughness:1,polygonOffset:true,polygonOffsetFactor:-1}));
  mesh.rotation.x=-Math.PI/2;mesh.receiveShadow=true;mesh.position.set(0,.042,-5);return mesh;
}
function solid(parent,geometry,color,x=0,y=0,z=0,material={}) {
  const mesh=new T.Mesh(geometry,mat({color,...material}));mesh.position.set(x,y,z);mesh.castShadow=true;mesh.receiveShadow=true;parent.add(mesh);return mesh;
}
// Lathed, open airframe sections with scorched exposed ribs and dark fracture interiors.
function fuselage(group,profile,paint,rupture=false) {
  const g=new T.LatheGeometry(profile.map(([z,r])=>new T.Vector2(r,z)),42);
  g.rotateX(Math.PI/2);
  if(rupture){
    // Remove torn skin at the port aft opening: the ribs and cabin floor are visible through it.
    const idx=g.index.array,pos=g.attributes.position,out=[];
    for(let i=0;i<idx.length;i+=3){
      const ids=[idx[i],idx[i+1],idx[i+2]],x=ids.reduce((s,j)=>s+pos.getX(j),0)/3;
      const y=ids.reduce((s,j)=>s+pos.getY(j),0)/3,z=ids.reduce((s,j)=>s+pos.getZ(j),0)/3;
      if(x<-.31&&z<-1.9&&y>-.70&&y<1.48&&z<-.95+y*.48)continue;
      out.push(...ids);
    }
    g.setIndex(out);
  }
  return solid(group,g,paint,0,0,0,{side:T.DoubleSide,metalness:.25,roughness:.59});
}
function ring(group,z,r,color){
  return solid(group,new T.TorusGeometry(r,.065,7,36),color,0,0,z,{metalness:.57});
}
function wing(parent,outline,thick,color) {
  const shape=new T.Shape(outline.map(([x,z])=>new T.Vector2(x,-z)));
  const g=new T.ExtrudeGeometry(shape,{depth:thick,bevelEnabled:true,bevelSegments:1,steps:1,bevelSize:.10,bevelThickness:.07});
  g.rotateX(-Math.PI/2);return solid(parent,g,color,0,0,0,{metalness:.38,roughness:.63});
}
function engine(parent,x,y,z,rot=0){
  const eng=new T.Group();eng.position.set(x,y,z);eng.rotation.y=rot;parent.add(eng);
  fuselage(eng,[[-1.4,.54],[-.94,.72],[.70,.90],[1.05,.86],[1.08,.71],[.7,.65]],0xa5aca9);
  const fan = solid(eng,new T.CylinderGeometry(.685,.685,.11,30),0x293232,0,0,.70);fan.rotation.x=Math.PI/2;
  for(let i=0;i<12;i++){
    const a=i*Math.PI/6;
    const blade=solid(eng,new T.BoxGeometry(.10,.55,.09),0x707a77,-Math.sin(a)*.32,Math.cos(a)*.32,.78);blade.rotation.z=a-.32;
  }
  solid(eng,new T.SphereGeometry(.20,12,7),0x8f9991,0,0,.78);
}
function tornPanel(parent,width,height,length,seed,paint){
  const rnd=randomSource(seed),vertices=[],pieces=9;
  const near=[],far=[];
  for(let i=0;i<=pieces;i++){
    const a=i/pieces*Math.PI,xx=Math.cos(a)*width*.5,yy=Math.sin(a)*height;
    near.push([xx,yy+(rnd()-.5)*height*.19,-length*(.40+rnd()*.13)]);
    far.push([xx+(rnd()-.5)*.30,yy*(.73+rnd()*.20),length*(.29+rnd()*.24)]);
  }
  for(let i=0;i<pieces;i++)vertices.push([near[i],far[i],far[i+1]],[near[i],far[i+1],near[i+1]]);
  solid(parent,faceGeometry(vertices),paint,0,.03,0,{side:T.DoubleSide,metalness:.58,roughness:.54});
  for(let j=0;j<2;j++){
    const zs=length*(j===0?-.26:.21);
    const points=near.map(([x,y])=>v(x*.95,y*.94+.04,zs));
    const tube=new T.TubeGeometry(new T.CatmullRomCurve3(points),12,.065,5,false);
    solid(parent,tube,0x766f56);
  }
}
function aircraft(frame){
  frame.add(crashScar());
  const forward=new T.Group();forward.position.set(.50,1.85,2.3);forward.rotation.set(.065,.09,-.12);frame.add(forward);
  fuselage(forward,[[-6.7,1.77],[-5.1,1.82],[-3.6,1.85],[-2.0,1.86],[0,1.86],[4.7,1.86],[7.4,1.79],[9.2,1.64],[10.5,1.42],[11.55,1.05],[12.5,.62],[12.96,.18],[12.98,0]],0xd3d6ce,true);
  for(const z of [-6.5,-5.27,-3.77])ring(forward,z,1.72,0x6f7062);
  solid(forward,new T.BoxGeometry(3.2,.11,4.76),0x6c6b58,0,-.61,-4.42);
  for(const z of [-5.5,-4.3,-3.1]){
    const seats=solid(forward,new T.BoxGeometry(1.48,1.05,.21),0x5a6054,.56,-.06,z);seats.rotation.x=-.16;
  }
  ring(forward,-6.70,1.76,0x92978e);
  const hole=solid(forward,new T.CircleGeometry(1.69,36),0x373932,0,0,-5.95,{side:T.DoubleSide});
  hole.rotation.y=Math.PI;
  const windows=new T.InstancedMesh(new T.SphereGeometry(.5,10,7),mat({color:0x354448,metalness:.48}),28);
  const tmp=new T.Object3D();let wi=0;
  for(const s of [-1,1])for(let i=0;i<14;i++){
    if(s===-1&&i<5)continue;
    tmp.position.set(s*1.79,.46,-5.95+i*.92);tmp.scale.set(.17,.46,.32);tmp.updateMatrix();windows.setMatrixAt(wi++,tmp.matrix);
  }
  windows.count=wi;forward.add(windows);
  for(const side of [-1,1]){
    const stripe=solid(forward,new T.BoxGeometry(.062,.19,side<0?7.9:12.8),0xb46047,side*1.852,-.12,side<0?2.54:.05);
    stripe.rotation.z=side*.03;
    const windscreen=solid(forward,new T.SphereGeometry(1,20,12),0x344349,side*.79,.74,9.93,{metalness:.40,roughness:.28});
    windscreen.scale.set(.67,.34,1.10);windscreen.rotation.set(.30,side*.44,side*-.34);
  }
  const back=new T.Group();back.position.set(-2.40,1.60,-7.8);back.rotation.set(.13,-.68,.57);frame.add(back);
  fuselage(back,[[-9.6,.12],[-9,.50],[-6,.92],[-3.7,1.39],[-1.8,1.70],[0,1.78]],0xb9bfb8);
  ring(back,0,1.77,0x9e9e91);
  solid(back,new T.CircleGeometry(1.72,36),0x393a31,0,0,-.6,{side:T.DoubleSide});
  for(let i=0;i<4;i++)ring(back,-.15-i*.35,1.68,0x777c70);
  for(let i=0;i<15;i++){
    const a=i*Math.PI*2/15,r=1.77;
    const p0=[Math.cos(a)*r,Math.sin(a)*r,0],p1=[Math.cos(a+.27)*r,Math.sin(a+.27)*r,0];
    const torn=[Math.cos(a+.12)*(r+.18),Math.sin(a+.09)*(r+.19),.23+Math.abs(Math.sin(i*1.8))*.62];
    solid(back,faceGeometry([[p0,p1,torn]]),i%4?0x91978b:0x656658,0,0,0,{side:T.DoubleSide,metalness:.50});
  }
  const finShape=new T.Shape([new T.Vector2(-8,-.12),new T.Vector2(-9.65,5.9),new T.Vector2(-8.25,5.95),new T.Vector2(-3.1,.6)]);
  const fin=new T.ExtrudeGeometry(finShape,{depth:.27,bevelEnabled:false});fin.rotateY(-Math.PI/2);
  solid(back,fin,0x8d4a38,.15,.7,0);
  wing(back,[[-.4,-5.9],[-5.7,-8.6],[-5.6,-9.65],[-.4,-8.6]],.13,0x9fa7a0).position.y=.4;
  wing(back,[[.4,-6.05],[5.35,-8.42],[5.52,-9.54],[.45,-8.59]],.13,0xabb2ab).position.y=.4;
  const w1=wing(frame,[[-.3,3.65],[-8.6,-.58],[-9.2,-1.43],[-8.65,-1.60],[-9.5,-2.19],[-8.9,-3.95],[-5.2,-3.4],[-.6,-1.8]],.31,0xbac2bd);
  w1.position.set(-.2,1.21,.2);w1.rotation.z=.065;
  const lost=wing(frame,[[.0,1.48],[-5.85,-1.83],[-6.85,-3.64],[-5.81,-3.72],[.68,-1.93],[-.18,-.40]],.19,0x9eaca8);
  lost.position.set(-11.2,.31,-2.44);lost.rotation.set(.03,-.57,-.044);
  const w2=wing(frame,[[.4,3.6],[8.7,-.55],[9.6,-1.6],[8.8,-3.25],[3,-2.2],[.65,-1.7]],.28,0xb6bdb6);
  w2.position.set(.3,.99,.12);w2.rotation.z=-.092;
  const tip=wing(frame,[[8.7,-.7],[15.5,-4.1],[16,-5.65],[9.1,-3.15]],.18,0xa9b2a9);
  tip.position.set(1.46,.27,-1.2);tip.rotation.y=-.10;
  engine(frame,-5.55,.91,1.02,-.09);engine(frame,8.72,.76,.0,.86);
  for(const [xx,zz,ry] of [[-4.6,-10.3,.60],[2.7,-8.8,-.31]]){
    const shell=new T.Group();shell.position.set(xx,.04,zz);shell.rotation.y=ry;frame.add(shell);
    tornPanel(shell,1.8,1.1,2.9,Math.round(Math.abs(zz)*180),0xabb4aa);
  }
  const rnd=randomSource(5414);
  for(let i=0;i<78;i++){
    const side=rnd()<.5?-1:1,x=side*(1+rnd()*13),z=(rnd()-.65)*32;
    const width=.12+rnd()*.72,len=.22+rnd()*1.3;
    const scrap=solid(frame,faceGeometry([[[0,0,0],[width,.19,0],[.2,0,len]]]),i%4?0x8c9086:0x464741,x,.09,z,{side:T.DoubleSide});
    scrap.rotation.y=rnd()*6;
  }
}

export function buildWorld(world) {
  const root=new T.Group(),p=new Parts(root),rnd=randomSource(4132);
  const ground=new T.Mesh(new T.PlaneGeometry(1500,1500),p.m.grass);
  ground.rotation.x=-Math.PI/2;ground.receiveShadow=true;root.add(ground);
  if(world.location==='bergen'){
    const g=new T.PlaneGeometry(world.size,world.size,60,60);g.rotateX(-Math.PI/2);
    const pos=g.attributes.position;
    for(let i=0;i<pos.count;i++){const x=Math.min(59,Math.max(0,Math.floor((pos.getX(i)/world.size+.5)*60))),z=Math.min(59,Math.max(0,Math.floor((pos.getZ(i)/world.size+.5)*60)));pos.setY(i,world.terrain[z*60+x]+.04);}
    g.computeVertexNormals();root.add(new T.Mesh(g,new T.MeshStandardMaterial({color:0x86916a,flatShading:true})));
  }
  for(const r of world.roads)road(p,r);
  if(!world.asset)world.buildings.forEach((b,i)=>house(p,b,i));
  const obstacles=world.buildings.concat(world.roads).concat(world.debris||[]);
  for(let i=0;i<(world.asset||world.location==='bergen'?0:365);i++){
    const x=(rnd()-.5)*290,z=(rnd()-.5)*290;
    if(Math.abs(x)<59 && Math.abs(z)<31)continue;
    if(obstacles.some(b=>Math.abs(x-b.x)<b.w/2+2&&Math.abs(z-b.z)<b.d/2+2))continue;
    tree(p,x,z,4+rnd()*6.0,rnd);
  }
  // Fields and receding tree belts give the district a land horizon.
  for(let i=0;i<(world.asset?0:74);i++){
    const x=(rnd()-.5)*690,z=(rnd()-.5)*650;
    if(Math.abs(x)<143&&Math.abs(z)<145)continue;
    const w=26+rnd()*52,d=30+rnd()*70;
    p.add('box',x,.014,z,w,.028,d,[0x939672,0x889773,0x9c9975,0x929277][i%4]);
    for(let j=0;j<3;j++)tree(p,x-w/2+rnd()*w,z-d/2+rnd()*3,5+rnd()*6,rnd);
  }
  for(const r of world.roads){
    const vertical=r.d>r.w, len=vertical?r.d:r.w;
    for(let t=-len/2+12;t<len/2;t+=15+rnd()*13){
      const xx=r.x+(vertical?1.9:t),zz=r.z+(vertical?t:1.9);
      if(world.roads.some(s=>s!==r&&Math.abs(xx-s.x)<s.w/2+3&&Math.abs(zz-s.z)<s.d/2+3))continue;
      if(rnd()<.42)car(p,xx,zz,vertical?0:Math.PI/2,[0xb6ada1,0x77868a,0x725b4e,0xa9a99e,0x4e6269][Math.floor(rnd()*5)]);
      const px=r.x+(vertical?r.w/2+.7:t),pz=r.z+(vertical?t:r.d/2+.7);
      p.add('pole',px,2.85,pz,.12,5.7,.12,0x7f8986,'metal');
      p.add('box',px-(vertical?.3:0),5.63,pz-(vertical?0:.3),vertical?.8:.20,.12,vertical?.20:.8,0xa4a99c,'metal');
    }
  }
  for(const [i,b] of (world.debris||[]).entries()){
    const fragment=new T.Group();fragment.position.set(b.x,.05,b.z);fragment.rotation.y=(i%3-1)*.15;
    if(i%2===0){
      tornPanel(fragment,b.w,b.h,b.d,83+i,0xaeb5ab);
      const spar=solid(fragment,new T.BoxGeometry(b.w*.94,.14,.12),0x777c70,0,b.h*.54,-b.d*.36);
      spar.rotation.z=.25;
    }else{
      const part=wing(fragment,[[-b.w*.45,-b.d*.48],[b.w*.49,b.d*.05],[b.w*.40,b.d*.48],[-b.w*.42,b.d*.19]],.12,0xa6ada4);
      part.position.y=b.h*.43;part.rotation.z=.43;
      const rib=solid(fragment,new T.CylinderGeometry(.10,.12,b.d*.83,8),0x6e756b,-b.w*.27,b.h*.24,0);
      rib.rotation.x=1.27;
      const folded=solid(fragment,faceGeometry([[[-b.w*.41,0,-b.d*.37],[b.w*.25,b.h*.90,b.d*.19],[b.w*.36,.30,b.d*.36]]]),0x8a9489,0,0,0,{side:T.DoubleSide,metalness:.42});
    }
    batchRigid(fragment);root.add(fragment);
  }
  for(const zone of world.closed||[]){
    const plate=new T.Mesh(new T.PlaneGeometry(zone.w,zone.d),new T.MeshBasicMaterial({color:0xbf423f,transparent:true,opacity:.42,depthWrite:false,side:T.DoubleSide}));
    const index=v=>Math.max(0,Math.min(59,Math.floor((v/world.size+.5)*60)));
    plate.rotation.x=-Math.PI/2;plate.position.set(zone.x,(world.terrain[index(zone.z)*60+index(zone.x)]||0)+.14,zone.z);root.add(plate);
  }
  if(world.asset)for(const b of world.buildings)p.add('box',b.x,(b.ground||0)+b.h/2,b.z,b.w,b.h,b.d,0x98856f);
  const stationGroup=new T.Group(),stationParts=new Parts(stationGroup);station(stationParts,world);stationParts.finish();stationGroup.position.y=world.pads[0]?.y||0;root.add(stationGroup);
  p.finish();
  const frame=new T.Group();frame.position.set(world.wreck.x,world.wreck.y||0,world.wreck.z);frame.rotation.y=world.wreck.heading;
  if(world.scenario==='helikopter'){
    frame.add(crashScar());
    const shell=solid(frame,new T.SphereGeometry(1,24,18),0x52645a,0,1.45,0);shell.scale.set(1.6,1.4,3.3);
    const cabin=solid(frame,new T.SphereGeometry(1,18,12),0x465965,0,1.78,1.4);cabin.scale.set(1.4,1.0,1.9);
    const boom=solid(frame,new T.ConeGeometry(.64,6.3,10),0x617164,0,1.9,-4.7);boom.rotation.x=-1.45;
    solid(frame,new T.BoxGeometry(.15,2,1),0x53685a,0,2.45,-7.7);
    for(const a of [0,1.57])solid(frame,new T.BoxGeometry(13,.1,.27),0x353935,.2,3.25,0).rotation.set(.04,a,.06);
  }else if(['front','oorlog','aanslag'].includes(world.scenario)){
    const colors={front:0x8c795b,oorlog:0x808d73,aanslag:0xc88442};
    for(const b of world.debris)solid(root,new T.BoxGeometry(b.w,b.h,b.d),colors[world.scenario],b.x,b.h/2+(b.ground||0),b.z);
    if(world.scenario==='oorlog')solid(frame,new T.ConeGeometry(4,3,4),0x6b805e,0,1.5,0);
  }else aircraft(frame);
  batchRigid(frame);root.add(frame);
  return root;
}

export function makeDrone(loadout){
  const group=new T.Group(),rotors=[];
  const body=solid(group,new T.SphereGeometry(.5,18,12),0x989e9e,0,.12,0,{metalness:.31});
  body.scale.set(.61,.33,.84);
  const canopy=solid(group,new T.SphereGeometry(.5,14,10),0xd59b42,0,.23,-.02);canopy.scale.set(.48,.20,.65);
  if(!loadout){solid(group,new T.SphereGeometry(.13,12,8),0x30393b,0,-.07,.35);solid(group,new T.SphereGeometry(.067,12,8),0x5b8293,0,-.05,.458,{metalness:.77});}
  function rod(a,b,r,c) {
    const delta=b.clone().sub(a);const mesh=solid(group,new T.CylinderGeometry(r,r,delta.length(),7),c);
    mesh.position.copy(a).addScaledVector(delta,.5);mesh.quaternion.setFromUnitVectors(up,delta.normalize());return mesh;
  }
  for(const s of [-1,1]){
    rod(v(s*.19,-.01,-.20),v(s*.33,-.27,-.13),.032,0x494e4e);
    rod(v(s*.19,-.01,.17),v(s*.33,-.27,.17),.032,0x494e4e);
    rod(v(s*.33,-.27,-.32),v(s*.33,-.27,.36),.033,0x424946);
    for(const z of [-1,1]){
      const x=s*.61,zz=z*.52;
      rod(v(s*.15,.11,z*.22),v(x,.22,zz),.052,0x424b49);
      solid(group,new T.CylinderGeometry(.076,.08,.14,10),0x343f3f,x,.25,zz);
      solid(group,new T.SphereGeometry(.036,6,5),z===1?0xfb8351:0x73c9c0,x,.20,zz);
      const rotor=solid(group,new T.BoxGeometry(.71,.014,.074),0x323b3b,x,.34,zz);
      rotor.rotation.y=s*z*.6;rotors.push(rotor);
    }
  }
  if(loadout?.frame==='heavy')for(const s of [-1,1]){
    rod(v(s*.18,.1,0),v(s*.9,.22,0),.065,0x424b49);
    solid(group,new T.CylinderGeometry(.09,.10,.17,12),0x343f3f,s*.9,.26,0);
    const rotor=solid(group,new T.BoxGeometry(.71,.014,.074),0x323b3b,s*.9,.37,0);rotors.push(rotor);
  }
  for(const sensor of loadout?.sensors||[]){
    const z={front:.44,belly:0,rear:-.43}[sensor.slot],y=sensor.slot==='belly'?-.32:-.14;
    rod(v(0,.05,z),v(0,y,z),.035,0x69767d);
    if(sensor.type==='lidar'){
      solid(group,new T.CylinderGeometry(.16,.16,.18,20),0x31536b,0,y-.03,z);
      solid(group,new T.CylinderGeometry(.17,.17,.05,20),0x78a49c,0,y+.07,z);
    }else{
      const camera=new T.Group();camera.position.set(0,y,z);camera.rotation.y=(sensor.yaw||0)*Math.PI/180;camera.rotation.x=(sensor.tilt||0)*Math.PI/180;group.add(camera);
      solid(camera,new T.BoxGeometry(.24,.16,.21),sensor.type==='thermal'?0x3d4f5b:0x454b50,0,0,0);
      solid(camera,new T.CylinderGeometry(.075,.09,sensor.type==='zoom'?.25:.09,14),0x232e38,0,-.13,0);
      solid(camera,new T.CylinderGeometry(.065,.065,.015,14),sensor.type==='thermal'?0xda9952:0x4a99b9,0,sensor.type==='zoom'?-.26:-.18,0,{metalness:.65});
      if(sensor.type==='thermal')solid(camera,new T.SphereGeometry(.04,10,8),0x718fa3,.10,-.08,.08);
    }
  }
  group.remove(...rotors);
  batchRigid(group);group.add(...rotors);
  const size={light:.85,medium:1,heavy:1.32}[loadout?.frame]||1;group.scale.setScalar(size);
  return {group,rotors};
}

// Bake rigid multi-part models into vertex-coloured surfaces. Rotor pivots,
// textured meshes and instance batches keep their own transforms.
function batchRigid(root){
  root.updateMatrixWorld(true);
  const inverse=root.matrixWorld.clone().invert(), parts=[],buckets=new Map();
  root.traverse(mesh=>{
    if(!mesh.isMesh || mesh.isInstancedMesh || Array.isArray(mesh.material) || mesh.material.map) return;
    const key=mesh.material.metalness>.33?'metal':'paint';
    if(!buckets.has(key))buckets.set(key,{pos:[],norm:[],color:[]});
    const bucket=buckets.get(key),src=mesh.geometry;
    const geo=src.index?src.toNonIndexed():src.clone();
    geo.applyMatrix4(inverse.clone().multiply(mesh.matrixWorld));
    const pos=geo.attributes.position,norm=geo.attributes.normal,clr=mesh.material.color;
    for(let i=0;i<pos.count;i++){
      bucket.pos.push(pos.getX(i),pos.getY(i),pos.getZ(i));
      bucket.norm.push(norm.getX(i),norm.getY(i),norm.getZ(i));
      bucket.color.push(clr.r,clr.g,clr.b);
    }
    parts.push(mesh);geo.dispose();
  });
  for(const item of parts){ item.removeFromParent();item.geometry.dispose();item.material.dispose(); }
  for(const [key,b] of buckets){
    const g=new T.BufferGeometry();
    for(const [a,arr] of [['position',b.pos],['normal',b.norm],['color',b.color]])g.setAttribute(a,new T.Float32BufferAttribute(arr,3));
    const m=new T.Mesh(g,mat({vertexColors:true,side:T.DoubleSide,metalness:key==='metal'?.38:.12}));
    m.castShadow=m.receiveShadow=true;root.add(m);
  }
}

// Soft sprites have a hand-built noise mask, avoiding a column of identical spheres.
export function smokeTexture(){
  const rnd=randomSource(384);
  return canvasTexture(128,128,(c,w,h)=>{
    for(let i=0;i<96;i++){
      const theta=rnd()*Math.PI*2,r=rnd()*34;
      const x=64+Math.cos(theta)*r,y=64+Math.sin(theta)*r,rs=8+rnd()*18;
      const g=c.createRadialGradient(x,y,0,x,y,rs);
      g.addColorStop(0,'rgba(238,237,231,.31)');g.addColorStop(1,'rgba(247,246,240,0)');
      c.fillStyle=g;c.fillRect(x-rs,y-rs,rs*2,rs*2);
    }
  });
}
export function flameTexture() {
  return canvasTexture(64,96,(c)=>{
    const g=c.createRadialGradient(32,70,0,32,61,33);
    g.addColorStop(0,'rgba(255,234,151,1)');g.addColorStop(.25,'rgba(255,169,60,.93)');g.addColorStop(.63,'rgba(224,84,33,.74)');g.addColorStop(1,'rgba(212,81,38,0)');
    c.fillStyle=g;c.beginPath();c.moveTo(32,87);c.bezierCurveTo(5,90,16,53,23,44);c.bezierCurveTo(23,57,30,48,33,20);
    c.bezierCurveTo(44,41,49,68,42,81);c.closePath();c.fill();
  });
}
