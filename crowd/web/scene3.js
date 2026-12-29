import * as THREE from 'three';
const KC={lab:0xf6c28b,rad:0xcdb8e6,pharm:0xbfe3c0,lobby:0xfbefa8,er:0xf2a7a7,support:0xe4e6e9,opd:0xbcd6ee,lift:0xb9bec6,stairs:0xcfd3d8,icu:0xf4b6cf,ward:0xb8e0dc,wait:0xfde8c8};
let renderer;
function P(x,y,z){return new THREE.Vector3(x,z,-y);}      // plan (x,y,height) -> three
function rng(seed){let s=seed>>>0;return()=>{s=(s*1664525+1013904223)>>>0;return s/4294967296;};}
function labelTex(text,w=512,h=128,fg='#222',bg=null,font=64){
  const c=document.createElement('canvas');c.width=w;c.height=h;const g=c.getContext('2d');
  if(bg){g.fillStyle=bg;g.fillRect(0,0,w,h);}
  g.fillStyle=fg;g.textAlign='center';g.textBaseline='middle';
  const lines=text.split('\n');
  g.font=`600 ${font}px Arial, Helvetica, sans-serif`;
  const mw=Math.max(...lines.map(t=>g.measureText(t).width));if(mw>w*0.94)font=Math.floor(font*w*0.94/mw);
  g.font=`600 ${font}px Arial, Helvetica, sans-serif`;lines.forEach((t,i)=>g.fillText(t,w/2,h/2+(i-(lines.length-1)/2)*font*1.05));
  const t=new THREE.CanvasTexture(c);t.anisotropy=8;return t;}
function box(w,h,d,color,x,y,z,mat){const m=new THREE.Mesh(new THREE.BoxGeometry(w,h,d),mat||new THREE.MeshStandardMaterial({color,roughness:.85}));m.position.set(x,y,z);m.castShadow=true;m.receiveShadow=true;return m;}


