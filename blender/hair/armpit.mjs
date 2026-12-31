// node armpit.mjs IN.glb OUT.glb [rounds] : lets sleeve and shirt share the arm's movement evenly around the armpit, so that cloth neither folds inside out nor tears when an arm goes up.
// Only cloth of Crowd_* near the arm changes. A mark on the mesh (extras.armpit) keeps a second run from doing it twice.
import fs from 'node:fs';import {NodeIO} from '@gltf-transform/core';import {ALL_EXTENSIONS,EXTMeshoptCompression} from '@gltf-transform/extensions';import {MeshoptDecoder,MeshoptEncoder} from 'meshoptimizer';
await MeshoptDecoder.ready;await MeshoptEncoder.ready;const io=new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({'meshopt.decoder':MeshoptDecoder,'meshopt.encoder':MeshoptEncoder});
const [,,from,to,R]=process.argv,ROUNDS=+(R??40);const d=await io.read(from),r=d.getRoot(),buf=r.listBuffers()[0];const smooth=(a,b,x)=>{const t=Math.min(1,Math.max(0,(x-a)/(b-a)));return t*t*(3-2*t)};
const mul=(m,v,w)=>[0,1,2].map(x=>m[x]*v[0]+m[4+x]*v[1]+m[8+x]*v[2]+m[12+x]*w);
const cloth=(u,v)=>v>0.4385||(u>0.4385&&u<0.722&&v>0.366);   // as SHARE in src/actors/cloth.ts, without pockets for cards and wires
let changed=0;
for(const n of r.listNodes()){const me=n.getMesh();if(!me||!/^Crowd_/.test(n.getName())||me.getExtras().armpit)continue;const J=n.getSkin().listJoints().map(j=>j.getName()),at=x=>n.getSkin().listJoints()[J.indexOf(x)].getWorldTranslation();
 for(const p of me.listPrimitives()){if(!/^BODY/.test(p.getMaterial().getName()))continue;
  const P=p.getAttribute('POSITION'),U=p.getAttribute('TEXCOORD_0'),Q=p.getAttribute('JOINTS_0'),W=p.getAttribute('WEIGHTS_0'),c=P.getCount(),I=p.getIndices().getArray(),key=new Map(),id=new Int32Array(c).fill(-1),rep=[],v=[],u=[];
  for(let i=0;i<c;i++){U.getElement(i,u);if(!cloth(u[0],u[1]))continue;P.getElement(i,v);const k=v.map(x=>Math.round(x*2500)).join();if(!key.has(k)){key.set(k,rep.length);rep.push(i)}id[i]=key.get(k)}
  const m=rep.length,B=J.length,near=Array.from({length:m},()=>new Set());for(let t=0;t<I.length;t+=3)for(const [a,b] of [[0,1],[1,2],[2,0]]){const x=id[I[t+a]],y=id[I[t+b]];if(x>=0&&y>=0&&x!==y){near[x].add(y);near[y].add(x)}}
  let w=new Float32Array(m*B),pos=rep.map(i=>P.getElement(i,[]));rep.forEach((i,k)=>{const a=Q.getElement(i,[]),b=W.getElement(i,[]);for(let e=0;e<4;e++)w[k*B+a[e]]+=b[e]});
  // around the armpit: below the shoulder joint and a little inside of it
  const arms=['L','R'].map(x=>{const a=at('upperArm_'+x),b=at('foreArm_'+x),D=[0,1,2].map(i=>b[i]-a[i]),l=Math.hypot(...D),ai=[J.indexOf('upperArm_'+x),J.indexOf('foreArm_'+x),J.indexOf('elbowBend_'+x)],along=q=>[0,1,2].reduce((s,i)=>s+(q[i]-a[i])*D[i]/l,0);let L=0;pos.forEach((q,k)=>{if(Math.sign(q[0])===Math.sign(a[0])&&ai.reduce((s,j)=>s+(j<0?0:w[k*B+j]),0)>0.6)L=Math.max(L,along(q))});return {a,along,L}});
  // The end of the sleeve stays with the arm, or a short one would let go of it.
  const share=pos.map(q=>{let s=0;for(const {a,along,L} of arms){if(Math.sign(q[0])!==Math.sign(a[0]))continue;const g=Math.sign(a[0]),o=[a[0]-g*0.012,a[1]-0.075,a[2]],D=Math.hypot(q[0]-o[0],(q[1]-o[1])*0.8,q[2]-o[2]);s=Math.max(s,(1-smooth(0.065,0.14,D))*(1-smooth(0.62,0.98,along(q)/L)))}return s});
  for(let k=0;k<ROUNDS;k++){const z=w.slice();for(let i=0;i<m;i++){if(!share[i]||!near[i].size)continue;let sum=0;const acc=new Float32Array(B);for(const o of near[i]){const l=1/(0.004+Math.hypot(pos[i][0]-pos[o][0],pos[i][1]-pos[o][1],pos[i][2]-pos[o][2]));sum+=l;for(let b=0;b<B;b++)acc[b]+=l*w[o*B+b]}for(let b=0;b<B;b++)z[i*B+b]=w[i*B+b]*(1-0.6*share[i])+0.6*share[i]*acc[b]/sum}w=z}
  // Straps and lanyards lie on the shirt and take the same change as the cloth right below them.
  const old=new Float32Array(m*B);rep.forEach((i,k)=>{const a=Q.getElement(i,[]),b=W.getElement(i,[]);for(let e=0;e<4;e++)old[k*B+a[e]]+=b[e]});
  const close=[];for(let k=0;k<m;k++)if(share[k]>0)close.push(k);const extra=new Map();
  for(let i=0;i<c;i++){if(id[i]>=0)continue;U.getElement(i,u);if((u[1]<0.4385&&u[1]>0.071&&u[0]<0.4385)||(u[0]>0.4385&&u[0]<0.722&&u[1]<0.28))continue;P.getElement(i,v);let best=-1,D=0.05;for(const k of close){const q=pos[k],l=Math.hypot(q[0]-v[0],q[1]-v[1],q[2]-v[2]);if(l<D){D=l;best=k}}
   if(best<0)continue;const a=Q.getElement(i,[]),b=W.getElement(i,[]),z=new Float32Array(B),g=new Float32Array(B);let sum=0;for(let e=0;e<4;e++)z[a[e]]+=b[e];
   for(const k of close){const q=pos[k],l=(q[0]-v[0])**2+(q[1]-v[1])**2+(q[2]-v[2])**2;if(l>0.0036)continue;const h=Math.exp(-l/0.00035);sum+=h;for(let e=0;e<B;e++)g[e]+=h*(w[k*B+e]-old[k*B+e])}
   for(let e=0;e<B;e++)z[e]=Math.max(0,z[e]+g[e]/sum*(1-smooth(0.028,0.05,D)));
   // A strap near the arm goes where the shirt below it goes, or the shirt comes through it.
   if(u[0]>0.755&&u[0]<0.769&&u[1]>0.05&&u[1]<0.07&&v[1]>0.95&&Math.abs(v[0])>0.05){const y=new Float32Array(B);for(const k of close){const q=pos[k],l=(q[0]-v[0])**2+(q[1]-v[1])**2+(q[2]-v[2])**2;if(l>0.0036)continue;const h=Math.exp(-l/0.00035)/sum;for(let e=0;e<B;e++)y[e]+=h*w[k*B+e]}const f=(1-smooth(0.02,0.045,D))*0.8;for(let e=0;e<B;e++)z[e]=z[e]*(1-f)+y[e]*f}extra.set(i,z)}
  const nq=new Uint8Array(c*4),nw=new Uint8Array(c*4);for(let i=0;i<c;i++){const a=Q.getElement(i,[]),b=W.getElement(i,[]);let k=id[i];if(k>=0&&share[k]>0){const best=[...Array(B).keys()].sort((x,y)=>w[k*B+y]-w[k*B+x]).slice(0,4);for(let e=0;e<4;e++){a[e]=best[e];b[e]=w[k*B+best[e]]}changed++}else if(extra.has(i)){const z=extra.get(i),best=[...Array(B).keys()].sort((x,y)=>z[y]-z[x]).slice(0,4);for(let e=0;e<4;e++){a[e]=best[e];b[e]=z[best[e]]}changed++}const s=b[0]+b[1]+b[2]+b[3];let left=255;for(let e=1;e<4;e++){nw[i*4+e]=Math.round(b[e]/s*255);left-=nw[i*4+e]}nw[i*4]=left;for(let e=0;e<4;e++)nq[i*4+e]=nw[i*4+e]?a[e]:0}
  p.setAttribute('JOINTS_0',d.createAccessor().setType('VEC4').setArray(nq).setBuffer(buf)).setAttribute('WEIGHTS_0',d.createAccessor().setType('VEC4').setArray(nw).setNormalized(true).setBuffer(buf));
  // The straps of a bag sank into the shirt here and there, which looked torn. They lie three millimetres higher now.
  const Co=p.getAttribute('COLOR_0'),Nn=p.getAttribute('NORMAL'),neck=at('neck')[1],V=new Float32Array(c*3),col=[],nn=[];let up=0;for(let i=0;i<c;i++){P.getElement(i,v);U.getElement(i,u);Co?.getElement(i,col);if(Co&&u[0]>0.755&&u[0]<0.769&&u[1]>0.05&&u[1]<0.07&&Math.max(col[0],col[1],col[2])<0.034&&Math.abs(v[0])>0.026&&Math.abs(v[0])<0.205&&v[1]>0.95&&v[1]<neck+0.03&&v[2]>-0.03){Nn.getElement(i,nn);const o=nn[2]>-0.2||nn[1]>0.3?(Math.abs(v[0])>0.07?0.0055:0.003):0;for(let k=0;k<3;k++)v[k]+=nn[k]*o;up++}V.set(v,i*3)}
  if(up>200)p.setAttribute('POSITION',d.createAccessor().setType('VEC3').setArray(V).setBuffer(buf))}
 me.setExtras({...me.getExtras(),armpit:1})}
for(const a of r.listAccessors())if(a.listParents().length<2)a.dispose();
d.createExtension(EXTMeshoptCompression).setRequired(true).setEncoderOptions({method:EXTMeshoptCompression.EncoderMethod.QUANTIZE});await io.write(to,d);console.log(to.split('/').pop(),changed,'points',fs.statSync(from).size,'->',fs.statSync(to).size);
