// node glasses5.mjs FILE.glb... : the wire of glasses.mjs once more on the heads of round 5 (f6, m4, m11). The rings are as wide as the face, so the arms run straight back along the temples
// and do not flare out. Nose pads, and hinges on short end pieces. A mark (extras.glasses = 2) keeps it from being done twice.
import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS,EXTMeshoptCompression} from '@gltf-transform/extensions';import {MeshoptDecoder,MeshoptEncoder} from 'meshoptimizer';
await MeshoptDecoder.ready;await MeshoptEncoder.ready;
const add=(a,b,k=1)=>a.map((x,i)=>x+b[i]*k),sub=(a,b)=>add(a,b,-1),dot=(a,b)=>a.reduce((s,x,i)=>s+x*b[i],0),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]],unit=a=>{const l=Math.hypot(...a)||1;return a.map(x=>x/l)};
for(const file of process.argv.slice(2)){const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder,'meshopt.encoder':MeshoptEncoder}),d=await io.read(file),r=d.getRoot(),head=r.listSkins()[0].listJoints().findIndex(j=>j.getName()==='head');let n=0;
 for(const node of r.listNodes()){const who=/^Crowd_(f6|m4|m11)$/.exec(node.getName())?.[1],me=node.getMesh();if(!who||me.getExtras().glasses===2)continue;const man=who[0]==='m';
  const by=s=>me.listPrimitives().find(p=>p.getMaterial().getName()===s+'_'+who),p=by('BODY'),skin=by('SKIN'),A=Object.fromEntries(p.listSemantics().map(s=>[s,p.getAttribute(s)])),I=[...p.getIndices().getArray()],get=(a,i)=>a.getElement(i,[]);
  const wire=i=>{const u=get(A.TEXCOORD_0,i);return Math.abs(u[0]-.762)<.006&&Math.abs(u[1]-.064)<.006&&get(A.JOINTS_0,i)[0]===head&&get(A.WEIGHTS_0,i)[0]>.6&&get(A.COLOR_0,i)[0]<.03},count=A.POSITION.getCount(),is=Array.from({length:count},(_,i)=>wire(i)),old=is.flatMap((x,i)=>x?[i]:[]),P=old.map(i=>get(A.POSITION,i));
  const front=Math.max(...P.map(v=>v[2])),ring=P.filter(v=>v[2]>front-.022&&Math.abs(v[0])>.02&&Math.abs(v[0])<.055),top=Math.max(...ring.map(v=>v[1])),low=Math.min(...ring.map(v=>v[1])),cy=(top+low)/2-.001,R=.00068,half=man?[.0268,.0222]:[.0252,.0212],cx=man?.0382:.0356;
  const S=skin.getAttribute('POSITION'),sk=Array.from({length:S.getCount()},(_,i)=>get(S,i)),V=[],N=[],T=[];
  const tube=(pts,rad,loop=false,side=6)=>{const m=pts.length,base=V.length;pts.forEach((q,i)=>{const a=pts[loop?(i+m-1)%m:Math.max(0,i-1)],b=pts[loop?(i+1)%m:Math.min(m-1,i+1)],t=unit(sub(b,a)),x=unit(cross(t,Math.abs(t[1])>.9?[1,0,0]:[0,1,0])),y=cross(t,x),w=typeof rad==='function'?rad(i/(m-1)):rad;for(let k=0;k<side;k++){const c=2*Math.PI*k/side,o=add(x.map(z=>z*Math.cos(c)),y,Math.sin(c));V.push(add(q,o,w));N.push(o)}});
   for(let i=0;i<(loop?m:m-1);i++)for(let k=0;k<side;k++){const a=base+i*side+k,b=base+i*side+(k+1)%side,c=base+((i+1)%m)*side+k,f=base+((i+1)%m)*side+(k+1)%side;T.push(a,b,c,b,f,c)}};
  const ball=(c,s)=>{const base=V.length;for(const o of [[1,0,0],[-1,0,0],[0,1,0],[0,-1,0],[0,0,1],[0,0,-1]]){V.push(c.map((x,i)=>x+o[i]*s[i]));N.push(o)}for(const [x,y,z] of [[0,2,4],[2,1,4],[1,3,4],[3,0,4],[2,0,5],[1,2,5],[3,1,5],[0,3,5]])T.push(base+x,base+y,base+z)};
  const zAt=x=>front-.0011-2.3*(Math.abs(x)-.0085)**2*(Math.abs(x)>.0085?1:0),pw=(x,q)=>Math.sign(x)*Math.abs(x)**q,wide=(s,y,z)=>Math.max(0,...sk.filter(v=>v[0]*s>0&&Math.abs(v[1]-y)<.006&&Math.abs(v[2]-z)<.008).map(v=>Math.abs(v[0])));
  for(const s of [1,-1]){
   tube(Array.from({length:40},(_,i)=>{const a=2*Math.PI*i/40,x=cx+half[0]*pw(Math.cos(a),.86),y=cy+half[1]*pw(Math.sin(a),.86)*(1-.06*Math.cos(a));return [s*x,y,zAt(x)]}),R,true);
   // the end piece, a hinge, and the arm along the head and down behind the ear
   const y0=cy+half[1]*.42,x0=cx+half[0]*.985,z0=zAt(x0),M=14,zh=z0-.006,zs=Array.from({length:M},(_,i)=>zh-(zh-.030)*i/(M-1)),skinAt=zs.map(z=>wide(s,y0,z)),temple=Math.max(x0+.0022,skinAt[1]+.0010),most=Math.max(...skinAt.slice(0,-1))+.0010;
   // straight from the hinge to the widest place of the head, never into the skin
   let xs=zs.map((z,i)=>Math.max(temple+(Math.min(most,temple+.010)-temple)*Math.min(1,i/(M*.62)),skinAt[i]+.0010));for(let k=0;k<6;k++)xs=xs.map((x,i)=>i&&i<M-1?Math.max(skinAt[i]+.0008,(xs[i-1]+x+xs[i+1])/3):x);
   tube([[s*(x0-.0006),y0,z0],[s*(x0+(xs[0]-x0)*.75),y0,z0-.0010],[s*xs[0],y0,zh+.001]],R*1.25,false,6);tube([[s*xs[0],y0,zh+.0018],[s*xs[0],y0,zh-.0022]],.00125,false,6);
   const arm=zs.map((z,i)=>[s*xs[i],y0-.0035*(i/(M-1))**2,z]),e=xs[M-1];arm.push([s*(e-.001),y0-.010,.022],[s*(e-.003),y0-.022,.017],[s*(e-.005),y0-.031,.016]);tube(arm,t=>R*(1.15+(t>.72?.75:0)),false,5);
   // the wire to the nose, and its pad
   const px=.0100,pad=[s*px,cy-.0045,front-.0068];tube([[s*(cx-half[0]+.0003),cy-.001,zAt(cx-half[0])],[s*(px+.0022),cy-.0015,front-.0045],[s*(px+.0008),cy-.004,front-.0062]],.00035,false,4);ball(pad,[.0009,.0042,.0022])}
  tube(Array.from({length:9},(_,i)=>{const t=i/4-1;return [t*(cx-half[0]+.0006),cy+half[1]*.34+.0026*(1-t*t),zAt(.0085)+.0012*(1-t*t)]}),R,false,6);
  const keep=[];const to=new Map();const J=[];for(let t=0;t<I.length;t+=3){if(is[I[t]])continue;for(let k=0;k<3;k++){const i=I[t+k];if(!to.has(i)){to.set(i,keep.length);keep.push(i)}J.push(to.get(i))}}
  const base=keep.length,t0=old[0];for(const x of T)J.push(base+x);
  for(const [s,a] of Object.entries(A)){const z=a.getElementSize(),src=a.getArray(),out=new src.constructor((base+V.length)*z);keep.forEach((i,q)=>{for(let k=0;k<z;k++)out[q*z+k]=src[i*z+k]});for(let i=0;i<V.length;i++)for(let k=0;k<z;k++)out[(base+i)*z+k]=src[t0*z+k];const b=a.clone().setArray(out);if(s==='POSITION')V.forEach((v,i)=>b.setElement(base+i,v.map(x=>Math.round(x*16384)/16384)));if(s==='NORMAL')N.forEach((v,i)=>b.setElement(base+i,unit(v)));p.setAttribute(s,b)}
  p.setIndices(p.getIndices().clone().setArray(Uint16Array.from(J)));me.setExtras({...me.getExtras(),glasses:2});console.log(who,'glasses: points',old.length,'->',V.length,'triangles',(I.length-J.length)/-3);n++}
 if(n){for(const a of r.listAccessors())if(a.listParents().length<2)a.dispose();d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE});await io.write(file,d)}}
