// node glasses.mjs FILE.glb... : glasses of thin round wire for f6, m4 and m11, in place of the thick one with corners. The arms lie against the head and end behind the ears,
// and a fine wire goes to each side of the nose. Only the near bodies change. A mark (extras.glasses) keeps it from being done twice.
import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS,EXTMeshoptCompression} from '@gltf-transform/extensions';import {MeshoptDecoder,MeshoptEncoder} from 'meshoptimizer';
await MeshoptDecoder.ready;await MeshoptEncoder.ready;
const add=(a,b,k=1)=>a.map((x,i)=>x+b[i]*k),sub=(a,b)=>add(a,b,-1),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>{const l=Math.hypot(...a)||1;return a.map(x=>x/l)};
for(const file of process.argv.slice(2)){const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder,'meshopt.encoder':MeshoptEncoder}),d=await io.read(file),r=d.getRoot(),head=r.listSkins()[0].listJoints().findIndex(j=>j.getName()==='head');let n=0;
 for(const node of r.listNodes()){const who=/^Crowd_(f6|m4|m11)$/.exec(node.getName())?.[1],me=node.getMesh();if(!who||me.getExtras().glasses)continue;
  const by=s=>me.listPrimitives().find(p=>p.getMaterial().getName()===s+'_'+who),p=by('BODY'),skin=by('SKIN'),A=Object.fromEntries(p.listSemantics().map(s=>[s,p.getAttribute(s)])),I=[...p.getIndices().getArray()],e=[],get=(a,i)=>a.getElement(i,[]);
  const wire=i=>{const u=get(A.TEXCOORD_0,i);return Math.abs(u[0]-.762)<.006&&Math.abs(u[1]-.064)<.006&&get(A.JOINTS_0,i)[0]===head&&get(A.WEIGHTS_0,i)[0]>.6},count=A.POSITION.getCount(),is=Array.from({length:count},(_,i)=>wire(i)),old=is.flatMap((x,i)=>x?[i]:[]),P=old.map(i=>get(A.POSITION,i));
  const rim=P.filter(v=>v[2]>.135+Math.min(0,Math.max(...P.map(q=>q[2]))-.168)&&v[0]>.012&&v[0]<.0565),top=Math.max(...P.map(v=>v[1])),low=Math.min(...rim.map(v=>v[1])),front=Math.max(...rim.map(v=>v[2])),cy=(top+low)/2,half=[.0245,(top-low)/2-.0012],R=.00068;
  const S=skin.getAttribute('POSITION'),sk=Array.from({length:S.getCount()},(_,i)=>get(S,i)),V=[],N=[],T=[];
  const tube=(pts,rad,loop=false,side=6)=>{const m=pts.length,base=V.length;pts.forEach((q,i)=>{const a=pts[loop?(i+m-1)%m:Math.max(0,i-1)],b=pts[loop?(i+1)%m:Math.min(m-1,i+1)],t=unit(sub(b,a)),x=unit(cross(t,Math.abs(t[1])>.9?[1,0,0]:[0,1,0])),y=cross(t,x),w=typeof rad==='function'?rad(i/(m-1)):rad;for(let k=0;k<side;k++){const c=2*Math.PI*k/side,o=add(x.map(z=>z*Math.cos(c)),y,Math.sin(c));V.push(add(q,o,w));N.push(o)}});
   for(let i=0;i<(loop?m:m-1);i++)for(let k=0;k<side;k++){const a=base+i*side+k,b=base+i*side+(k+1)%side,c=base+((i+1)%m)*side+k,f=base+((i+1)%m)*side+(k+1)%side;T.push(a,b,c,b,f,c)}};
  const zAt=x=>front-.0011-3.0*(Math.abs(x)-.0085)**2*(Math.abs(x)>.0085?1:0),pw=(x,q)=>Math.sign(x)*Math.abs(x)**q,cx=.0340;
  for(const s of [1,-1]){
   tube(Array.from({length:36},(_,i)=>{const a=2*Math.PI*i/36,x=cx+half[0]*pw(Math.cos(a),.80),y=cy+half[1]*pw(Math.sin(a),.80)*(1-.06*Math.cos(a));return [s*x,y,zAt(x)]}),R,true);
   // the arm: out from the hinge, along the head, down behind the ear
   const y0=cy+half[1]*.42,x0=cx+half[0]+.0004,z0=zAt(x0),wide=(y,z)=>Math.max(0,...sk.filter(v=>v[0]*s>0&&Math.abs(v[1]-y)<.007&&Math.abs(v[2]-z)<.009).map(v=>Math.abs(v[0]))),M=11,zs=Array.from({length:M},(_,i)=>z0-(z0-.034)*i/(M-1));
   let xs=zs.map((z,i)=>i?Math.max(x0,Math.min(wide(y0,z)+.0012,.0905)):x0);for(let i=1;i<M;i++)xs[i]=Math.max(xs[i],xs[i-1]);for(let k=0;k<3;k++)xs=xs.map((x,i)=>i&&i<M-1?Math.max(x,(xs[i-1]+xs[i+1])/2):x);
   const arm=zs.map((z,i)=>[s*xs[i],y0-.0035*(i/(M-1))**2,z]);arm.push([s*(xs[M-1]-.001),y0-.010,.027],[s*(xs[M-1]-.003),y0-.021,.022]);tube(arm,t=>R*(1.15+.35*t),false,5);
   // the hinge, and the wire to the nose
   tube([[s*(x0-.002),y0+.0006,z0+.0006],[s*(x0+.0012),y0+.0004,z0-.0006]],.0013,false,6);
   const px=.0098;tube([[s*(cx-half[0]+.0004),cy+.001,zAt(cx-half[0])],[s*(px+.0006),cy-.0015,front-.0052],[s*px,cy-.0035,front-.0062]],.00035,false,4)}
  tube(Array.from({length:9},(_,i)=>{const t=i/4-1;return [t*(cx-half[0]+.0008),cy+half[1]*.30+.0026*(1-t*t),zAt(.0085)+.0012*(1-t*t)]}),R,false,6);
  const keep=[];const to=new Map();const J=[];for(let t=0;t<I.length;t+=3){if(is[I[t]])continue;for(let k=0;k<3;k++){const i=I[t+k];if(!to.has(i)){to.set(i,keep.length);keep.push(i)}J.push(to.get(i))}}
  const base=keep.length,t0=old[0];for(const x of T)J.push(base+x);
  for(const [s,a] of Object.entries(A)){const z=a.getElementSize(),src=a.getArray(),out=new src.constructor((base+V.length)*z);keep.forEach((i,q)=>{for(let k=0;k<z;k++)out[q*z+k]=src[i*z+k]});for(let i=0;i<V.length;i++)for(let k=0;k<z;k++)out[(base+i)*z+k]=src[t0*z+k];const b=a.clone().setArray(out);if(s==='POSITION')V.forEach((v,i)=>b.setElement(base+i,v.map(x=>Math.round(x*16384)/16384)));if(s==='NORMAL')N.forEach((v,i)=>b.setElement(base+i,unit(v)));p.setAttribute(s,b)}
  p.setIndices(p.getIndices().clone().setArray(Uint16Array.from(J)));me.setExtras({...me.getExtras(),glasses:1});console.log(who,'glasses: points',old.length,'->',V.length,'triangles',(I.length-J.length)/-3);n++}
 if(n){for(const a of r.listAccessors())if(a.listParents().length<2)a.dispose();d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE});await io.write(file,d)}}
