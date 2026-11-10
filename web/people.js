import * as T from './vendor/three.module.js';
export function people(){
  const group=new T.Group(),o=new T.Object3D(),color=new T.Color();
  function batch(geometry,material=new T.MeshStandardMaterial({roughness:.85})){
    const mesh=new T.InstancedMesh(geometry,material,700);mesh.count=0;mesh.frustumCulled=false;group.add(mesh);return mesh;
  }
  const head=batch(new T.SphereGeometry(.16,10,8));
  const torso=batch(new T.CapsuleGeometry(.20,.36,3,8));
  const limbs=Array.from({length:4},()=>batch(new T.CapsuleGeometry(.075,.40,3,6)));
  const heat=batch(new T.SphereGeometry(.35,8,6),new T.MeshBasicMaterial({color:0xdba974,wireframe:true}));
  const badges={};
  for(const [side,letter] of Object.entries({eigen:'E',tegenpartij:'T',burger:'B',onbekend:'?',voorlopig:'~'})){
    const c=document.createElement('canvas');c.width=c.height=48;const ctx=c.getContext('2d');ctx.fillStyle='#19302c';ctx.fillRect(0,0,48,48);ctx.fillStyle='white';ctx.font='bold 35px sans-serif';ctx.textAlign='center';ctx.fillText(letter,24,37);
    badges[side]=batch(new T.PlaneGeometry(.65,.65),new T.MeshBasicMaterial({map:new T.CanvasTexture(c),side:T.DoubleSide}));
  }
  return {group,update(known=[],truth=null){
    for(const m of group.children)m.count=0;
    for(const p of truth||known){
      const sitting=p.health==='gewond',flat=p.health==='overleden';
      const angle=flat?Math.PI/2:0,cos=Math.cos(angle),sin=Math.sin(angle);
      function place(mesh,x,y,z,rx,rz,tint){
        o.position.set(p.x+x,(p.y||0)+y*cos-z*sin+(flat?.24:0),p.z+y*sin+z*cos);
        o.rotation.set(rx+angle,0,rz);o.updateMatrix();mesh.setMatrixAt(mesh.count,o.matrix);
        mesh.setColorAt(mesh.count++,color.setHex(tint));
      }
      const lift=sitting?-.44:0;
      if(p.stage==='candidate'){
        place(heat,0,.7,0,0,0,0xdba974);place(badges.onbekend,0,1.4,0,-.45,0,0xffffff);continue;
      }
      place(head,0,1.56+lift,0,0,0,0xc59672);
      place(torso,0,1.13+lift,0,0,0,{levend:0x35ab66,gewond:0xf0a049,overleden:0xd45a55,onbekend:0x8799ad}[p.health]||0x40b6ad);
      for(const [i,side] of [-1,1].entries()){
        place(limbs[i],side*.255,1.04+lift,.02,sitting?-.6:-.12,side*.12,0x677e82);
        place(limbs[i+2],side*.117,sitting?.30:.43,sitting?.22:0,sitting?1.0:0,0,0x45526a);
      }
      if(badges[p.side])place(badges[p.side],0,1.97+lift,flat?-.7:0,-.45,0,0xffffff);
      else if(p.provisional)place(badges[p.status==='unknown'?'onbekend':'voorlopig'],0,1.97+lift,flat?-.7:0,-.45,0,0xffffff);
    }
    for(const m of group.children){m.instanceMatrix.needsUpdate=true;if(m.instanceColor)m.instanceColor.needsUpdate=true;}
  }};
}