const KC2={lab:0xf6c28b,rad:0xcdb8e6,pharm:0xbfe3c0,er:0xf2a7a7,support:0xe4e6e9,opd:0xbcd6ee,stairs:0xcfd3d8,icu:0xf4b6cf,ward:0xb8e0dc,wait:0xfde8c8,ot:0xd8c3a5,void:0xdcecf5};
function buildFloor(L,floor,z0,opts){
  const g=new THREE.Group();const F=L.floors[floor];const WH=opts.wallH||L.wall_h;const FULL=WH>=3;
  g.add(box(L.plate[0]+2,0.3,L.plate[1]+2,0xe6e3dc,L.plate[0]/2,z0-0.15,-L.plate[1]/2));
  const pl=(x0,y0,x1,y1,col,dz,rough=.9)=>{const m=new THREE.Mesh(new THREE.PlaneGeometry(x1-x0,y1-y0),new THREE.MeshStandardMaterial({color:col,roughness:rough}));
    m.rotation.x=-Math.PI/2;m.position.set((x0+x1)/2,z0+dz,-(y0+y1)/2);m.receiveShadow=true;g.add(m);};
  for(const r of F.rooms) pl(r.x0,r.y0,r.x1,r.y1,KC2[r.kind],0.01);
  for(const r of F.walk) pl(r[0],r[1],r[2],r[3],0xece9e1,0.015,.6);
  const wm=new THREE.MeshStandardMaterial({color:0xfaf8f2,roughness:.9});
  const glass=new THREE.MeshStandardMaterial({color:0x9fd0ea,roughness:.1,transparent:true,opacity:.45});
  const sk=new THREE.MeshStandardMaterial({color:0x8a8f98,roughness:.7});
  const T=0.2;
  for(const [ax,c,a,b,rail] of F.walls){
    const len=b-a;const horiz=ax==='h';const cx=horiz?(a+b)/2:c,cy=horiz?c:(a+b)/2;
    const h=rail?1.1:WH;
    g.add(box(horiz?len+T:T,h,horiz?T:len+T,0,cx,z0+h/2,-cy,rail?glass:wm));
    if(!rail) g.add(box(horiz?len+T+0.02:T+0.02,0.12,horiz?T+0.02:len+T+0.02,0,cx,z0+0.06,-cy,sk));
  }
  if(FULL) for(const [ax,c,a,b] of F.gaps){
    const horiz=ax==='h';
    g.add(box(horiz?b-a:T,WH-2.2,horiz?T:b-a,0,horiz?(a+b)/2:c,z0+2.2+(WH-2.2)/2,-(horiz?c:(a+b)/2),wm));
  }
  if(FULL) for(const d of F.doors){ // colour sign above doors
    if(!KC2[d.kind])continue;
    const horiz=d.side==='S'||d.side==='N';
    g.add(box(horiz?d.w:0.32,0.3,horiz?0.32:d.w,0,horiz?d.t:d.c,z0+2.45,-(horiz?d.c:d.t),new THREE.MeshStandardMaterial({color:KC2[d.kind]})));
  }
  if(opts.labels!==false){
    for(const r of F.rooms){
      const w=r.x1-r.x0,h=r.y1-r.y0;if(!r.name||w*h<110||r.kind==='stairs'||r.kind==='void'||['Store','Utility','Linen'].includes(r.name)) continue;
      const pw=Math.min(w-1,12);
      const m=new THREE.Mesh(new THREE.PlaneGeometry(pw,pw*0.16),new THREE.MeshBasicMaterial({map:labelTex(r.name,640,100,'#2b3038',null,70),transparent:true,opacity:.9}));
      m.rotation.x=-Math.PI/2;m.position.set((r.x0+r.x1)/2,z0+0.03,-(r.y0+r.y1)/2);g.add(m);
    }
  }
  for(const o of F.obst){
    const [k,x0,y0,x1,y1]=o;const cx=(x0+x1)/2,cy=(y0+y1)/2,w=x1-x0,d=y1-y0;
    if(k==='bench'){const long=w>=d;
      g.add(box(w,0.08,d,0x9a6b3f,cx,z0+0.45,-cy,null));
      if(long){for(const xx of [x0+0.2,x1-0.2]) g.add(box(0.08,0.45,d,0x4a4f58,xx,z0+0.22,-cy,null));g.add(box(w,0.4,0.06,0x9a6b3f,cx,z0+0.7,-(y1-0.03),null));}
      else{for(const yy of [y0+0.2,y1-0.2]) g.add(box(w,0.45,0.08,0x4a4f58,cx,z0+0.22,-yy,null));g.add(box(0.06,0.4,d,0x9a6b3f,x1-0.03,z0+0.7,-cy,null));}
    } else if(k==='pillar'){g.add(box(w,WH,d,0xd9d6cf,cx,z0+WH/2,-cy,null));}
    else if(k==='counter'||k==='desk'){g.add(box(w,1.05,d,0x7a8a99,cx,z0+0.525,-cy,null));g.add(box(w+0.1,0.05,d+0.1,0xcfd6dd,cx,z0+1.07,-cy,null));
      if(opts.labels!==false&&w>5){const m=new THREE.Mesh(new THREE.PlaneGeometry(4,0.5),new THREE.MeshBasicMaterial({map:labelTex('REGISTRATION',512,64,'#fff','#2f6f9f',40)}));m.position.set(cx,z0+1.4,-(cy+d/2+0.05));g.add(m);}}
    else {g.add(box(w,2.4,d,0x8a7a99,cx,z0+1.2,-cy,null));g.add(box(w+0.2,0.15,d+0.2,0x5a4f6a,cx,z0+2.45,-cy,null));}
  }
  for(const c of F.cores){ // lift doors on the far wall
    const n=3,ws=(c.x1-c.x0)/n;const south=c.far==='S';const yw=south?c.y0:c.y1;const sg=south?1:-1;
    for(let i=0;i<n;i++){const cx=c.x0+ws*(i+0.5);
      g.add(box(1.5,2.1,0.08,0xaeb4bd,cx,z0+1.05,-(yw+sg*0.14),new THREE.MeshStandardMaterial({color:0xaeb4bd,metalness:.7,roughness:.35})));
      g.add(box(0.05,2.0,0.1,0x666b74,cx,z0+1.05,-(yw+sg*0.18),null));}
    g.add(box(c.x1-c.x0,0.25,0.3,0x2f6f9f,(c.x0+c.x1)/2,z0+2.5,-(yw+sg*0.2),null));
    const m=new THREE.Mesh(new THREE.PlaneGeometry(4.5,0.7),new THREE.MeshBasicMaterial({map:labelTex('LIFT CORE '+c.name,512,80,'#fff','#2f6f9f',44)}));
    m.position.set((c.x0+c.x1)/2,z0+2.9,-(yw+sg*0.22));if(!south)m.rotation.y=Math.PI;g.add(m);
  }
  
  if(opts.ceiling){
    const cm=new THREE.MeshStandardMaterial({color:0xf5f5f2,roughness:.95,side:THREE.DoubleSide});
    const c=new THREE.Mesh(new THREE.PlaneGeometry(L.plate[0],L.plate[1]),cm);c.rotation.x=Math.PI/2;c.position.set(L.plate[0]/2,z0+WH,-L.plate[1]/2);g.add(c);
    for(const r of F.walk){ if(r[2]-r[0]<1.5||r[3]-r[1]<1.5) continue;
      for(let x=r[0]+2;x<r[2];x+=4){for(let y=r[1]+(r[3]-r[1]>6?3:(r[3]-r[1])/2);y<r[3];y+=(r[3]-r[1]>6?6:100)){
        const lp=new THREE.Mesh(new THREE.PlaneGeometry(1.2,0.3),new THREE.MeshBasicMaterial({color:0xffffff}));lp.rotation.x=Math.PI/2;lp.position.set(x,z0+WH-0.01,-y);g.add(lp);}}}
  }
  return g;
}
function person(r,kind,rnd){
  const g=new THREE.Group();
  const cols=[0x3b6ea5,0x8a4f7d,0x4f8a6b,0xc0864a,0x6b6f78,0xa04a4a,0x4a5ea0,0x7a8f3c,0xd4c36a,0xe8e8e8,0x2f3a4a];
  const col=cols[Math.floor(rnd()*cols.length)];
  const skin=[0xf1c9a5,0xd9a574,0xb7805a,0x8d5a3b,0x6b4429][Math.floor(rnd()*5)];
  if(kind===2){ // wheelchair + seated patient
    g.add(box(0.55,0.06,0.6,0x333,0,0.5,0,null));
    for(const s of [-1,1]){const w=new THREE.Mesh(new THREE.TorusGeometry(0.28,0.022,8,28),new THREE.MeshStandardMaterial({color:0x444a52}));w.position.set(-0.05,0.3,s*0.33);g.add(w);}
    g.add(box(0.22,0.55,0.5,col,-0.05,0.85,0,null));
    g.add(box(0.1,0.5,0.55,0x333,-0.22,0.8,0,null));
    const h=new THREE.Mesh(new THREE.SphereGeometry(0.11,14,12),new THREE.MeshStandardMaterial({color:skin}));h.position.set(-0.03,1.28,0);h.castShadow=true;g.add(h);
    return g;}
  const hgt=1.45+rnd()*0.25;
  const body=new THREE.Mesh(new THREE.CylinderGeometry(0.19,0.17,hgt-0.2,16),new THREE.MeshStandardMaterial({color:col,roughness:.9}));
  body.position.y=(hgt-0.2)/2;body.castShadow=true;g.add(body);
  const h=new THREE.Mesh(new THREE.SphereGeometry(0.11,14,12),new THREE.MeshStandardMaterial({color:skin}));h.position.y=hgt-0.05;h.castShadow=true;g.add(h);
  const sh=new THREE.Mesh(new THREE.CylinderGeometry(0.2,0.2,0.18,16),new THREE.MeshStandardMaterial({color:col,roughness:.9}));sh.position.y=hgt-0.28;g.add(sh);
  return g;
}
function faceTex(kind){
  const c=document.createElement('canvas');c.width=512;c.height=kind==='head'?384:320;const g=c.getContext('2d');
  if(kind==='head'){
    g.fillStyle='#0d1020';g.beginPath();g.roundRect(10,10,492,364,90);g.fill();
    g.fillStyle='#8f8cff';for(const x of [170,342]){g.beginPath();g.arc(x,190,34,0,7);g.fill();g.fillStyle='#0d1020';g.beginPath();g.arc(x,190,15,0,7);g.fill();g.fillStyle='#8f8cff';}
  }else{
    g.fillStyle='#0c1b3a';g.fillRect(0,0,512,320);g.fillStyle='#fff';g.font='700 72px Arial';g.textAlign='center';g.textBaseline='middle';g.fillText('NATSUME',256,150);
    g.fillStyle='#6f87b8';g.font='600 22px Arial';g.fillText('hospital assistant robot',256,215);
  }
  const t=new THREE.CanvasTexture(c);t.anisotropy=8;return t;}
function robot(){
  // geometry after the design drawing: 0.55 m dia. black base with LED strip, white bumper ring,
  // tapered white body with display, head module with face screen; total height 1.2 m. Faces +x.
  const g=new THREE.Group();
  const white=new THREE.MeshStandardMaterial({color:0xf6f8fa,roughness:.3,metalness:.05});
  const black=new THREE.MeshStandardMaterial({color:0x14171c,roughness:.45,metalness:.2});
  const blue=new THREE.MeshBasicMaterial({color:0x2d8cff});
  const R=0.275;
  const base=new THREE.Mesh(new THREE.CylinderGeometry(R,R,0.30,48),black);base.position.y=0.17;base.castShadow=true;g.add(base);
  const strip=new THREE.Mesh(new THREE.TorusGeometry(R+0.002,0.012,8,64),blue);strip.rotation.x=Math.PI/2;strip.position.y=0.07;g.add(strip);
  const ring=new THREE.Mesh(new THREE.CylinderGeometry(R+0.01,R+0.01,0.05,48),white);ring.position.y=0.345;g.add(ring);
  const body=new THREE.Mesh(new THREE.CylinderGeometry(0.20,0.25,0.50,40),white);body.position.y=0.62;body.scale.z=0.86;body.castShadow=true;g.add(body);
  const band=new THREE.Mesh(new THREE.TorusGeometry(0.247,0.014,8,48),blue);band.rotation.x=Math.PI/2;band.position.y=0.385;band.scale.y=0.86;g.add(band);
  const scr=new THREE.Mesh(new THREE.PlaneGeometry(0.30,0.19),new THREE.MeshBasicMaterial({map:faceTex('body')}));scr.position.set(0.229,0.66,0);scr.rotation.y=Math.PI/2;scr.rotation.z=0.0;g.add(scr);
  const neck=new THREE.Mesh(new THREE.CylinderGeometry(0.07,0.09,0.06,20),white);neck.position.y=0.90;g.add(neck);
  const head=new THREE.Mesh(new THREE.SphereGeometry(1,32,24),white);head.scale.set(0.135,0.15,0.17);head.position.y=1.05;head.castShadow=true;g.add(head);
  const face=new THREE.Mesh(new THREE.PlaneGeometry(0.21,0.16),new THREE.MeshBasicMaterial({map:faceTex('head')}));face.position.set(0.142,1.06,0);face.rotation.y=Math.PI/2;g.add(face);
  return g;
}
window.renderJob=async function(L,job){
  const W=job.w||1600,H=job.h||1000;
  if(!renderer){renderer=new THREE.WebGLRenderer({canvas:document.getElementById('c'),antialias:true,preserveDrawingBuffer:true});renderer.shadowMap.enabled=true;renderer.shadowMap.type=THREE.PCFSoftShadowMap;}
  renderer.setPixelRatio(1);renderer.setSize(W,H);
  const sc=new THREE.Scene();sc.background=new THREE.Color(job.bg||0xe9eef3);
  if(job.fog) sc.fog=new THREE.Fog(sc.background,job.fog[0],job.fog[1]);
  sc.add(new THREE.HemisphereLight(0xffffff,0xb8c0c8,job.hemi||1.5));
  const dl=new THREE.DirectionalLight(0xffffff,job.sun||1.8);dl.position.set(40,110,70);dl.castShadow=true;dl.shadow.bias=-0.0008;dl.shadow.normalBias=0.06;
  dl.shadow.mapSize.set(4096,4096);const sh=dl.shadow.camera;sh.left=-110;sh.right=110;sh.top=90;sh.bottom=-90;sh.near=1;sh.far=320;sc.add(dl);
  const floors=job.floors||['G'];const offs=job.offsets||floors.map(()=>0);
  floors.forEach((f,i)=>sc.add(buildFloor(L,f,offs[i],{ceiling:job.ceiling,labels:job.labels,wallH:job.wallH})));
  if(job.ceiling){const pl=new THREE.PointLight(0xfff6e8,0.6,18);}
  const rnd=rng(job.seed||7);
  const z0=offs[floors.indexOf(job.frameFloor||floors[0])]||0;
  if(job.frame){
    const fr=job.frame;
    fr.pos.forEach((p,i)=>{const k=fr.kind[i];const pr=person(fr.r[i],k,rnd);pr.position.copy(P(p[0],p[1],z0));
      // face walking direction if vel given
      if(fr.vel){const v=fr.vel[i];if(Math.hypot(v[0],v[1])>0.1)pr.rotation.y=Math.atan2(v[1],v[0]);}
      sc.add(pr);});
    if(fr.robot&&fr.robot.length){const rb=robot();rb.position.copy(P(fr.robot[0],fr.robot[1],z0));rb.rotation.y=fr.robot[2];sc.add(rb);
      if(job.marker){const mk=new THREE.Mesh(new THREE.CircleGeometry(0.75,40),new THREE.MeshBasicMaterial({color:0x00d0e6,transparent:true,opacity:.55}));mk.rotation.x=-Math.PI/2;mk.position.copy(P(fr.robot[0],fr.robot[1],z0+0.03));sc.add(mk);}
      if(job.lidar&&fr.pts&&fr.pts.length){const mat=new THREE.PointsMaterial({color:0xff3b30,size:0.09});
        const geo=new THREE.BufferGeometry().setFromPoints(fr.pts.map(q=>P(q[0],q[1],z0+0.3)));sc.add(new THREE.Points(geo,mat));}
      if(job.route){const mat=new THREE.LineDashedMaterial({color:0xd62728,dashSize:.5,gapSize:.25});
        const geo=new THREE.BufferGeometry().setFromPoints(job.route.map(q=>P(q[0],q[1],z0+0.04)));const ln=new THREE.Line(geo,mat);ln.computeLineDistances();sc.add(ln);}
    }
  }
  if(job.route&&!(job.frame&&job.frame.robot&&job.frame.robot.length)){const mat=new THREE.LineDashedMaterial({color:0xd62728,dashSize:.5,gapSize:.25});
    const geo=new THREE.BufferGeometry().setFromPoints(job.route.map(q=>P(q[0],q[1],z0+0.04)));const ln=new THREE.Line(geo,mat);ln.computeLineDistances();sc.add(ln);}
  const cam=new THREE.PerspectiveCamera(job.fov||35,W/H,0.1,600);
  cam.position.copy(P(...job.cam));cam.lookAt(P(...job.look));cam.updateProjectionMatrix();
  renderer.render(sc,cam);
  return true;
};
window.READY=true;
