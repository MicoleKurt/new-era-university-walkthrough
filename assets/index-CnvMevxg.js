import{$ as C,A as ae,B as ct,C as nn,Ct as i,D as a,Dt as o,E as s,Et as c,F as l,G as u,H as d,I as f,J as p,K as m,L as h,M as g,N as _,O as v,Ot as y,P as b,Q as x,R as S,S as e,St as w,T,Tt as E,U as D,V as O,W as ee,X as k,Y as A,Z,_ as M,_t as te,a as ne,at as re,b as ie,bt as t,c as oe,ct as se,d as ce,dt as le,et as ue,f as de,ft as fe,g as N,gt,h as me,ht,i as ge,it,j as ve,k as ye,l as be,lt,m as Se,mt,n as we,nt as P,o as Te,ot,p as et,pt,q as nt,r as _e,rt,s as at,st,tt,u as n,ut,v as xe,vt,w as ft,wt,x as F,xt,y as he,yt,z as _t}from"./three-BXhGr4X3.js";(function(){let e=document.createElement(`link`).relList;if(e&&e.supports&&e.supports(`modulepreload`))return;for(let e of document.querySelectorAll(`link[rel="modulepreload"]`))t(e);new MutationObserver(e=>{for(let n of e)if(n.type===`childList`)for(let e of n.addedNodes)e.tagName===`LINK`&&e.rel===`modulepreload`&&t(e)}).observe(document,{childList:!0,subtree:!0});function t(e){var t;if(e.ep)return;e.ep=!0;let n=(t={},e.integrity&&(t.integrity=e.integrity),e.referrerPolicy&&(t.referrerPolicy=e.referrerPolicy),t.credentials=e.crossOrigin===`use-credentials`?`include`:e.crossOrigin===`anonymous`?`omit`:`same-origin`,t);fetch(e.href,n).catch(()=>{})}})();var dt=.15,pe=.02,bt=(e,t)=>Math.hypot(e.getX(t)-.2647,e.getY(t)-.9307)<.0605;function Ce(e,t){let{position:n,uv:r}=e.attributes;if(!n||!r)return null;let i=new E(1/0,1/0,1/0),a=new E(-1/0,-1/0,-1/0),o=new E;for(let e=0;e<n.count;e++)bt(r,e)&&(o.fromBufferAttribute(n,e),o.x*t<.01||o.z<.08||(i.min(o),a.max(o)));let s=(a.y-i.y)/2;return s>.01&&s<.022?{radius:s,centre:new E((i.x+a.x)/2,(i.y+a.y)/2,a.z-s)}:null}function St(e,{centre:t,radius:n},r){let{position:i,uv:a,_face_a:o}=e.attributes,s=e.index,c=[],l=new E;for(let e=0;s&&e<s.count;e+=3){let r=[s.getX(e),s.getX(e+1),s.getX(e+2)];r.every(e=>!bt(a,e)&&l.fromBufferAttribute(i,e).distanceTo(t)<n*1.7&&l.z>t.z+n*.15)&&c.push(...r)}return(e,s)=>{let l=null,u=1/0;for(let d=0;d<c.length;d+=3)for(let f=0;f<3;f++){let[p,m]=[c[d+f],c[d+(f+1)%3]],[h,g]=[i.getX(p)-t.x-e*n,i.getX(m)-t.x-e*n];if(h*g>0||h===g)continue;let _=h/(h-g),v=(e,t)=>e+(t-e)*_,y=new E(t.x+e*n,v(i.getY(p),i.getY(m)),v(i.getZ(p),i.getZ(m))),b=y.clone().sub(t).divideScalar(n),x=-.085-.06*e*e,S=(b.y-x)*(s?1:-1),C=b.length(),w=S-1.1*C,T=[v(a.getX(p),a.getX(m)),v(a.getY(p),a.getY(m))],D=Math.abs(T[0]-.5)-.067;!s&&T[1]>.2962-(D>0?5:18)*D*D||s&&b.y>r-.42*e*e+.1||S<.01||C<1||C>1.3||w>=u||(u=w,l={at:y,way:[v(o.getX(p),o.getX(m)),v(o.getY(p),o.getY(m))],out:b.normalize(),spot:T})}return l}}function Ct(e,{centre:t,radius:n}){let{position:r,uv:i}=e.attributes,a=e.index,o=1/0;for(let e=0;a&&e<a.count;e+=3){let[s,c,l]=[a.getX(e),a.getX(e+1),a.getX(e+2)];if(!(bt(i,s)||bt(i,c)||bt(i,l)||Math.min(r.getZ(s),r.getZ(c),r.getZ(l))<t.z))for(let[e,i]of[[s,c],[c,l],[l,s]]){let[a,s]=[r.getX(e)-t.x,r.getX(i)-t.x];if(a*s>0||a===s)continue;let c=a/(a-s),l=(r.getY(e)+(r.getY(i)-r.getY(e))*c-t.y)/n,u=r.getZ(e)+(r.getZ(i)-r.getZ(e))*c;l>-.12&&l<o&&u>t.z+n*.75&&(o=l)}}return o<.4?o:dt}function Ee(e,t,n,r){let i=e.findIndex(e=>t(e)>n),[a,o]=i<0?[e[e.length-1],e[e.length-1]]:i===0?[e[0],e[0]]:[e[i-1],e[i]],s=a===o?0:(n-t(a))/(t(o)-t(a));return r.lerpVectors(a.at,o.at,s),a.low+(o.low-a.low)*s}var Tt=e=>e.beside,Et=e=>Math.abs(e.at.x);function en(e){let t=e.userData.lid;if(t!==void 0)return t;let n=[1,-1].map(t=>Ce(e,t)),r=n[0]&&e.index?Ct(e,n[0]):dt;return e.index&&`_face_a`in e.attributes&&n.forEach((t,n)=>t&&function(e,t,n,r){let{position:i,uv:a,_face_a:o}=e.attributes,{centre:s,radius:c}=n,l=St(e,n,r),u=[],d=[],f=(e,t)=>void(e&&t.push({beside:Math.abs(e.spot[0]-.5),low:e.spot[1],at:e.at}));for(let e=-.72;e<=.84;e+=.04)f(l(e*t,!1),u),f(l(e*t,!0),d);let p=[],m=[],h=[],g=new E;for(let e=0;e<i.count;e++){let[n,r,l]=[Math.abs(a.getX(e)-.5),a.getY(e),o.getX(e)];r<.25||r>.3||Math.abs(n-.067)>.045||i.getX(e)*t<.005||(l>-.004?l===0&&r<.2848&&m.push(e):(p.push(e),g.fromBufferAttribute(i,e),l<-.11||g.distanceTo(s)<c*1.05||(r<.278?h.push({beside:n,low:r,at:g.clone()}):d.push({beside:n,low:r,at:g.clone()}))))}if(u.length<12||d.length<12||h.length<3)return;for(let e of d)e.low=Math.min(e.low,.2722+(e.beside>.067?19:17)*(e.beside-.067)**2);for(let e of[u,d,h])e.sort((e,t)=>e.beside-t.beside);h=h.filter((e,t)=>!t||t===h.length-1||e.low<Ee([h[t-1],h[t+1]],Tt,e.beside,g)+.0015),u.sort((e,t)=>Et(e)-Et(t));let _=u.map((e,t)=>{let n=u.slice(Math.max(0,t-5),t+6),r=new E,i=0;for(let e of n){let n=1-Math.abs(Et(e)-Et(u[t]))/(c*.26);n<=0||(r.addScaledVector(e.at,n),i+=n)}return{...u[t],at:r.divideScalar(i).setX(u[t].at.x)}}),[v,y,b]=[new E,new E,new E];for(let e of p){g.fromBufferAttribute(i,e);let t=Math.abs(a.getX(e)-.5),[n,r]=[Ee(h,Tt,t,v),Ee(d,Tt,t,b)],l=(a.getY(e)-n)/Math.max(.002,r-n);if(l>.62&&(l=Math.max(1,l)),g.z>s.z+c*.35&&l>.05){Ee(h,Et,Math.abs(g.x),v),Ee(_,Et,Math.abs(g.x),y),y.y-=c*.012;let t=Math.min(1,l),n=v.y+(y.y-v.y)*t,r=v.distanceTo(s)*(1-t)+(y.distanceTo(s)+c*.045)*t,i=s.z+Math.sqrt(Math.max(0,r*r-(n-s.y)**2-(g.x-s.x)**2))+(l>1.08?Math.min(0,g.z-b.z):0),a=Math.max(0,1-Math.max(0,Et(u[0])-Math.abs(g.x),Math.abs(g.x)-Et(u[u.length-1]))/(c*.12));o.setX(e,Math.max(-1,Math.min(-.002,o.getX(e)*(1-a)+(n-g.y)/pe*a))),o.setY(e,Math.max(-1,Math.min(1,o.getY(e)*(1-a)+(i-g.z)/pe*a)))}o.setZ(e,Math.max(.001,Math.min(.9,l/2)))}for(let e of m){let t=Math.abs(a.getX(e)-.5),n=Ee(h,Tt,t,v),r=(a.getY(e)-n)/Math.max(.004,Ee(d,Tt,t,b)-n);o.setX(e,-1e-4),o.setZ(e,r>-.02?.15:Math.max(-.5,r/2))}o.needsUpdate=!0}(e,n?-1:1,t,r)),e.userData.lid=r,r}var tn=`vec2( 0.2647, 0.9307 )`,r=`0.0430`,rn=`vec2( 0.125, 0.99216 )`,an=.225,on=e=>Math.min(.28,Math.max(0,(an-e)/.43)),sn=`
varying vec4 vGaze; // turned to the left, up, lid, side
varying vec4 vEyeX; // last: where on the upper lid: 0 in its fold, 1 at its edge, below 0 above it
varying vec3 vEyeY;
uniform float uEyeWiden;
/** Where the lid is for an eye that looks up or down by \`y\`, and for a blink. */
float eyeLid( float y, float blink ) { return mix( ( y < 0.0 ? - y * 1.25 : - y * 1.1 ) - uEyeWiden, 1.04, blink ); }
/** Shut in 80 ms, open again in 170. Some blinks come in pairs, and some lids go only half the way. */
float eyeShut( float at ) { return smoothstep( 0.0, 0.08, at ) * ( 1.0 - smoothstep( 0.11, 0.28, at ) ); }
float faceBlink( float seed, float t ) {
  float span = 2.4 + 2.6 * faceHash( seed + 0.7 ), n = floor( t / span + seed ), at = fract( t / span + seed ) * span - span * 0.7 * faceHash( n + seed * 31.0 );
  float kind = faceHash( n * 1.7 + seed );
  return max( eyeShut( at ) * ( kind > 0.80 ? 0.50 : 1.0 ), step( kind, 0.14 ) * eyeShut( at - 0.36 ) );
}
/** Where an eye rests while nobody is looked at: a jump, then still. To the left and up, in radians. */
vec2 eyeWander( float n, float seed ) {
  vec2 to = vec2( faceHash( n + seed ), faceHash( n + seed + 5.0 ) ) - 0.5;
  return vec2( to.x * 0.46, to.y * 0.20 - 0.05 ) * step( 0.3, faceHash( n * 3.0 + seed ) );
}
/** The ways of an eye, for a place on the head whose x, y and z axes are \`turn\` in the world. */
vec3 eyeLook( mat3 turn, vec3 eye, float side, float seed, float t, float talks ) {
  // People look at somebody for a few seconds, then away. Who talks looks away more.
  float span = 2.3 + 2.2 * faceHash( seed + 1.9 ), beat = t / span + seed * 7.0, n = floor( beat ), since = ( beat - n ) * span;
  vec3 to = ( cameraPosition - eye ) * turn;
  float far = length( to );
  vec2 you = vec2( atan( to.x, to.z ), atan( to.y, length( to.xz ) ) );
  float can = step( 0.0, to.z ) * ( 1.0 - smoothstep( 0.40, 0.56, abs( you.x ) ) ) * ( 1.0 - smoothstep( 0.30, 0.42, abs( you.y ) ) ) * ( 1.0 - smoothstep( 7.0, 10.0, far ) );
  float often = mix( 0.80, 0.66, smoothstep( 2.0, 4.5, far ) ) - 0.20 * talks;
  float now = step( faceHash( n * 2.3 + seed + 8.0 ), often ), past = step( faceHash( ( n - 1.0 ) * 2.3 + seed + 8.0 ), often );
  float jump = smoothstep( 0.0, 0.055, since );
  // Even a steady look moves a little: from one eye of the other to the mouth and back, two or three times a second.
  float m = floor( t * 2.3 + seed * 3.0 );
  vec2 tiny = ( vec2( faceHash( m + seed + 2.0 ), faceHash( m + seed + 4.0 ) ) - 0.5 ) * vec2( 0.030, 0.022 );
  float w = floor( t * 0.9 + seed * 5.0 );
  vec2 idle = mix( eyeWander( w - 1.0, seed ), eyeWander( w, seed ), smoothstep( 0.0, 0.06, fract( t * 0.9 + seed * 5.0 ) / 0.9 ) );
  vec2 look = mix( idle, you, mix( past, now, jump ) * can ) + tiny;
  // A long jump of the eyes often brings a blink along.
  float along = abs( now - past ) * can * step( faceHash( n + seed + 6.0 ), 0.55 ) * eyeShut( since + 0.02 );
  look = clamp( look, vec2( -0.56, -0.40 ), vec2( 0.56, 0.32 ) );
  // The painted middle looks outwards already. These balls are larger than real ones, so straight ahead would look like a squint: only part of
  // it is taken back. It also lies a little high between the lids, and who looks up lifts the head more than the eyes.
  return vec3( look.x - side * 0.075, look.y * ( look.y > 0.0 ? 0.5 : 1.0 ) - 0.06, max( faceBlink( seed, t ), along ) );
}
`,cn=`
#ifdef USE_MAP
{
  vec2 eyeAt = ( vMapUv - ${tn} ) / ${r};
  float eyeBend = length( eyeAt );
  if ( eyeBend < 0.0605 / ${r} ) {
    eyeHere = true;
    eyeFrame[ 0 ] = normalize( vEyeX.xyz );
    eyeFrame[ 1 ] = normalize( vEyeY );
    eyeFrame[ 2 ] = cross( eyeFrame[ 0 ], eyeFrame[ 1 ] );
    eyeDot = vec3( vec2( eyeAt.x, - eyeAt.y ) * ( sin( eyeBend ) / max( eyeBend, 1e-4 ) ), cos( eyeBend ) );
    // Into the frame of the eye that has turned.
    vec2 s = sin( vGaze.xy ), c = cos( vGaze.xy );
    mat3 turned = mat3( c.x, 0.0, - s.x, - s.x * s.y, c.y, - c.x * s.y, s.x * c.y, s.y, c.x * c.y );
    vec3 q = eyeDot * turned, see = ( normalize( vViewPosition ) * eyeFrame ) * turned;
    float fine = clamp( 0.7 * length( fwidth( q.xy ) ), 0.0, 0.3 );
    const float LIMBUS = 0.345;
    float rim = length( q.xy ) / LIMBUS, wide = fine / LIMBUS;

    // The edges of the lids, as they are on all heads: see ap.py in the notes of this part.
    float lidNow = vGaze.z;
    eyeLow = -0.305 + 0.29 * eyeDot.x * eyeDot.x;
    eyeTop = mix( uEyeLid - 0.42 * eyeDot.x * eyeDot.x, eyeLow, lidNow );

    // White: never white. Warm towards the corners, with a few fine veins, blueish next to the iris.
    float inner = - eyeDot.x * vGaze.w, corner = smoothstep( 0.30, 0.78, abs( eyeDot.x ) );
    vec3 white = mix( vec3( 0.31, 0.270, 0.238 ), vec3( 0.31, 0.190, 0.155 ), 0.65 * corner + 0.25 * smoothstep( 0.45, 0.75, inner ) );
    vec2 run = vec2( atan( q.y, abs( q.x ) + 0.02 ) * 5.0, rim * 1.6 );
    float vein = abs( skinGrain( run * vec2( 2.6, 1.0 ) + 3.0 * skinGrain( run * 1.7 + 4.0 * vGaze.w ) + 20.0 * vGaze.w + 40.0 ) - 0.5 );
    white *= 1.0 - vec3( 0.03, 0.20, 0.21 ) * ( 1.0 - smoothstep( 0.0, 0.075 + 2.0 * fine, vein ) ) * smoothstep( 1.05, 1.9, rim ) * ( 1.0 - smoothstep( 0.02, 0.10, fine ) );
    white *= 1.0 - 0.10 * ( skinGrain( q.xy * 9.0 + 7.0 ) - 0.5 );
    // Where an eye is a few pixels wide it is calm: no veins, no bright white, and hardly a light in it, see EYE_DIRECT.
    eyeFar = smoothstep( 0.05, 0.16, fine );
    white *= 1.0 - 0.10 * eyeFar;

    // Iris: a disc behind the window of the eye. Light bends at the window, so the disc moves below it when the eye is seen from the side.
    vec3 bulge = normalize( vec3( q.xy, max( q.z - 0.58, 0.05 ) ) );
    vec3 into = refract( - see, bulge, 0.749 );
    float deep = ( sqrt( max( 1.0 - dot( q.xy, q.xy ), 0.0 ) ) + 0.045 * ( 1.0 - min( rim * rim, 1.0 ) ) ) - 0.885;
    vec2 disc = ( q.xy + into.xy * clamp( deep / max( - into.z, 0.35 ), 0.0, 0.3 ) ) / ( LIMBUS * 0.97 );
    float k = length( disc );
    vec2 ray = disc / max( k, 1e-3 );
    float near = 1.0 - smoothstep( 0.03, 0.11, wide );
    float fibre = mix( 0.5, skinGrain( ray * 13.0 + 31.0 ) * 0.6 + 0.4 * skinGrain( ray * 27.0 + vec2( k * 2.5, 9.0 ) + 50.0 ), near );
    vec3 iris = mix( vec3( 0.035, 0.0172, 0.0092 ), vec3( 0.0185, 0.0096, 0.0056 ), smoothstep( 0.38, 0.72, k + 0.14 * ( fibre - 0.5 ) ) );
    iris *= 0.55 + 0.9 * fibre;
    iris *= 1.0 - 0.72 * smoothstep( 0.70, 1.0, k ); // the dark ring around it
    iris *= 1.0 - 0.95 * ( 1.0 - smoothstep( 0.31 - wide, 0.35 + wide, k ) );
    eyeIris = 1.0 - smoothstep( 0.95 - 0.5 * wide, 1.09 + 0.8 * wide, rim );
    vec3 colour = mix( white * ( 1.0 - 0.42 * ( 1.0 - smoothstep( 1.0, 1.28, rim ) ) ), iris, eyeIris );

    // Little light reaches the ball below the lids and in the corners. The soft red corner next to the nose belongs to neither.
    float under = max( eyeTop - eyeDot.y, 0.0 ), over = max( eyeDot.y - eyeLow, 0.0 );
    eyeOpen = ( 1.0 - 0.72 * exp( - under / 0.085 ) ) * ( 1.0 - 0.38 * exp( - over / 0.045 ) ) * ( 1.0 - 0.50 * smoothstep( 0.42, 0.80, abs( eyeDot.x ) ) );
    diffuseColor.rgb = diffuse * colour;

    // Tears: the window stands out of the ball, and a seam of water lies along the lower lid.
    vec3 wet = normalize( mix( q, bulge, 1.0 - smoothstep( 0.80, 1.12, rim ) ) );
    wet = turned * wet;
    wet.y += 0.6 * ( 1.0 - smoothstep( 0.0, 0.045, over ) );
    eyeShine = normalize( wet );
    // The disc is a shallow bowl: light from the left falls on its right half.
    eyeDeep = normalize( mix( eyeDot, turned * vec3( - disc * 0.45, 1.0 ), eyeIris ) );
  } else if ( vMapUv.y > 0.25 && vMapUv.y < 0.31 && abs( vMapUv.x - 0.5 ) < 0.115 ) {
    // A lid that comes down unrolls skin from its fold that no picture shows. It gets the fine skin from below the eye, as large as skin is:
    // a little browner, darker towards both corners and in the fold, and dark along the edge, where the lashes stand.
    float side = vMapUv.x - 0.5, across = ( abs( side ) - 0.0670 ) / 0.0285, middle = 1.0 - smoothstep( 1.05, 1.40, abs( across ) );
    float ends = smoothstep( 0.60, 0.92, abs( across ) ), beside = abs( side ) - 0.0670;
    // Above the fold nothing is stretched, so the picture tells where it is. Below it the place on the lid does.
    float fold = vMapUv.y - 0.2667 - ( beside > 0.0 ? 13.0 : 9.0 ) * beside * beside;
    float place = clamp( vEyeX.w, 0.0, 1.0 ), down = smoothstep( 0.03, 0.40, vGaze.z ) * middle;
    float pulled = smoothstep( -0.0042, 0.0004, fold ) * mix( 1.0, smoothstep( -0.7, 0.0, vEyeX.w ), smoothstep( 0.0005, 0.0040, fold ) ) * down;
    // The skin above the fold and beside the corners is drawn along, and would face the ceiling in a pale ridge.
    eyeDrawn = max( pulled, smoothstep( 0.03, 0.40, vGaze.z ) * smoothstep( -0.0130, -0.0060, fold ) * ( 1.0 - smoothstep( 0.0, 0.0060, vMapUv.y - 0.2960 ) ) * ( 1.0 - smoothstep( 0.95, 1.30, abs( across ) ) ) );
    if ( pulled > 0.0 ) {
      float size = float( textureSize( map, 0 ).x ), tall = mix( 0.0060, 0.0190, clamp( vGaze.z, 0.0, 1.0 ) );
      vec2 from = vec2( vMapUv.x, 0.3035 + place * tall );
      vec3 bare = textureLod( map, from, max( 0.0, log2( size * length( vec2( dFdx( side ), dFdy( side ) ) ) ) ) ).rgb / max( textureLod( map, from, log2( size ) - 7.0 ).rgb, vec3( 0.01 ) );
      // Its tone goes from the one above the fold to the one below the eye.
      vec3 tone = textureLod( map, vec2( 0.5 + sign( side ) * ( 0.0670 + 0.020 * across ), 0.3165 ), log2( size ) - 6.0 ).rgb * vec3( 0.985, 0.950, 0.940 );
      vec3 above = clamp( textureLod( map, vec2( vMapUv.x, min( vMapUv.y, 0.2625 + 0.010 * across * across ) ), log2( size ) - 7.0 ).rgb, tone * 0.84, tone * 1.10 );
      bare *= mix( above, tone, 0.15 + 0.60 * smoothstep( 0.0, 0.90, place ) );
      bare *= ( 1.0 - 0.09 * smoothstep( 0.35, 1.0, abs( across ) ) ) * ( 1.0 - 0.06 * smoothstep( 0.55, 0.95, place ) );
      bare *= 1.0 + 0.10 * ( skinGrain( vec2( across * 9.0, place * 23.0 + across * across * 3.0 ) ) - 0.5 );
      // The fold is a soft shade that runs out towards the corners.
      bare *= 1.0 - vec3( 0.09, 0.115, 0.12 ) * exp( - pow2( ( place - 0.06 ) / 0.19 ) ) * ( 1.0 - smoothstep( 0.35, 0.85, abs( across ) ) );
      // Roots of the lashes, close to each other.
      bare = mix( bare, vec3( 0.011, 0.0075, 0.006 ), 0.80 * ( 1.0 - smoothstep( 0.45, 1.0, abs( across ) ) * 0.85 ) * ( 1.0 - ends ) * smoothstep( 0.80, 0.99, place + 0.10 * ( skinGrain( vec2( across * 34.0, 3.0 ) ) - 0.5 ) ) );
      diffuseColor.rgb = mix( diffuseColor.rgb, diffuse * bare, pulled );
    }
    eyeShut = 0.85 * smoothstep( -0.10, 0.70, place ) * down * ( 1.0 - smoothstep( 0.90, 0.98, place ) );
    // The edge of the lower lid is bare, moist and a little red.
    float along = abs( vMapUv.x - 0.5 ) - 0.0755;
    eyeMoist = ( 1.0 - smoothstep( 0.0007, 0.0016, abs( vMapUv.y - 0.2940 + 10.0 * along * along ) ) ) * ( 1.0 - smoothstep( 0.020, 0.030, abs( along ) ) );
    eyeRim = ( 1.0 - smoothstep( 0.0020, 0.0050, abs( vMapUv.y - 0.2940 + 10.0 * along * along ) ) ) * ( 1.0 - smoothstep( 0.024, 0.036, abs( along ) ) );
    // Where the two lids meet is the dark line of a closed eye.
    diffuseColor.rgb *= mix( vec3( 1.0 ), mix( vec3( 1.0, 0.84, 0.82 ), vec3( 0.30, 0.235, 0.22 ), smoothstep( 0.72, 0.98, vGaze.z ) ), eyeMoist );
    // No water shows between lids that close. It left light dots beside the outer corner.
    eyeMoist *= 1.0 - smoothstep( 0.20, 0.55, vGaze.z );
    eyeFrame = mat3( normalize( vEyeX.xyz + vec3( 1e-4, 0.0, 0.0 ) ), normalize( vEyeY + vec3( 0.0, 1e-4, 0.0 ) ), vec3( 0.0 ) );
    eyeFrame[ 2 ] = normalize( cross( eyeFrame[ 0 ], eyeFrame[ 1 ] ) );
    // A lid that is down lies on the ball and is as round.
    vec2 on = vec2( vGaze.w * ( abs( vMapUv.x - 0.5 ) - 0.0663 ) / 0.0345, mix( 0.42, mix( uEyeLid, -0.305, vGaze.z ), place ) );
    eyeShine = vec3( on, sqrt( max( 1.0 - dot( on, on ), 0.04 ) ) );
  }
}
#endif`,I=e=>e.isMesh===!0,ln=e=>e.isMeshStandardMaterial===!0;function un(e,t){for(let n=e;n;n=n.parent)if(t.test(n.name))return!0;return!1}function dn(e,t){for(let n=e;n;n=n.parent)if(n.name.startsWith(`${t}_`)||n.name.startsWith(`${t}@`))return!0;return!1}var L=e=>Array.isArray(e.material)?e.material:[e.material];function fn(e){let t=new Set;return e.traverse(e=>{if(I(e))for(let n of L(e))t.add(n)}),t}function pn(e){for(let t of Object.values(e))t?.isTexture===!0&&t.dispose();e.dispose()}function mn(e){e.traverse(e=>{I(e)&&(e.geometry.dispose(),L(e).forEach(pn))})}var hn=class{looks=new Map;material;constructor({scene:e}){e.updateMatrixWorld(!0),e.traverse(e=>{let t=/^Hair_([a-z]+\d+)$/.exec(e.name);t&&I(e)&&this.looks.set(t[1],function(e,t){let n=e.geometry.getAttribute(`position`),r=new Float32Array(n.count*3);for(let e=0;e<n.count;e++)r.set([n.getX(e),n.getY(e),n.getZ(e)],e*3);e.geometry.setAttribute(`position`,new N(r,3)),e.geometry.getAttribute(`position`).applyMatrix4(e.matrixWorld);let{rows:i=``}=e.userData;return e.geometry.setIndex(new N(vn(i,n.count,function(e,t,n){let r=new Set,i=-1/0;for(let e=1;e<n.length;e+=3)i=Math.max(i,n[e]);let a=0;return[...t].forEach((t,o)=>{let s=2*parseInt(t,36),c=e=>Array.from({length:s},(t,r)=>n[(a+r)*3+e]).reduce((e,t)=>e+t,0)/s;_n(e,s/2,i-c(1),c(2))&&r.add(o),a+=s}),r}(t,i,e.geometry.getAttribute(`position`).array)),1)),e.geometry.setAttribute(`strand`,new N(function(e,t){let n=new Int8Array(t.length),r=0;for(let i of e){let e=parseInt(i,36);for(let i of[!0,!1]){let a=t=>3*(i?r+t:r+2*e-1-t);for(let r=0;r<e;r++){let[i,o]=[a(Math.max(0,r-1)),a(Math.min(e-1,r+1))],s=[0,1,2].map(e=>t[o+e]-t[i+e]),c=Math.hypot(...s)||1;s.forEach((e,t)=>n[a(r)+t]=Math.round(e/c*127))}}r+=2*e}return n}(i,e.geometry.getAttribute(`position`).array),3,!0)),e}(e,t[1]))});let[t]=this.looks.values();if(!t)throw Error(`There is no hair in this file.`);this.material=L(t)[0];let{map:n}=this.material;n&&(n.anisotropy=4),rr(this.material)}on(e,t){let n=this.looks.get(e);if(!n)return null;let{bones:r=[]}=n.userData,{bones:i}=t.skeleton,a=r.map(e=>Math.max(0,i.findIndex(t=>t.name===e))),o=function(e){let t=new e.constructor;t.setIndex(e.index);for(let[n,r]of Object.entries(e.attributes))t.setAttribute(n,r);return t}(n.geometry),s=o.getAttribute(`skinIndex`),c=new Uint8Array(s.count*4);for(let e=0;e<s.count;e++)for(let t=0;t<4;t++)c[e*4+t]=a[s.getComponent(e,t)]??0;o.setAttribute(`skinIndex`,new N(c,4));let l=t.clone(!1);return l.name=n.name,l.geometry=o,l.material=this.material,l.castShadow=!1,l.receiveShadow=!0,l.frustumCulled=!1,l}dispose(){for(let{geometry:e}of this.looks.values())e.dispose();this.material.dispose()}},gn=new Set([`m1`,`m2`,`m3`,`m5`,`m6`]),_n=(e,t,n,r)=>gn.has(e)&&t<=3&&n>.112&&r>.045||e===`f1`&&t<=5&&n>.235&&r>.018;function vn(e,t,n=new Set){let r=[],i=0,a=0;for(let t of e){let e=parseInt(t,36),o=i+2*e-1;if(!n.has(a++))for(let t=0;t<e-1;t++)r.push(i+t,i+t+1,o-t,o-t,i+t+1,o-t-1);i+=2*e}if(i!==t)throw Error(`The cards of the hair do not fit its points.`);return new Uint16Array(r)}var yn=/^HAIR_STRANDS/,bn=e=>yn.test(e.name),xn=`diffuseColor.rgb = diffuseColor.rgb * vec3( 1.22, 1.09, 0.98 ) + vec3( 0.0056, 0.0042, 0.0034 );`,Sn=`
{
  const vec3 LUMA = vec3( 0.2126, 0.7152, 0.0722 );
  reflectedLight.directDiffuse = mix( reflectedLight.directDiffuse, dot( reflectedLight.directDiffuse, LUMA ) * vec3( 1.30, 0.96, 0.74 ), 0.80 );
#if NUM_DIR_LIGHTS > 0
  // Below lamps black hair stays black. Only its shine is warm.
  reflectedLight.directDiffuse *= mix( 0.50, 1.0, smoothstep( 0.3, 1.2, directionalLights[ 0 ].color.r ) );
#endif
  // Locks lie at different heights, so some get less light than their neighbours.
  reflectedLight.directDiffuse *= 0.55 + 0.60 * smoothstep( 0.20, 1.0, strandLight );
  reflectedLight.directSpecular = mix( reflectedLight.directSpecular, dot( reflectedLight.directSpecular, LUMA ) * vec3( 1.14, 0.98, 0.84 ), 0.65 ) * 0.8;
#if NUM_DIR_LIGHTS > 0
  reflectedLight.directSpecular *= mix( 0.65, 1.0, smoothstep( 0.3, 1.2, directionalLights[ 0 ].color.r ) );
#endif
  vec3 up = viewMatrix[ 1 ].xyz;
  // As on skin: the camera opens up in the shade, see skin.ts.
  reflectedLight.indirectDiffuse *= 1.2 + 1.2 * skinCover;
  float open = dot( reflectedLight.indirectDiffuse, LUMA ) / max( dot( diffuseColor.rgb, LUMA ), 0.002 );
  float across = dot( normalize( strandWay + normal * 0.12 ), normalize( up + 0.9 * normalize( vViewPosition ) ) );
  float band = pow( max( 0.0, 1.0 - across * across ), 5.0 ) * saturate( 0.45 + 0.55 * dot( normal, up ) );
  reflectedLight.indirectDiffuse = mix( reflectedLight.indirectDiffuse, dot( reflectedLight.indirectDiffuse, LUMA ) * vec3( 1.18, 0.98, 0.84 ), 0.75 );
  reflectedLight.indirectSpecular = mix( reflectedLight.indirectSpecular, dot( reflectedLight.indirectSpecular, LUMA ) * vec3( 1.05, 1.0, 0.94 ), 0.8 );
  reflectedLight.indirectSpecular += open * ( 0.35 + 0.65 * smoothstep( 0.25, 1.05, strandLight ) ) * ( 0.0022 + 0.021 * band ) * vec3( 1.03, 1.0, 0.97 );
}`,Cn=`
vec3 strandWay = vec3( 0.0, - 1.0, 0.0 );
float strandLight = 0.5;
vec3 strandShine( const in vec3 halfway, const in vec3 tint, const in vec3 normal ) {
  // Two rings: what the outside of a hair mirrors, and further towards the tips what has been through it.
  float a = dot( normalize( strandWay - normal * 0.10 ), halfway ), b = dot( normalize( strandWay + normal * 0.16 ), halfway );
  // Broad and soft: washed hair has one band of light that all strands share, not a spark on each lock.
  float streak = smoothstep( 0.25, 1.05, strandLight );
  return ( 0.34 + 0.66 * streak ) * ( vec3( 0.019, 0.0178, 0.0165 ) * pow( max( 0.0, 1.0 - a * a ), 20.0 ) + min( tint, vec3( 0.021, 0.0165, 0.0135 ) ) * 1.35 * pow( max( 0.0, 1.0 - b * b ), 9.0 ) );
}
void RE_Direct_Strands( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  float facing = dot( geometryNormal, directLight.direction ), along = dot( strandWay, directLight.direction );
  float round = sqrt( max( 0.0, 1.0 - along * along ) ), lit = saturate( ( facing + 0.30 ) / 1.30 );
  reflectedLight.directDiffuse += directLight.color * BRDF_Lambert( material.diffuseColor ) * mix( saturate( facing ), round * lit, 0.6 );
  // The sun behind thin ends comes through them, brown.
  reflectedLight.directDiffuse += directLight.color * material.diffuseColor * vec3( 1.15, 1.0, 0.85 ) * 0.4 * pow( saturate( - dot( geometryViewDir, directLight.direction ) ), 3.0 ) * round;
  reflectedLight.directSpecular += directLight.color * lit * round * strandShine( normalize( directLight.direction + geometryViewDir ), material.diffuseColor, geometryNormal );
}
`,wn=`#include <lights_physical_pars_fragment>${Cn}
#undef RE_Direct
#define RE_Direct RE_Direct_Strands`,Tn=`
attribute vec3 strand;
varying vec3 vStrand;
`,En=`#include <defaultnormal_vertex>
{
  vec3 way = strand;
#ifdef CROWD_POSES
  way = mat3( pose ) * ( mannerSpin * way );
#elif defined( USE_SKINNING )
  way = ( skinMatrix * vec4( way, 0.0 ) ).xyz;
#endif
#ifdef USE_INSTANCING
  way = mat3( instanceMatrix ) * way;
#endif
  vStrand = mat3( modelViewMatrix ) * way;
}`,er=`#include <normal_fragment_begin>
#ifdef DOUBLE_SIDED
  normal *= faceDirection; // Both sides of a card belong to the outside of the head.
#endif
strandWay = normalize( vStrand + vec3( 0.0, - 1e-4, 0.0 ) );`,tr=`
float blurred = 0.0;
{
  // Further away the picture mixes strands with the gaps between them. They get thicker there, or the hair would thin out.
  vec2 size = vec2( textureSize( map, 0 ) );
  vec2 dx = dFdx( vMapUv * size ), dy = dFdy( vMapUv * size );
  float level = max( 0.0, 0.5 * log2( max( dot( dx, dx ), dot( dy, dy ) ) ) );
  // From here on a strand is thinner than a pixel. It covers a part of it then, and is no black dot.
  blurred = smoothstep( 0.2, 1.8, level );
  diffuseColor.a *= 1.0 + 0.16 * min( level, 4.0 );
}
// Roots are never seen side by side in a row: on the skin before the hair line they were dark crumbs.
diffuseColor.a *= smoothstep( 0.0, 0.16, vMapUv.y );
#ifdef ALPHA_TO_COVERAGE
  diffuseColor.a = mix( clamp( ( diffuseColor.a - 0.36 ) / max( fwidth( diffuseColor.a ), 0.0001 ) + 0.5, 0.0, 1.0 ), smoothstep( 0.26, 0.98, diffuseColor.a ), blurred );
  if ( diffuseColor.a < 0.125 ) discard;
#else
  #include <alphatest_fragment>
#endif`;function nr(e){e.alphaToCoverage=!0,e.blending=5,e.blendSrc=201,e.blendDst=200,e.blendSrcAlpha=200,e.blendDstAlpha=201}function rr(e){nr(e),e.onBeforeCompile=e=>{e.vertexShader=Tn+e.vertexShader.replace(`#include <defaultnormal_vertex>`,En).replace(`#include <color_vertex>`,`#include <color_vertex>
#ifdef USE_COLOR
vColor.rgb *= vColor.rgb;
#endif`),e.fragmentShader=`#define SKIN_COVER
float skinCover = 0.0;
varying vec3 vStrand;
${e.fragmentShader}`.replace(`#include <lights_physical_pars_fragment>`,wn).replace(`#include <map_fragment>`,`#include <map_fragment>
strandLight = texture2D( map, vMapUv ).r * 1.6;`).replace(`#include <color_fragment>`,`#include <color_fragment>
${xn}`).replace(`#include <alphatest_fragment>`,tr).replace(`#include <normal_fragment_begin>`,er).replace(`#include <aomap_fragment>`,`#include <aomap_fragment>
reflectedLight.indirectSpecular *= 0.24 + 0.36 * strandLight;`+Sn)},e.customProgramCacheKey=()=>`strands`}var ir={value:1},ar=256,or={value:null},sr=()=>(or.value??=function(){let e=(e,t,n,r)=>{let i=Math.sin((e%n+n)%n*127.1+(t%n+n)%n*311.7+r*74.7)*43758.5453;return i-Math.floor(i)},t=(e,t,n,r,i)=>{let[a,o]=[e*n,t*r],[s,c]=[Math.floor(a),Math.floor(o)],[l,u]=[a-s,o-c].map(e=>e*e*(3-2*e)),d=(e,t)=>{let a=Math.sin((e%n+n)%n*127.1+(t%r+r)%r*311.7+i*74.7)*43758.5453;return a-Math.floor(a)};return(d(s,c)*(1-l)+d(s+1,c)*l)*(1-u)+(d(s,c+1)*(1-l)+d(s+1,c+1)*l)*u},n=new Uint8Array(ar*ar*4);for(let r=0;r<ar;r++)for(let i=0;i<ar;i++){let[a,o]=[i/ar,r/ar],[s,c]=[a*34,o*34],l=9,u=9,d=0;for(let t=-1;t<=1;t++)for(let n=-1;n<=1;n++){let[r,i]=[Math.floor(s)+n,Math.floor(c)+t],a=Math.hypot(r+.15+.7*e(r,i,34,1)-s,i+.15+.7*e(r,i,34,2)-c);a<l?(u=l,l=a,d=e(r,i,34,3)):a<u&&(u=a)}let f=Math.exp(-((l/.24)**2))*(.25+.75*d*d),p=Math.exp(-(((u-l)/.1)**2)),m=.6-.52*f-.13*p+.12*(t(a,o,90,90,4)-.5),h=(e,n,r)=>{let i=e+.03*(t(e,n,5,6,r)-.5),a=.6*t(i,n,26,5,r+1)+.4*t(i,n,54,9,r+2);return Math.min(1,Math.max(0,(a-.2)*1.7))},g=.28*t(a,o,4,4,11)+.24*t(a,o,9,9,12)+.24*t(a,o,23,23,13)+.24*t(a,o,53,53,14);[m,h(a,o,5),h(o,a,8),(g-.5)*2.1+.5].forEach((e,t)=>n[(r*ar+i)*4+t]=Math.round(Math.min(1,Math.max(0,e))*255))}let r=new ft(n,ar,ar,ot);return r.name=`skin-detail`,r.colorSpace=``,r.wrapS=r.wrapT=pt,r.magFilter=ct,r.minFilter=O,r.generateMipmaps=!0,r.needsUpdate=!0,r}(),{tSkin:or,uSkinFine:ir}),cr=`
uniform sampler2D tSkin;
#define SKIN_COVER
uniform float uSkinFine;
/** 1 in a room or deep below a roof, 0 under the open sky. Set where the light of the place is known, see baked-light.ts. */
float skinCover = 0.0;
/** What blood added to the paint. */
vec3 skinFlush = vec3( 1.0 );
/** How far the skin faces the camera. */
float skinAhead = 1.0;
/** 1 where the sun stands behind the person: the camera opens up for the face. Set by the light of the sun. */
float skinBehind = 0.0;
/** 1 when there is no sun in the sky: lamps are yellow, and a camera at night shows neither that nor the red of cheeks in full. */
float skinNight = 0.0;
/** To which side of the camera the sun is. Nothing if there is none. */
vec3 skinSun = vec3( 0.0 );
/** Oil lies in patches, so a shine is never one clean streak. */
float skinGloss = 1.0;
/** How far this point is skin, how oily, how thin (ears, the wings of a nose), lips, pores, and the height of the skin in metres. */
float skinShare = 0.0, skinOil = 0.0, skinThin = 0.0, lipShare = 0.0, skinPit = 0.0, skinHeight = 0.0;
/** The shape without pores and folds. Red light comes out so far from where it went in that it knows only this one. */
vec3 skinSoft = vec3( 0.0, 0.0, 1.0 );
/** Paints skin. \`at\`: place on the skin in metres. \`zone\`: oil, blood, size of the pores, lines of a forehead. Needs the width of a pixel from outside, where no branch is. */
vec3 skinPaint( vec3 paint, vec2 at, vec2 dx, vec2 dy, vec4 zone, inout float rough ) {
  // In the sun a phone shows skin a little paler than its paint.
  paint = mix( vec3( dot( paint, vec3( 0.2126, 0.7152, 0.0722 ) ) ), paint, 0.90 ) * 0.95;
  // The sun burns fair skin out long before it does so in a photograph.
  float seen = dot( paint, vec3( 0.2126, 0.7152, 0.0722 ) );
  paint *= 1.0 - 0.28 * smoothstep( 0.18, 0.40, seen );
  // The photographs hold grey and olive patches around the mouth and along the jaw, which shade turns to mud. Skin is never paler in colour than this.
  float redness = paint.r / max( seen, 0.004 );
  paint = mix( paint, dot( paint, vec3( 0.2126, 0.7152, 0.0722 ) ) * vec3( 1.50, 0.895, 0.57 ), 0.80 * ( 1.0 - smoothstep( 1.34, 1.56, redness ) ) * ( 1.0 - lipShare ) );
  float pixel = max( length( dx ), length( dy ) );
  float wide = 1.0 - smoothstep( 0.004, 0.012, pixel );
  if ( wide <= 0.0 ) return paint;
  vec4 far = textureLod( tSkin, at / 0.17, log2( pixel * ${(ar/.17).toFixed(1)} ) - 0.5 ) - vec4( 0.5 );
  float blood = far.a * ( 0.75 + zone.y ) * ( 1.0 - 0.5 * lipShare ), spots = far.r * ( 1.0 - lipShare ) * clamp( 0.55 + 2.2 * far.a, 0.15, 1.2 );
  // Blood takes green and blue out of the light, hardly any red. Spots are the brown of the skin itself.
  skinFlush *= 1.0 + wide * vec3( 0.060, -0.190, -0.165 ) * blood;
  paint *= 1.0 + wide * ( vec3( 0.060, -0.190, -0.165 ) * blood + vec3( 0.24, 0.31, 0.33 ) * spots + 0.19 * far.a );
  rough += wide * 0.17 * far.a;
  skinGloss = 1.0 + wide * ( 1.1 * far.a + 0.8 * far.r );
  skinHeight = wide * ( 0.00020 * spots + 0.00022 * far.a );
  float close = uSkinFine * ( 1.0 - smoothstep( 0.0006, 0.0013, pixel ) );
  if ( close > 0.0 ) {
    vec4 fine = textureLod( tSkin, at / 0.042, log2( pixel * ${(ar/.042).toFixed(1)} ) - 0.5 ) - vec4( 0.5 );
    float pores = fine.r * zone.z * ( 1.0 - lipShare );
    skinPit = close * max( - pores, 0.0 );
    skinHeight += close * ( 0.00018 * pores + 0.00008 * fine.b * zone.w + 0.00022 * fine.g * lipShare );
    paint *= 1.0 + close * ( vec3( 0.17, 0.22, 0.235 ) * pores + 0.20 * fine.g * lipShare );
    rough += close * ( 0.10 * fine.a - 0.30 * pores );
  }
  return paint;
}
/** Bends the normal by skinHeight. */
vec3 skinBend( vec3 normal, vec3 place ) {
  skinAhead = max( dot( skinSoft, normalize( - place ) ), 0.0 );
  vec3 x = dFdx( place ), y = dFdy( place ), a = cross( y, normal ), b = cross( normal, x );
  float det = dot( x, a );
  vec3 slope = sign( det ) * ( dFdx( skinHeight ) * a + dFdy( skinHeight ) * b );
  return normalize( abs( det ) * normal + slope );
}
/** Light from the sky, as a camera that is set for faces shows it on skin: a part of its blue goes, and hollows get what comes back from the skin around them. */
vec3 skinSky( vec3 lit, vec3 paint ) {
  // A phone that sees a face in a room or in the shade sets itself for the face. The light there comes from lamps, windows and the open side, so it has a
  // direction: brow, nose and chin shade what is below them. Red patches are a thing of the sun.
  float shaded = max( max( skinCover, skinBehind ), 0.8 * skinNight );
  paint /= mix( vec3( 1.0 ), skinFlush, 0.80 * shaded );
  // Soft light also shows less of the yellow and grey spots that a photograph of a face holds.
  paint = mix( paint, dot( paint, vec3( 0.2126, 0.7152, 0.0722 ) ) * vec3( 1.47, 0.900, 0.59 ), 0.55 * shaded * ( 1.0 - lipShare ) );
  float above = dot( skinSoft, viewMatrix[ 1 ].xyz );
  // Seen against the sun, the side of the face next to it gets more of the bright ground and the bright sky.
  float shape = 0.66 + 0.20 * max( above, -0.45 ) + 0.34 * skinAhead + 0.22 * dot( skinSoft, skinSun );
  float gain = mix( mix( 1.38, 2.25 * shape, skinBehind ), 2.70 * shape, skinCover );
  vec3 sky = lit / max( paint, vec3( 0.004 ) );
  // Whoever stands in the shade has the same skin as in the sun, a trace cooler. Light from leaves would make it olive.
  float bright = dot( sky, vec3( 0.2126, 0.7152, 0.0722 ) ), cold = smoothstep( 0.0, 0.35, ( sky.b - sky.r ) / max( bright, 1e-5 ) );
  float leafy = smoothstep( 0.0, 0.12, ( sky.g - 0.5 * ( sky.r + sky.b ) ) / max( bright, 1e-5 ) );
  // An evening sky is violet, which makes a face look ill.
  float violet = smoothstep( 0.0, 0.15, ( 0.5 * ( sky.r + sky.b ) - sky.g ) / max( bright, 1e-5 ) );
  sky = mix( sky, bright * mix( vec3( 1.05, 1.0, 0.93 ), vec3( 1.06, 0.995, 0.93 ), shaded ), 0.82 * max( max( max( cold, leafy ), violet ), 0.90 * skinCover ) );
  return paint * sky * gain;
}
`,lr=e=>`vec2( ${e}.x + 0.8 * ${e}.z, ${e}.y + 0.6 * ${e}.z )`,ur=e=>`#include <opaque_fragment>
gl_FragColor.a = ${e} ? 0.988 : 0.994;`,dr=`
void skinDirect( const in IncidentLight directLight, const in vec3 normal, const in vec3 view, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  vec3 light = directLight.color, own = material.diffuseColor;
#if NUM_DIR_LIGHTS > 0
  // At the edge of a shadow there is light that went in next to it: most of the red, little of the blue.
  if ( dot( directLight.direction, directionalLights[ 0 ].direction ) > 0.99999 ) {
    float seen = clamp( light.g / max( directionalLights[ 0 ].color.g, 1e-4 ), 0.0, 1.0 );
    float day = smoothstep( 0.3, 1.2, directionalLights[ 0 ].color.r );
    skinNight = 1.0 - day;
    skinBehind = smoothstep( 0.05, 0.75, - directLight.direction.z ) * day;
    skinSun = vec3( directLight.direction.xy, 0.0 ) * day;
    if ( seen < 0.001 ) return;
    if ( seen < 0.995 ) light = directionalLights[ 0 ].color * vec3( seen * ( 1.42 - 0.42 * seen ), seen, seen * ( 0.88 + 0.12 * seen ) );
  } else {
    // Lamps: what they add to the red of nose and cheeks looked like sunburn next to a grey forehead.
    light = mix( light, dot( light, vec3( 0.2126, 0.7152, 0.0722 ) ) * vec3( 1.10, 1.0, 0.84 ), 0.45 );
    own /= mix( vec3( 1.0 ), skinFlush, 0.75 );
    own = mix( own, dot( own, vec3( 0.2126, 0.7152, 0.0722 ) ) * vec3( 1.47, 0.900, 0.59 ), 0.50 * ( 1.0 - lipShare ) );
  }
#endif
  float soft = dot( skinSoft, directLight.direction ), sharp = dot( normal, directLight.direction );
  vec3 facing = vec3( mix( soft, sharp, 0.20 ), mix( soft, sharp, 0.55 ), mix( soft, sharp, 0.85 ) ), spread = vec3( 0.22, 0.14, 0.10 ) * ( 1.0 + 0.3 * skinThin );
  vec3 paint = BRDF_Lambert( own );
  reflectedLight.directDiffuse += light * paint * 0.93 * saturate( ( facing + spread ) / ( ( 1.0 + spread ) * ( 1.0 + spread * 0.5 ) ) );
  // The sun behind an ear.
  reflectedLight.directDiffuse += light * paint * skinThin * saturate( 0.15 - soft ) * vec3( 0.26, 0.085, 0.04 );
  if ( sharp <= 0.0 ) return;
  // Dry skin shines hardly and broadly. Where there is oil on it a second, sharper shine lies over that, broken up by the pores.
  float pits = ( 1.0 - 1.7 * min( skinPit, 0.5 ) ) * clamp( skinGloss, 0.35, 1.5 );
  PhysicalMaterial film = material;
  film.roughness = clamp( material.roughness * mix( 1.12, 1.0, skinOil ), 0.05, 1.0 );
  vec3 shine = BRDF_GGX( directLight.direction, view, normal, film ) * ( 0.34 + 0.16 * skinOil - 0.12 * lipShare );
  if ( uSkinFine > 0.5 ) {
    film.roughness = material.roughness * 0.78;
    shine += BRDF_GGX( directLight.direction, view, normal, film ) * ( 0.02 + 0.09 * skinOil + 0.06 * lipShare );
  }
  reflectedLight.directSpecular += sharp * light * shine * pits;
}
`,fr={student_m:{SKIN_BODY:[.6,.66,.68],SKIN_HAND:[.92,.92,.89]},student_f:{SKIN_BODY:[.76,.81,.82],SKIN_HAND:[.98,.95,.94]}},pr=(e,t)=>fr[t.replace(`.glb`,``)]?.[e.name]??[1,1,1],mr=e=>/^SKIN_(BODY|HAND)$/.test(e.name),hr={value:0},gr=`vMapUv.x > 0.0371 + 18.3 * pow2( vMapUv.y - 0.812 ) && vMapUv.x < 0.0984 - 10.0 * pow2( vMapUv.y - 0.812 ) && abs( vMapUv.y - 0.812 ) < 0.033`,_r=`
attribute vec4 _face_a;
attribute vec4 _face_b;
uniform float uFaceTime;
uniform vec3 uFaceMood; // seed, talk, smile
/** Of the inside of the mouth. */
float faceBehind = 0.0;
float faceHash( float n ) { return fract( sin( n * 12.9898 ) * 43758.5453 ); }
/** One syllable: how far the lips part, and whether they are round (1) or wide (-1). */
vec2 faceSound( float n ) {
  float a = faceHash( n * 0.731 ), b = faceHash( n * 1.377 + 4.0 );
  return vec2( a < 0.20 ? 0.0 : 0.14 + 0.52 * pow( ( a - 0.20 ) / 0.80, 2.4 ), b > 0.70 ? ( b - 0.55 ) / 0.45 : b < 0.35 ? - ( 0.45 - b ) / 0.45 : 0.0 );
}
${sn}`,vr=e=>`#include <begin_vertex>
{
  vec3 mood = ${e};
  float seed = fract( mood.x ), t = uFaceTime + seed * 97.0;
  float words = smoothstep( -0.25, 0.35, sin( t * 1.1 + seed * 40.0 ) + 0.5 * sin( t * 0.63 ) );
  // Words: four or five syllables a second. Most part the lips by a few millimetres, few by more, and some sounds need closed lips. A syllable
  // is wide, plain or round, and the lips are on the way to the next one all the time. The jaw of the clips stays shut, see calmJaw().
  float speaks = mood.y * words, beat = t * 4.4 + 0.35 * sin( t * 1.9 ) + seed * 31.0, syllable = floor( beat ), on = smoothstep( 0.05, 0.60, beat - syllable );
  vec2 was = faceSound( syllable - 1.0 + seed * 7.0 ), is = faceSound( syllable + seed * 7.0 );
  float mouth = speaks * mix( was.x, is.x, on ) * ( 1.0 - 0.30 * sin( 3.14159 * on ) ), shape = speaks * mix( was.y, is.y, on );
  float round = max( shape, 0.0 ), broad = max( - shape, 0.0 );
  // Lips that rest are closed.
  mouth -= 0.045 * ( 1.0 - smoothstep( 0.0, 0.10, mouth ) );
  // Nobody holds one face: a hint of a smile comes and goes.
  float smile = clamp( 0.10 + 0.45 * faceHash( seed + 3.1 ) + 0.18 * sin( t * 0.31 + seed * 20.0 ) + mood.z * 0.75, 0.0, 1.15 ) * ( 1.0 - 0.60 * speaks );
  // TEST
  float brow = 0.35 * sin( t * 0.43 + seed * 11.0 ) * sin( t * 0.19 ) + 0.5 * mood.y * words * smoothstep( 0.55, 1.0, sin( t * 1.7 ) );

  float lid = 0.0;
  #ifdef USE_MAP
  {
    bool eyeBallHere = length( vMapUv - ${tn} ) < 0.0605;
    vGaze = vec4( 0.0, 0.0, 0.0, 1.0 );
    vEyeX = vec4( 1.0, 0.0, 0.0, -1.0 );
    vEyeY = vec3( 0.0, 1.0, 0.0 );
    // Only lids and balls need to know: the rest of the head is spared the work.
    if ( eyeBallHere || _face_a.x != 0.0 || _face_a.y != 0.0 || abs( vMapUv.y - 0.2850 ) < 0.03 && abs( abs( vMapUv.x - 0.5 ) - 0.067 ) < 0.045 ) {
      float side = position.x < 0.0 ? -1.0 : 1.0;
      #if defined( CROWD_POSES )
        mat4 eyePlace = modelMatrix * instanceMatrix * pose;
        vec3 eyeAt = ( eyePlace * vec4( mannerSpin * ( position - normal * 0.0165 ) + mannerMove, 1.0 ) ).xyz;
        mat3 eyeTurn = mat3( eyePlace ) * mannerSpin;
      #elif defined( USE_SKINNING )
        mat4 eyePlace = modelMatrix * skinMatrix; // <skinnormal_vertex> put both bind matrices into it already
        vec3 eyeAt = ( eyePlace * vec4( position - normal * 0.0165, 1.0 ) ).xyz;
        mat3 eyeTurn = mat3( eyePlace );
      #else
        vec3 eyeAt = ( modelMatrix * vec4( position - normal * 0.0165, 1.0 ) ).xyz;
        mat3 eyeTurn = mat3( modelMatrix );
      #endif
      eyeTurn = mat3( normalize( eyeTurn[ 0 ] ), normalize( eyeTurn[ 1 ] ), normalize( eyeTurn[ 2 ] ) );
      vec3 eyeWays = eyeLook( eyeTurn, eyeAt, side, seed, t, mood.y );
      // The upper lid goes with the eye, down further than up.
      lid = eyeLid( eyeWays.y, eyeWays.z );
      vGaze = vec4( eyeWays.xy, lid, side );
      const vec2 outwards = ${rn};
      vEyeX = vec4( ( viewMatrix * vec4( eyeTurn * vec3( outwards.y, 0.0, - side * outwards.x ), 0.0 ) ).xyz, _face_a.x < 0.0 ? 2.0 * _face_a.z : -1.0 );
      vEyeY = ( viewMatrix * vec4( eyeTurn[ 1 ], 0.0 ) ).xyz;
    }
  }
  #endif
  // Who smiles does it with the eyes as well: the lower lids come up.
  if ( _face_a.x > 0.0 ) lid = max( lid, 0.0 ) + 0.38 * smile * ( 1.0 - clamp( lid, 0.0, 1.0 ) );
  #ifdef USE_MAP
    float aside = abs( vMapUv.x - 0.5 ), opens = mouth;
    bool behind = vMapUv.x < 0.205 && vMapUv.y > 0.62;
    vec2 lips = vec2( aside / 0.085, ( vMapUv.y - 0.411 ) / 0.040 );
    float near = aside < 0.2 && ( _face_a.w != 0.0 || _face_b.y != 0.0 || _face_b.z != 0.0 ) ? exp( - dot( lips, lips ) ) : 0.0;
    // Where the inside of the mouth is grown to the lips it goes with them, or daylight would come in beside the teeth.
    float rim = abs( vMapUv.y - 0.812 );
    if ( behind && vMapUv.x > 0.047 && vMapUv.x < 0.0925 && rim > 0.083 && rim < 0.124 && ( rim > 0.105 || vMapUv.x < 0.052 || vMapUv.x > 0.0845 ) ) near = exp( - pow2( position.x * 1.85 / 0.085 ) );
    // The lips part in the middle and hardly at the corners, and the upper one lifts a little. The chin below goes all the way.
    faceBehind = behind ? 1.0 : 0.0;
    float corner = smoothstep( 0.008, 0.0265, abs( position.x ) ) * ( behind ? 1.0 : aside < 0.07 ? smoothstep( 0.395, 0.404, vMapUv.y ) * ( 1.0 - smoothstep( 0.409, 0.432, vMapUv.y ) ) : 0.0 );
    opens *= 1.0 - 0.80 * corner;
    transformed += near * vec3( - position.x * ( 0.30 * round - 0.05 * broad ), 0.0011 * max( mouth, 0.0 ) * ( 1.0 - corner ), 0.0024 * round );
    // Cheeks rise and swell over a smile. Below them the skin is drawn in and down when the jaw drops.
    if ( near > 0.0 ) {
      vec2 high = vec2( ( aside - 0.088 ) / 0.040, ( vMapUv.y - 0.362 ) / 0.032 ), deep = vec2( ( aside - 0.085 ) / 0.035, ( vMapUv.y - 0.425 ) / 0.040 );
      transformed += exp( - dot( high, high ) ) * smile * vec3( 0.0, 0.0016, 0.0022 );
      transformed += exp( - dot( deep, deep ) ) * max( mouth, 0.0 ) * vec3( sign( position.x ) * -0.0030, -0.0022, 0.0 );
    }
    if ( aside < 0.2 && vMapUv.y > 0.325 ) vGaze.xz = vec2( smile, mouth );
    if ( ${gr} ) {
      // The tongue stays up when the jaw goes down. Its rim is grown to the floor of the mouth.
      float free = smoothstep( 0.0005, 0.0045, vMapUv.x - 0.0371 - 18.3 * pow2( vMapUv.y - 0.812 ) ) * ( 1.0 - smoothstep( 0.0155, 0.0195, rim ) ) * ( 1.0 - smoothstep( 0.075, 0.090, vMapUv.x ) );
      transformed.y += free * ( 0.0105 * max( mouth, 0.0 ) + 0.0045 * smoothstep( 0.0, 0.22, mouth ) );
    }
    mouth = opens;
  #endif
  transformed += 0.02 * ( vec3( 0.0, _face_a.xy ) * lid + vec3( 0.0, _face_a.zw ) * ( _face_a.x < 0.0 ? 0.0 : mouth ) + _face_b.xyz * smile + vec3( 0.0, _face_b.w * brow, 0.0 ) );
}`,yr=`#include <project_vertex>
if ( faceBehind > 0.5 ) {
  vec4 further = projectionMatrix * ( mvPosition - vec4( 0.0, 0.0, 0.025, 0.0 ) );
  gl_Position.z = further.z / further.w * gl_Position.w;
}`,br=`
uniform sampler2D tFaceWas;
uniform float uFaceWas;
bool faceHairy = false;

float skinCell( vec2 p ) { return fract( sin( dot( p, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ); }
float skinGrain( vec2 p ) {
  vec2 i = floor( p ), f = fract( p );
  f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( skinCell( i ), skinCell( i + vec2( 1.0, 0.0 ) ), f.x ), mix( skinCell( i + vec2( 0.0, 1.0 ) ), skinCell( i + 1.0 ), f.x ), f.y );
}
${cr}
varying vec4 vGaze;
varying vec4 vEyeX; // last: where on the upper lid: 0 in its fold, 1 at its edge, below 0 above it
varying vec3 vEyeY;
uniform float uEyeLid;
bool eyeHere = false;
mat3 eyeFrame = mat3( 1.0 ); // from the frame of the eye to that of the camera
vec3 eyeDot = vec3( 0.0, 0.0, 1.0 ); // this place on the ball
vec3 eyeShine = vec3( 0.0, 0.0, 1.0 ); // which way the tears on it face
vec3 eyeDeep = vec3( 0.0, 0.0, 1.0 ); // which way what lies below them faces
float eyeTop = 0.0, eyeLow = 0.0, eyeOpen = 1.0, eyeIris = 0.0, eyeMoist = 0.0, eyeShut = 0.0, eyeFar = 0.0, eyeRim = 0.0, eyeDrawn = 0.0;
/** How much of what comes from that side gets past lids, lashes and brow. */
float eyeSees( vec3 from, float soft, float lift ) {
  float up = from.y / max( from.z, 0.05 );
  float above = min( max( eyeTop - eyeDot.y, 0.0 ) / 0.13 + lift, 1.9 ), below = max( eyeDot.y - eyeLow, 0.0 ) / 0.07 + 0.25;
  return ( 1.0 - smoothstep( above - soft, above + soft, up ) ) * ( 1.0 - smoothstep( below - soft, below + soft, - up ) ) * smoothstep( 0.05, 0.30, from.z );
}
`,xr=`#include <map_fragment>
#ifdef USE_MAP
  // A finer picture takes over softly, see close-faces.ts.
  if ( uFaceWas > 0.0 ) diffuseColor.rgb = mix( diffuseColor.rgb, diffuse * texture2D( tFaceWas, vMapUv ).rgb, uFaceWas );
#endif
${cn}`,Sr=new WeakMap;function Cr(e){let t=Sr.get(e)??{map:{value:null},share:{value:0}};return Sr.set(e,t),t}var wr=`#include <roughnessmap_fragment>
#ifdef USE_MAP
float headPixel = max( length( dFdx( vMapUv ) ), length( dFdy( vMapUv ) ) );
if ( roughnessFactor > 0.62 && roughnessFactor < 0.895 && ( vMapUv.y < 0.60 || vMapUv.x > 0.62 ) ) {
  // The picture of roughness knows one border. Skin that shows between hairs along it is skin.
  float hairy = 1.0 - smoothstep( 0.030, 0.075, diffuseColor.g );
  if ( hairy < 0.68 ) roughnessFactor = 0.47;
  else {
    strandLight = clamp( 0.40 + 4.0 * dot( diffuseColor.rgb, vec3( 0.3333 ) ), 0.4, 0.62 ) * ( 1.0 - 0.8 * smoothstep( 0.022, 0.044, diffuseColor.g ) );
    // Along the hair line the paint is half skin and keeps more of its tone.
    diffuseColor.rgb *= mix( mix( 0.84, 0.48, smoothstep( 0.012, 0.030, diffuseColor.g ) ), 0.60, smoothstep( 0.030, 0.045, diffuseColor.g ) );
    ${xn}
    faceHairy = true;
  }
  // Hair that is part of the shape of a head ends in single hairs along its outline, not like a helmet.
  float turned = abs( dot( normalize( vNormal ), normalize( vViewPosition ) ) ), near = 1.0 - smoothstep( 3.5, 5.5, vViewPosition.z );
  // Gaps smaller than a pixel would only be loose dots.
  near *= 1.0 - smoothstep( 0.35, 0.9, 620.0 * headPixel );
  if ( faceHairy && near * ( 1.0 - smoothstep( 0.02, 0.20, turned ) ) > 0.15 + 0.85 * skinGrain( vMapUv * vec2( 620.0, 70.0 ) ) ) discard;
}
// Behind the lips: teeth, dark to the sides, a tongue, and flesh that gets darker further in. Without light of their own an open mouth is a black slot.
if ( roughnessFactor >= 0.895 ) {
  float deep = abs( vMapUv.y - 0.812 );
  if ( ${gr} ) diffuseColor.rgb = vec3( 0.235, 0.064, 0.058 ) * ( 1.0 - 0.80 * smoothstep( 0.040, 0.060, vMapUv.x ) ) * ( 1.0 - 0.72 * smoothstep( 0.006, 0.020, deep ) );
  else diffuseColor.rgb = mix( vec3( 0.150, 0.030, 0.026 ), min( diffuseColor.rgb * 2.0, vec3( 0.50, 0.44, 0.36 ) ) * ( 1.0 - 0.75 * smoothstep( 0.015, 0.060, deep ) ), smoothstep( 0.02, 0.11, diffuseColor.g ) );
}
{
  float browHair = 1.0 - smoothstep( 0.018, 0.085, diffuseColor.g );
  skinShare = step( 0.24, roughnessFactor ) * step( roughnessFactor, 0.62 );
  vec2 at = vMapUv * 0.606, dx = dFdx( at ), dy = dFdy( at ), c = vec2( abs( vMapUv.x - 0.5 ), vMapUv.y );
  // The throat of the boys has a place of its own at the lower right.
  if ( skinShare > 0.0 && ( c.y < 0.72 || vMapUv.x > 0.59 && c.y > 0.79 ) ) {
    float red = ( diffuseColor.r - diffuseColor.g ) / max( diffuseColor.r, 0.02 );
    lipShare = smoothstep( 0.42, 0.54, red ) * step( 0.37, c.y ) * step( c.y, 0.45 ) * ( 1.0 - smoothstep( 0.055, 0.075, c.x ) );
    float nose = ( 1.0 - smoothstep( 0.014, 0.040, c.x ) ) * smoothstep( 0.24, 0.30, c.y ) * ( 1.0 - smoothstep( 0.355, 0.375, c.y ) );
    float cheek = exp( - dot( ( c - vec2( 0.105, 0.355 ) ) * vec2( 15.0, 17.0 ), ( c - vec2( 0.105, 0.355 ) ) * vec2( 15.0, 17.0 ) ) );
    float forehead = ( 1.0 - smoothstep( 0.05, 0.15, c.x ) ) * ( 1.0 - smoothstep( 0.20, 0.25, c.y ) );
    float chin = ( 1.0 - smoothstep( 0.02, 0.06, c.x ) ) * smoothstep( 0.435, 0.455, c.y ) * ( 1.0 - smoothstep( 0.475, 0.51, c.y ) );
    float ear = ( 1.0 - smoothstep( 0.022, 0.045, abs( c.x - 0.257 ) ) ) * smoothstep( 0.28, 0.31, c.y ) * ( 1.0 - smoothstep( 0.41, 0.43, c.y ) );
    float wing = smoothstep( 0.014, 0.026, c.x ) * ( 1.0 - smoothstep( 0.040, 0.050, c.x ) ) * smoothstep( 0.325, 0.34, c.y ) * ( 1.0 - smoothstep( 0.36, 0.37, c.y ) );
    skinOil = clamp( 0.58 * nose + 0.42 * forehead + 0.38 * chin + 0.12 * cheek, 0.0, 1.0 ) * ( 1.0 - browHair );
    skinThin = max( ear, 0.35 * wing );
    // Blood shows where skin is thin or out in the sun: cheeks, nose, ears, chin. A forehead is yellower, and jaw and eye sockets are cooler.
    float jaw = smoothstep( 0.40, 0.46, c.y ) * ( 1.0 - smoothstep( 0.50, 0.55, c.y ) ) * smoothstep( 0.045, 0.085, c.x ) * ( 1.0 - smoothstep( 0.19, 0.23, c.x ) );
    vec2 socket = ( c - vec2( 0.066, 0.300 ) ) * vec2( 20.0, 32.0 );
    float below = exp( - dot( socket, socket ) );
    vec3 flesh = vec3( 1.0 ) + vec3( 0.040, -0.085, -0.070 ) * ( 0.85 * cheek + 0.55 * nose + 0.4 * chin + 0.9 * ear ) + vec3( 0.006, 0.003, -0.020 ) * forehead
      + vec3( -0.030, -0.018, 0.010 ) * jaw + vec3( -0.075, -0.095, -0.050 ) * below;
    vec3 paint = diffuseColor.rgb * flesh;
    skinFlush = flesh;
    // Where no light gets in, in an ear or a nostril, what comes out went through flesh: dark red, never grey.
    float hollow = ( 1.0 - smoothstep( 0.02, 0.14, diffuseColor.g ) ) * max( ear, ( 1.0 - smoothstep( 0.030, 0.045, c.x ) ) * smoothstep( 0.335, 0.345, c.y ) * ( 1.0 - smoothstep( 0.365, 0.38, c.y ) ) );
    paint = mix( paint, max( paint, vec3( 0.085, 0.026, 0.016 ) ), hollow );
    roughnessFactor += 0.05 * ( 1.0 - skinOil ) - 0.04 * skinOil - 0.10 * lipShare;
    diffuseColor.rgb = mix( skinPaint( paint, at, dx, dy, vec4( skinOil, cheek + nose, 0.55 + 0.75 * nose + 0.55 * cheek + 0.2 * forehead, forehead ), roughnessFactor ), diffuseColor.rgb, browHair * ( 1.0 - hollow ) );
    roughnessFactor = clamp( roughnessFactor, 0.28, 0.69 );
    // A smile makes cheeks round and draws a soft fold from the wings of the nose to beside the mouth. Nobody of this age has it at rest.
    if ( c.y > 0.335 && c.x < 0.17 ) {
      vec2 high = vec2( ( c.x - 0.088 ) / 0.038, ( c.y - 0.368 ) / 0.030 );
      float fold = ( c.x - 0.045 - 0.33 * ( c.y - 0.350 ) ) / 0.0085;
      float smiles = clamp( vGaze.x, 0.0, 1.1 ) * smoothstep( 0.335, 0.350, c.y );
      diffuseColor.rgb *= 1.0 + smiles * ( vec3( 0.10, 0.06, 0.05 ) * exp( - dot( high, high ) ) - vec3( 0.20, 0.27, 0.28 ) * smoothstep( 0.35, 1.0, smiles ) * exp( - fold * fold ) * ( 1.0 - smoothstep( 0.392, 0.425, c.y ) ) );
    }
  }
}
#endif
if ( eyeShut > 0.0 ) roughnessFactor = mix( roughnessFactor, 0.56, eyeShut );
if ( eyeHere ) roughnessFactor = clamp( 0.07 + 0.9 * length( fwidth( eyeDot.xy ) ), 0.07, 0.23 );
roughnessFactor = mix( roughnessFactor, 0.25, eyeMoist );`,Tr=`vec3 skinPlain = normal;
#include <normal_fragment_maps>
skinSoft = normalize( mix( skinPlain, normal, 0.5 ) );
normal = skinBend( normal, - vViewPosition );
if ( eyeHere ) normal = normalize( eyeFrame * eyeShine );
else if ( eyeShut + eyeDrawn > 0.0 ) {
  normal = normalize( mix( normal, eyeFrame * eyeShine, max( eyeShut, 0.9 * eyeDrawn ) ) );
  // The stretched lid's own shape faces anywhere, even the sun behind the head. Soft light has to go by the ball below it, too.
  skinSoft = normalize( mix( skinSoft, eyeFrame * eyeShine, max( smoothstep( 0.0, 0.2, eyeShut ), 0.9 * eyeDrawn ) ) );
}`,Er=`#include <aomap_fragment>
{
  // Brows and lashes are matt as well: on something that dark any shine looks grey.
  float faceHair = max( smoothstep( 0.70, 0.82, roughnessFactor ), step( 0.24, roughnessFactor ) * ( 1.0 - smoothstep( 0.015, 0.075, diffuseColor.g ) ) ), faceMouth = step( 0.895, roughnessFactor );
  if ( faceHairy ) faceHair = 0.0;
  reflectedLight.directSpecular *= mix( 1.0, 0.22, faceHair ) * ( 1.0 - faceMouth );
  // Pores swallow most of what a smooth cheek would mirror.
  reflectedLight.indirectSpecular *= mix( 0.62, 0.42 + 0.20 * skinOil + 0.15 * lipShare, skinShare ) * ( 1.0 - skinPit );
  if ( faceHairy ) {
    vec3 down = - viewMatrix[ 1 ].xyz;
    strandWay = normalize( down - normal * dot( down, normal ) * 0.97 + vec3( 1e-3 ) );${Sn}
  }
  if ( faceHairy ) reflectedLight.indirectSpecular *= 0.85; // strands: 0.30 + 0.45 of their light, at a rougher surface
  reflectedLight.indirectSpecular *= mix( 1.0, 0.35, faceHair ) * ( 1.0 - faceMouth );
  reflectedLight.directDiffuse *= 1.0 - 0.30 * faceMouth;
  reflectedLight.indirectDiffuse *= 1.0 - 0.25 * faceMouth;
  if ( skinShare > 0.0 ) reflectedLight.indirectDiffuse = skinSky( reflectedLight.indirectDiffuse, diffuseColor.rgb );
}
if ( eyeHere ) {
  vec3 eyeBack = reflect( - normalize( vViewPosition ), normal ) * eyeFrame;
  // Brown stays brown below a blue sky, and the white is as dark as the face around it: both lie behind lids and brow.
  reflectedLight.indirectDiffuse = skinSky( reflectedLight.indirectDiffuse, diffuseColor.rgb ) * mix( eyeOpen * 0.66, 1.9 * ( 0.35 + 0.65 * eyeOpen ), eyeIris );
  reflectedLight.indirectSpecular = mix( reflectedLight.indirectSpecular, vec3( dot( reflectedLight.indirectSpecular, vec3( 0.2126, 0.7152, 0.0722 ) ) ), 0.70 );
  reflectedLight.indirectSpecular *= ( 0.10 + 0.90 * eyeSees( eyeBack, 0.22, mix( 0.30, 0.62, eyeIris ) ) ) * mix( 0.8, mix( 0.45, 1.25, smoothstep( 0.16, 0.34, eyeBack.y ) ), eyeIris ) * ( 1.0 - 0.6 * eyeFar ); // the sky stands in the window, the ground hardly
} else if ( eyeDrawn > 0.0 ) {
  // A lid lies below the brow, which takes the light of a ceiling or of the sky from it.
  reflectedLight.indirectDiffuse *= 1.0 - 0.08 * eyeDrawn;
}`,ei=`#include <lights_physical_pars_fragment>
${dr}${Cn}
void RE_Direct_Skin( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  if ( eyeHere ) {
    vec3 eyeFrom = directLight.direction * eyeFrame;
    float eyeLit = eyeSees( eyeFrom, 0.35, 0.15 ), eyeGlint = eyeSees( eyeFrom, 0.30, 1.25 );
    float eyeFacing = dot( eyeDeep, eyeFrom );
    // Light wanders on inside the white. Below the window it gathers on the far side of the iris.
    vec3 eyeWrap = mix( vec3( 0.30, 0.20, 0.17 ), vec3( 0.05 ), eyeIris );
    ReflectedLight eyeOwn = ReflectedLight( vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ), vec3( 0.0 ) );
    RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, eyeOwn );
    reflectedLight.directDiffuse += directLight.color * saturate( ( eyeFacing + eyeWrap ) / ( ( 1.0 + eyeWrap ) * ( 1.0 + eyeWrap ) ) ) * BRDF_Lambert( material.diffuseColor ) * ( 0.16 + 0.84 * eyeLit ) * mix( 1.0, eyeOpen, 0.55 ) * ( 1.0 + 0.9 * eyeIris );
    reflectedLight.directSpecular += min( eyeOwn.directSpecular, vec3( mix( 0.25, 9.0, eyeIris ) ) ) * ( 0.10 + 0.90 * eyeGlint ) * ( 1.0 - 0.88 * eyeFar );
    return;
  }
  if ( skinShare > 0.0 ) {
    vec3 shine = reflectedLight.directSpecular;
    IncidentLight onSkin = directLight;
    // No light gets to a closed lid or the edge of an open one from behind the head, whatever the coarse shadow says.
    if ( eyeShut + eyeRim > 0.0 ) onSkin.color *= mix( 1.0, smoothstep( -0.05, 0.25, dot( directLight.direction, eyeFrame[ 2 ] ) ), max( eyeRim, smoothstep( 0.0, 0.2, eyeShut ) ) );
    skinDirect( onSkin, geometryNormal, geometryViewDir, material, reflectedLight );
    // The moist edge of the lid faces up, and a coarse shadow lets the sun through from behind the head.
    reflectedLight.directSpecular = mix( reflectedLight.directSpecular, mix( shine, reflectedLight.directSpecular, 0.6 * smoothstep( 0.05, 0.35, dot( directLight.direction, eyeFrame[ 2 ] ) ) ), eyeMoist );
  }
  else if ( faceHairy ) {
    vec3 down = - viewMatrix[ 1 ].xyz;
    strandWay = normalize( down - geometryNormal * dot( down, geometryNormal ) * 0.97 + vec3( 1e-3 ) );
    RE_Direct_Strands( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
  } else RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Skin`;function ti(e,t,n=dt){let r=e.onBeforeCompile,i=e.customProgramCacheKey(),a=/^skin/i.test(e.name),o={get value(){return t?[t.seed,t.talk,t.smile]:[0,0,0]}};e.onBeforeCompile=(i,s)=>{r.call(e,i,s),i.uniforms.uFaceTime=hr,i.uniforms.uFaceMood=o,i.uniforms.uEyeLid={value:n},i.uniforms.uEyeWiden={value:on(n)};let c=t?`uFaceMood`:`vec3( faceHash( instanceMatrix[ 3 ].x * 1.7 + instanceMatrix[ 3 ].z ), mod( floor( aPose.w / 2.0 ), 2.0 ), mod( floor( aPose.w / 4.0 ), 2.0 ) )`;i.vertexShader=_r+i.vertexShader.replace(`#include <begin_vertex>`,vr(c)).replace(`#include <project_vertex>`,yr),a&&(Object.assign(i.uniforms,sr(),{tFaceWas:Cr(e).map,uFaceWas:Cr(e).share}),i.fragmentShader=(br+i.fragmentShader).replace(`#include <map_fragment>`,xr).replace(`#include <roughnessmap_fragment>`,wr).replace(`#include <normal_fragment_maps>`,Tr).replace(`#include <opaque_fragment>`,ur(`skinShare > 0.0`)).replace(`#include <aomap_fragment>`,Er).replace(`#include <lights_physical_pars_fragment>`,ei))},e.customProgramCacheKey=()=>`${i}|face-${t?`one`:`many`}-${a}`,e.needsUpdate=!0}var ni=e=>`_face_a`in e.attributes,ri=Math.PI*2,R=(e,t,n)=>Math.min(n,Math.max(t,e)),ii=(e,t,n)=>e+(t-e)*n,z=(e,t)=>1-Math.exp(-e*t),ai=e=>{let t=R(e,0,1);return t*t*t*(t*(t*6-15)+10)};function oi(e,t){let n=(t-e)%ri;return n>Math.PI&&(n-=ri),n<=-Math.PI&&(n+=ri),n}function si(e,t,n,r,i){return e+R(oi(e,t)*z(n,i),-r*i,r*i)}var ci=(e,t)=>Math.atan2(e,t),li=1.4,ui=.35,di=.3,fi=1.7,pi=.4,mi=18,hi=Math.cos(50*Math.PI/180),gi=1/60,_i=di*.6,vi=class{world;spawn;onRespawn;position=new E;velocity=new E;yaw=0;grounded=!1;visualY=0;safe=new E;pendingSafe=new E;safeAge=0;remainder=0;previous=new E;constructor(e,t,n=()=>{}){this.world=e,this.spawn=t,this.onRespawn=n,this.teleport(t,0)}get speed(){return Math.hypot(this.velocity.x,this.velocity.z)}teleport(e,t){this.position.copy(e);let n=this.world.ground(e.x,e.y+1.2,e.z,6);n&&(this.position.y=n.y),this.velocity.set(0,0,0),this.yaw=t,this.visualY=this.position.y,this.grounded=n!==null,this.safe.copy(this.position),this.pendingSafe.copy(this.position),this.safeAge=0,this.remainder=0}update(e,t,n,r){this.remainder+=e;let i=0;for(;this.remainder>=.016666665666666667&&i<12;)this.step(gi,t,n,r),this.remainder-=gi,i++;this.remainder=R(this.remainder,0,gi);let a=this.position.y-this.visualY;this.visualY=Math.abs(a)>.6||!this.grounded?this.position.y:this.visualY+a*z(16,e)}step(e,t,n,r){let{position:i,velocity:a,previous:o}=this,s=Math.hypot(t,n),c=(r?4:li)*Math.min(1,s),l=s>0?t/s:0,u=s>0?n/s:0,d=z(this.grounded?s>0?9:12:1.5,e);a.x+=(l*c-a.x)*d,a.z+=(u*c-a.z)*d,s===0&&this.speed<.02&&(a.x=a.z=0),s>0&&(this.yaw=si(this.yaw,ci(l,u),11,9,e)),o.copy(i),i.x+=a.x*e,i.z+=a.z*e,this.world.resolveWalls(i,di,ui,fi),this.canStandAt(i,o.y)||this.slideOrStop();let f=(i.x-o.x)/e,p=(i.z-o.z)/e;Math.hypot(f,p)<this.speed&&(a.x=f,a.z=p),this.settle(e),this.guard(e)}canStandAt(e,t){let n=fi*.8,r=this.world.ground(e.x,t+n,e.z,13.36);if(!r)return!1;let i=r.y-t;return i>.35?!1:!(this.grounded&&i>.002&&r.normalY<hi)}slideOrStop(){let{position:e,previous:t}=this,{x:n,z:r}=e;e.set(n,t.y,t.z),this.canStandAt(e,t.y)||(e.set(t.x,t.y,r),this.canStandAt(e,t.y)||e.copy(t))}settle(e){let{position:t,velocity:n}=this,r=this.grounded?pi:Math.max(0,-n.y*e)+.02,i=this.probe(r);i===null?(this.grounded=!1,n.y=Math.max(-30,n.y-mi*e),t.y+=n.y*e):(t.y=i,n.y=0,this.grounded=!0)}probe(e){let{x:t,y:n,z:r}=this.position,i=null;for(let a=0;a<5;a++){let o=a*Math.PI/2,s=a===4?0:_i,c=this.world.ground(t+Math.cos(o)*s,n+.36,r+Math.sin(o)*s,e+.36);!c||c.normalY<hi||(i===null||c.y>i)&&(i=c.y)}return i}guard(e){let{position:t}=this;if(t.y<this.world.bounds.min.y-6||!Number.isFinite(t.lengthSq())){let e=this.safeAge<1.5;this.teleport(e?this.spawn:this.safe.clone(),this.yaw),this.onRespawn()}else this.safeAge+=e,this.grounded&&this.safeAge>2&&(this.safe.copy(this.pendingSafe),this.pendingSafe.copy(t),this.safeAge=0)}},yi=7,bi=.25,xi=120;function Si(e){for(;;){let{done:t,value:n}=e.next();if(t)return n}}var Ci=new class{budget=yi;until=0;urgent=0;async rest(){if(performance.now()<this.until)return;let e=performance.now();await new Promise(e=>{let t=!0,n=()=>{t&&(t=!1,window.clearTimeout(r),window.setTimeout(e))},r=window.setTimeout(n,1e3);window.requestAnimationFrame(n)});let t=performance.now();this.budget=this.urgent>0?xi:Math.min(xi,Math.max(yi,(t-e)*bi)),this.until=t+this.budget}async hurry(e){this.urgent++;try{return await e}finally{this.urgent--}}async next(){this.urgent===0&&(this.until=0),await this.rest()}async run(e){for(;;){await this.rest();let{done:t,value:n}=e.next();if(t)return n}}},wi=[.932,.363],Ti=.4,Ei={spell:{high:.32,along:.085,speed:.42},puff:{high:.24,along:.21,speed:1},ripple:{high:.09,along:.55,across:.3,speed:2.4}},ea=.05,ta=7200,na={uWindTime:{value:0},uWindStrength:{value:1},uWindRoot:{value:new c},uWindUnits:{value:new wt}};function ra(e,t,n){let r=n%ta,i=e*wi[0]+t*wi[1],a=t*wi[0]-e*wi[1],{spell:o,puff:s,ripple:c}=Ei,l=Ti+o.high*Math.sin(i*o.along-r*o.speed+1.4*Math.sin(a*.06+r*.05))+s.high*Math.sin(i*s.along-r*s.speed+1.7*Math.sin(a*.045-r*.08))+c.high*Math.sin(i*c.along-r*c.speed+a*c.across);return Math.max(l,ea)}var ia=wi,B=e=>Number.isInteger(e)?`${e}.0`:String(e),aa=`
uniform float uWindTime;
uniform float uWindStrength;
const vec2 WIND_AIM = vec2( ${B(wi[0])}, ${B(wi[1])} );
float windGustAt( vec2 p ) {
  float u = dot( p, WIND_AIM ), v = p.y * WIND_AIM.x - p.x * WIND_AIM.y, t = uWindTime;
  vec3 w = sin( vec3(
    u * ${B(Ei.spell.along)} - t * ${B(Ei.spell.speed)} + 1.4 * sin( v * 0.06 + t * 0.05 ),
    u * ${B(Ei.puff.along)} - t * ${B(Ei.puff.speed)} + 1.7 * sin( v * 0.045 - t * 0.08 ),
    u * ${B(Ei.ripple.along)} - t * ${B(Ei.ripple.speed)} + v * ${B(Ei.ripple.across)} ) );
  return max( ${B(Ti)} + dot( w, vec3( ${B(Ei.spell.high)}, ${B(Ei.puff.high)}, ${B(Ei.ripple.high)} ) ), ${B(ea)} ) * uWindStrength;
}
`,oa=`${aa}
uniform vec4 uWindRoot;
uniform vec2 uWindUnits;
`,sa=`
#include <begin_vertex>
#ifdef USE_INSTANCING
  mat4 leafPlant = modelMatrix * instanceMatrix;
#else
  mat4 leafPlant = modelMatrix;
#endif
vec3 leafPlace = ( leafPlant * vec4( position, 1.0 ) ).xyz;
float leafUnit = length( leafPlant[ 0 ].xyz );
// The packed box of all plants begins a little below the ground.
float leafHeight = max( position.y * leafUnit - 0.4, 0.0 );
{
  // The packed unit without the size of this copy. Its two values lie far enough apart to tell them from each other.
  float windUnit = leafUnit > sqrt( uWindUnits.x * uWindUnits.y ) ? uWindUnits.y : uWindUnits.x;
  vec2 windRoot = ( leafPlant * vec4( windUnit > 0.0 ? uWindRoot.xyz / windUnit : vec3( 0.0 ), 1.0 ) ).xz;
  float windOwn = fract( sin( dot( floor( windRoot * 4.0 + 0.5 ), vec2( 12.9898, 78.233 ) ) ) * 43758.5453 );
  vec2 windOut = leafPlace.xz - windRoot;
  float windLimb = length( windOut );
  // The windward side of a crown feels a gust first.
  float windGust = windGustAt( leafPlace.xz );
  float windTurn = windOwn * ${B(6.283185307179586)};
  float windLean = 0.055 * pow( min( leafHeight, 16.0 ) * 0.1, 1.5 ) * windGust;
  // It blows harder higher up, where fronds and thin boughs also stand free.
  float windFree = 0.85 + 1.0 * smoothstep( 2.5, 11.0, leafHeight );
  float windBough = min( 0.027 * windLimb, 0.12 ) * windFree * windGust * smoothstep( 0.2, 1.4, leafHeight );
  float windTwig = min( 0.012 * min( leafHeight, 1.6 ) , 0.016 ) * smoothstep( 0.1, 0.9, windLimb + 0.12 * leafHeight ) * windGust;
  vec4 windWave = sin( vec4(
    uWindTime * ( 1.5 + 0.7 * windOwn ) + windTurn,
    uWindTime * ( 2.7 + 0.8 * windOwn ) + dot( leafPlace, vec3( 0.95, 0.55, 1.05 ) ) + windTurn,
    uWindTime * 4.4 + dot( leafPlace, vec3( -1.5, 1.1, 1.3 ) ),
    uWindTime * 10.3 + dot( leafPlace, vec3( 4.3, 3.1, -3.9 ) ) ) );
  float windNod = 0.7 * windWave.y + 0.4 * windWave.z;
  vec3 windPush = vec3( WIND_AIM * ( windLean * ( 1.0 + 0.9 * windWave.x ) + windBough * ( 0.35 + 0.55 * windNod ) ), 0.0 ).xzy;
  windPush.xz += vec2( - WIND_AIM.y, WIND_AIM.x ) * ( 0.45 * windLean * windWave.x + 0.4 * windBough * windWave.z );
  windPush.y += windBough * windNod;
  windPush += windTwig * vec3( windWave.w, 0.8 * windWave.z, - windWave.w );
  // From the world back into the packed units of the plant.
  transformed += ( windPush * mat3( leafPlant ) ) / ( leafUnit * leafUnit );
}
`;function ca(e){Object.assign(e.uniforms,na),e.vertexShader=oa+e.vertexShader.replace(`#include <begin_vertex>`,sa)}var la=`varying vec3 vLeafWind;
`,ua=`vLeafWind = vec3( leafPlace.x + leafPlace.z, leafPlace.y, windGustAt( leafPlace.xz ) );
`,da=`
varying vec3 vLeafWind;
uniform float uWindTime;
vec2 leafShiver( vec2 uv ) {
  vec2 cell = uv * 34.0 + vLeafWind.xy * 0.7;
  return vLeafWind.z * 0.0016 * sin( uWindTime * vec2( 9.1, 7.7 ) + cell.yx * vec2( 1.0, 1.3 ) + 2.0 * sin( cell ) );
}
float leafGlint( vec2 uv ) {
  return 1.0 + 0.16 * vLeafWind.z * sin( uWindTime * 6.3 + dot( vLeafWind.xy, vec2( 5.3, 6.1 ) ) + 2.2 * sin( uv.x * 41.0 + uv.y * 37.0 ) );
}
`,fa=`
{
  float leafOwn = fract( sin( dot( floor( leafPlant[ 3 ].xz * 2.0 + 0.5 ), vec2( 12.9898, 78.233 ) ) ) * 43758.5453 );
  float leafTone = fract( leafOwn * 57.31 );
  vec3 leafAt = leafPlace + leafOwn * 40.0;
  float leafBough = sin( leafAt.x * 2.9 + 1.7 * sin( leafAt.y * 2.1 ) ) * sin( leafAt.z * 3.1 + 1.3 * sin( leafAt.x * 1.9 ) );
  float leafBunch = sin( leafAt.x * 8.3 + 2.0 * sin( leafAt.z * 5.1 ) ) * sin( leafAt.y * 9.7 + leafAt.z * 7.1 + 1.6 * sin( leafAt.x * 4.3 ) );
  float leafSingle = sin( leafAt.x * 23.0 + 3.0 * sin( leafAt.y * 13.0 ) ) * sin( leafAt.z * 27.0 + leafAt.y * 19.0 );
  vLeafHigh = smoothstep( 1.0, 5.0, leafHeight );
  float leafWarm = clamp( leafOwn * 1.1 - 0.40 + 0.25 * leafBough + 0.50 * leafBunch + 0.35 * leafSingle, -1.0, 0.4 + 0.6 * vLeafHigh );
  vLeafTint = leafWarm > 0.0 ? mix( vec3( 1.0 ), vec3( 1.42, 1.14, 0.80 ), leafWarm ) : mix( vec3( 1.0 ), vec3( 0.80, 0.92, 1.10 ), - leafWarm );
  vLeafTint *= ( 0.88 + 0.24 * leafTone ) * ( 0.92 + 0.10 * leafBough + 0.15 * leafBunch + 0.13 * leafSingle * vLeafHigh );
}
`,pa=`
#if defined( USE_MAP ) && ! defined( LEAF_PALM )
{
  vec2 leafTexel = vMapUv * vec2( textureSize( map, 0 ) );
  vec2 leafWide = max( abs( dFdx( leafTexel ) ), abs( dFdy( leafTexel ) ) );
  float leafSpan = max( leafWide.x, leafWide.y );
  float leafStage = max( log2( max( leafSpan, 0.01 ) * 1.9 / LEAF_LONG ), 0.0 ), leafFirst = floor( leafStage );
  leafApart = smoothstep( 4.5, 15.0, leafSpan ) * ( 1.0 - smoothstep( 1.2, 2.6, leafStage ) );
  if ( leafApart > 0.0 ) {
    vec2 leafAt = leafTexel / ( LEAF_LONG * exp2( leafFirst ) );
    leafTurn = mix( leafDice( leafAt ), leafDice( leafAt * 0.5 + 7.3 ), leafStage - leafFirst ) * leafApart;
  }
}
#endif
${n.map_fragment.replace(`texture2D( map, vMapUv )`,`texture2D( map, vMapUv + leafShiver( vMapUv ), -1.0 )`).replace(`diffuseColor *= sampledDiffuseColor;`,`diffuseColor *= sampledDiffuseColor;
  diffuseColor.rgb *= leafGlint( vMapUv );
  #ifndef LEAF_PALM
  {
    // The sheet against its own blur brings back what the smaller copies of the picture have lost.
    float leafAround = dot( texture2D( map, vMapUv, 2.6 ).rgb, vec3( 0.3, 0.6, 0.1 ) );
    diffuseColor.rgb *= mix( 1.0, clamp( dot( sampledDiffuseColor.rgb, vec3( 0.3, 0.6, 0.1 ) ) / max( leafAround, 0.01 ), 0.55, 1.7 ), 0.55 );
    diffuseColor.rgb *= 1.06 * exp( leafTurn.x * 0.70 ) * vec3( 1.0 + 0.22 * leafTurn.y, 1.0, 1.0 - 0.20 * leafTurn.y );
  }
  #endif`)}`,ma=`
#if defined( LEAF_PALM ) && defined( USE_MAP )
{
  // The photographed fronds are cut off square at the top of the sheet and their leaflets lie side by side like planks. Real ones end
  // in a point and stand apart, the more the farther out. The sheet has 4 x 2 cells with the tip at the top. The last two hold other leaves.
  vec2 frondCell = vMapUv * vec2( 4.0, 2.0 );
  if ( frondCell.y < 1.0 || frondCell.x < 2.0 ) {
    float frondOut = abs( fract( frondCell.x ) - 0.5 );
    float frondDown = fract( frondCell.y );
    float frondComb = ( frondDown * 2.0 + frondOut * mix( 1.4, 0.75, frondDown ) ) * 14.0;
    float frondSoft = fwidth( frondComb ) * 1.5 + 0.08;
    float frondGap = abs( fract( frondComb ) - 0.5 ) * 2.0;
    float frondAway = smoothstep( 0.4, 1.2, frondSoft );
    // Far away the comb closes to a paddle. There the sheet lets more of the sky through and pales, so that it matches the single leaflets that stand there from close by.
    float frondOpen = mix( 0.62 * smoothstep( 0.03, 0.26, frondOut ), 0.70 * smoothstep( 0.01, 0.24, frondOut ), frondAway );
    frondOpen = min( 0.92, frondOpen * ( 1.0 + frondAway * 0.35 * sin( frondDown * 71.0 + frondOut * 40.0 ) ) );
    diffuseColor.rgb *= 1.0 + frondAway * vec3( 0.55, 0.42, 0.45 );
    diffuseColor.a *= mix( smoothstep( frondOpen - frondSoft, frondOpen + frondSoft, frondGap ), 1.0 - frondOpen, frondAway );
    diffuseColor.a *= 1.0 - smoothstep( 0.85, 1.05, frondOut / ( 0.012 + 0.26 * pow( min( frondDown / 0.22, 1.0 ), 0.8 ) ) ) * step( frondDown, 0.22 );
  }
}
#endif
#if defined( USE_ALPHATEST ) && defined( ALPHA_TO_COVERAGE ) && defined( USE_MAP )
{
  vec2 leafStep = max( abs( dFdx( vMapUv ) ), abs( dFdy( vMapUv ) ) ) * vec2( textureSize( map, 0 ) );
#ifdef LEAF_SPRAY
  // A flat picture seen from its edge shows long streaks. Others stand behind it, so it may go. The dark insides of shrubs, which are one plain colour, stay.
  vec3 leafFace = normalize( cross( dFdx( vViewPosition ), dFdy( vViewPosition ) ) );
  if ( leafStep.x + leafStep.y > 0.0 ) diffuseColor.a *= smoothstep( 0.10, 0.40, abs( dot( leafFace, normalize( vViewPosition ) ) ) );
#endif
  float leafFar = smoothstep( 1.5, 5.0, max( leafStep.x, leafStep.y ) );
  float leafSharp = saturate( ( diffuseColor.a - alphaTest ) / max( fwidth( diffuseColor.a ), 0.001 ) + 0.5 );
  diffuseColor.a = mix( leafSharp, smoothstep( 0.12, 0.88, diffuseColor.a + 0.48 * leafTurn.z ), leafFar );
  if ( diffuseColor.a < 0.1 ) discard;
}
#endif`,ha=n.normal_fragment_begin.replace(`normal *= faceDirection;`,``),ga=`${ha}
#ifndef LEAF_PALM
  normal = normalize( normal + leafTurn * 1.15 );
  diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.168, 0.162, 0.132 ), 0.15 * smoothstep( 0.1, 0.9, inverseTransformDirection( normal, viewMatrix ).y ) );
#endif`,_a=`#include <lights_fragment_end>
float leafOpen = 1.0;
#ifdef BAKE_DIM
  leafOpen = clamp( dot( bakeLight.rgb, vec3( 1.0 ) ) / dot( uBakeOpen, vec3( 1.0 ) ) * 0.92 + 0.10, 0.05, 1.0 );
  // The traced light is that of the ground, which lies in the shade of this very crown. High up a crown sees far more of the sky.
  float leafLift = max( leafOpen, mix( leafOpen, 0.9, 0.75 * vLeafHigh ) );
  reflectedLight.indirectDiffuse *= leafLift / leafOpen;
  leafOpen = leafLift;
#endif
#if NUM_DIR_LIGHTS > 0
{
  vec3 leafThrough = BRDF_Lambert( diffuseColor.rgb * vec3( 1.22, 1.06, 0.25 ) );
  float leafAgainst = saturate( dot( geometryViewDir, - directLight.direction ) * 0.6 + 0.4 );
  // Leaves point in all directions, and more of them face the light than the smooth normals of a crown tell.
  // Shrubs get less of all this: they are dark cushions with single bright sprigs, which would stand out like flowers.
  float leafGain = mix( 0.3, 1.0, vLeafHigh );
  reflectedLight.directDiffuse *= mix( vec3( 1.0 ), vec3( 1.30, 1.22, 1.0 ), leafGain );
  float leafToSun = dot( normal, directLight.direction ) * 0.5 + 0.5;
  reflectedLight.directDiffuse += directLight.color * leafThrough * ( 0.14 + 0.74 * leafAgainst * leafAgainst ) * leafRim * leafGain;
  reflectedLight.directDiffuse += directionalLights[ 0 ].color * leafThrough * 0.19 * leafOpen * leafToSun * ( 0.35 + 0.65 * leafRim );
}
#endif
// From below one looks at the shaded side of a crown: other leaves, not the sky, stand over most of it.
float leafSky = smoothstep( -0.75, 0.45, inverseTransformDirection( normal, viewMatrix ).y ) * ( 0.60 + 0.40 * leafRim );
reflectedLight.indirectDiffuse *= mix( mix( 0.60, 0.52, vLeafHigh ), 1.0, leafSky );
reflectedLight.indirectSpecular *= mix( 0.20, 1.0, leafSky );`,va=`float leafRim = 0.0;
#include <color_fragment>
#ifdef USE_COLOR
  leafRim = smoothstep( 0.15, 0.85, vColor.g );
  // Between the twigs of a shrub the eye finds brown and green, never black.
  diffuseColor.rgb *= pow( max( vColor.g, 0.12 ), mix( -0.60, -0.44, vLeafHigh ) );
#endif
  // Red and golden leaves stay as they are.
  float leafGreen = smoothstep( 0.05, 0.35, 1.0 - diffuseColor.r / max( diffuseColor.g, 0.001 ) );
  // The pictures are of young plants. Leaves that have stood in sun and dust for months are more olive.
  diffuseColor.rgb = mix( diffuseColor.rgb * vLeafTint * mix( vec3( 1.0 ), vec3( 1.15, 1.0, 0.95 ), leafGreen ), vec3( 0.150, 0.152, 0.118 ), 0.08 );
  // Even young leaves return no more than a fifth of the light. Pale pictures, such as those of bamboo, glow in the sun without this limit.
  // Bushes bred for golden leaves stay out of it.
  float leafPale = max( diffuseColor.g - 0.092, 0.0 ) * ( 1.0 - smoothstep( 0.98, 1.12, diffuseColor.r / max( diffuseColor.g, 0.001 ) ) ) * mix( 0.55, 1.0, vLeafHigh );
  diffuseColor.rgb *= ( diffuseColor.g - 0.72 * leafPale ) / max( diffuseColor.g, 0.001 );
  diffuseColor.r *= 1.0 - min( 0.20, leafPale * 1.6 );`,ya=`varying vec3 vLeafTint;
varying float vLeafHigh;
`,ba=`#define LEAF_LONG 74.0
vec3 leafTurn = vec3( 0.0 );
float leafApart = 0.0;
vec3 leafDice( vec2 at ) {
  at += 0.33 * sin( at.yx * vec2( 2.7, 3.3 ) + vec2( 0.4, 1.9 ) );
  vec2 cell = floor( vec2( at.x + 0.5 * at.y, at.y - 0.35 * at.x ) * 1.1 );
  return fract( sin( vec3( dot( cell, vec2( 127.1, 311.7 ) ), dot( cell, vec2( 269.5, 183.3 ) ), dot( cell, vec2( 419.2, 371.9 ) ) ) ) * 43758.5453 ) - 0.5;
}
`,xa=e=>e.name.startsWith(`LEAF_`),Sa=`#include <project_vertex>
{
  #ifdef USE_INSTANCING
    mat4 barkPlant = modelMatrix * instanceMatrix;
  #else
    mat4 barkPlant = modelMatrix;
  #endif
  vBark = vec4( ( barkPlant * vec4( position, 1.0 ) ).xyz, position.y * length( barkPlant[ 0 ].xyz ) - 0.4 );
}
`,Ca=`#include <color_fragment>
{
  float barkRough = sin( vBark.x * 17.0 + 2.0 * sin( vBark.y * 9.0 ) ) * sin( vBark.z * 19.0 + 1.6 * sin( vBark.y * 13.0 ) );
  float barkWide = sin( vBark.x * 3.7 + vBark.y * 2.3 ) * sin( vBark.z * 4.1 - vBark.y * 1.7 );
  float barkFoot = 1.0 - smoothstep( 0.0, 0.75, vBark.w + 0.16 * barkRough + 0.14 * barkWide );
  diffuseColor.rgb *= 1.0 + 0.16 * barkRough + 0.12 * barkWide;
  diffuseColor.rgb = mix( diffuseColor.rgb, mix( vec3( 0.080, 0.062, 0.042 ), vec3( 0.052, 0.066, 0.024 ), smoothstep( -0.2, 0.7, barkWide ) ), 0.72 * barkFoot );
  diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.30, 0.31, 0.26 ), 0.30 * smoothstep( 0.45, 0.8, barkRough * 0.6 + barkWide * 0.6 ) * ( 1.0 - barkFoot ) );
}`,wa=24;function Ta(e,t){let n=e.getIndex(),r=e.getAttribute(`position`);if(!n||!r)return null;let i=new Uint32Array(r.count).map((e,t)=>t),a=e=>{for(;i[e]!==e;)i[e]=i[i[e]],e=i[e];return e};for(let e=0;e<n.count;e+=3){let t=a(n.getX(e));i[a(n.getX(e+1))]=t,i[a(n.getX(e+2))]=t}let o=new Map;for(let e=0;e<n.count;e+=3){let t=a(n.getX(e)),r=o.get(t);r?r.push(e):o.set(t,[e])}if(o.size<wa)return null;let s=new Float32Array(r.count*3);for(let e=0;e<r.count;e++)s.set([r.getX(e),r.getY(e),r.getZ(e)],e*3);let c=1/Math.sqrt(t),l=[],u=0;for(let e of o.values()){if((u+=t)<1)continue;--u;let r=new Set;for(let t of e)for(let e=0;e<3;e++)r.add(n.getX(t+e));let i=[0,0,0];for(let e of r)for(let t=0;t<3;t++)i[t]+=s[e*3+t]/r.size;for(let e of r)for(let t=0;t<3;t++)s[e*3+t]=i[t]+(s[e*3+t]-i[t])*c;for(let t of e)l.push(n.getX(t),n.getX(t+1),n.getX(t+2))}let d=new M;for(let[t,n]of Object.entries(e.attributes))t!==`position`&&d.setAttribute(t,n);return d.setAttribute(`position`,new N(s,3)),d.setIndex(l),d}var Ea=new Map;function eo(e){let t=Ea.get(e)??new p({name:`depth-${e}`});return Ea.set(e,t),t}var to=class{frustum=new g;matrix=new u;toSun=new E;sides=[];follow(e,t,n){e.updateMatrixWorld(),this.frustum.setFromProjectionMatrix(this.matrix.multiplyMatrices(e.projectionMatrix,e.matrixWorldInverse)),this.toSun.crossVectors(n,t),this.sides=this.frustum.planes.filter(e=>e.normal.dot(this.toSun)>=0)}touches(e,t,n,r){for(let{normal:i,constant:a}of this.sides)if(i.x*e+i.y*t+i.z*n+a<-r)return!1;return!0}sees(e,t,n,r){for(let{normal:i,constant:a}of this.frustum.planes)if(i.x*e+i.y*t+i.z*n+a<-r)return!1;return!0}},no=150,ro=48,io=30,ao=1.5,oo=45,so=.4,co=100,lo=62,uo=/^far_/,fo=/^close_/,po=.8,mo=.999,ho=0,go=1,_o=2,vo=3,yo=1500,bo=new E(0,1,0),xo=e=>e[7]??1;function So([e,,t],n){let r=Math.sin(e*12.9898+t*78.233)*43758.5453;return Math.floor((r-Math.floor(r))*n)}var Co=class{root=new b;lampPositions=[];kinds=[];byName=new Map;thinned=[];darks=new Map;frustum=new g;projection=new u;eye=new E(1/0);sun=new E(1/0);sunUp=new E;look=new E;lastLook=new E;zoom=0;lastDetail=0;constructor(e,t,n){this.root.name=`props`,e.updateMatrixWorld(!0);let{instances:r={},settled:i=[]}=e.getObjectByName(`laid`)?.userData??{},a=Object.entries(t).map(([e,t])=>[e,t.map(e=>function(e,t){let n=t.find(([t,n])=>Math.abs(t-e[0])<.02&&Math.abs(n-e[2])<.02);if(!n)return e;let[r,i,a,o,s,c,l,...u]=e;return[r+n[2],i+n[3],a+n[4],o,s,n[5]??c??0,n[6]??l??0,...u]}(e,i))]);for(let[t,i]of[...a,...Object.entries(r)]){let r=e.getObjectByName(t);if(!r){console.warn(`props.glb has no node "${t}", so ${i.length} placed items are skipped.`);continue}let a=[r];for(let n;n=e.getObjectByName(`${t}~${a.length}`);)a.push(n);a.forEach((e,r)=>{let o=a.length===1?i:i.filter(e=>So(e,a.length)===r);if(o.length===0&&r>0)return;let s=this.place(e,o,n);this.kinds.push(s),this.byName.set(r===0?t:`${t}~${r}`,s)})}}addClose(e){e.updateMatrixWorld(!0);let t=[];for(let[n,r]of this.byName){let i=e.getObjectByName(n),a=[];i?.traverse(e=>{I(e)&&a.push(e)}),i&&a.length>0&&t.push({kind:r,layers:r.refine(a,new u().copy(i.matrixWorld).invert())})}return{meshes:t.flatMap(({layers:e})=>e.map(({mesh:e})=>e)),show:()=>{for(let{kind:e,layers:n}of t)e.close.push(...n);this.eye.set(1/0,1/0,1/0)}}}detail=1;update(e,t){e.updateMatrixWorld(),e.getWorldDirection(this.look);let{elements:n}=e.projectionMatrix,r=this.look.dot(this.lastLook)>mo?this.eye:null;if(!(r&&r.distanceTo(e.position)<po&&this.sun.distanceTo(t.center)<po*2&&this.sunUp.distanceTo(t.up)<.001&&this.zoom===n[0]&&this.lastDetail===this.detail)){this.eye.copy(e.position),this.sun.copy(t.center),this.sunUp.copy(t.up),this.lastLook.copy(this.look),this.zoom=n[0],this.lastDetail=this.detail,this.frustum.setFromProjectionMatrix(this.projection.multiplyMatrices(e.projectionMatrix,e.matrixWorldInverse));for(let e of this.kinds)this.sort(e,t)}}dispose(){for(let{close:e,near:t,far:n,shadow:r}of this.kinds)for(let{mesh:i}of[...e,...t,...n,...r])i.dispose();for(let e of this.thinned)e.dispose();for(let e of this.darks.values())e.dispose();this.root.removeFromParent()}sort(e,t){let{spheres:n,close:r,near:i,far:a,shadow:o}=e,{x:s,y:c,z:l}=this.eye,{planes:u}=this.frustum,d=Math.min(this.detail<.5?110:1/0,e.range*(.4+.6*this.detail)),f=a.length>0?e.lodRange*this.detail:1/0,p=r.length>0&&this.detail>=.5?e.closeRange*this.detail:-1/0,m=t.range+po*3;e.roles.fill(ho);let h=0,g=0,_=0,v=0;for(let r=0;r<n.length;r+=4){let i=n[r],a=n[r+1],y=n[r+2],b=n[r+3],x=Math.sqrt((i-s)**2+(a-c)**2+(y-l)**2)-b;if(x>d)continue;let S=r/4*16,C=b+2+.05*Math.max(x,0);if(o.length>0&&x<e.shadowRange){let e=i-t.center.x,n=a-t.center.y,r=y-t.center.z,s=Math.abs(e*t.right.x+n*t.right.y+r*t.right.z),c=Math.abs(e*t.up.x+n*t.up.y+r*t.up.z);s<m+b&&c<m+b&&(t.reach?.touches(i,a,y,C)??!0)&&To(o,S,v++)}u.some(({normal:e,constant:t})=>e.x*i+e.y*a+e.z*y+t<-C)||(e.roles[r/4]=x>f?go:x<p?vo:_o,x>f?_++:x<p?h++:g++)}let y=g>0&&_>0&&_*(wo(i)-wo(a))<yo*a.length,b=h>0&&g>0&&!(_>0&&y)&&g*(wo(r)-wo(i))<yo*i.length;h=g=_=0;for(let t=0;t<e.roles.length;t++){let n=e.roles[t];n!==ho&&(n===go&&y&&(n=_o),n===_o&&b&&(n=vo),n===go?To(a,t*16,_++):n===_o?To(i,t*16,g++):To(r,t*16,h++))}Eo(r,h),Eo(i,g),Eo(a,_),Eo(o,v)}dark(e){let t=this.darks.get(e)??new nt({name:`shadow`,side:e});return this.darks.set(e,t),t}place(e,t,n){let r=[],i=[],a=[];e.traverse(e=>{I(e)&&!un(e,/^COL_/)&&(un(e,uo)?i:un(e,fo)?a:r).push(e)});let o=new u().copy(e.matrixWorld).invert(),s=new me;for(let e of r)s.expandByObject(e);let c=s.getSize(new E).length(),l=s.getCenter(new E).applyMatrix4(o),d=r.filter(e=>L(e).some(e=>e.name.startsWith(`LAMP_`))).map(e=>new me().setFromObject(e).getCenter(new E).applyMatrix4(o)),p=new Float32Array(t.length*4),h=[],g=new E,_=new E,y=new P,b=new P,x=new E;t.forEach(([e,t,n,r,i,a=0,o=0],s)=>{y.setFromUnitVectors(bo,x.set(-a,1,-o).normalize()).multiply(b.setFromAxisAngle(bo,r));let f=new u().compose(g.set(e,t,n),y,_.setScalar(i));h.push(f),g.copy(l).applyMatrix4(f),p.set([g.x,g.y,g.z,c/2*i],s*4);for(let e of d)this.lampPositions.push(e.clone().applyMatrix4(f))});let C=new u,w=new u,T=(e,r,i,a=o)=>{let s=new Float32Array(t.length*16);C.multiplyMatrices(a,e.matrixWorld),L(e).some(xa)&&function(e){let t=e.elements,n=Math.hypot(t[0],t[1],t[2]);if(n>.02)return;na.uWindRoot.value.set(-t[12],-t[13],-t[14],0);let{value:r}=na.uWindUnits;r.x===0?r.set(n,n):r.set(Math.min(r.x,n),Math.max(r.y,n))}(C),h.forEach((e,t)=>w.multiplyMatrices(e,C).toArray(s,t*16));let c=new S(r,e.material,t.length);c.instanceMatrix.setUsage(v),c.frustumCulled=!1,c.castShadow=i,c.receiveShadow=!0,n.useFoliageShadow(c),i&&es(c),i&&!c.customDepthMaterial&&ts(e)!==null&&(c.customDepthMaterial=eo(`copies`)),this.root.add(c);let l=!i&&(t.some(e=>xo(e)!==1)||L(e).some(e=>e.name.startsWith(`GOODS_`)))?Float32Array.from({length:t.length*3},(e,n)=>xo(t[Math.floor(n/3)])):null;return l&&(c.instanceColor=new f(l.slice(),3).setUsage(v)),{mesh:c,all:s,bright:l}},D=t.length>0&&t.every(e=>xo(e)!==1),O={refine:(e,t)=>e.map(e=>{let n=T(e,e.geometry,!1,t);return n.mesh.visible=!1,n}),spheres:p,roles:new Uint8Array(t.length),range:D?Math.min(c*no,oo):c*no,shadowRange:c<ao&&!r.some(e=>L(e).some(xa))?c*io:1/0,closeRange:Math.min(c*26,8+c*3.5),lodRange:e.name.startsWith(`palm_`)?lo:ro,close:[],near:[],far:[],shadow:[]},ee=i.length>0,k=new Map;for(let e of i.length>0?[]:r){let t=(e.geometry.index?.count??0)/3>=co&&L(e).every(xa)?Ta(e.geometry,so):null;t&&(k.set(e,t),this.thinned.push(t),ee=!0)}for(let e of a)O.close.push(T(e,e.geometry,!1));for(let e of r)O.near.push(T(e,e.geometry,!1));let A=i.length>0?i:r;for(let e of ee?A:[])O.far.push(T(e,k.get(e)??e.geometry,!1));let Z=new Map;for(let e of A){if(!e.castShadow||D)continue;let t=ts(e);t===null?O.shadow.push(T(e,k.get(e)??e.geometry,!0)):Z.set(t,[...Z.get(t)??[],e])}for(let[t,n]of Z){if(n.length===1){O.shadow.push(T(n[0],n[0].geometry,!0));continue}let r=ns(n,o);this.thinned.push(r);let i=new m(r,this.dark(t));i.matrixWorld.copy(e.matrixWorld),O.shadow.push(T(i,r,!0))}return O}},wo=e=>e.reduce((e,{mesh:{geometry:t}})=>e+(t.index?.count??t.getAttribute(`position`).count)/3,0);function To(e,t,n){for(let{mesh:r,all:i,bright:a}of e){let e=r.instanceMatrix.array;for(let r=0;r<16;r++)e[n*16+r]=i[t+r];if(a&&r.instanceColor)for(let e=0;e<3;e++)r.instanceColor.array[n*3+e]=a[t/16*3+e]}}function Eo(e,t){for(let{mesh:n}of e)n.visible=t>0,n.count=t,t!==0&&(n.instanceMatrix.clearUpdateRanges(),n.instanceMatrix.addUpdateRange(0,t*16),n.instanceMatrix.needsUpdate=!0,n.instanceColor&&(n.instanceColor.needsUpdate=!0))}function es(e){e.layers.set(1)}function ts(e){let t=L(e),[n]=t;return t.length>1||e.customDepthMaterial||xa(n)||n.transparent||n.alphaTest>0||n.alphaToCoverage?null:n.shadowSide??n.side}function ns(e,t){let n=[],r=[],i=new E,a=new u;for(let o of e){let{geometry:e}=o,s=e.getAttribute(`position`);a.multiplyMatrices(t,o.matrixWorld);let c=n.length/3,l=a.determinant()<0;for(let e=0;e<s.count;e++)n.push(...i.fromBufferAttribute(s,e).applyMatrix4(a).toArray());let u=e.index?.count??s.count;for(let t=0;t<u;t++){let n=l?t-t%3+(2-t%3):t;r.push(c+(e.index?.getX(n)??n))}}return new M().setAttribute(`position`,new ae(n,3)).setIndex(r)}var rs=new Set([`f8`,`m8`,`m9`,`m10`,`f11`,`f12`,`m12`]),is=4,as={f2:[.231,.133,.076],f3:[.392,.246,.156],f4:[.376,.235,.147],f5:[.283,.165,.095],f6:[.356,.216,.136],f7:[.366,.227,.141],f8:[.332,.202,.122],f9:[.216,.127,.072],f10:[.275,.159,.091],f11:[.209,.12,.067],f12:[.296,.175,.102],m2:[.22,.125,.072],m3:[.381,.238,.15],m4:[.392,.242,.156],m5:[.299,.173,.101],m6:[.27,.156,.089],m7:[.348,.207,.127],m8:[.268,.161,.092],m9:[.288,.167,.097],m10:[.371,.227,.141],m11:[.275,.165,.091],m12:[.314,.184,.109]},os=[`f2 f3 f4 f5`,`f6 f7 f8 f9`,`f10 f11 f12`,`m2 m3 m4 m5`,`m6 m7 m8 m9`,`m10 m11 m12`].map(e=>e.split(` `)),ss=`m12`,cs=7,ls=new Set([`f6`,`m4`,`m11`]);function us(e){let t=os.findIndex(t=>t.includes(e));return t<0||e===ss?[e]:(t%3==0?os.slice(t,t+3).flat():os[t]).filter(e=>e!==ss)}function ds(e,t=0){let n=e.map(e=>rs.has(e.model)||e.acts.some(([,e])=>e.startsWith(`Volley`))?[e.model]:us(e.model)),r=e.map((t,n)=>e.flatMap((e,r)=>{let i=Math.hypot(t.position[0]-e.position[0],(t.position[1]-e.position[1])*2,t.position[2]-e.position[2]);return n!==r&&i<cs?[{j:r,weight:1/(.15+i*i)}]:[]})),i=n.map(e=>e.length===1?e[0]:null),a=new Map,o=(e,t)=>void a.set(e,(a.get(e)??0)+t);i.forEach(e=>e&&o(e,1));let s=(e,n)=>{let r=Math.sin((e+t*57)*12.9898+n*78.233)*43758.5453;return r-Math.floor(r)};for(let t=0;t<3;t++)e.forEach((e,t)=>{if(n[t].length===1)return;let c=i[t];c&&o(c,-1);let l=n[t][0],u=1/0;n[t].forEach((e,n)=>{let o=r[t].reduce((t,{j:n,weight:r})=>i[n]===e?t+r:t,0)+(a.get(e)??0)*.03+s(t,n)*.05;o>=u||(u=o,l=e)}),i[t]=l,o(l,1)});return e.map((e,t)=>({...e,head:i[t]??e.model,glasses:ls.has(i[t]??e.model)&&s(t,41)<.8}))}var fs=.1,ps=1.9,ms=1.15,hs=.35,gs=42,_s=22,vs=420,ys=130,bs=240,xs=[`#e9e7e1`,`#2f4a63`,`#7c2f30`,`#33383d`,`#59704f`,`#c9a13f`,`#8fa3b3`,`#b4573a`,`#54476a`,`#d8c9ae`,`#1f6a68`,`#a7a39b`],Ss=90,Cs=.35,ws=new E(0,1,0);function Ts(e){let{points:t}=e,n=0,r=t.map((e,r)=>r===0?0:n+=Math.hypot(e[0]-t[r-1][0],e[2]-t[r-1][2])),i=Math.floor(n)+1,a={id:e.id,n:i,x:new Float32Array(i),y:new Float32Array(i),z:new Float32Array(i),v:new Float32Array(i),tilt:new Float32Array(i),spec:e,beside:null,line:e.line??0,give:[],due:0},o=0;for(let e=0;e<i;e++){for(;o<t.length-2&&r[o+1]<=e;)o++;let n=(e-r[o])/Math.max(1e-6,r[o+1]-r[o]),[i,s]=[t[o],t[o+1]];a.x[e]=i[0]+(s[0]-i[0])*n,a.y[e]=i[1]+(s[1]-i[1])*n,a.z[e]=i[2]+(s[2]-i[2])*n,a.v[e]=i[3]+(s[3]-i[3])*n,a.tilt[e]=(i[4]??0)*(1-n)+(s[4]??0)*n}return a}var Es=class{name;kind;look;paint;road;at;v;a=0;turned=0;side=0;home=0;x=0;y=0;z=0;yaw=0;climb=0;roll=0;frontLean=0;rearLean=0;steer=0;idle=0;calm;blink=0;body;stops=[];aim=0;late;nod=0;nodding=0;lean=0;pace;moto;length;width;constructor(e,t,n,r,i,a,o){this.name=e,this.kind=t,this.look=n,this.paint=r,this.road=i,this.at=a,[this.length,this.width]=t.size,this.pace=t.pace*(.93+o()*.15),this.moto=e===`motorcycle`,this.v=i.v[Math.min(i.n-1,Math.floor(a))]*this.pace,this.moto&&i.line&&(this.home=this.side=this.aim=i.line*(o()<.6?1.6:-.9)),this.calm=2+o()*6,this.late=o()*fs;let s=Math.max(2,Math.ceil(this.length/2))+1;this.body=new Float32Array(s*2);for(let t of i.spec.stops??[])t.at>a+25&&(!t.who||t.who.includes(e))&&o()<t.share&&this.stops.push({at:t.at,aside:t.aside,seconds:t.wait[0]+o()*(t.wait[1]-t.wait[0])});this.settle()}settle(){let[,,,e,t]=this.kind.size;nc(this.road,this.at+e,this.side,ec),nc(this.road,this.at+t,this.side,tc);let n=e-t;this.yaw=Math.atan2(ec.x-tc.x,ec.z-tc.z);let r=-t/n;this.x=tc.x+(ec.x-tc.x)*r,this.y=tc.y+(ec.y-tc.y)*r,this.z=tc.z+(ec.z-tc.z)*r,this.climb=Math.atan2(ec.y-tc.y,n);let i=tc.tilt+(ec.tilt-tc.tilt)*r;this.roll=Math.atan(i),this.frontLean=ec.tilt-i,this.rearLean=tc.tilt-i,this.steer=Math.atan2(Math.sin(ec.yaw-this.yaw),Math.cos(ec.yaw-this.yaw));let a=Math.sin(this.yaw),o=Math.cos(this.yaw),s=this.body.length/2;for(let e=0;e<s;e++){let t=(e/(s-1)-.5)*this.length;this.body[e*2]=this.x+a*t,this.body[e*2+1]=this.z+o*t}}},ec={x:0,y:0,z:0,yaw:0,tilt:0},tc={x:0,y:0,z:0,yaw:0,tilt:0};function nc(e,t,n,r){let i=R(t,0,e.n-1.001),a=Math.floor(i),o=i-a,s=e.x[a+1]-e.x[a],c=e.z[a+1]-e.z[a],l=Math.hypot(s,c)||1;s/=l,c/=l,r.x=e.x[a]+(e.x[a+1]-e.x[a])*o-c*n,r.tilt=e.tilt[a]+(e.tilt[a+1]-e.tilt[a])*o,r.y=e.y[a]+(e.y[a+1]-e.y[a])*o-r.tilt*n,r.z=e.z[a]+(e.z[a+1]-e.z[a])*o+s*n,r.yaw=Math.atan2(s,c)}var V={at:0,side:0};function rc(e,t,n,r,i){let a=Math.max(0,Math.floor(r)),o=Math.min(e.n-1,Math.floor(i));if(o-a<2)return!1;let s=1/0,c=a;for(let r=a;r<o;r++){let i=(e.x[r]-t)**2+(e.z[r]-n)**2;i>=s||(s=i,c=r)}if(c===a||c===o-1)return!1;let l=e.x[c+1]-e.x[c-1],u=e.z[c+1]-e.z[c-1],d=Math.hypot(l,u)||1;l/=d,u/=d;let f=t-e.x[c],p=n-e.z[c];return V.at=c+f*l+p*u,V.side=p*l-f*u,!0}var ic=e=>{let t=R(e,0,1);return t*t*(3-2*t)},ac=class{data;share;looks;vehicles=[];walkers=[];roads;random;free={gap:0,speed:0};constructor(e,t=1,n=7,r=()=>1){this.data=e,this.share=t,this.looks=r,this.random=il(n),this.roads=e.routes.map(Ts);let i=new Map(this.roads.map(e=>[e.id,e]));for(let e of this.roads){e.beside=i.get(e.spec.beside??``)??null;for(let t of e.spec.give??[]){let n=i.get(t.to);n&&e.give.push({at:t.at,to:n,span:t.span,way:t.way})}}for(let e of this.roads){for(let t=e.n-20;t>10;t-=e.beside?Math.max(14,this.pause(e)*10.5):Math.max(200,this.pause(e)*10)){let n=Math.floor(t);(e.beside||t<380)&&!this.vehicles.some(t=>Math.hypot(t.x-e.x[n],t.z-e.z[n])<13)&&this.enter(e,t)}e.due=this.pause(e)}}move(e){for(let t of this.vehicles)t.late+=e,t.late<.099999||(t.late=Math.min(t.late-fs,fs),this.think(t));for(let t=this.vehicles.length-1;t>=0;t--){let n=this.vehicles[t],r=Math.max(0,n.v+n.a*e),i=(n.v+r)/2*e;n.v=r<.03&&n.a<=0?0:r,n.at+=i,n.turned+=i;let a=(n.aim-n.side)*Math.min(1,e*1.4)*Math.min(1,n.v/3);n.side+=R(a,-1.3*e,1.3*e),n.idle=n.v>.3?0:n.idle+e;let o=n.yaw;n.settle(),this.sway(n,e,e>0?Math.atan2(Math.sin(n.yaw-o),Math.cos(n.yaw-o))/e:0),n.at>n.road.n-n.length/2-2&&this.vehicles.splice(t,1)}for(let t of this.roads)t.due-=e,t.due>0||this.vehicles.length>=Ss||this.vehicles.some(e=>Math.hypot(e.x-t.x[4],e.z-t.z[4])<e.length/2+9)||(this.enter(t,3.5),t.due=this.pause(t))}sway(e,t,n){let r=e.moto?.004:.0075,i=Math.max(1,Math.ceil(t/.02)),a=t/i;for(let t=0;t<i;t++)e.nodding+=((-e.a*r-e.nod)*95-e.nodding*6.5)*a,e.nod+=e.nodding*a;let o=e.moto?R(-Math.atan(e.v*n/9.81),-.45,.45):R(e.v*n*.011,-.04,.04);e.lean+=(o-e.lean)*Math.min(1,t*5)}pause(e){return 1.8-Math.log(1-this.random()*.999)*Math.max(.1,e.spec.every/this.share-1.8)}enter(e,t){let n=Object.keys(this.data.kinds).filter(t=>!e.spec.who||e.spec.who.includes(t)),r=n[this.pick(n.map(e=>this.data.kinds[e].share))],i=this.data.kinds[r];this.vehicles.push(new Es(r,i,Math.floor(this.random()*this.looks(r)),this.pick(i.paint.map(e=>e[2])),e,t,this.random))}pick(e){let t=this.random()*e.reduce((e,t)=>e+t,0);for(let n=0;n<e.length;n++)if((t-=e[n])<0)return n;return e.length-1}look(e,t,n,r){let i=14+e.v*3.2+e.length/2,a=1/0,o=0;for(let s of this.vehicles){if(s===e||Math.abs(s.x-e.x)>i+8||Math.abs(s.z-e.z)>i+8||!rc(t,s.x,s.z,n-4,n+i)||V.at<n+.3)continue;let c=(e.width+s.width)/2+(e.moto||s.moto?.18:hs);for(let l=0;l<s.body.length;l+=2){if(!rc(t,s.body[l],s.body[l+1],n-2,n+i)||V.at<=n||Math.abs(V.side-r)>=c)continue;let u=V.at-n-e.length/2;if(u>=a)continue;a=u;let d=R(Math.floor(V.at),0,t.n-2);o=s.v*Math.cos(s.yaw-Math.atan2(t.x[d+1]-t.x[d],t.z[d+1]-t.z[d]))}}for(let s of this.walkers){if(Math.abs(s.x-e.x)>i||Math.abs(s.z-e.z)>i||Math.abs(s.y-e.y)>3)continue;let c=s.vx!==0||s.vz!==0?4:1;for(let l=0;l<c;l++){let c=l*.8;if(!rc(t,s.x+s.vx*c,s.z+s.vz*c,n-2,n+i)||V.at<n+e.length/2-.5||Math.abs(V.side-r)>e.width/2+(l===0?.6:.3))continue;let u=V.at-n-e.length/2-.9;u<a&&(a=u,o=0)}}return this.free.gap=a,this.free.speed=Math.max(0,o),this.free}pull(e,t,n,r){let{pull:i}=e.kind,a=1-(e.v/Math.max(r,.1))**4;if(t===1/0)return i*Math.max(a,-1.5);let o=ps*(e.moto?.7:1)+Math.max(0,e.v*ms+e.v*(e.v-n)/(2*Math.sqrt(i*2)));return Math.max(i*Math.min(a,1-(o/Math.max(t,.1))**2),-7)}think(e){let t=e.road,n=t.v[R(Math.floor(e.at),0,t.n-1)]*e.pace,r=e.at+e.length/2,{gap:i,speed:a}=this.look(e,t,e.at,e.side),o=this.pull(e,i,a,n),s=e.home,c=ps*(e.moto?.7:1),l=e.stops[0];if(l){let t=l.at-r;t<30&&l.aside&&(s=l.aside*ic((30-t)/22)),t<45&&(o=Math.min(o,this.pull(e,Math.max(t,.05)+c-.2,0,n))),t<1.2&&e.v<.15?(l.seconds-=fs,l.seconds<=0&&e.stops.shift()):t<-2&&e.stops.shift()}for(let i of t.give){let t=i.at-r;if(t<=-.8||t>=28)continue;let a=Math.max(t,0)+i.way+e.length+1,s=e.kind.pull*.8,l=1.4+Math.min(a/Math.max(2.5,e.v),(Math.sqrt(e.v**2+2*s*a)-e.v)/s);this.vehicles.some(t=>t!==e&&t.road===i.to&&t.at>i.span[0]-Math.max(t.v,1)*l-t.length/2-2&&t.at<i.span[1]+t.length/2+.5&&!(t.v<.2&&(t.at<i.span[0]-6||t.idle>8&&e.idle>t.idle)))&&(o=Math.min(o,this.pull(e,Math.max(t,.05)+c-.4,0,n)))}e.calm-=fs,t.beside&&e.calm<0&&!l&&e.v<n*.75&&i<30&&(e.v>1.5||i>6)&&e.at>30&&e.at<t.n-60&&this.change(e,o,n),e.aim=this.taken(e,s)?e.side:s,e.a+=(Math.max(o,-7)-e.a)*.55,e.blink=this.signal(e,l!==void 0&&l.at-r<28&&l.aside>0)}signal(e,t){if(t)return-1;if(e.road.beside)return Math.abs(e.aim-e.side)>1?Math.sign(e.side-e.aim):0;let n=R(Math.floor(e.at),0,e.road.n-2),r=Math.min(e.road.n-2,n+9+Math.floor(e.v*2.5)),i=t=>Math.atan2(e.road.x[t+1]-e.road.x[t],e.road.z[t+1]-e.road.z[t]),a=i(r)-i(n),o=Math.atan2(Math.sin(a),Math.cos(a));return Math.abs(o)>.6?Math.sign(o):0}taken(e,t){if(Math.abs(t-e.side)<.05)return!1;let n=t>e.side?1:-1;return this.vehicles.some(r=>{if(r===e||Math.abs(r.x-e.x)>12||Math.abs(r.z-e.z)>12||!rc(e.road,r.x,r.z,e.at-14,e.at+14))return!1;let i=(V.side-e.side)*n;return Math.abs(V.at-e.at)<(e.length+r.length)/2+.6&&i>0&&i<(e.width+r.width)/2+.35+Math.abs(t-e.side)})}change(e,t,n){let r=e.road.beside;if(e.calm=1,!r||!rc(r,e.x,e.z,e.at-25,e.at+25))return;let{at:i,side:a}=V,{gap:o,speed:s}=this.look(e,r,i,0);if(o<5||this.pull(e,o,s,n)<t+.5)return;for(let t of this.vehicles)if(!(t===e||Math.abs(t.x-e.x)>45||!rc(r,t.x,t.z,i-45,i+e.length))&&Math.abs(V.side)<1.9&&i-V.at<(e.length+t.length)/2+3+Math.max(0,t.v-e.v)*2.5+t.v*.4)return;let c=e.home*e.road.line>0;e.road=r,e.at=i,e.side=a,e.stops=[],e.calm=7,e.home!==0&&(e.home=r.line*(c?1.6:-.9))}},oc=[`head`,`tail`,`left`,`right`],sc=class{root=new b;drivers;detail=1;looks=new Map;batches=[];slots=new Map;shine;beams;frustum=new g;projection=new u;paints=new Map;lastSeen=new WeakMap;figures=[];people=null;riders=new WeakMap;clock=0;constructor(e,t,n,r=1){this.root.name=`traffic`,t.updateMatrixWorld(!0);let i=new Map;t.traverse(e=>{if(I(e))for(let t of L(e))i.set(t.name,t)});let a=Object.keys(e.kinds),o=new Map(a.map(e=>[e,Cc(t,`drive_${e}`)])),s=new Map,c=(e,t)=>{let n=s.get(e)??[];return s.set(e,n),n.push(t)-1},l=new Map;for(let[e,t]of o)l.set(e,t.map(e=>{let t=t=>wc(e,t),n=[],r=t(`far_`),i=t(`close_body`),a=e=>L(e)[0].name,o=t(`body`);for(let t of new Set([...o,...i].map(a))){let[s,l,u]=[i,o,r].map(e=>e.find(e=>a(e)===t)),d=(t,n)=>n?c(t,el(n,e)):-1;for(let[e,r]of t.startsWith(`CARPAINT`)?[[`CARPAINT_0`,0],[`CARPAINT_1`,1]]:[[t,null]]){let t=d(e,l);n.push({material:e,metal:r,near:t,far:u?d(e,u):t,close:i.length>0?d(e,s):t})}}let s=n=>[0,1,2].flatMap(r=>{let i=t(`${n}${r}`).map(t=>({material:a(t),shape:el(t,e)}));if(i.length===0)return[];let o=new me;for(let{shape:e}of i)o.union(new me().setFromBufferAttribute(e.getAttribute(`position`)));let s=o.getCenter(new E),l=Math.abs(s.y)>.05?s:null;if(l)for(let{shape:e}of i)e.translate(-l.x,-l.y,-l.z);return[{shapes:i.map(({material:e,shape:t})=>({material:e,geometry:c(e,t)})),hub:l,radius:(o.max.y-o.min.y)/2}]}),l=s(`wheel`),u=s(`close_wheel`),d=Object.fromEntries(oc.map(n=>{let r=t(`glow_${n}`)[0];return[n,r?c(`glow`,el(r,e)):-1]}));return{parts:n,wheels:l,closeWheels:u.length>0?u:l,glow:d,seats:e.userData.seats??[]}}));let u=[];for(let e=0;;e++){let n=t.getObjectByName(`rider_${e}`);if(!n)break;let r=[`close_`,`near_`,`far_`].map(e=>wc(n,e)[0]);r.every(e=>e!==void 0)&&u.push({node:n,shapes:r.map(e=>c(tl,el(e,n)))})}let d=new Map;for(let[e,t]of s){let r=e===`glow`?new nt({polygonOffset:!0,polygonOffsetFactor:-2}):(i.get(e)??i.get(`CARPAINT_0`)??new A).clone();r.name=e,e===tl&&nl(r),e===`CARPAINT_1`&&(r.metalness=Cs);for(let e of[r.map,r.roughnessMap])e&&(e.anisotropy=4);for(let e of t)r.vertexColors&&!e.getAttribute(`color`)&&e.setAttribute(`color`,new N(new Float32Array(e.getAttribute(`position`).count*4).fill(1),4));let a=[`position`,`normal`,`uv`,...t.every(e=>e.getAttribute(`color`))&&r.vertexColors?[`color`]:[]];for(let e of t)for(let t of Object.keys(e.attributes))a.includes(t)||e.deleteAttribute(t);let o=new Se(e===`VEHICLE_parts`?450:e===`glow`?270:e===tl?bs:Ss,Sc(t,e=>e.getAttribute(`position`).count),Sc(t,e=>e.index?.count??0),r);o.name=`traffic_${e}`,o.castShadow=e!==`glow`&&!r.transparent,o.receiveShadow=e!==`glow`,o.sortObjects=!1,o.frustumCulled=!1,d.set(e,{batch:o,ids:t.map(e=>o.addGeometry(e))}),t.forEach(e=>e.dispose()),e!==`glow`&&(n(o),rl(r)),this.batches.push(o),this.slots.set(o,{ids:[],used:0}),this.root.add(o)}let f=(e,t)=>d.get(e)?.ids[t]??-1,p=e=>d.get(e).batch,m=e=>({...e,shapes:e.shapes.map(e=>({batch:p(e.material),geometry:f(e.material,e.geometry)}))});for(let[e,t]of l)this.looks.set(e,t.map(({parts:e,wheels:t,closeWheels:n,glow:r,seats:i})=>({seats:i,parts:e.map(e=>({batch:p(e.material),close:f(e.material,e.close),near:f(e.material,e.near),far:f(e.material,e.far),metal:e.metal})),wheels:t.map(m),closeWheels:n.map(m),glow:Object.fromEntries(oc.map(e=>[e,f(`glow`,r[e])]))})));this.people=d.get(tl)?.batch??null;for(let{node:e,shapes:t}of u){let{pose:n=``,who:r=``}=e.userData;this.figures.push({pose:n,who:r,shapes:t.map(e=>f(tl,e))})}this.shine=d.get(`glow`)?.batch??this.batches[0],this.beams=function(){let e=new Uint8Array(16384);for(let t=0;t<64;t++)for(let n=0;n<64;n++){let r=(n+.5)/64-.5,i=(t+.5)/64,a=e=>Math.exp(-(((r-e*(1-i*.6))/(.07+.22*i))**2)),o=255*(a(-.13)+a(.13))*.6*ic(i/.12)*(1-ic(i))**1.3;e.fill(Math.min(255,o),(t*64+n)*4,(t*64+n)*4+4)}let t=new ft(e,64,64,ot);t.magFilter=t.minFilter=ct,t.needsUpdate=!0;let n=new C(6.5,17).rotateX(-Math.PI/2).rotateY(Math.PI).translate(0,0,8.5),r=new nt({map:t,blending:2,transparent:!0,depthWrite:!1,polygonOffset:!0,polygonOffsetFactor:-3,fog:!1}),i=new Se(Ss,n.getAttribute(`position`).count,n.index?.count??0,r);return i.addGeometry(n),n.dispose(),i.name=`traffic_beams`,i.frustumCulled=!1,i.sortObjects=!1,i}(),this.slots.set(this.beams,{ids:[],used:0}),this.batches.push(this.beams),this.root.add(this.beams),this.drivers=new ac(e,r,7,e=>this.looks.get(e)?.length??1)}update(e,t,n,r,i=[]){this.root.visible=t.position.y>-40,this.root.visible&&(this.clock+=e,this.watch(e,r,i),this.drivers.move(Math.min(e,.1)),this.draw(t,n))}makeRoom(e){for(let t of this.drivers.vehicles){let n=e.x-t.x,r=e.z-t.z;if(Math.abs(n)+Math.abs(r)>t.length+1||Math.abs(e.y-t.y)>2)continue;let i=Math.sin(t.yaw),a=Math.cos(t.yaw),o=n*i+r*a,s=n*a-r*i,c=t.length/2+.32-Math.abs(o),l=t.width/2+.32-Math.abs(s);if(!(c<=0||l<=0)){if(l<c){let t=l*(s<0?-1:1);e.x+=a*t,e.z-=i*t}else{let t=c*(o<0?-1:1);e.x+=i*t,e.z+=a*t}}}}dispose(){for(let e of this.batches)e.dispose(),e.material.dispose();this.root.removeFromParent()}watch(e,t,n){let{walkers:r}=this.drivers;r.length=0;for(let t of n){let{x:n,y:i,z:a}=t.position,o=this.lastSeen.get(t),s=o&&e>0&&Math.hypot(n-o.x,a-o.z)<4*e;r.push({x:n,y:i,z:a,vx:s?(n-o.x)/e:0,vz:s?(a-o.z)/e:0}),o?o.set(n,i,a):this.lastSeen.set(t,new E(n,i,a))}t&&r.push({x:t.x,y:t.y,z:t.z,vx:0,vz:0})}draw(e,t){e.updateMatrixWorld(),this.frustum.setFromProjectionMatrix(this.projection.multiplyMatrices(e.projectionMatrix,e.matrixWorldInverse));let n=e.position,r=this.clock*1.45%1<.5;for(let e of this.slots.values())e.used=0;for(let e of this.drivers.vehicles){let i=Math.hypot(e.x-n.x,e.y-n.y,e.z-n.z);if(i>vs*(.4+.6*this.detail))continue;let a=this.looks.get(e.name)?.[e.look];if(!a)continue;let o=i<gs*this.detail+e.length,s=i<_s*this.detail+e.length/2,[,,c,l,u,d,f]=e.kind.size;gc.compose(uc.set(e.x,e.y,e.z),dc.setFromEuler(pc.set(-e.climb,e.yaw,e.roll,`YXZ`)),vc);let[p,m,h]=cc(e,this.clock,lc);_c.compose(uc.set(0,p,0),dc.setFromEuler(pc.set(e.nod+m,0,e.lean+h,`YXZ`)),vc);let g=e.moto?0:c*.25;_c.premultiply(hc.makeTranslation(0,g,0)).multiply(hc.makeTranslation(0,-g,0)).premultiply(gc);let[_,v]=e.kind.paint[e.paint];for(let e of a.parts)(e.metal===null||e.metal===+(v>.3))&&this.write(e.batch,s?e.close:o?e.near:e.far,_c,e.metal===null?bc:this.colour(_));if(this.people)for(let{figure:t,place:n,shirt:r,close:c,passenger:l}of this.ridersOf(e,a))(c?!s:l&&i>ys*this.detail)||this.write(this.people,t.shapes[s?0:o?1:2],mc.multiplyMatrices(_c,n),this.colour(r));i<gs*2.2*this.detail+12&&this.roll(e,s?a.closeWheels:a.wheels,l,u,d,f),this.shineOn(e,a,t,r),t>.02&&i<160&&a.glow.head>=0&&this.write(this.beams,0,hc.makeTranslation(0,.05,e.length/2+.3).premultiply(gc),xc.setRGB(.075,.069,.053).multiplyScalar(t*(e.moto?.5:1)))}for(let[e,t]of this.slots)t.ids.forEach((n,r)=>e.setVisibleAt(n,r<t.used)),e.visible=t.used>0}ridersOf(e,t){let n=this.riders.get(e);if(n)return n;let r=il(Math.floor(e.pace*1e7)+e.look*31+e.paint),i=[];for(let{pose:e,share:n,at:a,yaw:o=0,size:s=1,close:c=!1}of t.seats){if(r()>=n)continue;let t=e[Math.floor(r()*e.length)],l=this.figures.filter(e=>e.pose===t&&!i.some(t=>t.figure.who===e.who));if(l.length===0)continue;let d=new u().compose(new E(...a),new P().setFromAxisAngle(ws,o),new E(s,s,s));i.push({figure:l[Math.floor(r()*l.length)],place:d,shirt:xs[Math.floor(r()*xs.length)],close:c,passenger:t===`sit`||t===`phone`})}return this.riders.set(e,i),i}roll(e,t,n,r,i,a){if(t.length===0)return;if(t[0].hub){for(let{hub:n,radius:r,shapes:i}of t){if(!n)continue;let t=n.z>0;dc.setFromEuler(pc.set(0,t?e.steer*1.25:0,0)).multiply(fc.setFromAxisAngle(yc,e.turned/r)),mc.compose(uc.set(n.x,n.y+n.x*(t?e.frontLean:e.rearLean),n.z),dc,vc).premultiply(gc);for(let e of i)this.write(e.batch,e.geometry,mc,bc)}return}let o=e.turned/a,s=i===0,c=s?_c:gc;for(let l=0;l<(s?2:4);l++){let u=s?l===0:l<2,d=l%2==0,f=t[Math.min(s?l:0,t.length-1)];dc.setFromEuler(pc.set(0,u?e.steer*1.25:0,0)),dc.multiply(fc.setFromAxisAngle(yc,o)),!s&&!d&&dc.multiply(fc.setFromAxisAngle(ws,Math.PI));let p=s?0:d?i:-i;mc.compose(uc.set(p,a+p*(u?e.frontLean:e.rearLean),u?n:r),dc,vc).premultiply(c);for(let e of f.shapes)this.write(e.batch,e.geometry,mc,bc)}}shineOn(e,t,n,r){let i=Math.max(n*9,e.moto?3.2:0);i>.2&&this.write(this.shine,t.glow.head,_c,xc.setRGB(i,i*.93,i*.76));let a=e.a<-.45||e.v<.15?2.6:0,o=Math.max(n*.9,a);o>.05&&this.write(this.shine,t.glow.tail,_c,xc.setRGB(o,o*.035,o*.03)),e.blink!==0&&r&&this.write(this.shine,t.glow[e.blink>0?`left`:`right`],_c,xc.setRGB(3.4,1.25,.08))}write(e,t,n,r){let i=this.slots.get(e);if(!i||t<0||i.used>=e.maxInstanceCount)return;i.used===i.ids.length&&i.ids.push(e.addInstance(t));let a=i.ids[i.used++];e.setGeometryIdAt(a,t),e.setMatrixAt(a,n),e.setColorAt(a,r)}colour(e){let t=this.paints.get(e);return t||this.paints.set(e,t=new F(e)),t}};function cc(e,t,n){let r=Math.min(1,e.v/7)*(e.moto?.6:e.name===`jeepney`||e.name===`truck`||e.name===`tricycle`?1.7:1),i=e.at,a=e.pace*90,o=e.v<.3&&(e.name===`jeepney`||e.name===`truck`||e.name===`tricycle`||e.moto)?1:0;return n[0]=r*(.0065*Math.sin(i*.83)+.0045*Math.sin(i*1.9+a)+.0012*Math.sin(i*5.3)),n[1]=r*(.0035*Math.sin(i*.71+a)+.002*Math.sin(i*2.1)),n[2]=r*(.0045*Math.sin(i*.57+a*2)+.003*Math.sin(i*1.7))+o*.0011*Math.sin(t*58+a),n}var lc=[0,0,0],uc=new E,dc=new P,fc=new P,pc=new ye,mc=new u,hc=new u,gc=new u,_c=new u,vc=new E(1,1,1),yc=new E(1,0,0),bc=new F(1,1,1),xc=new F,Sc=(e,t)=>e.reduce((e,n)=>e+t(n),0);function Cc(e,t){let n=[];for(let r=0;;r++){let i=e.getObjectByName(r===0?t:`${t}_${r}`);if(!i)return n;n.push(i)}}function wc(e,t){let n=[];for(let r of e.children)r.name.startsWith(t)&&r.traverse(e=>{I(e)&&n.push(e)});return n}var Tc=new WeakMap;function*Ec({kinds:e},t){t.updateMatrixWorld(!0);for(let n of Object.keys(e))for(let e of Cc(t,`drive_${n}`))for(let t of wc(e,``)){let n=el(t,e);n.computeBoundingBox(),n.computeBoundingSphere(),Tc.set(t,n),yield}}function el(e,t){let n=Tc.get(e);if(n)return n.clone();let{geometry:r}=e,i=new M,a=r.getAttribute(`position`).count;for(let[e,t]of[[`position`,3],[`normal`,3],[`uv`,2],[`color`,4]]){let n=r.getAttribute(e);if(!n&&e===`color`)continue;let o=new Float32Array(a*t).fill(+(e===`color`));if(n)for(let e=0;e<a;e++)for(let r=0;r<Math.min(t,n.itemSize);r++)o[e*t+r]=n.getComponent(e,r);i.setAttribute(e,new N(o,t))}let o=r.index;return i.setIndex(new N(Uint32Array.from({length:o?.count??a},(e,t)=>o?.getX(t)??t),1)),i.applyMatrix4(new u().copy(t.matrixWorld).invert().multiply(e.matrixWorld))}var tl=`VEHICLE_people`;function nl(e){e.onBeforeCompile=e=>{e.vertexShader=e.vertexShader.replace(`#include <color_vertex>`,`#if defined( USE_COLOR_ALPHA ) && defined( USE_BATCHING_COLOR )
vColor = vec4( color.rgb * mix( getBatchingColor( getIndirectIndex( gl_DrawID ) ).rgb, vec3( 1.0 ), color.a ), 1.0 );
#else
#include <color_vertex>
#endif`)},e.customProgramCacheKey=()=>`riders`}function rl(e){let t=e.onBeforeCompile,n=e.customProgramCacheKey();e.onBeforeCompile=(n,r)=>{t.call(e,n,r),n.vertexShader=n.vertexShader.replace(`lightAnchor = modelMatrix * lightAnchor;`,`#ifdef USE_BATCHING
 lightAnchor = batchingMatrix * lightAnchor;
#endif
lightAnchor = modelMatrix * lightAnchor;`)},e.customProgramCacheKey=()=>`${n}|batch`}function il(e){let t=e|0;return()=>{t=t+0x6d2b79f5|0;let e=Math.imul(t^t>>>15,1|t);return(((e=e+Math.imul(e^e>>>7,61|e)^e)^e>>>14)>>>0)/4294967296}}var H=class extends Error{file;outdated;constructor(e,t,n=!1){super(t),this.file=e,this.outdated=n,this.name=`AssetError`}},al=e=>typeof e==`object`&&!!e&&!Array.isArray(e);function ol(e,t=`campus.json`){let n=(e,n)=>{throw new H(t,`${t}: "${e}" should be ${n}.`)},r=(e,t)=>al(e)?e:n(t,`an object`),i=(e,t)=>Array.isArray(e)?e:n(t,`a list`),a=(e,t)=>typeof e==`number`&&Number.isFinite(e)?e:n(t,`a number`),o=(e,t)=>typeof e==`string`?e:n(t,`text`),s=(e,t,r)=>{let o=i(e,r);return o.length!==t&&n(r,`${t} numbers`),o.map((e,t)=>a(e,`${r}[${t}]`))},c=(e,t)=>s(e,3,t),l=(e,t)=>s(e,2,t),u=(e,t)=>{let n=r(e,t);return{around:o(n.around,`${t}.around`),front:o(n.front,`${t}.front`),tan:l(n.tan,`${t}.tan`),k:a(n.k,`${t}.k`)}},d=(e,t)=>{let n=`portals[${t}]`,i=r(e,n),s=r(i.to,`${n}.to`);return{position:c(i.position,`${n}.position`),radius:a(i.radius,`${n}.radius`),label:o(i.label,`${n}.label`),to:{position:c(s.position,`${n}.to.position`),yaw:a(s.yaw,`${n}.to.yaw`)}}},f=[`lawn`,`road`,`walk`,`lot`],p=(e,t)=>{let a=r(e,t),s=o(a.kind,`${t}.kind`);f.includes(s)||n(`${t}.kind`,f.join(`, `));let c=(e,t)=>i(e,t).map((e,n)=>l(e,`${t}[${n}]`));return{kind:s,polygon:c(a.polygon,`${t}.polygon`),holes:i(a.holes??[],`${t}.holes`).map((e,n)=>c(e,`${t}.holes[${n}]`))}},m=e=>{let t=r(e,`light`);return{maps:Object.fromEntries(Object.entries(r(t.maps,`light.maps`)).map(([e,t])=>[e,o(t,`light.maps.${e}`)])),bounds:s(t.bounds,4,`light.bounds`),scale:a(t.scale,`light.scale`),indoor:i(t.indoor??[],`light.indoor`).map((e,t)=>o(e,`light.indoor[${t}]`))}},h=(e,t)=>{let l=r(e,t);return{id:o(l.id,`${t}.id`),period:a(l.period??60,`${t}.period`),ball:i(l.ball??[],`${t}.ball`).map((e,n)=>s(e,4,`${t}.ball[${n}]`)),people:i(l.people,`${t}.people`).map((e,s)=>{let l=`${t}.people[${s}]`,u=r(e,l),d=i(u.do,`${l}.do`).map((e,t)=>o(e,`${l}.do[${t}]`));return d.length===0&&n(`${l}.do`,`at least one movement`),{model:o(u.model,`${l}.model`),position:c(u.at,`${l}.at`),yaw:a(u.yaw??0,`${l}.yaw`),clips:d,acts:i(u.acts??[],`${l}.acts`).map((e,t)=>{let[n,r]=i(e,`${l}.acts[${t}]`);return[a(n,`${l}.acts[${t}][0]`),o(r,`${l}.acts[${t}][1]`)]}),tint:u.tint===void 0||u.tint===null?null:o(u.tint,`${l}.tint`)}})}},g=r(e,`root`),_=r(g.spawn,`spawn`),v=r(g.map,`map`),y=i(g.stops,`stops`).map((e,t)=>{let n=`stops[${t}]`,i=r(e,n),s=r(i.camera,`${n}.camera`);return{id:o(i.id,`${n}.id`),title:o(i.title,`${n}.title`),subtitle:o(i.subtitle??``,`${n}.subtitle`),body:o(i.body,`${n}.body`),position:c(i.position,`${n}.position`),radius:a(i.radius,`${n}.radius`),camera:{position:c(s.position,`${n}.camera.position`),target:c(s.target,`${n}.camera.target`)},sourced:i.sourced===!0,source:function(e){if(typeof e!=`string`||e===``)return null;try{let t=new URL(e);return t.protocol===`https:`||t.protocol===`http:`?t.href:null}catch{return null}}(i.source),render:i.render===void 0||i.render===null?null:u(i.render,`${n}.render`)}}),b={};for(let[e,t]of Object.entries(r(g.instances??{},`instances`)))b[e]=i(t,`instances.${e}`).map((t,n)=>s(t,Array.isArray(t)&&t.length===7?7:5,`instances.${e}[${n}]`));let x=([e,t,n],r)=>Number.isInteger(e)&&e>=0&&e<r?{index:e,left:t,behind:n}:void 0,S=i(g.npcs??[],`npcs`).map((e,t)=>{let n=`npcs[${t}]`,l=r(e,n);return{model:o(l.model,`${n}.model`),path:i(l.path,`${n}.path`).map((e,t)=>c(e,`${n}.path[${t}]`)),speed:a(l.speed??1.3,`${n}.speed`),tint:a(l.tint??0,`${n}.tint`),yaw:a(l.yaw??0,`${n}.yaw`),...l.start===void 0?{}:{start:a(l.start,`${n}.start`)},...l.with===void 0?{}:{with:x(s(l.with,3,`${n}.with`),t)}}}),C=i(g.models??[],`models`).map((e,t)=>{let n=`models[${t}]`,i=r(e,n);return{url:o(i.url,`${n}.url`),position:c(i.position,`${n}.position`),yaw:a(i.yaw??0,`${n}.yaw`),scale:i.scale===void 0?null:c(i.scale,`${n}.scale`)}});function w(e,t){return i(e??[],t).map((e,n)=>{let i=r(e,`${t}[${n}]`);return{position:c(i.position,`${t}[${n}].position`),color:o(i.color??`#ffffff`,`${t}[${n}].color`),intensity:a(i.intensity,`${t}[${n}].intensity`),distance:a(i.distance??0,`${t}[${n}].distance`)}})}let T=i(g.interiors??[],`interiors`).map((e,t)=>{let n=`interiors[${t}]`,i=r(e,n);return{name:o(i.name??``,`${n}.name`),min:c(i.min,`${n}.min`),max:c(i.max,`${n}.max`),exposure:a(i.exposure??1,`${n}.exposure`),envIntensity:a(i.envIntensity??.35,`${n}.envIntensity`),lights:w(i.lights,`${n}.lights`)}});return{spawn:{position:c(_.position,`spawn.position`),yaw:a(_.yaw,`spawn.yaw`)},stops:y,instances:b,npcs:S,models:C,interiors:T,lamps:w(g.lamps,`lamps`),map:{bounds:s(v.bounds,4,`map.bounds`),buildings:i(v.buildings??[],`map.buildings`).map((e,t)=>{let n=r(e,`map.buildings[${t}]`);return{name:o(n.name??``,`map.buildings[${t}].name`),polygon:i(n.polygon,`map.buildings[${t}].polygon`).map((e,n)=>l(e,`map.buildings[${t}].polygon[${n}]`))}}),paths:i(v.paths??[],`map.paths`).map((e,t)=>i(e,`map.paths[${t}]`).map((e,n)=>l(e,`map.paths[${t}][${n}]`))),areas:i(v.areas??[],`map.areas`).map((e,t)=>p(e,`map.areas[${t}]`))},portals:i(g.portals??[],`portals`).map(d),light:g.light===void 0||g.light===null?null:m(g.light),detail:Object.fromEntries(Object.entries(r(g.detail??{},`detail`)).map(([e,t])=>[e,a(t,`detail.${e}`)])),later:i(g.later??[],`later`).map((e,t)=>{let n=r(e,`later[${t}]`);return{model:o(n.model,`later[${t}].model`),maps:i(n.maps??[],`later[${t}].maps`).map((e,n)=>o(e,`later[${t}].maps[${n}]`))}}),film:typeof g.film==`string`&&g.film!==``?g.film:null,crowd:i(g.crowd??[],`crowd`).map((e,t)=>o(e,`crowd[${t}]`)),events:i(g.events??[],`events`).map((e,t)=>h(e,`events[${t}]`)),traffic:function(e){if(e==null)return null;let t=(e,t)=>Array.isArray(e)&&e.length===t&&e.every(e=>typeof e==`number`&&Number.isFinite(e)),n=typeof e.model==`string`&&typeof e.kinds==`object`&&Array.isArray(e.routes)&&Object.values(e.kinds).every(e=>t(e.size,7)&&[e.share,e.pull,e.pace].every(Number.isFinite)&&Array.isArray(e.paint)&&e.paint.length>0)&&e.routes.every(e=>typeof e.id==`string`&&Number.isFinite(e.every)&&Array.isArray(e.points)&&e.points.length>1&&e.points.every(e=>t(e,e?.length===5?5:4)));return n||console.warn(`campus.json: "traffic" is damaged, so the streets stay empty.`),n?e:null}(g.traffic)}}var sl={value:900},cl=[.762,.064,.006],ll=`
  vWire = 0.0;
  #if defined( USE_MAP ) && defined( USE_COLOR )
  vec3 wireInk = color.rgb;
  if ( abs( vMapUv.x - ${cl[0]} ) < ${cl[2]} && abs( vMapUv.y - ${cl[1]} ) < ${cl[2]} && position.y > 1.42 && wireInk.b < 0.0045 && wireInk.r < 0.03 ) {
    vec4 wireAt = vec4( position, 1.0 );
    #ifdef USE_SKINNING
      wireAt = skinMatrix * wireAt; // has both bind matrices in it, see skinnormal_vertex
    #endif
    #ifdef USE_INSTANCING
      wireAt = instanceMatrix * wireAt;
    #endif
    float wireFar = max( - ( modelViewMatrix * wireAt ).z, 0.3 );
    float wireWide = max( 0.00068, 0.72 * 2.0 * wireFar / ( projectionMatrix[ 1 ][ 1 ] * uWireTall ) );
    transformed += normal * ( wireWide - 0.00068 );
    vWire = 0.00068 / wireWide;
  }
  #endif`,ul=28,dl=4,fl=.115,pl=new WeakMap;function ml(e){let{position:t,uv:n,color:r}=e.attributes,i=e.index;if(!t||!n||!r||!i)return[];let a=new Map;for(let e=0;e<t.count;e++)Math.abs(n.getX(e)-cl[0])<cl[2]&&Math.abs(n.getY(e)-cl[1])<cl[2]&&t.getY(e)>1.42&&r.getZ(e)<.0045&&r.getX(e)<.03&&a.set(e,e);if(!a.size)return[];let o=e=>{let t=e;for(;a.get(t)!==t;)t=a.get(t);return a.set(e,t),t};for(let e=0;e<i.count;e+=3){let t=i.getX(e);if(a.has(t))for(let n of[1,2])a.has(i.getX(e+n))&&a.set(o(i.getX(e+n)),o(t))}let s=new Map;for(let e of a.keys()){let n=o(e);s.has(n)||s.set(n,[]),s.get(n)?.push(new E().fromBufferAttribute(t,e))}return[...s.values()].filter(e=>{let t=t=>Math.max(...e.map(e=>e[t]))-Math.min(...e.map(e=>e[t]));return e.length>60&&t(`x`)>.03&&t(`y`)>.025&&t(`z`)<.03})}var hl=null,gl=new c,_l=e=>/^(BODY|CLOTH|TRIM)/.test(e.name),vl=`
uniform float uClothTime;
uniform float uWireTall;
varying float vWire;
varying vec4 vCloth; // where the cloth is on the pattern, in metres, and how sharply the body bends below it
varying vec3 vCut; // the same place without the shift from person to person
`,yl=`#include <begin_vertex>
vCloth = vec4( position, 0.0 );
vCut = position;
#ifdef CROWD_POSES
  vCloth.x += fract( instanceMatrix[ 3 ].x * 1.7 + instanceMatrix[ 3 ].z ) * 9.0;
  vCloth.w = poseBend;
#elif defined( USE_SKINNING )
  vCloth.w = 2.0 * min( skinWeight.x, 1.0 - skinWeight.x ) * length( normalize( boneMatX[ 1 ].xyz ) - normalize( boneMatY[ 1 ].xyz ) );
#endif
#ifdef USE_MAP
  // Hems and skirts are never quite still: air gets below them, in gusts. They only move outwards, so nothing shows through.
  if ( vMapUv.y > 0.4385 && position.y > 0.42 && position.y < 1.12 ) {
    float hang = position.y < 0.86 ? 1.0 - smoothstep( 0.46, 0.86, position.y ) : 0.55 * ( 1.0 - smoothstep( 0.90, 1.12, position.y ) );
    float gust = 0.35 + 0.65 * smoothstep( -0.4, 0.9, sin( uClothTime * 0.7 + vCloth.x * 0.9 ) );
    transformed += objectNormal * hang * gust * 0.0075 * ( 1.0 + sin( uClothTime * 4.3 + position.x * 21.0 + position.y * 9.0 + position.z * 13.0 ) );
  }
#endif
{${ll}
}`,bl=`
varying float vWire;
varying vec4 vCloth;
varying vec3 vCut;
${cr}
uniform vec3 uBareTone; // from the skin of the picture to that of the head this body wears
float skinRough = 0.0;
float clothShare = 0.0, clothCrease = 0.0, clothPale = 0.0, clothShine = 0.0;
float clothCell( vec3 p ) { return fract( sin( dot( p, vec3( 127.1, 311.7, 74.7 ) ) ) * 43758.5453 ); }
float clothNoise( vec3 p ) {
  vec3 i = floor( p ), f = fract( p );
  f = f * f * f * ( f * ( f * 6.0 - 15.0 ) + 10.0 );
  const vec2 e = vec2( 0.0, 1.0 );
  return mix(
    mix( mix( clothCell( i ), clothCell( i + e.yxx ), f.x ), mix( clothCell( i + e.xyx ), clothCell( i + e.yyx ), f.x ), f.y ),
    mix( mix( clothCell( i + e.xxy ), clothCell( i + e.yxy ), f.x ), mix( clothCell( i + e.xyy ), clothCell( i + 1.0 ), f.x ), f.y ), f.z );
}
`,xl={atlas:`clothShare = vMapUv.y > 0.4385 || ( vMapUv.x > 0.4385 && vMapUv.x < 0.722 && vMapUv.y > 0.366 ) || ( vMapUv.x > 0.722 && vMapUv.y > 0.018 && vMapUv.y < 0.112 ) ? 1.0 : 0.0;`,plain:`clothShare = 1.0;`},Sl={atlas:`if ( vMapUv.x > 0.945 && vMapUv.y > 0.05 && vMapUv.y < 0.07 ) { clothShine = clamp( ( vMapUv.x - 0.95 ) * 25.0, 0.0, 1.0 ); clothShare = 1.0 - smoothstep( 0.12, 0.3, clothShine ); }`,plain:``},Cl={atlas:`if ( vMapUv.y < 0.4385 && vMapUv.y > 0.058 && vMapUv.x < 0.4385 || vMapUv.x > 0.4385 && vMapUv.x < 0.722 && vMapUv.y < 0.28 ) {
    skinShare = 1.0;
    diffuseColor.rgb *= uBareTone;
    float tan = clamp( ( length( vCloth.xz ) - 0.17 ) * 3.0, -0.1, 0.15 );
    // Arms hang with their sides to the light and come out darker and more orange than the face above them, so they start paler.
    diffuseColor.rgb *= ( 1.0 - 0.3 * tan ) * vec3( 1.05, 1.10, 1.16 ) * ( vec3( 1.0 ) + vec3( 0.04, -0.03, -0.04 ) * vCloth.w );
    vec2 at = ${lr(`vCloth`)};
    diffuseColor.rgb = skinPaint( diffuseColor.rgb, at, dFdx( at ), dFdy( at ), vec4( 0.0, 0.5, 0.6, 0.5 ), skinRough );
    // The insides of the hands are photographed in a cold light.
    float grey = max( 0.0, 0.62 * diffuseColor.r - diffuseColor.b ), cold = 1.0 - smoothstep( 0.0, 0.10, grey );
    diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 1.06, 0.93, 0.80 ), cold * step( vMapUv.x, 0.4385 ) );
  }`,plain:``},wl=`#include <map_fragment>
#ifdef USE_MAP
{
  vec2 dot1 = 1.0 / vec2( textureSize( map, 0 ) ), step1 = max( abs( dFdx( vMapUv ) ), abs( dFdy( vMapUv ) ) ) / dot1;
  float coarse = 1.0 - smoothstep( 0.45, 0.85, max( step1.x, step1.y ) );
  if ( coarse > 0.0 && vMapUv.y > 0.4385 ) {
    const vec3 LUMA = vec3( 0.2126, 0.7152, 0.0722 );
    vec3 mean = vec3( 0.0 ), low = vec3( 1.0 ), high = vec3( 0.0 );
    float dark = 9.0, light = -1.0;
    for ( int i = 0; i < 8; i ++ ) {
      float a = 0.7854 * float( i );
      vec3 c = textureLod( map, vMapUv + dot1 * vec2( cos( a ), sin( a ) ) * ( ( i & 1 ) == 0 ? 1.35 : 1.0 ), 0.0 ).rgb;
      float l = dot( c, LUMA );
      mean += c * 0.125;
      if ( l < dark ) { dark = l; low = c; }
      if ( l > light ) { light = l; high = c; }
    }
    float edge = smoothstep( 0.10, 0.25, light - dark ), share = ( dot( mean, LUMA ) - dark ) / max( light - dark, 1e-3 );
    diffuseColor.rgb = mix( diffuseColor.rgb, diffuse * mix( low, high, smoothstep( 0.28, 0.72, share ) ), coarse * edge );
  }
}
#endif`,Tl=(e,t,n)=>`#include <color_fragment>
{
  ${e}
  ${t}
  ${n}
  clothPale = clothShare * smoothstep( 0.30, 0.62, dot( diffuseColor.rgb, vec3( 0.3333 ) ) );
  // Washed cotton is far from white in the sun, and the skin below warms it a little. The shadows of folds that are painted into the picture
  // lie there in any light, which looks like marble, so they are lifted.
  float clothLight = dot( diffuseColor.rgb, vec3( 0.3333 ) );
  diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.655, 0.640, 0.624 ) * clamp( pow( max( clothLight, 0.05 ) / 0.70, -0.25 ), 0.96, 1.14 ), clothPale );
  // A wire thinner than a pixel is drawn a pixel wide and lets the skin behind it show.
  if ( vWire > 0.0 ) diffuseColor.rgb = mix( vec3( 0.30, 0.19, 0.13 ), diffuseColor.rgb, clamp( 0.15 + 1.1 * vWire, 0.0, 1.0 ) );
}`,El=`vec3 clothFlat = normal;
#include <normal_fragment_maps>
normal = normalize( mix( normal, clothFlat, 0.14 * clothPale ) );
skinSoft = normalize( mix( clothFlat, normal, 0.4 ) );
vec3 skinRelief = skinBend( normal, - vViewPosition ); // outside of the branch, as it reads the neighbours
if ( skinShare > 0.0 ) normal = skinRelief;
if ( clothShare > 0.0 ) {
  vec3 acrossX = dFdx( vViewPosition ), acrossY = dFdy( vViewPosition );
  float grain = max( length( acrossX ), length( acrossY ) );
  float creaseShare = 1.0 - smoothstep( 0.004, 0.011, grain );
  if ( creaseShare > 0.0 ) {
    float bend = clamp( vCloth.w * 2.2, 0.0, 1.0 );
    vec3 p = vCloth.xyz;
    // Cloth hangs in long soft waves, and is pushed together into short ones across a limb where it bends.
    float wave = clothNoise( p * vec3( 13.0, 4.5, 13.0 ) + p.yzx * 2.0 );
    // One side of such a fold is steep. It runs out after a while: a line that closed on itself would look like a stain.
    float lies = clothNoise( vec3( p.x * 5.0, p.y * 27.0 - p.x * 8.0, p.z * 5.0 ) + wave * 0.9 );
    float ridge = smoothstep( 0.30, 0.78, lies ) * smoothstep( 0.25, 0.60, clothNoise( p * 6.0 + 11.0 ) );
    // A shirt that is too wide falls in slanted folds a hand apart.
    float drape = clothNoise( vec3( p.x * 9.0 + p.y * 5.0, p.y * 3.2 - p.x * 4.0, p.z * 8.0 ) + 3.0 );
    // Where a sleeve is sewn on, the weight of the cloth pulls folds out of the armpit, across the chest and down the side.
    vec2 pit = vec2( abs( vCut.x ) - 0.158, vCut.y - 1.275 );
    float reach = length( pit ), fan = atan( pit.y, - pit.x ) * 3.4 + 2.2 * clothNoise( p * vec3( 7.0, 5.0, 7.0 ) + 21.0 );
    float pulls = pow( 0.5 + 0.5 * sin( fan * 2.6 ), 2.0 ) * smoothstep( 0.02, 0.07, reach ) * ( 1.0 - smoothstep( 0.10, 0.21, reach ) ) * smoothstep( 0.2, 0.55, clothNoise( p * 9.0 + 5.0 ) ) * clothPale;
    // Washed cotton lies flat over most of the back and the chest. Too many waves look like satin.
    float height = creaseShare * ( 0.0048 * wave + 0.0125 * drape * drape + 0.0042 * pulls + ridge * ( 0.0011 + 0.0066 * bend ) );
    clothCrease = creaseShare * ( 1.0 - smoothstep( 0.12, 0.46, lies ) ) * ( 0.10 + 0.42 * bend ) * mix( 0.4, 1.0, clothPale );
    vec3 r1 = cross( acrossY, normal ), r2 = cross( normal, acrossX );
    float det = dot( acrossX, r1 );
    // Heavy cloth keeps its shape. This may not go into the height, or the edge of a print would count as a fold.
    vec3 slope = mix( 0.45, 1.4, clothPale ) * sign( det ) * ( dFdx( height ) * r1 + dFdy( height ) * r2 );
    normal = normalize( abs( det ) * normal + slope );
  }
#ifdef USE_MAP
  vec2 thread = vMapUv * 2300.0;
  float threads = max( length( dFdx( thread ) ), length( dFdy( thread ) ) ), weave = ( 1.0 - smoothstep( 0.20, 0.46, threads ) ) * step( 1e-3, threads );
  // Yarn is spun unevenly. This shows from further away than the weave.
  float slub = ( 1.0 - smoothstep( 2.5, 6.0, threads ) ) * step( 1e-3, threads );
  if ( slub > 0.0 ) diffuseColor.rgb *= 1.0 + slub * 0.036 * ( clothNoise( vec3( thread.x * 0.022, thread.y * 0.42, 0.0 ) ) + clothNoise( vec3( thread.x * 0.42, thread.y * 0.022, 7.0 ) ) - 1.0 );
  if ( weave > 0.0 ) {
    vec2 turn = thread * 6.2832;
    float over = 0.5 + 0.5 * sin( turn.x * 0.5 ) * sin( turn.y * 0.5 );
    vec3 along = normalize( cross( normal, vec3( 0.02, 1.0, 0.0 ) ) );
    normal = normalize( normal + weave * 0.20 * ( along * cos( turn.x ) * over + cross( normal, along ) * cos( turn.y ) * ( 1.0 - over ) ) );
    diffuseColor.rgb *= 1.0 - weave * 0.11 * ( 1.0 - 0.5 * abs( sin( turn.x * 0.5 ) ) - 0.5 * abs( sin( turn.y * 0.5 ) ) );
  }
#endif
}`,eu=`#include <aomap_fragment>
if ( clothShare > 0.0 ) {
  float edge = pow( 1.0 - saturate( dot( geometryNormal, geometryViewDir ) ), 3.0 );
  float deep = 1.0 - ( 0.34 + 0.16 * clothPale ) * clothCrease;
  reflectedLight.indirectDiffuse *= deep * ( 1.0 + 0.45 * edge );
  // White cloth lights its own inside: behind a neck it is grey, not black.
  // It may not be lighter than the collar itself either: along the edge that left a dotted white line.
  if ( ! gl_FrontFacing ) reflectedLight.indirectDiffuse *= 1.0 - 0.18 * clothPale;
  // A camera that is set for faces takes some of the blue of the sky out of white cloth as well.
  reflectedLight.indirectDiffuse = mix( reflectedLight.indirectDiffuse, dot( reflectedLight.indirectDiffuse, vec3( 0.2126, 0.7152, 0.0722 ) ) * vec3( 1.02, 1.0, 0.97 ), mix( 0.60, 0.75, skinCover ) * clothPale ) * ( 1.0 + 0.15 * clothPale * skinCover );
  reflectedLight.directDiffuse *= ( 0.5 + 0.5 * deep ) * ( 1.0 + 0.25 * edge );
  reflectedLight.directSpecular *= 0.55;
  reflectedLight.indirectSpecular *= 0.6;
}
if ( skinShare > 0.0 ) {
  reflectedLight.indirectSpecular *= 0.50;
  reflectedLight.indirectDiffuse = skinSky( reflectedLight.indirectDiffuse, diffuseColor.rgb );
}`,tu=`#include <lights_physical_pars_fragment>
${dr}
void RE_Direct_Cloth( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  if ( skinShare > 0.0 ) {
    skinDirect( directLight, geometryNormal, geometryViewDir, material, reflectedLight ); // as on the face, see skin.ts
    return;
  }
  RE_Direct_Physical( directLight, geometryPosition, geometryNormal, geometryViewDir, geometryClearcoatNormal, material, reflectedLight );
  float facing = dot( geometryNormal, directLight.direction );
  // Lamps burn nothing out, also strong ones: white stays white in a room.
  float held = 0.92;
#if NUM_DIR_LIGHTS > 0
  if ( dot( directLight.direction, directionalLights[ 0 ].direction ) > 0.99999 ) held = mix( 0.92, 0.465, smoothstep( 0.4, 1.8, max( directLight.color.r, directLight.color.g ) ) );
#endif
  reflectedLight.directDiffuse += clothPale * ( saturate( ( facing + 0.18 ) / 1.18 ) * held - saturate( facing ) ) * directLight.color * BRDF_Lambert( material.diffuseColor );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Cloth`,nu=1.9,ru=62,iu=38;function au(e,t){let n=en(e),r=e.index&&Ce(e,t);if(!r)return null;let i=St(e,r,n),a=(e,n)=>Array.from({length:e},(r,a)=>i((-.66+1.4*(a+.5)/e)*t,n));return{upper:a(ru,!0),lower:a(iu,!1),...r}}var ou=new WeakMap,su=e=>e*(.6+.4*e),cu=`
attribute vec4 aAhead;
attribute vec4 aMove;
attribute vec4 aEye;
uniform float uFaceTime;
uniform vec3 uFaceMood;
uniform float uTall;
varying float vShare;
float faceHash( float n ) { return fract( sin( n * 12.9898 ) * 43758.5453 ); }
${sn}
void main() {
  float seed = fract( uFaceMood.x ), t = uFaceTime + seed * 97.0;
  mat3 turn = mat3( normalize( modelMatrix[ 0 ].xyz ), normalize( modelMatrix[ 1 ].xyz ), normalize( modelMatrix[ 2 ].xyz ) );
  vec3 ways = eyeLook( turn, ( modelMatrix * vec4( aEye.xyz, 1.0 ) ).xyz, aEye.w, seed, t, uFaceMood.y );
  float lid = eyeLid( ways.y, ways.z );
  vec3 at = position;
  at.yz += 0.02 * aMove.xy * lid;
  at.y -= aMove.z * 0.75 * max( lid, 0.0 );
  vec4 here = modelViewMatrix * vec4( at, 1.0 );
  vec3 ahead = normalize( mat3( modelViewMatrix ) * aAhead.xyz );
  vec3 across = cross( ahead, normalize( - here.xyz ) );
  float slant = length( across );
  // Half a pixel at this distance. A finer hair is drawn that wide, and as much fainter.
  float pixel = 0.55 * 2.0 * - here.z / ( projectionMatrix[ 1 ][ 1 ] * uTall );
  float wide = max( 0.000055, pixel );
  vShare = aMove.w * min( 1.0, 1.35 * 0.000055 / wide ) * ( 1.0 - smoothstep( ${(nu*.6).toFixed(2)}, ${nu.toFixed(2)}, - here.z ) );
  here.xyz += across / max( slant, 0.05 ) * aAhead.w * wide;
  vGaze = vec4( 0.0 );
  vEyeX = vec4( 0.0 );
  vEyeY = vec3( 0.0 );
  gl_Position = projectionMatrix * here;
}`,lu=`
varying float vShare;
void main() { gl_FragColor = vec4( 0.0035, 0.0028, 0.0024, vShare ); }`,uu={value:900},du=new c;function fu(e,t,n=.007){let r=null;e.traverse(e=>{!r&&e.isSkinnedMesh&&`_face_a`in e.geometry.attributes&&!Array.isArray(e.material)&&/^skin/i.test(e.material.name)&&(r=e)});let i=r,a=i?i.skeleton.bones.findIndex(e=>e.name===`head`):-1,o=i&&a>=0?function(e,t){let n=ou.get(e);if(n!==void 0)return n;let r=[],i=[],a=[],o=[],s=[],c=7,l=()=>(c=c*16807%0x7fffffff)/0x7fffffff;for(let n of[1,-1]){let c=au(e,n);if(c)for(let[e,u]of[[c.upper,!0],[c.lower,!1]])e.forEach((d,f)=>{if(!d)return;let p=(f+.5)/e.length,m=t*(u?.34+.66*Math.sin(Math.min(1,p*1.05+.05)*2.3):.3)*(.75+.4*l()),h=(p-.42)*.95*n+.16*Math.sin(f*1.9)+(l()-.5)*.22,g=new E(d.out.x*.35+h,u?-.2:-.55,u?1:.72).normalize(),_=new E(0,u?.42:-.3,u?.05:.1),v=r.length/3,y=(l()-.5)*7e-4;for(let e=0;e<=3;e++){let t=e/3,s=e=>d.at.clone().addScaledVector(g,m*e-3e-4).addScaledVector(_,m*e*e),l=s(t);l.x+=y;let f=s(t+.1).sub(s(t));for(let s of e===3?[0]:[-1,1])r.push(l.x,l.y,l.z),i.push(f.x,f.y,f.z,s*(1-t*.8)),a.push(d.way[0],d.way[1],u?m*su(t):0,u?1:.42),o.push(c.centre.x,c.centre.y,c.centre.z,n)}s.push(v,v+1,v+2,v+1,v+3,v+2,v+2,v+3,v+4,v+3,v+5,v+4,v+4,v+5,v+6)})}let u=null;return s.length&&((u=new M).setAttribute(`position`,new N(new Float32Array(r),3)),u.setAttribute(`aAhead`,new N(new Float32Array(i),4)),u.setAttribute(`aMove`,new N(new Float32Array(a),4)),u.setAttribute(`aEye`,new N(new Float32Array(o),4)),u.setIndex(s)),ou.set(e,u),u}(i.geometry,n):null;if(!i||!o)return null;let s=new gt({name:`lashes`,vertexShader:cu,fragmentShader:lu,transparent:!0,depthWrite:!1,side:2,uniforms:{uFaceTime:hr,uFaceMood:{get value(){return[t.seed,t.talk,t.smile]}},uTall:uu,uEyeWiden:{value:on(en(i.geometry))}}}),c=new m(o,s);return c.name=`lashes`,c.matrixAutoUpdate=!1,c.matrix.copy(i.skeleton.boneInverses[a]).multiply(i.bindMatrix),c.frustumCulled=!1,c.castShadow=c.receiveShadow=!1,c.onBeforeRender=e=>void(uu.value=e.getCurrentViewport(du).w),i.skeleton.bones[a].add(c),c}var pu=1.15,mu=Math.PI/180,hu=(e,t)=>{let n=Math.sin(e*127.1+t*311.7)*43758.5453;return n-Math.floor(n)};function gu(e,t,n){let r=t/n+e*17,i=Math.floor(r),a=Math.min(1,(r-i)*n*1.6),o=hu(e,i+40)*2-1;return o+(hu(e,i+41)*2-1-o)*a*a*(3-2*a)}var _u=[`hips`,`spine`,`chest`,`neck`,`head`,`upperArm_L`,`upperArm_R`,`foreArm_L`,`foreArm_R`,`thigh_L`,`thigh_R`,`shin_L`,`shin_R`,`foot_L`,`foot_R`],vu=new E(1,0,0),yu=new E(0,1,0),bu=new E(0,0,1),xu=new P,Su=new P,Cu=new E,wu=class{seed;share;habit;limbs=new Map;place=new E;time;regard={left:0,down:0,share:0};eyes={left:0,down:0,share:0};over=0;constructor(e,t,n,r=1){this.seed=n,this.share=r,this.habit=function(e){let t=t=>hu(e,t),n=.55+t(2)*.75,r=t(3)<.35?.45:.85+t(4)*.3;return{step:.93+t(1)*.14,swing:t(5)<.5?[n,n*r]:[n*r,n],apart:1+t(6)*4,lean:-1.5+t(7)*5,tilt:-2+t(8)*4,sway:.7+t(9)*.9,chin:-4+t(10)*9,shift:.012+t(11)*.022,slow:.7+t(12)*.6,nosy:.4+t(13)*.8}}(n),this.time=n*100,e.updateWorldMatrix(!0,!0);let i=e.getWorldQuaternion(new P).invert();for(let n of _u){let r=e.getObjectByName(n);if(!r?.parent)continue;let a=i.clone().multiply(r.parent.getWorldQuaternion(new P));this.limbs.set(n,{bone:r,clip:r.quaternion.clone(),parent:a,back:a.clone().invert(),middle:Tu(t,n)})}let a=this.limbs.get(`hips`)?.bone;a&&this.place.copy(a.position)}release(){for(let{bone:e,clip:t}of this.limbs.values())e.quaternion.copy(t);this.limbs.get(`hips`)?.bone.position.copy(this.place)}apply(e,t,n,r,i,a=!1,o=0){this.time+=e;let{habit:s,limbs:c,share:l,seed:u,time:d}=this;for(let e of c.values())e.clip.copy(e.bone.quaternion);let f=c.get(`hips`);f&&this.place.copy(f.bone.position);let p=l*(1-i),m=t*l;if(m>.01){this.widen(`upperArm_L`,1+(s.swing[0]-1)*m),this.widen(`upperArm_R`,1+(s.swing[1]-1)*m),this.widen(`foreArm_L`,1+(s.swing[0]-1)*m),this.widen(`foreArm_R`,1+(s.swing[1]-1)*m);for(let e of[`thigh_L`,`thigh_R`])this.widen(e,(1+(s.step-1)*m)*(1-.72*o))}let h=r*Math.PI*2,g=Math.sin(d*1.35*s.slow),_=Math.sin(d*.37*s.slow+u*9)*.6+Math.sin(d*.83+u*23)*.4,v=Math.sin(h)*s.sway*m;this.over=Math.max(-1,Math.min(1,gu(u+.31,d,7*s.slow)*1.7));let y=this.over*n*l,b=y*s.shift;if(f&&!a){f.bone.position.addScaledVector(Cu.copy(vu).applyQuaternion(f.back),b),this.tip(`hips`,bu,y*1.6*mu);for(let e of[`L`,`R`]){let t=-b/.84-y*1.6*mu;this.tip(`thigh_${e}`,bu,t),this.tip(`foot_${e}`,bu,b/.84)}}this.tip(`spine`,bu,(-y*(a?6.4:2.6)+v*1.1+s.tilt*.35)*mu*l),this.tip(`spine`,vu,(s.lean*(.45+.55*t)+.35*g*n)*mu*l),this.tip(`chest`,yu,(_*2.4*n+v*1.6+(a?y*3:0))*mu*l),this.tip(`chest`,bu,y*1.2*mu);let x=gu(u,d,3.2+s.slow*2),{eyes:S,regard:C}=this,w=1-Math.exp(-e*5.5);S.share+=(C.share-S.share)*w,C.share>0&&(S.left+=(Math.max(-1.15,Math.min(pu,C.left))-S.left)*w,S.down+=(C.down-S.down)*w);let T=x*s.nosy*(12+14*n)*mu*p*(1-S.share)+S.left*S.share,E=(s.chin+gu(u+.5,d,4.1)*4)*mu*l;this.tip(`chest`,yu,T*.24*S.share),this.tip(`neck`,yu,T*.36),this.tip(`head`,yu,T*(.64-.24*S.share)),this.tip(`head`,vu,E+S.down*S.share-s.lean*.6*mu*l),this.tip(`head`,bu,(s.tilt+_*1.2-x*2)*mu*l);let D=(s.apart+.8*g*n)*mu*l;this.tip(`upperArm_L`,bu,D),this.tip(`upperArm_R`,bu,-D*(1-i)),this.tip(`upperArm_L`,vu,_*2.2*n*mu*l),this.tip(`upperArm_R`,vu,-_*1.8*n*mu*p)}tip(e,t,n){let r=this.limbs.get(e);r&&(xu.setFromAxisAngle(t,n).premultiply(r.back).multiply(r.parent),r.bone.quaternion.premultiply(xu))}widen(e,t){let n=this.limbs.get(e);if(!n?.middle)return;let{quaternion:r}=n.bone;Su.copy(n.middle).invert().multiply(r),Su.w<0&&Su.set(-Su.x,-Su.y,-Su.z,-Su.w);let i=2*Math.acos(Math.min(1,Su.w));i<1e-4||(Cu.set(Su.x,Su.y,Su.z).normalize(),r.copy(n.middle).multiply(Su.setFromAxisAngle(Cu,i*t)))}};function Tu(e,t){let n=e.tracks.find(e=>e.name===`${t}.quaternion`);if(!n)return null;let{values:r}=n,i=[0,0,0,0];for(let e=0;e<r.length;e+=4){let t=r[e]*r[0]+r[e+1]*r[1]+r[e+2]*r[2]+r[e+3]*r[3]<0?-1:1;for(let n=0;n<4;n++)i[n]+=t*r[e+n]}return new P(i[0],i[1],i[2],i[3]).normalize()}var Eu=[`StandOpen`,`StandLeft`,`StandRight`,`StandClose`],ed=[`SitTuck`,`SitReach`,`SitClose`],td=new Set([`Idle`,`Sit`,`Clasp`,`Strap`,`Across`,`Pocket`,`SitLap`,`SitFold`,`SitHalf`]),nd=({name:e,duration:t})=>Math.max(2,Math.round(t*(td.has(e)?6:15))),rd=new E(1,0,0),id=new E(0,1,0),ad=new E(0,0,1),od=Math.PI/180,sd=new P;function cd(e,t,n,r){let i=(e,t)=>{let n=e.clone().normalize(),r=t.clone().addScaledVector(n,-t.dot(n)).normalize();return new u().makeBasis(n,r,n.clone().cross(r))};return new P().setFromRotationMatrix(i(n,r).multiply(i(e,t).transpose()))}function ld(e,t,n,r,i,a){let[o,s]=[n.length(),r.length()],c=t.clone().sub(e),l=Math.min(c.length(),(o+s)*.998);c.normalize();let u=a.clone().addScaledVector(c,-a.dot(c)).normalize(),d=(o*o-s*s+l*l)/(2*l),f=Math.sqrt(Math.max(0,o*o-d*d)),p=c.clone().multiplyScalar(d).addScaledVector(u,f),m=c.clone().multiplyScalar(l).sub(p),h=u.clone().cross(c).normalize();return{upper:cd(n,i,p,h),lower:cd(r,i,m,h)}}var ud=class{at=new Map;names=new Set;constructor(e){let t=e.matrixWorld.clone().invert();e.traverse(e=>{this.at.has(e.name)||(this.names.add(e.name),this.at.set(e.name,new E().setFromMatrixPosition(e.matrixWorld).applyMatrix4(t)))})}get(e){return(this.at.get(e)??new E).clone()}part(e,t){return this.get(t).sub(this.get(e))}},dd={StandOpen:{left:[.1,0,13],right:[-.105,.045,-17],over:.05},StandLeft:{left:[.1,.12,9],right:[-.085,-.045,-24],over:.045},StandRight:{left:[.085,-.05,26],right:[-.1,.11,-8],over:.045},StandClose:{left:[.075,0,7],right:[-.07,.03,-12],over:.034}},fd={SitTuck:[[3,2],[-17,3]],SitReach:[[15,7],[10,8]],SitClose:[[-9,8],[-4,8]]},pd={strap:{wrist:[.02,-.36,.4],elbow:[-.35,-1,-.25],fingers:[.35,.9,-.05],palm:[.35,0,-1],curl:60},clasp:{wrist:[.17,-.71,.5],elbow:[-1,-.35,-.6],fingers:[.75,-.62,.1],palm:[.15,.1,-1],curl:30},under:{wrist:[.17,-.74,.43],elbow:[-1,-.35,-.6],fingers:[.8,-.55,.05],palm:[.1,.1,-1],curl:34},across:{wrist:[.42,-.55,.52],elbow:[-.7,-1,-.1],fingers:[1,.02,-.55],palm:[-.4,.2,-1],curl:26},lap:{wrist:[.17,-.6,.62],elbow:[-1,-.5,-.5],fingers:[.8,-.25,.5],palm:[.1,-.7,-.6],curl:30},lapUnder:{wrist:[.17,-.65,.58],elbow:[-1,-.5,-.5],fingers:[.85,-.2,.4],palm:[.1,.8,-.4],curl:30},fold:{wrist:[.44,-.47,.5],elbow:[-.8,-1,.1],fingers:[1,.15,-.5],palm:[-.4,.1,-1],curl:28},foldUnder:{wrist:[.42,-.54,.43],elbow:[-.8,-1,.1],fingers:[1,.1,-.5],palm:[-.4,.1,-1],curl:28},pocket:{wrist:[-.16,-.85,.13],elbow:[-.6,0,-1],fingers:[.06,-1,.14],palm:[.85,.05,-.5],curl:24},low:{wrist:[.06,-.63,.52],elbow:[-.85,-1,-.5],fingers:[.35,0,1],palm:[1,.25,-.1],curl:30},open:{wrist:[.04,-.47,.6],elbow:[-.85,-1,-.3],fingers:[.2,.3,1],palm:[.75,.75,0],curl:20},point:{wrist:[.16,-.36,.56],elbow:[-.85,-1,-.1],fingers:[.35,.6,.8],palm:[.9,-.25,-.3],curl:42},meet:{wrist:[.3,-.55,.5],elbow:[-.8,-.8,-.3],fingers:[.75,.15,.7],palm:[.5,.2,-.9],curl:34},hair:{wrist:[.02,.33,.26],elbow:[-.85,-.5,.35],fingers:[.25,.8,-.55],palm:[1,0,.1],curl:24}},md=[{name:`Clasp`,seconds:6,right:[[0,`clasp`]],left:[[0,`under`]]},{name:`Strap`,seconds:6,right:[[0,`hang`]],left:[[0,`strap`]]},{name:`Across`,seconds:6,right:[[0,`across`]],left:[[0,`hang`]]},{name:`Pocket`,seconds:6,right:[[0,`pocket`]],left:[[0,`hang`]]},{name:`SitLap`,on:`Sit`,seconds:8,right:[[0,`lap`]],left:[[0,`lapUnder`]]},{name:`SitFold`,on:`Sit`,seconds:8,right:[[0,`fold`]],left:[[0,`foldUnder`]]},{name:`SitHalf`,on:`Sit`,seconds:8,right:[[0,`hang`]],left:[[0,`lap`]]},{name:`Hair`,seconds:6,right:[[0,`hang`],[.5,`hang`],[1.5,`hair`],[2.3,`hair`],[3.5,`hang`]],left:[[0,`hang`]]},{name:`TalkRight`,seconds:9,right:[[0,`hang`],[.4,`hang`],[1.1,`low`],[1.6,`open`],[2.1,`low`],[2.7,`point`],[3.1,`low`],[3.6,`open`],[4.9,`low`],[6,`hang`]],left:[[0,`hang`],[2.4,`hang`],[3.2,`low`],[3.9,`low`],[5,`hang`]]},{name:`TalkLow`,seconds:7,right:[[0,`hang`],[.8,`hang`],[1.5,`low`],[2,`meet`],[2.4,`low`],[3.4,`hang`]],left:[[0,`hang`],[.9,`hang`],[1.8,`meet`],[2.5,`low`],[3,`open`],[3.8,`low`],[4.9,`hang`]]},{name:`TalkFold`,seconds:8,right:[[0,`clasp`],[.7,`clasp`],[1.3,`open`],[1.8,`meet`],[2.4,`open`],[3.4,`clasp`]],left:[[0,`under`],[4.6,`under`],[5.2,`low`],[5.8,`open`],[6.8,`under`]]}],hd=new E(.58,.25,.77).normalize(),gd=/^(upperArm|armBend|foreArm|elbowBend|foreArmTwist|hand|thumb\d|index\d|middle\d|ring\d|pinky\d|others\d)_L\./,_d=/^(index|middle|ring|pinky|others)([123])_([LR])\.quaternion$/,vd=(e,t,n)=>new P().setFromAxisAngle(((e,t)=>t===`R`?e:new E(e.x,-e.y,-e.z))(hd.clone(),n),e*(t===1?.6:1.4)*od);function yd(e,t,n){let r=t===`R`?1:-1,i=([e,t,n])=>new E(e*r,t,n),a=e.part(`upperArm_${t}`,`foreArm_${t}`),o=e.part(`foreArm_${t}`,`hand_${t}`),s=e.get(`upperArm_${t}`),c=a.length()+o.length(),l=i(n.wrist).multiplyScalar(c).add(s);c>.48&&n.wrist[2]>.2&&n.wrist[1]<-.3&&(l.z+=.03),c<=.48&&n===pd.pocket&&(l.x-=.035*r);let u=ld(s,l,a,o,new E(-.77,0,.64*r),i(n.elbow)),[d,f]=[e.part(`hand_${t}`,`index1_${t}`),e.names.has(`others1_${t}`)?e.part(`hand_${t}`,`others1_${t}`):e.part(`hand_${t}`,`ring1_${t}`)],p=cd(f,d.clone().sub(f).cross(f).multiplyScalar(r),i(n.fingers),i(n.palm)),m=u.lower.clone().invert().multiply(p),h=o.clone().normalize(),{x:g,y:_,z:v}=h.clone().multiplyScalar(h.dot(new E(m.x,m.y,m.z))),y=new P(g,_,v,m.w).normalize(),b=u.upper.clone().invert().multiply(u.lower),x=e=>sd.clone().slerp(e,.5),S=new Map([[`upperArm_${t}`,u.upper],[`armBend_${t}`,x(u.upper)],[`foreArm_${t}`,b],[`elbowBend_${t}`,x(b)],[`foreArmTwist_${t}`,x(y)],[`hand_${t}`,m]]);for(let e of[`index`,`middle`,`ring`,`pinky`,`others`])for(let r of[1,2,3])S.set(`${e}${r}_${t}`,vd(n.curl*(e===`index`?.85:1),r,t));return S}var bd=e=>e*e*e*(e*(e*6-15)+10);function xd({name:e,seconds:t,right:n,left:r},i,a){let o=t/a.duration,s=a.tracks.map(e=>{let t=e.clone();return t.times=Float32Array.from(e.times,e=>e*o),t}),c=Math.round(t*10),l=Array.from({length:c+1},(e,n)=>n/c*t);for(let[e,a]of[[`R`,n],[`L`,r]]){if(a.every(([,e])=>e===`hang`))continue;let n=new Map(a.filter(([,e])=>e!==`hang`).map(([,t])=>[t,yd(i,e,pd[t])])),r=a.length===1?[0,t]:l,o=[...[...n.values()][0]?.keys()??[]].filter(e=>i.names.has(e));for(let e of o){let i=`${e}.quaternion`,o=s.findIndex(e=>e.name===i),c=o>=0?new it(s[o].times,s[o].values,4):null,l=(t,r)=>t===`hang`?c?new P().fromArray(c.evaluate(r)):new P:n.get(t)?.get(e)?.clone()??new P,u=/^hand/.test(e)?.07:_d.test(i)?.12:0,d=[];for(let e of r){let n=(e-u+t)%t,r=a.length-1;for(;r>0&&a[r][0]>n;)r--;let[i,o]=a[r],[s,c]=r+1<a.length?a[r+1]:[t,a[0][1]];d.push(...l(o,e).slerp(l(c,e),a.length===1?0:bd((n-i)/(s-i))).toArray())}let f=new rt(i,r,d);o>=0?s[o]=f:s.push(f)}}return new de(e,t,s)}var Sd=new WeakMap;function Cd(e){let t=Sd.get(e);return t&&(Sd.delete(e),e.tracks=t().tracks),e}var wd={Idle:14,Walk:16,Run:34,Talk:15,Speak:13,Sit:14,SitTalk:14,Wave:8};function Td({name:e,tracks:t},n){let r=wd[e];if(!r)return;let i=new P;for(let e of t){let t=_d.exec(e.name);if(!t||!n.names.has(e.name.split(`.`)[0]))continue;let a=vd(r,Number(t[2]),t[3]);for(let t=0;t<e.values.length;t+=4)i.fromArray(e.values,t).premultiply(a).toArray(e.values,t)}}var Ed=class{texture;shares;pivots;head;clips=new Map;constructor(e,t,n){this.shares=t.bones.map(ef),this.pivots=[`neck`,`spine`,`upperArm_L`,`upperArm_R`].map(e=>{let n=t.bones.findIndex(t=>t.name===e);return n<0?new E:new E().setFromMatrixPosition(t.boneInverses[n].clone().invert())});let r=t.bones.findIndex(e=>e.name===`head`);this.head=r<0?new E(0,-9,0):new E().setFromMatrixPosition(t.boneInverses[r].clone().invert());let i=0;for(let e of n){let t={first:i,rows:nd(e),duration:e.duration};this.clips.set(e.name,t),i+=t.rows}let a=t.bones.length*3+1;this.texture=new ft(new Uint16Array(a*i*4),a,i,ot,l),this.bake=this.fill(e,t,n)}bake;*fill(e,t,n){let{data:r,width:i}=this.texture.image,a=new et(e),o=new u,s=new u,c=new E;for(let l of n){let{first:n,rows:u}=this.clips.get(l.name);Cd(l),yield;let d=a.clipAction(l).play();for(let f=0;f<u;f++){d.time=l.duration*f/u,a.update(0),e.updateMatrixWorld(!0),o.copy(e.matrixWorld).invert(),t.bones.forEach((e,a)=>{let{elements:c}=s.multiplyMatrices(e.matrixWorld,t.boneInverses[a]).premultiply(o),l=((n+f)*i+a*3)*4;for(let e=0;e<3;e++)for(let t=0;t<4;t++)r[l+e*4+t]=T.toHalfFloat(c[t*4+e])});let p=t.bones.findIndex(e=>e.name===`spine`);if(p>=0){let e=((n+f)*i+t.bones.length*3)*4;c.setFromMatrixPosition(t.bones[p].matrixWorld).applyMatrix4(o),r.set([c.x,c.y,c.z,1].map(e=>T.toHalfFloat(e)),e)}f%4==3&&(yield)}d.stop()}a.uncacheRoot(e),this.texture.needsUpdate=!0}clip(e,...t){for(let n of[e,...t]){let e=this.clips.get(n);if(e)return e}throw Error(`No clip ${e} in this file.`)}has(e){return this.clips.has(e)}dispose(){this.texture.dispose()}};function ef(e){let t=0,n=0,r=[0,0];for(let i=e;i;i=i.parent)i.name===`head`?t=1:i.name===`neck`?t=Math.max(t,.45):i.name===`chest`?n=1:i.name===`spine`?n=Math.max(n,.5):/^(upperArm|armBend)_[LR]$/.test(i.name)&&(r[+!i.name.endsWith(`L`)]=1);return new c(t,n,r[0],r[1])}var tf=e=>`
#define CROWD_POSES
attribute vec4 skinIndex;
attribute vec4 skinWeight;
attribute vec4 aPose;
attribute vec3 aTint;
varying vec4 vTint;
varying vec3 vTone;
uniform vec3 uTones[ TONES ];
uniform highp sampler2D uPoses;
uniform float uPoseTime;
uniform vec4 uShares[ ${e} ];
uniform vec3 uPivots[ 4 ];
uniform vec3 uHead;
mat4 poseOfBone( const in int row, const in float bone ) {
  int x = int( bone + 0.5 ) * 3;
  vec4 a = texelFetch( uPoses, ivec2( x, row ), 0 );
  vec4 b = texelFetch( uPoses, ivec2( x + 1, row ), 0 );
  vec4 c = texelFetch( uPoses, ivec2( x + 2, row ), 0 );
  return mat4( a.x, b.x, c.x, 0.0, a.y, b.y, c.y, 0.0, a.z, b.z, c.z, 0.0, a.w, b.w, c.w, 1.0 );
}
/** The last places of the matrix of a copy are free, so they bring what this person does: see write() in event-crowd.ts. */
mat4 crowdPlace() {
  mat4 m = instanceMatrix;
  m[ 0 ].yw = m[ 1 ].xz = m[ 2 ].yw = vec2( 0.0 );
  m[ 1 ].w = 0.0;
  return m;
}
float crowdStance() { return instanceMatrix[ 0 ].y; }
float crowdWeight() { return instanceMatrix[ 2 ].y; }
/** To the left, down, and how far the shoulders turn along. */
vec3 crowdLook() { return vec3( instanceMatrix[ 0 ].w, instanceMatrix[ 1 ].w, instanceMatrix[ 2 ].w ); }
#define instanceMatrix crowdPlace()
int poseLegs = -1;
vec3 poseLift = vec3( 0.0 );
vec3 poseWaist( const in int row ) { return texelFetch( uPoses, ivec2( ${e} * 3, row ), 0 ).xyz; }
/** Hips and legs stand in their own way while the rest of the body follows the clip, on top of where the hips are. */
mat4 poseOf( const in float bone ) {
  bool legs = poseLegs >= 0 && uShares[ int( bone + 0.5 ) ].y == 0.0;
  int a = legs ? poseLegs : int( aPose.x + 0.5 ), b = legs ? poseLegs + 1 : int( aPose.y + 0.5 );
  float k = legs ? crowdWeight() : aPose.z;
  mat4 m = poseOfBone( a, bone ) * ( 1.0 - k ) + poseOfBone( b, bone ) * k;
  if ( ! legs ) m[ 3 ].xyz += poseLift;
  return m;
}
/** Also tells how sharply the body bends here, for the folds of the clothes. */
mat4 poseNow( out float bend ) {
  if ( crowdStance() > 0.5 ) {
    poseLegs = int( crowdStance() - 0.5 );
    poseLift = mix( poseWaist( poseLegs ), poseWaist( poseLegs + 1 ), crowdWeight() ) - mix( poseWaist( int( aPose.x + 0.5 ) ), poseWaist( int( aPose.y + 0.5 ) ), aPose.z );
  }
  mat4 x = poseOf( skinIndex.x ), y = poseOf( skinIndex.y );
  bend = 2.0 * min( skinWeight.x, 1.0 - skinWeight.x ) * length( x[ 1 ].xyz - y[ 1 ].xyz );
  mat4 all = x * skinWeight.x + y * skinWeight.y;
  if ( skinWeight.z > 0.0 ) all += poseOf( skinIndex.z ) * skinWeight.z;
  if ( skinWeight.w > 0.0 ) all += poseOf( skinIndex.w ) * skinWeight.w;
  return all;
}
float mannerHash( float n ) { return fract( sin( n * 78.233 ) * 43758.5453 ); }
float mannerBell( float x, float wide ) { return exp( - x * x / ( wide * wide ) ); }
/**
 * No two people who share a look have the same face: head, jaw, cheeks, nose, eyes and lips are a little wider, longer or fuller. Hair and
 * glasses follow, because the same ways hold for everything around the head. The share of the head keeps the shoulders out of it.
 */
vec3 faceOf( vec3 at, float seed ) {
  vec3 p = at - uHead;
  float all = smoothstep( -0.115, -0.045, p.y ), front = smoothstep( 0.0, 0.07, p.z ) * all;
  if ( all <= 0.0 ) return at;
  vec4 a = vec4( mannerHash( seed + 20.0 ), mannerHash( seed + 21.0 ), mannerHash( seed + 22.0 ), mannerHash( seed + 23.0 ) ) * 2.0 - 1.0;
  vec4 b = vec4( mannerHash( seed + 24.0 ), mannerHash( seed + 25.0 ), mannerHash( seed + 26.0 ), mannerHash( seed + 27.0 ) ) * 2.0 - 1.0;
  float side = sign( p.x ), nose = mannerBell( p.x, 0.021 ) * mannerBell( p.y - 0.006, 0.020 ) * smoothstep( 0.075, 0.105, p.z );
  float eye = mannerBell( abs( p.x ) - 0.032, 0.020 ) * front, lips = mannerBell( p.x, 0.030 ) * mannerBell( p.y + 0.030, 0.014 ) * front;
  p.x *= 1.0 + all * 0.040 * a.x + front * ( 0.085 * a.y * mannerBell( p.y + 0.045, 0.034 ) + 0.045 * a.z * mannerBell( p.y - 0.008, 0.024 ) ) + 0.24 * b.x * nose;
  p.z += 0.0045 * b.y * nose + 0.0022 * b.w * lips;
  // Longer or shorter below the eyes, and eyes that are more open or drawn up at their outer ends.
  p.y += all * 0.075 * a.w * min( p.y - 0.045, 0.0 ) + eye * mannerBell( p.y - 0.045, 0.017 ) * ( -0.16 * ( 0.5 + 0.5 * b.z ) * ( p.y - 0.045 ) + 0.09 * b.z * ( abs( p.x ) - 0.030 ) ) + lips * 0.28 * b.w * ( p.y + 0.030 );
  return p + uHead;
}
/** Turns that rest in between, from -1 to 1. */
float mannerGlance( float seed, float span ) {
  float t = uPoseTime / span + seed * 61.0, n = floor( t );
  return mix( mannerHash( n + seed ), mannerHash( n + 1.0 + seed ), smoothstep( 0.0, 0.62, ( t - n ) * span ) ) * 2.0 - 1.0;
}
mat3 mannerTurn( vec3 angles ) {
  vec3 s = sin( angles ), c = cos( angles );
  return mat3( c.y, 0.0, - s.y, 0.0, 1.0, 0.0, s.y, 0.0, c.y ) * mat3( 1.0, 0.0, 0.0, 0.0, c.x, s.x, 0.0, - s.x, c.x ) * mat3( c.z, s.z, 0.0, - s.z, c.z, 0.0, 0.0, 0.0, 1.0 );
}
mat3 mannerSpin = mat3( 1.0 );
vec3 mannerMove = vec3( 0.0 );
void mannerAdd( mat3 spin, vec3 pivot ) {
  mannerMove = spin * ( mannerMove - pivot ) + pivot;
  mannerSpin = spin * mannerSpin;
}
/** Habits of one person on top of the clip, before the pose bends the body: arms first, then the head, then the whole upper body. */
void mannerOf( float seed, float loose, float hangs ) {
  vec4 share = uShares[ int( skinIndex.x + 0.5 ) ] * skinWeight.x + uShares[ int( skinIndex.y + 0.5 ) ] * skinWeight.y + uShares[ int( skinIndex.z + 0.5 ) ] * skinWeight.z + uShares[ int( skinIndex.w + 0.5 ) ] * skinWeight.w;
  if ( share.y <= 0.0 || loose <= 0.0 ) return;
  float drift = sin( uPoseTime * ( 0.3 + 0.2 * seed ) + seed * 50.0 );
  if ( hangs > 0.0 && share.z + share.w > 0.0 ) {
    float left = step( share.w, share.z );
    vec3 hang = vec3( ( mannerHash( seed + 2.0 + left ) - 0.65 ) * 0.16 + 0.02 * drift, 0.0, ( -0.045 + 0.06 * mannerHash( seed + 4.0 + left ) ) * ( left * 2.0 - 1.0 ) );
    mannerAdd( mannerTurn( hang * max( share.z, share.w ) ), left > 0.5 ? uPivots[ 2 ] : uPivots[ 3 ] );
  }
  vec3 look = crowdLook();
  if ( share.x > 0.0 ) mannerAdd( mannerTurn( vec3( ( mannerHash( seed + 7.0 ) - 0.4 ) * 0.12 + 0.02 * drift + look.y, look.x, ( mannerHash( seed + 9.0 ) - 0.5 ) * 0.11 - 0.09 * look.x + 0.03 * mannerGlance( seed + 0.6, 6.0 ) ) * share.x ), uPivots[ 0 ] );
  // Above the hip that is pushed out the back bends the other way.
  float over = poseLegs >= 0 ? 1.0 - 2.0 * crowdWeight() : 0.0;
  mannerAdd( mannerTurn( vec3( ( mannerHash( seed + 10.0 ) - 0.4 ) * 0.07 + 0.012 * drift, look.z + 0.03 * drift, ( mannerHash( seed + 11.0 ) - 0.5 ) * 0.05 - 0.055 * over + 0.02 * mannerGlance( seed + 0.3, 8.0 ) ) * share.y ), uPivots[ 1 ] );
}
`,nf={body:`{
  bool bodySkin = vMapUv.y < 0.4385 && vMapUv.y > 0.058 && vMapUv.x < 0.4385 || vMapUv.x > 0.4385 && vMapUv.x < 0.722 && vMapUv.y < 0.28;
  // White shoes stay white below a red shirt.
  bool bodyShoe = vMapUv.x > 0.945 && vMapUv.y > 0.05 && vMapUv.y < 0.07;
  diffuseColor.rgb *= mix( bodySkin ? pow( vec3( vTint.w ), vec3( 1.0, 1.2, 1.4 ) ) * vTone : vec3( mix( 1.0, vTint.w, 0.6 ) ), vTint.rgb, bodyShoe ? 0.0 : diffuseColor.a );
  diffuseColor.a = 1.0;
}`,skin:`diffuseColor.rgb *= pow( vec3( vTint.w ), vec3( 1.0, 1.2, 1.4 ) );`,hair:`diffuseColor.rgb *= mix( vec3( 0.75 ), vec3( 2.1, 1.42, 1.0 ), smoothstep( 0.55, 1.0, vTint.x ) );`,strands:`diffuseColor.rgb *= mix( vec3( 0.88 ), vec3( 1.45, 1.14, 0.95 ), smoothstep( 0.55, 1.0, vTint.x ) );`,plain:``,shadow:``};function rf(e,t,n,r=``){let i=as[r],a=Object.values(as).map(e=>i?new E(...e).divide(new E(...i)):new E(1,1,1)),o=e.onBeforeCompile,s=e.customProgramCacheKey();e.onBeforeCompile=(r,i)=>{o.call(e,r,i),r.uniforms.uPoses={value:t.texture},r.uniforms.uPoseTime=hr,r.uniforms.uShares={value:t.shares},r.uniforms.uPivots={value:t.pivots},r.uniforms.uTones={value:a},r.uniforms.uHead={value:t.head},r.vertexShader=tf(t.shares.length).replace(`TONES`,String(a.length))+r.vertexShader.replace(`#include <skinbase_vertex>`,`float poseBend = 0.0;
mat4 pose = poseNow( poseBend );
float poseSeed = fract( instanceMatrix[ 3 ].x * 3.7 + instanceMatrix[ 3 ].z * 2.3 );
mannerOf( poseSeed, mod( floor( aPose.w / 8.0 ), 2.0 ), mod( floor( aPose.w / 16.0 ), 2.0 ) );
vTone = uTones[ int( floor( aPose.w / 64.0 ) ) ];
vTint = vec4( aTint, mod( aPose.w, 2.0 ) );${n===`hair`||n===`strands`?`
vTint.x = mannerHash( poseSeed + 30.0 );`:``}`).replace(`#include <skinnormal_vertex>`,`objectNormal = mat3( pose ) * ( mannerSpin * objectNormal );
#ifdef USE_TANGENT
objectTangent = mat3( pose ) * ( mannerSpin * objectTangent );
#endif`).replace(`#include <skinning_vertex>`,`#ifdef USE_MAP
// A bag would go through the back of a chair. Its points gather inside the body.
if ( mod( floor( aPose.w / 32.0 ), 2.0 ) > 0.5 && vMapUv.y > 0.05 && vMapUv.y < 0.07 ) {
  if ( vMapUv.x > 0.945 && position.y > 0.6 && position.z < -0.06 ) transformed = vec3( 0.0, 1.15, 0.0 );
  #ifdef USE_COLOR
    // So would its straps: the only black things on the trunk that are not in its middle. A watch hangs on an arm.
    if ( vMapUv.x > 0.755 && vMapUv.x < 0.769 && max( max( color.r, color.g ), color.b ) < 0.034 && abs( position.x ) > 0.026 && abs( position.x ) < 0.205 && position.y > 0.80 && position.y < uHead.y - 0.05 && uShares[ int( skinIndex.x + 0.5 ) ].z + uShares[ int( skinIndex.x + 0.5 ) ].w < 0.5 ) transformed = vec3( 0.0, 1.15, 0.0 );
  #endif
}
#endif
${n===`shadow`?``:`transformed = faceOf( transformed, poseSeed );
`}transformed = ( pose * vec4( mannerSpin * transformed + mannerMove, 1.0 ) ).xyz;`),n!==`shadow`&&(r.fragmentShader=`varying vec4 vTint;
varying vec3 vTone;
${r.fragmentShader.replace(`#include <map_fragment>`,`#include <map_fragment>
${nf[n]}`)}`)},e.customProgramCacheKey=()=>`${s}|poses-${n}-${t.shares.length}`,e.needsUpdate=!0}var af=[`#1c2230`,`#20242a`,`#25304f`,`#5b1f27`,`#1f4034`,`#7d2f52`,`#c9b23c`,`#2d6f8c`,`#20242a`,`#3a2b4d`],of=8,sf=.5,cf=.2,lf=null,uf=new e(.0055,.0055,.76,8).translate(0,-.3,0),df=new t(.032,.0095,8,14,Math.PI).rotateZ(Math.PI).translate(.032,-.67,0),ff=new A({name:`umbrella_steel`,color:`#8d9298`,roughness:.35,metalness:.8}),pf=new A({name:`umbrella_grip`,color:`#15161a`,roughness:.6}),mf=new E(-.15,1.2,.27),hf=.68,gf=class{person;root=new b;share=0;material;bones;constructor(e,t){this.person=e;let n=new F(af[Math.floor(t*997)%af.length]);this.material=new A({name:`umbrella_cloth`,color:n,roughness:.42,side:2});let r=[new m(function(){if(lf)return lf;let e=[],t=[];for(let n=0;n<=6;n++){let r=n/6;for(let i=0;i<=32;i++){let a=i/32*Math.PI*2,o=Math.abs(Math.sin(a*of/2)),s=sf*r*(1-.075*o*r);if(e.push(Math.cos(a)*s,cf*(1-r**2.1)-.016*o*r*r,Math.sin(a)*s),n<6&&i<32){let e=n*33+i;t.push(e,e+1,e+32+1,e+1,e+32+2,e+32+1)}}}return(lf=new M().setIndex(t)).setAttribute(`position`,new N(new Float32Array(e),3)),lf.computeVertexNormals(),lf}(),this.material),new m(uf,ff),new m(df,pf)];for(let e of r)e.castShadow=e.receiveShadow=!0,this.root.add(e);this.root.visible=!1,this.root.position.set(mf.x,mf.y+hf,mf.z),this.root.rotation.set(-.06,0,.07),e.add(this.root);let i=t=>e.getObjectByName(t),[a,o,s]=[i(`upperArm_R`),i(`foreArm_R`),i(`hand_R`)];this.bones=a&&o&&s?{upper:a,fore:o,hand:s}:null}update(e,t){if(this.share+=Math.max(-e*2.2,Math.min(e*2.2,+!!t-this.share)),this.root.visible=this.share>.35,!this.root.visible||(this.root.scale.set(this.share,1,this.share),!this.bones))return;this.person.updateWorldMatrix(!0,!0);let{upper:n,fore:r,hand:i}=this.bones,[a,o,s]=[n,r,i].map(e=>new E().setFromMatrixPosition(e.matrixWorld)),c=this.person.localToWorld(mf.clone()),[l,u]=[a.distanceTo(o),o.distanceTo(s)],d=c.clone().sub(a),f=Math.min(d.length(),(l+u)*.995);d.normalize();let p=new E(-.35,-1,-.15).transformDirection(this.person.matrixWorld),m=p.addScaledVector(d,-p.dot(d)).normalize(),h=(l*l-u*u+f*f)/(2*f),g=a.clone().addScaledVector(d,h).addScaledVector(m,Math.sqrt(Math.max(0,l*l-h*h))),_=Math.min(1,this.share*1.4);_f(n,o.sub(a),g.clone().sub(a),_),n.updateWorldMatrix(!1,!0);let v=new E().setFromMatrixPosition(r.matrixWorld);_f(r,new E().setFromMatrixPosition(i.matrixWorld).sub(v),a.clone().addScaledVector(d,f).sub(v),_)}dispose(){this.material.dispose(),this.root.removeFromParent()}};function _f(e,t,n,r){let i=new P().slerp(new P().setFromUnitVectors(t.normalize(),n.normalize()),r),a=e.parent.getWorldQuaternion(new P);e.quaternion.premultiply(a.clone().invert().multiply(i).multiply(a))}var vf=/^hair/i,yf=e=>vf.test(e.name),bf=`
#ifdef ALPHA_TO_COVERAGE
  float hairSoft = max( 0.62, 1.4 * fwidth( diffuseColor.a ) );
  diffuseColor.a = clamp( ( diffuseColor.a - 0.16 ) / hairSoft, 0.0, 1.0 );
  // A half covered pixel in front of a white shirt looks far too light, so the curve bends.
  diffuseColor.a *= 2.0 - diffuseColor.a;
  // At the outline there is one strand next to the other with air between them, not the edge of a helmet.
  float hairRim = 1.0 - abs( dot( normalize( vNormal ), normalize( vViewPosition ) ) );
  diffuseColor.a *= 1.0 - smoothstep( 0.80, 1.0, hairRim ) * smoothstep( 0.46, 0.72, hairFine * 0.65 + hairThick * 0.35 );
  if ( diffuseColor.a < 0.1 ) discard;
#else
  #include <alphatest_fragment>
#endif
diffuseColor.rgb *= 0.62 + 0.46 * hairFine + 0.34 * hairThick;`,xf=`
varying vec3 vStrand;
float strandCell( vec3 p ) { return fract( sin( dot( p, vec3( 127.1, 311.7, 74.7 ) ) ) * 43758.5453 ); }
float strandNoise( vec3 p ) {
  // Too far away to tell them apart, so nothing may flicker.
  float seen = 1.0 - smoothstep( 0.35, 1.1, max( length( dFdx( p.xz ) ), length( dFdy( p.xz ) ) ) );
  vec3 i = floor( p ), f = fract( p );
  f = f * f * ( 3.0 - 2.0 * f );
  const vec2 e = vec2( 0.0, 1.0 );
  float n = mix(
    mix( mix( strandCell( i ), strandCell( i + e.yxx ), f.x ), mix( strandCell( i + e.xyx ), strandCell( i + e.yyx ), f.x ), f.y ),
    mix( mix( strandCell( i + e.xxy ), strandCell( i + e.yxy ), f.x ), mix( strandCell( i + e.xyy ), strandCell( i + 1.0 ), f.x ), f.y ), f.z );
  return mix( 0.5, n, seen );
}
float hairFine = 0.5, hairThick = 0.5;
`,Sf=`#include <lights_physical_pars_fragment>
float hairLock = 0.0;
vec3 hairRing( const in vec3 strand, const in vec3 halfway, const in vec3 tint ) {
  float a = dot( normalize( strand ), halfway ), b = dot( normalize( strand + halfway * 0.16 ), halfway );
  // Strand by strand: some shine and the ones beside them do not.
  float streak = smoothstep( 0.25, 0.85, hairFine ) * ( 0.35 + 1.3 * hairThick );
  return streak * ( vec3( 0.022 ) * pow( max( 0.0, 1.0 - a * a ), 40.0 ) + tint * 1.1 * pow( max( 0.0, 1.0 - b * b ), 22.0 ) );
}
void RE_Direct_Hair( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  vec3 down = - viewMatrix[ 1 ].xyz;
  vec3 strand = normalize( down - geometryNormal * dot( down, geometryNormal ) * 0.94 + geometryNormal * hairLock );
  float facing = dot( geometryNormal, directLight.direction ), along = dot( strand, directLight.direction );
  float round = sqrt( max( 0.0, 1.0 - along * along ) ), lit = saturate( ( facing + 0.35 ) / 1.35 );
  reflectedLight.directDiffuse += directLight.color * BRDF_Lambert( material.diffuseColor ) * mix( saturate( facing ), round * lit, 0.65 );
  reflectedLight.directSpecular += directLight.color * lit * round * hairRing( strand, normalize( directLight.direction + geometryViewDir ), material.diffuseColor );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Hair`;function Cf(e){bn(e)?rr(e):yf(e)?function(e){nr(e);let{crown:t=[1.6,.03]}=e.userData;e.onBeforeCompile=e=>{e.vertexShader=e.vertexShader.replace(`#include <beginnormal_vertex>`,`#include <beginnormal_vertex>
vStrand = position - vec3( 0.0, ${t[0].toFixed(3)}, ${(t[1]-.03).toFixed(3)} );
vec3 fromCrown = vec3( position.x, max( 0.0, position.y - ${t[0].toFixed(3)} ), position.z - ${t[1].toFixed(3)} );
objectNormal = normalize( objectNormal * 0.2 + normalize( fromCrown + vec3( 0.0, 0.004, 0.0 ) ) );`),e.vertexShader=`varying vec3 vStrand;
${e.vertexShader}`,e.fragmentShader=(xf+e.fragmentShader).replace(`#include <map_fragment>`,`#include <map_fragment>
// They run from the crown outwards and then down.
vec3 hairRun = vec3( normalize( vStrand.xz + 1e-4 ), length( vStrand ) ).xzy;
hairFine = strandNoise( hairRun * vec3( 34.0, 11.0, 34.0 ) );
hairThick = strandNoise( hairRun * vec3( 8.0, 6.0, 8.0 ) + 9.0 );`).replace(`#include <color_fragment>`,`#include <color_fragment>
${xn}`).replace(`#include <alphatest_fragment>`,bf).replace(`#include <normal_fragment_begin>`,`#include <normal_fragment_begin>
#ifdef DOUBLE_SIDED
normal *= faceDirection;
#endif`).replace(`#include <lights_physical_pars_fragment>`,Sf).replace(`#include <lights_physical_fragment>`,`#include <lights_physical_fragment>
hairLock = clamp( ( sqrt( dot( diffuseColor.rgb, vec3( 0.3333 ) ) ) - 0.15 ) * 1.6, -0.2, 0.25 );`).replace(`#include <aomap_fragment>`,`#include <aomap_fragment>
reflectedLight.indirectSpecular *= 0.10 + 0.75 * hairFine * hairThick;`)},e.customProgramCacheKey=()=>`hair-${t.join()}`}(e):_l(e)?function(e){let t=e.name.startsWith(`BODY`)?`atlas`:`plain`;e.side=2,e.shadowSide=1;let n=e.onBeforeCompile,r=e.customProgramCacheKey();e.onBeforeCompile=(r,i)=>{n.call(e,r,i),Object.assign(r.uniforms,sr()),r.uniforms.uClothTime=hr,r.uniforms.uWireTall=sl,r.uniforms.uBareTone={value:e.userData.tone??[1,1,1]},r.vertexShader=vl+r.vertexShader.replace(`#include <begin_vertex>`,yl),r.fragmentShader=(bl+r.fragmentShader).replace(`#include <map_fragment>`,t===`atlas`?wl:`#include <map_fragment>`).replace(`#include <color_fragment>`,Tl(xl[t],Sl[t],Cl[t])).replace(`#include <roughnessmap_fragment>`,`#include <roughnessmap_fragment>
roughnessFactor = skinShare > 0.0 ? 0.56 + skinRough : mix( roughnessFactor, 0.30, clothShine );`).replace(`#include <normal_fragment_maps>`,El).replace(`#include <opaque_fragment>`,ur(`skinShare > 0.0`)).replace(`#include <aomap_fragment>`,eu).replace(`#include <lights_physical_pars_fragment>`,tu)},e.customProgramCacheKey=()=>`${r}|cloth-${t}`,e.needsUpdate=!0}(e):mr(e)&&function(e){let t=e.userData.tone??[1,1,1],n=e.onBeforeCompile,r=e.customProgramCacheKey(),i={value:t};e.onBeforeCompile=(t,r)=>{n.call(e,t,r),Object.assign(t.uniforms,sr(),{uSkinTone:i}),t.vertexShader=`varying vec2 vSkinAt;
${t.vertexShader.replace(`#include <begin_vertex>`,`#include <begin_vertex>
vSkinAt = ${lr(`position`)};`)}`,t.fragmentShader=(`varying vec2 vSkinAt;
uniform vec3 uSkinTone;
${cr}`+t.fragmentShader).replace(`#include <roughnessmap_fragment>`,`#include <roughnessmap_fragment>
skinShare = 1.0;
diffuseColor.rgb *= uSkinTone;
diffuseColor.rgb = skinPaint( diffuseColor.rgb, vSkinAt, dFdx( vSkinAt ), dFdy( vSkinAt ), vec4( 0.0, 0.25, 0.55, 0.5 ), roughnessFactor );`).replace(`#include <opaque_fragment>`,ur(`true`)).replace(`#include <normal_fragment_maps>`,`vec3 skinPlain = normal;
#include <normal_fragment_maps>
skinSoft = normalize( mix( skinPlain, normal, 0.4 ) );
normal = skinBend( normal, - vViewPosition );`).replace(`#include <aomap_fragment>`,`#include <aomap_fragment>
reflectedLight.indirectSpecular *= 0.50;
reflectedLight.indirectDiffuse = skinSky( reflectedLight.indirectDiffuse, diffuseColor.rgb );`).replace(`#include <lights_physical_pars_fragment>`,`#include <lights_physical_pars_fragment>
${dr}
void RE_Direct_Bare( const in IncidentLight directLight, const in vec3 geometryPosition, const in vec3 geometryNormal, const in vec3 geometryViewDir, const in vec3 geometryClearcoatNormal, const in PhysicalMaterial material, inout ReflectedLight reflectedLight ) {
  skinDirect( directLight, geometryNormal, geometryViewDir, material, reflectedLight );
}
#undef RE_Direct
#define RE_Direct RE_Direct_Bare`)},e.customProgramCacheKey=()=>`${r}|bare-skin`,e.needsUpdate=!0}(e)}var wf=`Crowd_`,Tf=class{gltf;clips;atlas=null;arms=new Map;constructor(e,t){this.gltf=e,function(e,t){if(!t)return;let n=new P;for(let{name:r,tracks:i}of e){let e=/Talk|Speak/.test(r)?0:.4;for(let r of i)if(r.name===`${t.name}.quaternion`)for(let i=0;i<r.values.length;i+=4)n.copy(t.quaternion).slerp(new P().fromArray(r.values,i),e).toArray(r.values,i)}}(e.animations,e.scene.getObjectByName(`jaw`));let n=n=>{let r=de.findByName(e.animations,n);if(!r)throw new H(t,`${t} has no "${n}" animation.`);return r};this.clips={Idle:n(`Idle`),Walk:n(`Walk`),Run:n(`Run`),Wave:n(`Wave`)},e.scene.updateMatrixWorld(!0),function(e,t){let n=de.findByName(t,`Idle`);if(!n||de.findByName(t,Eu[0]))return;let r=new ud(e);if(![`hips`,`thigh_L`,`foot_R`,`upperArm_L`,`hand_R`,`index1_L`].every(e=>r.names.has(e)))return;t.forEach(e=>Td(e,r)),function(e,t){let n=de.findByName(e,`Cheer`);if(!n)return;let r=new P;for(let e of n.tracks)if(/^(upperArm|armBend)_[LR]\.quaternion$/.test(e.name))for(let t=0;t<e.values.length;t+=4)sd.clone().slerp(r.fromArray(e.values,t),.68).toArray(e.values,t);let i=n.duration/t.duration,a=t.tracks.filter(e=>gd.test(e.name)).map(e=>{let t=e.clone();return t.times=Float32Array.from(e.times,e=>e*i),t});e.push(new de(`CheerOne`,n.duration,[...n.tracks.filter(e=>!gd.test(e.name)),...a]))}(t,n),t.push(...Eu.map(e=>function(e,t,n){let{left:r,right:i,over:a}=dd[e],s=t.get(`thigh_L`).x/.09,c=t.get(`hips`),l=new Map,u=(e,t)=>void l.set(e,[...l.get(e)??[],...t.toArray()]),d=[];for(let e of[1,-1]){let n=new P().setFromAxisAngle(id,e*-5*od).multiply(new P().setFromAxisAngle(ad,e*4.6*od)),o=e=>{let[n,a]=e===`L`?r:i;return new E(n*s,t.get(`foot_${e}`).y,a+c.z*.2)},l=e>0?`L`:`R`,f=e=>t.part(`hips`,`thigh_${e}`).applyQuaternion(n),p=new E((o(`L`).x+o(`R`).x)/2+e*a,0,(o(`L`).z+o(`R`).z)/2+(o(l).z-(o(`L`).z+o(`R`).z)/2)*.55-.03),m=(t.part(`thigh_${l}`,`shin_${l}`).length()+t.part(`shin_${l}`,`foot_${l}`).length())*.996,h=f(l).add(p),g=o(l);p.y=g.y+Math.sqrt(m**2-(h.x-g.x)**2-(h.z-g.z)**2)-f(l).y,d.push(...t.get(`hips`).add(p.clone().sub(c)).toArray()),u(`hips`,n);let _=n.clone().invert();for(let e of[`L`,`R`]){let n=(e===`L`?r:i)[2]*od,a=new E(Math.sin(n*.8),.25,Math.cos(n*.8)),s=ld(f(e).add(p),o(e),t.part(`thigh_${e}`,`shin_${e}`),t.part(`shin_${e}`,`foot_${e}`),rd,a),c=_.clone().multiply(s.upper),l=s.upper.clone().invert().multiply(s.lower);u(`thigh_${e}`,c),u(`hipBend_${e}`,sd.clone().slerp(c,.5)),u(`shin_${e}`,l),u(`kneeBend_${e}`,sd.clone().slerp(l,.5)),u(`foot_${e}`,s.lower.clone().invert().multiply(new P().setFromAxisAngle(id,n)))}}let f=1/15,p=[...l].filter(([e])=>t.names.has(e)).map(([e,t])=>new rt(`${e}.quaternion`,[0,f],t)),m=n.tracks.filter(e=>e.name.startsWith(`skirt`)).map(e=>{if(!/^skirt\d+a\.quaternion$/.test(e.name))return e.clone();let t=[1,-1].flatMap(t=>new P().setFromAxisAngle(ad,-t*(4.6*od+a*.75/.42)).multiply(new P().fromArray(e.values)).toArray());return new rt(e.name,[0,f],t)});return new de(e,f*2,[new o(`hips.position`,[0,f],d),...p,...m])}(e,r,n)),...md.flatMap(e=>{let n=de.findByName(t,e.on??`Idle`);if(!n)return[];let i=new de(e.name,e.seconds,[]);return Sd.set(i,()=>xd(e,r,n)),[i]}));let i=de.findByName(t,`Sit`);i&&t.push(...ed.map(e=>function(e,t){let n=1/15,r=t.tracks.filter(e=>/^(hips|thigh|hipBend|shin|kneeBend|foot|toe|skirt)/.test(e.name)).map(t=>{let r=t.getValueSize(),i=Array.from(t.values.slice(0,r)),a=/^(shin|kneeBend|foot)_([LR])\.quaternion$/.exec(t.name);if(a){let[t,n]=fd[e][a[2]===`L`?0:1],r=a[1]===`kneeBend`?.5:a[1]===`foot`?-.9:1,o=new P().setFromAxisAngle(rd,-t*r*od).multiply(new P().setFromAxisAngle(ad,n*r*od*(a[2]===`L`?-1:1)));new P().fromArray(i).multiply(o).toArray(i)}return r===4?new rt(t.name,[0,n],[...i,...i]):new o(t.name,[0,n],[...i,...i])});return new de(e,n*2,r)}(e,i)))}(e.scene,e.animations);let r=e.scene.getObjectByName(`head`),i=r&&new E().setFromMatrixPosition(r.matrixWorld);e.scene.traverse(e=>{I(e)&&/^skin/i.test(L(e)[0].name)&&ep(e)});for(let n of fn(e.scene))i&&yf(n)&&(n.userData.crown=[i.y+.07,i.z]),mr(n)&&(n.userData.tone=pr(n,t)),Cf(n),/^(LACE|SKIN_[fm]\d)/.test(n.name)&&ln(n)&&n.map&&(n.map.anisotropy=4)}create(e=0,t=null){let n=oe(this.gltf.scene),r=null;if(t){let i=us(t).filter(e=>this.has(e)),a=i[Math.floor(e*91.7%1*i.length)]??t;if(a!==t){let e=n.getObjectByName(wf+t),[i,o]=[t,a].map(e=>Ef(n.getObjectByName(wf+e)));if(e&&i.length>0&&o.length>0){i.forEach(e=>e.removeFromParent()),o.forEach(t=>e.add(t));let[n,s]=[as[t],as[a]];n&&s&&(r=s.map((e,t)=>e/n[t]))}}this.others(n,t).forEach(e=>e.removeFromParent());let o=this.scaleOf(t)*(.96+.08*(e*7.31%1)),s=o*(.96+.1*(e*3.77%1));n.scale.x*=s,n.scale.y*=o,n.scale.z*=s}return new ip(this,n,e,t,r)}stance(e){let t=de.findByName(this.gltf.animations,e);return t?Cd(t):null}arm(e){let t=this.arms.get(e);if(t)return t;let n=this.stance(e);if(!n)return null;let r=new de(`${e}Arm`,n.duration,n.tracks.filter(e=>gd.test(e.name)));return this.arms.set(e,r),r}has(e){return this.gltf.scene.getObjectByName(wf+e)!==void 0}parts(e){let t=[];return this.gltf.scene.getObjectByName(e)?.traverse(e=>{tp(e)&&t.push(e)}),t}get people(){let e=[];return this.gltf.scene.traverse(t=>{let n=/^Crowd_([a-z]+\d+)$/.exec(t.name);n&&e.push(n[1])}),e}allParts(){return this.people.flatMap(e=>this.parts(wf+e))}scaleOf(e){let{scale:t}=this.gltf.scene.getObjectByName(wf+e)?.userData??{};return typeof t==`number`&&t>.5&&t<1.5?t:1}get itemNames(){let e=[];return this.gltf.scene.traverse(t=>{/^Item_[A-Za-z]+$/.test(t.name)&&e.push(t.name)}),e}poses(){if(!this.atlas){let e;if(this.gltf.scene.traverse(t=>{!e&&tp(t)&&(e=t)}),!e)throw Error(`This file has no skeleton.`);this.atlas=new Ed(this.gltf.scene,e.skeleton,this.gltf.animations)}return this.atlas}others(e,t){let n=wf+t,r=[];return e.traverse(e=>{/^(Crowd|Far|Item)_/.test(e.name)&&!(e.name.startsWith(wf)&&/_\d+$/.test(e.name))&&!e.getObjectByName(n)&&r.push(e)}),r}dispose(){this.atlas?.dispose(),mn(this.gltf.scene)}},Ef=e=>{let t=[];return e?.traverse(e=>I(e)&&/^(skin|hair)/i.test(L(e)[0].name)&&t.push(e)),t};function ep({geometry:e}){let t=e.getAttribute(`position`);for(let e=0;e<t.count;e++)Math.abs(t.getX(e))<6e-4&&t.setX(e,0)}var tp=e=>e.isSkinnedMesh===!0,np=.25,rp=new Set([`f2`,`m2`,`m5`]),ip=class{root=new b;mixer;actions;durations;ownMaterials=[];phase=Math.random();speed=0;waveWeight=0;waving=!1;raining=!1;umbrella=null;hair=null;mood={seed:Math.random(),talk:0,smile:0};manner;legs;legSeconds=0;size;turning=0;constructor(e,t,n,r=null,i=null){this.size=t.scale.y,this.root.add(t),t.traverse(e=>{I(e)&&(e.castShadow=!0,e.receiveShadow=!0,e.frustumCulled=!1)}),n>0&&this.applyTint(t,n,i),this.liven(t),this.manner=new wu(t,e.clips.Walk,this.mood.seed),this.mixer=new et(t);let a=t=>this.mixer.clipAction(e.clips[t]);this.actions={Idle:a(`Idle`),Walk:a(`Walk`),Run:a(`Run`),Wave:a(`Wave`)},this.durations={walk:e.clips.Walk.duration,run:e.clips.Run.duration};let{Idle:o,Walk:s,Run:c,Wave:l}=this.actions;for(let e of[o,s,c])e.play().setEffectiveWeight(+(e===o));s.timeScale=c.timeScale=0,o.time=Math.random()*e.clips.Idle.duration,o.timeScale=this.manner.habit.slow;let u=this.mood.seed,d=e.stance(r&&/^f[2-6]$/.test(r)?`StandClose`:r&&u<.35?`StandOpen`:`StandClose`);this.legs=d&&this.mixer.clipAction(d).play().setEffectiveWeight(0),this.legs&&(this.legs.timeScale=0),this.legSeconds=d?d.duration/2:0;let f=r&&rp.has(r)&&u<.62?`Strap`:null,p=f&&e.arm(f);p&&this.mixer.clipAction(p).play().setEffectiveWeight(12),l.setLoop(D,1),l.clampWhenFinished=!0}get isWaving(){return this.waving}get stride(){return this.phase}wave(){this.waving||(this.waving=!0,this.actions.Wave.reset().play().setEffectiveWeight(this.waveWeight))}update(e,t,n=0){this.turning+=(Math.min(1,Math.abs(n)/1.1)-this.turning)*z(8,e),this.speed+=(t-this.speed)*z(14,e),t===0&&this.speed<.01&&(this.speed=0);let r=this.turning*R(1-this.speed/.7,0,1),i=function(e,t){let n=R(e/.45,0,1),r=R((e-li)/(4-li),0,1),i=ii(li*t.walk,4*t.run,r);return{idle:1-n,walk:n*(1-r),run:n*r,cadence:e/i}}(Math.max(this.speed/this.size,r*.42),this.durations),{Idle:a,Walk:o,Run:s,Wave:c}=this.actions;if(this.waving&&(c.time>=c.getClip().duration-np||this.speed>.3)&&(this.waving=!1),this.waveWeight+=(+!!this.waving-this.waveWeight)*z(10,e),this.legs){let e=i.idle**2;this.legs.setEffectiveWeight(Math.min(60,e/(1.0001-e))),this.legs.time=(1-this.manner.over)/2*this.legSeconds}this.waveWeight<.002&&!this.waving&&(this.waveWeight=0,c.stop());let l=1-this.waveWeight;a.setEffectiveWeight(i.idle*l),o.setEffectiveWeight(i.walk*l),s.setEffectiveWeight(i.run*l),c.setEffectiveWeight(this.waveWeight),this.mood.smile=this.waveWeight;let u=ii(1,this.manner.habit.step,i.walk);this.phase=(this.phase+Math.max(i.cadence/u,r*.85)*e)%1,o.time=this.phase*this.durations.walk,s.time=this.phase*this.durations.run,this.manner.release(),this.mixer.update(e),this.manner.apply(e,i.walk*l,i.idle*l,this.phase,this.waveWeight,this.legs!==null,r),this.umbrella?.update(e,this.raining)}dispose(){this.mixer.stopAllAction(),this.mixer.uncacheRoot(this.mixer.getRoot()),this.root.removeFromParent(),this.umbrella?.dispose();for(let e of this.ownMaterials)e.dispose();this.root.traverse(e=>e.skeleton?.dispose())}groom(e,t){return this.hair||(this.hair=function(e,t){let n=null,r=[];if(e.traverse(e=>{if(!I(e))return;let{name:t}=L(e)[0];/^SKIN_[fm]\d+$/.test(t)?n=e:/^HAIR_[fm]\d+$/.test(t)&&r.push(e)}),!n)return null;let i=n,a=t.on(L(i)[0].name.slice(5),i);return a?(i.parent?.add(a),{fine:a,plain:r}):null}(this.root,e),!this.hair)?null:(t(this.hair.fine),this.seenFrom(0),this.hair.fine)}seenFrom(e){if(this.lashes&&(this.lashes.visible=e<nu),this.lenses&&(this.lenses.visible=e<12),!this.hair)return;let t=e<6;if(this.hair.fine.visible!==t||this.hair.plain[0]?.visible===t){this.hair.fine.visible=t;for(let e of this.hair.plain)e.visible=!t}}get bones(){this.trunk??={head:this.root.getObjectByName(`head`)??null,chest:this.root.getObjectByName(`chest`)??null};let{head:e,chest:t}=this.trunk;return e&&t?{head:e,chest:t}:null}get face(){let e=this.ownMaterials.find(e=>/^SKIN_[fm]\d+$/.test(e.name));return e?{look:e.name.slice(5),material:e}:null}eachMesh(e){this.root.traverse(t=>{I(t)&&e(t)})}shelter(e,t){this.raining=e,e&&!this.umbrella&&(this.umbrella=new gf(this.root,this.mood.seed),this.umbrella.root.traverse(e=>{I(e)&&t(e)}))}regard(e,t,n){Object.assign(this.manner.regard,{left:e,down:t,share:n})}talk(e){this.mood.talk=e}lashes=null;lenses=null;trunk=null;liven(e){e.traverse(e=>{if(I(e)&&!Array.isArray(e.material)&&ni(e.geometry)){if(!this.ownMaterials.includes(e.material)){let t=e.material.clone();Cf(t),this.ownMaterials.push(t),e.material=t}ti(e.material,this.mood,en(e.geometry))}}),this.lenses=function(e){let t=null;e.traverse(e=>{!t&&e.isSkinnedMesh&&!Array.isArray(e.material)&&/^BODY/.test(e.material.name)&&(t=e)});let n=t,r=n?n.skeleton.bones.findIndex(e=>e.name===`head`):-1,i=n&&r>=0?function(e){let t=pl.get(e);if(t!==void 0)return t;let n=[],r=[],i=[];for(let t of ml(e)){let e=t.reduce((e,t)=>e.add(t),new E).divideScalar(t.length),a=Array.from({length:ul},()=>({sum:new E,count:0}));for(let n of t){let t=a[Math.floor((Math.atan2(n.y-e.y,n.x-e.x)/Math.PI+1)/2*ul)%ul];t.sum.add(n),t.count++}let o=a.filter(e=>e.count).map(e=>e.sum.divideScalar(e.count)),s=o.length;if(s<12)continue;let c=new E;o.forEach((t,n)=>c.add(t.clone().sub(e).cross(o[(n+1)%s].clone().sub(e)))),c.normalize(),c.z<0&&c.negate();let l=Math.max(...o.map(t=>t.distanceTo(e))),u=n.length/3;for(let t=0;t<=dl;t++){let i=t/dl;for(let a of t?o:[e]){let t=e.clone().lerp(a,i),o=t.clone().sub(e);t.addScaledVector(c,l*l*(1-i*i)/(2*fl)),n.push(...t.toArray()),r.push(...o.addScaledVector(c,fl).normalize().toArray())}}for(let e=0;e<dl;e++)for(let t=0;t<s;t++){let[n,r]=[u+1+(e-1)*s+t,u+1+(e-1)*s+(t+1)%s];e?i.push(n,n+s,r,r,n+s,r+s):i.push(u,u+1+t,u+1+(t+1)%s)}}let a=null;return i.length&&((a=new M).setAttribute(`position`,new N(new Float32Array(n),3)),a.setAttribute(`normal`,new N(new Float32Array(r),3)),a.setIndex(i)),pl.set(e,a),a}(n.geometry):null;if(!n||!i)return null;let a=new m(i,hl??=new A({name:`LENS`,color:0,roughness:.07,metalness:0,transparent:!0,opacity:.07,depthWrite:!1,fog:!1,side:0,blending:5,blendEquation:100,blendSrc:201,blendDst:205,blendSrcAlpha:200,blendDstAlpha:201}));return a.name=`lenses`,a.matrixAutoUpdate=!1,a.matrix.copy(n.skeleton.boneInverses[r]).multiply(n.bindMatrix),a.frustumCulled=!1,a.castShadow=a.receiveShadow=!1,a.onBeforeRender=e=>void(sl.value=e.getCurrentViewport(gl).w),n.skeleton.bones[r].add(a),a}(e),this.lashes=fu(e,this.mood),this.lashes&&this.ownMaterials.push(this.lashes.material)}applyTint(e,t,n){let r=new Map,i={h:0,s:0,l:0},a=t-.5;e.traverse(e=>{if(!I(e))return;let t=L(e).map(e=>{if(/skin|face|eye|teeth|lip|mouth|lace/i.test(e.name)||!ln(e))return e;let t=r.get(e);if(!t){let o=e.clone();n&&_l(o)&&(o.userData.tone=n),Cf(o),o.color.getHSL(i),o.color.setHSL((i.h+a*.05+1)%1,i.s,R(i.l*(1+a*.3),0,1)),t=o,r.set(e,t),this.ownMaterials.push(t)}return t});e.material=t.length===1?t[0]:t})}},ap=new Set([`Idle`,`Talk`,`Phone`]),op=2.1,sp=7.5,cp=.95,lp=.6,up=new Set([`f2`,`f3`,`f4`,`f5`,`f6`]),dp=new Set([`f2`,`m2`,`m5`]),fp=new Set([`f8`,`m8`,`m9`,`m10`,`f11`,`f12`]),pp=[`TalkRight`,`TalkLow`,`Talk`],U=(e,t,n)=>t+e()*(n-t),mp=(e,t)=>t[Math.min(t.length-1,Math.floor(e()*t.length))];function hp(e,t){let n=e.clips[0],r=e.acts.length===0&&ap.has(n),i=[n===`Sit`?`Sit`:`Idle`];n===`Sit`&&i.push(...[`SitLap`,`SitLap`,`SitFold`,`SitHalf`].filter(()=>t()<.5));let a=n!==`Sit`||e.acts.length>0||t()<.22?null:up.has(e.model)?mp(t,[`SitTuck`,`SitClose`,`SitClose`]):mp(t,ed);r&&(dp.has(e.model)&&t()<.7&&i.push(`Strap`,`Strap`),(up.has(e.model)||t()<.35)&&i.push(`Clasp`),(up.has(e.model)||e.model===`f7`)&&t()<.5&&i.push(`Across`),!up.has(e.model)&&!fp.has(e.model)&&e.model!==`m12`&&e.model!==`m11`&&t()<.7&&i.push(`Pocket`));let o=r||e.acts.length===0&&(n===`Clap`||n===`Cheer`)?up.has(e.model)?`StandClose`:mp(t,Eu):null,s=t()<.5?0:1;return{at:e.position,yaw:e.yaw,model:e.model,clips:e.clips,random:t,group:null,rests:i,free:r,stance:o,seat:a,weight:o?s:.5,look:[0,0,0],speaks:!1,clip:r&&n!==`Phone`||n===`Sit`?mp(t,i):n,left:t()*9,eyes:[0,0],eyesLeft:t()*2,leg:s,legLeft:t()*9,nod:0,pace:[0,0,0],legPace:0,clock:t()*50}}function gp(e){let t=[],n=(e,t)=>Math.abs(oi(e.yaw,ci(t.at[0]-e.at[0],t.at[2]-e.at[2])))<1.75;for(let r of e){if(!r.free||r.group)continue;let i={members:[r],speaker:null,left:r.random()*2};r.group=i;for(let t of i.members)for(let r of e){if(i.members.length>=6)break;!r.free||r.group||Math.abs(t.at[1]-r.at[1])>.8||Math.hypot(t.at[0]-r.at[0],t.at[2]-r.at[2])>op||!n(t,r)||!n(r,t)||(r.group=i,i.members.push(r))}i.members.length>1?t.push(i):r.group=null}return t}function _p(e,t){if(e.left-=t,e.left>0)return;let{members:n,speaker:r}=e,i=n[0].random;r&&(r.speaks=!1);let a=n.filter(e=>e!==r&&e.clip!==`Phone`&&e.clip!==`Wave`),o=a.length===0||i()<.16?null:mp(i,a);if(e.speaker=o,e.left=o?U(i,2.5,8.5):U(i,.8,2.6),o){o.speaks=!0,o.left=Math.min(o.left,U(i,.1,.9));for(let e of n)e!==o&&e.eyes!==o&&(e.eyesLeft=Math.min(e.eyesLeft,U(e.random,.15,1.1)))}}function vp(e,t,n,r,i){let a=e-n,o=(t+r*a)*i,s=Math.exp(-r*i);return[n+(a+o)*s,(t-r*o)*s]}var yp=.3,bp=.55,xp=45,Sp=1.2,Cp=.9,wp=2.4,Tp=25,Ep=.42,em=new Set([`Idle`,`Talk`,`Clap`,`Cheer`,`Phone`]),tm=9.81,nm=class{light;root=new b;range=130;fullRange=16;shadows=!0;raining=null;bodies=[];atlases=[];scenes;people=[];heads=new Map;toGroom=[];hair=null;assets=[];layers=[];frustum=new g;projection=new u;constructor(e,t,n=null){this.light=t,this.root.name=`events`,this.scenes=e.map((e,t)=>{let r={...e,people:function(e){let t=e.map(e=>({...e})),n=t.map(e=>!rs.has(e.model)&&!e.acts.some(([,e])=>e.startsWith(`Volley`))),r=t.map((e,n)=>t.flatMap((t,r)=>{let i=Math.hypot(e.position[0]-t.position[0],(e.position[1]-t.position[1])*2,e.position[2]-t.position[2]);return n!==r&&i<is?[{j:r,weight:1/(.2+i*i)}]:[]})),i=(e,n,i)=>r[e].reduce((e,{j:r,weight:a})=>r!==i&&t[r].model===n?e+a:e,0);for(let e=0;e<4;e++){let e=!1;for(let r=0;r<t.length;r++){let a=n[r]?i(r,t[r].model,-1):0;if(a===0)continue;let o=-1,s=1e-6;for(let e=0;e<t.length;e++){if(!n[e]||t[e].model===t[r].model||t[e].model[0]!==t[r].model[0])continue;let c=a+i(e,t[e].model,-1)-i(r,t[e].model,e)-i(e,t[r].model,r);c>s&&(s=c,o=e)}if(o<0)continue;let[c,l]=[t[r],t[o]];[c.model,l.model]=[l.model,c.model],[c.tint,l.tint]=[l.tint,c.tint],e=!0}if(!e)break}return t}(e.people)};{let e=r.people,t=e.map(e=>hp(e,()=>.5)),n=(e,t)=>{let n=Math.sin(e[0]*12.9898+e[2]*78.233+t*37.719)*43758.5453;return n-Math.floor(n)},i=new Map(t.map((e,t)=>[e,t]));for(let{members:r}of gp(t)){let t=r.length,[a,o]=[0,2].map(e=>r.reduce((t,n)=>t+n.at[e],0)/t);for(let s of r){let r=e[i.get(s)??0],[c,l,u]=r.position,d=.88+.22*n(r.position,1),f=(n(r.position,2)-.5)*(t>2?.75:.5),[p,m]=[(c-a)*d,(u-o)*d],h=[a+p*Math.cos(f)+m*Math.sin(f),l,o+m*Math.cos(f)-p*Math.sin(f)];r.yaw+=f+(n(r.position,3)-.5)*.7,r.position=h}}}let i=Math.max(1,r.people.length),a=e=>r.people.reduce((t,n)=>t+n.position[e],0)/i,[o,s,c]=[a(0),a(1),a(2)],l=Math.max(0,...r.people.map(e=>Math.hypot(e.position[0]-o,e.position[1]-s,e.position[2]-c)))+Sp,u=ds(r.people,t),d=u.map(e=>hp(e,ym(e.position[0]*13.7+e.position[2]*7.3+e.position[1])));return{event:r,people:u,minds:d,circles:gp(d),x:o,y:s,z:c,radius:l,clock:0,running:!1,ball:r.ball.length>1?this.addBall(n):null}})}get count(){return this.people.length}clock(e){let t=this.scenes.find(({event:t})=>t.id===e);return t?.running?t.clock:null}add(e){let t=new Map;for(let n of this.scenes)for(let r of n.people)e.has(r.model)&&t.set(r.model,[...t.get(r.model)??[],{spec:r,scene:n}]);if(this.assets.push(e),this.lend(e),t.size===0)return;let n=e.poses();Si(n.bake),this.atlases.includes(n)||this.atlases.push(n);for(let[r,i]of t){let t=(e,t=!1)=>this.together(e,(e,a)=>this.layer(e,n,i.length,t,r,a)),{near:a,far:o}=dm(e,r,e=>!um(e)),s={model:r,asset:e,atlas:n,near:t(a.map(_m)),far:t(o.map(_m)),shadow:t(o,!0),items:new Map(e.itemNames.map(n=>[n.slice(5),t(e.parts(n))])),people:[]};for(let{spec:t,scene:a}of i)s.people.push(this.join(t,a,n,r,e.scaleOf(r)));this.people.push(...s.people),this.bodies.push(s)}for(let t of this.bodies)t.atlas===n&&this.fit(t,e,t.model);this.assets.forEach(e=>this.lend(e))}lend(e){for(let t of this.bodies)for(let n of t.people){let{head:r}=n.spec;n.head!==r&&e.has(r)&&this.fit(t,e,r)&&(n.head=r)}}fit(e,t,n){let{atlas:r}=e,i=this.heads.get(r)??new Map;if(this.heads.set(r,i),i.has(n))return!0;let{near:a,far:o}=dm(t,n,um);if(a.length===0)return!1;let s=this.bodies.reduce((e,t)=>t.atlas===r?e+t.people.filter(e=>e.spec.head===n||t.model===n).length:e,0),c=new Map,l=r=>{let i=c.get(r)??(t===e.asset&&n===e.model?r:function(e,t){let n=t.parts(`Crowd_${t.people[0]}`)[0].skeleton,{bones:r}=e.skeleton,i=e=>{let t=e.bones.findIndex(e=>e.name===`neck`);return new E().setFromMatrixPosition(e.boneInverses[t].clone().invert())},a=i(n).sub(i(e.skeleton)),o=new Map(n.bones.map((e,t)=>[e.name,t])),s=o.get(`chest`)??0,c=pm(e.geometry),l=c.getAttribute(`position`),u=new Float32Array(l.count*3),d=c.getAttribute(`normal`),f=i(e.skeleton).y;for(let e=0;e<l.count;e++){let t=.012*R((f+.03-l.getY(e))/.05,0,1);u.set([l.getX(e)+a.x-d.getX(e)*t,l.getY(e)+a.y-d.getY(e)*t,l.getZ(e)+a.z-d.getZ(e)*t],e*3)}c.setAttribute(`position`,new N(u,3));let p=c.getAttribute(`skinIndex`),m=new Uint16Array(p.count*4);for(let e=0;e<p.count;e++)for(let t=0;t<4;t++)m[e*4+t]=o.get(r[p.getComponent(e,t)]?.name??``)??s;return c.setAttribute(`skinIndex`,new N(m,4)),fm(e,c)}(r,e.asset));return c.set(r,i),i},u=(e,t=!1)=>this.together(e,(e,n)=>this.layer(l(e),r,s,t,``,n)),d={near:a.map(e=>this.layer(l(e),r,s,!1)),far:u(o),shadow:u(o,!0)},f=t.parts(`Crowd_${n}`).map(gm).find(e=>e!==null);f&&(d.glasses=[this.layer(l(f),r,s,!1)]),i.set(n,d);let p=e=>{let t=a.findIndex(e=>!yf(L(e)[0])),i=e.on(n,a[t]);i&&(d.close=[d.near[t],this.layer(l(i),r,s,!1)])};return this.toGroom.push(p),this.hair&&p(this.hair),!0}groom(e){this.hair=e,this.toGroom.forEach(t=>t(e))}update(e,t,n,r){t.updateMatrixWorld(),this.frustum.setFromProjectionMatrix(this.projection.multiplyMatrices(t.projectionMatrix,t.matrixWorldInverse));let i=t.position,a=new Set;for(let t of this.scenes){let{event:n}=t,r=Math.hypot(t.x-i.x,t.y-i.y,t.z-i.z)-t.radius<this.range;if(t.running=r,t.ball&&(t.ball.visible=r),r){a.add(t),t.clock=(t.clock+e)%n.period,t.ball&&vm(n.ball,t.clock,t.ball.position);for(let n of t.circles)_p(n,e)}}let o=r&&this.neighbour(r);for(let t of this.bodies)for(let s of t.people)a.has(s.scene)&&!this.away(s)&&this.show(s,t,e,i,n,r,s===o);this.layers.forEach(sm)}*faces(e,t){for(let n of this.bodies)for(let r of n.people){let[i,a,o]=r.spec.position,s=Math.hypot(i-e.x,a+(r.name.startsWith(`Sit`)?1.15:1.5)-e.y,o-e.z);if(s>t||!r.scene.running||this.away(r))continue;let c=this.heads.get(n.atlas)?.get(r.head)?.near.find(({mesh:e})=>!yf(e.material));c&&(yield{look:r.head,range:s,material:c.mesh.material})}}isNear(e){return this.neighbour(e)!==null}greet(e){let t=this.neighbour(e);t&&(t.cooldown=0)}makeRoom(e){for(let t of this.people){if(this.away(t))continue;let[n,r,i]=t.spec.position,a=e.x-n,o=e.z-i,s=Math.hypot(a,o);if(s>=Ep||Math.abs(e.y-r)>1)continue;let c=s>.001?Ep/s:0;e.x=c?n+a*c:n+Ep,c&&(e.z=i+o*c)}}dispose(){for(let{mesh:e}of this.layers)e.dispose(),e.geometry.dispose(),e.customDepthMaterial?.dispose(),e.material.dispose();for(let{ball:e}of this.scenes)e?.geometry.dispose();this.root.removeFromParent()}away({spec:{position:e}}){return this.raining?.(e[0],e[2])??!1}neighbour(e){let t=null,n=wp;for(let r of this.people){if(this.away(r))continue;let[i,a,o]=r.spec.position,s=Math.hypot(e.x-i,(e.y-a)*2,e.z-o);s>=n||!em.has(r.spec.clips[0])||r.spec.acts.length>0||(n=s,t=r)}return t}show(e,t,n,r,i,a,o){this.act(e,t.atlas,n,r,a,o);let[s,c,l]=e.spec.position,u=c+Cp,d=Math.hypot(s-r.x,u-r.y,l-r.z);if(d>this.range+Sp)return;let f=this.heads.get(t.atlas)?.get(e.head),p=n=>{am(t[n],e),f&&am(f[n],e)};if(this.shadows){let e=s-i.center.x,t=u-i.center.y,n=l-i.center.z,r=Math.abs(e*i.right.x+t*i.right.y+n*i.right.z),a=Math.abs(e*i.up.x+t*i.up.y+n*i.up.z);r<i.range+Sp&&a<i.range+Sp&&(i.reach?.touches(s,u,l,Sp)??!0)&&p(`shadow`)}if(this.frustum.planes.some(({normal:e,constant:t})=>e.x*s+e.y*u+e.z*l+t<-1.2))return;if(d>this.fullRange)return p(`far`);am(t.near,e),f&&am(d<6&&f.close||f.near,e),f?.glasses&&e.spec.glasses&&am(f.glasses,e);let m=t.items.get(e.name);m&&am(m,e)}act(e,t,n,r,i,a){let{spec:o,scene:s,mind:c}=e;e.time+=n*e.pace,e.left-=n,e.fade=Math.max(0,e.fade-n/(c.free?bp:yp)),e.cooldown=Math.max(0,e.cooldown-n);let[l,,u]=o.position;if(Math.abs(l-r.x)<xp&&Math.abs(u-r.z)<xp&&function(e,t,n,r){let{random:i,at:a,look:o,pace:s}=e;e.clock+=t,e.free&&(e.left-=t,e.left<=0&&function(e,t){let{random:n}=e;if(e.speaks){let r=(e.clip===`Strap`||e.clip===`Pocket`||e.clip===`Across`)&&n()<.35,i=e.clip===`Clasp`?[`TalkFold`]:pp.filter(t=>t!==e.clip),a=r?e.clip:mp(n,i);e.left=r?U(n,1.5,3.5):t(a)-.5,e.clip=a}else e.clips.includes(`Phone`)&&e.clip!==`Phone`&&n()<(e.clips[0]===`Phone`?.75:e.group?.14:.35)?(e.clip=`Phone`,e.left=U(n,7,22)):e.model[0]===`f`&&!fp.has(e.model)&&e.clip===`Idle`&&n()<.22?(e.clip=`Hair`,e.left=t(`Hair`)-.6):e.clips.includes(`Wave`)&&n()<.3?(e.clip=`Wave`,e.left=t(`Wave`)-.4):(e.clip=mp(n,e.rests),e.left=U(n,6,20))}(e,r)),e.stance&&(e.legLeft-=t,e.legLeft<=0&&(e.leg=i()<.2?.5:e.leg>.5?U(i,0,.12):U(i,.88,1),e.legLeft=U(i,5,e.speaks?11:19)),[e.weight,e.legPace]=vp(e.weight,e.legPace,e.leg,2.6,t));let c=n?Math.hypot(n.x-a[0],n.z-a[2]):1/0,l=n&&c<sp?Math.abs(oi(e.yaw,ci(n.x-a[0],n.z-a[2])))>2:!0;e.eyesLeft-=t,e.eyesLeft<=0&&function(e,t){let{random:n,group:r}=e,i=n(),a=(t,r)=>{e.eyes=[(n()*2-1)*t,(n()-.35)*r]};if(e.clip===`Phone`){i<.72||!r?(e.eyes=[U(n,-.06,.06),.12],e.eyesLeft=U(n,2.5,8)):(e.eyes=r.speaker&&r.speaker!==e?r.speaker:mp(n,r.members.filter(t=>t!==e)),e.eyesLeft=U(n,.9,2.2));return}if(t<sp&&e.eyes!==`visitor`&&i<(t<3?.6:.2)){e.eyes=`visitor`,e.eyesLeft=U(n,.9,t<3?3.2:1.9);return}if(r){let t=r.members.filter(t=>t!==e);e.speaks?n()<.24?(a(.9,.35),e.eyesLeft=U(n,.5,1.4)):(e.eyes=mp(n,t),e.eyesLeft=U(n,1.1,3.2)):r.speaker&&n()<.74?(e.eyes=r.speaker,e.eyesLeft=U(n,1.6,5),n()<.5&&(e.nod=U(n,.7,1.5))):n()<.45?(e.eyes=mp(n,t),e.eyesLeft=U(n,.7,2.2)):(a(1.1,.5),e.eyesLeft=U(n,.7,2.4));return}let o=e.stance===null;n()<.6?a(o?.16:.35,.22):a(o?.6:1.15,.4),e.eyesLeft=U(n,1.4,o?7:5)}(e,l||!n||Math.abs(n.y-a[1])>2.5?1/0:c);let[u,d]=[0,0];if(Array.isArray(e.eyes))[u,d]=e.eyes;else{let t=e.eyes===`visitor`?n&&[n.x,n.y,n.z]:e.eyes.at;t&&(u=oi(e.yaw,ci(t[0]-a[0],t[2]-a[2])),d=R((a[1]-t[1])/Math.max(.6,Math.hypot(t[0]-a[0],t[2]-a[2])),-.4,.5))}e.nod=Math.max(0,e.nod-t),e.nod>0&&(d+=.09*Math.max(0,Math.sin(e.nod*11))),e.speaks&&(d+=.035*Math.sin(e.clock*5.1)*Math.sin(e.clock*1.7)+.02),u=R(u,-1.5499999999999998,1.5499999999999998);let f=R(u*(e.stance?.38:.2),-.6,lp);[o[2],s[2]]=vp(o[2],s[2],f,4,t),[o[0],s[0]]=vp(o[0],s[0],R(u-o[2],-.95,cp),9,t),[o[1],s[1]]=vp(o[1],s[1],d,9,t)}(c,n,i,e=>t.clip(e,`Idle`).duration),o.acts.length>0){let{clock:r,event:i}=s,a=o.acts.find(([e,n])=>r>=e&&r<e+t.clip(n,o.clips[0],`Idle`).duration-yp),c=a?a[1]:o.clips[0];c!==e.name&&rm(e,t,c,1/0),a?e.time=r-a[0]:r+n>i.period&&(e.left=1/0)}else if(c.free){if(a&&e.cooldown===0&&t.has(`Wave`)){e.cooldown=Tp,c.clip=`Wave`,c.left=t.clip(`Wave`).duration-bp;for(let e of c.group?.members??[c]){(e===c||c.random()<.7)&&([e.eyes,e.eyesLeft]=[`visitor`,e===c?4:1+c.random()*2]);for(let t of this.people)t.mind===e&&(t.cooldown=Tp)}}c.clip!==e.name&&rm(e,t,c.clip,1/0)}else if(e.left<=0){let{clips:n}=o,r=n.length>1&&(e.name===n[0]||e.name.startsWith(n[0])||c.rests.includes(e.name))?n[1+Math.floor(c.random()*(n.length-1))]:n[0]===`Sit`?c.rests[Math.floor(c.random()*c.rests.length)]:n[0];rm(e,t,r===`Cheer`&&c.random()<.55&&t.has(`CheerOne`)?`CheerOne`:r,3+c.random()*7)}}join(e,t,n,r,i){let a=t.minds[t.people.indexOf(e)],o=ym(e.position[0]*3.1+e.position[2]*17.9),s=a.clip,c=n.clip(s,`Idle`),l=e.acts.some(([,e])=>e.startsWith(`Volley`)),u=l?0:s.startsWith(`Sit`)?.05:.1,d=1+(o()-.5)*u,f=l?1:.95+o()**1.5*.14;return{spec:e,scene:t,head:r,scale:i*d,legs:n.clip(a.stance??a.seat??`Idle`,`Idle`).first,build:f,shade:lm(e.head,o()),tint:new F(e.tint??`#ffffff`),name:s,clip:c,time:o()*c.duration,pace:.86+o()*.28,left:o()*9,from:0,fade:0,mind:a,cooldown:0}}together(e,t){let n=[];for(let r of e)n.push(t(r,n[0]??null));return n}layer(e,t,n,r,i=``,a=null){let o=new M;o.setIndex(e.geometry.index);for(let[t,n]of Object.entries(e.geometry.attributes))o.setAttribute(t,n);let s=a?.pose??new f(new Float32Array(n*4),4).setUsage(35048),c=a?.tint??new f(new Float32Array(n*3),3).setUsage(35048);o.setAttribute(`aPose`,s),o.setAttribute(`aTint`,c);let l=L(e)[0].clone();r||Cf(l),!r&&ni(o)&&ti(l,null,en(e.geometry)),rf(l,t,bn(l)?`strands`:yf(l)?`hair`:/^skin/i.test(l.name)?`skin`:/^LACE/.test(l.name)?`plain`:`body`,i);let u=new S(o,l,n);if(u.name=e.name,a?u.instanceMatrix=a.mesh.instanceMatrix:u.instanceMatrix.setUsage(v),u.frustumCulled=!1,u.receiveShadow=!0,u.castShadow=r,r){let e=new p({depthPacking:re});rf(e,t,`shadow`),u.customDepthMaterial=e,es(u)}this.light(u),this.root.add(u);let d={mesh:u,pose:s,tint:c,count:0,follows:a!==null};return this.layers.push(d),d}addBall(e){let t=null;return e?.traverse(e=>{if(t||!I(e))return;let n=e.geometry.clone(),r=n.getAttribute(`position`);n.setAttribute(`position`,new ae(Array.from({length:r.count*3},(e,t)=>r.getComponent(Math.floor(t/3),t%3)),3)),t=new m(n.applyMatrix4(e.matrixWorld),e.material)}),t??=new m(new vt(.105,20,14),new A({color:`#e8c83a`,roughness:.6})),t.castShadow=!0,this.light(t),this.root.add(t),t}};function rm(e,t,n,r){n===e.name||(e.from=e.clip.first+Math.round(im(e))%e.clip.rows,e.fade=1,e.name=n,e.clip=t.clip(n,e.spec.clips[0],`Idle`),e.time=0),e.left=r}var im=({clip:e,time:t})=>t/e.duration%1*e.rows;function am(e,t){let{name:n,clip:r,fade:i,from:a,scale:o,build:s,shade:c,tint:l,spec:u,mind:d}=t,{yaw:f}=u,p=im(t),m=Math.floor(p),h=i>0,g=h?a:r.first+m,_=r.first+(h?m:(m+1)%r.rows),v=h?1-i*i*(3-2*i):p-m,y=((d.free?d.speaks:/Talk|Speak/.test(n))?2:0)+(n.includes(`Wave`)||n.includes(`Cheer`)||n.includes(`Clap`)?4:0)+(/^(Sit|Eat)/.test(n)?32:0)+(u.acts.length>0?0:8+(n===`Idle`||n===`Wave`||n.startsWith(`Talk`)&&n!==`TalkFold`?16:0))+Math.max(0,cm.indexOf(t.head))*64,b=Math.sin(f)*o*s,x=Math.cos(f)*o*s,[S,C,w]=u.position,T=d.stance||d.seat&&n.startsWith(`Sit`)?t.legs+1:0,[E,D,O]=d.look;for(let t of e){let{mesh:e,pose:n,tint:r}=t,i=t.count++;if(t.follows)continue;let a=e.instanceMatrix.array,s=i*16;a[s]=x,a[s+1]=T,a[s+2]=-b,a[s+3]=E,a[s+4]=0,a[s+5]=o,a[s+6]=0,a[s+7]=D,a[s+8]=b,a[s+9]=d.weight,a[s+10]=x,a[s+11]=O,a[s+12]=S,a[s+13]=C,a[s+14]=w,a[s+15]=1,n.setXYZW(i,g,_,v,c+y),r.setXYZ(i,l.r,l.g,l.b)}}function om(e,t){e.clearUpdateRanges(),e.addUpdateRange(0,t),e.needsUpdate=!0}function sm(e){let{mesh:t,pose:n,tint:r,count:i}=e;e.count=0,t.visible=i>0,t.count=i,i===0||e.follows||(om(t.instanceMatrix,i*16),om(n,i*4),om(r,i*3))}var cm=Object.keys(as),lm=(e,t)=>(as[e]?.[0]??.3)<.24?1.02+t*.18:.92+t*.16,um=e=>/^(skin|hair)/i.test(L(e)[0].name);function dm(e,t,n){let r=e.parts(`Crowd_${t}`).filter(n),i=e.parts(`Far_${t}`).filter(n);return{near:r,far:i.length>0?i:r}}function fm(e,t){let n=e.clone();return n.geometry=t,n}function pm(e){let t=new M;t.setIndex(e.index);for(let[n,r]of Object.entries(e.attributes))t.setAttribute(n,r);return t}function mm(e){let{geometry:t,skeleton:n}=e;if(!/^BODY_(f6|m4|m11)$/.test(L(e)[0].name))return null;let r=n.bones.findIndex(e=>e.name===`head`),[i,a,o]=[`uv`,`skinIndex`,`skinWeight`].map(e=>t.getAttribute(e));return e=>Math.abs(i.getX(e)-.762)<.006&&Math.abs(i.getY(e)-.064)<.006&&a.getX(e)===r&&o.getX(e)>.6}function hm(e,t){let{index:n}=e.geometry;if(!n)return null;let r=[];for(let e=0;e<n.count;e+=3)t(n.getX(e))&&r.push(n.getX(e),n.getX(e+1),n.getX(e+2));if(r.length===0)return null;let i=pm(e.geometry);return i.setIndex(r),fm(e,i)}var gm=e=>{let t=mm(e);return t&&hm(e,t)},_m=e=>{let t=mm(e);return(t&&hm(e,e=>!t(e)))??e};function vm(e,t,n){let r=0;for(;r+1<e.length&&e[r+1][0]<=t;)r++;let[i,a,o,s]=e[r],[c,l,u,d]=e[Math.min(r+1,e.length-1)],f=c-i;if(f<=0||a===l&&o===u&&s===d)return n.set(a,o,s);let p=Math.min(t-i,f),m=(u-o)/f+tm*f/2;return n.set(a+(l-a)*p/f,o+m*p-tm*p*p/2,s+(d-s)*p/f)}function ym(e){let t=Math.floor(Math.abs(e)*1e3)|0;return()=>{t=t+0x6d2b79f5|0;let e=Math.imul(t^t>>>15,1|t);return(((e=e+Math.imul(e^e>>>7,61|e)^e)^e>>>14)>>>0)/4294967296}}var bm=(e,t)=>Math.hypot(t[0]-e[0],t[1]-e[1],t[2]-e[2]),xm=class{length;points;starts=[];constructor(e){this.points=e.filter((t,n)=>bm(t,e[(n+1)%e.length])>.001);let t=0;for(let e=0;e<this.points.length;e++)this.starts.push(t),t+=bm(this.points[e],this.points[(e+1)%this.points.length]);this.length=t}get walkable(){return this.points.length>=2}at(e){let t=(e%this.length+this.length)%this.length,n=this.starts.length-1;for(;n>0&&this.starts[n]>t;)n--;let r=this.points[n],i=this.points[(n+1)%this.points.length],a=(t-this.starts[n])/bm(r,i);return[r[0]+(i[0]-r[0])*a,r[1]+(i[1]-r[1])*a,r[2]+(i[2]-r[2])*a]}},Sm=2.6,Cm=3.6,wm=14,Tm=3.2,Em=.9,eh=1.3,th=.75,nh=1.5,rh=35,ih=1.6,ah=1.1,oh=class{world;light;root=new b;npcs=[];frame=0;clock=0;range=130;shadowRange=28;raining=null;wasRaining=!1;hair=null;constructor(e,t=()=>void 0){this.world=e,this.light=t,this.root.name=`npcs`}add(e,t,n=0){e.forEach((e,r)=>{let i=n+r,a=new xm(e.path),o=t(e.model,R(e.tint,.02,1)),s=e.with?this.npcs[e.with.index]:null,c=a.walkable?(s?.along??e.start??i*.618*a.length)%a.length:0,[l,u,d]=a.walkable?a.at(c):e.path[0]??[0,0,0];o.root.position.set(l,u,d),this.root.add(o.root);let f=[];o.eachMesh(e=>f.push(e)),this.hair&&o.groom(this.hair,this.light);let p={character:o,meshes:f,path:a,along:c,walkSpeed:e.speed,speed:0,home:e.yaw,yaw:e.yaw,greeting:0,cooldown:0,greeted:!1,glance:0,words:i%5,speaks:!1,turning:!1,y:u,groundTimer:i*.05,skipped:0,seen:!0,leader:s,left:e.with?.left??0,behind:e.with?.behind??0,party:[]};s?.party.push(p),this.npcs[i]=p,o.update(i*.37%1.1,e.speed)})}groom(e){this.hair=e,this.npcs.forEach(t=>t.character.groom(e,this.light))}setRange(e,t){this.range=e,this.shadowRange=t}*near(e,t){for(let n of this.npcs){if(!n?.seen)continue;let{x:r,y:i,z:a}=n.character.root.position,o=Math.hypot(r-e.x,i+nh-e.y,a-e.z);o<t&&(yield{character:n.character,range:o})}}get walkers(){return this.npcs}get count(){return this.npcs.reduce(e=>e+1,0)}nearestTo(e){let t=-1,n=Sm;return this.npcs.forEach((r,i)=>{let a=r.character.root.position.distanceTo(e);a<n&&(n=a,t=i)}),t}greet(e){let t=this.npcs[e];t&&sh(t)}update(e,t,n,r=null){this.frame++,this.clock+=e,this.npcs.forEach((i,a)=>{let{x:o,y:s,z:c}=i.character.root.position,l=i.character.root.position.distanceTo(n),u=l<this.range&&(r?.sees(o,s+ah,c,ih)??!0),d=l<this.shadowRange&&(r?.touches(o,s+ah,c,ih)??!0);if(i.character.root.visible=u||d,i.character.seenFrom(u?l:1/0),i.seen!==u){i.seen=u;for(let e of i.meshes)e.layers.set(+!u)}if(i.meshes[0]?.castShadow!==d)for(let e of i.meshes)e.castShadow=d;if(i.skipped+=e,(l>rh||!(u||d))&&(this.frame+a)%3!=0)return;let f=i.skipped;(this.raining||this.wasRaining)&&i.character.shelter(this.raining?.(o,c)??!1,this.light),i.skipped=0,this.updateOne(i,f,t)}),this.wasRaining=this.raining!==null}dispose(){this.npcs.forEach(e=>e.character.dispose()),this.root.removeFromParent()}updateOne(e,t,n){let r=e.character.root.position,[i,a]=[r.x,r.z],o=n?r.distanceTo(n):1/0;if(e.cooldown=Math.max(0,e.cooldown-t),e.glance=Math.max(0,e.glance-t),e.greeting===0&&o<Sm&&e.cooldown===0){let t=e.leader??e;![t,...t.party].some(t=>t!==e&&t.greeting>0)&&(o<eh||!e.path.walkable||Math.random()<.3)?sh(e):(e.cooldown=wm,e.glance=1.2+Math.random()*1.6)}e.greeting>0&&(e.greeting=Math.max(0,e.greeting-t),e.greeting===0&&o<1.2&&(e.greeting=.5),o>Cm&&(e.greeting=0));let s=e.leader??e,c=s.greeting>0||s.party.some(e=>e.greeting>0)||!e.path.walkable;e.speed+=((c?0:e.walkSpeed)-e.speed)*z(6,t),c&&e.speed<.02&&(e.speed=0),e.path.walkable&&this.advance(e,t);let l=e.path.walkable?e.yaw:e.home;if(e.greeting>0&&n){let t=ci(n.x-r.x,n.z-r.z),i=Math.abs(oi(e.yaw,t));i>th?e.turning=!0:i<.25&&(e.turning=!1),l=e.turning?t:e.yaw,!e.greeted&&e.speed<.15&&(e.greeted=!0,e.character.wave())}else if(e.path.walkable){let[t,,n]=e.path.at(e.along+Em);l=ci(t-r.x,n-r.z)}let u=e.yaw;e.yaw=si(e.yaw,l,6,e.speed>.5?4:2.4,t),e.character.root.rotation.y=e.yaw,this.chat(e,t),e.character.talk(e.greeting>0&&e.greeted||e.speaks?1:0),this.look(e,n);let d=t>0?Math.hypot(r.x-i,r.z-a)/t:0;e.character.update(t,e.path.walkable?Math.min(d,2.2):0,t>0?oi(u,e.yaw)/t:0)}chat(e,t){if(e.leader||e.party.length===0||(e.words-=t,e.words>0))return;let n=[e,...e.party],r=n.findIndex(e=>e.speaks);n.forEach(e=>e.speaks=!1),e.words=1+Math.random()*2.5,Math.random()<.25||(n[(r+1+Math.floor(Math.random()*(n.length-1)))%n.length].speaks=!0,e.words+=2+Math.random()*5)}look(e,t){let{position:n}=e.character.root,r=e.leader??e,i=null,a=1;if(t&&(e.greeting>0||e.glance>0||r.party.concat(r).some(e=>e.greeting>0)))i=t;else if(r.party.length>0){let t=[r,...r.party].find(e=>e.speaks),n=t===e?e===r?r.party[0]:r:t;n&&Math.sin(this.clock*(.9+e.walkSpeed*.3)+e.home+e.left*9)>(e.speaks?.25:-.1)&&(i=n.character.root.position,a=.85)}if(!i)return e.character.regard(0,0,0);let[o,s]=[i.x-n.x,i.z-n.z],c=oi(e.yaw,ci(o,s));if(Math.abs(c)>1.9)return e.character.regard(0,0,0);e.character.regard(c,Math.atan2(n.y-i.y,Math.max(.5,Math.hypot(o,s))*nh)*.6,a)}advance(e,t){let n=e.character.root.position;e.along=e.leader?e.leader.along-e.behind:(e.along+e.speed*t)%e.path.length;let[r,i,a]=e.path.at(e.along),[o,,s]=e.path.at(e.along+Em),c=Math.hypot(o-r,s-a)||1,l=r+(s-a)/c*e.left,u=a-(o-r)/c*e.left,d=z(5,t);n.x+=(l-n.x)*d,n.z+=(u-n.z)*d,e.groundTimer-=t,e.groundTimer<=0&&(e.groundTimer=.12,e.y=this.world.ground(n.x,i+.6,n.z,1.4)?.y??i),n.y+=(e.y-n.y)*z(12,t)}};function sh(e){e.greeting=Tm,e.cooldown=wm,e.greeted=!1}var ch=[`map`,`normalMap`,`roughnessMap`],lh=.606,uh=1.7,dh=2.9,fh=.25,ph=6,mh=.6,hh=(e,t,n,r)=>2*e*Math.tan(t*Math.PI/360)/n/lh*r,gh=class{load;ready;most;size;held=new Map;plain=new Map;wait=0;clock=0;loading=!1;disposed=!1;constructor(e,t,n,r){this.load=e,this.ready=t,this.most=n,this.size=r}get looks(){return[...this.held].filter(([,e])=>e.face).map(([e])=>e)}update(e,t,n,r){this.clock+=e;for(let t of this.plain.keys()){let{share:n}=Cr(t);n.value>0&&(n.value=Math.max(0,n.value-e/mh))}if(this.wait-=e,this.wait>0)return;this.wait=fh;let i=new Map,a=[];for(let e of r()){let r=hh(e.range,t.fov,n,this.size);r>dh||(a.push(e),i.set(e.look,Math.min(i.get(e.look)??1/0,r)))}let o=[...i].sort((e,t)=>e[1]-t[1]).slice(0,this.most);for(let[e]of o){let t=this.held.get(e);t&&(t.last=this.clock)}let s=o.find(([e,t])=>t<uh&&!this.held.has(e));for(let[e,t]of this.held){let n=this.clock-t.last;(n>ph||s&&n>0&&this.held.size>=this.most)&&this.drop(e)}s&&!this.loading&&this.held.size<this.most&&this.fetch(s[0]);for(let{look:e,material:t}of a){let n=this.held.get(e)?.face;n&&this.plain.get(t)?.look!==e&&this.put(t,e,n)}}dispose(){this.disposed=!0;for(let e of[...this.held.keys()])this.drop(e)}async fetch(e){this.loading=!0;let t={face:null,last:this.clock};this.held.set(e,t);try{let n=await this.load(e);n&&await this.ready(n),this.disposed||this.held.get(e)!==t?n&&_h(n):t.face=n}catch{}finally{this.loading=!1}}put(e,t,n){let r={};for(let t of ch){let n=e[t];if(!n)return;r[t]=n}this.plain.set(e,{look:t,face:r});let i=Cr(e);i.map.value=r.map,i.share.value=1;for(let t of ch)e[t]=n[t];r.roughnessMap===e.metalnessMap&&(e.metalnessMap=n.roughnessMap)}drop(e){let t=this.held.get(e);if(this.held.delete(e),t?.face){for(let[n,r]of this.plain)r.look===e&&(n.metalnessMap===t.face.roughnessMap&&(n.metalnessMap=r.face.roughnessMap),Object.assign(n,r.face),Cr(n).share.value=0,this.plain.delete(n));_h(t.face)}}},_h=e=>ch.forEach(t=>e[t].dispose()),vh=[`student_f`,`student_m`],yh=class{spawn;yaw;world;root=new b;characters;chosen;forward=new E;right=new E;constructor(e,t,n,r,i){this.spawn=t,this.yaw=n,this.world=r,this.characters={student_f:e.student_f.create(),student_m:e.student_m.create()},this.chosen=i;for(let e of vh)this.root.add(this.characters[e].root);this.face(n)}face(e){this.yaw=e,this.forward.set(Math.sin(e),0,Math.cos(e)),this.right.set(-Math.cos(e),0,Math.sin(e)),this.reset()}reset(){for(let e of vh){let{root:t}=this.characters[e];t.visible=!0,this.mark(e,t.position),t.rotation.y=this.yaw+Math.PI}}choose(e,t){this.chosen=e,t&&this.characters[e].wave()}take(){for(let e of vh)this.characters[e].root.visible=e===this.chosen;return this.characters[this.chosen]}update(e){let t=new E;for(let n of vh){let r=this.characters[n],{root:i}=r;this.mark(n,t);let a=i.position.clone();i.position.lerp(t,z(4,e));let o=(n===`student_f`?1:-1)*.12;i.rotation.y=si(i.rotation.y,this.yaw+Math.PI+o,6,4,e);let s=e>0?a.distanceTo(i.position)/e:0;r.update(e,s>.08?Math.min(s,1.4):0)}}dispose(){for(let e of vh)this.characters[e].dispose()}mark(e,t){let n=e===`student_f`?.5:-.5,r=e===this.chosen?-.35:.45;return t.copy(this.spawn).addScaledVector(this.right,n).addScaledVector(this.forward,r),t.y=this.world.ground(t.x,t.y+1.2,t.z,6)?.y??t.y,t}},bh=new E(0,1,0),xh=20;function Sh(e){let t=new E(...e.position),n=new E(...e.target);return{position:t,rotation:new P().setFromRotationMatrix(new u().lookAt(t,n,bh))}}var Ch=class e{from;to;lift;duration;elapsed=0;constructor(e,t,n,r){this.from=e,this.to=t,this.lift=n,this.duration=r}static plan(t,n,r){let i=t.position.distanceTo(n.position);for(let a of[i*.06,8,16,28,44])if(Th(t.position,n.position,a,r))return new e(t,n,a,R(1.8+(i+a)*.035,2.2,7));return null}update(e,t){this.elapsed+=e;let n=ai(this.elapsed/this.duration);return wh(this.from.position,this.to.position,this.lift,n,t.position),t.quaternion.slerpQuaternions(this.from.rotation,this.to.rotation,n),this.elapsed>=this.duration}};function wh(e,t,n,r,i){return i.lerpVectors(e,t,r),i.y+=Math.sin(Math.PI*r)*n,i}function Th(e,t,n,r){let i=e.clone(),a=new E,o=new E;for(let s=1;s<=xh;s++){wh(e,t,n,s/xh,a),o.subVectors(a,i);let c=o.length();if(c>1e-4&&r.distance(i,o.divideScalar(c),c)<c-.001)return!1;i.copy(a)}return!0}var Eh=1.48,eg=-.45,tg=1.15,ng=1.4,rg=8,ig=2.7,ag=.28,og=.22,sg=.75,cg=.4;function lg(e,t,n,r){let i=t*Math.PI;return[n*(.0011*Math.sin(1.31*e+1)+6e-4*Math.sin(2.87*e)+2e-4*Math.sin(7.9*e+2))+r*(.001*Math.sin(2*i)+3e-4*Math.sin(4*i+.8)),n*(.0015*Math.sin(.83*e)+7e-4*Math.sin(2.13*e+2)+2e-4*Math.sin(8.7*e))+r*.0011*Math.sin(i),n*(9e-4*Math.sin(.71*e+2)+4e-4*Math.sin(1.77*e))+r*.001*Math.sin(i+.6)]}var ug=class{camera;world;yaw=0;pitch=.04;zoom=3.8;distance=3.8;pivot=new E;back=new E;side=new E;probe=new E;pivotReady=!1;sinceLook=10;pace=0;held=!1;hold=0;sway=0;steps=0;seconds=0;constructor(e,t){this.camera=e,this.world=t}reset(e){this.yaw=e,this.pitch=.04,this.distance=this.zoom,this.pivotReady=!1}look(e,t){(e!==0||t!==0)&&(this.yaw-=e,this.pitch=R(this.pitch+t,eg,tg),this.sinceLook=0)}zoomBy(e){this.zoom=R(this.zoom*e,ng,rg)}trail(e,t,n){if(this.sinceLook+=e,this.pace=n,this.held=!0,this.sinceLook<1.6||n<.5)return;let r=oi(this.yaw,t),i=Math.max(0,Math.cos(r));this.yaw+=r*i*z(.5,e)}update(e,t,n){let r=this.probe.set(t.x,t.y+Eh,t.z);this.pivotReady?this.pivot.lerp(r,z(22,e)):this.pivot.copy(r),this.pivotReady=!0;let i=Math.cos(this.pitch);this.back.set(-Math.sin(this.yaw)*i,Math.sin(this.pitch),-Math.cos(this.yaw)*i);let a=Math.min(this.zoom,this.zoom+(Math.min(ig,this.zoom)-this.zoom)*n),o=this.freeDistance(a);o<this.distance?this.distance+=(o-this.distance)*z(40,e):this.distance+=(o-this.distance)*z(3.5,e),this.distance=Math.min(this.distance,Math.max(o,.05)+.12),this.camera.position.copy(this.pivot).addScaledVector(this.back,this.distance),this.camera.lookAt(this.pivot),this.breathe(e)}breathe(e){if(this.sway+=(Math.min(this.pace/1.5,1.4)-this.sway)*z(3,e),this.hold+=(+!!this.held-this.hold)*z(1.5,e),this.steps+=e*(this.pace>.2?1.25+this.pace*.4:0),this.seconds+=e,this.pace=0,this.held=!1,this.hold<.001)return;let{camera:t,sway:n,steps:r}=this,i=r*Math.PI;t.translateX(.007*n*Math.sin(i)),t.translateY(.01*n*Math.sin(2*i+.9));let[a,o,s]=lg(this.seconds,r,this.hold*(cg+.6*n),n);t.rotateX(a),t.rotateY(o),t.rotateZ(s)}freeDistance(e){let t=e+ag;this.side.set(Math.cos(this.yaw),0,-Math.sin(this.yaw));let n=this.world.distance(this.pivot,this.back,t);for(let[e,r]of[[1,0],[-1,0],[0,1],[0,-1]])this.probe.copy(this.pivot).addScaledVector(this.side,e*og),this.probe.y+=r*og*.8,n=Math.min(n,this.world.distance(this.probe,this.back,t));return Math.max(.05,n-ag)}},dg=`neu-walk:`;function fg(e,t,n){try{let r=localStorage.getItem(dg+e);if(r===null)return t;let i=JSON.parse(r);return n(i)?i:t}catch{return t}}function W(e,t){try{localStorage.setItem(dg+e,JSON.stringify(t))}catch{}}var pg=`${dg}place`,mg=e=>Array.isArray(e)&&e.every(e=>typeof e==`string`),hg=(...e)=>t=>e.includes(t),gg=class{stops;found;constructor(e){this.stops=e;let t=new Set(e.map(e=>e.id));this.found=new Set(fg(`discovered`,[],mg).filter(e=>t.has(e)))}add(e){return!this.found.has(e)&&(this.found.add(e),W(`discovered`,[...this.found]),!0)}stopAt(e,t,n,r=0){let i=null,a=1/0;for(let o of this.stops){let s=Math.hypot(o.position[0]-e,o.position[2]-n);s<=o.radius+r&&Math.abs(o.position[1]-t)<3&&s<a&&(i=o,a=s)}return i}next(e,t){let n=this.stops.filter(e=>!this.found.has(e.id)),r=null,i=1/0;for(let a of n.length>0?n:this.stops){let n=Math.hypot(a.position[0]-e,a.position[2]-t);n<i&&(r=a,i=n)}return r}},_g=e=>e,vg=[1500,6e3];async function yg(e,t){for(let n of t)try{return await e()}catch(e){if(e instanceof H&&e.outdated)throw e;await new Promise(e=>setTimeout(e,n))}return e()}async function bg(e,t,n=vg){let r=[...e],i=()=>{if(r.length===0)return null;let e=r.map(e=>e.rank()),[t]=r.splice(e.indexOf(Math.min(...e)),1),i=yg(t.load,n);return i.catch(()=>void 0),{step:t,loaded:i}},a=i();for(;a&&!t();){let e=i();try{let e=await a.loaded;if(t())return;await a.step.use(e)}catch(e){await a.step.failed(e)}a=e}}var xg=new URLSearchParams(location.search),Sg=(e,t)=>{let n=xg.get(e);return n!==null&&t.includes(n)?n:null},Cg={assetBase:`./`,quality:Sg(`quality`,[`low`,`medium`,`high`]),time:Sg(`time`,[`morning`,`golden`,`night`]),stats:xg.get(`stats`)===`1`,ground:Sg(`ground`,[`dry`,`wet`,`rain`])},wg=()=>Cg.time??fg(`time`,`morning`,hg(`morning`,`golden`,`night`)),Tg={low:{pixelRatio:1.25,shadowSize:1024,shadowRange:40,ao:!1,bloom:!1,layers:!1,lampLights:2,grassDensity:0,grassRadius:0,litterReach:0,crowdRange:45,crowdShadows:0,crowdFull:8,propDetail:.35},medium:{pixelRatio:1.5,shadowSize:2048,shadowRange:60,ao:!0,bloom:!0,layers:!1,lampLights:4,grassDensity:13,grassRadius:13,litterReach:9,crowdRange:80,crowdShadows:14,crowdFull:11,propDetail:.65},high:{pixelRatio:2,shadowSize:4096,shadowRange:60,ao:!0,bloom:!0,layers:!0,lampLights:6,grassDensity:22,grassRadius:18,litterReach:15,crowdRange:130,crowdShadows:28,crowdFull:17,propDetail:1}},Eg={...Tg.medium,ao:!0,layers:!0,grassDensity:17,grassRadius:15,litterReach:12,crowdRange:100,crowdShadows:20,crowdFull:13,propDetail:.8},e_={...Tg.high,pixelRatio:1.5,shadowSize:2048},t_=({level:e,bridge:t},n=!1)=>t?Eg:n&&e===`high`?e_:Tg[e],n_={phone:{canvas:24e5,scene:1e6},tablet:{canvas:4e6,scene:2e6},computer:{canvas:84e5,scene:84e5}};function r_(e,t,{ao:n,bloom:r,layers:i,shadowSize:a}){let o=61.5+(n||r?4:0)+(n?2:0)+(i?12:0),s=12+(r?20:0);return t*o+e*s+a*a*5}var i_=[{level:`low`,scale:.7},{level:`low`,scale:1},{level:`medium`,scale:.72},{level:`medium`,scale:.85},{level:`medium`,scale:1},{level:`medium`,scale:1,bridge:!0},{level:`high`,scale:.75},{level:`high`,scale:1}],a_=[{level:`low`,scale:.8},{level:`low`,scale:1},{level:`medium`,scale:.85},{level:`medium`,scale:1},{level:`medium`,scale:1,bridge:!0},{level:`high`,scale:1}],o_=1.6,s_=(e,t)=>e.level===t.level&&e.scale===t.scale&&!!e.bridge==!!t.bridge,c_=60,l_=45,u_=36,d_=25,f_=2,p_={small:23,large:30},m_={small:19,large:22},h_=48,g_=72,__=3,v_=[15,60,240],y_=(e,t)=>e>31.5&&e<35.5&&t<39,b_=6,x_=.87;function S_({gpu:e,touch:t,strong:n=!1},r=i_){let i=function(e){return/swiftshader|llvmpipe|softpipe|basic render|software/i.test(e)}(e)?`low`:t?n?`medium`:`low`:/nvidia|geforce|[rg]tx|quadro|radeon (rx|pro)|apple m\d|\barc\b/i.test(e)?`high`:`medium`,a=r.filter(e=>e.level===i&&!e.bridge);return(t&&i===`medium`?a[0]:a.at(-1))??r[0]}var C_=class{steps;samples=[];times=[];failures=i_.map(()=>0);settle=l_;calm=0;uneven=0;trial=null;smooth=!1;from=null;bearable=0;patience=0;patient=3e4;index;last;kind;constructor(e,t=`large`,n=i_){this.steps=n,this.kind=t===`large`?`large`:`small`,this.index=Math.max(0,n.findIndex(t=>s_(t,e))),this.last=function(e,t){return t===`large`?e.length-1:e.findIndex(e=>t===`small`?e.bridge:e.level===`medium`)}(n,t)}get tuning(){return this.steps[this.index]}get next(){return this.index<this.last?this.steps[this.index+1]:null}hold(){this.settle=l_,this.samples.length=0}sample(e,t=!1){if(this.settle>0)return this.settle--,!1;if(this.samples.push(e),this.samples.length<c_)return!1;this.samples.sort((e,t)=>e-t);let[n,r]=[this.samples[30],this.samples[Math.floor(c_*.9)]];if(this.samples.length=0,t)return n>g_&&this.index>0&&this.go(this.index-2);let{index:i}=this;return this.times[i]=n,n<m_[this.kind]&&(this.smooth=!0,this.bearable=0),this.tooSlow(n,r)?this.down(n):this.uneven===0&&this.up(n,r)}tooSlow(e,t){return this.trial===`smooth`?e>p_[this.kind]:this.trial===`even`?!y_(e,t)&&e>p_[this.kind]:(!y_(e,t)&&(this.patience-=e*c_)<=0&&(this.bearable=0),e<=this.bearable?!1:e>u_||(this.uneven=this.kind===`small`&&this.smooth&&e>d_?this.uneven+1:0,this.uneven>=f_))}down(e){let{index:t}=this;if(this.trial)return this.failures[t]++,this.go(t-1);let n=this.from??=t,r=this.times[n]??e;if(n!==t&&e>r*x_&&(t===0||this.steps[t].level!==this.steps[n].level)){for(let e=t+1;e<=n;e++)this.failures[e]=Math.max(0,this.failures[e]-1);return this.bearable=Math.max(e,r)*1.25,this.patience=this.patient*=2,this.go(n)}return this.failures[t]++,t>0&&(this.go(t-(e>g_?3:e>h_?2:1)),this.from=n,!0)}up(e,t){this.trial=null,this.from=null;let n=y_(e,t);this.calm=e<m_[this.kind]||n?this.calm+1:0;let r=this.index+1;if(r>this.last)return!1;let i=Math.max(n?b_:__,this.failures[r]?v_[Math.min(this.failures[r],v_.length)-1]:0);return this.calm<i||n&&(this.steps[r].bridge||this.steps[r].level===`high`)?!1:(this.go(r),this.trial=n?`even`:`smooth`,!0)}go(e){return this.index=Math.max(0,e),this.calm=this.uneven=0,this.trial=null,this.from=null,this.hold(),!0}},w_=()=>typeof window<`u`,G=()=>typeof window<`u`&&window.matchMedia(`(pointer: coarse)`).matches,T_=()=>G()&&Math.min(window.screen.width,window.screen.height)<600,E_=new WeakMap;function e1(e){let t=E_.get(e.source)??new Set;t.add(e),E_.set(e.source,t),e.onUpdate=()=>{if(e.onUpdate=null,t.delete(e),t.size>0)return;for(let t of e.mipmaps??[])t.data=null;let n=e.source.data;typeof ImageBitmap<`u`&&n instanceof ImageBitmap&&(e.source.data={width:n.width,height:n.height},n.close())}}var t1=new te,n1=e=>e._geometryCount;function r1(e){e.usage!==35048&&e.onUpload(function(){this.array=new this.array.constructor(0)})}function i1(e){let t=new Set;return e.traverse(e=>{let{material:n}=e;for(let e of n?Array.isArray(n)?n:[n]:[])for(let n of Object.values(e))n?.isTexture===!0&&t.add(n)}),t}function a1(e){i1(e).forEach(e=>{(e.isCompressedTexture||typeof ImageBitmap<`u`&&e.image instanceof ImageBitmap)&&e1(e)}),e.traverse(e=>{let{geometry:t,isMesh:n}=e;if(n&&t&&!e.isSkinnedMesh){if(e.isInstancedMesh&&e.computeBoundingSphere(),!e.isBatchedMesh)t.boundingSphere||t.computeBoundingSphere(),t.boundingBox||t.computeBoundingBox();else for(let t=0;t<n1(e);t++)e.getBoundingSphereAt(t,t1);for(let e of[t.index,...Object.values(t.attributes)])e&&!e.isInterleavedBufferAttribute&&r1(e)}})}function o1(e,t){let n=new Set;for(let r of i1(e)){let{width:e,height:i}=r.image??{};!r.isCompressedTexture||r.mipmaps.length<2||r.mipmaps[0].width<t||(r.mipmaps.shift(),!n.has(r.source)&&e&&i&&(r.source.data={width:e>>1,height:i>>1}),n.add(r.source))}}async function s1(e,t){let n=new Set;for(let r of i1(e))typeof ImageBitmap>`u`||!(r.image instanceof ImageBitmap)||r.image.width<t||n.add(r.source);await Promise.all([...n].map(async e=>{let t=e.data;try{e.data=await createImageBitmap(t,{premultiplyAlpha:`none`,colorSpaceConversion:`none`,resizeWidth:t.width>>1,resizeHeight:t.height>>1,resizeQuality:`medium`}),e.needsUpdate=!0,t.close()}catch{}}))}var c1=`neu-walk:open`,l1=`neu-walk:broken-off`,u1=class{store;broken;constructor(e=d1()){this.store=e;let t=0;try{t=Number(e?.getItem(l1))||0,e?.getItem(c1)&&e.setItem(l1,String(++t))}catch{}this.broken=t,this.inSight(!0)}inSight(e){try{e?this.store?.setItem(c1,`1`):this.store?.removeItem(c1)}catch{}}lost(){try{this.store?.setItem(l1,String(this.broken+1))}catch{}}};function d1(){try{return sessionStorage}catch{return null}}var f1=`neu-walk:renewed`;async function p1(){try{let e=Number(sessionStorage.getItem(f1));if(Date.now()-e<6e4||(sessionStorage.setItem(f1,String(Date.now())),!(await fetch(location.href,{cache:`reload`})).ok))return!1}catch{return!1}return location.reload(),!0}var m1={KeyW:[0,1],ArrowUp:[0,1],KeyS:[0,-1],ArrowDown:[0,-1],KeyA:[-1,0],ArrowLeft:[-1,0],KeyD:[1,0],ArrowRight:[1,0]},h1={KeyE:`interact`,KeyT:`wave`,KeyM:`map`,KeyH:`help`,KeyL:`time`,Escape:`close`},g1=.0042,_1=.0062,v1=2.6,y1=.18,b1=class{canvas;onAction;isBlocked;stick={x:0,y:0,run:!1};runToggle=!1;pointerLock=!1;held=new Set;pointers=new Map;lookX=0;lookY=0;zoom=1;pinch=0;padButtons=[];abort=new AbortController;constructor(e,t,n){this.canvas=e,this.onAction=t,this.isBlocked=n;let r={signal:this.abort.signal};window.addEventListener(`keydown`,e=>this.keyDown(e),r),window.addEventListener(`keyup`,e=>this.held.delete(e.code),r),window.addEventListener(`blur`,()=>this.release(),r),e.addEventListener(`pointerdown`,e=>this.pointerDown(e),r),e.addEventListener(`pointermove`,e=>this.pointerMove(e),r);for(let t of[`pointerup`,`pointercancel`,`lostpointercapture`])e.addEventListener(t,e=>this.pointerUp(e),r);document.addEventListener(`gesturestart`,e=>e.preventDefault(),{...r,passive:!1}),e.addEventListener(`contextmenu`,e=>e.preventDefault(),r),e.addEventListener(`wheel`,e=>{e.preventDefault(),this.zoom*=Math.exp(R(e.deltaY,-120,120)*.0014)},{...r,passive:!1})}release(){this.held.clear(),this.pointers.clear(),this.stick.x=this.stick.y=0,this.stick.run=!1,this.lookX=this.lookY=0}move(){if(this.isBlocked())return{x:0,y:0,run:!1};let{x:e,y:t}=this.stick;for(let n of this.held){let r=m1[n];r&&(e+=r[0],t+=r[1])}let n=this.pad();n&&(e+=x1(n.axes[0]),t-=x1(n.axes[1]));let r=Math.hypot(e,t);r>1&&(e/=r,t/=r);let i=this.held.has(`ShiftLeft`)||this.held.has(`ShiftRight`)||(n?.buttons[7]?.pressed??!1);return{x:e,y:t,run:i!==this.runToggle||this.stick.run}}takeLook(e){let t=this.pad();t&&!this.isBlocked()&&(this.lookX+=x1(t.axes[2])*v1*e,this.lookY+=x1(t.axes[3])*v1*e,this.padPress(t,0,`interact`),this.padPress(t,3,`wave`),this.padPress(t,8,`map`));let n={x:this.lookX,y:this.lookY,zoom:this.zoom};return this.lookX=this.lookY=0,this.zoom=1,n}dispose(){this.abort.abort(),document.pointerLockElement===this.canvas&&document.exitPointerLock()}keyDown(e){if(e.ctrlKey||e.metaKey||e.altKey||e.target instanceof HTMLInputElement||e.target instanceof HTMLSelectElement||this.isBlocked())return;(m1[e.code]||e.code.startsWith(`Shift`))&&(e.code.startsWith(`Arrow`)&&e.preventDefault(),this.held.add(e.code));let t=h1[e.code];t&&!e.repeat&&this.onAction(t)}pointerDown(e){if(!this.isBlocked()){if(this.canvas.focus({preventScroll:!0}),e.pointerType===`mouse`&&this.pointerLock&&document.pointerLockElement!==this.canvas)Promise.resolve(this.canvas.requestPointerLock()).catch(()=>{});else{try{this.canvas.setPointerCapture(e.pointerId)}catch{}this.pointers.set(e.pointerId,{x:e.clientX,y:e.clientY}),this.pinch=0}}}pointerMove(e){if(document.pointerLockElement===this.canvas){this.lookX+=e.movementX*g1*.6,this.lookY+=e.movementY*g1*.6;return}let t=this.pointers.get(e.pointerId);if(!t)return;let n=e.clientX-t.x,r=e.clientY-t.y;if(t.x=e.clientX,t.y=e.clientY,this.pointers.size>=2){let[e,t]=[...this.pointers.values()],n=Math.hypot(e.x-t.x,e.y-t.y);this.pinch>0&&n>0&&(this.zoom*=this.pinch/n),this.pinch=n;return}let i=e.pointerType===`touch`?_1:g1;this.lookX+=n*i,this.lookY+=r*i}pointerUp(e){this.pointers.delete(e.pointerId),this.pinch=0}pad(){return navigator.getGamepads?.().find(e=>e?.connected&&e.mapping===`standard`)??null}padPress(e,t,n){let r=e.buttons[t]?.pressed??!1;r&&!this.padButtons[t]&&this.onAction(n),this.padButtons[t]=r}},x1=(e=0)=>Math.abs(e)<y1?0:(e-Math.sign(e)*y1)/.8200000000000001;function K(e,t={},...n){let r=document.createElement(e);for(let[e,n]of Object.entries(t))typeof n==`function`?r.addEventListener(e.slice(2).toLowerCase(),n):n===!0?r.setAttribute(e,``):n!==!1&&n!==null&&r.setAttribute(e,String(n));for(let e of n)e!==null&&e!==!1&&r.append(e);return r}var S1={arrow:`<path d="M12 3.5 20 11.5M12 3.5 4 11.5M12 3.5V21" />`,map:`<path d="m3 6 6-2.5 6 2.5 6-2.5v14.5L15 20.5 9 18l-6 2.5zM9 3.5V18M15 6v14.5" />`,settings:`<path d="M4 7h9M17 7h3M4 17h3M11 17h9" /><circle cx="15" cy="7" r="2.2" /><circle cx="9" cy="17" r="2.2" />`,help:`<path d="M8.6 9a3.5 3.5 0 1 1 5.2 3c-1.2.7-1.8 1.3-1.8 2.6" /><path d="M12 18.4v.2" />`,morning:`<circle cx="12" cy="12" r="4" /><path d="M12 3v2M12 19v2M3 12h2M19 12h2M5.6 5.6 7 7M17 17l1.4 1.4M5.6 18.4 7 17M17 7l1.4-1.4" />`,golden:`<path d="M7 16a5 5 0 0 1 10 0M2.5 16h19M6 20h12M12 5v3M4.5 9.5 6.4 11M19.5 9.5 17.6 11" />`,night:`<path d="M19.5 14.4A8 8 0 0 1 9.6 4.5a8 8 0 1 0 9.9 9.9z" />`,close:`<path d="m6 6 12 12M18 6 6 18" />`,previous:`<path d="M14.5 5.5 8 12l6.5 6.5" />`,next:`<path d="M9.5 5.5 16 12l-6.5 6.5" />`,pause:`<path d="M9 5.5v13M15 5.5v13" />`,play:`<path d="M8 5.5v13l10-6.5z" />`,run:`<circle cx="14.6" cy="4.6" r="1.7" /><path d="m6 9.5 3.6-2 3.8 1.3-2 5 3.6 2.4-.8 4.8M11.4 13.8 9.6 17l-4.6.4M13.4 8.8l2 2.7 3.6-.3" />`,wave:`<path d="M8 12.5V6.2a1.4 1.4 0 0 1 2.8 0V11M10.8 10.6V4.6a1.4 1.4 0 0 1 2.8 0v6M13.6 10.8V6a1.4 1.4 0 0 1 2.8 0v8.2a6.3 6.3 0 0 1-11.6 3.4l-2-3.4a1.4 1.4 0 0 1 2.4-1.5L8 15M19 4.2a6 6 0 0 1 1.8 3.4" />`,full:`<path d="M4 9V4h5M15 4h5v5M20 15v5h-5M9 20H4v-5" />`,small:`<path d="M9 4v5H4M20 9h-5V4M15 20v-5h5M4 15h5v5" />`,external:`<path d="M13.5 4.5h6v6M19.5 4.5 11 13M17 14v5.5H4.5V7H10" />`,quiet:`<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 10a3 3 0 0 1 0 4" />`,loud:`<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM15.5 10a3 3 0 0 1 0 4M18 7a7 7 0 0 1 0 10" />`,muted:`<path d="M4 9.5v5h3.5L12 18.5v-13L7.5 9.5zM16 9.5l5 5M21 9.5l-5 5" />`,check:`<path d="m5 12.5 4.5 4.5L19 7.5" />`};function C1(e){let t=document.createElementNS(`http://www.w3.org/2000/svg`,`svg`);return t.setAttribute(`viewBox`,`0 0 24 24`),t.setAttribute(`class`,`icon`),t.setAttribute(`aria-hidden`,`true`),t.innerHTML=S1[e],t}function w1(e,t,n,r){return K(`button`,{type:`button`,class:`icon-button`,"aria-label":t,title:r?`${t} (${r})`:t,onClick:n},C1(e))}function T1(e,t,n,r){let i=new Map;return{element:K(`fieldset`,{class:`choice`},K(`legend`,{},t),K(`div`,{class:`choice-row`},...n.map(({value:t,label:n})=>{let a=K(`input`,{type:`radio`,name:e,value:t,onChange:()=>r(t)});return i.set(t,a),K(`label`,{},a,K(`span`,{},n))}))),set:e=>{let t=i.get(e);t&&(t.checked=!0)}}}var E1=46,e0=78,t0=64,n0=class{output;element;base;knob;pointer=null;originX=0;originY=0;constructor(e){this.output=e,this.knob=K(`div`,{class:`stick-knob`}),this.base=K(`div`,{class:`stick-base`},this.knob),this.element=K(`div`,{class:`stick-zone`,"aria-hidden":`true`},this.base),this.element.addEventListener(`contextmenu`,e=>e.preventDefault()),this.element.addEventListener(`pointerdown`,e=>this.start(e)),this.element.addEventListener(`pointermove`,e=>this.drag(e));for(let e of[`pointerup`,`pointercancel`,`lostpointercapture`])this.element.addEventListener(e,e=>{e.pointerId===this.pointer&&this.reset()})}reset(){this.pointer=null,this.output.x=this.output.y=0,this.setRun(!1),this.base.style.translate=``,this.knob.style.translate=``,this.element.classList.remove(`is-active`)}start(e){if(this.pointer!==null)return;e.preventDefault(),this.pointer=e.pointerId;try{this.element.setPointerCapture(e.pointerId)}catch{}this.base.style.translate=``;let t=this.base.getBoundingClientRect();this.originX=e.clientX,this.originY=e.clientY,this.base.style.translate=`${e.clientX-t.x-t.width/2}px ${e.clientY-t.y-t.height/2}px`,this.element.classList.add(`is-active`)}drag(e){if(e.pointerId!==this.pointer)return;let t=e.clientX-this.originX,n=e.clientY-this.originY,r=Math.hypot(t,n),i=r>E1?E1/r:1;this.knob.style.translate=`${t*i}px ${n*i}px`;let a=Math.min(1,r/E1),o=a<.15?0:(a-.15)/.85;this.output.x=r>0?t/r*o:0,this.output.y=r>0?-n/r*o:0,this.setRun(r>(this.output.run?t0:e0))}setRun(e){this.output.run=e,this.element.classList.toggle(`is-running`,e)}},r0={motorcycle:{file:`motorcycle.mp3`,start:.1,length:5},car:{file:`car.mp3`,start:.1,length:6},speaker:{file:`speaker.mp3`,start:.1,length:24},talk:{file:`talk.mp3`,start:.1,length:18},sizzle:{file:`sizzle.mp3`,start:.1,length:11},air:{file:`air.mp3`,start:.1,length:10},night:{file:`night.mp3`,start:.1,length:18},leaves:{file:`leaves.mp3`,start:.1,length:14},avenue:{file:`avenue.mp3`,start:.1,length:20},jeepney:{file:`jeepney.mp3`,start:.1,length:6},unit:{file:`unit.mp3`,start:.1,length:8},cloth:{file:`cloth.mp3`,start:.1,length:10},roof:{file:`roof.mp3`,start:.1,length:7},canvas:{file:`canvas.mp3`,start:.1,length:6},near:{file:`near.mp3`,start:.1,length:18},rain:{file:`rain.mp3`,start:.1,length:7},patter:{file:`patter.mp3`,start:.1,length:6}},i0={concrete:{file:`steps.mp3`,at:[[.2,.36],[.64,.36],[1.08,.36],[1.52,.36],[1.96,.36],[2.4,.36]]},paver:{file:`steps.mp3`,at:[[2.84,.36],[3.28,.36],[3.72,.36],[4.16,.36],[4.6,.36],[5.04,.36]]},tile:{file:`steps.mp3`,at:[[5.48,.36],[5.92,.36],[6.36,.36],[6.8,.36],[7.24,.36],[7.68,.36]]},grass:{file:`steps.mp3`,at:[[8.12,.42],[8.62,.42],[9.12,.42],[9.62,.42],[10.12,.42],[10.62,.42]]},serve:{file:`court.mp3`,at:[[.2,.42],[.7,.42],[1.2,.42],[1.7,.42]]},dig:{file:`court.mp3`,at:[[2.2,.42],[2.7,.42],[3.2,.42],[3.7,.42]]},set:{file:`court.mp3`,at:[[4.2,.42],[4.7,.42],[5.2,.42],[5.7,.42]]},bounce:{file:`court.mp3`,at:[[6.2,.42],[6.7,.42],[7.2,.42]]},squeak:{file:`court.mp3`,at:[[7.7,.436],[8.216,.5092],[8.8053,.4913],[9.3765,.4562],[9.9128,.4475],[10.4403,.463]]},whistle:{file:`court.mp3`,at:[[10.9832,1.2002],[12.2634,1.2772]]},horn:{file:`court.mp3`,at:[[13.6206,1.25],[14.9506,1.29],[16.3206,1.2],[17.6006,1.72]]},plate:{file:`plates.mp3`,at:[[.2,.16],[.44,.45],[.97,.55],[1.6,.4],[2.08,.4],[2.56,.4],[3.04,.4],[3.52,.4]]},applause:{file:`applause.mp3`,at:[[.2,5.5],[5.78,4.9]]},cheer:{file:`cheer.mp3`,at:[[.2,3]]},sparrow:{file:`sparrows.mp3`,at:[[.2,1.4114],[1.6914,1.6943],[3.4657,1.283],[4.8286,1.0226],[5.9313,1.2837],[7.295,1.7549],[9.1298,1.7128],[10.9226,1.7833]]},bulbul:{file:`bulbul.mp3`,at:[[.2,1.2956],[1.5756,1.5777],[3.2334,1.3583]]},dove:{file:`dove.mp3`,at:[[.2,1.3245],[1.6045,2.0312]]},wet:{file:`wet.mp3`,at:[[.2,.42],[.7,.42],[1.2,.42],[1.7,.42],[2.2,.42],[2.7,.42]]},stair:{file:`wet.mp3`,at:[[3.2,.42],[3.7,.42],[4.2,.42],[4.7,.42],[5.2,.42],[5.7,.42]]},laugh:{file:`life.mp3`,at:[[.2,1.668],[1.948,1.468],[3.496,1.868],[5.444,2.068]]},roar:{file:`life.mp3`,at:[[7.592,2.6]]},groan:{file:`life.mp3`,at:[[10.272,1.4]]},wings:{file:`life.mp3`,at:[[11.752,.75],[12.582,.75],[13.412,.75],[14.242,.75]]},dog:{file:`life.mp3`,at:[[15.072,3.64],[18.792,3.19],[22.062,4.09]]},rooster:{file:`life.mp3`,at:[[26.232,4.5]]},page:{file:`life.mp3`,at:[[30.812,.7985],[31.6905,.6086],[32.3791,.6786],[33.1377,.7895],[34.0072,.6513]]},door:{file:`life.mp3`,at:[[34.7385,2.2],[37.0185,2.2]]},lift:{file:`life.mp3`,at:[[39.2985,2]]},bell:{file:`life.mp3`,at:[[41.3785,4.6]]},flap:{file:`life.mp3`,at:[[46.0585,.5],[46.6385,.5],[47.2185,.5],[47.7985,.5],[48.3785,.5]]},drop:{file:`life.mp3`,at:[[48.9585,.16],[49.1985,.16],[49.4385,.16],[49.6785,.16]]},blender:{file:`life.mp3`,at:[[49.9185,4.2]]},chair:{file:`life.mp3`,at:[[54.1985,1.018],[55.2965,.8889]]},thunder:{file:`thunder.mp3`,at:[[.2,7]]}},a0=[`music-1.mp3`,`music-2.mp3`,`music-3.mp3`],o0=.05,s0=[`steps.mp3`,`avenue.mp3`,`leaves.mp3`,`sparrows.mp3`,`near.mp3`],c0=[`rain.mp3`,`patter.mp3`,`roof.mp3`,`canvas.mp3`,`thunder.mp3`],l0=class{base;context;loops=new Map;shots=new Map;abort=new AbortController;started=new Set;constructor(e,t){this.base=e,this.context=t}loop(e){return this.loops.get(e)??null}shot(e){return this.shots.get(e)??[]}async load(e=`all`){if(this.started.has(e))return;this.started.add(e),e===`all`&&await this.load(`first`);let t=e===`rain`?[...c0]:e===`first`?[...s0]:[...new Set([...Object.values(i0).map(e=>e.file),...Object.values(r0).map(e=>e.file)])].filter(e=>!c0.includes(e)&&!s0.includes(e)),n=async()=>{for(let e=t.shift();e&&!this.abort.signal.aborted;e=t.shift())await this.fetch(e)};await Promise.all([n(),n(),n()])}async fetch(e){let t=s0.includes(e);for(let n=0;n<2;n++)try{let n=await fetch(`${this.base}sound/${e}`,{signal:this.abort.signal,priority:t?`high`:`auto`});if(!n.ok||n.headers.get(`content-type`)?.includes(`text/html`))return;this.cut(e,await this.context.decodeAudioData(await n.arrayBuffer()));return}catch{if(this.abort.signal.aborted)return}}dispose(){this.abort.abort(),this.loops.clear(),this.shots.clear()}cut(e,t){for(let[n,r]of Object.entries(r0))r.file===e&&(u0(t,r.start,r.length),this.loops.set(n,{buffer:t,start:r.start,length:r.length}));let n=function(e){let t=e.getChannelData(0),n=Math.min(e.length,Math.round(.14*e.sampleRate)),r=0;for(let e=0;e<n;e++)r=Math.max(r,Math.abs(t[e]));if(r<.05)return 0;for(let i=0;i<n;i++)if(Math.abs(t[i])>r*.5)return i/e.sampleRate-o0;return 0}(t);for(let[r,i]of Object.entries(i0))i.file===e&&this.shots.set(r,i.at.map(([e,r])=>({buffer:t,start:Math.max(0,e+n),length:r})))}};function u0(e,t,n){let r=Math.round(t*e.sampleRate),i=Math.round((t+n)*e.sampleRate),a=Math.min(r,Math.round(.02*e.sampleRate));if(!(i>e.length))for(let t=0;t<e.numberOfChannels;t++){let n=e.getChannelData(t);for(let e=1;e<=a;e++){let t=1-(e-1)/a;n[i-e]=n[i-e]*(1-t)+n[r-e]*t}}}var d0=.2,f0=7,p0=13,m0=[240,420],h0=[[-97,7.4,131],[-101.2,7.4,131],[-99.3,7.2,146.5],[-123.9,7.1,171.5],[-119.7,6.9,178.6]],g0=(e,t,n,r)=>Math.hypot(e.x-t,e.y-n,e.z-r),_0=(e,t)=>e*7919%97/97<(t>.5?.25:.6);function v0(e,t,n,r=p0,i=-1){let a=-1,o=r;for(let r=0;r<e.length;r++){if(r===i||!_0(r,n))continue;let[s,c,l]=e[r],u=g0(t,s,c,l);u<o&&([a,o]=[r,u])}return a}var y0=class{random;play;units=[];doors=[];running=[-1,-1];flags;tables;talkers;mixer;bells;last=new WeakMap;budget=0;sinceWing=1;plan=0;nextFlap=1;nextDrop=1;nextLaugh=6;nextPage=2;nextMixer=9;nextBell=75;nextAnimal=20;nextDoor=14;constructor(e,t,n,r){this.random=n,this.play=r;let i=([e,t,n],r=0)=>({x:e,y:t+r,z:n});this.flags=[`flag_ph`,`flag_neu`].flatMap(t=>(e.instances[t]??[]).map(e=>i(e,6.5))),this.tables=(e.events.find(e=>e.id===`library`)?.people??[]).filter(e=>e.clips.some(e=>e.startsWith(`Sit`))).map(e=>i(e.position,.8)),this.talkers=t.filter(e=>e.kind===`talk`&&!e.hush);let a=t.filter(e=>e.kind===`cook`);this.mixer=a.length>2?i(a[Math.floor(a.length/2)].at):null,this.bells=e.map.buildings.filter(e=>/Building B$|^Main Building/.test(e.name)).map(({polygon:e})=>({x:e.reduce((e,t)=>e+t[0],0)/e.length,y:7,z:e.reduce((e,t)=>e+t[1],0)/e.length}))}update(e,t){if(this.passers(e,t),this.sinceWing+=e,t.takeOff&&this.sinceWing>.07&&(this.sinceWing=0,this.play(`wings`,t.takeOff,.5,2.5,this.vary(.15))),this.plan-=e,this.plan>0)return;let n=.1-this.plan;this.plan=.1,t.room!==`hall`&&(this.air(n,t),this.people(n,t),this.neighbours(n,t))}passers(e,{walkers:t,ear:n,wet:r}){this.budget=Math.min(2,this.budget+e*f0);for(let e=0;e<t.length;e++){let i=t[e];if(!i)continue;let{position:a}=i.character.root,o=a.x-n.x,s=a.z-n.z;if(o*o+s*s>169||Math.abs(a.y-n.y+1.6)>3)continue;let c=Math.floor(i.character.stride*2)%2,l=this.last.get(i);this.last.set(i,c),l===void 0||l===c||i.speed<.35||this.budget<1||(--this.budget,this.play(r>.5?`wet`:`concrete`,a,d0*(.7+this.random()*.5),1.8,this.vary(.12)))}}air(e,{ear:t,gust:n,night:r}){let{running:i,units:a}=this;if(i[0]=v0(a,t,r),i[1]=i[0]<0?-1:v0(a,t,r,p0,i[0]),this.nextDrop-=e,this.nextDrop<=0&&(this.nextDrop=.6+this.random()*2.4,i[0]>=0)){let[e,,n]=a[i[0]];this.play(`drop`,{x:e,y:t.y-1.5,z:n},.2,1.4,this.vary(.15))}if(this.nextFlap-=e*(.25+n),!(this.nextFlap>0)){this.nextFlap=.15+this.random()*.8;for(let e of this.flags)n>.25&&this.random()<.7&&this.play(`flap`,e,.5*Math.min(1,n),5,this.vary(.2))}}people(e,{ear:t,room:n,night:r}){if(this.nextLaugh-=e,this.nextLaugh<=0){let e=this.near(this.talkers,t,22);this.nextLaugh=e?9+this.random()*22:2,e&&this.play(`laugh`,{x:e.at[0],y:e.at[1],z:e.at[2]},.3,2.6,this.vary(.1))}if(this.nextPage-=e,this.nextPage<=0&&(this.nextPage=1.8+this.random()*5,n===`library`&&this.tables.length>0&&this.play(this.random()<.88?`page`:`chair`,this.tables[Math.floor(this.random()*this.tables.length)],.2,3,this.vary(.12))),this.nextMixer-=e,this.nextMixer<=0){this.nextMixer=25+this.random()*30;let{mixer:e}=this;e&&g0(t,e.x,e.y,e.z)<45?this.play(`blender`,e,.3,3,this.vary(.05)):this.nextMixer=4}if(this.nextDoor-=e,!(this.nextDoor>0)){this.nextDoor=(n===`outside`?30:16)*(.6+this.random())*(1+r);for(let e=0;e<12&&this.doors.length>0;e++){let[e,n,r]=this.doors[Math.floor(this.random()*this.doors.length)],i=g0(t,e,n,r);if(!(i<6||i>32||Math.abs(n-t.y)>5)){this.play(`door`,{x:e,y:n+1,z:r},.3,4,this.vary(.08));break}}}}neighbours(e,{ear:t,night:n,rain:r}){if(this.nextBell-=e,this.nextBell<=0&&(this.nextBell=m0[0]+this.random()*(m0[1]-m0[0]),n<.3))for(let e of this.bells)this.play(`bell`,e,.34,22,1);if(this.nextAnimal-=e,this.nextAnimal>0||(this.nextAnimal=(28+this.random()*60)/(1+n),r>.5))return;let i=this.random()*Math.PI*2,a=60+this.random()*50,o=n<.5&&this.random()<.4;this.play(o?`rooster`:`dog`,{x:t.x+Math.sin(i)*a,y:3,z:t.z+Math.cos(i)*a},.5,14,this.vary(.08))}near(e,t,n){let r=null,i=n;for(let n of e){let e=g0(t,...n.at)*(.6+this.random()*.8);e<i&&([r,i]=[n,e])}return r}vary(e){return 1+(this.random()*2-1)*e}},b0=3.5,x0=6,S0=[25,50],C0=2,w0=20,T0=class{base;context;random;output;decks;closed=!1;active=0;piece=-1;played=0;leaving=!1;next=0;level=0;duck=1;resting=!0;constructor(e,t,n,r=t.destination){this.base=e,this.context=t,this.random=n,this.output=t.createGain(),this.output.gain.value=0,this.output.connect(r),this.decks=[0,1].map(()=>{let e=new Audio;e.preload=`none`;let n=t.createGain();return n.gain.value=0,t.createMediaElementSource(e).connect(n).connect(this.output),{element:e,gain:n}}),this.touch()}touch(){this.decks.forEach(({element:e},t)=>{e.src?t===this.active&&e.paused&&!e.ended&&this.next===null&&!this.resting&&this.start(e):e.load()})}setVolume(e){this.level=(e=>2.2*Math.min(1,Math.max(0,e))**2)(e),this.turn(.15)}rest(e){if(e!==this.resting){this.resting=e;for(let[t,{element:n}]of this.decks.entries())e?n.pause():t===this.active&&this.next===null&&this.start(n)}}update(e){if(this.resting)return;Math.abs(e-this.duck)>.01&&(this.duck=e,this.turn(.9));let t=this.context.currentTime;if(this.next!==null){t>=this.next&&this.begin(t);return}let{element:n}=this.decks[this.active];if(n.error)return this.fail(n);let r=n.duration-n.currentTime;if(!n.ended&&!(r<=x0)||this.leaving)return;this.leaving=!0,this.played++,E0(this.decks[this.active].gain,0,t,x0);let i=this.played%C0===0||n.duration<18;this.next=i?t+x0+S0[0]+this.random()*(S0[1]-S0[0]):t}dispose(){this.closed=!0;for(let{element:e}of this.decks)e.pause(),e.removeAttribute(`src`);this.output.disconnect()}begin(e){let t=this.piece<0;this.piece=t?Math.floor(this.random()*a0.length):(this.piece+1)%a0.length,this.active=1-this.active,this.next=null,this.leaving=!1;let{element:n,gain:r}=this.decks[this.active];n.src=`${this.base}sound/${a0[this.piece]}`,E0(r,1,e,t?b0:x0,0),this.start(n)}start(e){e.play().catch(t=>{t instanceof DOMException&&t.name===`NotAllowedError`||this.fail(e)})}fail(e){this.closed||this.resting||this.next!==null||e!==this.decks[this.active].element||(this.next=this.context.currentTime+w0)}turn(e){this.output.gain.setTargetAtTime(this.level*this.duck,this.context.currentTime,e)}};function E0({gain:e},t,n,r,i=e.value){e.cancelScheduledValues(n),e.setValueAtTime(i,n),e.linearRampToValueAtTime(t,n+r)}var ev=e=>.25+.75*Math.min(1,Math.max(0,(e-12)/33));function tv(e){let t=e|0;return()=>{t=t+0x6d2b79f5|0;let e=Math.imul(t^t>>>15,1|t);return(((e=e+Math.imul(e^e>>>7,61|e)^e)^e>>>14)>>>0)/4294967296}}var nv=(e,t,n)=>{let r=!1;for(let i=0,a=n.length-1;i<n.length;a=i++){let[o,s]=n[i],[c,l]=n[a];s>t!=l>t&&e<(c-o)*(t-s)/(l-s)+o&&(r=!r)}return r},rv=(e,t=[])=>{let n=e.map(e=>e[0]),r=e.map(e=>e[1]);return{ring:e,holes:t,box:[Math.min(...n),Math.min(...r),Math.max(...n),Math.max(...r)]}},iv=({ring:e,holes:t,box:n},r,i)=>r>=n[0]&&i>=n[1]&&r<=n[2]&&i<=n[3]&&nv(r,i,e)&&!t.some(e=>nv(r,i,e)),av=/covered walk|covered link|gate|stage/i,ov={lawn:`grass`,road:`concrete`,lot:`concrete`,walk:`paver`},sv=-40,cv=class{interiors;areas;buildings;constructor(e,t=[]){this.interiors=t,this.areas=e.areas.map(e=>({shape:rv(e.polygon,e.holes),footing:ov[e.kind]})).reverse(),this.buildings=e.buildings.map(({name:e,polygon:t})=>({shape:rv(t),room:av.test(e)?`open`:/covered court/i.test(e)?`court`:`indoors`}))}room(e,t,n,r=this.interior(e,t,n)){return r?/gym|recreation/i.test(r)?`gym`:/library/i.test(r)?`library`:/^university hall/i.test(r)?`hall`:`indoors`:t<sv?`hall`:this.buildings.find(t=>iv(t.shape,e,n))?.room??`outside`}interior(e,t,n){return this.interiors.find(({min:r,max:i})=>e>r[0]&&e<i[0]&&t>r[1]&&t<i[1]&&n>r[2]&&n<i[2])?.name??null}footing(e,t,n){return n===`court`?`concrete`:n===`outside`?this.areas.find(n=>iv(n.shape,e,t))?.footing??`concrete`:`tile`}},lv=e=>{let t=e.reduce((e,t)=>[e[0]+t[0],e[1]+t[1],e[2]+t[2]],[0,0,0]);return[t[0]/e.length,t[1]/e.length,t[2]/e.length]};function uv(e,t){let n=[];for(let r of e){let e=n.filter(e=>e.some(e=>Math.hypot(r[0]-e[0],(r[1]-e[1])*2,r[2]-e[2])<t)),i=[r,...e.flat()];for(let t of e)n.splice(n.indexOf(t),1);n.push(i)}return n}var dv=1.5,fv=([e,t,n],r)=>[e,t+r,n],pv=1,mv={VolleyServe:`serve`,VolleyDig:`dig`,VolleySet:`set`};function hv(e){let{id:t,period:n,people:r,ball:i}=e,a=[],o=e=>{let t=i.find(([t])=>Math.abs(t-e)<.02);return t?[t[1],t[2],t[3]]:null};for(let{acts:e,position:t}of r)for(let[r,s]of e){let e=mv[s],c=e&&o((r+pv)%n);c&&a.push({time:(r+pv)%n,name:e,at:c,size:1}),s===`Wave`&&i.length>0&&a.push({time:r,name:`whistle`,at:fv(t,1.6),size:1})}let s=Math.min(...i.map(e=>e[2]));i.forEach(([e,t,n,r],o)=>{let c=o>0&&e-i[o-1][0]<.35;n<s+.03&&!c&&!a.some(t=>Math.abs(t.time-e)<.02)&&a.push({time:e,name:`bounce`,at:[t,n,r],size:1})});for(let[e,t]of[[`Clap`,`clap`],[`Cheer`,`cheer`]]){let n=r.flatMap(t=>t.acts.filter(([,t])=>t.endsWith(e)).map(([e])=>({time:e,at:t.position}))).sort((e,t)=>e.time-t.time);for(;n.length>0;){let e=n[0].time,r=n.splice(0,n.filter(t=>t.time<e+3).length);a.push({time:e,name:t,at:fv(lv(r.map(e=>e.at)),dv),size:r.length})}}let c=a.filter(e=>e.name===`bounce`).sort((e,t)=>e.time-t.time)[0],l=a.find(e=>e.name===`cheer`);return c&&l&&a.push({time:Math.min(n,c.time+.25),name:`groan`,at:l.at,size:Math.ceil(l.size/2)}),{id:t,period:n,cues:a.sort((e,t)=>e.time-t.time)}}function gv({cues:e,period:t},n,r){return r>=n?e.filter(({time:e})=>e>n&&e<=r):n-r>t/2?e.filter(({time:e})=>e>n||e<=r):[]}var _v=/^(mango|narra|mahogany|talisay|mantaly|rain_tree|small_tree|airy_tree|mast_tree)/;function vv(e){let t=new Set,n=[],r=tv(5);for(let[i,a]of Object.entries(e))if(_v.test(i))for(let[e,i,o,,s]of a){let a=`${e.toFixed(1)},${o.toFixed(1)}`;t.has(a)||(t.add(a),n.push([e,i+(3.5+r()*3)*s,o]))}return n}var yv=[[-300,190],[-140,189],[20,188],[170,188]];function bv(e,t,n){let r=e[0],i=1/0;for(let a=0;a+1<e.length;a++){let[o,s]=e[a],c=e[a+1][0]-o,l=e[a+1][1]-s,u=Math.min(1,Math.max(0,((t-o)*c+(n-s)*l)/(c*c+l*l))),d=[o+c*u,s+l*u],f=Math.hypot(d[0]-t,d[1]-n);f<i&&([r,i]=[d,f])}return r}function xv(e=8e3){let t=new Uint8Array(44+e),n=new DataView(t.buffer),r=(e,t)=>[...t].forEach((t,r)=>n.setUint8(e+r,t.charCodeAt(0)));r(0,`RIFF`),n.setUint32(4,36+e,!0),r(8,`WAVEfmt `),n.setUint32(16,16,!0),n.setUint16(20,1,!0),n.setUint16(22,1,!0),n.setUint32(24,e,!0),n.setUint32(28,e,!0),n.setUint16(32,1,!0),n.setUint16(34,8,!0),r(36,`data`),n.setUint32(40,e,!0),t.fill(128,44);let i=``;for(let e of t)i+=String.fromCharCode(e);return`data:audio/wav;base64,${btoa(i)}`}var Sv=class{element=null;play(e){if(typeof navigator>`u`)return;let t=navigator.audioSession;if(t)try{let n=e?`playback`:`auto`;t.type!==n&&(t.type=n)}catch{}else e?(/iP(hone|ad|od)/.test(navigator.userAgent)||/Macintosh/.test(navigator.userAgent)&&navigator.maxTouchPoints>1)&&(this.element||(this.element=new Audio(xv()),this.element.loop=!0,this.element.setAttribute(`x-webkit-airplay`,`deny`)),this.element.paused&&this.element.play().catch(()=>void 0)):this.element?.pause()}},Cv={outside:0,open:.35,court:.42,indoors:.1,gym:.34,hall:0,library:.1},wv={outside:{outside:1,cutoff:2e4,echo:0,bright:0,wet:0,air:0},open:{outside:.95,cutoff:14e3,echo:.5,bright:4500,wet:.1,air:0},court:{outside:.8,cutoff:9e3,echo:1.3,bright:3800,wet:.3,air:0},indoors:{outside:.3,cutoff:1800,echo:.8,bright:4200,wet:.24,air:.35},gym:{outside:.1,cutoff:900,echo:2.3,bright:3200,wet:.5,air:.5},hall:{outside:.012,cutoff:400,echo:1.5,bright:2600,wet:.34,air:.8},library:{outside:.1,cutoff:1100,echo:.7,bright:2400,wet:.16,air:.22}},q={avenue:.64,hum:.075,leaves:.34,night:.4,air:.3,step:.42,bird:.5,horn:.34,ball:.9,squeak:.28,whistle:.3,plate:.3,applause:.5,talk:.3,eat:.42,cook:.34,speaker:.62,crowd:.26,car:.3,motorcycle:.42,jeepney:.54,near:.3,unit:.2,cloth:.3,canvas:.4,rain:.2,patter:.2},Tv={talk:`talk`,eat:`talk`,crowd:`talk`,cook:`sizzle`,speaker:`speaker`},Ev={talk:2.2,eat:4,crowd:6,cook:2.2,speaker:9},ey=e=>5.8*e**2,ty=1.6,ny=343,ry=.012,iy=6,ay=20,oy=.8,sy=2,cy=.05,ly=3,uy=.25,J=(e,t,n)=>Math.min(n,Math.max(t,e)),dy=(e,t,n,r)=>Math.hypot(e.x-t,e.y-n,e.z-r),fy=e=>J(2e4*Math.exp(-e/70),700,2e4),py=class{base;context=null;bank=null;volume=.6;music=null;musicVolume=0;musicPlan=0;musicRoom=1;broken=!1;hushed=!1;session=new Sv;silent=0;frozen=0;lastTime=-1;revived=!1;limiter;shots=0;life;scene={ear:{x:0,y:0,z:0},room:`outside`,night:0,gust:0,rain:0,wet:0,walkers:[],takeOff:null};raining=0;wantedEngines=[];driven=cy;touched=!1;abort=new AbortController;ground;companies;programmes;crowns;random=tv(11);master;outdoors;wall;near;send;echo=null;beds=new Map;echoes=new Map;people=new Map;engines=new Map;engineKeys=new WeakMap;engineCount=0;room=null;clocks=new Map;ear={x:0,y:0,z:0};phase=0;stride=-1;lastStep=-1;plan=0;gust=.5;gustAim=.5;gustLeft=0;wind;flock=null;nextBird=1;nextHorn=14;nextPlate=1;nextSqueak=2;constructor(e,t){this.base=e;let n=(e,t,n,r,i)=>this.play(e,t,n,r,i);this.ground=new cv(t.map,t.interiors),this.companies=function(e){let t=[];for(let{id:n,people:r}of e){let e=e=>r.filter(t=>e.test(t.clips.join(` `))).map(e=>e.position),i=(e,r,i,a=1)=>{for(let o of uv(r,i))o.length>=a&&t.push({kind:e,at:fv(lv(o),e===`cook`?1:dv),size:o.length,...n===`library`&&{hush:!0}})},a=e(/\bEat\b/),o=e(/\bSit(Talk|Clap)?\b/);i(`eat`,a,4),i(`cook`,e(/\bServe\b/),5),i(`speaker`,e(/\bSpeak\b/),3),a.length===0&&i(o.length>12?`crowd`:`talk`,o,5,2),i(`talk`,r.filter(e=>e.clips[0]!==`Sit`&&e.clips.includes(`Talk`)).map(e=>e.position),2.2,2)}return t}(t.events),this.programmes=t.events.map(hv),this.crowns=vv(t.instances),this.life=new y0(t,this.companies,this.random,n);let{signal:r}=this.abort;for(let e of[`pointerup`,`click`,`touchend`,`keydown`])window.addEventListener(e,()=>this.wake(),{signal:r,capture:!0,passive:!0});document.addEventListener(`visibilitychange`,()=>this.follow(),{signal:r});for(let e of[`pageshow`,`focus`])window.addEventListener(e,()=>this.follow(),{signal:r})}get waiting(){return!this.broken&&this.silent>oy}setFittings(e){this.life.units=e.ac,this.life.doors=e.door}pass(e){if(this.running){if(/lift/i.test(e))return this.play(`lift`,null,.3,1,1);if(!/go (up|back)/i.test(e))return this.play(`door`,null,.4,1,this.vary(.05));for(let e=0;e<4;e++)this.play(`stair`,null,q.step*(.8-e*.14),1,this.vary(.06),e%2?.12:-.12,e*.29)}}hello(){let e=this.context;if(e&&e.state===`running`)for(let[t,n]of[587.3,880].entries()){let r=e.createOscillator(),i=e.createGain(),a=e.currentTime+.05+t*.11;r.frequency.value=n,i.gain.value=0,i.gain.setValueAtTime(0,a),i.gain.linearRampToValueAtTime(.14,a+.012),i.gain.setTargetAtTime(0,a+.03,.07),r.connect(i).connect(this.limiter),r.onended=()=>i.disconnect(),r.start(a),r.stop(a+.6)}}greet(){let e=this.context;e&&(e.state===`running`?this.hello():e.resume().then(()=>this.hello()).catch(()=>void 0))}setVolume(e){this.volume=J(e,0,1),this.touched&&!this.context&&this.wake(),this.context&&(this.master.gain.setTargetAtTime(ey(this.volume),this.context.currentTime,.05),this.follow())}setMusic(e){this.musicVolume=J(e,0,1),this.touched&&this.wake(),this.music?.setVolume(this.musicVolume),this.follow()}event(e,t){this.running&&(e===`clap`||e===`applause`?this.applaud([t.x,t.y,t.z],20,!1):e===`cheer`?this.applaud([t.x,t.y,t.z],10,!0):e===`groan`?this.play(`groan`,t,q.applause,7,this.vary(.05)):e===`horn`?this.play(`horn`,t,q.horn,12,this.vary(.08)):e===`plate`?this.play(`plate`,t,q.plate,1.5,this.vary(.1)):e===`whistle`?this.play(`whistle`,t,q.whistle,6,1):(e===`serve`||e===`dig`||e===`set`||e===`bounce`)&&this.play(e,t,q.ball*(e===`set`?.4:1),5.5,this.vary(.06)))}setRain(e){this.raining=e,e>0&&this.running&&this.bank?.load(`rain`)}thunder(e){let t=this.context,[n]=this.bank?.shot(`thunder`)??[];if(!t||!n||!this.running)return;let r=t.createBufferSource();r.buffer=n.buffer,r.playbackRate.value=this.vary(.12);let i=t.createBiquadFilter();i.type=`lowpass`,i.frequency.value=J(1500-e*.5,260,1400);let a=t.createGain();a.gain.value=J(.8-e/2400,.2,.7),r.connect(i).connect(a).connect(this.outdoors),r.onended=()=>a.disconnect(),r.start(t.currentTime+e/ny,n.start,n.length)}update(e,t){if(this.listenIn(e),this.accompany(e,t),this.running&&this.bank){this.bank.load();try{this.hear(e,t)}catch(e){this.broken=!0,console.warn(`The sound has stopped.`,e),this.context?.suspend().catch(()=>void 0)}}}dispose(){this.abort.abort(),this.bank?.dispose(),this.tearDown(),this.session.play(!1),this.broken=!0}tearDown(){this.music?.dispose(),this.music=null;for(let e of[...this.people.values(),...this.engines.values()])e.source.stop();this.people.clear(),this.engines.clear(),this.beds.clear(),this.echo=null,this.room=null,this.shots=0,this.context&&(this.context.onstatechange=null),this.context?.close().catch(()=>void 0),this.context=null}listenIn(e){let{context:t}=this;!this.wanted||this.broken?this.silent=this.frozen=0:t?.state===`running`?t.currentTime===this.lastTime?(this.frozen+=e,this.frozen<sy||(this.revived?this.silent+=e:(this.revived=!0,this.frozen=0,t.suspend().then(()=>t.resume()).catch(()=>void 0)))):(this.lastTime=t.currentTime,this.silent=this.frozen=0,this.revived=!1):this.silent+=e}hush(e){e!==this.hushed&&(this.hushed=e,this.follow())}get wanted(){return!document.hidden&&!this.hushed&&(this.volume>0||this.musicVolume>0)}get running(){return!this.broken&&this.volume>0&&this.context?.state===`running`}prepare(e){if(this.bank||this.broken||!e&&this.volume===0)return;let t=function(){try{return new OfflineAudioContext(1,1,gy()?32e3:48e3)}catch{return null}}()??e;t&&(this.bank=new l0(this.base,t),e||this.bank.load(`first`))}wake(){if(this.touched=!0,!(this.broken||this.hushed||this.volume===0&&this.musicVolume===0)){if(this.session.play(!0),this.context&&this.revived&&this.silent>oy&&this.context.state===`running`&&this.tearDown(),!this.context)try{let e=new AudioContext({latencyHint:`interactive`});this.build(e),this.context=e,e.onstatechange=()=>this.follow(),this.prepare(e)}catch{this.broken=!0;return}if(!this.music&&this.musicVolume>0)try{this.music=new T0(this.base,this.context,Math.random,this.limiter),this.music.setVolume(this.musicVolume)}catch{this.musicVolume=0}this.music?.touch(),this.follow()}}accompany(e,{position:{x:t,y:n,z:r},inside:i}){if(this.music&&!this.broken&&this.context?.state===`running`){if(this.musicPlan-=e,this.musicPlan<=0){this.musicPlan=uy;let e=this.volume>0?this.companies.filter(e=>e.kind===`speaker`):[],a=Math.min(1/0,...e.map(({at:e})=>dy({x:t,y:n+ty,z:r},...e)));this.musicRoom=this.ground.room(t,n,r,i)===`hall`?ev(0):ev(a)}this.music.update(this.musicRoom)}}follow(){let{context:e}=this;if(!e||this.broken||e.state===`closed`)return;let{wanted:t}=this;this.session.play(t),this.music?.rest(!t||this.musicVolume===0),t&&e.state!==`running`&&e.resume().catch(()=>void 0),!t&&e.state===`running`&&e.suspend().catch(()=>void 0)}build(e){this.master=e.createGain(),this.master.gain.value=ey(this.volume);let t=e.createBiquadFilter();t.type=`highpass`,t.frequency.value=gy()?110:40;let n=e.createBiquadFilter();n.type=`peaking`,n.frequency.value=1700,n.Q.value=.5,n.gain.value=gy()?3.5:2.5;let r=e.createDynamicsCompressor();r.threshold.value=-24,r.knee.value=14,r.ratio.value=2,r.attack.value=.008,r.release.value=.3,this.limiter=e.createDynamicsCompressor(),this.limiter.threshold.value=-7,this.limiter.knee.value=4,this.limiter.ratio.value=20,this.limiter.attack.value=.002,this.limiter.release.value=.12;let i=e.createGain();i.gain.value=hy;let a=e.createWaveShaper();a.curve=_y(),this.master.connect(t).connect(n).connect(r).connect(this.limiter).connect(i).connect(a).connect(e.destination),this.outdoors=e.createGain(),this.wall=e.createBiquadFilter(),this.wall.type=`lowpass`,this.outdoors.connect(this.wall).connect(this.master),this.near=e.createGain(),this.near.connect(this.master),this.send=e.createGain(),this.send.gain.value=0,this.near.connect(this.send)}hear(e,t){let{position:n,yaw:r,night:i}=t;this.place(n,r),this.enter(this.ground.room(n.x,n.y,n.z,t.inside)),this.walk(e,t),this.follows(t.clock??null,e),this.drive(e,t.vehicles??[]),this.wind=t.gust,this.flock=t.birds??null,this.chirp(e,i),this.court(e);let{scene:a}=this;a.ear=this.ear,a.room=this.room??`outside`,a.night=i,a.gust=t.gust??this.gust,a.rain=this.raining,a.wet=this.room===`outside`&&t.cover!==`tent`?t.wet??0:0,a.walkers=t.walkers??my,a.takeOff=t.takeOff??null,this.life.update(e,a),this.plan-=e,this.plan>0||(this.plan=uy,this.air(r,i),this.overhead(t.cover??null),this.company())}place({x:e,y:t,z:n},r){let{listener:i,currentTime:a}=this.context;Object.assign(this.ear,{x:e,y:t+ty,z:n});let[o,s]=[Math.sin(r),Math.cos(r)];if(!i.positionX){i.setPosition(e,t+ty,n),i.setOrientation(o,0,s,0,1,0);return}let c=a+.02;i.positionX.setValueAtTime(e,c),i.positionY.setValueAtTime(t+ty,c),i.positionZ.setValueAtTime(n,c),i.forwardX.setValueAtTime(o,c),i.forwardZ.setValueAtTime(s,c),i.forwardY.setValueAtTime(0,c)}enter(e){if(e===this.room)return;let t=this.room===null;this.room=e;let n=this.context,r=wv[e],i=t?.01:.25;if(this.outdoors.gain.setTargetAtTime(r.outside,n.currentTime,i),this.wall.frequency.setTargetAtTime(Math.min(r.cutoff,n.sampleRate/2),n.currentTime,i),this.send.gain.setTargetAtTime(r.wet,n.currentTime,i),this.echo?.disconnect(),this.echo&&this.send.disconnect(),this.echo=null,r.wet===0)return;let a=n.createConvolver(),o=this.echoes.get(e);o||this.echoes.set(e,o=function(e,t,n,r){let i=e.sampleRate,a=Math.max(1,Math.floor(i*t)),o=e.createBuffer(2,a,i),s=Math.min(.03,t*.012);for(let e=0;e<2;e++){let t=o.getChannelData(e),c=0;for(let e=Math.floor(s*i);e<a;e++){let o=e/a,s=1-Math.exp(-2*Math.PI*n*(1-.7*o)/i);c+=(r()*2-1-c)*s,t[e]=c*Math.exp(-6.9*o)}for(let e=0;e<6;e++)t[Math.floor((s*(.6+e*.8)+r()*.006)*i)%a]+=(e%2?-.5:.5)*.75**e}return o}(n,r.echo,r.bright,this.random)),a.buffer=o,this.send.connect(a).connect(this.master),this.echo=a}walk(e,{position:t,speed:n,grounded:r,stride:i}){if(!r||n<.35){this.stride=i??-1,this.lastStep=-1;return}i===void 0&&(this.phase=(this.phase+n*e/(e=>1.5+(Math.min(4,Math.max(1.4,e))-1.4)*.5)(n))%1,i=this.phase);let a=Math.floor(i*2)%2,o=this.lastStep>=0?a!==this.lastStep:this.stride>=0&&a!==Math.floor(this.stride*2)%2;if(this.lastStep=a,this.stride=i,!o)return;let s=this.ground.footing(t.x,t.z,this.room??`outside`),c=Math.abs(t.y-this.stood.y),l=Math.hypot(t.x-this.stood.x,t.z-this.stood.z),u=l<2.5&&c>.1&&c/Math.max(l,.2)>.28;Object.assign(this.stood,{x:t.x,y:t.y,z:t.z});let d=J(.42+(n-.6)*.2,.3,1.1),f=a===0?.12:-.12,p=q.step*d*(.82+this.random()*.3),m=this.vary(.05)*(n>2.5?1.06:1),{wet:h}=this.scene;h>.15&&this.play(`wet`,null,p*(.15+.4*h),1,m*(s===`grass`?.78:1),f),this.play(u&&s!==`grass`?`stair`:s,null,p*(s===`grass`?.5:1)*(1-.35*h),1,m,f)}stood={x:0,y:0,z:0};follows(e,t){for(let n of this.programmes){if(n.cues.length===0)continue;let r=this.clocks.get(n.id),i=e?e(n.id):((r??0)+t)%n.period;if(i===null)this.clocks.delete(n.id);else if(this.clocks.set(n.id,i),r!==void 0)for(let e of gv(n,r,i)){let[t,n,r]=e.at;e.name===`clap`||e.name===`cheer`?this.applaud(e.at,e.size,e.name===`cheer`):this.event(e.name,{x:t,y:n,z:r})}}}applaud([e,t,n],r,i){this.play(i?`roar`:`applause`,{x:e,y:t,z:n},q.applause*J(Math.sqrt(r/40),.3,1.4),7,this.vary(.05))}court(e){if(this.nextSqueak-=e,!(this.nextSqueak>0)){this.nextSqueak=.5+this.random()*2.2;for(let{id:e,cues:t}of this.programmes){let n=t.filter(e=>e.name===`dig`||e.name===`set`),r=this.clocks.get(e);if(n.length===0||r===void 0||r>n[n.length-1].time+1)continue;let[i,a,o]=n[Math.floor(this.random()*n.length)].at;this.play(`squeak`,{x:i+this.random()*4-2,y:a-1,z:o+this.random()*4-2},q.squeak,4,this.vary(.12))}}}chirp(e,t){if(this.nextBird-=e,this.nextBird<=0){this.nextBird=.5+this.random()**2*5;let{flock:e}=this;if(e&&dy(this.ear,e.x,e.y,e.z)<30&&this.random()<.5){this.play(`sparrow`,e,q.bird*(.35+this.random()*.4),4,this.vary(.06));return}let n=t<.4&&this.room!==`hall`?this.crowns.filter(([e,,t])=>{let n=Math.hypot(e-this.ear.x,t-this.ear.z);return n>5&&n<50}):[];if(n.length>0){let[e,t,r]=n[Math.floor(this.random()*n.length)],i=this.random(),a=i<.68?`sparrow`:i<.88?`bulbul`:`dove`;this.random()<.35+n.length/25&&this.play(a,{x:e,y:t,z:r},q.bird*(a===`sparrow`?1:.55)*(.6+this.random()*.5),6,this.vary(.05))}}if(this.nextHorn-=e,this.nextHorn>0)return;this.nextHorn=(18+this.random()*40)*(1+t);let[n,r]=bv(yv,this.ear.x+this.random()*160-80,190);this.play(`horn`,{x:n,y:3,z:r},q.horn*(.6+this.random()*.4),12,this.vary(.09))}air(e,t){let{ear:n}=this;this.gustLeft-=uy,this.gustLeft<=0&&(this.gustLeft=2+this.random()*5,this.gustAim=.25+this.random()**1.6),this.wind===void 0?this.gust+=(this.gustAim-this.gust)*.12:this.gust+=(.12+1.15*this.wind**1.4-this.gust)*(this.wind>this.gust?.5:.22);let[r,i]=bv(yv,n.x,n.z),a=Math.hypot(r-n.x,i-n.z),o=a<1?0:(-(r-n.x)*Math.cos(e)+(i-n.z)*Math.sin(e))/a;this.bed(`avenue`,(q.avenue/(1+a/11)+q.hum)*(1-.45*t),J(9e3*Math.exp(-a/60),480,9e3),o*J(a/40,0,1)*.7);let s=this.crowns.reduce((e,[t,,r])=>e+Math.max(0,1-Math.hypot(t-n.x,r-n.z)/26),0);this.bed(`leaves`,q.leaves*this.gust*J(.12+s/7,0,1),12e3,0),this.bed(`night`,q.night*J(t*1.2-.2,0,1)*J(.5+s/10,0,1),12e3,0),this.bed(`air`,q.air*wv[this.room??`outside`].air,6e3,0,!0)}overhead(e){let{raining:t}=this,n=this.room??`outside`;(t!==0||this.beds.has(`rain`))&&(this.bed(`rain`,q.rain*t,2e4,0),this.bed(`patter`,q.patter*t*(n===`outside`&&e!==`tent`?1:.35),2e4,0),this.bed(`roof`,Cv[n]*t,n===`court`||n===`gym`||n===`open`?9e3:1400,0,!0),this.bed(`canvas`,n===`outside`&&e?q.canvas*t*(e===`umbrella`?.8:1):0,9e3,0,!0,e===`umbrella`?1.35:1))}bed(e,t,n,r,i=!1,a=1){let o=this.context,s=this.beds.get(e);if(!s){let r=this.bank?.loop(e);if(!r||t<.002)return;s={source:this.turn(r,a,this.random()),gain:o.createGain(),filter:o.createBiquadFilter(),pan:o.createStereoPanner()},s.gain.gain.value=0,s.filter.type=`lowpass`,s.filter.frequency.value=n,s.source.connect(s.filter).connect(s.pan).connect(s.gain).connect(i?this.master:this.outdoors),this.beds.set(e,s)}s.source.playbackRate.value=a,s.gain.gain.setTargetAtTime(t,o.currentTime,.6),s.filter.frequency.setTargetAtTime(n,o.currentTime,.5),s.pan.pan.setTargetAtTime(r,o.currentTime,.15)}company(){let{ear:e}=this,t=[],n=(n,r,i,a,o,s,c,l)=>{let u=s*c/Math.max(c,dy(e,i,a,o));u>ry&&t.push({key:n,loop:r,at:{x:i,y:a,z:o},gain:s,reach:c,rate:l,heard:u})};this.companies.forEach(({kind:e,at:[t,r,i],size:a,hush:o},s)=>{let c=e===`talk`&&a<=4,l=q[c?`near`:e]*J(Math.sqrt(a/(e===`talk`?3:12)),.6,1.5)*(o?.3:1);n(String(s),c?`near`:Tv[e],t,r,i,l,Ev[e],.94+s*.37%1*.12)});let{walkers:r,gust:i}=this.scene;for(let e=0;e<r.length;e++){let t=r[e];if(!t?.party.length)continue;let{x:i,y:a,z:o}=t.character.root.position;n(`w${e}`,`near`,i,a+1.5,o,q.near*.8,Ev.talk,.93+e*.37%1*.14)}for(let e of this.life.running)e>=0&&n(`u${e}`,`unit`,this.life.units[e][0],this.life.units[e][1],this.life.units[e][2],q.unit,2,.94+e*.37%1*.12);if(h0.forEach(([e,t,r],a)=>n(`t${a}`,`cloth`,e,t,r,q.cloth*J(i*1.4-.1,0,1),4,1)),this.share(this.people,t,iy),this.nextPlate-=uy,this.nextPlate>0)return;this.nextPlate=.4+this.random()*2.4;let a=this.companies.filter(({kind:t,at:[n,r,i]})=>t===`eat`&&dy(e,n,r,i)<30);if(a.length===0)return;let[o,s,c]=a[Math.floor(this.random()*a.length)].at;this.event(`plate`,{x:o+this.random()*5-2.5,y:s-.7,z:c+this.random()*5-2.5})}drive(e,t){if(t.length===0&&this.engines.size===0||(this.driven+=e,this.driven<cy&&t.length>0))return;e=this.driven,this.driven=0;let{ear:n,wantedEngines:r}=this;r.length=0;for(let e of t){let{x:t,y:i,z:a,v:o,name:s}=e,c=dy(n,t,i,a);if(c>110)continue;let l=this.engineKeys.get(e);l||this.engineKeys.set(e,l=String(this.engineCount++));let u=s===`motorcycle`||s===`tricycle`?`motorcycle`:s===`jeepney`||s===`truck`?`jeepney`:`car`,d=J(o/9,0,1.3),f=q[u]*(u===`car`?.06+.94*d:.35+.65*d),p=(u===`car`?.8+.25*d:.62+.45*d)*(s===`tricycle`?.85:1);r.push({key:l,loop:u,at:{x:t,y:i+.6,z:a},gain:f,reach:4,rate:p,heard:f*4/Math.max(4,c)})}this.share(this.engines,r,ly,e)}share(e,t,n,r=0){let i=this.context,a=t.filter(e=>e.heard>ry).sort((t,n)=>n.heard*(e.has(n.key)?1.4:1)-t.heard*(e.has(t.key)?1.4:1)).slice(0,n);for(let[t,n]of e)a.some(e=>e.key===t)||(e.delete(t),n.gain.gain.setTargetAtTime(0,i.currentTime,.15),n.source.stop(i.currentTime+.9));for(let{key:t,loop:n,at:o,gain:s,reach:c,rate:l}of a){let a=e.get(t),u=dy(this.ear,o.x,o.y,o.z);if(!a){let r=this.bank?.loop(n);if(!r)continue;let s=this.turn(r,l,this.random());a={key:t,source:s,gain:i.createGain(),filter:i.createBiquadFilter(),panner:this.panner(o,c),last:u},a.gain.gain.value=0,a.filter.type=`lowpass`,a.filter.frequency.value=fy(u),s.connect(a.filter).connect(a.gain).connect(a.panner).connect(this.bus(o));let{filter:d,gain:f,panner:p}=a;s.onended=()=>[s,d,f,p].forEach(e=>e.disconnect()),e.set(t,a)}if(a.gain.gain.setTargetAtTime(s,i.currentTime,.25),a.filter.frequency.setTargetAtTime(fy(u),i.currentTime,.1),t[0]===`w`&&vy(a.panner,o,i.currentTime,.12),r>0){vy(a.panner,o,i.currentTime);let e=J((a.last-u)/r,-25,25);a.source.playbackRate.setTargetAtTime(l*(ny/(ny-e)),i.currentTime,.08)}a.last=u}}play(e,t,n,r,i,a=0,o=0){let s=this.context,c=this.bank?.shot(e)??[];if(c.length===0)return;let l=t?dy(this.ear,t.x,t.y,t.z):0;if(n*r/Math.max(r,l)<ry*.5||t&&this.shots>=ay)return;let{buffer:u,start:d,length:f}=c[this.pick(e,c.length)],p=s.createBufferSource();p.buffer=u,p.playbackRate.value=i;let m=s.createGain();m.gain.value=n;let h=[p,m];if(t){let e=s.createBiquadFilter();e.type=`lowpass`,e.frequency.value=fy(l);let n=this.panner(t,r);p.connect(e).connect(m).connect(n).connect(this.bus(t)),h.push(e,n)}else{let e=s.createStereoPanner();e.pan.value=a,p.connect(m).connect(e).connect(this.near),h.push(e)}this.shots++,p.onended=()=>{this.shots=Math.max(0,this.shots-1),h.forEach(e=>e.disconnect())},p.start(s.currentTime+l/ny+o,d,f)}recent=new Map;pick(e,t){let n=this.recent.get(e),r=Math.floor(this.random()*t);return t>1&&r===n&&(r=(r+1)%t),this.recent.set(e,r),r}turn({buffer:e,start:t,length:n},r,i){let a=this.context.createBufferSource();return a.buffer=e,a.loop=!0,a.loopStart=t,a.loopEnd=t+n,a.playbackRate.value=r,a.start(0,t+i*n),a}panner(e,t){let n=this.context.createPanner();return n.panningModel=`equalpower`,n.distanceModel=`inverse`,n.refDistance=t,n.rolloffFactor=1,vy(n,e),n}bus({x:e,y:t,z:n}){let{room:r,ear:i}=this;return r===`outside`||r===null?this.outdoors:this.ground.room(e,t,n)===r&&dy(i,e,t,n)<70?this.near:this.outdoors}vary(e){return 1+(this.random()*2-1)*e}},my=[],hy=.85,gy=()=>window.matchMedia?.(`(pointer: coarse)`).matches??!1;function _y(e=2049){let t=new Float32Array(e);for(let n=0;n<e;n++){let r=n/(e-1)*2-1,i=Math.abs(r);t[n]=Math.sign(r)*(i<.7?i:.7+.27*Math.tanh((i-.7)/.27))}return t}function vy(e,{x:t,y:n,z:r},i,a=.03){e.positionX?i===void 0?(e.positionX.value=t,e.positionY.value=n,e.positionZ.value=r):(e.positionX.setTargetAtTime(t,i,a),e.positionY.setTargetAtTime(n,i,a),e.positionZ.setTargetAtTime(r,i,a)):e.setPosition(t,n,r)}var yy=`
in vec3 position;
in vec2 uv;
out vec2 vUv;
void main() { vUv = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }`,by=`
precision highp float;
precision highp sampler2D;
in vec2 vUv;
layout(location = 0) out vec4 outColor;
`,xy=new M,Y=class{uniforms;material;quad;constructor(e,t,n,r={}){this.uniforms=Object.fromEntries(Object.entries(n).map(([e,t])=>[e,{value:t}])),this.material=new ut({name:e,defines:r,uniforms:this.uniforms,glslVersion:_,vertexShader:yy,fragmentShader:by+t,depthTest:!1,depthWrite:!1,toneMapped:!1}),this.quad=new at(this.material)}draw(e,t){e.setRenderTarget(t),this.quad.render(e)}mesh(){return new m(xy,this.material)}dispose(){this.material.dispose(),this.quad.dispose()}},Sy=(e=l,t=ot)=>new y(1,1,{type:e,format:t,colorSpace:``,minFilter:ct,magFilter:ct,depthBuffer:!1,generateMipmaps:!1}),Cy=160,wy=`
uniform sampler2D tFrom;
uniform vec2 uStep;
void main() {
  vec2 sum = vec2( 0.0 );
  for ( int i = -5; i <= 5; i ++ ) {
    vec2 q = texture( tFrom, vUv + uStep * float( i ) ).rg;
    #ifdef FIT
      float spread = max( q.y - q.x * q.x, 0.0 );
      float a = spread / ( spread + 0.35 );
      q = vec2( a, q.x * ( 1.0 - a ) );
    #endif
    sum += q;
  }
  outColor = vec4( sum / 11.0, 0.0, 1.0 );
}`,Ty=class{targets=[Sy(l,lt),Sy(l,lt)];read=new Y(`areas-read`,`
uniform sampler2D tFrom;
uniform vec2 uStep;
float stops( vec2 at ) { return log2( max( dot( texture( tFrom, at ).rgb, vec3( 0.2126, 0.7152, 0.0722 ) ), 1e-4 ) ); }
void main() {
  vec4 l = vec4( stops( vUv + uStep ), stops( vUv - uStep ), stops( vUv + vec2( uStep.x, - uStep.y ) ), stops( vUv + vec2( - uStep.x, uStep.y ) ) );
  outColor = vec4( dot( l, vec4( 0.25 ) ), dot( l, l ) * 0.25, 0.0, 1.0 );
}`,{tFrom:null,uStep:[0,0]});spread=new Y(`areas-spread`,wy,{tFrom:null,uStep:[0,0]});fit=new Y(`areas-fit`,wy,{tFrom:null,uStep:[0,0]},{FIT:1});get texture(){return this.targets[0].texture}setSize(e,t){for(let n of this.targets)n.setSize(Cy,Math.max(8,Math.round(Cy*t/e)))}render(e,t){let[n,r]=this.targets,i=[1/n.width,0],a=[0,1/n.height];this.read.uniforms.tFrom.value=t,this.read.uniforms.uStep.value=[.25/n.width,.25/n.height],this.read.draw(e,n);for(let[t,o,s,c]of[[this.spread,i,n,r],[this.spread,a,r,n],[this.fit,i,n,r],[this.spread,a,r,n]])t.uniforms.tFrom.value=s.texture,t.uniforms.uStep.value=o,t.draw(e,c)}dispose(){this.targets.forEach(e=>e.dispose()),[this.read,this.spread,this.fit].forEach(e=>e.dispose())}},Ey=class{enlarge=new Y(`enlarge`,`
uniform sampler2D tPicture;
uniform vec2 uFrom;

vec3 pixel( ivec2 p ) { return texelFetch( tPicture, clamp( p, ivec2( 0 ), ivec2( uFrom ) - 1 ), 0 ).rgb; }
float light( vec3 c ) { return c.g + 0.5 * ( c.r + c.b ); }

void turn( inout vec2 dir, inout float len, float w, float a, float b, float c, float d, float e ) {
  float x = d - b;
  float y = e - a;
  dir += vec2( x, y ) * w;
  float lx = clamp( abs( x ) / max( max( abs( d - c ), abs( c - b ) ), 1e-5 ), 0.0, 1.0 );
  float ly = clamp( abs( y ) / max( max( abs( e - c ), abs( c - a ) ), 1e-5 ), 0.0, 1.0 );
  len += ( lx * lx + ly * ly ) * w;
}

void tap( inout vec3 sum, inout float weight, vec2 off, vec2 dir, vec2 len, float lob, float clip, vec3 c ) {
  vec2 v = vec2( dot( off, dir ), dot( off, vec2( -dir.y, dir.x ) ) ) * len;
  float d2 = min( dot( v, v ), clip );
  float wb = 0.4 * d2 - 1.0;
  float wa = lob * d2 - 1.0;
  float w = ( 1.5625 * wb * wb - 0.5625 ) * wa * wa;
  sum += c * w;
  weight += w;
}

vec3 upscale( vec2 uv ) {
  vec2 at = uv * uFrom - 0.5;
  ivec2 o = ivec2( floor( at ) );
  vec2 p = at - vec2( o );
  vec3 b = pixel( o + ivec2( 0, -1 ) ), c = pixel( o + ivec2( 1, -1 ) );
  vec3 e = pixel( o + ivec2( -1, 0 ) ), f = pixel( o ), g = pixel( o + ivec2( 1, 0 ) ), h = pixel( o + ivec2( 2, 0 ) );
  vec3 i = pixel( o + ivec2( -1, 1 ) ), j = pixel( o + ivec2( 0, 1 ) ), k = pixel( o + ivec2( 1, 1 ) ), l = pixel( o + ivec2( 2, 1 ) );
  vec3 n = pixel( o + ivec2( 0, 2 ) ), q = pixel( o + ivec2( 1, 2 ) );
  float lf = light( f ), lg = light( g ), lj = light( j ), lk = light( k );
  vec2 dir = vec2( 0.0 );
  float len = 0.0;
  turn( dir, len, ( 1.0 - p.x ) * ( 1.0 - p.y ), light( b ), light( e ), lf, lg, lj );
  turn( dir, len, p.x * ( 1.0 - p.y ), light( c ), lf, lg, light( h ), lk );
  turn( dir, len, ( 1.0 - p.x ) * p.y, lf, light( i ), lj, lk, light( n ) );
  turn( dir, len, p.x * p.y, lg, lj, lk, light( l ), light( q ) );
  float size = dot( dir, dir );
  dir = size < 1.0 / 32768.0 ? vec2( 1.0, 0.0 ) : dir * inversesqrt( size );
  len = 0.25 * len * len;
  float stretch = 1.0 / max( abs( dir.x ), abs( dir.y ) );
  vec2 shape = vec2( 1.0 + ( stretch - 1.0 ) * len, 1.0 - 0.5 * len );
  float lob = 0.5 - 0.29 * len;
  float clip = 1.0 / lob;
  vec3 sum = vec3( 0.0 );
  float weight = 0.0;
  tap( sum, weight, vec2( 0.0, -1.0 ) - p, dir, shape, lob, clip, b );
  tap( sum, weight, vec2( 1.0, -1.0 ) - p, dir, shape, lob, clip, c );
  tap( sum, weight, vec2( -1.0, 0.0 ) - p, dir, shape, lob, clip, e );
  tap( sum, weight, -p, dir, shape, lob, clip, f );
  tap( sum, weight, vec2( 1.0, 0.0 ) - p, dir, shape, lob, clip, g );
  tap( sum, weight, vec2( 2.0, 0.0 ) - p, dir, shape, lob, clip, h );
  tap( sum, weight, vec2( -1.0, 1.0 ) - p, dir, shape, lob, clip, i );
  tap( sum, weight, vec2( 0.0, 1.0 ) - p, dir, shape, lob, clip, j );
  tap( sum, weight, vec2( 1.0, 1.0 ) - p, dir, shape, lob, clip, k );
  tap( sum, weight, vec2( 2.0, 1.0 ) - p, dir, shape, lob, clip, l );
  tap( sum, weight, vec2( 0.0, 2.0 ) - p, dir, shape, lob, clip, n );
  tap( sum, weight, vec2( 1.0, 2.0 ) - p, dir, shape, lob, clip, q );
  return clamp( sum / weight, min( min( f, g ), min( j, k ) ), max( max( f, g ), max( j, k ) ) );
}
void main() { outColor = vec4( upscale( vUv ), texture( tPicture, vUv ).a ); }`,{tPicture:null,uFrom:[1,1]});finish=new Y(`finish`,`
uniform sampler2D tFrom;
uniform float uSharp, uTime;

float hash( vec2 p ) {
  vec3 q = fract( vec3( p.xyx ) * vec3( 0.1031, 0.1030, 0.0973 ) );
  q += dot( q, q.yzx + 33.33 );
  return fract( ( q.x + q.y ) * q.z );
}

void main() {
  ivec2 at = ivec2( gl_FragCoord.xy ), last = textureSize( tFrom, 0 ) - 1;
  vec4 drawn = texelFetch( tFrom, at, 0 );
  vec3 e = drawn.rgb;
  vec3 b = texelFetch( tFrom, min( at + ivec2( 0, 1 ), last ), 0 ).rgb, d = texelFetch( tFrom, max( at - ivec2( 1, 0 ), ivec2( 0 ) ), 0 ).rgb;
  vec3 f = texelFetch( tFrom, min( at + ivec2( 1, 0 ), last ), 0 ).rgb, h = texelFetch( tFrom, max( at - ivec2( 0, 1 ), ivec2( 0 ) ), 0 ).rgb;
  vec3 low = min( min( b, d ), min( f, h ) ), high = max( max( b, d ), max( f, h ) );
  vec3 room = max( - min( low, e ) / max( 4.0 * high, 1e-4 ), ( 1.0 - max( high, e ) ) / min( 4.0 * low - 4.0, -1e-4 ) );
  // A phone knows a face when it sees one and leaves its skin alone. Sharpened, a face three metres away looks painted.
  float skin = 1.0 - smoothstep( 0.1, 0.4, drawn.a );
  float lobe = clamp( max( room.r, max( room.g, room.b ) ), -0.1875, 0.0 ) * uSharp * ( 1.0 - 0.7 * skin );
  vec3 c = ( e + ( b + d + f + h ) * lobe ) / ( 4.0 * lobe + 1.0 );
  float busy = smoothstep( 0.02, 0.09, max( high.g, e.g ) - min( low.g, e.g ) );
  // Nor does it smooth it: pores and lips stay.
  c = mix( e * 0.6 + ( b + d + f + h ) * 0.1, c, max( 0.35 + 0.65 * busy, 0.9 * skin ) );
  // 0 up to two thirds of the way out, 1 in the corners. There the lens is soft, and red and blue lie a fraction of a pixel apart.
  vec2 out_ = vUv * 2.0 - 1.0;
  float corner = smoothstep( 0.9, 2.0, dot( out_, out_ ) );
  c = mix( c, e * 0.5 + ( b + d + f + h ) * 0.125, 0.75 * corner );
  vec2 fringe = 0.3 * corner * abs( out_ );
  vec3 across = out_.x > 0.0 ? f - d : d - f, along = out_.y > 0.0 ? b - h : h - b;
  c.r -= 0.5 * ( across.r * fringe.x + along.r * fringe.y );
  c.b += 0.5 * ( across.b * fringe.x + along.b * fringe.y );

  // Phones smooth their noise, so it comes in soft spots, not in single pixels.
  vec2 p = gl_FragCoord.xy / 1.8 + floor( fract( uTime ) * 24.0 ) * vec2( 37.0, 17.0 ), cell = floor( p ), t = p - cell;
  float spots = mix( mix( hash( cell ), hash( cell + vec2( 1.0, 0.0 ) ), t.x ), mix( hash( cell + vec2( 0.0, 1.0 ) ), hash( cell + 1.0 ), t.x ), t.y ) - 0.5;
  float fine = hash( gl_FragCoord.xy + 91.0 ) - 0.5;
  // More of it in the shade.
  c += spots * mix( 0.0075, 0.0025, smoothstep( 0.05, 0.85, c.g ) ) + fine / 255.0;
  outColor = vec4( c, 1.0 );
}`,{tFrom:null,uSharp:.4,uTime:0});still=!1;render(e,t,n,r,i=!1){let a=t.width!==n.width||t.height!==n.height;if(a){let r=this.enlarge.uniforms;r.tPicture.value=t.texture,r.uFrom.value=[t.width,t.height],this.enlarge.draw(e,n)}let o=this.finish.uniforms;o.tFrom.value=(a?n:t).texture,o.uSharp.value=i?.35:a?.8:.35,this.still||(o.uTime.value=(o.uTime.value+r)%1),this.finish.draw(e,null)}dispose(){this.enlarge.dispose(),this.finish.dispose()}},e2=[.06,.3,.14,.2,.15,.15],t2=class{down=e2.map(()=>Sy());up=e2.slice(1).map(()=>Sy());shrink=new Y(`glare-shrink`,`
uniform sampler2D tFrom;
uniform vec2 uStep;
// One point with a colour below nothing would spread as a dark or yellow disc.
vec3 at( vec2 uv ) { return clamp( texture( tFrom, uv ).rgb, 0.0, 12.0 ); }
void main() {
  vec3 c = at( vUv + uStep ) + at( vUv - uStep ) + at( vUv + vec2( uStep.x, - uStep.y ) ) + at( vUv + vec2( - uStep.x, uStep.y ) );
  outColor = vec4( c * 0.25, 1.0 );
}`,{tFrom:null,uStep:[0,0]});grow=new Y(`glare-grow`,`
uniform sampler2D tOwn, tWide;
uniform vec2 uStep;
uniform float uOwn, uWide;
void main() {
  vec3 c = texture( tWide, vUv ).rgb * 4.0;
  c += ( texture( tWide, vUv + vec2( uStep.x, 0.0 ) ).rgb + texture( tWide, vUv - vec2( uStep.x, 0.0 ) ).rgb + texture( tWide, vUv + vec2( 0.0, uStep.y ) ).rgb + texture( tWide, vUv - vec2( 0.0, uStep.y ) ).rgb ) * 2.0;
  c += texture( tWide, vUv + uStep ).rgb + texture( tWide, vUv - uStep ).rgb + texture( tWide, vUv + vec2( uStep.x, - uStep.y ) ).rgb + texture( tWide, vUv + vec2( - uStep.x, uStep.y ) ).rgb;
  outColor = vec4( texture( tOwn, vUv ).rgb * uOwn + c * uWide / 16.0, 1.0 );
}`,{tOwn:null,tWide:null,uStep:[0,0],uOwn:1,uWide:1});get small(){return this.down[0].texture}get texture(){return this.up[0].texture}setSize(e,t){this.down.forEach((n,r)=>n.setSize(Math.max(2,Math.ceil(e/4/2**r)),Math.max(2,Math.ceil(t/4/2**r)))),this.up.forEach((e,t)=>e.setSize(this.down[t].width,this.down[t].height))}render(e,t,n,r){let i=this.shrink.uniforms,[a,o,s]=[t,n,r];this.down.forEach((t,n)=>{i.tFrom.value=a,i.uStep.value=[(n===0?1:.5)/o,(n===0?1:.5)/s],this.shrink.draw(e,t),[a,o,s]=[t.texture,t.width,t.height]});let c=this.grow.uniforms;for(let t=this.up.length-1;t>=0;t--){let n=t===this.up.length-1,r=n?this.down[t+1]:this.up[t+1];c.tOwn.value=this.down[t].texture,c.tWide.value=r.texture,c.uStep.value=[1/r.width,1/r.height],c.uOwn.value=e2[t],c.uWide.value=n?e2[t+1]:1,this.grow.draw(e,this.up[t])}}dispose(){[...this.down,...this.up].forEach(e=>e.dispose()),this.shrink.dispose(),this.grow.dispose()}},n2=-1.9,r2=`
uniform sampler2D tScene, tMeter, tGlare, tAreas;
uniform float uKey, uExposure, uGlare, uNight, uAspect;
#ifdef OCCLUSION
  uniform sampler2D tOcclusion;
  uniform highp sampler2D tDepth;
  uniform vec2 uHalf;
  uniform vec2 uRange;
  uniform float uOcclusion;
  uniform float uPixel;

  /** Occlusion was found at half the size. Takes it from the neighbours that lie on the same surface. */
  float occlusion( float light ) {
    float depth = texelFetch( tDepth, ivec2( gl_FragCoord.xy ), 0 ).x;
    if ( depth >= 0.99999 ) return 1.0;
    float z = uRange.x * uRange.y / ( uRange.y - depth * ( uRange.y - uRange.x ) );
    if ( z > 90.0 ) return 1.0;
    vec2 at = vUv / uHalf - 0.5, base = floor( at ), f = at - base;
    float sum = 0.0, total = 1e-4;
    for ( int i = 0; i < 4; i ++ ) {
      vec2 corner = vec2( i & 1, i >> 1 );
      vec2 q = texelFetch( tOcclusion, ivec2( clamp( base + corner, vec2( 0.0 ), 1.0 / uHalf - 1.0 ) ), 0 ).rg;
      vec2 near = mix( 1.0 - f, f, corner );
      float w = ( near.x * near.y + 0.02 ) / ( 0.02 + abs( q.y - z ) / ( 0.03 + z * 0.02 ) );
      sum += q.x * w;
      total += w;
    }
    // Sunlit surfaces keep their light: only the light from the sky is blocked.
    float amount = uOcclusion * ( 1.0 - 0.6 * smoothstep( 0.25, 1.0, light ) ) * ( 1.0 - smoothstep( 50.0, 90.0, z ) );
    return mix( 1.0, sum / total, amount );
  }

  /**
   * Edges of walls, steps and frames are worn round and catch the light. Depth values run straight over a flat face, so what is left of
   * their second difference shows where a face turns away. Strands and leaves in front of something far away do not count.
   */
  float wornEdge() {
    ivec2 at = ivec2( gl_FragCoord.xy );
    float depth = texelFetch( tDepth, at, 0 ).x;
    if ( depth >= 0.99999 ) return 1.0;
    float z = uRange.x * uRange.y / ( uRange.y - depth * ( uRange.y - uRange.x ) );
    if ( z > 14.0 ) return 1.0;
    ivec2 size = textureSize( tDepth, 0 );
    float pixel = z * uPixel; // metres
    int r = int( clamp( 0.006 / pixel + 0.5, 1.0, 5.0 ) );
    float toMetres = z * z * ( uRange.y - uRange.x ) / ( uRange.x * uRange.y ), most = 0.0;
    for ( int k = 0; k < 2; k ++ ) {
      ivec2 way = k == 0 ? ivec2( r, 0 ) : ivec2( 0, r );
      ivec2 a = clamp( at - way, ivec2( 0 ), size - 1 ), b = clamp( at + way, ivec2( 0 ), size - 1 );
      float bend = ( texelFetch( tDepth, a, 0 ).x + texelFetch( tDepth, b, 0 ).x - 2.0 * depth ) * toMetres / ( 2.0 * float( r ) * pixel );
      most = max( most, smoothstep( 0.12, 0.6, bend ) * ( 1.0 - smoothstep( 2.0, 4.0, bend ) ) );
    }
    return 1.0 + 0.2 * most * ( 1.0 - smoothstep( 6.0, 14.0, z ) );
  }

  /** In a hollow of skin light goes from skin to skin and through it, so it gets red-brown there and less dark than on paint. */
  vec3 warmed( float open, float skin ) { return pow( vec3( max( open, 1e-3 ) ), mix( vec3( 1.0 ), vec3( 0.64, 0.86, 0.95 ), skin ) ); }
#endif

const vec3 LUMA = vec3( 0.2126, 0.7152, 0.0722 );
/** How much bright areas are held back. */
const float HOLD = 0.06;
/** Up to here light is drawn as it is. Above, it rolls off towards white. */
const float KNEE = 0.55;

const float TOE = 0.07;

/** Contrast of the finished picture. */
vec3 curve( vec3 c ) {
  c = mix( c, c * c * ( 3.0 - 2.0 * c ), 0.9 );
  vec3 dark = ( 1.0 - c ) * ( 1.0 - c );
  return max( c - TOE * ( 1.0 - 0.8 * uNight ) * dark * dark * dark, 0.0 ); // Black gets black.
}

void main() {
  vec4 drawn = texture( tScene, vUv );
  vec3 x = drawn.rgb;
  // People leave a mark in the fourth channel, see skin.ts.
  bool person = drawn.a > 0.985 && drawn.a < 0.997;
  #ifdef OCCLUSION
    // The edges of the triangles of people are not worn edges: they drew bright wires across cheeks and shirts.
    x *= warmed( occlusion( dot( x, LUMA ) ), person && drawn.a < 0.991 ? 1.0 : 0.0 );
    if ( ! person ) x *= wornEdge();
  #endif
  vec3 meter = texture( tMeter, vec2( 0.5 ) ).rgb;
  // Dark places are brightened more than bright ones are dimmed: a white corridor stays white, and midday runs a little hot.
  float off = uKey - meter.x;
  float gain = uExposure * exp2( 0.1 - 0.16 * uNight + clamp( off * ( off > 0.0 ? 0.55 + 0.05 * uNight : mix( 0.3, 0.6, uNight ) ), -1.3, 1.3 ) );
  // White balance: takes back a part of a cast. Most of warm light stays, or grass and lamps would lose their colour.
  float blue = 0.35 * clamp( meter.y, 0.0, 0.6 ) + 0.3 * ( 1.0 - uNight ) * clamp( meter.y, -0.5, 0.0 );
  x = mix( min( x, 12.0 ), texture( tGlare, vUv ).rgb, uGlare ) * gain * vec3( exp2( blue ), 1.0, exp2( - blue ) );
  x = max( vec3( dot( x, vec3( 1.03, -0.01, -0.02 ) ), dot( x, vec3( -0.01, 0.97, 0.04 ) ), x.b ), 0.0 );

  float own = log2( max( dot( x, LUMA ), 1e-4 ) ), shift = log2( gain );
  vec2 fit = texture( tAreas, vUv ).rg;
  float area = fit.x * ( own - shift ) + fit.y + shift;
  float lift = mix( 0.1, 0.12, uNight ) * 4.5 * tanh( max( -1.2 - area, 0.0 ) / 4.5 ) - HOLD * max( area + 1.2, 0.0 );
  x *= exp2( lift + 0.1 * ( own - area ) );
  // Shade gets its light from the sky, and a camera set for the sun shows that.
  x *= 1.0 + 0.03 * ( 1.0 - uNight ) * ( 1.0 - smoothstep( -4.2, -1.6, area ) ) * vec3( -1.0, 0.0, 1.6 );

  x = mix( x, KNEE + ( 1.0 - KNEE ) * ( 1.0 - exp( ( KNEE - x ) / ( 1.0 - KNEE ) ) ), step( KNEE, x ) );
  vec3 c = mix( 12.92 * x, 1.055 * pow( max( x, 1e-6 ), vec3( 1.0 / 2.4 ) ) - 0.055, step( 0.0031308, x ) );
  // Paint and plastic come out calmer and a little darker than their pure colour, leaves less green. Lamps at night keep their colour.
  float most = max( c.r, max( c.g, c.b ) ), least = min( c.r, min( c.g, c.b ) ), day = 1.0 - uNight;
  float vivid = day * smoothstep( 0.45, 1.0, ( most - least ) / max( most, 1e-3 ) );
  float leaf = day * smoothstep( 0.0, 0.25, ( c.g - max( c.r, c.b ) ) / max( most, 1e-3 ) );
  float strong = ( most - least ) / max( most, 1e-3 );
  // Blue paint is calmer in every photo than its pure colour. The sky is brighter and stays.
  float tarp = day * smoothstep( 0.3, 0.55, strong ) * smoothstep( 0.0, 0.15, c.b - max( c.r, c.g ) ) * ( 1.0 - smoothstep( 0.4, 0.6, dot( c, LUMA ) ) );
  // Red paint in the sun leans towards orange.
  float red = 0.08 * day * smoothstep( 0.12, 0.5, ( c.r - max( c.g, c.b ) ) / max( most, 1e-3 ) ) * ( c.r - c.b );
  c.gb += red * vec2( 1.0, 0.4 );
  c = clamp( mix( vec3( dot( c, LUMA ) ), c, 0.92 - 0.18 * vivid - 0.16 * leaf - 0.24 * tarp ) * ( 1.0 - 0.1 * vivid ), 0.0, 1.0 );
  // A clear sky gets its blue, and bright walls keep the tint that the way to white would take from them. In the dark a phone sees little colour.
  float luma = dot( c, LUMA );
  float azure = day * smoothstep( 0.04, 0.3, ( c.b - c.r ) / max( most, 1e-3 ) ) * smoothstep( -0.02, 0.04, c.b - c.g );
  c.g -= 0.08 * azure * max( c.b - c.r, 0.0 );
  float sky = 0.35 * azure * ( 1.0 - smoothstep( 0.35, 0.6, strong ) ) * ( 1.0 - smoothstep( 0.6, 0.85, luma ) );
  float wall = 0.4 * smoothstep( 0.5, 0.9, luma ) * smoothstep( 0.0, 0.06, c.r - c.b ) * ( 1.0 - smoothstep( 0.3, 0.55, strong ) );
  c = clamp( luma + ( c - luma ) * ( 1.0 + sky + day * wall - 0.5 * uNight * ( 1.0 - smoothstep( 0.08, 0.35, luma ) ) ), 0.0, 1.0 );
  c = curve( c );
  // Every picture gets its white: if even the brightest patch stays grey, what is bright moves up. Dark and middle tones stay.
  float t = max( meter.z * gain, 1e-4 );
  t *= exp2( - HOLD * max( log2( t ) + 1.2, 0.0 ) );
  t = t < KNEE ? t : KNEE + ( 1.0 - KNEE ) * ( 1.0 - exp( ( KNEE - t ) / ( 1.0 - KNEE ) ) );
  t = 1.055 * pow( t, 1.0 / 2.4 ) - 0.055;
  t = curve( vec3( t ) ).x;
  float white = t > 0.6 ? clamp( 1.0 - 0.025 / max( 1.0 - t, 0.025 ), 0.0, 0.8 ) : 0.0;
  float k = clamp( ( dot( c, LUMA ) - 0.55 ) / 0.4, 0.0, 1.0 );
  c = 1.0 - ( 1.0 - c ) * ( 1.0 - white * 0.6 * ( 1.0 - uNight ) * k * k * ( 3.0 - 2.0 * k ) );
  vec2 fromCentre = ( vUv - 0.5 ) * vec2( 1.0, 1.0 / uAspect );
  // Eight bits show steps in a clear sky unless a trace of noise hides them.
  float noise = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) ) - 0.5;
  outColor = vec4( c * ( 1.0 - 0.06 * dot( fromCentre, fromCentre ) / 0.33 ) + noise / 255.0, person ? ( drawn.a < 0.991 ? 0.0 : 0.5 ) : 1.0 ); // the steps after this one know people by it, too
}`,i2=class{plain=this.step(!1);contact=null;get withContact(){return this.contact??=this.step(!0)}render(e,t,n,r,i,a){let o=a?this.withContact:this.plain,s=o.uniforms;s.tScene.value=n.scene,s.tMeter.value=n.meter,s.tGlare.value=n.glare,s.tAreas.value=n.areas,s.uKey.value=n2-Math.log2(r),s.uExposure.value=r,s.uGlare.value=.01+.07*i,s.uNight.value=i,s.uAspect.value=t.width/t.height,a&&(s.tOcclusion.value=a.texture,s.tDepth.value=a.depth,s.uHalf.value=[1/a.size[0],1/a.size[1]],s.uRange.value=a.range,s.uOcclusion.value=a.strength,s.uPixel.value=a.pixel),o.draw(e,t)}dispose(){this.plain.dispose(),this.contact?.dispose()}step(e){let t={tScene:null,tMeter:null,tGlare:null,tAreas:null,uKey:n2,uExposure:1,uGlare:0,uNight:0,uAspect:1};return e?new Y(`grade-contact`,r2,{...t,tOcclusion:null,tDepth:null,uHalf:[1,1],uRange:[.1,1e3],uOcclusion:0,uPixel:.001},{OCCLUSION:1}):new Y(`grade`,r2,t)}},a2=class{targets=[Sy(l,lt),Sy(l,lt)];open=new Y(`occlusion`,`
uniform highp sampler2D tDepth;
uniform vec2 texel;
uniform float uZoom;
uniform mat4 projectionInverse;
uniform float radius;

const float PI = 3.141592653589793;
uniform int uSlices;
uniform int uSteps;
uniform float uTurn; // another set of rays in every frame, see render/temporal.ts

vec3 viewPosition( vec2 uv ) {
  float depth = textureLod( tDepth, uv, 0.0 ).x;
  vec4 p = projectionInverse * vec4( vec3( uv, depth ) * 2.0 - 1.0, 1.0 );
  return p.xyz / p.w;
}

// Takes the smaller depth step on each axis, so normals do not bend around silhouettes.
vec3 viewNormal( vec3 p ) {
  vec3 l = p - viewPosition( vUv - vec2( texel.x, 0.0 ) );
  vec3 r = viewPosition( vUv + vec2( texel.x, 0.0 ) ) - p;
  vec3 d = p - viewPosition( vUv - vec2( 0.0, texel.y ) );
  vec3 u = viewPosition( vUv + vec2( 0.0, texel.y ) ) - p;
  vec3 dx = abs( l.z ) < abs( r.z ) ? l : r;
  vec3 dy = abs( d.z ) < abs( u.z ) ? d : u;
  return normalize( cross( dx, dy ) );
}

void main() {
  outColor = vec4( 1.0, 1e4, 0.0, 1.0 );
  if ( textureLod( tDepth, vUv, 0.0 ).x >= 0.99999 ) return;
  vec3 p = viewPosition( vUv );
  vec3 n = viewNormal( p );
  vec3 v = normalize( - p );
  float reach = clamp( radius * uZoom * 0.5 / - p.z, 0.0, 0.18 );
  outColor.g = - p.z;
  if ( reach < texel.y * 2.0 ) return;
  float aspect = texel.x / texel.y;

  float noise = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) + uTurn );
  float jitter = fract( noise * 7.0 + 0.37 );
  float visibility = 0.0;

  for ( int s = 0; s < uSlices; s ++ ) {
    float phi = ( float( s ) + noise ) * PI / float( uSlices );
    vec2 omega = vec2( cos( phi ), sin( phi ) );
    vec3 dir = vec3( omega, 0.0 );
    vec3 ortho = dir - dot( dir, v ) * v;
    vec3 axis = normalize( cross( dir, v ) );
    vec3 projected = n - axis * dot( n, axis );
    float projectedLength = max( length( projected ), 1e-4 );
    float cosGamma = clamp( dot( projected, v ) / projectedLength, -1.0, 1.0 );
    float gamma = sign( dot( ortho, projected ) ) * acos( cosGamma );

    float horizon[ 2 ];
    for ( int side = 0; side < 2; side ++ ) {
      float direction = side == 0 ? -1.0 : 1.0;
      float lowest = cos( gamma + direction * PI * 0.5 );
      float best = lowest;
      for ( int i = 0; i < uSteps; i ++ ) {
        float t = ( float( i ) + jitter ) / float( uSteps );
        vec2 offset = omega * direction * max( t * t * reach, texel.y * float( i + 1 ) );
        vec3 delta = viewPosition( vUv + vec2( offset.x * aspect, offset.y ) ) - p;
        float len = length( delta );
        // Paint on a road and the steps of the depth buffer do not rise far enough to shade anything.
        if ( dot( delta, n ) < 0.012 - 0.0012 * p.z ) continue;
        float weight = clamp( 1.0 - ( len * len ) / ( radius * radius ), 0.0, 1.0 );
        float found = mix( lowest, dot( delta, v ) / max( len, 1e-4 ), weight );
        // Behind a blade of grass or a wire it is open again, so what follows takes back a part of what the blade hid.
        best = found > best ? found : mix( best, found, 0.15 );
      }
      horizon[ side ] = direction * acos( clamp( best, -1.0, 1.0 ) );
    }
    float h0 = gamma + max( horizon[ 0 ] - gamma, - PI * 0.5 );
    float h1 = gamma + min( horizon[ 1 ] - gamma, PI * 0.5 );
    float arc = ( cosGamma + 2.0 * h0 * sin( gamma ) - cos( 2.0 * h0 - gamma ) )
              + ( cosGamma + 2.0 * h1 * sin( gamma ) - cos( 2.0 * h1 - gamma ) );
    visibility += projectedLength * arc * 0.25;
  }
  // Light that bounces between the surfaces of a corner brightens it again (Jimenez et al. 2016, for a grey of one half). Only tight gaps stay
  // dark, and they get no brightening: a thing without a dark line where it meets the floor seems to float.
  float open = clamp( visibility / float( uSlices ), 0.0, 1.0 );
  outColor.r = mix( open, max( open, ( ( open * 0.688 - 1.756 ) * open + 2.068 ) * open ), smoothstep( 0.3, 0.85, open ) );
}`,{tDepth:null,texel:[0,0],uZoom:1,projectionInverse:new u,radius:.55,uSlices:3,uSteps:5,uTurn:0});smooth=new Y(`occlusion-smooth`,`
uniform sampler2D tFrom;
uniform vec2 uStep;
void main() {
  vec2 mid = texture( tFrom, vUv ).rg;
  float sum = mid.r * 2.0, total = 2.0;
  for ( int i = -3; i <= 3; i ++ ) {
    if ( i == 0 ) continue;
    vec2 q = texture( tFrom, vUv + uStep * float( i ) ).rg;
    float w = max( 0.0, 1.0 - abs( q.g - mid.g ) / ( 0.05 + mid.g * 0.02 ) );
    sum += q.r * w;
    total += w;
  }
  outColor = vec4( sum / total, mid.g, 0.0, 1.0 );
}`,{tFrom:null,uStep:[0,0]});constructor(){for(let e of this.targets)e.texture.minFilter=e.texture.magFilter=k}get texture(){return this.targets[0].texture}get size(){return[this.targets[0].width,this.targets[0].height]}setSize(e,t){for(let n of this.targets)n.setSize(Math.ceil(e/2),Math.ceil(t/2))}render(e,t,n,r){let[i,a]=this.targets,o=this.open.uniforms;o.tDepth.value=t,o.uTurn.value=(o.uTurn.value+.618034)%1,o.uSlices.value=r?3:1,o.uSteps.value=r?5:4,o.texel.value=[1/i.width,1/i.height],o.uZoom.value=n.projectionMatrix.elements[5],o.projectionInverse.value.copy(n.projectionMatrixInverse),this.open.draw(e,i);for(let[t,n,r]of[[i,a,[1/i.width,0]],[a,i,[0,1/i.height]]])this.smooth.uniforms.tFrom.value=t.texture,this.smooth.uniforms.uStep.value=r,this.smooth.draw(e,n)}get screens(){return[this.open,this.smooth]}rest(){this.targets.forEach(e=>e.dispose())}dispose(){this.targets.forEach(e=>e.dispose()),this.open.dispose(),this.smooth.dispose()}},o2=`
uniform highp sampler2D tDepth;
uniform mat4 uUnproject;
vec3 viewPosition( vec2 uv ) {
  vec4 p = uUnproject * vec4( vec3( uv, textureLod( tDepth, uv, 0.0 ).x ) * 2.0 - 1.0, 1.0 );
  return p.xyz / p.w;
}
float dots( vec2 p ) { return fract( 52.9829189 * fract( dot( p, vec2( 0.06711056, 0.00583715 ) ) ) ); }
`,s2=`
uniform sampler2D tScene;
uniform mat4 uProject;
uniform vec3 uUp;
uniform float uTurn;
${o2}
const int STEPS = 36;

void main() {
  outColor = vec4( 0.0 );
  float gloss = 1.0 - textureLod( tScene, vUv, 0.0 ).a;
  if ( gloss < 0.02 || textureLod( tDepth, vUv, 0.0 ).x >= 0.99999 ) return;
  vec3 p = viewPosition( vUv ), v = normalize( p );
  // Less gloss scatters the line, mostly up and down, as on a damp road.
  float noise = dots( gl_FragCoord.xy + uTurn * 5.588238 ), other = fract( noise * 7.31 + 0.21 );
  float rough = 1.0 - gloss;
  vec3 n = normalize( uUp + vec3( noise - 0.5, 0.0, other - 0.5 ) * rough * rough * 0.16 );
  vec3 r = reflect( v, n );
  float reach = r.z > 0.0 ? min( 60.0, ( - p.z - 0.1 ) / r.z * 0.95 ) : 60.0;
  vec4 a = uProject * vec4( p, 1.0 ), b = uProject * vec4( p + r * reach, 1.0 );
  // Even steps on the screen: position and depth over w run straight there.
  vec3 from = a.xyz / a.w, to = b.xyz / b.w;
  vec2 way = ( to.xy - from.xy ) * 0.5;
  // Stop where the line leaves the picture.
  vec2 room = ( sign( way ) * 0.5 + 0.5 - vUv ) / ( way + step( abs( way ), vec2( 1e-6 ) ) * 1e-5 );
  float last = min( 1.0, min( abs( room.x ), abs( room.y ) ) );
  float before = 0.0;
  for ( int i = 0; i < STEPS; i ++ ) {
    float s = ( float( i ) + 0.3 + 0.7 * noise ) / float( STEPS ), t = last * s * s;
    vec2 uv = vUv + way * t;
    float ray = 1.0 / mix( 1.0 / a.w, 1.0 / b.w, t ), seen = - viewPosition( uv ).z;
    if ( ray > seen + 0.02 + ray * 0.002 ) {
      float low = before, high = t;
      for ( int k = 0; k < 6; k ++ ) {
        float mid = ( low + high ) * 0.5;
        float at = 1.0 / mix( 1.0 / a.w, 1.0 / b.w, mid );
        if ( at > - viewPosition( vUv + way * mid ).z ) high = mid; else low = mid;
      }
      uv = vUv + way * high;
      ray = 1.0 / mix( 1.0 / a.w, 1.0 / b.w, high );
      float past = ray - ( - viewPosition( uv ).z );
      if ( past < 0.25 + ray * 0.03 ) {
        vec2 edge = smoothstep( vec2( 0.0 ), vec2( 0.08 ), uv ) * smoothstep( vec2( 0.0 ), vec2( 0.08 ), 1.0 - uv );
        float sure = edge.x * edge.y * ( 1.0 - smoothstep( 0.75, 1.0, s * step( 0.999, last ) ) );
        outColor = vec4( min( textureLod( tScene, uv, 0.0 ).rgb, 6.0 ) * sure, sure );
        return;
      }
    }
    before = t;
  }
}`,c2=`
uniform highp sampler2DShadow tShadow;
uniform mat4 uWorld, uShadow;
uniform vec3 uSunward;
uniform float uDensity, uGround, uTurn;
${o2}
const int STEPS = 14;
const float FAR = 70.0;

void main() {
  vec3 eye = uWorld[ 3 ].xyz, to = ( uWorld * vec4( viewPosition( vUv ), 1.0 ) ).xyz - eye;
  float whole = length( to ), way = min( whole, FAR );
  vec3 dir = to / whole;
  float noise = dots( gl_FragCoord.xy + uTurn * 5.588238 ), sum = 0.0;
  for ( int i = 0; i < STEPS; i ++ ) {
    vec3 p = eye + dir * way * ( float( i ) + noise ) / float( STEPS );
    vec3 s = ( uShadow * vec4( p, 1.0 ) ).xyz;
    float lit = all( greaterThan( s, vec3( 0.0 ) ) ) && all( lessThan( s, vec3( 1.0 ) ) ) ? texture( tShadow, s ) : 1.0;
    sum += lit * exp( - max( p.y - uGround, 0.0 ) / 7.0 );
  }
  // Drops and dust throw most of the light forward, so the haze glows towards the sun.
  float mu = dot( dir, uSunward ), g = 0.62;
  float phase = ( 1.0 - g * g ) / ( 12.566 * pow( 1.0 + g * g - 2.0 * g * mu, 1.5 ) );
  outColor = vec4( sum / float( STEPS ) * way * uDensity * phase, 0.0, 0.0, 1.0 );
}`,l2=`
uniform sampler2D tScene, tMirror, tShafts;
uniform mat3 uTurnWorld;
uniform vec3 uEye, uSun, uMist;
uniform vec2 uHalf;
uniform float uDensity, uGround, uAmount;
${o2}
void main() {
  vec4 scene = texelFetch( tScene, ivec2( gl_FragCoord.xy ), 0 );
  outColor = vec4( scene.rgb, scene.a > 0.985 ? scene.a : 1.0 ); // the mark of people goes on to the grade
  float depth = texelFetch( tDepth, ivec2( gl_FragCoord.xy ), 0 ).x, gloss = 1.0 - scene.a;
  vec3 view = viewPosition( vUv ), way = uTurnWorld * view;
  float far = length( way );
  vec3 dir = way / far;
  if ( gloss > 0.02 && depth < 0.99999 ) {
    float wide = 0.8 + 5.0 * ( 1.0 - gloss );
    vec4 hit = texture( tMirror, vUv ) * 2.0;
    hit += texture( tMirror, vUv + uHalf * wide * vec2( 1.0, 0.35 ) ) + texture( tMirror, vUv - uHalf * wide * vec2( 1.0, 0.35 ) );
    hit += texture( tMirror, vUv + uHalf * wide * vec2( -0.35, 1.0 ) ) + texture( tMirror, vUv - uHalf * wide * vec2( -0.35, 1.0 ) );
    hit /= 6.0;
    float fresnel = 0.04 + 0.96 * pow( 1.0 - clamp( - dir.y, 0.0, 1.0 ), 5.0 );
    float share = fresnel * gloss * uAmount;
    outColor.rgb = outColor.rgb * ( 1.0 - share * hit.a ) + hit.rgb * share;
  }
  // Haze that thins out with height, summed along the line of sight.
  float reach = depth < 0.99999 ? far : 900.0, fall = dir.y / 7.0;
  float thick = uDensity * exp( - max( uEye.y - uGround, 0.0 ) / 7.0 );
  float amount = thick * ( abs( fall * reach ) < 0.01 ? reach : ( 1.0 - exp( - clamp( fall * reach, -4.0, 60.0 ) ) ) / fall );
  float open = exp( - min( amount, 0.5 ) );
  vec2 s = uHalf * 1.5;
  float shaft = ( texture( tShafts, vUv + s ).r + texture( tShafts, vUv - s ).r + texture( tShafts, vUv + vec2( s.x, - s.y ) ).r + texture( tShafts, vUv + vec2( - s.x, s.y ) ).r ) * 0.25;
  outColor.rgb = mix( outColor.rgb, outColor.rgb * open + uMist * ( 1.0 - open ) + uSun * shaft, uAmount );
}`,u2=class{target=Sy(l);half=[Sy(l),Sy(l)];mirror=new Y(`mirror`,s2,{tScene:null,tDepth:null,uUnproject:new u,uProject:new u,uUp:new E,uTurn:0});shafts=new Y(`shafts`,c2,{tShadow:null,tDepth:null,uUnproject:new u,uWorld:new u,uShadow:new u,uSunward:new E,uDensity:0,uGround:0,uTurn:0});lay=new Y(`layers`,l2,{tScene:null,tMirror:null,tShafts:null,tDepth:null,uUnproject:new u,uTurnWorld:new ee,uEye:new E,uSun:new F,uMist:new F,uHalf:[0,0],uDensity:0,uGround:0,uAmount:1});turn=0;setSize(e,t){this.target.setSize(e,t);for(let n of this.half)n.setSize(Math.ceil(e/2),Math.ceil(t/2))}get screens(){return[this.mirror,this.shafts,this.lay]}rest(){[this.target,...this.half].forEach(e=>e.dispose())}render(e,t,n,r,i,a,o=1){this.turn=(this.turn+1)%16;let[s,c]=this.half,{sun:l}=i,u=this.mirror.uniforms;p2(u,n,r),u.tScene.value=t,u.uProject.value.copy(r.projectionMatrix),u.uUp.value.set(0,1,0).transformDirection(r.matrixWorldInverse),u.uTurn.value=this.turn,this.mirror.draw(e,s);let d=l.shadow.map?.depthTexture??null,f=this.shafts.uniforms;f.uSunward.value.copy(l.position).sub(l.target.position).normalize();let p=d!==null&&function(e,t,n,r){let i=Math.atan(Math.tan(e.fov*Math.PI/360)*Math.hypot(1,e.aspect))+.1,a=Math.max(0,e.getWorldDirection(f2).angleTo(t)-i),o=(1-.62**2)/(12.566*(1+.62**2-1.24*Math.cos(a))**1.5);return 70*r*o*Math.max(n.color.r,n.color.g,n.color.b)*n.intensity}(r,f.uSunward.value,l,i.density)*o>d2;p&&(p2(f,n,r),f.tShadow.value=d,f.uWorld.value.copy(r.matrixWorld),f.uShadow.value.copy(l.shadow.matrix),f.uDensity.value=i.density,f.uGround.value=i.ground,f.uTurn.value=this.turn,this.shafts.draw(e,c));let m=this.lay.uniforms;p2(m,n,r),m.tScene.value=t,m.tMirror.value=s.texture,m.tShafts.value=(p?c:s).texture,m.uTurnWorld.value.setFromMatrix4(r.matrixWorld),m.uEye.value.setFromMatrixPosition(r.matrixWorld),m.uSun.value.copy(l.color).multiplyScalar(p?l.intensity:0),m.uMist.value.copy(i.mist),m.uHalf.value=[1/s.width,1/s.height],m.uDensity.value=i.density,m.uGround.value=i.ground,m.uAmount.value=a,this.lay.draw(e,this.target)}dispose(){[this.target,...this.half].forEach(e=>e.dispose()),[this.mirror,this.shafts,this.lay].forEach(e=>e.dispose())}},d2=.0012,f2=new E;function p2(e,t,n){e.tDepth.value=t,e.uUnproject.value.copy(n.projectionMatrixInverse)}var m2=`
precision highp float;
attribute vec3 position;
attribute vec2 uv;
varying vec2 vUv;
void main() { vUv = uv; gl_Position = vec4( position.xy, 0.0, 1.0 ); }`,h2=(e,t)=>new y(e,t,{type:l,format:ot,minFilter:k,magFilter:k,wrapS:ie,wrapT:ie,depthBuffer:!1}),g2=class{patches=h2(24,14);levels=[h2(1,1),h2(1,1)];patch=new ut({name:`meter-patches`,uniforms:{tScene:{value:null}},vertexShader:m2,fragmentShader:`
precision highp float;
uniform sampler2D tScene;
varying vec2 vUv;
void main() {
  vec3 sum = vec3( 0.0 );
  for ( int i = 0; i < 4; i ++ ) for ( int j = 0; j < 4; j ++ ) {
    vec2 at = vUv + ( vec2( float( i ), float( j ) ) - 1.5 ) / ( 4.0 * vec2( 24.0, 14.0 ) );
    vec3 c = max( texture2D( tScene, at ).rgb, 0.0 );
    float light = dot( c, vec3( 0.2126, 0.7152, 0.0722 ) );
    sum += vec3( log2( clamp( light, 0.004, 1.6 ) ), clamp( 0.5 * log2( ( c.b + 0.004 ) / ( c.r + 0.004 ) ), -1.0, 1.0 ), min( light, 12.0 ) );
  }
  gl_FragColor = vec4( sum / 16.0, 1.0 );
}`,depthTest:!1,depthWrite:!1});average=new ut({name:`meter-average`,uniforms:{tPatches:{value:this.patches.texture},tLast:{value:null},uStep:{value:1}},vertexShader:m2,fragmentShader:`
precision highp float;
uniform sampler2D tPatches, tLast;
uniform float uStep;
void main() {
  vec2 sum = vec2( 0.0 );
  float weights = 0.0, top = 0.0;
  for ( int x = 0; x < 24; x ++ ) for ( int y = 0; y < 14; y ++ ) {
    vec2 at = ( vec2( float( x ), float( y ) ) + 0.5 ) / vec2( 24.0, 14.0 );
    vec2 d = ( at - vec2( 0.5, 0.42 ) ) * vec2( 1.5, 1.9 );
    float w = 0.12 + exp( - dot( d, d ) * 2.2 );
    vec3 patch_ = texture2D( tPatches, at ).rgb;
    sum += patch_.rg * w;
    top = max( top, patch_.b );
    weights += w;
  }
  vec3 now = vec3( sum / weights, top ), last = texture2D( tLast, vec2( 0.5 ) ).rgb;
  // One broken pixel must not blind the meter for ever.
  if ( ! ( abs( now.x ) + abs( now.y ) + abs( now.z ) < 60.0 ) ) now = vec3( -1.9, 0.0, 1.0 );
  if ( ! ( abs( last.x ) + abs( last.y ) + abs( last.z ) < 60.0 ) ) last = now;
  gl_FragColor = vec4( mix( last, now, uStep ), 1.0 );
}`,depthTest:!1,depthWrite:!1});quad=new at(this.patch);jump=!0;get texture(){return this.levels[0].texture}snap(){this.jump=!0}measure(e,t,n){this.levels.reverse(),this.patch.uniforms.tScene.value=t,this.quad.material=this.patch,e.setRenderTarget(this.patches),this.quad.render(e),this.average.uniforms.tLast.value=this.levels[1].texture,this.average.uniforms.uStep.value=this.jump?1:1-Math.exp(-n*1.6),this.jump=!1,this.quad.material=this.average,e.setRenderTarget(this.levels[0]),this.quad.render(e)}dispose(){this.patches.dispose(),this.levels.forEach(e=>e.dispose()),this.patch.dispose(),this.average.dispose(),this.quad.dispose()}},_2=1/170,v2=class{target=Sy(w);smear=new Y(`motion`,`
uniform sampler2D tPicture;
uniform highp sampler2D tDepth;
uniform mat4 uToWorld, uBefore;
uniform vec3 uPlayer;
uniform vec4 uMovers[ 6 ]; // place and half length
uniform vec3 uWays[ 6 ]; // metres in this frame
uniform float uShare;

vec3 place( vec2 uv ) {
  vec4 p = uToWorld * vec4( vec3( uv, textureLod( tDepth, uv, 0.0 ).x ) * 2.0 - 1.0, 1.0 );
  return p.xyz / p.w;
}
bool own( vec3 p ) {
  vec3 d = p - uPlayer;
  return dot( d.xz, d.xz ) < 0.45 && d.y > 0.04 && d.y < 2.1;
}

void main() {
  outColor = texture( tPicture, vUv );
  vec3 here = outColor.rgb;
  vec3 p = place( vUv );
  if ( own( p ) ) return;
  vec3 was = p;
  for ( int i = 0; i < 6; i ++ ) {
    vec3 d = p - uMovers[ i ].xyz;
    if ( dot( d.xz, d.xz ) < uMovers[ i ].w * uMovers[ i ].w && d.y > 0.12 && d.y < 3.6 ) { was -= uWays[ i ]; break; }
  }
  vec4 b = uBefore * vec4( was, 1.0 );
  if ( b.w <= 0.0 ) return;
  vec2 way = ( vUv - ( b.xy / b.w * 0.5 + 0.5 ) ) * uShare;
  way *= min( 1.0, 0.018 / max( length( way ), 1e-6 ) );
  vec2 size = vec2( textureSize( tPicture, 0 ) );
  if ( length( way * size ) < 1.0 ) return;
  float noise = fract( 52.9829189 * fract( dot( gl_FragCoord.xy, vec2( 0.06711056, 0.00583715 ) ) ) ) - 0.5;
  vec3 sum = here;
  float total = 1.0;
  for ( int i = 0; i < 9; i ++ ) {
    vec2 uv = vUv + way * ( ( float( i ) + 0.5 + noise ) / 9.0 - 0.5 );
    if ( own( place( uv ) ) ) continue;
    sum += texture( tPicture, uv ).rgb;
    total += 1.0;
  }
  outColor.rgb = sum / total;
}`,{tPicture:null,tDepth:null,uToWorld:new u,uBefore:new u,uPlayer:new E,uMovers:Array.from({length:6},()=>new c(0,-1e4,0,0)),uWays:Array.from({length:6},()=>new E),uShare:0});before=new u;here=new u;known=!1;setSize(e,t){this.target.setSize(e,t)}cut(){this.known=!1}render(e,t,n,r,i,a,o){let s=this.here.multiplyMatrices(r.projectionMatrix,r.matrixWorldInverse),c=this.known&&i>0,l=this.smear.uniforms;if(l.uBefore.value.copy(this.before),this.before.copy(s),this.known=!0,!c)return t;l.tPicture.value=t.texture,l.tDepth.value=n,l.uToWorld.value.copy(s).invert(),l.uPlayer.value.set(0,-1e4,0),a&&l.uPlayer.value.copy(a);let u=function(e,t){if(e.length===0)return[];let n=e=>Math.hypot(e.x-t.x,e.z-t.z);return e.filter(e=>e.v>.5&&n(e)<60).sort((e,t)=>n(e)-n(t)).slice(0,6)}(o,r.position),d=Math.min(1,_2/i);if(u.length===0&&function(e,t,n){let{elements:r}=e.projectionMatrix,i=0;for(let e of[1,1e3]){let a=r[14]/e-r[10];for(let[e,r]of[[0,0],[-1,-1],[1,-1],[-1,1],[1,1]]){if(y2.set(e,r,a,1).applyMatrix4(t),y2.divideScalar(y2.w).setW(1).applyMatrix4(n),y2.w<=0)return 1;i=Math.max(i,Math.hypot(y2.x/y2.w-e,y2.y/y2.w-r)/2)}}return i}(r,l.uToWorld.value,l.uBefore.value)*d*Math.max(t.width,t.height)<1)return t;for(let e=0;e<6;e++){let t=u[e];l.uMovers.value[e].set(t?.x??0,t?.y??-1e4,t?.z??0,t?t.length/2+.2:0),l.uWays.value[e].set(t?Math.sin(t.yaw)*t.v*i:0,0,t?Math.cos(t.yaw)*t.v*i:0)}return l.uShare.value=d,this.smear.draw(e,this.target),this.target}get screens(){return[this.smear]}rest(){this.target.dispose()}dispose(){this.target.dispose(),this.smear.dispose()}},y2=new c,b2=16,x2=.12,S2=9;function C2(e,t){let[n,r]=[1,0];for(let i=e;i>0;i=Math.floor(i/t))n/=t,r+=i%t*n;return r}var w2=`
uniform sampler2D tNow, tPast;
uniform highp sampler2D tDepth;
uniform mat4 uBack;
uniform vec2 uFrom, uTo, uShift;
uniform float uShare, uWindy;
#ifndef FAR
uniform mat4 uPlace; // from the picture into the world, around the camera
uniform vec4 uHeads[ PEOPLE ], uChests[ PEOPLE ]; // place, and radius
uniform mat4 uHeadBack[ PEOPLE ], uChestBack[ PEOPLE ];
uniform int uPeople;
#endif
uniform vec2 uLively;

vec3 split( vec3 c ) { return vec3( dot( c, vec3( 0.25, 0.5, 0.25 ) ), 0.5 * ( c.r - c.b ), dot( c, vec3( -0.25, 0.5, -0.25 ) ) ); }
vec3 join( vec3 c ) { float t = c.x - c.z; return vec3( t + c.y, c.x + c.z, t - c.y ); }

/** Reads the past picture without blurring it a little more in every frame (Catmull-Rom in five smooth reads). */
vec3 past( vec2 uv ) {
  vec2 at = uv * uTo, mid = floor( at - 0.5 ) + 0.5, f = at - mid;
  vec2 w0 = f * ( -0.5 + f * ( 1.0 - 0.5 * f ) ), w1 = 1.0 + f * f * ( -2.5 + 1.5 * f ), w2 = f * ( 0.5 + f * ( 2.0 - 1.5 * f ) ), w3 = f * f * ( -0.5 + 0.5 * f );
  vec2 w12 = w1 + w2, p0 = ( mid - 1.0 ) / uTo, p12 = ( mid + w2 / w12 ) / uTo, p3 = ( mid + 2.0 ) / uTo;
  vec4 sum = vec4( texture( tPast, vec2( p12.x, p0.y ) ).rgb, 1.0 ) * w12.x * w0.y + vec4( texture( tPast, vec2( p0.x, p12.y ) ).rgb, 1.0 ) * w0.x * w12.y
    + vec4( texture( tPast, p12 ).rgb, 1.0 ) * w12.x * w12.y + vec4( texture( tPast, vec2( p3.x, p12.y ) ).rgb, 1.0 ) * w3.x * w12.y + vec4( texture( tPast, vec2( p12.x, p3.y ) ).rgb, 1.0 ) * w12.x * w3.y;
  return max( sum.rgb / sum.a, 0.0 );
}

void main() {
  // The frame was drawn shifted by a part of a pixel. Its pixel centres lie beside those of the picture.
  vec2 at = ( vUv + uShift ) * uFrom, mid = floor( at );
  ivec2 last = ivec2( uFrom ) - 1;
  vec3 mean = vec3( 0.0 ), square = vec3( 0.0 ), now = vec3( 0.0 );
  float weight = 0.0, nearest = 1.0, closest = 0.0;
  for ( int y = -1; y <= 1; y ++ ) for ( int x = -1; x <= 1; x ++ ) {
    ivec2 p = clamp( ivec2( mid ) + ivec2( x, y ), ivec2( 0 ), last );
    vec3 c = split( texelFetch( tNow, p, 0 ).rgb );
    vec2 d = mid + vec2( x, y ) + 0.5 - at;
    float w = exp( -3.6 * dot( d, d ) );
    now += c * w;
    weight += w;
    closest = max( closest, w );
    mean += c;
    square += c * c;
    // The nearest thing decides the movement, so that an edge moves with what it belongs to.
    nearest = min( nearest, texelFetch( tDepth, p, 0 ).x );
  }
  now /= weight;
  mean /= 9.0;
  vec3 spread = sqrt( max( square / 9.0 - mean * mean, 0.0 ) );

  #ifdef FAR
    nearest = 1.0;
  #endif
  vec4 spot = vec4( vec3( vUv, nearest ) * 2.0 - 1.0, 1.0 ), before = uBack * spot;
  float mark = texelFetch( tNow, clamp( ivec2( mid ), ivec2( 0 ), last ), 0 ).a, own = 0.0;
  #ifndef FAR
  // People breathe, sway and walk. Each point of them was where their head or chest had it, or a face would be mixed with the place beside it.
  if ( uPeople > 0 ) {
    vec4 place = uPlace * spot;
    place /= place.w;
    for ( int i = 0; i < uPeople; i ++ ) {
      if ( distance( place.xyz, uHeads[ i ].xyz ) < uHeads[ i ].w ) { before = uHeadBack[ i ] * spot; own = 1.0; break; }
      vec3 d = place.xyz - uChests[ i ].xyz;
      if ( dot( d.xz, d.xz ) < uChests[ i ].w * uChests[ i ].w && abs( d.y + 0.4 ) < 1.0 ) { before = uChestBack[ i ] * spot; own = 0.5; break; }
    }
  }
  #endif
  vec2 uv = before.xy / before.w * 0.5 + 0.5;
  float inside = step( 0.0, min( min( uv.x, uv.y ), min( 1.0 - uv.x, 1.0 - uv.y ) ) ) * step( 0.0, before.w );
  vec3 old = split( past( uv ) );
  // What moved by itself has another colour than its surroundings now have. It is pulled to the edge of what is possible here.
  vec3 room = spread * 1.25 + 0.004, off = old - mean, far = abs( off ) / room;
  old = mean + off / max( 1.0, max( far.x, max( far.y, far.z ) ) );
  float share = max( uShare, 1.0 - inside );
  // Leaves move in the wind, and nothing says which way. Green with fine contrast in it trusts the past less, the more so the longer a
  // frame takes, or crowns would smear like paint. The 4 samples of a pixel keep them from flickering.
  share = max( share, uWindy * smoothstep( 0.02, 0.08, mean.z / ( mean.x + 0.05 ) ) * smoothstep( 0.012, 0.05, spread.x ) );
  // What a face does by itself, a blink or a word, must not drag. Of the people in a crowd nothing is known, so they gather less.
  if ( mark < 0.75 ) share = max( share, own > 0.75 ? uLively.x : uLively.y );
  // A pixel that no sample of this frame came close to trusts the past more. Only where the scene is drawn smaller than the picture.
  if ( share < 0.5 ) share *= mix( 0.45, 1.0, closest );
  // Single bright samples flicker less if they count less.
  float a = share / ( 1.0 + now.x ), b = ( 1.0 - share ) / ( 1.0 + old.x );
  outColor = vec4( join( ( now * a + old * b ) / ( a + b ) ), mark );
}`,T2=class{pictures=[Sy(l),Sy(l)];resolve=[this.step({}),this.step({FAR:1})];before=new u;plain=new u;shift=[0,0];past=new WeakMap;drawn=0;frames=0;phase=0;get target(){return this.pictures[0]}setSize(e,t){for(let n of this.pictures)n.setSize(e,t);this.cut()}cut(){this.frames=0}shake(e,t,n){this.plain.copy(e.projectionMatrix),this.phase=(this.phase+1)%b2;let[r,i]=this.frames===0?[0,0]:[C2(this.phase+1,2)-.5,C2(this.phase+1,3)-.5];this.shift[0]=r/t,this.shift[1]=i/n;let a=e.projectionMatrix.elements;a[8]-=2*this.shift[0],a[9]-=2*this.shift[1],e.projectionMatrixInverse.copy(e.projectionMatrix).invert()}steady(e){e.projectionMatrix.copy(this.plain),e.projectionMatrixInverse.copy(this.plain).invert()}render(e,t,n,r,i,a=0,o=[],s=1/60){this.pictures.reverse();let[c,l]=this.pictures,d=new u().multiplyMatrices(r.projectionMatrix,r.matrixWorldInverse);this.frames===0&&this.before.copy(d);let f=this.resolve[+!!i],p=f.uniforms;p.tNow.value=t.texture,p.tPast.value=l.texture,p.tDepth.value=n,p.uBack.value.copy(d).invert().premultiply(this.before),p.uFrom.value=[t.width,t.height],p.uTo.value=[c.width,c.height],p.uShift.value=this.shift,p.uShare.value=Math.max(x2,1/(this.frames+1)),p.uLively.value[0]=1-Math.exp(-9*s),p.uLively.value[1]=1-Math.exp(-22*s),i||this.follow(p,d,r,o),p.uWindy.value=i?0:1-Math.exp(-11*a),f.draw(e,c),this.before.copy(d),this.frames++}follow(e,t,n,r){this.drawn++;let i=t.clone().invert(),a=n.position;e.uPlace.value.makeTranslation(-a.x,-a.y,-a.z).multiply(i);let o=new E,s=0,c=new u,l=(e,t)=>{let n=this.past.get(e),r=n!==void 0&&n.drawn===this.drawn-1;return r?c.copy(e.matrixWorld).invert().premultiply(n.at):c.identity(),t.copy(i).premultiply(c).premultiply(this.before),n?(n.at.copy(e.matrixWorld),n.drawn=this.drawn):this.past.set(e,{at:e.matrixWorld.clone(),drawn:this.drawn}),r},d=r.map(e=>({p:e,range:o.setFromMatrixPosition(e.head.matrixWorld).distanceTo(a)})).filter(({range:e})=>e<S2).sort((e,t)=>e.range-t.range).slice(0,6);for(let{p:t}of d){let[n,r]=[l(t.head,e.uHeadBack.value[s]),l(t.chest,e.uChestBack.value[s])];n&&r&&(o.set(0,0,0).setFromMatrixPosition(t.head.matrixWorld).sub(a),e.uHeads.value[s].set(o.x,o.y+.08,o.z,.2),o.setFromMatrixPosition(t.chest.matrixWorld).sub(a),e.uChests.value[s].set(o.x,o.y,o.z,.42),s++)}e.uPeople.value=s}get screens(){return this.resolve}rest(){this.pictures.forEach(e=>e.dispose())}dispose(){this.pictures.forEach(e=>e.dispose()),this.resolve.forEach(e=>e.dispose())}step(e){let t=e=>Array.from({length:6},e);return new Y(`temporal`,w2,{tNow:null,tPast:null,tDepth:null,uBack:new u,uFrom:[1,1],uTo:[1,1],uShift:[0,0],uShare:1,uWindy:0,uLively:[.15,.3],uPlace:new u,uPeople:0,uHeads:t(()=>new c),uChests:t(()=>new c),uHeadBack:t(()=>new u),uChestBack:t(()=>new u)},{...e,PEOPLE:6})}};function E2(e){let t=new ce({canvas:e,antialias:!1,depth:!1,stencil:!1,powerPreference:`high-performance`});return t.debug.checkShaderErrors=!1,t}function e4(e){let t=e.getContext(),n=t.getExtension(`WEBGL_debug_renderer_info`);return String(t.getParameter(n?n.UNMASKED_RENDERER_WEBGL:t.RENDERER)??``)}var t4=5,n4=1.5,r4=class{renderer;scene;camera;parts=null;view=null;kept={};settings=null;stillGrain=!1;scale=1;width=1;height=1;last=0;wind=0;used=null;air=null;moving={player:null,vehicles:[],people:[]};constructor(e,t,n){this.renderer=e,this.scene=t,this.camera=n,this.renderer.outputColorSpace=d,this.renderer.toneMapping=0,this.renderer.shadowMap.enabled=!0,this.renderer.shadowMap.type=1,this.renderer.info.autoReset=!1}get drawnHeight(){return this.parts?.view.height??1}configure(e,t){let n=this.settings===e;this.settings=e,this.scale=t,n||(this.parts=this.build(e)),this.applySize()}async prepare(e){let{kept:t}=this,n=new b,r=e=>e.forEach(e=>n.add(e.mesh()));e.ao&&!t.occlusion&&(r((t.occlusion=new a2).screens),r([(t.grade??=new i2).withContact])),e.layers&&!t.layers&&r((t.layers=new u2).screens),e.bloom&&!t.temporal&&r((t.temporal=new T2).screens),e.bloom&&!t.motion&&r((t.motion=new v2).screens),n.children.length>0&&await this.renderer.compileAsync(n,this.camera)}resize(e,t){this.width=Math.max(1,e),this.height=Math.max(1,t),this.applySize()}render(e,t,n=0,r=0){let{parts:i,renderer:a,camera:o}=this;if(!i)return;let s=performance.now(),c=Math.min(.1,(s-this.last)/1e3);this.last=s,this.used=this.used===null?r:this.used+(r-this.used)*(1-Math.exp(-c*n4)),e*=2**(t4*(1-t)*(this.used-r));let l=na.uWindTime.value,u=Math.min(.2,Math.max(0,l-this.wind))*na.uWindStrength.value;this.wind=l,a.info.reset(),o.updateMatrixWorld(),i.temporal?.shake(o,i.view.width,i.view.height),a.setRenderTarget(i.view),a.render(this.scene,o);let d=i.occlusion&&i.view.depthTexture&&n<.5?i.occlusion:null;d&&d.render(a,i.view.depthTexture,o,this.settings?.layers??!1);let f=i.view.texture;i.layers&&i.view.depthTexture&&this.air&&n<.99&&(i.layers.render(a,f,i.view.depthTexture,o,this.air,1-n,e),f=i.layers.target.texture),i.glare.render(a,f,i.view.width,i.view.height),i.areas.render(a,i.glare.small),i.meter.measure(a,i.glare.small,c),i.grade.render(a,i.picture,{scene:f,meter:i.meter.texture,glare:i.glare.texture,areas:i.areas.texture},e,t,d&&{texture:d.texture,depth:i.view.depthTexture,size:d.size,range:[o.near,o.far],strength:.95,pixel:2/(o.projectionMatrix.elements[5]*i.view.height)}),i.temporal&&i.view.depthTexture&&(i.temporal.steady(o),i.temporal.render(a,i.picture,i.view.depthTexture,o,n>=.5,u,this.moving.people,c));let p=i.temporal?.target??i.picture;i.motion&&i.view.depthTexture&&(n>0||this.stillGrain?i.motion.cut():p=i.motion.render(a,p,i.view.depthTexture,o,c,this.moving.player,this.moving.vehicles)),i.finish.render(a,p,i.large,c,i.temporal!==null)}get size(){let{width:e,height:t}=this.renderer.domElement,n=[this.view?.width??0,this.view?.height??0];return{canvas:[e,t],scene:n,bytes:this.settings?r_(e*t,n[0]*n[1],this.settings):0}}cut(){this.used=null,this.parts?.meter.snap(),this.parts?.temporal?.cut(),this.parts?.motion?.cut()}calm(e){this.stillGrain=e,this.parts&&(this.parts.finish.still=e)}dispose(){this.release(),this.renderer.dispose()}build(e){let{kept:t}=this;this.view?.depthTexture?.dispose(),this.view?.dispose();let n=e.bloom?t.temporal??=new T2:null,r=e.ao||n!==null,a=new y(1,1,{type:l,samples:4,generateMipmaps:!1,resolveDepthBuffer:r});r&&(a.depthTexture=new s(1,1,i)),this.view=a,n||t.temporal?.rest(),n||t.motion?.rest(),e.ao||t.occlusion?.rest(),e.layers||t.layers?.rest();let o=t.finish??=new Ey;o.still=this.stillGrain;let c={view:a,picture:t.picture??=Sy(w),large:t.large??=Sy(w),occlusion:e.ao?t.occlusion??=new a2:null,glare:t.glare??=new t2,areas:t.areas??=new Ty,meter:t.meter??=new g2,grade:t.grade??=new i2,temporal:n,layers:e.layers?t.layers??=new u2:null,motion:n?t.motion??=new v2:null,finish:o};return n?.cut(),c.motion?.cut(),c}applySize(){let{settings:e,parts:t}=this;if(!e)return;let{screen:n,share:r}=function(e,t,n,r,i,a){let o=n_[a],s=Math.max(1,e*t),c=Math.min(n||1,2,Math.sqrt(o.canvas/s)),l=Math.min(1,r/c)*i;return{screen:c,share:Math.min(l,Math.sqrt(o.scene/(s*c*c)))}}(this.width,this.height,window.devicePixelRatio,e.pixelRatio,this.scale,T_()?`phone`:G()?`tablet`:`computer`);if(this.renderer.setPixelRatio(n),this.renderer.setSize(this.width,this.height,!1),!t)return;let{width:i,height:a}=this.renderer.domElement,[o,s]=[i,a].map(e=>Math.max(1,Math.round(e*r)));t.view.setSize(o,s),t.picture.setSize(o,s),t.large.setSize(i,a),t.temporal?.setSize(i,a),t.motion?.setSize(i,a),t.layers?.setSize(o,s),t.occlusion?.setSize(o,s),t.glare.setSize(o,s),t.areas.setSize(o,s)}release(){for(let e of Object.values(this.kept))e?.dispose();this.view?.depthTexture?.dispose(),this.view?.dispose(),this.kept={},this.view=null,this.parts=null}};async function i4(e,t,{wrap:n=!1,grey:r=!1,halve:i=0}={}){let a;try{let t={premultiplyAlpha:`none`,colorSpaceConversion:`none`};if(a=await createImageBitmap(new Blob([e]),t),i>0&&a.width>1024){let e=a;a=await createImageBitmap(e,{...t,resizeWidth:e.width>>i,resizeHeight:e.height>>i,resizeQuality:`medium`}),e.close()}}catch{let e=t.split(`/`).pop()??t;throw new H(e,`The file ${e} is not a picture this browser can read.`)}let o=new yt(a);return o.flipY=!1,o.colorSpace=``,o.wrapS=n?pt:ie,o.wrapT=ie,o.magFilter=ct,o.minFilter=O,r&&(o.format=fe),o.needsUpdate=!0,o}var a4=`
varying vec3 vDirection;
void main() {
  vDirection = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
}`,o4=`
#include <common>
uniform sampler2D uAround, uFront;
uniform mat3 uToFront;
uniform vec2 uTan;
uniform float uK, uOpacity;
varying vec3 vDirection;
void main() {
  vec3 d = normalize( vDirection );
  vec2 uv = vec2( atan( d.x, - d.z ) * RECIPROCAL_PI2, 0.5 - asin( clamp( d.y, -1.0, 1.0 ) ) * RECIPROCAL_PI );
  vec2 dx = dFdx( uv ), dy = dFdy( uv );
  dx.x -= floor( dx.x + 0.5 ); dy.x -= floor( dy.x + 0.5 );
  vec3 c = textureGrad( uAround, uv, dx, dy ).rgb;

  vec3 p = uToFront * d;
  vec2 q = p.xy / max( - p.z, 1e-3 ) / uTan;
  vec2 fuv = vec2( 0.5 + 0.5 * q.x, 0.5 - 0.5 * q.y );
  vec3 front = textureGrad( uFront, fuv, dFdx( fuv ), dFdy( fuv ) ).rgb;
  float inside = p.z < 0.0 ? 1.0 - smoothstep( 0.9, 0.995, max( abs( q.x ), abs( q.y ) ) ) : 0.0;
  c = pow( mix( c, front, inside ), vec3( 2.2 ) );

  gl_FragColor = vec4( - log( 1.0 - min( c, vec3( 0.996 ) ) ) / uK, uOpacity );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`,s4=class{base;mesh;cache=new Map;wanted=null;shown=null;level=0;constructor(e){this.base=e;let t=new gt({name:`still`,side:1,transparent:!0,depthTest:!1,depthWrite:!1,fog:!1,vertexShader:a4,fragmentShader:o4,uniforms:{uAround:{value:null},uFront:{value:null},uToFront:{value:new ee},uTan:{value:new wt(1,1)},uK:{value:1},uOpacity:{value:0}}});this.mesh=new m(new vt(5,64,32),t),this.mesh.frustumCulled=!1,this.mesh.renderOrder=1e3,this.mesh.visible=!1,this.mesh.name=`still`}get opacity(){return this.level}preload(e){let t=Promise.all([this.load(e.around,!0),this.load(e.front,!1)]);return t.catch(()=>void 0),t}show(e,t){this.wanted=e;let n=new ee().setFromMatrix4(new u().makeRotationFromQuaternion(t)).transpose();this.preload(e).then(([t,r])=>{if(this.wanted!==e)return;this.shown=e;let i=this.mesh.material.uniforms;i.uAround.value=t,i.uFront.value=r,i.uToFront.value.copy(n),i.uTan.value.set(...e.tan),i.uK.value=e.k},()=>{this.wanted===e&&(this.wanted=null)})}hide(){this.wanted=null}update(e,t){let n=this.wanted!==null&&this.shown===this.wanted;this.level=Math.min(1,Math.max(0,this.level+(n?e/1.1:-e/.4))),this.mesh.visible=this.level>0,this.mesh.position.copy(t),this.mesh.material.uniforms.uOpacity.value=this.level*this.level*(3-2*this.level)}dispose(){for(let e of this.cache.values())e.then(e=>e.dispose(),()=>void 0);this.mesh.geometry.dispose(),this.mesh.material.dispose()}load(e,t){let n=this.cache.get(e);if(n)return n;let r=fetch(this.base+e).then(async n=>{if(!n.ok)throw Error(`${e}: ${n.status}`);let r=await i4(await n.arrayBuffer(),e,{wrap:t});return r.anisotropy=4,r});this.cache.set(e,r),r.catch(()=>this.cache.delete(e));for(let e of[...this.cache.keys()].slice(0,Math.max(0,this.cache.size-6)))[this.shown,this.wanted].some(t=>t&&(t.around===e||t.front===e))||(this.cache.get(e)?.then(e=>e.dispose(),()=>void 0),this.cache.delete(e));return r}},c4=new p,l4={0:1,1:0,2:2},u4=new nt({visible:!1}),d4=class{renderer;camera;scene;carrier=new m(void 0,u4);stage=new ht;target=new y(1,1,{depthBuffer:!1});constructor(e,t,n){this.renderer=e,this.camera=t,this.scene=n,this.carrier.frustumCulled=!1,this.stage.add(this.carrier),this.stage.matrixWorldAutoUpdate=!1}async warm(e,t=[]){let n=this.renderer.properties,r=[];e.traverse(e=>{I(e)&&r.push(e)});let i=new Set,a=new Set;for(let e of r){let t=m4(e),r=(e.layers.isEnabled(1)||e.layers.isEnabled(3))&&!e.isSkinnedMesh;for(let o of[r?null:e.material,f4(e)]){if(!o)continue;let r=`${t}|${(Array.isArray(o)?o:[o]).map(e=>e.uuid).join()}${o===e.material?``:p4(o)}`;if(!a.has(r)){a.add(r),await Ci.rest(),this.build(e,o);for(let e of Array.isArray(o)?o:[o]){let{currentProgram:t}=n.get(e);t&&i.add(t)}}}}for(let e of i){for(;!e.isReady()&&!this.renderer.getContext().isContextLost();)await new Promise(e=>window.setTimeout(e,20));await Ci.rest(),e.getUniforms(),e.getAttributes()}let o=new Set(t);for(let e of r)for(let t of L(e))for(let e of Object.values(t))e instanceof yt&&o.add(e);for(let e of o)e.version===0||n.get(e).__version===e.version||e.isRenderTargetTexture||(await Ci.next(),this.renderer.initTexture(e));for(let e of new Set(r.map(e=>e.geometry)))await Ci.rest(),this.handOver(e)}dispose(){this.target.dispose()}build(e,t){let n=e.material,{children:r}=e,{fog:i}=this.scene;t!==n&&(this.scene.fog=null),e.material=t,e.children=[];try{this.renderer.compile(e,this.camera,this.scene)}finally{e.material=n,e.children=r,this.scene.fog=i}}handOver(e){let t=this.renderer.getRenderTarget(),{autoUpdate:n,needsUpdate:r}=this.renderer.shadowMap,{sortObjects:i}=this.renderer;this.renderer.sortObjects=!1,this.renderer.shadowMap.autoUpdate=this.renderer.shadowMap.needsUpdate=!1,this.carrier.geometry=e,this.renderer.setRenderTarget(this.target),this.renderer.render(this.stage,this.camera),this.renderer.setRenderTarget(t),this.renderer.sortObjects=i,Object.assign(this.renderer.shadowMap,{autoUpdate:n,needsUpdate:r})}};function f4(e){if(!e.castShadow||Array.isArray(e.material))return null;let{side:t,shadowSide:n,map:r,alphaMap:i,alphaTest:a,alphaToCoverage:o}=e.material,s=e.customDepthMaterial??c4;return Object.assign(s,{side:n??l4[t],map:r,alphaMap:i,alphaTest:o?.5:a})}var p4=({side:e,map:t,alphaMap:n,alphaTest:r})=>[e,t!==null,n!==null,r>0].join();function m4(e){let{isBatchedMesh:t,isInstancedMesh:n,isSkinnedMesh:r,instanceColor:i}=e;return[t,n,r,!!i,e.receiveShadow,...Object.keys(e.geometry.attributes).sort()].join()}var h4=3.2,g4=e=>{let t=`${e.subtitle} ${e.body}`.trim().split(/\s+/).length;return Math.max(8,4+t/h4)},_4=class{stops;events;index=0;paused=!1;travelling=!1;dwell=0;dwellTotal=1;constructor(e,t){this.stops=e,this.events=t}get stop(){return this.stops[this.index]}get isFirst(){return this.index===0}get isLast(){return this.index===this.stops.length-1}get progress(){return this.travelling?0:1-Math.max(0,this.dwell)/this.dwellTotal}start(e=0){this.paused=!1,this.go(e)}go(e){e<0||e>=this.stops.length||(this.index=e,this.travelling=!0,this.dwellTotal=this.dwell=g4(this.stop),this.events.onTravel(e),this.events.onChange())}next(){this.isLast?this.events.onEnd():this.go(this.index+1)}previous(){this.go(this.index-1)}linger(e){!this.travelling&&this.dwell>0&&(this.dwell=Math.max(this.dwell,Math.min(e,this.dwellTotal)))}togglePause(){this.paused=!this.paused,this.events.onChange()}arrived(){this.travelling=!1,this.events.onChange()}update(e){this.paused||this.travelling||this.dwell<=0||(this.dwell-=e,this.dwell<=0&&!this.isLast&&this.next())}},v4={33776:4,33777:4,33778:8,33779:8,35840:4,35842:4,36196:4,37492:4,37496:8,37488:4,37490:8,37808:8,36492:8,36494:8,36283:4,36285:8},y4={1028:8,1030:16},b4=1016,x4=1015;function S4(e){let{width:t=0,height:n=0,depth:r=1}=e.image??{},i=v4[e.format]??(y4[e.format]??32)*(e.type===b4?2:e.type===x4?4:1);return t*n*r*i/8*(e.generateMipmaps||e.mipmaps.length>1?4/3:1)}var C4=class{span;frames=[];constructor(e=3e3){this.span=e}add(e,t,n){for(this.frames.push({at:e,took:t,work:n});this.frames.length>1&&e-this.frames[0].at>this.span;)this.frames.shift()}get read(){let e=this.frames.length;if(e===0)return{fps:0,median:0,slowest:0,work:0};let t=this.frames.map(e=>e.took).sort((e,t)=>e-t),n=this.frames.map(e=>e.work).sort((e,t)=>e-t);return{fps:1e3*e/t.reduce((e,t)=>e+t,0),median:t[e>>1],slowest:t[e-1],work:n[e>>1]}}},w4=class{renderer;sync=null;since=0;ms=0;constructor(e){this.renderer=e}look(e){let t=this.renderer.getContext();if(this.sync){if(t.clientWaitSync(this.sync,0,0)===t.TIMEOUT_EXPIRED)return;t.deleteSync(this.sync),this.sync=null,this.ms+=(e-this.since-this.ms)*.2}this.sync=t.fenceSync(t.SYNC_GPU_COMMANDS_COMPLETE,0),this.since=e}},T4=({level:e,scale:t,bridge:n})=>`${e}${n?`+`:``}${t<1?` ${Math.round(t*100)}%`:``}`,E4=1048576,e3=500,t3=5e3,n3=class{renderer;scene;chip;facts;element=K(`pre`,{class:`stats`,"aria-hidden":`true`});pace=new C4;behind;changes=[];start=performance.now();last=``;shown=0;counted=-5e3;memory={pictures:0,shapes:0};constructor(e,t,n,r){this.renderer=e,this.scene=t,this.chip=n,this.facts=r,this.behind=new w4(e)}frame(e,t){let n=performance.now();if(this.pace.add(e,t,n-e),this.behind.look(n),n-this.shown<e3)return;this.shown=n;let r=this.facts(),i=T4(r.tuning),a=Math.round((n-this.start)/1e3);i!==this.last&&this.changes.push(`${i} at ${a} s`),this.last=i,n-this.counted>t3&&(this.counted=n,this.memory=function(e){let t=new Set,[n,r]=[0,0],i=e=>{if(!e)return;let n=`data`in e?e.data:e;t.has(n)||(t.add(n),r+=n.count*(`stride`in n?n.stride:n.itemSize)*n.array.BYTES_PER_ELEMENT)};return e.traverse(e=>{let{geometry:r,isMesh:a}=e;if(a&&r){[r.index,...Object.values(r.attributes)].forEach(i);for(let r of L(e))if(!t.has(r)){t.add(r);for(let e of Object.values(r)){let r=e;r?.isTexture!==!0||t.has(r.source)||(t.add(r.source),n+=S4(r))}}}}),{pictures:n,shapes:r}}(this.scene));let{fps:o,median:s,slowest:c,work:l}=this.pace.read,{pictures:u,shapes:d}=this.memory,{calls:f,triangles:p}=this.renderer.info.render,{canvas:m,scene:h,bytes:g}=r.size;this.element.textContent=[`${o.toFixed(0)} fps  frame ${s.toFixed(1)} ms, slowest ${c.toFixed(0)}`,`page ${l.toFixed(1)} ms  graphics behind ${this.behind.ms.toFixed(0)} ms`,`quality ${i} (${r.automatic?`automatic`:`fixed`})${r.loading?`, loading`:``}`,`drawn ${h.join(`x`)} on ${m.join(`x`)}, screen ${window.innerWidth}x${window.innerHeight} @${window.devicePixelRatio}`,`memory ~${Math.round((u+d+g)/E4)} MB: pictures ${Math.round(u/E4)}, shapes ${Math.round(d/E4)}, screen ${Math.round(g/E4)}`,`${f} calls, ${(p/1e6).toFixed(2)}M triangles`,`${this.chip.slice(0,44)}`,`${r.place}  ${a} s${r.broken>0?`  broke off ${r.broken}x`:``}`,`was ${this.changes.slice(-4).join(`, `)}`].join(`
`)}},r3=260,i3=class{element=K(`div`,{class:`curtain`,"aria-hidden":`true`});token=0;async through(e){let t=++this.token;if(this.element.classList.add(`is-closed`),await a3(r3),t!==this.token)return;let n=e();n&&(this.element.textContent=`Loading this room`,await n,this.element.textContent=``),await a3(90),t===this.token&&this.element.classList.remove(`is-closed`)}cancel(){this.token++,this.element.classList.remove(`is-closed`)}},a3=e=>new Promise(t=>window.setTimeout(t,e)),X={lawn:`#0e4531`,green:`#1b5a41`,road:`#5f8571`,walk:`#8fb09d`,lot:`#4b715e`,path:`#7fa48f`,building:`#e9efe9`,edge:`#0a3a29`,ink:`#0a3a29`,white:`#ffffff`,red:`#d4212f`},o3=class{map;stops;radius;canvas=document.createElement(`canvas`);scale=1;offsetX=0;offsetY=0;size=0;height=0;constructor(e,t,n=null){this.map=e,this.stops=t,this.radius=n}get aspect(){let[e,t,n,r]=this.map.bounds;return(n-e)/(r-t)}draw(e){let t=this.canvas.clientWidth,n=this.canvas.clientHeight;if(t===0||n===0)return;let r=Math.min(3,window.devicePixelRatio||1),i=Math.round(t*r),a=Math.round(n*r);(this.canvas.width!==i||this.canvas.height!==a)&&(this.canvas.width=i,this.canvas.height=a),this.size=t,this.height=n,this.fit(e);let o=this.canvas.getContext(`2d`);o&&(o.setTransform(r,0,0,r,0,0),o.fillStyle=X.lawn,o.fillRect(0,0,t,n),this.drawAreas(o),this.drawPaths(o),this.drawBuildings(o),this.drawStops(o,e),this.drawPlayer(o,e))}stopAt(e,t,n=16){let r=null,i=n;for(let n of this.stops){let[a,o]=this.toPixels(n.position[0],n.position[2]),s=Math.hypot(a-e,o-t);s<i&&(i=s,r=n)}return r}fit(e){if(this.radius!==null){this.scale=Math.min(this.size,this.height)/(this.radius*2),this.offsetX=this.size/2-e.x*this.scale,this.offsetY=this.height/2-e.z*this.scale;return}let[t,n,r,i]=this.map.bounds;this.scale=Math.min(this.size/(r-t),this.height/(i-n)),this.offsetX=(this.size-(t+r)*this.scale)/2,this.offsetY=(this.height-(n+i)*this.scale)/2}toPixels(e,t){return[e*this.scale+this.offsetX,t*this.scale+this.offsetY]}drawAreas(e){let t={lawn:X.green,road:X.road,walk:X.walk,lot:X.lot};for(let{kind:n,polygon:r,holes:i}of this.map.areas){e.fillStyle=t[n],e.beginPath();for(let t of[r,...i])t.forEach(([t,n],r)=>{let[i,a]=this.toPixels(t,n);r===0?e.moveTo(i,a):e.lineTo(i,a)}),e.closePath();e.fill(`evenodd`)}}drawPaths(e){e.strokeStyle=X.path,e.lineWidth=Math.max(1.6,5*this.scale),e.lineCap=e.lineJoin=`round`;for(let t of this.map.paths)e.beginPath(),t.forEach(([t,n],r)=>{let[i,a]=this.toPixels(t,n);r===0?e.moveTo(i,a):e.lineTo(i,a)}),e.stroke()}drawBuildings(e){e.fillStyle=X.building,e.strokeStyle=X.edge,e.lineWidth=1;for(let{polygon:t}of this.map.buildings)e.beginPath(),t.forEach(([t,n],r)=>{let[i,a]=this.toPixels(t,n);r===0?e.moveTo(i,a):e.lineTo(i,a)}),e.closePath(),e.fill(),e.stroke()}drawStops(e,t){let n=this.radius===null,r=n?11:5;e.textAlign=`center`,e.textBaseline=`middle`,e.font=`700 12px "Overpass Variable", sans-serif`,this.stops.forEach((i,a)=>{let[o,s]=this.toPixels(i.position[0],i.position[2]);if(!(o>r&&s>r&&o<this.size-r&&s<this.height-r)){if(n||i.id!==t.active)return;o=Math.min(this.size-r-3,Math.max(r+3,o)),s=Math.min(this.height-r-3,Math.max(r+3,s))}let c=t.discovered.has(i.id);e.beginPath(),e.arc(o,s,r,0,Math.PI*2),e.fillStyle=c?X.white:X.ink,e.fill(),e.lineWidth=2,e.strokeStyle=c?X.ink:X.white,e.stroke(),n&&(e.fillStyle=c?X.ink:X.white,e.fillText(String(a+1),o,s+1.5))})}drawPlayer(e,t){let[n,r]=this.toPixels(t.x,t.z);e.save(),e.translate(n,r),e.rotate(Math.PI-t.yaw),e.beginPath(),e.moveTo(0,-10),e.lineTo(7,7.5),e.lineTo(0,4),e.lineTo(-7,7.5),e.closePath(),e.lineJoin=`round`,e.lineWidth=4,e.strokeStyle=X.white,e.stroke(),e.fillStyle=X.red,e.fill(),e.restore()}},s3=class{element;constructor(e,t,n){this.element=K(`dialog`,{class:`sheet ${t}`,"aria-label":e},K(`header`,{},K(`h2`,{},e),w1(`close`,`Close`,()=>this.element.close(),`Esc`))),this.element.addEventListener(`close`,()=>n()),this.element.addEventListener(`click`,e=>{e.target===this.element&&this.element.close()}),this.notify=n}notify;get isOpen(){return this.element.open}open(){this.element.open||(this.element.showModal(),this.notify())}close(){this.element.open&&this.element.close()}},c3=class extends s3{state;view;count=K(`p`,{class:`found`});items=new Map;constructor(e,t,n,r){super(`Campus map`,`map-sheet`,r),this.state=t,this.view=new o3(e.map,e.stops);let{canvas:i}=this.view;i.className=`campus-map`,i.style.aspectRatio=String(this.view.aspect),i.setAttribute(`aria-hidden`,`true`);let a=e=>{this.close(),n.onTravel(e)};i.addEventListener(`click`,e=>{let t=this.view.stopAt(e.offsetX,e.offsetY,22);t&&a(t)}),i.addEventListener(`pointermove`,e=>{i.style.cursor=this.view.stopAt(e.offsetX,e.offsetY,22)?`pointer`:``});let o=K(`ol`,{class:`stop-list`},...e.stops.map((e,t)=>{let n=K(`button`,{type:`button`,onClick:()=>a(e)},K(`span`,{class:`stop-number`},String(t+1)),K(`span`,{class:`stop-name`},e.title),K(`span`,{class:`stop-found`},C1(`check`),K(`span`,{class:`visually-hidden`},`Visited`)));return this.items.set(e.id,n),K(`li`,{},n)}));this.element.append(K(`div`,{class:`map-body`},K(`div`,{class:`map-frame`},i),K(`div`,{class:`map-side`},K(`p`,{class:`map-help`},`Choose a stop to go straight there.`),K(`p`,{class:`map-credit`},K(`a`,{href:`https://www.openstreetmap.org/copyright`,target:`_blank`,rel:`noopener`},`© OpenStreetMap contributors`)),o,K(`footer`,{},this.count,K(`button`,{type:`button`,class:`button`,onClick:()=>{this.close(),n.onTour()}},`Start guided tour`)))))}open(){super.open(),this.refresh(),requestAnimationFrame(()=>this.refresh())}refresh(){if(!this.element.open)return;let e=this.state(),t=0;for(let[n,r]of this.items){let i=e.discovered.has(n);i&&t++,r.classList.toggle(`is-found`,i)}this.count.textContent=`${t} of ${this.items.size} visited`,this.view.draw(e)}};function l3(e,t,n,r){let i=K(`input`,{type:`checkbox`,onChange:()=>{o.disabled=!i.checked,n?.(i.checked)}}),a=()=>{o.style.setProperty(`--at`,`${(Number(o.value)-5)/95*100}%`),o.setAttribute(`aria-valuetext`,`${o.value} percent`)},o=K(`input`,{type:`range`,min:5,max:100,step:5,"aria-label":t,onInput:()=>{a(),r?.(Number(o.value)/100)}});return{element:K(`div`,{class:`sound-field`},K(`label`,{class:`check`},i,K(`span`,{},e)),K(`div`,{class:`volume`},C1(`quiet`),o,C1(`loud`))),set:(e,t)=>{i.checked=e,o.disabled=!e,o.value=String(Math.round(t*100)),a()}}}var u3=class extends s3{time;ground;quality;run;lock;speed;sound;music;qualityNote=K(`p`,{class:`field-note`});constructor(e,t){super(`Settings`,`settings-sheet`,t),this.time=T1(`time`,`Time of day`,[{value:`morning`,label:`Morning`},{value:`golden`,label:`Golden hour`},{value:`night`,label:`Night`}],e.onTime),this.ground=T1(`ground`,`Weather`,[{value:`dry`,label:`Dry`},{value:`wet`,label:`After rain`},{value:`rain`,label:`Raining`}],t=>e.onGround?.(t)),this.quality=T1(`quality`,`Picture quality`,[{value:`auto`,label:`Automatic`},{value:`low`,label:`Low`},{value:`medium`,label:`Medium`},{value:`high`,label:`High`}],e.onQuality),this.run=K(`input`,{type:`checkbox`,onChange:()=>e.onAlwaysRun(this.run.checked)}),this.lock=K(`input`,{type:`checkbox`,onChange:()=>e.onPointerLock(this.lock.checked)}),this.speed=K(`input`,{type:`checkbox`,onChange:()=>e.onSpeed?.(this.speed.checked)}),this.sound=l3(`Sound`,`Volume`,e.onSound,e.onVolume),this.music=l3(`Music`,`Music volume`,e.onMusic,e.onMusicVolume),this.element.append(K(`div`,{class:`sheet-body`},this.time.element,e.onGround!==void 0&&this.ground.element,this.quality.element,this.qualityNote,e.onSound!==void 0&&this.sound.element,e.onMusic!==void 0&&this.music.element,K(`label`,{class:`check`},this.run,K(`span`,{},`Always run`,K(`small`,{},`Hold Shift to walk instead`))),K(`label`,{class:`check mouse-only`},this.lock,K(`span`,{},`Look without dragging`,K(`small`,{},`Click the view to capture the mouse, Esc to release it`))),e.onSpeed!==void 0&&K(`label`,{class:`check`},this.speed,K(`span`,{},`Show speed`,K(`small`,{},`Numbers in the corner, for a picture of the screen when something runs badly`))),K(`button`,{type:`button`,class:`button`,onClick:()=>{this.close(),e.onChangeCharacter()}},`Change character`)))}set(e,t){this.time.set(e.time),this.ground.set(e.ground??`dry`),this.quality.set(e.quality),this.run.checked=e.alwaysRun,this.lock.checked=e.pointerLock,this.speed.checked=e.speed??!1,this.sound.set(e.sound??!0,e.volume??.6),this.music.set(e.music??!0,e.musicVolume??.4),this.qualityNote.textContent=e.quality===`auto`?`Now using ${t}, based on how fast your device draws.`:``,this.qualityNote.hidden=e.quality!==`auto`}},d3=class extends s3{source;video=K(`video`,{class:`film`,controls:!0,playsinline:!0,preload:`none`});constructor(e,t){super(`Film`,`film-sheet`,t),this.source=e,this.element.append(this.video),this.element.addEventListener(`close`,()=>this.video.pause())}open(){this.video.src||(this.video.src=this.source),super.open(),this.video.play().catch(()=>void 0)}},f3=class extends s3{constructor(e,t){super(`Help`,`help-sheet`,t);let n=(e,t,n)=>K(`section`,{class:e},K(`h3`,{},t),K(`dl`,{class:`keys`},...n.map(([e,t])=>K(`div`,{},K(`dt`,{},e),K(`dd`,{},t)))));this.element.append(K(`div`,{class:`sheet-body`},n(`help-keys`,`Keyboard and mouse`,[[`Walk`,`W A S D or arrow keys`],[`Run`,`Hold Shift`],[`Look around`,`Drag the view`],[`Move the camera closer`,`Mouse wheel`],[`Read about a place`,`E`],[`Wave`,`T`],[`Campus map`,`M`],[`Change the time of day`,`L`],[`Close a panel`,`Esc`]]),n(`help-touch`,`Touch`,[[`Walk`,`Thumb stick on the left`],[`Look around`,`Drag anywhere else`],[`Move the camera closer`,`Pinch`],[`Run`,`Push the thumb stick further, or tap the button on the right to keep running`],[`Wave`,`Hand button on the right`],[`Read about a place, use stairs and doors`,`Tap the sign that appears`]]),K(`p`,{class:`help-about`},`Places marked “Artist’s interpretation” are filled in where no plan or photograph of that exact spot was found.`),K(`p`,{class:`help-about`},e)))}},p3={morning:`Morning`,golden:`Golden hour`,night:`Night`},m3=class{element;arrow=K(`span`,{class:`sign-arrow`},C1(`arrow`));place=K(`strong`);distance=K(`span`);sign=K(`div`,{class:`wayfinder`,hidden:!0},this.arrow,K(`span`,{class:`sign-text`},this.place,this.distance));promptText=K(`span`);prompt;toast=K(`p`,{class:`toast`,role:`status`});time;run;sound;wake=K(`button`,{type:`button`,class:`sound-hint`,hidden:!0},C1(`loud`),K(`span`,{},`Tap for sound`));touch;hint=K(`dl`,{class:`key-hint`},...[[`W A S D`,`Walk`],[`Shift`,`Run`],[`Drag`,`Look around`],[`T`,`Wave`]].map(([e,t])=>K(`div`,{},K(`dt`,{},e),K(`dd`,{},t))));touchHint=K(`dl`,{class:`key-hint touch-hint`},...[[`Left thumb`,`Walk. Push further to run`],[`Right thumb`,`Drag to look around`],[`Two fingers`,`Pinch to move the camera`]].map(([e,t])=>K(`div`,{},K(`dt`,{},e),K(`dd`,{},t))));toastTimer=0;constructor(e,t,n){this.time=w1(`morning`,`Time of day`,n.onTime,`L`),this.prompt=K(`button`,{type:`button`,class:`prompt`,hidden:!0,onClick:n.onPrompt},K(`kbd`,{},`E`),this.promptText),this.sound=w1(`loud`,`Turn the sound off`,n.onMute),this.run=K(`button`,{type:`button`,class:`run-button`,"aria-pressed":`false`,"aria-label":`Run`,onClick:n.onRunToggle},C1(`run`));let r=K(`button`,{type:`button`,class:`run-button wave-button`,"aria-label":`Wave`,onClick:n.onWave},C1(`wave`));this.touch=K(`div`,{class:`touch-controls`},t,this.run,r);let i=K(`button`,{type:`button`,class:`minimap`,"aria-label":`Open the campus map`,title:`Open the campus map (M)`,onClick:t=>{if(t.detail===0)return n.onMap();let r=e.canvas.getBoundingClientRect();n.onMinimapClick(t.clientX-r.x,t.clientY-r.y)}},e.canvas);this.element=K(`div`,{class:`hud`,hidden:!0},this.touch,this.sign,K(`div`,{class:`toolbar`,role:`toolbar`,"aria-label":`Walkthrough tools`},w1(`map`,`Campus map`,n.onMap,`M`),this.time,this.sound,function(){if(!document.fullscreenEnabled)return null;let e=w1(`full`,`Full screen`,()=>{(document.fullscreenElement?document.exitFullscreen():document.documentElement.requestFullscreen({navigationUI:`hide`})).catch(()=>{})});return e.classList.add(`full-button`),document.addEventListener(`fullscreenchange`,()=>{let t=document.fullscreenElement!==null;e.replaceChildren(C1(t?`small`:`full`)),e.title=t?`Leave full screen`:`Full screen`,e.setAttribute(`aria-label`,e.title)}),e}(),w1(`settings`,`Settings`,n.onSettings),w1(`help`,`Help`,n.onHelp,`H`)),i,K(`div`,{role:`status`},this.wake),K(`div`,{class:`hud-bottom`},this.toast,this.hint,this.touchHint,this.prompt))}show(e){this.element.hidden=!e}setTour(e){this.element.classList.toggle(`is-tour`,e)}setSign(e,t,n){if(this.sign.hidden=e===null,e===null)return;this.place.textContent!==e&&(this.place.textContent=e);let r=n===null;this.sign.classList.toggle(`is-here`,r);let i=r?`You are here`:t<1e3?`${Math.max(5,Math.round(t/5)*5)} m`:`${(t/1e3).toFixed(1)} km`;this.distance.textContent!==i&&(this.distance.textContent=i),this.arrow.style.setProperty(`--turn`,`${n??0}rad`)}setPrompt(e){this.prompt.hidden=e===null,e!==null&&this.promptText.textContent!==e&&(this.promptText.textContent=e)}hideHint(){this.hint.classList.add(`is-gone`),this.touchHint.classList.add(`is-gone`)}setTime(e){this.time.replaceChildren(C1(e));let t=`Time of day: ${p3[e].toLowerCase()}`;this.time.setAttribute(`aria-label`,t),this.time.title=`${t} (L)`}setSound(e){this.sound.replaceChildren(C1(e?`loud`:`muted`)),this.sound.title=e?`Turn the sound off`:`Turn the sound on`,this.sound.setAttribute(`aria-label`,this.sound.title),this.sound.classList.toggle(`is-off`,!e)}setWaiting(e){this.wake.hidden===e&&(this.wake.hidden=!e)}setRun(e){this.run.setAttribute(`aria-pressed`,String(e))}say(e){this.toast.textContent=e,this.toast.classList.add(`is-visible`),window.clearTimeout(this.toastTimer),this.toastTimer=window.setTimeout(()=>this.toast.classList.remove(`is-visible`),2800)}},h3=`Unofficial student project. Not affiliated with or endorsed by New Era University.`,g3=class{bar=K(`div`,{class:`progress-fill`});track=K(`div`,{class:`progress`,role:`progressbar`,"aria-label":`Loading the campus`,"aria-valuemin":0,"aria-valuemax":100},this.bar);note=K(`p`,{class:`loading-note`},`Connecting`);element;constructor(e){let t=K(`img`,{class:`loading-picture`,src:e,alt:``,onError:()=>t.remove()});this.element=K(`section`,{class:`screen loading`},t,K(`div`,{class:`loading-sign`},K(`h1`,{},`New Era University`),K(`p`,{class:`lede`},`Campus walkthrough`),this.track,this.note))}set(e,t=0,n=null){let r=Math.round((e??1)*100);this.bar.style.scale=`${r/100} 1`,this.track.setAttribute(`aria-valuenow`,String(r)),this.note.textContent=e===null?`Preparing the campus`:`Loading the campus, ${(t/1e6).toFixed(1)}${n===null?``:` of ${(n/1e6).toFixed(1)}`} MB`}};function _3(e,t,n,r){return K(`section`,{class:`screen error`,role:`alert`},K(`div`,{class:`loading-sign`},K(`h1`,{},e),K(`p`,{},t),n?K(`p`,{class:`error-detail`},n):null,r?K(`button`,{type:`button`,class:`button primary`,onClick:r.run},r.label):null))}var v3=class{element;choice;walk;constructor(e,t,n,r){this.choice=T1(`character`,`Who are you walking as?`,[{value:`student_f`,label:`Female student`},{value:`student_m`,label:`Male student`}],r.onCharacter);let i=(e,t,n,r)=>K(`button`,{type:`button`,class:`sign-row`,onClick:r},K(`span`,{class:`sign-arrow ${e}`},C1(e===`film`?`play`:`arrow`)),K(`span`,{class:`sign-text`},K(`strong`,{},t),K(`span`,{},n)));this.walk=i(`ahead`,`Walk freely`,`Explore the campus at your own pace`,r.onWalk);let a=i(`right`,`Guided tour`,`${e} stops, about ${t} ${t===1?`minute`:`minutes`}`,r.onTour);e===0&&(a.disabled=!0),this.element=K(`section`,{class:`screen start`,"aria-label":`Start`},K(`div`,{class:`start-panel`},K(`header`,{},K(`h1`,{},`New Era University`),K(`p`,{class:`lede`},`Walk the Quezon City campus`)),this.choice.element,K(`div`,{class:`sign-rows`},this.walk,a,n&&i(`film`,`Watch the film`,`The campus, rendered in Blender`,r.onFilm)),K(`p`,{class:`disclaimer`},h3)))}show(e,t){this.element.hidden=!1,this.choice.set(e),t&&this.walk.focus({preventScroll:!0})}hide(){this.element.hidden=!0}},y3=class{element;title=K(`h2`,{tabindex:-1});subtitle=K(`p`,{class:`panel-subtitle`});body=K(`p`,{class:`panel-body`});origin=K(`div`,{class:`panel-origin`});counter=K(`p`,{class:`tour-count`});progress=K(`div`,{class:`progress-fill`});pause;previous;next;stills;controls;close;constructor(e){this.close=w1(`close`,`Close`,e.onClose,`Esc`),this.previous=w1(`previous`,`Previous stop`,e.onPrevious),this.pause=w1(`pause`,`Pause tour`,e.onPause),this.next=w1(`next`,`Next stop`,e.onNext),this.stills=K(`button`,{type:`button`,class:`button quiet`,"aria-pressed":`true`,title:`Pictures traced in Blender, or the live 3D view`,onClick:e.onStills},`Fine render`),this.controls=K(`div`,{class:`tour-controls`,role:`group`,"aria-label":`Tour controls`},this.previous,this.pause,this.next,this.counter,this.stills,K(`button`,{type:`button`,class:`button quiet`,onClick:e.onClose},`Exit tour`)),this.element=K(`section`,{class:`stop-panel`,"aria-label":`About this place`,hidden:!0},K(`div`,{class:`panel-progress`,"aria-hidden":`true`},this.progress),K(`div`,{class:`panel-content`},K(`header`,{},K(`div`,{},this.title,this.subtitle),this.close),this.body,this.origin),this.controls)}get isOpen(){return!this.element.hidden}showStop(e,t){this.fill(e),this.element.classList.remove(`is-tour`),this.controls.hidden=!0,this.close.hidden=!1,this.element.hidden=!1,t&&this.title.focus({preventScroll:!0})}showTour(e,t,n,r,i){this.fill(e),this.element.classList.add(`is-tour`),this.controls.hidden=!1,this.close.hidden=!0,this.element.hidden=!1,this.counter.textContent=`${t+1} of ${n}`,this.stills.hidden=e.render===null,this.stills.setAttribute(`aria-pressed`,String(i)),this.previous.setAttribute(`aria-disabled`,String(t===0)),this.next.setAttribute(`aria-label`,t===n-1?`Finish tour`:`Next stop`),this.next.title=t===n-1?`Finish tour`:`Next stop`;let a=r?`Resume tour`:`Pause tour`;this.pause.getAttribute(`aria-label`)!==a&&(this.pause.setAttribute(`aria-label`,a),this.pause.title=a,this.pause.replaceChildren(C1(r?`play`:`pause`)))}setProgress(e){this.progress.style.scale=`${e} 1`}focusControls(){this.next.focus({preventScroll:!0})}hide(){this.element.hidden=!0}fill(e){if(this.title.textContent=e.title,this.subtitle.textContent=e.subtitle,this.subtitle.hidden=e.subtitle===``,this.body.textContent=e.body,this.origin.replaceChildren(),!e.sourced)this.origin.append(K(`span`,{class:`interpretation`},`Artist’s interpretation`));else if(e.source){let t=new URL(e.source).hostname.replace(/^www\./,``);this.origin.append(K(`a`,{href:e.source,target:`_blank`,rel:`noopener noreferrer`},`Source: ${t}`,C1(`external`),K(`span`,{class:`visually-hidden`},` (opens in a new tab)`)))}}},b3=62,x3=class{start;hud;panel;map;settings;help;film;curtain=new i3;minimap;announcer=document.getElementById(`announcer`);constructor(e,t,n,r,i){this.film=t.film?new d3(n+t.film,i.onDialog):null,this.start=new v3(t.stops.length,(e=>Math.max(1,Math.round(e.reduce((e,t)=>e+g4(t)+4,0)/60)))(t.stops),this.film!==null,{...i,onFilm:()=>this.film?.open()}),this.minimap=new o3(t.map,t.stops,b3),this.map=new c3(t,i.mapState,i,i.onDialog),this.settings=new u3({...i,onTime:i.onSetTime},i.onDialog),this.help=new f3(h3,i.onDialog),this.panel=new y3({...i,onClose:i.onPanelClose}),this.hud=new m3(this.minimap,r,{...i,onMap:()=>this.map.open(),onSettings:i.onOpenSettings,onHelp:()=>this.help.open(),onMinimapClick:(e,t)=>{let n=this.minimap.stopAt(e,t);n?i.onTravel(n):this.map.open()}}),e.append(this.hud.element,this.panel.element,this.curtain.element,this.start.element,this.map.element,this.settings.element,this.help.element),this.film&&e.append(this.film.element)}announce(e){this.announcer&&(this.announcer.textContent=e)}},S3={"./":{files:{"data/campus.json":{url:`packed/campus.df98dd16c397.pack`,size:124797},"models/campus.glb":{url:`packed/campus.b5a6bef305f9.pack`,size:5614871},"models/props.glb#0":{url:`packed/props.af40f711a31f.pack`,size:2243058},"models/props.glb#1":{url:`packed/props.fff8eaa4fb2b.pack`,size:1092124},"models/props.glb":{url:`packed/props.0ccf0af2be45.pack`,size:6192412},"models/props.close.glb":{url:`packed/props.close.88409fb5968f.pack`,size:2207025},"models/surfaces.glb#0":{url:`packed/surfaces.33c4488932ac.pack`,size:2342505},"models/surfaces.glb#1":{url:`packed/surfaces.380118d49821.pack`,size:2225636},"models/surfaces.glb#2":{url:`packed/surfaces.5f8b966bf0d6.pack`,size:2056110},"models/surfaces.glb":{url:`packed/surfaces.b1bd1bbe99c3.pack`,size:3535802},"models/surfaces.rest.glb#0":{url:`packed/surfaces.rest.54c7a303f6e6.pack`,size:701387},"models/surfaces.rest.glb":{url:`packed/surfaces.rest.01f4820355ee.pack`,size:329291},"models/around.tall.glb#0":{url:`packed/around.tall.18a17deb3a59.pack`,size:1322924},"models/around.tall.glb":{url:`packed/around.tall.0d7504334973.pack`,size:1655372},"models/around.glb":{url:`packed/around.dabfd1e4846a.pack`,size:6038308,box:[-1426,-982,912,970]},"models/collision.glb":{url:`packed/collision.abbf88127b3e.pack`,size:371637},"models/gym.glb":{url:`packed/gym.9de3704ed439.pack`,size:1783545,box:[-318,-116,-57,78]},"models/hair.glb":{url:`packed/hair.46ecc17cd2e8.pack`,size:1727075},"models/hall.walls.glb":{url:`packed/hall.walls.ddb687a3cc64.pack`,size:14331},"models/hall.glb":{url:`packed/hall.ff45897ee633.pack`,size:2190675,later:!0,maps:[`hall`]},"models/library.glb":{url:`packed/library.962c6e4a7588.pack`,size:317727,box:[72,36,125,70]},"models/lokal.glb":{url:`packed/lokal.69dbc3df1787.pack`,size:1276594,box:[-214,29,-111,187]},"models/people_f_1.glb":{url:`packed/people_f_1.73160f6366fb.pack`,size:1941919},"models/people_f_1.small.glb":{url:`packed/people_f_1.small.d9e6f452a7d4.pack`,size:1643991},"models/people_f_2.glb":{url:`packed/people_f_2.14f50853d9d3.pack`,size:1905676},"models/people_f_2.small.glb":{url:`packed/people_f_2.small.cdbf94689349.pack`,size:1609369},"models/people_f_3.glb":{url:`packed/people_f_3.d9f306ce21c8.pack`,size:1275039},"models/people_f_3.small.glb":{url:`packed/people_f_3.small.e19dfe978897.pack`,size:1080731},"models/people_m_1.glb":{url:`packed/people_m_1.e92b1f3336fa.pack`,size:1854580},"models/people_m_1.small.glb":{url:`packed/people_m_1.small.ed476aa0ef9a.pack`,size:1487432},"models/people_m_2.glb":{url:`packed/people_m_2.98c03af3898e.pack`,size:1707443},"models/people_m_2.small.glb":{url:`packed/people_m_2.small.3d59dbf4ec77.pack`,size:1341277},"models/people_m_3.glb":{url:`packed/people_m_3.194b123e806a.pack`,size:1313332},"models/people_m_3.small.glb":{url:`packed/people_m_3.small.ad338c58162f.pack`,size:0xfadac},"models/professional.glb":{url:`packed/professional.042f9bf4f6fc.pack`,size:361578,box:[-314,-213,-231,-113]},"models/school.glb":{url:`packed/school.049ee9377497.pack`,size:1858957,box:[-244,-97,-92,12]},"models/skyline.glb":{url:`packed/skyline.6f5a24b26cc2.pack`,size:614247,box:[-4200,-4200,4200,4200]},"models/student_f.glb":{url:`packed/student_f.75a1a959d609.pack`,size:665046},"models/student_m.glb":{url:`packed/student_m.7cde5a826e1c.pack`,size:557836},"models/traffic.glb#0":{url:`packed/traffic.4e9c35a12929.pack`,size:420074},"models/traffic.glb":{url:`packed/traffic.a3fb301b468e.pack`,size:2320598},"models/unlad.glb#0":{url:`packed/unlad.986e19ee0623.pack`,size:114715},"models/unlad.glb":{url:`packed/unlad.0334a2ca2c0e.pack`,size:1798076,box:[-154,111,-88,186]},"light/entrance_in.webp":{url:`packed/entrance_in.6ef5d0045d25.pack`,size:335156},"light/entrance_in.half.webp":{url:`packed/entrance_in.half.bdd3122a2e64.pack`,size:130068},"light/entrance_in_sun.webp":{url:`packed/entrance_in_sun.c97ae812a3df.pack`,size:1699},"light/gate.webp":{url:`packed/gate.07506a686bed.pack`,size:620244},"light/gate.half.webp":{url:`packed/gate.half.3b5c099c1942.pack`,size:247602},"light/gate_sun.webp":{url:`packed/gate_sun.bc0e2a39d04a.pack`,size:122726},"light/gate_sun.half.webp":{url:`packed/gate_sun.half.554aa5608887.pack`,size:79620},"light/ground.webp":{url:`packed/ground.2e1290a5a86e.pack`,size:1478050},"light/ground.half.webp":{url:`packed/ground.half.4a433331f447.pack`,size:542720},"light/ground.small.webp":{url:`packed/ground.small.ded409c0ab26.pack`,size:241924},"light/ground_sun.webp":{url:`packed/ground_sun.66e0d89bce40.pack`,size:146132},"light/ground_sun.half.webp":{url:`packed/ground_sun.half.92b4ce16e0fb.pack`,size:71558},"light/gym.webp":{url:`packed/gym.963a52380f35.pack`,size:259272},"light/gym.half.webp":{url:`packed/gym.half.4e5f9ef435df.pack`,size:81870},"light/gym_sun.webp":{url:`packed/gym_sun.a9ce4c65beaa.pack`,size:127},"light/hall.webp":{url:`packed/hall.1e0ff06f480a.pack`,size:547514},"light/hall.half.webp":{url:`packed/hall.half.ed21a1459dcc.pack`,size:239684},"light/hall_sun.webp":{url:`packed/hall_sun.9ffaed426ef0.pack`,size:66},"light/integrated.webp":{url:`packed/integrated.a4c088eeddde.pack`,size:2220314},"light/integrated.half.webp":{url:`packed/integrated.half.e10bdc811f4a.pack`,size:780122},"light/integrated.small.webp":{url:`packed/integrated.small.e46e4057021a.pack`,size:471448},"light/integrated_sun.webp":{url:`packed/integrated_sun.331efc46b22d.pack`,size:315840},"light/integrated_sun.half.webp":{url:`packed/integrated_sun.half.320941da9041.pack`,size:213724},"light/integrated_sun.small.webp":{url:`packed/integrated_sun.small.933ed4e1c864.pack`,size:134720},"light/library.webp":{url:`packed/library.bcb88dd409d7.pack`,size:362690},"light/library.half.webp":{url:`packed/library.half.e818a152f11d.pack`,size:156172},"light/library.small.webp":{url:`packed/library.small.9853241f2e5a.pack`,size:118340},"light/library_sun.webp":{url:`packed/library_sun.881b3ecb3c38.pack`,size:44232},"light/library_sun.half.webp":{url:`packed/library_sun.half.ccb61ee7b894.pack`,size:31249},"light/library_sun.small.webp":{url:`packed/library_sun.small.3f2ef1eaf7a5.pack`,size:22304},"light/lokal.webp":{url:`packed/lokal.941550914b2e.pack`,size:417866},"light/lokal.half.webp":{url:`packed/lokal.half.511c14db84b9.pack`,size:178604},"light/lokal_sun.webp":{url:`packed/lokal_sun.a9733674cfef.pack`,size:152492},"light/lokal_sun.half.webp":{url:`packed/lokal_sun.half.acc58fc19075.pack`,size:110562},"light/main.webp":{url:`packed/main.aa229595008a.pack`,size:1809528},"light/main.half.webp":{url:`packed/main.half.89faf14c2b28.pack`,size:690562},"light/main.small.webp":{url:`packed/main.small.62d1f342a899.pack`,size:409352},"light/main_sun.webp":{url:`packed/main_sun.595c514942b5.pack`,size:270170},"light/main_sun.half.webp":{url:`packed/main_sun.half.925cbee9a334.pack`,size:178578},"light/main_sun.small.webp":{url:`packed/main_sun.small.d7ef2f20b7b6.pack`,size:112006},"light/management.webp":{url:`packed/management.77dd2dd52419.pack`,size:801762},"light/management.half.webp":{url:`packed/management.half.03b108f5d4bd.pack`,size:299200},"light/management.small.webp":{url:`packed/management.small.4e2ffbc62e63.pack`,size:193266},"light/management_sun.webp":{url:`packed/management_sun.f66dde8e63c0.pack`,size:183340},"light/management_sun.half.webp":{url:`packed/management_sun.half.61b359ba3df6.pack`,size:120962},"light/management_sun.small.webp":{url:`packed/management_sun.small.efd4e5cc4394.pack`,size:72594},"light/professional.webp":{url:`packed/professional.1f2b9feafde3.pack`,size:434770},"light/professional.half.webp":{url:`packed/professional.half.077665c99ad2.pack`,size:119038},"light/professional_sun.webp":{url:`packed/professional_sun.29e196dd6d59.pack`,size:97734},"light/professional_sun.half.webp":{url:`packed/professional_sun.half.a082e6ac2b4d.pack`,size:66286},"light/sports.webp":{url:`packed/sports.0f0386528e69.pack`,size:676706},"light/sports.half.webp":{url:`packed/sports.half.fb8b670e5c36.pack`,size:287612},"light/sports.small.webp":{url:`packed/sports.small.1baaf139be03.pack`,size:187328},"light/sports_sun.webp":{url:`packed/sports_sun.d8005c27f17d.pack`,size:57590},"light/sports_sun.half.webp":{url:`packed/sports_sun.half.81841eb20421.pack`,size:39984},"light/sports_sun.small.webp":{url:`packed/sports_sun.small.0d47bfb48329.pack`,size:26006},"light/unlad.webp":{url:`packed/unlad.1d10e520449a.pack`,size:491702},"light/unlad.half.webp":{url:`packed/unlad.half.5587007ea881.pack`,size:215926},"light/unlad.small.webp":{url:`packed/unlad.small.f9663a430518.pack`,size:143642},"light/unlad_sun.webp":{url:`packed/unlad_sun.aec8fce184e1.pack`,size:72755},"light/unlad_sun.half.webp":{url:`packed/unlad_sun.half.a4ed96680dde.pack`,size:51156},"light/unlad_sun.small.webp":{url:`packed/unlad_sun.small.240f46bec0a8.pack`,size:35836},"sky/sky.json":{url:`packed/sky.ca967003d111.pack`,size:343},"sky/golden.webp":{url:`packed/golden.09d357392ab5.pack`,size:212930},"sky/golden.small.webp":{url:`packed/golden.small.53415a64f653.pack`,size:115558},"sky/morning.webp":{url:`packed/morning.be857f64af10.pack`,size:212592},"sky/morning.small.webp":{url:`packed/morning.small.d8d9438bb891.pack`,size:108736},"sky/night.webp":{url:`packed/night.8c3e75a2e71a.pack`,size:247880},"sky/night.small.webp":{url:`packed/night.small.feefd88aba4c.pack`,size:96854},"sky/golden.hdr":{url:`packed/golden.ee08677961bf.pack`,size:80311},"sky/morning.hdr":{url:`packed/morning.a7a1442a42e7.pack`,size:241752},"sky/night.hdr":{url:`packed/night.9d2be50c43e9.pack`,size:77082},"faces/f10_head.webp":{url:`packed/f10_head.5def0512e5cc.pack`,size:184076},"faces/f10_head.small.webp":{url:`packed/f10_head.small.10fa92cc61d1.pack`,size:61286},"faces/f10_nor.webp":{url:`packed/f10_nor.198935d64414.pack`,size:31618},"faces/f10_nor.small.webp":{url:`packed/f10_nor.small.efebeda1e4e7.pack`,size:14812},"faces/f10_rough.webp":{url:`packed/f10_rough.8c9bf81f8944.pack`,size:3810},"faces/f11_head.webp":{url:`packed/f11_head.a6ce1ba4f415.pack`,size:227088},"faces/f11_head.small.webp":{url:`packed/f11_head.small.2e66737ec7a8.pack`,size:70126},"faces/f11_nor.webp":{url:`packed/f11_nor.9dd6e8005941.pack`,size:34620},"faces/f11_nor.small.webp":{url:`packed/f11_nor.small.96ed9b050bdf.pack`,size:15968},"faces/f11_rough.webp":{url:`packed/f11_rough.799d5be274bd.pack`,size:5594},"faces/f12_head.webp":{url:`packed/f12_head.8796dbdd1227.pack`,size:174332},"faces/f12_head.small.webp":{url:`packed/f12_head.small.c1f92a211af9.pack`,size:60328},"faces/f12_nor.webp":{url:`packed/f12_nor.8beffb1c0a4c.pack`,size:28876},"faces/f12_nor.small.webp":{url:`packed/f12_nor.small.cb2e033dbc6d.pack`,size:15900},"faces/f12_rough.webp":{url:`packed/f12_rough.5c993161f316.pack`,size:5646},"faces/f1_head.webp":{url:`packed/f1_head.a7b2d1fca416.pack`,size:218792},"faces/f1_head.small.webp":{url:`packed/f1_head.small.3d96b5a08609.pack`,size:72384},"faces/f1_nor.webp":{url:`packed/f1_nor.992f084021fa.pack`,size:34640},"faces/f1_nor.small.webp":{url:`packed/f1_nor.small.4596826c290e.pack`,size:16992},"faces/f1_rough.webp":{url:`packed/f1_rough.9c991d9522a6.pack`,size:6422},"faces/f2_head.webp":{url:`packed/f2_head.d6340d4cfcf6.pack`,size:235026},"faces/f2_head.small.webp":{url:`packed/f2_head.small.77ca7ceaa863.pack`,size:75156},"faces/f2_nor.webp":{url:`packed/f2_nor.0f0a661fc9c7.pack`,size:32310},"faces/f2_nor.small.webp":{url:`packed/f2_nor.small.c4964b9d3e14.pack`,size:14762},"faces/f2_rough.webp":{url:`packed/f2_rough.32259c80c2ea.pack`,size:5792},"faces/f3_head.webp":{url:`packed/f3_head.350c63bea705.pack`,size:206158},"faces/f3_head.small.webp":{url:`packed/f3_head.small.e39b496dbb94.pack`,size:69210},"faces/f3_nor.webp":{url:`packed/f3_nor.8b8a173c7a14.pack`,size:36580},"faces/f3_nor.small.webp":{url:`packed/f3_nor.small.ae05e88a05a2.pack`,size:18616},"faces/f3_rough.webp":{url:`packed/f3_rough.c29c01cc752f.pack`,size:5940},"faces/f4_head.webp":{url:`packed/f4_head.4f3d64ad4ea7.pack`,size:193910},"faces/f4_head.small.webp":{url:`packed/f4_head.small.3e8c543e04cf.pack`,size:64058},"faces/f4_nor.webp":{url:`packed/f4_nor.d53398b3555e.pack`,size:31600},"faces/f4_nor.small.webp":{url:`packed/f4_nor.small.a280340cf3d6.pack`,size:16612},"faces/f4_rough.webp":{url:`packed/f4_rough.9cf59529f9e8.pack`,size:5562},"faces/f5_head.webp":{url:`packed/f5_head.2b4d3397034e.pack`,size:154452},"faces/f5_head.small.webp":{url:`packed/f5_head.small.9dd9cc31c8b6.pack`,size:51224},"faces/f5_nor.webp":{url:`packed/f5_nor.f4cc4ac64ff9.pack`,size:29856},"faces/f5_nor.small.webp":{url:`packed/f5_nor.small.e9fad71b2d42.pack`,size:16278},"faces/f5_rough.webp":{url:`packed/f5_rough.659dd6c2d094.pack`,size:4730},"faces/f6_head.webp":{url:`packed/f6_head.113cf84d1229.pack`,size:211888},"faces/f6_head.small.webp":{url:`packed/f6_head.small.c7390c801669.pack`,size:71872},"faces/f6_nor.webp":{url:`packed/f6_nor.e80960275292.pack`,size:36782},"faces/f6_nor.small.webp":{url:`packed/f6_nor.small.f806dcb0a143.pack`,size:18174},"faces/f6_rough.webp":{url:`packed/f6_rough.96f12b731fe6.pack`,size:5656},"faces/f7_head.webp":{url:`packed/f7_head.bf3b8e9f21a5.pack`,size:218460},"faces/f7_head.small.webp":{url:`packed/f7_head.small.6a6e3d80e6e2.pack`,size:67946},"faces/f7_nor.webp":{url:`packed/f7_nor.705eaf024103.pack`,size:18912},"faces/f7_nor.small.webp":{url:`packed/f7_nor.small.36f9290e1a59.pack`,size:9298},"faces/f7_rough.webp":{url:`packed/f7_rough.e4a075a81a34.pack`,size:4162},"faces/f8_head.webp":{url:`packed/f8_head.7a2881b1500a.pack`,size:162408},"faces/f8_head.small.webp":{url:`packed/f8_head.small.4af13e5d91ff.pack`,size:56554},"faces/f8_nor.webp":{url:`packed/f8_nor.6b3a965d3973.pack`,size:31858},"faces/f8_nor.small.webp":{url:`packed/f8_nor.small.7894eda56f31.pack`,size:16704},"faces/f8_rough.webp":{url:`packed/f8_rough.3479103f4365.pack`,size:5524},"faces/f9_head.webp":{url:`packed/f9_head.2f58c7ee2059.pack`,size:150022},"faces/f9_head.small.webp":{url:`packed/f9_head.small.2c87c83944c3.pack`,size:52236},"faces/f9_nor.webp":{url:`packed/f9_nor.a41cb9e76c09.pack`,size:29808},"faces/f9_nor.small.webp":{url:`packed/f9_nor.small.27528c961162.pack`,size:15496},"faces/f9_rough.webp":{url:`packed/f9_rough.0cdfc30914a0.pack`,size:5292},"faces/m10_head.webp":{url:`packed/m10_head.565d8eb043df.pack`,size:223720},"faces/m10_head.small.webp":{url:`packed/m10_head.small.b86659c75dc0.pack`,size:71912},"faces/m10_nor.webp":{url:`packed/m10_nor.a8b7ae5cfea9.pack`,size:24864},"faces/m10_nor.small.webp":{url:`packed/m10_nor.small.c0e2e2a45e80.pack`,size:12568},"faces/m10_rough.webp":{url:`packed/m10_rough.883bccfa1830.pack`,size:3752},"faces/m11_head.webp":{url:`packed/m11_head.63bf7e46b824.pack`,size:281228},"faces/m11_head.small.webp":{url:`packed/m11_head.small.154a3683ad2e.pack`,size:88956},"faces/m11_nor.webp":{url:`packed/m11_nor.38fddb810e33.pack`,size:30884},"faces/m11_nor.small.webp":{url:`packed/m11_nor.small.81a0a61422a3.pack`,size:12542},"faces/m11_rough.webp":{url:`packed/m11_rough.8c74ca89f940.pack`,size:6452},"faces/m12_head.webp":{url:`packed/m12_head.2b1791445b01.pack`,size:231172},"faces/m12_head.small.webp":{url:`packed/m12_head.small.40f5831dada8.pack`,size:74110},"faces/m12_nor.webp":{url:`packed/m12_nor.c845443fdc4e.pack`,size:37112},"faces/m12_nor.small.webp":{url:`packed/m12_nor.small.e08dd8177acf.pack`,size:16028},"faces/m12_rough.webp":{url:`packed/m12_rough.7059e1295b28.pack`,size:4118},"faces/m1_head.webp":{url:`packed/m1_head.a2970580a582.pack`,size:198728},"faces/m1_head.small.webp":{url:`packed/m1_head.small.16fdc336389b.pack`,size:65134},"faces/m1_nor.webp":{url:`packed/m1_nor.a02552a5b9b5.pack`,size:26986},"faces/m1_nor.small.webp":{url:`packed/m1_nor.small.e66e1694ddce.pack`,size:10798},"faces/m1_rough.webp":{url:`packed/m1_rough.c4fba9467747.pack`,size:4250},"faces/m2_head.webp":{url:`packed/m2_head.52490db588b1.pack`,size:218398},"faces/m2_head.small.webp":{url:`packed/m2_head.small.d79430a71c68.pack`,size:69078},"faces/m2_nor.webp":{url:`packed/m2_nor.03c8abff68df.pack`,size:26564},"faces/m2_nor.small.webp":{url:`packed/m2_nor.small.c2cd017374bd.pack`,size:11702},"faces/m2_rough.webp":{url:`packed/m2_rough.bb48b4608c08.pack`,size:4024},"faces/m3_head.webp":{url:`packed/m3_head.bb369cf52f9f.pack`,size:271916},"faces/m3_head.small.webp":{url:`packed/m3_head.small.b2c437682df9.pack`,size:85366},"faces/m3_nor.webp":{url:`packed/m3_nor.3fc19fb17783.pack`,size:40182},"faces/m3_nor.small.webp":{url:`packed/m3_nor.small.2889be19257c.pack`,size:17122},"faces/m3_rough.webp":{url:`packed/m3_rough.057418cd8209.pack`,size:3858},"faces/m4_head.webp":{url:`packed/m4_head.74221f865909.pack`,size:237086},"faces/m4_head.small.webp":{url:`packed/m4_head.small.fe55c1d1db71.pack`,size:79204},"faces/m4_nor.webp":{url:`packed/m4_nor.1e5a0730b415.pack`,size:21322},"faces/m4_nor.small.webp":{url:`packed/m4_nor.small.424da982c9da.pack`,size:12648},"faces/m4_rough.webp":{url:`packed/m4_rough.ac687787ab46.pack`,size:4026},"faces/m5_head.webp":{url:`packed/m5_head.d19f31130ada.pack`,size:201490},"faces/m5_head.small.webp":{url:`packed/m5_head.small.cbcdc5b48a32.pack`,size:67912},"faces/m5_nor.webp":{url:`packed/m5_nor.30386ef7a55f.pack`,size:40984},"faces/m5_nor.small.webp":{url:`packed/m5_nor.small.ba029c08773f.pack`,size:18790},"faces/m5_rough.webp":{url:`packed/m5_rough.bcb8284aea61.pack`,size:4038},"faces/m6_head.webp":{url:`packed/m6_head.2015d4c7020a.pack`,size:213304},"faces/m6_head.small.webp":{url:`packed/m6_head.small.dc871d8a3818.pack`,size:72156},"faces/m6_nor.webp":{url:`packed/m6_nor.0e7a8d8c6332.pack`,size:56168},"faces/m6_nor.small.webp":{url:`packed/m6_nor.small.9ebb9a31411b.pack`,size:21654},"faces/m6_rough.webp":{url:`packed/m6_rough.f67a2560edb5.pack`,size:4322},"faces/m7_head.webp":{url:`packed/m7_head.8ffd8aee40cb.pack`,size:208102},"faces/m7_head.small.webp":{url:`packed/m7_head.small.a93fec9a4a56.pack`,size:72852},"faces/m7_nor.webp":{url:`packed/m7_nor.17ebdc92ebd0.pack`,size:22284},"faces/m7_nor.small.webp":{url:`packed/m7_nor.small.f35a1a9af1ea.pack`,size:10740},"faces/m7_rough.webp":{url:`packed/m7_rough.48a9a311bfd6.pack`,size:4706},"faces/m8_head.webp":{url:`packed/m8_head.58e212249d7d.pack`,size:255518},"faces/m8_head.small.webp":{url:`packed/m8_head.small.04af48ccac08.pack`,size:84686},"faces/m8_nor.webp":{url:`packed/m8_nor.4a4412f272e5.pack`,size:50448},"faces/m8_nor.small.webp":{url:`packed/m8_nor.small.6794ea139a1e.pack`,size:14488},"faces/m8_rough.webp":{url:`packed/m8_rough.5e75b06b57ae.pack`,size:5266},"faces/m9_head.webp":{url:`packed/m9_head.d98d002b78c8.pack`,size:185240},"faces/m9_head.small.webp":{url:`packed/m9_head.small.229f2e4a1c4b.pack`,size:63320},"faces/m9_nor.webp":{url:`packed/m9_nor.253ef58b4664.pack`,size:21784},"faces/m9_nor.small.webp":{url:`packed/m9_nor.small.35ed6bd57c8b.pack`,size:11850},"faces/m9_rough.webp":{url:`packed/m9_rough.985b1cea0558.pack`,size:3936}},tops:{"models/props.glb":[{name:`models/props.glb#0`,large:!0},{name:`models/props.glb#1`,large:!0}],"models/surfaces.glb":[{name:`models/surfaces.glb#0`,large:!1},{name:`models/surfaces.glb#1`,large:!1},{name:`models/surfaces.glb#2`,large:!1}],"models/surfaces.rest.glb":[{name:`models/surfaces.rest.glb#0`,large:!1}],"models/around.tall.glb":[{name:`models/around.tall.glb#0`,large:!0}],"models/traffic.glb":[{name:`models/traffic.glb#0`,large:!0}],"models/unlad.glb":[{name:`models/unlad.glb#0`,large:!0}]}}},C3=`campus`;async function w3(e,t){try{let n=await caches.open(C3),r=await n.match(e);if(!r)return null;let i=await r.arrayBuffer();if(i.byteLength===t)return i;await n.delete(e)}catch{}return null}async function T3(e,t){try{await(await caches.open(C3)).put(e,t)}catch{}}async function E3(e){try{let t=await caches.open(C3);for(let{url:n}of await t.keys())e(n)&&await t.delete(n)}catch{}}var e6=`modulepreload`,t6={},n6={},r6=function(e,t,n){if(t in e)return e[t];let r=n();if(!r){e[t]=void 0;return}let i=r.then(()=>{e[t]=void 0},n=>{throw delete e[t],n});return e[t]=i,i},i6=function(e,t,n){let r=Promise.resolve();if(t&&t.length>0){let e,i=document.querySelector(`meta[property=csp-nonce]`),a=i?.nonce||i?.getAttribute(`nonce`);r=function(e){return Promise.all(e.map(e=>Promise.resolve(e).then(e=>({status:`fulfilled`,value:e}),e=>({status:`rejected`,reason:e}))))}(t.map(t=>{var r;t=function(e,t){return new URL(e,t).href}(t,n);let i=(r=t,import.meta.resolve?new URL(import.meta.resolve(r)):new URL(r,import.meta.url)),o=i.pathname.endsWith(`.css`);return r6(t6,i.href,()=>{if(e===void 0){e={all:new Set,styles:new Set};let t=document.getElementsByTagName(`link`);for(let n=t.length-1;n>=0;n--){let r=t[n];e.all.add(r.href),r.rel===`stylesheet`&&e.styles.add(r.href)}}let t=o?e.styles:e.all,n=o?n6[i.href]:void 0;if(!n&&t.has(i.href))return;let r=document.createElement(`link`);if(r.rel=o?`stylesheet`:e6,o||(r.as=`script`),r.crossOrigin=``,r.href=i.href,a&&r.setAttribute(`nonce`,a),n&&delete n6[i.href],n?.isConnected?n.replaceWith(r):document.head.appendChild(r),o)return new Promise((e,t)=>{let n=a=>{r.removeEventListener(`load`,n),r.removeEventListener(`error`,n),a.type===`error`?(n6[i.href]=r,t(Error(`Unable to preload CSS for ${i}`))):e(a)};r.addEventListener(`load`,n),r.addEventListener(`error`,n)})})}).filter(e=>e!==void 0))}function i(e){let t=new Event(`vite:preloadError`,{cancelable:!0});if(t.payload=e,window.dispatchEvent(t),!t.defaultPrevented)throw e}return r.then(t=>{for(let e of t||[])e.status===`rejected`&&i(e.reason);return e().catch(i)})},a6=3e4;async function o6(e,t,n=e=>e){let r=e.map(({size:e})=>({loaded:0,total:e??4e6,known:e!==null})),i=()=>{let e=0,n=0;for(let t of r)n+=Math.max(t.total,t.loaded),e+=t.loaded;t({fraction:n>0?e/n:0,loadedBytes:e,totalBytes:r.every(e=>e.known)?n:null})},a=new AbortController;try{return await Promise.all(e.map((e,t)=>s6(e,a.signal,(e,n)=>{r[t].loaded=e,n!==null&&Object.assign(r[t],{total:n,known:!0}),i()}).then(async a=>{Object.assign(r[t],{total:r[t].loaded,known:!0}),i();try{return await n(await c6(a),t)}catch(t){throw e.size!==null&&await E3(t=>t===new URL(e.url,location.href).href),t}})))}catch(e){throw a.abort(),e}}async function s6(e,t,n){let{url:r,size:i}=e;if(i===null)return l6(e,t,n);let a=await w3(r,i);if(a)return n(i,i),a;let o=await l6(e,t,n);if(o.byteLength!==i)throw new H(e.name,`The file ${e.name} did not arrive complete. Check your connection.`);return o}async function c6(e){let[t,n]=new Uint8Array(e,0,Math.min(2,e.byteLength));if(t!==31||n!==139)return e;if(typeof DecompressionStream==`function`)return new Response(new Blob([e]).stream().pipeThrough(new DecompressionStream(`gzip`))).arrayBuffer();let{gunzipSync:r}=await i6(async()=>{let{gunzipSync:e}=await import(`./three-BXhGr4X3.js`).then(e=>e.t);return{gunzipSync:e}},[],import.meta.url);return r(new Uint8Array(e)).buffer}async function l6({name:e,url:t,size:n},r,i){let a=new AbortController,o=0,s=()=>{window.clearTimeout(o),o=window.setTimeout(()=>a.abort(),a6)};s();let c=()=>a.abort();r.addEventListener(`abort`,c),r.aborted&&c();try{let r=n!==null&&`caches`in window,o=await fetch(t,{signal:a.signal,cache:r?`no-store`:`default`}),c=o.headers.get(`content-type`)?.includes(`text/html`)??!1;if(!o.ok||c)throw new H(e,`The file ${e} is missing from this site.`,n!==null&&(c||o.status===404));r&&T3(t,o.clone());let l=n??(o.headers.get(`content-encoding`)?null:Number(o.headers.get(`content-length`))||null);if(i(0,l),!o.body)return await o.arrayBuffer();let u=[],d=0,f=o.body.getReader();for(;;){let{done:e,value:t}=await f.read();if(e)break;s(),u.push(t),d+=t.byteLength,i(d,l)}let p=new Uint8Array(d),m=0;for(let e of u)p.set(e,m),m+=e.byteLength;return p.buffer}catch(t){throw t instanceof H||r.aborted?t:new H(e,a.signal.aborted?`The download of ${e} stopped responding.`:`The file ${e} could not be downloaded. Check your connection.`)}finally{r.removeEventListener(`abort`,c),window.clearTimeout(o)}}var u6=class{base;manifest;constructor(e){this.base=e,this.manifest=S3[e]}get packed(){return this.manifest!==void 0}has(e){return this.manifest?.files[e]!==void 0}info(e){return this.manifest?.files[e]}tops(e){return this.manifest?.tops[e]??[]}load(e,t=()=>{},n){return o6(e.map(e=>this.item(e)),t,n)}async tidy(){if(!this.manifest)return;let e=new Set(Object.values(this.manifest.files).map(e=>new URL(this.base+(e?.url??``),location.href).href));await E3(t=>!e.has(t))}item(e){let t=this.manifest?.files[e];return{name:e.split(`/`).pop()??e,url:this.base+(t?.url??e),size:t?.size??null}}};function d6(e){let t=new DataView(e).getUint32(0,!0),n=JSON.parse(new TextDecoder().decode(new Uint8Array(e,4,t))),r=4+t,i=t=>new Uint8Array(e,(r+=t)-t,t);return n.map(({image:e,from:t,head:n,top:r})=>({image:e,from:t,head:i(n),top:i(r)}))}function f6(e,{from:t,head:n,top:r}){let i=e.subarray(t),a=new Uint8Array(n.length+i.length+r.length);return a.set(n),a.set(i,n.length),a.set(r,n.length+i.length),a}var p6=class{found=new Map;constructor(e){let{json:t,extensions:n,associations:r}=e.parser,i=new Map;for(let t of i1(e.scene))i.set(t.source,[...i.get(t.source)??[],t]);for(let e of i.values()){let i=e.map(e=>r.get(e)?.textures).find(e=>e!==void 0),a=i===void 0?void 0:t.textures?.[i].extensions?.KHR_texture_basisu?.source,o=t.bufferViews?.[t.images?.[a??-1]?.bufferView??-1];if(a===void 0||!o||!n.KHR_binary_glTF)continue;let s=this.found.get(a);s?s.textures.push(...e):this.found.set(a,{half:new Uint8Array(n.KHR_binary_glTF.body,o.byteOffset??0,o.byteLength).slice(),textures:e})}}async sharpen(e,t,n){for(let r of d6(e)){let e=this.found.get(r.image);if(!e)continue;this.found.delete(r.image);let{buffer:i}=f6(e.half,r),a=await new Promise((e,n)=>t.parse(i,t=>e(t),n));await n(),a.mipmaps[0]&&a.format===e.textures[0].format&&m6(e.textures,{width:a.image.width,height:a.image.height},a.mipmaps)}}};function m6(e,t,n=[]){for(let t of e)t.dispose();for(let r of e)r.mipmaps=n,r.source.data=t,r.needsUpdate=!0,w_()&&e1(r)}var h6=16384,g6=class{renderer;form;workers=[];open=new Map;count=0;busy=0;constructor(e){this.renderer=e;let{extensions:t}=e;this.form=t.has(`WEBGL_compressed_texture_astc`)?`astc`:t.has(`EXT_texture_compression_bptc`)?`bc7`:null}hire(){if(this.form&&typeof Worker<`u`)for(let e=this.workers.length;e<(G()||(navigator.hardwareConcurrency??2)<6?1:2);e++){let e=v6();if(!e)break;e.onmessage=({data:e})=>this.answer(e.id,e.levels),e.onerror=()=>[...this.open.keys()].forEach(e=>this.answer(e,null)),this.workers.push(e)}}async squeeze(e,t){let n=new Map;for(let t of e){let e=n.get(t.source);e?e.all.push(t):n.set(t.source,{texture:t,all:[t]})}let r=[...n.values()].filter(e=>e.all.every(_6));if(r.length!==0){this.hire(),this.busy++;try{await Promise.all(this.workers.map(async()=>{for(let e=r.shift();e;e=r.shift())await this.one(e,t)}))}finally{--this.busy===0&&this.workers.splice(0).forEach(e=>e.terminate())}}}async one({texture:e,all:t},n){let{width:r,height:i}=e.image;if(r*i<h6)return;await n();let{__version:a}=this.renderer.properties.get(e),o=Object.getPrototypeOf(e.image)===Object.prototype&&!e.image.data;if(!t.every(_6)||o&&a!==e.version)return;this.renderer.initTexture(e);let s=await this.read(e,r,i),c=s&&await this.pack(s,r,i,e.colorSpace===`srgb`);if(c){await n();for(let e of t)e.dispose();e.source.data={width:r,height:i};for(let e of t)Object.assign(e,{isCompressedTexture:!0,format:this.form===`astc`?st:se,generateMipmaps:!1,flipY:!1}),e.mipmaps=c,e.needsUpdate=!0,e1(e);for(let e of t)this.renderer.initTexture(e)}}async read(e,t,n){let r=this.renderer.getContext(),{__webglTexture:i}=this.renderer.properties.get(e);if(!i)return null;let a=r.createFramebuffer(),o=r.createBuffer();r.bindFramebuffer(r.FRAMEBUFFER,a),r.framebufferTexture2D(r.FRAMEBUFFER,r.COLOR_ATTACHMENT0,r.TEXTURE_2D,i,0);let s=r.checkFramebufferStatus(r.FRAMEBUFFER)===r.FRAMEBUFFER_COMPLETE;if(s&&(r.bindBuffer(r.PIXEL_PACK_BUFFER,o),r.bufferData(r.PIXEL_PACK_BUFFER,t*n*4,r.STREAM_READ),r.readPixels(0,0,t,n,r.RGBA,r.UNSIGNED_BYTE,0),r.bindBuffer(r.PIXEL_PACK_BUFFER,null)),r.bindFramebuffer(r.FRAMEBUFFER,null),r.deleteFramebuffer(a),this.renderer.state.bindFramebuffer(r.FRAMEBUFFER,null),this.renderer.resetState(),!s)return r.deleteBuffer(o),null;let c=r.fenceSync(r.SYNC_GPU_COMMANDS_COMPLETE,0);if(r.flush(),c){for(let e=0;e<200&&r.clientWaitSync(c,0,0)===r.TIMEOUT_EXPIRED;e++)await new Promise(e=>setTimeout(e,5));r.deleteSync(c)}if(r.isContextLost())return null;let l=new Uint8Array(t*n*4);return r.bindBuffer(r.PIXEL_PACK_BUFFER,o),r.getBufferSubData(r.PIXEL_PACK_BUFFER,0,l),r.bindBuffer(r.PIXEL_PACK_BUFFER,null),r.deleteBuffer(o),l}pack(e,t,n,r){let i=this.count++;return new Promise(a=>{this.open.set(i,a),this.workers[i%this.workers.length].postMessage({id:i,pixels:e,width:t,height:n,light:r,form:this.form},[e.buffer])})}answer(e,t){this.open.get(e)?.(t),this.open.delete(e)}},_6=e=>!e.isCompressedTexture&&!e.isDataTexture&&!e.isRenderTargetTexture&&e.format===1023&&e.type===1009&&!!e.image?.width;function v6(){try{return new Worker(new URL(new URL(`blocks-worker-C_yzsw9B.js`,import.meta.url).href,``+import.meta.url),{type:`module`})}catch{return null}}var y6=11,b6=8,x6=9,S6=5,C6=.02,w6=32,T6=9;function E6(e){let[t,n]=new Uint16Array(e,0,2),r=4+t*y6*4;if(e.byteLength!==r+t*n*n)throw Error(`lamps.bin has the wrong size`);return{count:t,side:n,numbers:new Float32Array(e,4,t*y6),far:new Uint8Array(e,r)}}function eb({count:e,numbers:t,side:n,far:r},i){let a=i*b6,o=[1/0,1/0,1/0],s=[-1/0,-1/0,-1/0];for(let n=0;n<e;n++){let e=t[n*y6+10];for(let r=0;r<3;r++)o[r]=Math.min(o[r],t[n*y6+r]-e),s[r]=Math.max(s[r],t[n*y6+r]+e)}let c=o.map(e=>Math.floor(e/a)*a),l=s.map((e,t)=>Math.max(1,Math.ceil((e-c[t])/a))),[u,d,f]=l,p=new Map,m=(e,t,n)=>{let r=e+u*(t+d*n),i=p.get(r)??new Float32Array(b6**3*6);return p.set(r,i),i};for(let a=0;a<e;a++){let e=a*y6,[o,s,u,d,f,p,h,g,_,v,y]=t.subarray(e,e+y6),b=d*d+f*f+p*p>.5,x=[o,s,u].map((e,t)=>Math.max(0,Math.ceil((e-y-c[t])/i))),S=[o,s,u].map((e,t)=>Math.min(l[t]*b6-1,Math.floor((e+y-c[t])/i)));for(let e=x[2];e<=S[2];e++){let t=c[2]+e*i-u;for(let l=x[1];l<=S[1];l++){let u=c[1]+l*i-s,C=null,w=-1;for(let s=x[0];s<=S[0];s++){let x=c[0]+s*i-o,S=x*x+u*u+t*t;if(S>=y*y)continue;let T=Math.sqrt(S)||1e-4,E=b?(x*d+u*f+t*p)/T:1;if(E<=0)continue;let D=i*1.15*(u<0?Math.min(4,T/Math.max(-u,.01)):1),O=nb(r,a*n*n,n,x/T,u/T,t/T,(T-D)/y);if(O===0)continue;let ee=1-(T/y)**4,k=h*E*O*ee*ee/Math.max(S,.09);s>>3!==w&&(w=s>>3,C=m(w,l>>3,e>>3));let A=((s&7)+b6*((l&7)+b6*(e&7)))*6,Z=C;Z[A]-=k*x/T,Z[A+1]-=k*u/T,Z[A+2]-=k*t/T,Z[A+3]+=k*g,Z[A+4]+=k*_,Z[A+5]+=k*v}}}}let h=e=>{for(let t=0;t<e.length;t+=6)if(tb(e[t+3],e[t+4],e[t+5])>C6)return!0;return!1},g=[...p].filter(([,e])=>h(e)).map(([e])=>e),_=Math.max(1,Math.ceil(Math.cbrt(g.length*1.25))),v=Math.max(1,Math.ceil(g.length/(_*_))),y=_*x6,b=v*x6,x=b+v*S6,S=[y,y,x+Math.ceil(u*d*f/(y*y))],C=new Uint8Array(S[0]*S[1]*S[2]*4);return g.forEach((e,t)=>{let n=[t%_,Math.floor(t/_)%_,Math.floor(t/(_*_))];C.set([...n,255],(x*y*y+e)*4);let[r,i,a]=[e%u,Math.floor(e/u)%d,Math.floor(e/(u*d))],o=Array.from({length:8},(e,t)=>{let[n,o,s]=[r+(t&1),i+(t>>1&1),a+(t>>2)];return n<u&&o<d&&s<f?((e,t,n)=>p.get(e+u*(t+d*n)))(n,o,s):void 0});for(let e=0;e<x6;e++)for(let t=0;t<x6;t++)for(let r=0;r<x6;r++){let i=o[(r>>3)+2*(t>>3)+4*(e>>3)],a=((r&7)+b6*((t&7)+b6*(e&7)))*6,s=i?tb(i[a+3],i[a+4],i[a+5]):0,c=(n[0]*x6+r+y*(n[1]*x6+t+y*(n[2]*x6+e)))*4;for(let e=0;e<3;e++)C[c+e]=Math.round(128+(i&&s>1e-5?127*Math.max(-1,Math.min(1,i[a+e]/s)):0));if(C[c+3]=Math.min(255,Math.round(Math.log2(1+s*w6)/T6*255)),(r|t|e)&1)continue;let l=(n[0]*S6+(r>>1)+y*(n[1]*S6+(t>>1)+y*(b+n[2]*S6+(e>>1))))*4;C[l]=i&&s>1e-5?Math.min(255,Math.round(i[a+3]/s*64)):72,C[l+1]=i&&s>1e-5?Math.min(255,Math.round(i[a+5]/s*64)):48}}),{origin:c,cell:i,gridSize:l,texels:C,size:S,tintAt:b,gridAt:x}}var tb=(e,t,n)=>.2126*e+.7152*t+.0722*n;function nb(e,t,n,r,i,a,o){if(o<=0)return 1;let s=Math.abs(r)+Math.abs(i)+Math.abs(a),c=r/s,l=i/s;a<0&&([c,l]=[(1-Math.abs(l))*(c>=0?1:-1),(1-Math.abs(c))*(l>=0?1:-1)]);let u=Math.min(n-1.001,Math.max(0,(c*.5+.5)*n-.5)),d=Math.min(n-1.001,Math.max(0,(l*.5+.5)*n-.5)),[f,p]=[Math.floor(u),Math.floor(d)],[m,h]=[u-f,d-p],g=t+p*n+f,_=o*255;return(e[g]>=_?(1-m)*(1-h):0)+(e[g+1]>=_?m*(1-h):0)+(e[g+n]>=_?(1-m)*h:0)+(e[g+n+1]>=_?m*h:0)}var{CELLS:rb,STORED:ib,TINTS:ab,FINE:ob,STEPS:sb}={CELLS:b6,STORED:x6,TINTS:S6,FINE:w6,STEPS:T6},cb=.6,lb=1,ub=()=>{let e=new nn(new Uint8Array(4),1,1,1);return e.needsUpdate=!0,e},j={uLampAtlas:{value:ub()},uLampOrigin:{value:new E},uLampGrid:{value:new E},uLampSpan:{value:new E(1,0,0)},uLampNight:{value:0},uLampNear:{value:1}},db=`
uniform highp sampler3D uLampAtlas;
uniform vec3 uLampOrigin;
uniform vec3 uLampGrid;
uniform vec3 uLampSpan;
uniform float uLampNight;
uniform float uLampNear;
/** Colour times strength, and the main way to the light, shorter the more ways it comes from. */
vec3 lampField( vec3 at, out vec3 way ) {
  way = vec3( 0.0 );
  vec3 place = ( at - uLampOrigin ) / ( uLampSpan.x * ${rb}.0 );
  vec3 brick = floor( place );
  if ( any( lessThan( brick, vec3( 0.0 ) ) ) || any( greaterThanEqual( brick, uLampGrid ) ) ) return vec3( 0.0 );
  ivec3 size = textureSize( uLampAtlas, 0 );
  int i = int( brick.x + uLampGrid.x * ( brick.y + uLampGrid.y * brick.z ) );
  vec4 stored = texelFetch( uLampAtlas, ivec3( i % size.x, ( i / size.x ) % size.y, int( uLampSpan.z ) + i / ( size.x * size.y ) ), 0 );
  if ( stored.a < 0.5 ) return vec3( 0.0 );
  vec3 first = floor( stored.xyz * 255.0 + 0.5 );
  vec3 inside = place - brick;
  vec4 light = textureLod( uLampAtlas, ( first * ${ib}.0 + 0.5 + inside * ${rb}.0 ) / vec3( size ), 0.0 );
  vec2 paint = textureLod( uLampAtlas, ( first * ${ab}.0 + 0.5 + inside * ${rb/2}.0 + vec3( 0.0, 0.0, uLampSpan.y ) ) / vec3( size ), 0.0 ).rg * ( 255.0 / 64.0 );
  way = ( light.xyz * 255.0 - 128.0 ) / 127.0;
  float strength = ( exp2( light.a * ${sb}.0 ) - 1.0 ) / ${ob}.0 * uLampNight;
  return strength * max( vec3( paint.x, ( 1.0 - 0.2126 * paint.x - 0.0722 * paint.y ) / 0.7152, paint.y ), 0.0 );
}
vec3 lampLight( vec3 at, vec3 normal ) {
  if ( uLampNight <= 0.0 ) return vec3( 0.0 );
  vec3 way;
  vec3 light = lampField( at + normal * uLampSpan.x * 0.4, way );
  // Lamps on all sides leave no main direction: half of such light meets a surface at a slant. What floor and walls send back
  // reaches the sides and the undersides more than the tops.
  light *= max( dot( way, normal ), 0.0 ) + 0.25 * max( 1.0 - length( way ), 0.0 ) + 0.05 + 0.10 * ( 1.0 - max( normal.y, 0.0 ) );
  // An arm's length from a lamp a wall would burn out, with everything that hangs on it. A phone holds such spots back.
  return light / ( 1.0 + 0.45 * max( light.r, max( light.g, light.b ) ) );
}
vec3 lampGlow( vec3 at ) {
  vec3 way;
  return uLampNight <= 0.0 ? vec3( 0.0 ) : lampField( at, way ) * 0.25;
}
`;function fb(e,t){return typeof Worker>`u`?Promise.resolve(eb(E6(e),t)):new Promise((n,r)=>{let i=new Worker(new URL(new URL(`lamp-worker-E657ots0.js`,import.meta.url).href,``+import.meta.url),{type:`module`});i.onmessage=({data:e})=>{i.terminate(),n(e)},i.onerror=e=>{i.terminate(),r(Error(e.message||`the lamp worker failed`))},i.postMessage({bytes:e,cell:t})})}async function pb(e){try{let t=await fetch(e);if(!t.ok||!t.body)return null;let n=await new Response(t.body.pipeThrough(new DecompressionStream(`deflate`))).arrayBuffer(),r=E6(n),{origin:i,cell:a,gridSize:o,texels:s,size:c,tintAt:l,gridAt:u}=await fb(n,G()?lb:cb),d=new nn(s,...c);return d.format=ot,d.minFilter=d.magFilter=ct,w_()&&(d.onUpdate=()=>d.image.data=null),d.needsUpdate=!0,j.uLampAtlas.value.dispose(),j.uLampAtlas.value=d,j.uLampOrigin.value.set(...i),j.uLampGrid.value.set(...o),j.uLampSpan.value.set(a,l,u),r}catch(e){return console.warn(`The light of the lamps did not load, so only the nearest ones shine.`,e),null}}var mb=24,hb=8,gb=32;function _b(e){let t=new DataView(e),n=t.getUint16(0,!0),r=[],i=4+n*gb;for(let a=0;a<n;a++){let n=4+a*gb,o=e=>[0,4,8].map(r=>t.getFloat32(n+e+r,!0)),[s,c,l,u]=[0,2,4,6].map(e=>t.getUint16(n+24+e,!0)),d=s*c*l*hb;r.push({min:o(0),max:o(12),points:[s,c,l],roof:u===1,bytes:new Uint8Array(e,i,d)}),i+=d}if(i!==e.byteLength)throw Error(`rooms.bin has the wrong size`);return r}var vb=()=>{let e=new nn(new Uint8Array(4),1,1,1);return e.needsUpdate=!0,e},yb={uRoomAir:{value:vb()},uRoomCount:{value:0},uRoomMin:{value:Array.from({length:mb},()=>new E)},uRoomMax:{value:Array.from({length:mb},()=>new E)},uRoomSize:{value:Array.from({length:mb},()=>new c)}},bb=`
uniform highp sampler3D uRoomAir;
uniform int uRoomCount;
uniform vec3 uRoomMin[ ${mb} ];
uniform vec3 uRoomMax[ ${mb} ];
uniform vec4 uRoomSize[ ${mb} ];
varying vec4 vRoomA;
varying vec4 vRoomB;
varying float vRoomShare;
void roomAir( vec3 at ) {
  vRoomA = vec4( 0.0 );
  vRoomB = vec4( 0.0, 0.0, 1.0, 1.0 );
  vRoomShare = 0.0;
  // Rooms come before the roofs they may lie under, and the first one counts.
  float best = ${.35.toFixed(2)};
  int room = - 1;
  for ( int i = 0; i < ${mb}; i ++ ) {
    if ( i >= uRoomCount ) break;
    vec3 off = max( uRoomMin[ i ] - at, at - uRoomMax[ i ] );
    float away = max( max( off.x, max( off.y, off.z ) ), 0.0 );
    if ( away < best ) { best = away; room = i; }
  }
  if ( room < 0 ) return;
  vec4 size = uRoomSize[ room ];
  vec3 cells = clamp( ( at - uRoomMin[ room ] ) / ( uRoomMax[ room ] - uRoomMin[ room ] ) * size.xyz, vec3( 0.5 ), size.xyz - 0.5 );
  cells.z += size.w < 0.0 ? - size.w - 1.0 : size.w;
  vec3 whole = vec3( textureSize( uRoomAir, 0 ) );
  vec4 a = textureLod( uRoomAir, cells / whole, 0.0 );
  vec4 b = textureLod( uRoomAir, ( cells + vec3( 0.0, whole.y * 0.5, 0.0 ) ) / whole, 0.0 );
  vRoomA = a * a;
  vRoomB = vec4( b.xy * b.xy, b.zw * ( 255.0 / 64.0 ) );
  vRoomShare = ( 1.0 - clamp( best / ${.35.toFixed(2)}, 0.0, 1.0 ) ) * ( size.w < 0.0 ? - 1.0 : 1.0 );
}
`;async function xb(e){try{let t=await fetch(e);return!t.ok||!t.body?null:_b(await new Response(t.body.pipeThrough(new DecompressionStream(`deflate`))).arrayBuffer())}catch(e){return console.warn(`The light inside the rooms did not load, so people there are lit more simply.`,e),null}}var Q={uBakeTint:{value:new F(1,1,1)},uBakeSun:{value:1},uBakeScale:{value:1},uBakeGround:{value:null},uBakeBounds:{value:new c(0,0,1,1)},uBakeOpen:{value:new F(1,1,1)},uBakeFine:{value:1},uBakeSky:{value:1},uBakeCity:{value:1}},Sb={map:``,vertex:`attribute vec4 aLight;
varying vec4 vLight;
`,ground:`varying vec3 vGround;
uniform vec4 uBakeBounds;
${bb}`},Cb={map:``,vertex:`vLight = aLight;
`,ground:`{
    vec4 lightAnchor = vec4( transformed, 1.0 );
    #ifdef USE_INSTANCING
      lightAnchor = instanceMatrix * lightAnchor;
    #endif
    lightAnchor = modelMatrix * lightAnchor;
    vGround = vec3( ( lightAnchor.xz - uBakeBounds.xy ) / ( uBakeBounds.zw - uBakeBounds.xy ), 1.0 );
    // A colour above white stands for the lamps of the room that the thing is in, see props.ts.
    #ifdef USE_INSTANCING_COLOR
      vGround.z = max( instanceColor.r, 1.0 );
    #endif
    roomAir( lightAnchor.xyz );
  }
`},wb={map:`
    #define BAKE_FIXED
    #define BAKE_SUN_MAP
    uniform sampler2D uBakeSunMap;
    vec4 bakeTexel;
    vec4 bakedLight() { return vec4( bakeSeen( bakeTexel.rgb * bakeTexel.rgb * uBakeScale ), texture2D( uBakeSunMap, vLightMapUv ).r ); }`,vertex:`
    #define BAKE_FIXED
    varying vec4 vLight;
    vec4 bakedLight() { return vec4( bakeSeen( vLight.rgb * vLight.rgb * uBakeScale ), vLight.a ); }`,ground:`
    #define BAKE_MOVING
    varying vec3 vGround;
    
varying vec4 vRoomA;
varying vec4 vRoomB;
varying float vRoomShare;
vec3 roomLight( vec3 n ) {
  vec3 from = vec3( n.x > 0.0 ? vRoomA.x : vRoomA.y, n.y > 0.0 ? vRoomA.z : vRoomA.w, n.z > 0.0 ? vRoomB.x : vRoomB.y );
  vec3 tint = vec3( vRoomB.z, ( 1.0 - 0.2126 * vRoomB.z - 0.0722 * vRoomB.w ) / 0.7152, vRoomB.w );
  return bakeSeen( dot( n * n, from ) * max( tint, 0.0 ) * uBakeScale ) * ( vRoomShare < 0.0 ? uBakeTint : vec3( 1.0 ) );
}

    #define vGroundUv vGround.xy
    uniform sampler2D uBakeGround;
    uniform float uBakePerson;
    vec4 bakedLight() {
      vec3 c = bakeHue( textureLod( uBakeGround, vGroundUv, 4.0 ).rgb );
      // The map is black where a building stands. On its floors half the light of the open sky is a fair guess.
      vec3 light = mix( uBakeOpen * 0.5, c * c * uBakeScale, smoothstep( 0.04, 0.12, max( c.r, c.g ) ) );
      return vec4( mix( uBakeOpen, light, step( 0.0, vGroundUv.x ) * step( vGroundUv.x, 1.0 ) * step( 0.0, vGroundUv.y ) * step( vGroundUv.y, 1.0 ) ), 1.0 - max( vRoomShare, 0.0 ) );
    }`},Tb=`
#define BAKE_DIM 0.28
uniform vec3 uBakeTint;
uniform vec3 uBakeOpen;
uniform float uBakeSun;
uniform float uBakeScale;
uniform float uBakeSky;
uniform float uBakeCity;
uniform float uBakeFine;
${db}
// Deep under a roof the traced light falls to one or two hundredths of the open sky, and a screen shows that as black, while eyes
// get used to it, and a phone in a gallery opens up for it. So there is a quarter of the open sky more there, fading out where there is light enough.
// This also keeps the coarse steps of a dark map from showing as clouds on a wall.
vec3 bakeSeen( vec3 light ) {
  float share = dot( light, vec3( 1.0 ) ) / dot( uBakeOpen, vec3( 1.0 ) ), dim = BAKE_DIM * ( 1.0 - 0.4 * uLampNight );
  #ifdef BAKE_WAY
    // From the road eyes are used to the daylight, and the way in behind the porch of the Main Building is dark to them, as in every photograph.
    // Whoever walks in sees it open up.
    float outside = smoothstep( 20.0, 26.0, cameraPosition.z );
    // At night the same holds for whoever stands in the corridors, whose eyes are open three times as wide as in the lobby.
    light *= mix( mix( 1.0, 0.42, uLampNight * ( 1.0 - uLampNear ) ), mix( 0.16, 0.32, uLampNight ), outside );
    dim *= mix( 1.0, 0.12, outside );
  #endif
  return light + uBakeOpen * dim * exp( - 6.5 * share );
}
// Eight bits for each colour are too few for the faint tints of light, and packing makes them coarser. So the maps keep every colour three
// times as far from grey as it is, see show() in blender/fit_light.py.
vec3 bakeHue( vec3 stored ) { float grey = dot( stored, vec3( 0.33333 ) ); return grey + ( stored - grey ) * 0.33333; }
/**
 * A light map from close by. Its points are a hand wide and would show as squares, so they are read with a rounder filter. Packing leaves a
 * trace of false colour, which a look at the neighbourhood takes out without taking the tint that a sunlit wall throws on its surroundings.
 */
vec4 bakeRead( sampler2D map, vec2 uv ) {
  vec2 size = vec2( textureSize( map, 0 ) ), dx = dFdx( uv ) * size, dy = dFdy( uv ) * size;
  float level = 0.5 * log2( max( max( dot( dx, dx ), dot( dy, dy ) ), 1e-8 ) );
  vec4 texel = texture2D( map, uv );
  if ( uBakeFine < 0.5 || level > 2.0 ) return vec4( bakeHue( texel.rgb ), texel.a );
  if ( level < 0.0 ) {
    vec2 at = uv * size - 0.5, f = fract( at ), i = at - f + 0.5;
    vec2 g0 = ( 1.0 - f ) * ( 1.0 - f ) * ( 1.0 - f ) / 6.0, g1 = ( 4.0 - 6.0 * f * f + 3.0 * f * f * f ) / 6.0;
    vec2 g3 = f * f * f / 6.0, low = g0 + g1, high = 1.0 - low;
    vec2 a = ( i - 1.0 + g1 / low ) / size, b = ( i + 1.0 + g3 / high ) / size;
    vec4 smoothed = low.y * ( low.x * textureLod( map, a, 0.0 ) + high.x * textureLod( map, vec2( b.x, a.y ), 0.0 ) )
      + high.y * ( low.x * textureLod( map, vec2( a.x, b.y ), 0.0 ) + high.x * textureLod( map, b, 0.0 ) );
    texel = mix( texel, smoothed, min( 1.0, - level ) );
  }
  texel.rgb = bakeHue( texel.rgb );
  const vec3 eye = vec3( 0.3, 0.55, 0.15 );
  vec4 nearby = textureLod( map, uv, 2.8 );
  nearby.rgb = bakeHue( nearby.rgb );
  vec3 wide = nearby.rgb;
  // The wear comes in a few steps only, which show as squares. Around each patch the map is clean, and that must not brighten its edge.
  texel.a = min( mix( texel.a, nearby.a, 0.6 * ( 1.0 - max( level, 0.0 ) * 0.5 ) ), max( texel.a, 0.53 ) );
  float bright = dot( texel.rgb, eye ), around = max( dot( wide, eye ), 0.01 );
  // Next to the edge of a patch the wide look meets other walls, and there it counts for less.
  float same = 1.0 - smoothstep( 0.25, 0.6, abs( bright - around ) / max( bright, around ) );
  texel.rgb = mix( texel.rgb, wide / around * bright, 0.4 * same );
  return texel;
}
vec3 lampsAt() { return cameraPosition - vViewPosition * mat3( viewMatrix ); }
/** The light of the lamps on the point that is being drawn. */
vec3 lampsHere( vec3 normal ) { return lampLight( lampsAt(), inverseTransformDirection( normal, viewMatrix ) ); }
/** How far a place lies outside an open court, given by its middle and half its width and depth, and how much a surface there looks into it. */
void bakeCourt( vec4 court, vec3 at, vec3 normal, inout float far, inout float facing ) {
  vec2 off = at.xz - court.xy, past = abs( off ) - court.zw;
  float d = max( past.x, past.y );
  vec2 away = sign( off ) * normal.xz;
  if ( d < far ) { far = d; facing = past.x > past.y ? - away.x : - away.y; }
  // At the corners of a court a wall of the corridor belongs to both of its sides.
  if ( ( past.x > - 0.05 && away.x > 0.5 || past.y > - 0.05 && away.y > 0.5 ) && d < 1.0 && d > - 0.05 ) facing = - 1.0;
}
/**
 * 0 in the three courts and on what looks out into them: parapets, edges of the slabs, outer sides of the posts, the lift shaft and the walls
 * of the canteen. 1 in the galleries, in the recess of the lift and on everything that looks away from the courts.
 */
float bakeRoofed( vec3 at, vec3 normal ) {
  // The recess of the lift, the side of the post next to it, and floor and ceiling up to the corner of the canteen.
  if ( at.x > -14.06 && at.x < -11.94 && at.z > -13.7 || at.x > -14.4 && ( at.x < 10.3 && at.z > -10.15 && abs( normal.y ) > 0.5 || at.x < -9.6 && at.z > -10.1 && normal.x > 0.5 ) ) return 1.0;
  float far = 1000.0, facing = 0.0;
  bakeCourt( vec4( -32.05, -21.65, 22.45, 11.55 ), at, normal, far, facing );
  bakeCourt( vec4( 17.075, -20.2, 7.025, 10.1 ), at, normal, far, facing );
  bakeCourt( vec4( 48.65, -20.2, 6.85, 10.1 ), at, normal, far, facing );
  if ( facing < - 0.5 ) return step( - 0.05, far );
  return mix( smoothstep( 0.05, 0.3, far ), smoothstep( 0.40, 0.48, far ), smoothstep( 0.3, 0.7, facing ) );
}
/**
 * 1 under the roofs of the Main Building, 0 outside. What reaches its corridors has met cream walls and sunlit concrete first, and a camera in there
 * sets its white by that light: in the pictures of the corridors ceilings are cream and the floor is a green grey, never blue.
 */
float bakeHall( vec3 at, vec3 light, vec3 normal ) {
  #ifdef BAKE_WAY
    return 1.0;
  #endif
  if ( abs( at.x ) > 69.0 || at.z < -36.8 || at.y < -1.7 || at.y > 12.95 || at.z > ( abs( at.x ) < 9.74 ? 1.8 : at.y < 2.4 && abs( at.x ) > 58.2 ? -3.6 : -6.8 ) ) return 0.0;
  return bakeRoofed( at, normal ) * ( 1.0 - smoothstep( 0.16, 0.50, dot( light, vec3( 1.0 ) ) / dot( uBakeOpen, vec3( 1.0 ) ) ) );
}
/** The colour of that light by day, and under the tubes at night. Ceilings (over = 1) have cream paint themselves and turned yellow in it. */
vec3 bakeCream( float over ) {
  #ifdef BAKE_WAY
    over = 0.0; // the ceiling of the lobby is white
  #endif
  return mix( mix( vec3( 1.14, 0.98, 0.81 ), vec3( 1.05, 0.99, 0.95 ), smoothstep( 0.6, 0.9, over ) ), vec3( 1.07, 0.99, 0.91 ), uLampNight );
}
float bakeGrey( vec3 light ) { return dot( light, vec3( 0.3, 0.55, 0.15 ) ); }
/** uBakeSky and uBakeTint for this point. */
float bakeSky;
vec3 bakeTint;
#ifdef BAKE_ROOMS
  uniform vec3 uBakeRooms[ BAKE_ROOMS * 2 ];
  uniform vec3 uBakeTintOut;
#endif
void findRoom() {
  bakeSky = uBakeSky;
  bakeTint = uBakeTint;
  #if defined( BAKE_CLOTH ) && ! defined( BAKE_ROOMS )
    // From below tent cloth was traced with the sun of the morning shining through it. The night has nothing like that.
    bakeTint *= 1.0 - 0.65 * uLampNight;
  #endif
  #ifdef BAKE_ROOMS
    // Stalls and tables in the yard were traced together with the shops, but they get dark in the evening.
    vec3 at = lampsAt();
    bool inside = false;
    for ( int i = 0; i < BAKE_ROOMS; i ++ ) inside = inside || all( greaterThan( at, uBakeRooms[ i * 2 ] ) ) && all( lessThan( at, uBakeRooms[ i * 2 + 1 ] ) );
    if ( ! inside ) {
      bakeTint = uBakeTintOut;
      #ifdef BAKE_CLOTH
        bakeTint *= 1.0 - 0.65 * uLampNight;
      #endif
      bakeSky = uLampNight;
    }
  #endif
}
`,Eb=`#include <color_fragment>
bakeTexel = bakeRead( lightMap, vLightMapUv );
float bakeWear = bakeTexel.a * 2.0;
diffuseColor.rgb *= bakeWear * mix( vec3( 1.0, 0.93, 0.82 ), vec3( 1.0 ), smoothstep( 0.35, 0.95, bakeWear ) );`,e8=`vDirectionalShadowCoord[ i ] ) : 1.0;`,t8=`getPointLightInfo( pointLight, geometryPosition, directLight );`,n8=`#if ( NUM_SPOT_LIGHTS > 0 ) && defined( RE_Direct )`,r8=n.lights_fragment_begin.replace(n8,`reflectedLight.directDiffuse *= uLampNear;
#ifdef BAKE_MOVING
  // Where the light of the room is known the real-time lamps only make the highlights as well.
  reflectedLight.directDiffuse *= 1.0 - max( vRoomShare, 0.0 );
#endif
${n8}`).replace(`vec3 geometryPosition = - vViewPosition;`,`vec4 bakeLight = bakedLight();
findRoom();
vec3 geometryPosition = - vViewPosition;`).replace(e8,`${e8}
      {
        // Past the edge of the shadow map the baked sun decides.
        vec2 bakeEdge = abs( vDirectionalShadowCoord[ i ].xy / vDirectionalShadowCoord[ i ].w * 2.0 - 1.0 );
        directLight.color *= mix( 1.0, bakeLight.a, uBakeSun * smoothstep( 0.86, 0.99, max( bakeEdge.x, bakeEdge.y ) ) );
        #ifdef BAKE_SUN_MAP
          // Real-time shadows leak at the foot of a wall. Where the traced map knows no sun at all, there is none.
          // In rooms it takes more than the trace that creeps in along the joint of wall and ceiling.
          directLight.color *= mix( 1.0, smoothstep( mix( 0.12, 0.004, bakeSky ), mix( 0.35, 0.05, bakeSky ), bakeLight.a ), uBakeSun );
        #elif defined( BAKE_FIXED )
          // Small parts know it only at their corners, which is enough in rooms: without this the sun draws a saw-tooth line under the ceiling.
          directLight.color *= mix( 1.0, smoothstep( 0.004, 0.05, bakeLight.a ), uBakeSun * ( 1.0 - bakeSky ) );
        #endif
      }`).replaceAll(`RE_Direct( directLight,`,`if ( directLight.visible ) RE_Direct( directLight,`).replace(t8,`directLight.visible = false;
directLight.color = vec3( 0.0 );
if ( any( greaterThan( pointLight.color, vec3( 0.0 ) ) ) ) ${t8}
#ifdef BAKE_FIXED
directLight.color *= bakeSky;
#endif`),i8=`irradiance += getIBLIrradiance( geometryNormal );`,a8=`clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness );`,o8=e=>`clearcoatRadiance += getIBLRadiance( geometryViewDir, geometryClearcoatNormal, material.clearcoatRoughness ) * clamp( ${e}, 0.0, 1.0 );`,s8={fixed:n.lights_fragment_maps.replace(`irradiance += lightMapIrradiance;`,``).replace(i8,`vec3 bakeFound = bakeLight.rgb * bakeTint * PI;
    if ( bakeSky * uLampNight > 0.0 ) bakeFound += lampsHere( geometryNormal ) * bakeSky;
    vec3 bakeFace = inverseTransformDirection( geometryNormal, viewMatrix );
    float bakeIn = bakeHall( lampsAt(), bakeLight.rgb, bakeFace ), bakeOver = - bakeFace.y;
    if ( bakeIn > 0.0 ) {
      // Eyes open up a little more in there.
      bakeFound += bakeIn * bakeSky * 0.05 * bakeGrey( uBakeOpen * bakeTint ) * PI;
      // The fittings keep the light of the tubes off the ceiling. It gets what floor and walls send back.
      if ( bakeSky * uLampNight > 0.0 && bakeOver > 0.6 ) bakeFound += bakeIn * ( 0.5 * lampLight( lampsAt() - vec3( 0.0, 1.5, 0.0 ), vec3( 0.0, 1.0, 0.0 ) ) - 0.6 * lampsHere( geometryNormal ) );
      // The bright lobby is drawn with a third of the exposure of the night. Seen from there the corridors beside it would be black, which no eye would see so.
      bakeFound *= 1.0 + 1.9 * bakeIn * uLampNight * uLampNear * smoothstep( 5.5, 11.0, abs( lampsAt().x ) ) * bakeSky;
      reflectedLight.directSpecular *= 1.0 - 0.6 * bakeIn * uLampNight; // cold smears of the tubes on the paint
      bakeFound = mix( bakeFound, bakeGrey( bakeFound ) * bakeCream( bakeOver ), 0.93 * bakeIn );
    }
    irradiance += bakeFound;`).replace(`radiance += iblRadiance;`,`radiance += mix( bakeLight.rgb * 0.2, iblRadiance * clamp( dot( bakeLight.rgb, vec3( 0.6 ) ) / dot( uBakeOpen, vec3( 1.0 ) ) + 0.12, 0.0, 1.0 ), bakeSky );
radiance = mix( radiance, bakeGrey( radiance ) * bakeCream( bakeOver ) * 0.7, bakeIn );`).replace(a8,o8(`dot( bakeLight.rgb, vec3( 0.6 ) ) / dot( uBakeOpen, vec3( 1.0 ) ) + 0.12`)),moving:n.lights_fragment_maps.replace(i8,`
    vec3 bakeShare = bakeLight.rgb / uBakeOpen;
    // Under a roof the floor sees little sky, but a person still sees all of it that is near the horizon. For a roof that leaves
    // the share g on the floor, this is what remains for something upright.
    float bakeFloor = clamp( dot( bakeShare, vec3( 0.3333 ) ), 0.001, 1.0 );
    float bakeUpright = 0.6366 * ( asin( sqrt( bakeFloor ) ) + sqrt( bakeFloor * ( 1.0 - bakeFloor ) ) );
    float bakeSide = 1.0 - max( inverseTransformDirection( geometryNormal, viewMatrix ).y, 0.0 );
    bakeShare *= mix( 1.0, bakeUpright / bakeFloor, uBakePerson * bakeSide );
    vec3 bakeWay = inverseTransformDirection( geometryNormal, viewMatrix );
    #ifdef SKIN_COVER
      // By day. At night the lamps do this.
      skinCover = max( abs( vRoomShare ), ( 1.0 - smoothstep( 0.25, 0.75, bakeFloor ) ) ) * ( vRoomShare > 0.0 ? 1.0 : 1.0 - uLampNight );
    #endif
    vec3 bakeOut = getIBLIrradiance( geometryNormal ) * clamp( bakeShare * 0.92 + 0.10, vec3( 0.0 ), vec3( 1.35 ) ) * vGround.z * uBakeCity;
    vec3 bakeRoom = vRoomShare == 0.0 ? bakeOut : roomLight( bakeWay ) * PI;
    // Under a roof in the open more light comes in low between the pillars than the points in the air know.
    if ( vRoomShare < 0.0 ) bakeRoom = max( bakeRoom, bakeOut * 0.85 );
    vec3 bakeHere = mix( bakeOut, bakeRoom, abs( vRoomShare ) );
    #ifdef SKIN_COVER
      // Below a roof light comes from both open sides. A nose that points along the roof would be a dark patch in the middle of a face; in truth the cheeks light it.
      if ( skinCover > 0.02 ) {
        vec3 bakeAside = vec3( viewMatrix[ 0 ].x, viewMatrix[ 1 ].x, viewMatrix[ 2 ].x );
        vec3 bakeSides = vRoomShare == 0.0 ? 0.5 * ( getIBLIrradiance( vec3( 1.0, 0.0, 0.0 ) ) + getIBLIrradiance( vec3( -1.0, 0.0, 0.0 ) ) ) * clamp( bakeShare * 0.92 + 0.10, vec3( 0.0 ), vec3( 1.35 ) ) * vGround.z * uBakeCity : 0.5 * ( roomLight( bakeAside ) + roomLight( - bakeAside ) ) * PI;
        bakeHere = mix( bakeHere, max( bakeHere, 0.94 * bakeSides ), 0.75 * skinCover );
      }
    #endif
    irradiance += bakeHere;
    // Rooms have their lamps in that light already.
    float bakeOutside = 1.0 - max( vRoomShare, 0.0 );
    // Goods in a shop keep the light of its lamps while the visitor is in there. People have the real-time lamps then.
    float bakeLamps = ( vGround.z > 1.001 ? 1.3 : 1.0 - uLampNear ) * bakeOutside;
    if ( uLampNight * bakeLamps > 0.0 ) irradiance += lampsHere( geometryNormal ) * bakeLamps;
    // What the lamps throw on the floor and on others comes back from below and from the sides. Faces live on it.
    if ( uLampNight * uBakePerson * bakeOutside > 0.0 ) irradiance += lampLight( lampsAt(), vec3( 0.0, 1.0, 0.0 ) ) * ( 0.42 + 0.30 * bakeSide ) * mix( 0.35, 1.0, uLampNear ) * uBakePerson * bakeOutside * vec3( 1.0, 0.95, 0.88 );`).replace(`radiance += iblRadiance;`,`vec3 bakeMirror = iblRadiance * clamp( bakeFloor * 1.2 + 0.1, 0.0, 1.0 );
    if ( vRoomShare > 0.0 ) bakeMirror = mix( bakeMirror, roomLight( inverseTransformDirection( reflect( - geometryViewDir, geometryNormal ), viewMatrix ) ) * 0.8, vRoomShare );
    radiance += bakeMirror;`).replace(a8,o8(`( bakeFloor * 1.2 + 0.1 ) * bakeOutside`))};function c8(e,t,n){let r=e.onBeforeCompile,i=e.customProgramCacheKey();e.onBeforeCompile=(i,a)=>{r.call(e,i,a),Object.assign(i.uniforms,Q,j,t===`ground`?yb:{},n),i.vertexShader=Sb[t]+i.vertexShader.replace(`#include <project_vertex>`,`#include <project_vertex>
${Cb[t]}`),i.fragmentShader=i.fragmentShader.replace(`#include <lights_physical_pars_fragment>`,`#include <lights_physical_pars_fragment>
${Tb}${wb[t]}`).replace(`#include <lights_fragment_begin>`,r8).replace(`#include <lights_fragment_maps>`,s8[t===`ground`?`moving`:`fixed`]).replace(`#include <opaque_fragment>`,`outgoingLight = min( outgoingLight, vec3( 14.0 ) );
#include <opaque_fragment>`),t===`map`&&(i.fragmentShader=i.fragmentShader.replace(`#include <color_fragment>`,Eb)),t===`ground`&&(i.fragmentShader=i.fragmentShader.replace(`#include <color_fragment>`,`#include <color_fragment>
diffuseColor.rgb /= vGround.z;`))},e.customProgramCacheKey=()=>`${i}|light-${t}`,e.needsUpdate=!0}var l8=e=>[`light/${e}.webp`,`light/${e}_sun.webp`],u8=(e,t=[])=>{let n=new Set([...t,...e.later.flatMap(e=>e.maps)]),r=Object.entries(e.light?.maps??{}).filter(([e])=>!n.has(e)).map(([,e])=>e);return[...new Set(r)].flatMap(l8)},d8=class{files;rooms;cache=new Map;textures=new Map;standing=new WeakSet;groups=[];constructor(e,t=[]){this.files=e,this.rooms=t,e&&(this.groups=[...Object.keys(e.maps),...e.indoor].sort((e,t)=>t.length-e.length),Q.uBakeScale.value=e.scale,Q.uBakeBounds.value.set(...e.bounds))}async add(e,t){let n=+!!G();for(let r of e){for(let[e,i]of this.mapFiles([r]).entries()){if(this.textures.has(i))continue;let r=await i4(t(i),i,{grey:e===1,halve:n});r.channel=1,r.anisotropy=4,w_()&&e1(r),this.textures.set(i,r)}r===`ground`&&(Q.uBakeGround.value=this.textures.get(this.mapFiles([`ground`])[0])??null)}}async refine(e,t,n){let r=this.textures.get(e);if(!r)return;let i=await i4(t,e);await n(),m6([r],i.image)}pictures(e){return this.mapFiles(e).flatMap(e=>this.textures.get(e)??[])}mapFiles(e){return[...new Set(e.map(e=>this.files?.maps[e]??``))].filter(e=>e!==``).flatMap(l8)}light(e){if(!this.files)return;let{geometry:t}=e,n=this.groups.find(t=>dn(e,t)),[r,i]=[t.getAttribute(`uv1`),t.getAttribute(`uv2`)],a=t.getAttribute(`_light`),o=a||r&&i?`vertex`:r&&n&&this.files.maps[n]?`map`:null;if(!o)return;if(o===`vertex`){t.setAttribute(`aLight`,a??function(e,t){let n=new Uint8Array(e.count*4);for(let r=0;r<e.count;r++)[e.getX(r),e.getY(r),t.getX(r),t.getY(r)].forEach((e,t)=>n[r*4+t]=Math.round(Math.min(1,Math.max(0,e))*255));return new N(n,4,!0)}(r,i));for(let e of[`uv1`,`uv2`,`_light`])t.deleteAttribute(e)}let s=e=>ln(e)?this.variant(e,o,n??``):e;e.material=Array.isArray(e.material)?e.material.map(s):s(e.material)}stand(e,t=e.isSkinnedMesh===!0){if(Q.uBakeGround.value)for(let n of L(e))ln(n)&&!this.standing.has(n)&&(this.standing.add(n),c8(n,`ground`,{uBakePerson:{value:+!!t}}))}dispose(){this.textures.forEach(e=>e.dispose()),this.cache.forEach(e=>e.dispose()),Q.uBakeGround.value=null}variant(e,t,n){let r=this.files?.indoor.includes(n)??!1,i=`${e.uuid}|${t}|${t===`map`||n===`ground`?n:r&&n.startsWith(`unlad_in`)?`yard`:n.startsWith(`entrance_in`)?`way`:r}`,a=this.cache.get(i);if(a)return a;let o=e.clone();o.name=e.name,o.userData={...o.userData,group:n};let s={},c=r&&n.startsWith(`unlad_in`)?this.rooms.filter(({name:e})=>/unlad|cafe/i.test(e)):[];if(c.length>0&&(s.uBakeRooms={value:c.flatMap(({min:e,max:t})=>[new E(...e).subScalar(.4),new E(...t).addScalar(.4)])},s.uBakeTintOut=Q.uBakeTint,o.defines={...o.defines,BAKE_ROOMS:c.length}),e.name===`fabric`&&t===`vertex`&&(!r||c.length>0)&&(o.defines={...o.defines,BAKE_CLOTH:1}),n.startsWith(`entrance_in`)&&(o.defines={...o.defines,BAKE_WAY:1}),r&&Object.assign(s,{uBakeTint:{value:new F(1,1,1)},uBakeSky:{value:0}}),t===`map`&&this.files){let[e,t]=this.mapFiles([n]);o.lightMap=this.textures.get(e)??null,s.uBakeSunMap={value:this.textures.get(t)??null}}return c8(o,t,s),this.cache.set(i,o),o}},f8=new E(0,-1,0),p8=class e{bounds=new me;bvh;ray=new le;segment=new _t;box=new me;triPoint=new E;capPoint=new E;push=new E;constructor(e){this.bvh=new _e(e),this.bvh.getBoundingBox(this.bounds)}static extractFrom(t){let n=[];for(let e of t)e.updateMatrixWorld(!0),e.traverse(e=>{I(e)&&un(e,/^COL_/)&&n.push(e)});if(n.length===0)throw Error(`The campus has no COL_* meshes, so there is no ground to walk on.`);let r=new e(function(e){let t=0;for(let n of e)t+=n.geometry.index?.count??n.geometry.getAttribute(`position`).count;let n=new Float32Array(t*3),r=new E,i=0;for(let t of e){let e=t.geometry.getAttribute(`position`),a=t.geometry.index,o=a?.count??e.count;for(let s=0;s<o;s++)r.fromBufferAttribute(e,a?a.getX(s):s).applyMatrix4(t.matrixWorld),n[i++]=r.x,n[i++]=r.y,n[i++]=r.z}return new M().setAttribute(`position`,new N(n,3))}(n));for(let e of n)e.removeFromParent(),e.geometry.dispose();return r}ground(e,t,n,r=1/0){this.ray.origin.set(e,t,n),this.ray.direction.copy(f8);let i=this.bvh.raycastFirst(this.ray,2,0,r);return i?{y:i.point.y,normalY:Math.abs(i.face?.normal.y??1)}:null}distance(e,t,n){return this.ray.origin.copy(e),this.ray.direction.copy(t),this.bvh.raycastFirst(this.ray,2,0,n)?.distance??n}resolveWalls(e,t,n,r){let{segment:i,box:a,triPoint:o,capPoint:s,push:c}=this,l=!1;for(let u=0;u<4;u++){i.start.set(e.x,e.y+n+t,e.z),i.end.set(e.x,e.y+r-t,e.z),a.makeEmpty().expandByPoint(i.start).expandByPoint(i.end).expandByScalar(t);let u=!1;if(this.bvh.shapecast({intersectsBounds:e=>e.intersectsBox(a),intersectsTriangle:n=>{let r=n.closestPointToSegment(i,o,s);return r>=t-1e-5||(c.subVectors(s,o).setY(0),c.lengthSq()<1e-8&&(n.getNormal(c).setY(0),c.lengthSq()<1e-4))||(c.normalize().multiplyScalar(t-r),i.start.add(c),i.end.add(c),a.translate(c),e.add(c),u=!0),!1}}),!u)break;l=!0}return l}dispose(){this.bvh.geometry.dispose()}},m8=1/90,h8=5,g8=3,_8=.7,v8=4.6,y8=9.81,b8=5.2,x8=.05,S8=160,C8=class{long;high;columns;rows;phase;points;before;threads=[];force;clock=0;left=0;constructor(e,t,n=13,r=7,i=0){this.long=e,this.high=t,this.columns=n,this.rows=r,this.phase=i;let a=n*r;this.points=new Float32Array(a*3),this.force=new Float32Array(a*3);let o=(e,t)=>t*n+e;for(let a=0;a<r;a++)for(let s=0;s<n;s++){let c=s/(n-1)*e;this.points.set([c*.75,-(a/(r-1))*t-c*.6,.1*c*Math.sin(c*5+i)],o(s,a)*3);let l=(i,a,o)=>{let[s,c]=[i%n,Math.floor(i/n)],[l,u]=[a%n,Math.floor(a/n)];this.threads.push({a:i,b:a,stiff:o,length:Math.hypot((l-s)/(n-1)*e,(u-c)/(r-1)*t)})};s+1<n&&l(o(s,a),o(s+1,a),1),a+1<r&&l(o(s,a),o(s,a+1),1),s+1<n&&a+1<r&&(l(o(s,a),o(s+1,a+1),.35),l(o(s+1,a),o(s,a+1),.35)),s+2<n&&l(o(s,a),o(s+2,a),.08),a+2<r&&l(o(s,a),o(s,a+2),.12)}this.before=this.points.slice()}move(e,t,[n,r]){for(this.left=Math.min(this.left+e,m8*h8);this.left>=m8;)this.left-=m8,this.clock+=m8,this.step(_8+v8*t,n,r)}step(e,t,n){let{points:r,before:i,force:a,columns:o,rows:s}=this,c=this.clock,l=.22*Math.sin(c*.9+this.phase)+.14*Math.sin(c*2.3+this.phase*2),u=t*Math.cos(l)-n*Math.sin(l),d=n*Math.cos(l)+t*Math.sin(l);a.fill(0);for(let t=0;t+1<s;t++)for(let n=0;n+1<o;n++){let s=(t*o+n)*3,l=s+3,f=s+o*3,p=f+3,m=r[p]-r[s],h=r[p+1]-r[s+1],g=r[p+2]-r[s+2],_=r[f]-r[l],v=r[f+1]-r[l+1],y=r[f+2]-r[l+2],b=h*y-g*v,x=g*_-m*y,S=m*v-h*_,C=Math.sqrt(b*b+x*x+S*S)||1e-9;b/=C,x/=C,S/=C;let w=n/(o-1),T=.32*e*Math.sin(w*7-c*(2.2+e*1.7)+t*.35+this.phase),E=u*e-d*T-(r[s]-i[s]+r[p]-i[p])*.5/m8,D=.12*e*Math.sin(c*1.7+w*3)-(r[s+1]-i[s+1]+r[p+1]-i[p+1])*.5/m8,O=d*e+u*T-(r[s+2]-i[s+2]+r[p+2]-i[p+2])*.5/m8,ee=E*b+D*x+O*S,k=Math.sqrt(E*E+D*D+O*O),A=b8*Math.abs(ee)*ee/4,Z=b8*x8*k/4;for(let e=0;e<4;e++){let t=e===0?s:e===1?l:e===2?f:p;a[t]+=b*A+E*Z,a[t+1]+=x*A+D*Z,a[t+2]+=S*A+O*Z}}for(let e=0;e<r.length;e+=3){let t=e/3%o;if(t===0)continue;let n=(t===o-1?2:1)*(e/3<o||e/3>=o*(s-1)?2:1);for(let t=0;t<3;t++){let o=w8((r[e+t]-i[e+t])*.998+(a[e+t]*n-(t===1?y8:0))*m8*m8,.09);i[e+t]=r[e+t],r[e+t]+=o}}for(let e=0;e<g8;e++)for(let e=0;e<this.threads.length;e++){let t=this.threads[e],n=t.a*3,i=t.b*3,a=t.a%o===0?0:1,s=t.b%o===0?0:1;if(a+s===0)continue;let c=r[i]-r[n],l=r[i+1]-r[n+1],u=r[i+2]-r[n+2],d=Math.sqrt(c*c+l*l+u*u)||1e-9,f=t.stiff*(d-t.length)/d/(a+s);r[n]+=c*f*a,r[n+1]+=l*f*a,r[n+2]+=u*f*a,r[i]-=c*f*s,r[i+1]-=l*f*s,r[i+2]-=u*f*s}}},w8=(e,t)=>e>t?t:e<-t?-t:e,T8={flag_ph:[2,1],flag_neu:[1.8,1.2]},E8=[[-292.9,175.4],[-290.2,174.4],[-287.6,173.4]],ex=[2.2,1.35],tx=4,nx=class{root=new b;flags=[];frustum=new g;matrix=new u;constructor(e,t){this.root.name=`flags`,e.updateMatrixWorld(!0);for(let[n,[r,i]]of Object.entries(T8)){let[a]=t[n]??[],o=e.getObjectByName(n),s=null;o?.traverse(e=>{I(e)&&L(e)[0].name.startsWith(`STREET_flag`)&&(s=e)}),a&&o&&s&&this.fly(s,o,a,r,i)}}fly(e,t,[n,r,i,a,o],s,c){let l=t.matrixWorld.clone().invert().multiply(e.matrixWorld),u=e.geometry.getAttribute(`position`),d=e.geometry.getAttribute(`uv`),f=new E,p=-1/0,m={at:new E,u:0,v:0},h=[1/0,1/0,-1/0,-1/0];for(let e=0;e<u.count;e++){f.fromBufferAttribute(u,e).applyMatrix4(l);let[t,n]=[d.getX(e),d.getY(e)];h[0]=Math.min(h[0],t),h[1]=Math.min(h[1],n),h[2]=Math.max(h[2],t),h[3]=Math.max(h[3],n);let r=f.y-3*Math.hypot(f.x,f.z);r<=p||(p=r,m.at.copy(f),[m.u,m.v]=[t,n])}let[g,_,v,y]=h,[b,x]=Math.abs(m.u-g)<Math.abs(m.u-v)?[g,v]:[v,g],[S,C]=Math.abs(m.v-_)<Math.abs(m.v-y)?[_,y]:[y,_],w=new C8(s*o,c*o,13,7,s*3),T=new P().setFromAxisAngle(new E(0,1,0),a),D=m.at.clone().multiplyScalar(o).applyQuaternion(T).add(f.set(n,r,i)),O=e.material;this.hang(w,O,[b,S,x,C],D.set(n,D.y,i),Math.hypot(m.at.x,m.at.z)*o),e.removeFromParent()}take(e,t){e.updateMatrixWorld(!0);let[n,r]=ex,i=E8.map(()=>({top:-1/0,paint:new Map})),a=[new E,new E,new E];e.traverse(e=>{if(!I(e)||!L(e)[0].name.startsWith(`fabric`))return;let{index:t,attributes:{position:r,color:o}}=e.geometry;if(t&&o)for(let s=0;s<t.count;s+=3){a.forEach((n,i)=>n.fromBufferAttribute(r,t.getX(s+i)).applyMatrix4(e.matrixWorld));let c=E8.findIndex(([e,t])=>a.every(r=>r.x>e&&r.x<e+n+.2&&Math.abs(r.z-t)<.6));if(c<0)continue;let l=(a[0].x+a[1].x+a[2].x)/3-E8[c][0]-.06;i[c].top=Math.max(i[c].top,...a.map(e=>e.y)),i[c].paint.set(Math.floor(l/n*tx),[o.getX(t.getX(s)),o.getY(t.getX(s)),o.getZ(t.getX(s))]);for(let e of[1,2])t.setX(s+e,t.getX(s))}}),i.forEach(({top:e,paint:i},a)=>{if(i.size<tx)return;let o=new Uint8Array(16).map((e,t)=>t%4==3?255:Math.round((i.get(Math.floor(t/4))?.[t%4]??1)*255)),s=new ft(o,tx,1);s.needsUpdate=!0;let[c,l]=E8[a];t(this.hang(new C8(n,r,13,7,a*2.1),new A({name:`flag`,map:s,roughness:.85}),[0,.5,1,.5],new E(c,e,l),.07))})}hang(e,t,[n,r,i,a],o,s){let{columns:c,rows:l}=e,u=new M;u.setAttribute(`position`,new N(e.points,3).setUsage(v)),u.setAttribute(`normal`,new N(new Float32Array(c*l*3),3).setUsage(v));let d=[],f=[];for(let e=0;e<l;e++)for(let t=0;t<c;t++)if(d.push(n+(i-n)*t/(c-1),r+(a-r)*e/(l-1)),t+1<c&&e+1<l){let n=e*c+t;f.push(n,n+c,n+1,n+1,n+c,n+c+1)}u.setAttribute(`uv`,new N(new Float32Array(d),2)),u.setIndex(f),t.side=2,t.shadowSide=2;let p=new m(u,t);p.name=`flag`,p.castShadow=p.receiveShadow=!0,p.frustumCulled=!1,p.position.set(o.x+ia[0]*s,o.y,o.z+ia[1]*s),this.root.add(p),this.flags.push({cloth:e,mesh:p,ball:new te(p.position.clone(),Math.hypot(e.long,e.high))});for(let t=0;t<80;t++)e.move(.05,ra(o.x,o.z,t*.05),ia);return u.computeVertexNormals(),p}update(e,t){if(this.flags.length===0)return;this.frustum.setFromProjectionMatrix(this.matrix.multiplyMatrices(t.projectionMatrix,t.matrixWorldInverse));let n=na.uWindStrength.value;for(let{cloth:r,mesh:i,ball:a}of this.flags){let o=this.frustum.intersectsSphere(a);i.visible=o||t.position.distanceTo(a.center)<40,!o||e<=0||n===0||t.position.distanceTo(a.center)>S8||(r.move(e,ra(i.position.x,i.position.z,na.uWindTime.value)*n,ia),i.geometry.getAttribute(`position`).needsUpdate=!0,i.geometry.computeVertexNormals(),i.geometry.getAttribute(`normal`).needsUpdate=!0)}}dispose(){for(let{mesh:e}of this.flags)e.geometry.dispose()}},rx=.0022,ix=.075,ax=`
#ifdef USE_BATCHING
  mat4 hangFrom = modelMatrix * batchingMatrix;
#else
  mat4 hangFrom = modelMatrix;
#endif
  vec3 hangAt = ( hangFrom * vec4( position, 1.0 ) ).xyz;
  float hangGust = windGustAt( hangAt.xz );
  float hangUnit = dot( hangFrom[ 0 ].xyz, hangFrom[ 0 ].xyz );`,ox={cable:`#include <begin_vertex>
{
  ${ax}
  float swing = hangGust * ( 0.55 + 0.6 * sin( uWindTime * 2.1 + dot( hangAt, vec3( 0.03, 0.9, 0.03 ) ) ) );
  transformed += ( vec3( aSwing.x, aSwing.y, aSwing.z ) * swing * mat3( hangFrom ) ) / hangUnit;
}`,cloth:`#include <begin_vertex>
{
  ${ax}
  float along = dot( hangAt.xz, WIND_AIM );
  float belly = sin( along * 1.9 - uWindTime * 3.4 + hangAt.y ) + 0.5 * sin( along * 4.3 - uWindTime * 7.9 + hangAt.z * 1.7 );
  transformed += ( vec3( 0.5 * WIND_AIM.x, 1.0, 0.5 * WIND_AIM.y ) * belly * 0.014 * hangGust * mat3( hangFrom ) ) / hangUnit;
}`};function sx(e){e.updateMatrixWorld(!0);let t=new Map;e.traverse(e=>{if(!I(e)||Array.isArray(e.material))return;let n=dn(e,`street_wires`)?`cable`:e.material.name===`fabric`&&!function(e,t){for(let n=e;n;n=n.parent)if(t.test(n.name))return!0;return!1}(e,/_in(_d)?[@_]/)?`cloth`:null;if(!n)return;let r=`${e.material.uuid}|${n}`,i=t.get(r)??e.material.clone();i.userData.hanging=n,t.set(r,i),n===`cable`&&e.geometry.setAttribute(`aSwing`,new N(function(e,t){let n=e.getAttribute(`position`),r=n.count,i=new Float32Array(r*3),a=new E,o=new Uint32Array(r),s=new Map;for(let e=0;e<r;e++){a.fromBufferAttribute(n,e).applyMatrix4(t).toArray(i,e*3);let r=`${n.getX(e)},${n.getY(e)},${n.getZ(e)}`,c=s.get(r);o[e]=c??e,c===void 0&&s.set(r,e)}let c=e=>{for(;o[e]!==e;)e=o[e]=o[o[e]];return e},l=e.index,u=l?.count??r,d=e=>l?.getX(e)??e;for(let e=0;e+2<u;e+=3){let t=c(d(e));o[c(d(e+1))]=t,o[c(d(e+2))]=t}let f=new Map;for(let e=0;e<r;e++){let[t,n]=[i[e*3],i[e*3+2]],r=f.get(c(e));r?(r[0]=Math.min(r[0],t),r[1]=Math.min(r[1],n),r[2]=Math.max(r[2],t),r[3]=Math.max(r[3],n)):f.set(c(e),[t,n,t,n])}let p=new Map;for(let e=0;e<r;e++){let t=c(e),[n,r,a,o]=f.get(t);p.set(t,(p.get(t)??0)+(i[e*3]-(n+a)/2)*(i[e*3+2]-(r+o)/2))}let m=new Float32Array(r*3);for(let e=0;e<r;e++){let t=c(e),[n,r,a,o]=f.get(t),[s,l]=[a-n,(o-r)*((p.get(t)??0)<0?-1:1)],u=Math.hypot(s,l);if(u<2)continue;let d=((i[e*3]-(n+a)/2)*s+(i[e*3+2]-(r+o)/2)*l)/(u*u)+.5,h=4*Math.max(0,d*(1-d))*Math.min(u*rx,ix),g=-l*.932+s*.363<0?-1:1;m[e*3]=-l/u*h*g,m[e*3+1]=h*.12,m[e*3+2]=s/u*h*g}return m}(e.geometry,e.matrixWorld),3)),e.material=i})}var cx=class{position=[];normal=[];color=[];uv=[];index=[];get triangles(){return this.index.length/3}quad(e,t,n){let[r,i,,a]=e.map(e=>new E(...e)),o=i.clone().sub(r).cross(a.clone().sub(r)).normalize().toArray(),s=this.position.length/3;return e.forEach((e,r)=>{let i=n?.[r]??o;this.position.push(...e),this.normal.push(...i),this.color.push(t,t,t);let[a,s,c]=[Math.abs(o[0]),Math.abs(o[1]),Math.abs(o[2])];this.uv.push((a>s&&a>c?e[2]:e[0])/2,(s>a&&s>c?e[2]:e[1])/2)}),this.index.push(s,s+1,s+2,s,s+2,s+3),this}box([e,t,n],[r,i,a],o,s,c=``){let l=[e,t,n],u=[r,i,a],d=(e,t,n)=>t>0?u[e]-n:l[e]+n;for(let e=0;e<3;e++){let[t,n]=[(e+1)%3,(e+2)%3];for(let r of[-1,1]){if(c.includes(`${r<0?`-`:`+`}${`xyz`[e]}`))continue;let i=(i,a)=>{let s=[0,0,0];return s[e]=d(e,r,0),s[t]=d(t,i,o),s[n]=d(n,a,o),s},a=s*(e===1?r>0?1.08:.5:e===0?.92:1);this.quad(r>0?[i(-1,-1),i(1,-1),i(1,1),i(-1,1)]:[i(-1,-1),i(-1,1),i(1,1),i(1,-1)],a)}}if(o<=0)return this;for(let e=0;e<3;e++){let[t,n]=[(e+1)%3,(e+2)%3];for(let r of[-1,1])for(let i of[-1,1]){if(c.includes(`${r<0?`-`:`+`}${`xyz`[t]}`)||c.includes(`${i<0?`-`:`+`}${`xyz`[n]}`))continue;let a=(a,s)=>{let c=[0,0,0];return c[e]=d(e,a,o),c[t]=d(t,r,s?0:o),c[n]=d(n,i,s?o:0),c},l=e=>{let a=[0,0,0];return a[e?t:n]=e?r:i,a},u=[a(-1,!0),a(1,!0),a(1,!1),a(-1,!1)],f=r*i<0,p=[l(!0),l(!0),l(!1),l(!1)];f?this.quad(u,s,p):this.quad([u[3],u[2],u[1],u[0]],s,[p[3],p[2],p[1],p[0]])}}return this}lathe(e,t,n,r,i=12){let a=(n,r,a)=>{let o=a/i*Math.PI*2,[s,c]=[Math.cos(o)*r,Math.sin(o)*r];return t===`z`?[e[0]+s,e[1]+c,e[2]+n]:[e[0]+c,e[1]+n,e[2]+s]},o=n.slice(1).map(([e,t],r)=>new E(e-n[r][0],n[r][1]-t).normalize()),s=(e,t)=>o[t]&&o[e].dot(o[t])>.6?o[e].clone().add(o[t]).normalize():o[e];for(let e=0;e+1<n.length;e++){let[o,c]=[s(e,e-1),s(e,e+1)];for(let s=0;s<i;s++){let l=(e,n)=>{let r=n/i*Math.PI*2;return t===`z`?[Math.cos(r)*e.x,Math.sin(r)*e.x,e.y]:[Math.sin(r)*e.x,e.y,Math.cos(r)*e.x]};this.quad([a(...n[e],s),a(...n[e],s+1),a(...n[e+1],s+1),a(...n[e+1],s)],r,[l(o,s),l(o,s+1),l(c,s+1),l(c,s)])}}return this}tube(e,t,n,r=6){let i=e.map(e=>new E(...e)),a=i.map((e,n)=>{let a=(i[n+1]??e).clone().sub(i[n-1]??e).normalize(),o=new E(+(Math.abs(a.x)<.9),0,Math.abs(a.x)<.9?0:1).cross(a).normalize(),s=a.clone().cross(o);return Array.from({length:r},(n,i)=>{let a=i/r*Math.PI*2,c=o.clone().multiplyScalar(Math.cos(a)).addScaledVector(s,Math.sin(a));return{p:e.clone().addScaledVector(c,t).toArray(),n:c.toArray()}})});for(let e=0;e+1<a.length;e++)for(let t=0;t<r;t++){let i=[a[e][t],a[e][(t+1)%r],a[e+1][(t+1)%r],a[e+1][t]];this.quad(i.map(e=>e.p),n,i.map(e=>e.n))}return this}geometry(){return new M().setAttribute(`position`,new ae(this.position,3)).setAttribute(`normal`,new ae(this.normal,3)).setAttribute(`color`,new ae(this.color,3)).setAttribute(`uv`,new ae(this.uv,2)).setIndex(this.index)}},lx=[.66,.46,.46],ux=[.86,2.1],dx=()=>{let e=new cx;for(let t of[.1,.75])e.box([-.02,t,0],[.02,t+.016,.0215],.002,.9,`-z`);return e},fx=96,px=new E(0,1,0),mx=class{root=new b;detail=1;layers=[];last=new E(1/0,0,0);lastDetail=0;constructor(e){this.root.name=`fittings`;let t=([e,t,n,r],i,a,o)=>{let s=new P().setFromAxisAngle(px,r);return new u().compose(new E(i,a,0).applyQuaternion(s).add(new E(e,t,n)),s,new E(...o))},{ac:n,door:r,pipe:i}=e,a=e=>e.map(e=>e/255);this.add(`metal`,function(){let e=new cx,[t,n,r]=[lx[0]/2+.005,lx[1]+.005,lx[2]],i=r+.03;e.box([-t,-.005,0],[t,n,r],0,1,`-z+z`);let a=.046;for(let o of[-1,1])e.box([o<0?-t-.003:t-a,-.008,r-.012],[o<0?-t+a:t+.003,n+.003,i],.008,1,`-z`);e.box([-t+a-.004,n-a,r-.012],[t-a+.004,n+.003,i],.008,1,`-z`),e.box([-t+a-.004,-.008,r-.012],[t-a+.004,.038,i],.008,1,`-z`);let[o,s]=[.057999999999999996,n-a-.014];for(let n=0;n<10;n++){let c=o+(s-o)*n/9;e.quad([[-t+a,c-.006,i-.004],[t-a,c-.006,i-.004],[t-a,c+.008,r+.02],[-t+a,c+.008,r+.02]],.9),e.quad([[-t+a,c-.008,i-.005],[t-a,c-.008,i-.005],[t-a,c-.006,i-.004],[-t+a,c-.006,i-.004]],1.05),e.quad([[t-a,c-.008,i-.005],[-t+a,c-.008,i-.005],[-t+a,c+.006,r+.02],[t-a,c+.006,r+.02]],.3)}for(let n of[-1,1])for(let i=0;i<5;i++){let a=.11+i*.058,[o,s]=n>0?[r-.08,.13]:[.13,r-.08];e.quad([[n*(t+8e-4),a,o],[n*(t+8e-4),a,s],[n*(t+8e-4),a+.016,s],[n*(t+8e-4),a+.016,o]],.06),e.quad([[n*(t+.007),a+.012,o],[n*(t+.007),a+.012,s],[n*t,a+.022,s],[n*t,a+.022,o]],1.04)}return e.tube([[.2,.004,.16],[.2,-.05,.16],[.203,-.14,.15],[.196,-.24,.135],[.199,-.33,.13]],.0085,.62),e}(),24,n.map(e=>({matrix:t(e,0,0,[e[4]/lx[0],e[5]/lx[1],e[6]/lx[2]]),light:e.slice(7,11),tint:a(e.slice(11,14))})),!0),this.add(`metal`,function(){let e=new cx,[t,n]=[ux[0]/2,ux[1]],r=(t,n,r,i)=>e.quad([[t,n,.0015],[r,n,.0015],[r,i,.0015],[t,i,.0015]],.03);return r(-t,0,t,.011),r(-t,n-.004,t,n),r(t-.0035,.011,t,n-.004),r(-t,.011,-t+.0025,n-.004),e}(),12,r.map(e=>({matrix:t(e,0,0,[e[4]/ux[0],e[5]/ux[1],1]),light:e.slice(7,11),tint:[.5,.45,.4]}))),this.add(`steel`,function(){let e=new cx,t=ux[0]/2;for(let n of[.2,1.03,1.83]){e.quad([[-t+.004,n,.002],[-t+.03,n,.002],[-t+.03,n+.09,.002],[-t+.004,n+.09,.002]],.8);for(let r=0;r<3;r++)e.lathe([-t+.001,n+r*.03,.006],`y`,[[0,0],[4e-4,.0055],[.0286,.0055],[.029,0]],r===1?.85:1,8)}return e}(),9,r.map(e=>({matrix:t(e,e[6]>0?0:e[4],0,[e[4]/ux[0],e[5]/ux[1],1]),light:e.slice(7,11),tint:[.5,.5,.5]}))),this.add(`steel`,function(){let e=new cx;return e.lathe([0,0,0],`z`,[[0,.034],[.004,.034],[.007,.03],[.009,.013],[.028,.0115],[.034,.019],[.043,.0265],[.054,.0275],[.061,.022],[.0635,.012],[.064,0]],1,20),e.quad([[-.0012,-.005,.0645],[.0012,-.005,.0645],[.0012,.005,.0645],[-.0012,.005,.0645]],.05),e}(),14,r.filter(e=>e[11]===1).map(e=>({matrix:t(e,e[6]*(e[4]/2-.07),.99,[1,1,1]),light:e.slice(7,11),tint:[.62,.62,.61]}))),this.add(`plastic`,function(){let e=new cx;e.box([-.036,-.058,0],[.036,.058,.011],.003,1,`-z`);for(let t of[-.021,.021])e.box([-.013,t-.014,.009],[.013,t+.014,.0135],.0015,.94,`-z`),e.quad([[-.0145,t-.0155,.0112],[.0145,t-.0155,.0112],[.0145,t+.0155,.0112],[-.0145,t+.0155,.0112]],.3);for(let t of[-.049,.049])e.lathe([0,t,.011],`z`,[[0,.003],[8e-4,.0025],[.001,0]],.55,8);return e}(),9,i.map(e=>({matrix:t(e,0,0,[1,1,1]),light:e.slice(5,9),tint:[.66,.64,.57]})));let o=e=>a(e.slice(9,12)).map(e=>Math.min(1,e*1.06));this.add(`metal`,new cx().tube([[0,0,.0105],[0,1,.0105]],.0095,1,8),16,i.map(e=>({matrix:t(e,0,.055,[1,e[4]-.055,1]),light:e.slice(5,9),tint:o(e)}))),this.add(`metal`,dx(),9,i.map(e=>({matrix:t(e,0,.055,[1,1,1]),light:e.slice(5,9),tint:o(e)})))}add(e,t,n,r,i=!1){if(r.length===0)return;let a=t.geometry(),o=Math.min(fx,r.length),s=new f(new Uint8Array(o*4),4,!0).setUsage(v);a.setAttribute(`_light`,s);let c=new S(a,new A({name:e,vertexColors:!0,color:0xcccccc}),o);c.instanceColor=new f(new Float32Array(o*3),3).setUsage(v),c.instanceMatrix.setUsage(v),c.name=`fittings_${e}`,c.count=0,c.visible=!1,c.frustumCulled=!1,c.userData.shadow=i,this.root.add(c);let l=new Float32Array(r.length*16);r.forEach((e,t)=>e.matrix.toArray(l,t*16)),this.layers.push({mesh:c,light:s,tint:c.instanceColor,matrices:l,lights:Uint8Array.from(r.flatMap(e=>e.light)),tints:Float32Array.from(r.flatMap(e=>e.tint)),range:n})}settle(){for(let{mesh:e}of this.layers)e.castShadow=e.userData.shadow===!0}update(e){if(!(this.detail===this.lastDetail&&e.distanceToSquared(this.last)<1)){this.last.copy(e),this.lastDetail=this.detail;for(let{mesh:t,light:n,tint:r,matrices:i,lights:a,tints:o,range:s}of this.layers){let c=(s*this.detail)**2,l=t.instanceMatrix.count,u=0;for(let s=0;s*16<i.length&&u<l;s++){let[l,d,f]=[i[s*16+12]-e.x,i[s*16+13]-e.y,i[s*16+14]-e.z];if(!(l*l+d*d+f*f>c)){for(let e=0;e<16;e++)t.instanceMatrix.array[u*16+e]=i[s*16+e];for(let e=0;e<4;e++)n.array[u*4+e]=a[s*4+e];for(let e=0;e<3;e++)r.array[u*3+e]=o[s*3+e];u++}}t.count=u,t.visible=u>0,t.instanceMatrix.needsUpdate=n.needsUpdate=r.needsUpdate=!0}}}dispose(){for(let{mesh:e}of this.layers)e.geometry.dispose(),e.dispose()}};async function hx(e){let t=await fetch(e);return!t.ok||!/json/.test(t.headers.get(`content-type`)??`json`)?null:await t.json()}var gx=22,_x=45,vx={uGrill:{value:new c(0,-1e4,0,0)},uEmbers:{value:0},uGrillTime:{value:0}},yx=`#include <emissivemap_fragment>
if ( uEmbers > 0.0 ) {
  vec3 coal = cameraPosition - vViewPosition * mat3( viewMatrix ) - uGrill.xyz;
  coal.xz = vec2( coal.x * cos( uGrill.w ) - coal.z * sin( uGrill.w ), coal.x * sin( uGrill.w ) + coal.z * cos( uGrill.w ) );
  if ( abs( coal.x ) < 0.73 && abs( coal.z ) < 0.235 && coal.y > 0.88 && coal.y < 0.972 ) {
    // The model has a few red lumps. Between the others it glows as well, most in the middle, and a breath of air goes over it.
    float red = smoothstep( 0.10, 0.35, diffuseColor.r - 3.0 * diffuseColor.g );
    vec3 q = coal * vec3( 46.0, 60.0, 46.0 );
    float seams = sin( q.x + 1.7 * sin( q.z * 0.6 ) ) * sin( q.z + 1.9 * sin( q.x * 0.5 ) );
    float patches = sin( coal.x * 9.0 + 1.0 ) * sin( coal.z * 13.0 + coal.x * 5.0 );
    float breath = 0.82 + 0.18 * sin( uGrillTime * 1.3 + coal.x * 5.0 ) * sin( uGrillTime * 0.71 + coal.z * 9.0 + 2.0 );
    float low = 1.0 - smoothstep( 0.925, 0.96, coal.y );
    float heat = ( red + ( 0.10 + 0.55 * smoothstep( 0.15, 0.75, seams ) ) * smoothstep( -0.5, 0.6, patches ) * low * ( 1.0 - 14.0 * coal.z * coal.z ) ) * breath;
    totalEmissiveRadiance += uEmbers * vec3( 1.5, 0.22 + 0.2 * heat, 0.025 ) * heat;
  }
}`,bx=`
attribute float aPuff;
uniform vec4 uGrill;
uniform float uGrillTime;
uniform vec3 uAir;
varying vec3 vLit;
varying vec4 vPlace; // on the puff, its age, its number
${db}
void main() {
  float number = aPuff * ${gx}.0;
  float age = fract( uGrillTime / 5.5 + aPuff + 0.03 * sin( number * 5.0 ) );
  float along = 0.62 * sin( number * 2.4 );
  vec3 at = uGrill.xyz + vec3( along * cos( uGrill.w ), 1.0, - along * sin( uGrill.w ) );
  // Hot air rises fast, slows down and is carried off.
  at += vec3( 0.55 * age * age, 1.75 * age * ( 1.35 - 0.35 * age ), 0.35 * age * age );
  at.xz += 0.09 * age * vec2( sin( uGrillTime * 0.9 + number * 3.0 + age * 6.0 ), cos( uGrillTime * 0.7 + number * 2.0 + age * 5.0 ) );
  float size = 0.09 + 0.38 * age;
  vec3 toEye = normalize( cameraPosition - at );
  vec3 side = normalize( cross( vec3( 0.0, 1.0, 0.0 ), toEye ) );
  vec3 up = cross( toEye, side );
  vPlace = vec4( position.xy, age, number );
  vec3 lamps = lampGlow( at );
  vLit = uAir + mix( vec3( dot( lamps, vec3( 0.2126, 0.7152, 0.0722 ) ) ), lamps, 0.15 ) * 0.7;
  gl_Position = projectionMatrix * viewMatrix * vec4( at + side * position.x * size + up * position.y * size * 1.35, 1.0 );
}`,xx=`
uniform float uEmbers;
varying vec3 vLit;
varying vec4 vPlace;
float grain( vec2 p ) {
  vec2 i = floor( p ), f = p - i;
  f = f * f * ( 3.0 - 2.0 * f );
  vec4 h = fract( sin( vec4( 0.0, 1.0, 57.0, 58.0 ) + i.x + i.y * 57.0 ) * 43758.5453 );
  return mix( mix( h.x, h.y, f.x ), mix( h.z, h.w, f.x ), f.y );
}
void main() {
  vec2 p = vPlace.xy;
  float turn = vPlace.w * 1.9 + vPlace.z * 1.2;
  p = mat2( cos( turn ), - sin( turn ), sin( turn ), cos( turn ) ) * p;
  // Wisps: a soft ball drawn out upwards and torn by two noises.
  p = p * vec2( 2.6, 1.5 ) + vPlace.w * 7.0;
  p += 0.7 * vec2( grain( p * 1.3 + vPlace.z * 2.0 ), grain( p.yx * 1.3 + 5.0 ) );
  float torn = 0.65 * grain( p ) + 0.35 * grain( p * 2.3 );
  float a = max( 0.0, 1.0 - dot( vPlace.xy, vPlace.xy ) );
  a = a * a * smoothstep( 0.25, 0.85, torn ) * smoothstep( 0.0, 0.10, vPlace.z ) * pow( 1.0 - vPlace.z, 1.4 );
  if ( a < 0.004 ) discard;
  gl_FragColor = vec4( vLit, a * 0.30 * uEmbers );
}`,Sx=class{root;air=new F;constructor(e){let t=(e.getObjectByName(`laid`)?.userData)?.instances?.goods_grill;t?.[0]&&vx.uGrill.value.set(t[0][0],t[0][1],t[0][2],t[0][3]);let n=new h;n.setAttribute(`position`,new N(new Float32Array([-1,-1,0,1,-1,0,1,1,0,-1,1,0]),3)),n.setIndex([0,1,2,0,2,3]),n.setAttribute(`aPuff`,new f(Float32Array.from({length:gx},(e,t)=>t/gx),1)),n.instanceCount=gx;let r=new gt({name:`grill-smoke`,uniforms:{...vx,...j,uAir:{value:this.air}},vertexShader:bx,fragmentShader:xx,transparent:!0,depthWrite:!1,fog:!1,toneMapped:!1});this.root=new m(n,r),this.root.name=`grill`,this.root.frustumCulled=!1,this.root.renderOrder=40,this.root.visible=!1,t?.[0]||(vx.uGrill.value.y=-1e4)}update(e,t,n,r){vx.uGrillTime.value=(vx.uGrillTime.value+e)%5500,vx.uEmbers.value=n;let{x:i,y:a,z:o}=vx.uGrill.value;this.root.visible=n>.01&&Math.hypot(t.position.x-i,t.position.y-a,t.position.z-o)<_x,this.air.copy(r)}dispose(){this.root.geometry.dispose(),this.root.material.dispose(),this.root.removeFromParent()}},Cx=.5,wx=3,Tx=7.5,Ex=2.3,e5=.42,t5=3,n5=9,r5=new E(0,1,0),i5=/^(grass|lawn|wildgrass)/,a5=.478,o5=new F(.32,.41,.095),s5=class{minX;minZ;heights;paint;share;constructor(e,t,n,r,i){this.minX=t,this.minZ=n,this.columns=Math.ceil((r-t)/Cx),this.rows=Math.ceil((i-n)/Cx),this.heights=new Float32Array(this.columns*this.rows).fill(NaN),this.paint=new Uint8Array(this.columns*this.rows*3),this.share=new Float32Array(this.columns*this.rows),e.updateMatrixWorld(!0),e.traverse(e=>{I(e)&&L(e).every(e=>i5.test(e.name))&&this.addMesh(e)})}columns;rows;at(e,t){let n=Math.floor((e-this.minX)/Cx),r=Math.floor((t-this.minZ)/Cx);return n<0||r<0||n>=this.columns||r>=this.rows?NaN:this.heights[r*this.columns+n]}cover(e,t){return this.share[Math.floor((t-this.minZ)/Cx)*this.columns+Math.floor((e-this.minX)/Cx)]??0}color(e,t,n){let r=(Math.floor((t-this.minZ)/Cx)*this.columns+Math.floor((e-this.minX)/Cx))*3,[i,a,o]=[this.paint[r]/255,this.paint[r+1]/255,this.paint[r+2]/255],s=.18*(.3*i+.6*a+.1*o);return n.setRGB((s+.82*i)*1.24,(s+.82*a)*1.17,(s+.82*o)*1.1).multiplyScalar(a5)}addMesh(e){let t=e.geometry.getAttribute(`position`),n=e.geometry.getAttribute(`color`),r=e.geometry.getIndex(),i=r?r.count:t.count,a=[new E,new E,new E],o=o5.clone(),s=L(e).every(e=>e.name.startsWith(`wildgrass`))?.25:1;for(let c=0;c<i;c+=3){for(let n=0;n<3;n++)a[n].fromBufferAttribute(t,r?r.getX(c+n):c+n).applyMatrix4(e.matrixWorld);n&&o.fromBufferAttribute(n,r?r.getX(c):c),this.addTriangle(a[0],a[1],a[2],o,s)}}addTriangle(e,t,n,r,i){let a=(t.x-e.x)*(n.z-e.z)-(n.x-e.x)*(t.z-e.z);if(Math.abs(a)<1e-6)return;let o=Math.max(0,Math.floor((Math.min(e.x,t.x,n.x)-this.minX)/Cx)),s=Math.min(this.columns-1,Math.floor((Math.max(e.x,t.x,n.x)-this.minX)/Cx)),c=Math.max(0,Math.floor((Math.min(e.z,t.z,n.z)-this.minZ)/Cx)),l=Math.min(this.rows-1,Math.floor((Math.max(e.z,t.z,n.z)-this.minZ)/Cx));for(let u=c;u<=l;u++){let c=this.minZ+(u+.5)*Cx;for(let l=o;l<=s;l++){let o=this.minX+(l+.5)*Cx,s=((t.x-o)*(n.z-c)-(n.x-o)*(t.z-c))/a,d=((n.x-o)*(e.z-c)-(e.x-o)*(n.z-c))/a,f=1-s-d;if(s<0||d<0||f<0)continue;let p=u*this.columns+l;this.heights[p]=s*e.y+d*t.y+f*n.y,this.share[p]=i,this.paint.set([r.r*255,r.g*255,r.b*255],p*3)}}}};function*c5(e,t){let n=(Math.imul(e,73856093)^Math.imul(t,19349663))>>>0;for(;;)yield(((n=Math.imul(n^n>>>15,0x85ebca77)+0x9e3779b9>>>0)^n>>>13)>>>0)/4294967296}function l5(e,t,n,r){let i=6.283/n;return(Math.sin(i*(.83*e+.36*t)+r)+Math.sin(i*(-.41*e+.71*t)+r*2.3+1.7*Math.sin(i*.37*e+r))+Math.sin(i*(.27*e-.93*t)+r*4.1+1.3*Math.sin(i*.45*t)))/2.2}var u5=class{fine;wide;meshes;constructor(e){this.fine=new d5(e,!1,26e3),this.wide=new d5(e,!0,24e3),this.meshes=[this.fine.mesh,this.wide.mesh]}configure(e,t){this.fine.configure(e,t),this.wide.configure(e>15?e*e5:0,t*Ex,t-1)}update(e){this.fine.update(e),this.wide.update(e)}dispose(){this.fine.dispose(),this.wide.dispose()}},d5=class{lawn;simple;capacity;mesh;center={value:new E};fade={value:20};from={value:0};tile;tileX=NaN;tileZ=NaN;perTile=0;radius=0;m=new u;q=new P;p=new E;s=new E;c=new F;straw=new F;constructor(e,t,n){this.lawn=e,this.simple=t,this.capacity=n,this.tile=t?Tx:wx;let r=new A({vertexColors:!0,roughness:.85,side:2});r.name=`grass_blades`,r.onBeforeCompile=e=>{Object.assign(e.uniforms,na,{uCenter:this.center,uFade:this.fade,uFrom:this.from}),e.vertexShader=`${aa}uniform vec3 uCenter;
uniform float uFade;
uniform float uFrom;
`+e.vertexShader.replace(`#include <begin_vertex>`,`#include <begin_vertex>
          vec3 anchor = ( modelMatrix * instanceMatrix * vec4( 0.0, 0.0, 0.0, 1.0 ) ).xyz;
          float grassAway = distance( anchor.xz, uCenter.xz );
          float grown = ( 1.0 - smoothstep( uFade * 0.55, uFade, grassAway ) ) * ( uFrom > 0.0 ? smoothstep( uFrom * 0.50, uFrom * 0.95, grassAway ) : 1.0 );
          transformed.y *= grown;
          // Towards the rim root and tip take the same colour, that of the lawn, so that nothing shows where the blades end.
          vColor.rgb *= mix( vec3( 0.85 ) / color, vec3( 1.0 ), smoothstep( 0.0, 0.9, grown ) );
// The tuft lies down before the gust and nods back. A bent blade turns more of its light side up, so puffs show as waves on the lawn.
          float gust = windGustAt( anchor.xz );
          float nod = sin( uWindTime * 5.3 + dot( anchor.xz, vec2( 2.9, 2.1 ) ) ) + 0.5 * sin( uWindTime * 8.9 + anchor.x * 7.7 + position.x * 30.0 );
          vec2 bow = ( WIND_AIM * gust * ( 0.62 + 0.22 * nod ) + vec2( - WIND_AIM.y, WIND_AIM.x ) * 0.12 * gust * nod ) * position.y * grown;
          transformed.xz += ( vec3( bow.x, 0.0, bow.y ) * mat3( instanceMatrix ) ).xz / dot( instanceMatrix[ 0 ].xyz, instanceMatrix[ 0 ].xyz );
          transformed.y *= 1.0 - 0.28 * gust * gust;
          vColor.rgb *= 1.0 + 0.16 * ( gust - 0.4 ) * grown;`),e.fragmentShader=e.fragmentShader.replace(`#include <normal_fragment_begin>`,ha).replace(`#include <lights_fragment_end>`,`#include <lights_fragment_end>
reflectedLight.indirectSpecular *= 0.0;
reflectedLight.directSpecular *= 0.3;
reflectedLight.directDiffuse *= 1.5;
reflectedLight.indirectDiffuse *= 1.45;`)},this.mesh=new S(function(e){let t=[],n=[],r=[],i=c5(7,11),a=e?5:n5,o=e?1:t5,s=new F(.66,.66,.6),c=new F(1.66,1.58,1.25),l=new F(2.1,1.65,2.4),u=new F;for(let d=0;d<a;d++){let a=i.next().value*Math.PI*2,d=.03+.085*i.next().value**2.2,f=d*(.25+i.next().value*1.1),p=(i.next().value-.5)*.24,m=(i.next().value-.5)*.24,h=(.0045+i.next().value*.0045)*(e?2.4:1),g=t.length/3,_=i.next().value<.2?l:c;for(let e=0;e<=o;e++){let c=e/o,l=f*c*c,v=h*(1-c);for(let r of e<o?[-1,1]:[0])t.push(p+Math.cos(a)*l-Math.sin(a)*v*r,d*c,m+Math.sin(a)*l+Math.cos(a)*v*r),u.lerpColors(s,_,c).multiplyScalar(.92+i.next().value*.16),n.push(u.r,u.g,u.b);if(e>0){let t=g+e*2;r.push(t-2,t-1,t),e<o&&r.push(t,t-1,t+1)}}}let d=new M;d.setAttribute(`position`,new N(new Float32Array(t),3)),d.setAttribute(`color`,new N(new Float32Array(n),3));let f=new Float32Array(t.length);for(let e=1;e<f.length;e+=3)f[e]=1;return d.setAttribute(`normal`,new N(f,3)),d.setIndex(r),d}(t),r,n),this.mesh.instanceMatrix.setUsage(v),this.mesh.frustumCulled=!1,this.mesh.receiveShadow=!0,this.mesh.count=0,this.mesh.name=`grass-blades`}configure(e,t,n=0){this.perTile=Math.round(e*this.tile*this.tile),this.radius=t,this.from.value=n,this.fade.value=Math.max(t-1,1),this.tileX=NaN,this.mesh.visible=e>0}update(e){if(!this.mesh.visible)return;this.center.value.copy(e);let t=Math.floor(e.x/this.tile),n=Math.floor(e.z/this.tile);if(t!==this.tileX||n!==this.tileZ){let e=Math.abs(t-this.tileX)+Math.abs(n-this.tileZ)<=2;this.tileX=t,this.tileZ=n,this.work=this.fill(t,n),e||Si(this.work)}for(let e=performance.now()+1.5;this.work&&performance.now()<e;)this.work.next().done&&(this.work=null)}work=null;dispose(){this.mesh.geometry.dispose(),this.mesh.material.dispose(),this.mesh.dispose()}*fill(e,t){let{tile:n,simple:r}=this,i=Math.ceil(this.radius/n),a=this.from.value*.5-n*1.5,o=0;for(let s=-i;s<=i;s++)for(let c=-i;c<=i;c++){if(s*s+c*c>(i+.5)*(i+.5)||Math.hypot(s,c)*n<a-n)continue;yield;let l=c5(e+s+(r?977:0),t+c),u=r?1:s*s+c*c<=5?2:s*s+c*c<=13?1:.55;for(let i=0;i<this.perTile*u&&o<this.capacity;i++){let i=(e+s+l.next().value)*n,a=(t+c+l.next().value)*n,u=l.next().value*Math.PI*2,d=l.next().value,f=l.next().value,p=this.lawn.at(i,a);if(Number.isNaN(p))continue;let m=.6*l5(i,a,7,1)+.4*l5(i,a,1.9,5);if(m<-1.15+.75*d||f>this.lawn.cover(i,a))continue;let h=(.5+.6*d)*(1+.3*m+.3*l5(i,a,.8,3))*(f>.985?1.5:1)*(r?1.15:1),g=Math.min(1,Math.max(0,.18-.4*l5(i,a,13,9)-.35*m+(f<.08?.5:0)));this.q.setFromAxisAngle(r5,u),this.m.compose(this.p.set(i,p,a),this.q,this.s.set(h,h,h)),this.lawn.color(i,a,this.c);let _=this.c.r+this.c.g;this.mesh.setColorAt(o,this.c.lerp(this.straw.setRGB(.58*_,.5*_,.25*_),g*.7)),this.mesh.setMatrixAt(o++,this.m)}}this.mesh.count=o,this.mesh.instanceMatrix.needsUpdate=!0,this.mesh.instanceColor&&(this.mesh.instanceColor.needsUpdate=!0)}},f5=.45,p5=26,m5=17,h5=Tg.high.lampLights,g5=class e{root=new b;lamps;hasField=!1;slots=Array.from({length:h5},()=>{let e=new ue(0xffffff,0,m5,2);return this.root.add(e),{light:e,source:null,level:0}});around(e,t){return _5(this.lamps,e,t).map(e=>e.position)}count=h5;timer=0;wanted=[];constructor(t,n=[]){let r=new F(`#ffd2a0`);this.lamps=t.map(e=>({position:e,color:r,intensity:p5,distance:m5,isLamp:!0})),this.lamps.push(...e.toSources(n).map(e=>({...e,isLamp:!0})))}setField(e){this.lamps=Array.from({length:e.count},(t,n)=>{let[r,i,a,,,,o,s,c,l,u]=e.numbers.subarray(n*11,n*11+11);return{position:new E(r,i,a),color:new F(s,c,l),intensity:o,distance:u,isLamp:!0}}),this.hasField=!0,this.timer=0}setCount(e){this.count=Math.min(e,h5),this.timer=0}static toSources(e){return e.map(e=>({position:new E(...e.position),color:new F(e.color),intensity:e.intensity,distance:e.distance,isLamp:!1}))}update(e,t,n,r){j.uLampNight.value=this.hasField?n:0;let i=this.hasField&&!r&&n>.01?0:1,a=j.uLampNear.value;if(j.uLampNear.value=a+Math.max(-e/f5,Math.min(e/f5,i-a)),this.timer-=e,this.timer<=0){this.timer=.2;let e=r??(n>.01?this.lamps:[]);this.wanted=_5(e,t,this.count)}let o=this.wanted.filter(e=>!this.slots.some(t=>t.source===e));for(let t of this.slots){let r=t.source!==null&&this.wanted.includes(t.source);t.level=Math.min(1,Math.max(0,t.level+(r?e:-e)/f5)),!r&&t.level===0&&(t.source=o.shift()??null,t.source&&(t.light.position.copy(t.source.position),t.light.color.copy(t.source.color),t.light.distance=t.source.distance)),t.light.intensity=t.source?t.source.intensity*t.level*(t.source.isLamp?n:1):0}}dispose(){for(let{light:e}of this.slots)e.removeFromParent(),e.dispose()}};function _5(e,t,n){let r=[];for(let i of e){let e=i.position.distanceToSquared(t)/i.distance**2;if(r.length===n&&e>=r[n-1].d)continue;let a=r.length;for(;a>0&&r[a-1].d>e;)a--;r.splice(a,0,{source:i,d:e}),r.length>n&&r.pop()}return r.map(e=>e.source)}var v5=class{blend=0;exposure=1;envIntensity=1;current=null;lights=null;rooms;constructor(e){this.rooms=e.map(e=>({spec:e,box:new me().setFromPoints([new E(...e.min),new E(...e.max)]),lights:g5.toSources(e.lights)}))}update(e,t,n=!1){let r=this.rooms.find(e=>e.box.containsPoint(t))??null;if(r){let t=this.blend<.02,i=n||t?1:z(4,e);this.exposure+=(r.spec.exposure-this.exposure)*i,this.envIntensity+=(r.spec.envIntensity-this.envIntensity)*i}this.current=r?.spec??null,this.lights=r&&r.lights.length>0?r.lights:null,this.blend+=(+!!r-this.blend)*(n?1:z(3,e)),Math.abs(this.blend-+!!r)<.001&&(this.blend=+!!r)}},y5=70,b5=80,x5=class{items;constructor(e){this.items=[],e.forEach(e=>this.add(e))}add(e){this.items.push({root:e,box:new me().setFromObject(e)})}get visibleCount(){return this.items.filter(e=>e.root.visible).length}update(e){for(let{root:t,box:n}of this.items)t.visible=n.distanceToPoint(e)<(t.visible?b5:y5)}},S5=2,C5=3,w5=7,T5=.9,E5=5,e7=class e{mesh;material;show={value:new E};time={value:0};static from(t,n){if(typeof document>`u`)return null;let r=null;t.traverse(e=>{I(e)&&!Array.isArray(e.material)&&e.material.name===`led_screen`&&(r=e)});let i=r&&function(e){let t=Math.round(e*.652),n=document.createElement(`canvas`);n.width=e*S5,n.height=t*C5;let r=n.getContext(`2d`);return r?([l7,u7,d7,f7,p7(!1),p7(!0)].forEach((n,i)=>{r.save(),r.translate(i%S5*e,Math.floor(i/S5)*t),r.scale(e/1e3,t/652),r.beginPath(),r.rect(0,0,1e3,652),r.clip(),r.textAlign=`center`,n(r),r.restore()}),n):null}(n?448:704);return r&&i?new e(r,i):null}constructor(e,t){this.mesh=e;let n=function(e){e.updateWorldMatrix(!0,!1);let{position:t,normal:n}=e.geometry.attributes,r=new E().fromBufferAttribute(n,0).transformDirection(e.matrixWorld),i=new E(0,1,0).cross(r).normalize(),a=Array.from({length:t.count},(n,r)=>new E().fromBufferAttribute(t,r).applyMatrix4(e.matrixWorld)),o=e=>{let[t,n]=[Math.min(...e),Math.max(...e)];return e.map(e=>(e-t)/(n-t))},s=o(a.map(e=>e.dot(i))),c=o(a.map(e=>e.y)),l=new M().setFromPoints(a).setIndex(e.geometry.index?.clone()??null);return l.setAttribute(`normal`,new ae(a.flatMap(()=>r.toArray()),3)),l.setAttribute(`uv`,new ae(s.flatMap((e,t)=>[e,c[t]]),2)),l}(e);e.geometry.dispose(),e.geometry=n,e.removeFromParent(),e.position.set(0,0,0),e.quaternion.identity(),e.scale.set(1,1,1),e.updateMatrix();let r=new xe(t);r.colorSpace=mt,r.anisotropy=4,this.material=new nt({map:r,name:`led_wall`}),this.material.onBeforeCompile=e=>{Object.assign(e.uniforms,{uShow:this.show,uLedTime:this.time}),e.fragmentShader=e.fragmentShader.replace(`#include <map_pars_fragment>`,`#include <map_pars_fragment>
uniform vec3 uShow;
uniform float uLedTime;
${t7}`).replace(`#include <map_fragment>`,n7)},e.material=this.material,e.castShadow=!1}update(e,t){this.time.value=(this.time.value+e)%700;let{now:n,next:r,wipe:i}=function(e,t){let n=Math.floor(e/w5),r=e=>e%E5===4&&t?E5:e%E5,i=e-n*w5,a=Math.max(0,(i-6.1)/T5);return{now:r(n),next:r(n+1),wipe:a*a*(3-2*a)}}(this.time.value,t>.5);this.show.value.set(n,r,i),this.material.color.setScalar(1.15+(.26-1.15)*t)}dispose(){this.material.map?.dispose(),this.material.dispose(),this.mesh.geometry.dispose()}},t7=`
vec3 ledSlide( vec2 at, float slide ) {
  vec2 cell = vec2( mod( slide, ${S5}.0 ), 2.0 - floor( slide / ${S5}.0 ) );
  return texture2D( map, ( cell + clamp( at, 0.004, 0.996 ) ) / vec2( ${S5}.0, ${C5}.0 ) ).rgb;
}`,n7=`
{
  vec2 at = vMapUv;
  float slow = 0.5 + 0.5 * sin( uLedTime * 0.22 );
  vec2 near = ( at - 0.5 ) * ( 1.0 - 0.025 * slow ) + 0.5;
  float edge = at.x * 0.8 + at.y * 0.2;
  float come = smoothstep( edge - 0.04, edge + 0.04, uShow.z * 1.12 - 0.06 );
  vec3 led = mix( ledSlide( near, uShow.x ), ledSlide( near, uShow.y ), come );
  // A soft gleam that crosses the picture now and then.
  float gleam = fract( uLedTime * 0.09 ) * 3.0 - 1.0;
  led += led * 0.22 * exp( - pow( ( edge - gleam ) * 7.0, 2.0 ) );
  // Joints between the cabinets, and single lamps for whoever stands close.
  vec2 cabinet = abs( fract( at * vec2( 12.0, 8.0 ) + 0.5 ) - 0.5 );
  vec2 wide = fwidth( at * vec2( 12.0, 8.0 ) );
  vec2 joint = 1.0 - smoothstep( vec2( 0.006 ), vec2( 0.006 ) + wide * 1.2, cabinet );
  led *= 1.0 - 0.16 * max( joint.x, joint.y );
  vec2 lamp = at * vec2( 600.0, 392.0 );
  float close = 1.0 - smoothstep( 0.18, 0.45, max( fwidth( lamp.x ), fwidth( lamp.y ) ) );
  float dot_ = 1.0 - smoothstep( 0.22, 0.46, length( fract( lamp ) - 0.5 ) );
  led *= mix( 1.0, 0.25 + 2.0 * dot_, close );
  diffuseColor.rgb *= led + vec3( 0.004, 0.005, 0.008 );
}`,r7=`#c5281c`,i7=`#fff6e2`,a7=`#ffc93c`;function o7(e,t,n=652){let r=e.createLinearGradient(0,0,0,n);t.forEach((e,n)=>r.addColorStop(n/(t.length-1),e)),e.fillStyle=r,e.fillRect(0,0,1e3,n)}function $(e,t,n,r,i,a,o=900,s=800){e.font=`${s} ${i}px "Segoe UI", "Helvetica Neue", Arial, "DejaVu Sans", sans-serif`,e.fillStyle=a,e.fillText(t,n,r,o)}function s7(e,t,n,r){e.fillStyle=r;for(let r=0;r<24;r++){let i=r/24*Math.PI*2;e.beginPath(),e.moveTo(t,n),e.lineTo(t+Math.cos(i-.055)*1100,n+Math.sin(i-.055)*1100),e.lineTo(t+Math.cos(i+.055)*1100,n+Math.sin(i+.055)*1100),e.fill()}}function c7(e,t,n=!1){let r=(n,r,i,a,o)=>{e.fillStyle=n,e.fillRect(r,t-i,a,o)},[i,a,o,s]=n?[`#57506a`,`#ffd98a`,`#7d2130`,`#a79fb4`]:[`#eadfcb`,`#6f8fa6`,r7,`#fffaf0`];for(let e of[0,1]){let t=e?645:0;r(i,t,170,355,170),r(n?`#2f2438`:`#6b3a2c`,t,180,355,14);for(let e=0;e<6;e++)for(let n=0;n<4;n++)r(a,t+12+e*57,156-n*41,42,25)}r(i,355,190,290,190),r(n?`#2a2036`:`#8a7a68`,410,150,180,128);for(let e=0;e<6;e++)r(s,414+e*32,150,11,128);r(s,398,196,204,46),r(o,355,236,46,236),r(o,599,236,46,236),r(s,348,246,60,13),r(s,592,246,60,13),r(o,398,24,204,24)}function l7(e){o7(e,[`#1766b5`,`#58b0ea`,`#d8f0ff`]),s7(e,500,470,`rgba(255,255,255,0.13)`),$(e,`WELCOME TO`,500,108,58,i7,900,600),$(e,`NEW ERA UNIVERSITY`,500,206,90,`#ffffff`,920),e.fillStyle=a7,e.fillRect(380,236,240,8),c7(e,578),e.fillStyle=`#4b9a3a`,e.fillRect(0,578,1e3,74),$(e,`Quezon City`,500,630,40,`#ffffff`,900,600)}function u7(e){o7(e,[`#07204f`,`#0d3f8f`,`#0a2a63`]),s7(e,500,652,`rgba(255,201,60,0.10)`),$(e,`FOUNDATION WEEK`,500,138,98,a7,920),[[`PROGRAM`,`Open Field`],[`VOLLEYBALL`,`Covered Court`],[`FORUM`,`University Hall, 4th Floor`]].forEach(([t,n],r)=>{let i=206+r*122;e.fillStyle=r%2?`rgba(255,255,255,0.13)`:`rgba(255,255,255,0.2)`,e.fillRect(70,i,860,104),e.fillStyle=r7,e.fillRect(70,i,16,104),e.textAlign=`left`,$(e,t,116,i+68,48,`#ffffff`,360),$(e,n,470,i+67,42,i7,440,500),e.textAlign=`center`}),$(e,`See you there!`,500,626,42,`#ffffff`,900,600)}function d7(e){o7(e,[`#fdf3df`,`#ffe2a6`]),e.fillStyle=r7,e.fillRect(0,0,1e3,26),e.fillRect(0,626,1e3,26),e.strokeStyle=`#12336e`,e.lineWidth=18,e.beginPath(),e.moveTo(130,26),e.lineTo(238,210),e.lineTo(346,26),e.stroke(),e.fillStyle=`#ffffff`,e.fillRect(118,210,240,350),e.fillStyle=`#12336e`,e.fillRect(118,210,240,70),$(e,`NEU`,238,262,46,`#ffffff`,200),e.fillStyle=`#c9d6e6`,e.fillRect(168,300,140,150),e.fillStyle=`#7f92ab`,e.beginPath(),e.arc(238,356,32,0,Math.PI*2),e.fill(),e.beginPath(),e.ellipse(238,450,58,52,0,Math.PI,0),e.fill(),e.fillStyle=`#b9c3d0`,e.fillRect(148,474,180,16),e.fillRect(168,504,140,14),$(e,`NO ID,`,680,220,112,r7,540),$(e,`NO ENTRY`,680,336,112,r7,540),$(e,`Please wear your`,680,440,54,`#28303c`,540,600),$(e,`school ID at all times`,680,508,54,`#28303c`,540,600)}function f7(e){o7(e,[`#0d7a43`,`#2fae5b`,`#0a5c33`]),s7(e,500,330,`rgba(255,255,255,0.07)`);for(let t=0;t<26;t++){let[n,r]=[t*389%1e3,t%2?24+t*53%60:570+t*53%60];e.save(),e.translate(n,r),e.rotate(t*1.9),e.fillStyle=t%3?`#8ee07e`:`#d5f59a`,e.beginPath(),e.ellipse(0,0,46,17,0,0,Math.PI*2),e.fill(),e.restore()}$(e,`KEEP OUR CAMPUS`,500,268,88,`#ffffff`,900),$(e,`CLEAN & GREEN`,500,380,112,`#ffef8a`,900),$(e,`Please throw your trash in the right bin`,500,480,44,`#ffffff`,880,600)}var p7=e=>t=>{if(o7(t,e?[`#080b2a`,`#1d1f5c`,`#5a3470`]:[`#ff8a2a`,`#ffc24a`,`#fff0b8`]),e){t.fillStyle=`#ffffff`;for(let e=0;e<60;e++)t.fillRect(e*397%1e3,e*151%330,3+e%3,3+e%3)}else s7(t,500,400,`rgba(255,255,255,0.22)`);$(t,e?`GOOD EVENING`:`HAVE A GREAT DAY`,500,172,106,`#ffffff`,900),$(t,e?`Take care on your way home`:`Study hard, dream big`,500,254,52,e?i7:`#7a2412`,880,600),c7(t,596,e),t.fillStyle=e?`#151233`:`#4b9a3a`,t.fillRect(0,596,1e3,56)},m7=()=>{let e=new ft(new Uint8Array([0,0,0,255]),1,1,ot);return e.needsUpdate=!0,e},h7={uDetailUse:{value:m7()},uDetailBounds:{value:new c(0,0,1,1)}},g7=class{data;side;bounds;constructor(e,t,n){this.data=e,this.side=t,this.bounds=n}at(e,t,n){let{x:r,y:i,z:a,w:o}=this.bounds,s=Math.floor((e-r)/(a-r)*this.side),c=Math.floor((t-i)/(o-i)*this.side),l=s>=0&&c>=0&&s<this.side&&c<this.side;for(let e=0;e<3;e++)n[e]=l?this.data[(c*this.side+s)*4+e]/255:0;return n}};async function _7(e,t){try{let n=await fetch(e);if(!n.ok)return null;let r=await i4(await n.arrayBuffer(),e,{halve:+!!G()});r.anisotropy=4,h7.uDetailUse.value.dispose(),h7.uDetailUse.value=r,h7.uDetailBounds.value.set(...t);let i=1024,a=document.createElement(`canvas`);a.width=a.height=i;let o=a.getContext(`2d`,{willReadFrequently:!0});return o?(o.drawImage(r.image,0,0,i,i),new g7(o.getImageData(0,0,i,i).data,i,h7.uDetailBounds.value.clone())):null}catch(e){return console.warn(`The plan of the wear did not load, so the ground stays cleaner.`,e),null}}var v7=2,y7=26,b7=3,x7=[[.36,.22,.05],[.25,.125,.045],[.17,.09,.04],[.115,.07,.036],[.2,.135,.07],[.13,.155,.035]],S7=class{world;most;mesh;map=null;tiles=new Map;free=[];queue=[];reach=0;atX=NaN;atZ=NaN;use=[0,0,0];m=new u;q=new P;e=new ye;p=new E;s=new E;c=new F;constructor(e,t=210){this.world=e,this.most=t;let n=new A({roughness:.82,side:2});n.name=`litter`,this.mesh=new S(function(){let e=[.03,.23,.29,.21,.02],t=[],n=[];e.forEach((r,i)=>{let a=i/(e.length-1),o=.22*(2*a-1)**2;if(t.push(-r,o+r*.42,a-.5,0,o,a-.5,r,o+r*.3,a-.5),i>0)for(let e of[0,1]){let t=(i-1)*3+e;n.push(t,t+3,t+1,t+1,t+3,t+4)}});let r=new M;return r.setAttribute(`position`,new N(new Float32Array(t),3)),r.setIndex(n),r.computeVertexNormals(),r}(),n,t*y7),this.mesh.instanceMatrix.setUsage(v),this.mesh.setColorAt(0,this.c.set(1,1,1)),this.mesh.frustumCulled=!1,this.mesh.receiveShadow=!0,this.mesh.name=`litter`,this.mesh.visible=!1,this.clear()}strew(e){this.map=e,this.clear()}configure(e){e!==this.reach&&(this.reach=e,this.clear())}update(e){if(this.mesh.visible=this.map!==null&&this.reach>0,!this.mesh.visible)return;let[t,n]=[Math.floor(e.x/v7),Math.floor(e.z/v7)];(t!==this.atX||n!==this.atZ)&&this.move(t,n);let r=this.queue.length>60?this.queue.length:5,i=1/0,a=-1;for(;r-->0;){let t=this.queue.shift();if(!t)break;this.tiles.get(`${t.x},${t.z}`)===t&&(this.fill(t,e.y),i=Math.min(i,t.from),a=Math.max(a,t.from))}if(!(a<0))for(let[e,t]of[[this.mesh.instanceMatrix,16],[this.mesh.instanceColor,3]])e&&(e.clearUpdateRanges(),e.addUpdateRange(i*t,(a-i+y7)*t),e.needsUpdate=!0)}dispose(){this.mesh.geometry.dispose(),this.mesh.material.dispose(),this.mesh.dispose()}clear(){this.tiles.clear(),this.queue.length=0,this.free.length=0;for(let e=this.most-1;e>=0;e--)this.free.push(e*y7);this.atX=this.atZ=NaN,this.mesh.count=this.most*y7,this.mesh.instanceMatrix.array.fill(0),this.mesh.instanceMatrix.clearUpdateRanges(),this.mesh.instanceMatrix.needsUpdate=!0}move(e,t){[this.atX,this.atZ]=[e,t];let n=this.reach/v7,r=(r,i,a=0)=>(r-e)**2+(i-t)**2<=(n+a)**2;for(let[e,t]of this.tiles)r(t.x,t.z,.6)||(this.tiles.delete(e),this.free.push(t.from));let i=[];for(let a=Math.ceil(t-n);a<=t+n;a++)for(let t=Math.ceil(e-n);t<=e+n;t++)r(t,a)&&!this.tiles.has(`${t},${a}`)&&i.push({x:t,z:a,from:0});i.sort((n,r)=>(n.x-e)**2+(n.z-t)**2-(r.x-e)**2-(r.z-t)**2);for(let e of i){let t=this.free.pop();if(t===void 0)break;e.from=t,this.tiles.set(`${e.x},${e.z}`,e),this.queue.push(e)}}fill(e,t){let n=(Math.imul(e.x,73856093)^Math.imul(e.z,19349663)^0x5bd1e995)>>>0,r=()=>(((n=Math.imul(n^n>>>15,0x85ebca77)+0x9e3779b9>>>0)^n>>>13)>>>0)/4294967296,i=this.map,a=.35+1.1*r();for(let n=0;n<y7;n++){let o=e.from+n;this.m.makeScale(0,0,0);let s=(e.x+r())*v7,c=(e.z+r())*v7,[l,u,d,f,p,m]=[r(),r(),r(),r()*Math.PI*2,r(),r()],[h,g,_]=i.at(s,c,this.use),v=Math.max(0,g-.45)/.55,y=(_*(.55+.45*v)+.07*v+.012)*a*(1-.7*h);if(l<y+(.3*v+.04)){let e=this.world.ground(s,t+.6,c,b7);if(e&&e.normalY>.96){let t=l<y;if(t&&u>.12){let t=.045+.075*d*d+(_>.5?.02:0);this.s.set(t*(.75+.6*m),t*(.35+.9*p*m),t),this.q.setFromEuler(this.e.set((m-.5)*.35,f,(d-.5)*.5+(u>.55?Math.PI:0))),this.p.set(s,e.y+.004+(u>.55?t*.16:0),c);let[n,r,i]=x7[Math.min(x7.length-1,Math.floor(p*p*.6*x7.length+u*2.6))];this.c.setRGB(n,r,i).multiplyScalar(.7+.5*m)}else if(t)this.s.set(.012,.012,.06+.16*d),this.q.setFromEuler(this.e.set(0,f,0)),this.p.set(s,e.y+.003,c),this.c.setRGB(.1,.075,.05);else{let t=.005+.016*d**3;this.s.set(t*1.6,t*1.2,t),this.q.setFromEuler(this.e.set(0,f,Math.PI)),this.p.set(s,e.y+t*.42,c),this.c.setRGB(.24,.22,.19).multiplyScalar(.55+.9*p)}this.m.compose(this.p,this.q,this.s),this.mesh.setColorAt(o,this.c)}}this.mesh.setMatrixAt(o,this.m)}}},C7=.17,w7=7.5,T7=3.3,E7=/^(GLASS_|pane)/;function e9(e,t=C7){let n=e.map((e,t)=>t),r=e=>{for(;n[e]!==e;)e=n[e]=n[n[e]];return e},i=e.map((e,t)=>t).sort((t,n)=>e[t].u0-e[n].u0),a=[];for(let o of i){let i=e[o];a=a.filter(n=>e[n].u1+t>=i.u0);for(let s of a)e[s].v0-t<=i.v1&&i.v0-t<=e[s].v1&&(n[r(s)]=r(o));a.push(o)}return e.map((e,t)=>r(t))}function t9(e,t){let n=(e,t,n,r)=>{let i=Math.max(1,Math.round((t-e)/r)),a=(t-e)/i,o=Math.min(i-1,Math.max(0,Math.floor((n-e)/a)));return[e+o*a,e+(o+1)*a]},[r,i]=e.u1-e.u0>w7*1.3?n(e.u0,e.u1,(t.u0+t.u1)/2,w7):[e.u0,e.u1],[a,o]=e.v1-e.v0>T7*1.4?n(e.v0,e.v1,(t.v0+t.v1)/2,T7):[e.v0,e.v1];return{u0:Math.min(r,t.u0),u1:Math.max(i,t.u1),v0:Math.min(a,t.v0),v1:Math.max(o,t.v1)}}var n9=e=>Math.round(Math.min(32,Math.max(0,e))/32*65535);function r9(e){e.updateMatrixWorld(!0);let t=new Map,n=new Map;e.traverse(e=>{if(!I(e)||!e.geometry.index||!L(e).some(e=>E7.test(e.name)))return;for(let r of i9(e,n)){let e=t.get(r.plane);e?e.push(r):t.set(r.plane,[r])}let{count:r}=e.geometry.getAttribute(`position`);for(let t of[`aWindow`,`aPane`])e.geometry.setAttribute(t,new N(new Uint16Array(r*4),4,!0))});for(let e of t.values()){let t=e9(e),r=new Map;e.forEach((e,n)=>{let i=r.get(t[n]);i?Object.assign(i,{u0:Math.min(i.u0,e.u0),u1:Math.max(i.u1,e.u1),v0:Math.min(i.v0,e.v0),v1:Math.max(i.v1,e.v1)}):r.set(t[n],{u0:e.u0,u1:e.u1,v0:e.v0,v1:e.v1})}),e.forEach((e,i)=>{let a=n.get(e.mesh);for(let[n,o]of[[`aWindow`,t9(r.get(t[i]),e)],[`aPane`,e]]){let{array:t}=e.mesh.geometry.getAttribute(n);for(let n of e.points)[a[n*2]-o.u0,o.u1-a[n*2],a[n*2+1]-o.v0,o.v1-a[n*2+1]].forEach((e,r)=>t[n*4+r]=n9(e))}})}}function i9(e,t){let{geometry:n,matrixWorld:r}=e,[i,a]=[n.getAttribute(`position`),n.index],o=Uint32Array.from({length:i.count},(e,t)=>t),s=e=>{for(;o[e]!==e;)e=o[e]=o[o[e]];return e};for(let e=0;e<a.count;e+=3)o[s(a.getX(e+1))]=s(a.getX(e)),o[s(a.getX(e+2))]=s(a.getX(e));let c=new Map,l=new Map,[u,d,f]=[new E,new E,new E],p=(e,t)=>e.fromBufferAttribute(i,t).applyMatrix4(r);for(let e=0;e<a.count;e+=3){let[t,n,r]=[0,1,2].map(t=>a.getX(e+t));p(u,t);let i=p(d,n).sub(u).cross(p(f,r).sub(u)),o=s(t),c=l.get(o);c?c.add(i):l.set(o,i.clone())}for(let e=0;e<i.count;e++){let t=s(e),n=c.get(t);n?n.push(e):c.set(t,[e])}let m=new Float32Array(i.count*2);t.set(e,m);let h=[];for(let[t,n]of c){let r=l.get(t)?.normalize();if(!r||Math.abs(r.y)>.6)continue;let i=Math.hypot(r.x,r.z);if(i<.1)continue;let[a,o]=[-r.z/i,r.x/i],s={u0:1/0,u1:-1/0,v0:1/0,v1:-1/0};for(let e of n){p(u,e);let t=u.x*a+u.z*o;m[e*2]=t,m[e*2+1]=u.y,Object.assign(s,{u0:Math.min(s.u0,t),u1:Math.max(s.u1,t),v0:Math.min(s.v0,u.y),v1:Math.max(s.v1,u.y)})}p(u,n[0]),h.push({...s,mesh:e,points:n,plane:`${Math.round(Math.atan2(r.x,r.z)*28)}|${Math.round((u.x*r.x+u.z*r.z)/i/.12)}`})}return h}var a9={castcrete:[{colour:[16,14,11],leaves:null,form:0},{colour:[21,19,15],leaves:null,form:0}],stucco:[{colour:[154,128,104],leaves:[.84,.82,.79],form:0},{colour:[136,111,89],leaves:[.74,.71,.67],form:0},{colour:[167,142,102],leaves:[.78,.75,.69],form:0},{colour:[153,107,64],leaves:[.76,.62,.47],form:0},{colour:[92,62,39],leaves:[.52,.42,.33],form:0},{colour:[29,25,19],leaves:[.21,.215,.21],form:1},{colour:[107,93,72],leaves:[.21,.215,.21],form:1}]},o9=3.4,s9=(e,t,n,r)=>e.findIndex(({colour:e})=>Math.abs(e[0]-t)<2&&Math.abs(e[1]-n)<2&&Math.abs(e[2]-r)<2);function c9(e){e.updateMatrixWorld(!0);let t=[];e.traverse(e=>{if(!I(e)||!e.geometry.index)return;let n=a9[L(e)[0].name.split(`-`)[0]],r=e.geometry.getAttribute(`color`);n&&r&&t.push(...function(e,t,n){let r=e.geometry.index,i=new Int8Array(n.count),a=!1;for(let e=0;e<n.count;e++)i[e]=s9(t,n.getX(e)*255,n.getY(e)*255,n.getZ(e)*255),i[e]>=0&&(a=!0);if(!a)return[];let o=new Map,s=e=>{let t=e;for(;o.has(t)&&o.get(t)!==t;)t=o.get(t);return o.set(e,t),t},c=[];for(let e=0;e<r.count;e+=3){let t=r.getX(e);i[t]<0||(c.push(e),o.set(s(r.getX(e+1)),s(t)),o.set(s(r.getX(e+2)),s(t)))}let l=e.geometry.getAttribute(`position`),u=t=>new E().fromBufferAttribute(l,t).applyMatrix4(e.matrixWorld),d=new Map;for(let e of c){let n=[0,1,2].map(t=>r.getX(e+t)),[a,o,c]=n.map(u),l=s(n[0]),f=d.get(l)??{normal:new E,points:[],triangles:[],kind:t[i[n[0]]]};d.set(l,f),f.normal.add(o.clone().sub(a).cross(c.clone().sub(a))),f.points.push(a,o,c),f.triangles.push(e)}let f=new Set,p=[];for(let{normal:e,points:t,triangles:n,kind:r}of d.values()){e.normalize();let i=Math.hypot(e.x,e.z);if(i<.9)continue;let[a,o]=[e.x/i,e.z/i],s={u0:1/0,u1:-1/0,v0:1/0,v1:-1/0},c=-1/0;for(let e of t){let t=-o*e.x+a*e.z;Object.assign(s,{u0:Math.min(s.u0,t),u1:Math.max(s.u1,t),v0:Math.min(s.v0,e.y),v1:Math.max(s.v1,e.y)}),c=Math.max(c,a*e.x+o*e.z)}r.leaves&&Math.max(s.u1-s.u0,s.v1-s.v0)>o9||(n.forEach(e=>f.add(e)),r.leaves&&p.push({...s,nx:a,nz:o,out:c,form:r.form,leaves:r.leaves,plane:[Math.round(Math.atan2(a,o)*28),Math.round(c/.05),r.form].join(`|`)}))}if(f.size>0){let t=[];for(let e=0;e<r.count;e+=3)f.has(e)||t.push(r.getX(e),r.getX(e+1),r.getX(e+2));e.geometry.setIndex(new xt(t,1))}return p}(e,n,r))});let n=new Map;for(let e of t)n.set(e.plane,[...n.get(e.plane)??[],e]);let r=[];for(let e of n.values()){let t=new Map;e9(e,.06).forEach((n,r)=>{let{plane:i,...a}=e[r],o=t.get(n);o?Object.assign(o,{u0:Math.min(o.u0,a.u0),u1:Math.max(o.u1,a.u1),v0:Math.min(o.v0,a.v0),v1:Math.max(o.v1,a.v1),out:Math.max(o.out,a.out),leaves:o.leaves.map((e,t)=>Math.min(e,a.leaves[t]))}):t.set(n,a)}),r.push(...t.values())}return r}var l9=`
attribute vec4 aRect; // u0, u1, v0, v1
attribute vec4 aPlane; // nx, nz, distance, form
attribute vec3 aLeaves;
varying vec2 vAt; // metres in the plane
varying vec4 vRect;
varying vec4 vLeaves; // and the form
varying float vFar;
void main() {
  vRect = aRect;
  vec2 size = vec2( aRect.y - aRect.x, aRect.w - aRect.z );
  // Room for soft edges.
  // On the narrow front of a ledge a cushion has to end with the ledge.
  vec2 more = aPlane.w > 0.5 ? vec2( 0.10 + size.x * 0.25, size.y < 0.14 ? 0.0 : 0.05 + size.y * 0.5 ) : vec2( 0.05 + size.x * 0.12, 0.02 );
  vec2 at = position.xy + 0.5;
  vAt = vec2( mix( aRect.x - more.x, aRect.y + more.x, at.x ), mix( aRect.z - more.y * ( aPlane.w > 0.5 ? 0.0 : 5.0 ), aRect.w + ( aPlane.w > 0.5 ? more.y : 0.0 ), at.y ) );
  vLeaves = vec4( aLeaves, aPlane.w );
  // A few millimetres in front: the files round every place to about that much.
  vec3 place = vec3( aPlane.x, 0.0, aPlane.y ) * ( aPlane.z + 0.012 ) + vec3( - aPlane.y, 0.0, aPlane.x ) * vAt.x;
  place.y = vAt.y;
  vec4 seen = viewMatrix * vec4( place, 1.0 );
  vFar = - seen.z;
  gl_Position = projectionMatrix * seen;
}
`,u9=`
uniform sampler2D uNoise;
varying vec2 vAt;
varying vec4 vRect;
varying vec4 vLeaves;
varying float vFar;
void main() {
  vec2 size = vec2( vRect.y - vRect.x, vRect.w - vRect.z ), middle = vec2( vRect.x + vRect.y, vRect.z + vRect.w ) * 0.5;
  float dark;
  if ( vLeaves.w > 0.5 ) {
    // Mould: thickest where the water lands, ragged all round.
    vec4 n = texture2D( uNoise, vAt * 1.9 ) - 0.5;
    float ragged = ( n.r + n.g * 0.6 ) * 0.9;
    bool front = size.y < 0.14; // of a ledge, where it hangs from the upper edge
    vec2 q = vec2( vAt.x - middle.x, front ? vRect.w - vAt.y : vAt.y - vRect.z ) / vec2( size.x * 0.5 + 0.08, size.y + 0.05 );
    dark = 1.0 - smoothstep( 0.25, 1.0, length( q ) + ragged * 0.75 );
    dark *= 0.75 + 0.5 * n.b;
  } else {
    // Runs: each column of the noise ends somewhere else, thin ones start where wide ones have dried up.
    vec4 wide = texture2D( uNoise, vec2( vAt.x * 0.9, vAt.y * 0.03 + vRect.x ) ) - 0.5;
    vec4 thin = texture2D( uNoise, vec2( vAt.x * 3.7, vAt.y * 0.10 + vRect.z ) ) - 0.5;
    float across = abs( vAt.x - middle.x ) / ( size.x * 0.5 + 0.04 );
    float down = ( vRect.w - vAt.y ) / size.y;
    float reach = clamp( 0.8 + wide.r * 1.1 + thin.g * 0.9 - 0.35 * across * across, 0.15, 1.05 );
    dark = ( 1.0 - smoothstep( 0.55, 1.05, across ) ) * ( 1.0 - smoothstep( reach * 0.25, reach, down ) ) * smoothstep( 0.0, 0.03, down + 0.012 );
    dark *= size.x < 0.12 ? 0.9 : smoothstep( -0.30, 0.30, thin.r * 0.9 + wide.g * 0.5 );
  }
  dark = clamp( dark, 0.0, 1.0 ) * exp( - vFar * 0.004 );
  gl_FragColor = vec4( mix( vec3( 1.0 ), vLeaves.rgb, dark ), 1.0 );
}
`,d9=(e,t,n,r=!1,i=!1,a=0,o=0,s=0)=>({tone:e,gloss:t,waves:n,untile:r,puddles:i,grain:a,cracks:o,calm:s}),f9=[[/texasphalt_04/,d9([.04,0],.18,.012,!0,!0,1.1,.0022,.85)],[/^GLASS_mirror/,d9([.1,0],.05,.014)],[/^GLASS_/,d9([.45,.1],.1,.022)],[/^pane/,d9([.07,.03],.1,.012)],[/^(stucco|smooth)/,d9([.03,0],.18,.018,!0,!1,.7)],[/^(concrete|castcrete|slab|roadconc)/,d9([.05,0],.2,.012,!0,!0,1.4,.0011,.75)],[/^asphalt/,d9([.06,0],.18,.012,!0,!0,1.1,.0022,.8)],[/^(pavers|brickpave|crazy)/,d9([.06,0],.18,.02,!1,!0,.8)],[/^(tile|granite|terrazzo|tilebrick)/,d9([.03,0],.15,.008)],[/^(seam|corrugated|shutter|rusted)/,d9([.04,0],.18,.02)],[/^(metal|steel|plastic|plain)/,d9([.03,0],.15,.012)],[/^fabric/,d9([.03,0],.1,.05)],[/^(soil|wildgrass|lawn)/,d9([.12,.06],.1,0,!0)],[/^(wood|bitumen|paint)/,d9([.04,0],.18,.01)]],p9=256;function m9(e=p9){let t=new Uint8Array(e*e*4),n=1975,r=()=>(n=n*1664525+0x3c6ef35f>>>0)/4294967296,i=e=>[(1-e)**3/6,(3*e**3-6*e*e+4)/6,(-3*e**3+3*e*e+3*e+1)/6,e**3/6];for(let n=0;n<4;n++){let a=new Float32Array(e*e);for(let t=5,n=1;t<=e/6;t=Math.round(t*1.7),n*=.72){let o=Float32Array.from({length:t*t},r),[s,c]=[r(),r()].map(n=>Array.from({length:e},(r,a)=>{let o=a*t/e+n,s=Math.floor(o);return{at:[0,1,2,3].map(e=>(s+e)%t),w:i(o-s)}})),l=new Float32Array(t*e);for(let n=0;n<t;n++)for(let r=0;r<e;r++)for(let i=0;i<4;i++)l[n*e+r]+=o[n*t+s[r].at[i]]*s[r].w[i];for(let t=0;t<e;t++)for(let r=0;r<e;r++)for(let i=0;i<4;i++)a[t*e+r]+=n*l[c[t].at[i]*e+r]*c[t].w[i]}let o=a.reduce((e,t)=>e+t,0)/a.length,s=Math.sqrt(a.reduce((e,t)=>e+(t-o)**2,0)/a.length);for(let e=0;e<a.length;e++)t[e*4+n]=Math.min(255,Math.max(0,127.5+(a[e]-o)/s*46))}return t}var h9=12,g9=.08;function _9(e=512){let t=new Uint8Array(e*e*2).fill(255),n=77,r=()=>(n=n*1664525+0x3c6ef35f>>>0)/4294967296,i=h9/e,a=Math.ceil(g9/i),o=(n,r,o,s)=>{let[c,l]=[o-n,s-r],[u,d]=[Math.floor(n/i),Math.floor(r/i)];for(let o=d-a-2;o<=d+a+2;o++)for(let s=u-a-2;s<=u+a+2;s++){let[a,u]=[(s+.5)*i-n,(o+.5)*i-r],d=Math.min(1,Math.max(0,(a*c+u*l)/(c*c+l*l))),f=Math.min(255,Math.round(Math.hypot(a-c*d,u-l*d)/g9*255)),p=(o%e+e)%e*e+(s%e+e)%e;f>=t[p*2]||(t[p*2]=f,t[p*2+1]=Math.round(128+(c*u-l*a<0?-.5:.5)*f*.99))}},s=(e,t,n,i,a)=>{let c=0;for(let l=0;l<i;){let i=.025+r()*.06;c=c*.9+(r()-.5)*.35;let u=n+c+(r()-.5)*1.5,[d,f]=[e+Math.cos(u)*i,t+Math.sin(u)*i];o(e,t,d,f),[e,t]=[d,f],l+=i,a&&r()<.02&&s(e,t,n+(r()<.5?-1:1)*(.6+r()*.7),.3+r()*1.1,!1)}};for(let e=0;e<9;e++)s(r()*h9,r()*h9,r()*Math.PI*2,1.5+r()*3.5,!0);return t}var v9=`varying vec3 vDetailPos;
varying vec3 vDetailNormal;
#ifdef DETAIL_WINDOW
  attribute vec4 aWindow;
  attribute vec4 aPane;
  varying vec4 vWindow;
  varying vec4 vPane;
#endif
`,y9=`#include <project_vertex>
{
  vec4 detailPlace = vec4( transformed, 1.0 );
  vec3 detailFacing = objectNormal;
  // Parts are drawn in batches, each with a matrix of its own that also unpacks its positions.
  #ifdef USE_BATCHING
    detailPlace = batchingMatrix * detailPlace;
    detailFacing = mat3( batchingMatrix ) * detailFacing;
  #endif
  #ifdef USE_INSTANCING
    detailPlace = instanceMatrix * detailPlace;
    detailFacing = mat3( instanceMatrix ) * detailFacing;
  #endif
  vDetailPos = ( modelMatrix * detailPlace ).xyz;
  vDetailNormal = mat3( modelMatrix ) * detailFacing;
  #ifdef DETAIL_WINDOW
    vWindow = aWindow * ${32 .toFixed(1)};
    vPane = aPane * ${32 .toFixed(1)};
  #endif
}
`,b9=`
varying vec3 vDetailPos;
varying vec3 vDetailNormal;
uniform sampler2D uDetailNoise;
uniform vec3 uDetailTone; // slow tone, fine tone, gloss
uniform float uDetailWaves;
uniform float uDetailWet; // 0 dry, 1 after rain
uniform float uDetailPuddles;
uniform vec2 uDetailRain; // how hard it rains now, and the seconds
/** Slope of the rings that drops leave on standing water: one drop at a time in each square of a hand's width. */
vec2 detailRings( vec2 at ) {
  vec2 slope = vec2( 0.0 );
  for ( int k = 0; k < 2; k ++ ) {
    vec2 q = at * ( k == 0 ? 4.6 : 3.1 ) + float( k ) * 7.3, cell = floor( q );
    float seed = fract( sin( dot( cell, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ), t = uDetailRain.y * 1.25 + seed * 9.0, n = floor( t ), age = t - n;
    vec2 middle = 0.3 + 0.4 * fract( sin( vec2( n + seed * 31.0, n * 1.7 + seed * 57.0 ) ) * 43758.5453 ), d = q - cell - middle;
    float far = length( d ), ring = far - age * 0.62;
    slope += d / max( far, 0.02 ) * sin( ring * 46.0 ) * exp( - ring * ring * 160.0 ) * ( 1.0 - age ) * ( 1.0 - age ) * ( 1.0 - smoothstep( 0.3, 0.5, max( abs( q.x - cell.x - 0.5 ), abs( q.y - cell.y - 0.5 ) ) ) );
  }
  return slope;
}
uniform float uDetailOut; // 1 while the visitor is under the open sky
uniform float uDetailLevel; // 0 off, 1 noises, 2 also the second look at each scan
uniform float uDetailGrain;
uniform float uDetailCalm;
uniform float uDetailCrackWidth;
uniform sampler2D uDetailCracks;
#ifdef DETAIL_WINDOW
  varying vec4 vWindow; // metres to the left, right, lower and upper edge of the window
  varying vec4 vPane; // and of the pane
  float detailCover = 0.0; // how much of a curtain or blind stands in the way
  vec3 detailCloth = vec3( 0.0 );
  vec3 detailRoom = vec3( 0.0 ); // how much of the light outside comes back out of the room
  vec3 detailLit = vec3( 0.0 ); // what its own lamps send out
#endif
float detailHash( float n ) { return fract( sin( n * 12.9898 ) * 43758.5453 ); }

#if defined( GROUND_HARD ) || defined( GROUND_SOFT ) || defined( GROUND_PAINT )
uniform sampler2D uDetailUse;
uniform vec4 uDetailBounds;
float groundRelief = 0.0;
float groundLies = 0.34; // how thick sand lies at the edges
float groundShows = 0.75; // and how much of the tone below it shows
vec4 groundTiny = vec4( 0.0 );
/** A small round spot in some of the squares of a grid: 1 inside. */
float groundSpot( vec2 at, float size, float share, float small, float large, float ragged ) {
  vec2 q = at / size, cell = floor( q );
  float a = fract( sin( dot( cell, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ), b = fract( a * 57.31 ), c = fract( a * 137.7 ), d = fract( a * 311.3 );
  if ( a > share ) return 0.0;
  float r = mix( small, large, d * d ), far = length( ( q - cell - 0.2 - 0.6 * vec2( b, c ) ) * size ) + ragged * r;
  return 1.0 - smoothstep( r * 0.2, r, far );
}
#endif


float wearOf( vec3 at ) {
  if ( at.x < -128.0 && at.z < -14.0 && at.z > -90.0 ) return 1.0; // Integrated School
  if ( at.x < -160.0 && at.z > 14.0 && at.z < 90.0 ) return 0.12; // the Lokal, kept with care
  if ( at.x < -120.0 && at.z > 120.0 ) return 0.3; // School of Management
  if ( at.x > 70.0 && at.z > 25.0 && at.z < 90.0 ) return 0.15; // library
  if ( at.x < -225.0 ) return 0.4; // Professional building
  return 0.55;
}
/** The porch and the corridors of the Main Building, whose lamps would pass for an open sky: smallest and largest x and z. */
bool wearRoofed( vec3 at ) {
  if ( abs( at.x ) < 2.14 && at.z > 1.7 && at.z < 24.28 && at.y < 0.45 ) return true; // the porch under the front stairs
  if ( abs( at.x ) < 9.72 && at.z > -10.35 && at.z < 1.6 && at.y > -1.6 && at.y < 13.0 ) return true; // the lobby, the stairs beside it and what lies above
  if ( at.x < -67.4 || at.x > 68.4 || at.z < -36.7 || at.z > -3.7 || at.y < -1.1 || at.y > 13.0 ) return false;
  if ( at.z > -6.7 || at.x < -58.3 || at.x > 58.8 ) return at.y < 2.4 && abs( at.x ) > 58.2 && ( at.z > -10.15 || at.z < -30.2 ); // the far ends of the first floor
  if ( at.y < 2.0 && at.x > 23.9 && at.x < 42.0 && at.z > -33.7 ) return true; // also the plain walls of the rooms between the small courts
  return at.z > -10.05 || abs( at.x ) < 9.8 && at.z > -10.35 || at.x < -9.5 && at.z < -33.5 || at.x > 9.9 && at.z > -33.7 && at.z < -30.6
    || at.x < -54.9 || at.x > 24.45 && at.x < 41.5 && at.z > -33.7 || at.x > 55.8 && at.z > -33.7 || at.x > -14.4 && at.x < -9.5 && at.z > -10.2 || at.x > -14.1 && at.x < -11.9 && at.z > -12.3;
}
/** The lift shaft in the large court, which fair_2.jpg shows pale and almost clean. */
bool wearClean( vec3 at ) { return at.x > -14.45 && at.x < -11.65 && at.z > -14.45 && at.z < -10.12; }
float wearTile = 0.0; // a number of its own for each light of a window
`,x9=`
vec3 detailSide = abs( normalize( vDetailNormal ) );
bool detailFloor = detailSide.y > 0.6;
vec2 detailUv = detailFloor ? vDetailPos.xz : ( detailSide.x > detailSide.z ? vDetailPos.zy : vDetailPos.xy );
vec4 detailSlow = vec4( 0.0 );
vec4 detailFine = vec4( 0.0 );
float detailPuddle = 0.0;
vec2 detailGrain = vec2( 0.0 );
float detailPane = 0.0;
// Metres that one pixel covers, and how well things a few millimetres wide can be seen.
float detailPixel = max( length( dFdx( vDetailPos ) ), length( dFdy( vDetailPos ) ) );
float detailNear = 1.0 - smoothstep( 0.002, 0.009, detailPixel );
if ( uDetailLevel > 0.5 ) {
  detailSlow = texture2D( uDetailNoise, detailUv * 0.117 ) - 0.5;
  detailFine = texture2D( uDetailNoise, mat2( 0.86, 0.51, -0.51, 0.86 ) * detailUv * 0.71 + 0.31 ) - 0.5;
}
`,S9=`
#ifdef USE_MAP
  vec4 detailTexel = texture2D( map, vMapUv );
  #ifdef DETAIL_POURED
    if ( uDetailLevel > 0.5 ) {
      // Either copy will do, without blending: once both are even, no edge shows between them.
      vec2 detailAt = vMapUv, detailDx = dFdx( vMapUv ), detailDy = dFdy( vMapUv );
      #ifdef DETAIL_UNTILE
        if ( uDetailLevel > 1.5 && detailSlow.b + detailFine.a * 0.35 > 0.0 ) {
          const mat2 detailTwist = mat2( 0.80, -0.53, 0.53, 0.80 ) * 0.81;
          detailAt = detailTwist * vMapUv + 0.37;
          detailTexel = textureGrad( map, detailAt, detailTwist * detailDx, detailTwist * detailDy );
        }
      #endif
      // Each point against its neighbourhood, a few hands wide. What is left is the grain.
      vec2 detailSize = vec2( textureSize( map, 0 ) );
      float detailLod = 0.5 * log2( max( dot( detailDx * detailSize, detailDx * detailSize ), dot( detailDy * detailSize, detailDy * detailSize ) ) );
      vec3 detailLocal = textureLod( map, detailAt, max( 4.5, detailLod ) ).rgb;
      vec3 detailMean = textureLod( map, detailAt, 12.0 ).rgb;
      detailTexel.rgb *= mix( vec3( 1.0 ), detailMean / max( detailLocal, vec3( 0.05 ) ), uDetailCalm );
    }
  #elif defined( DETAIL_UNTILE )
    if ( uDetailLevel > 1.5 ) {
      vec4 detailOther = texture2D( map, mat2( 0.80, -0.53, 0.53, 0.80 ) * vMapUv * 0.81 + 0.37 );
      detailTexel = mix( detailTexel, detailOther, smoothstep( -0.02, 0.02, detailSlow.b + detailFine.a * 0.35 ) );
    }
  #endif
  diffuseColor *= detailTexel;
#endif
`,C9=`
diffuseColor.rgb *= max( 0.2, 1.0 + detailSlow.r * uDetailTone.x + detailFine.g * uDetailTone.y );
#if defined( DETAIL_GRAIN ) && defined( USE_NORMALMAP_TANGENTSPACE )
  // Slopes for the choice of the level are taken out here, because inside a branch they are undefined.
  const mat2 detailTurn = mat2( 0.80, 0.60, -0.60, 0.80 );
  vec2 detailFiner = detailTurn * vNormalMapUv * 3.3 + 0.19, detailFinerX = dFdx( detailFiner ), detailFinerY = dFdy( detailFiner );
  if ( uDetailLevel > 1.5 && detailNear > 0.0 ) {
    // The relief of the scan, 3.3 times finer and turned. The slopes are turned back.
    vec2 detailTilt = textureGrad( normalMap, detailFiner, detailFinerX, detailFinerY ).xy * 2.0 - 1.0;
    detailGrain = ( detailTilt * detailTurn ) * uDetailGrain * detailNear;
    // Little light gets out of the pores.
    diffuseColor.rgb *= 1.0 - 0.7 * min( length( detailGrain ), 0.45 );
  }
#endif
#ifdef DETAIL_POURED
  vec2 detailPlan = mat2( 0.94, 0.34, -0.34, 0.94 ) * vDetailPos.xz / ${h9.toFixed(1)}, detailPlanX = dFdx( detailPlan ), detailPlanY = dFdy( detailPlan );
  if ( uDetailLevel > 0.5 && detailFloor && detailPixel < 0.03 ) {
    // Only some stretches of ground have cracked, and there the cracks run thin at both ends.
    float detailOpen = smoothstep( 0.03, 0.12, detailSlow.a );
    if ( detailOpen > 0.0 ) {
      vec2 detailLine = textureGrad( uDetailCracks, detailPlan, detailPlanX, detailPlanY ).rg;
      float detailApart = max( abs( detailLine.g - 0.50196 ) * 2.0, detailLine.r - 0.2 ) * ${g9.toFixed(3)};
      float detailWidth = uDetailCrackWidth * detailOpen * ( 1.0 + detailFine.r * 1.6 );
      float detailCrack = ( 1.0 - smoothstep( detailWidth, detailWidth + max( detailPixel, 0.001 ), detailApart ) ) * min( 1.0, detailWidth * 2.0 / detailPixel );
      // Dust gathers along the edges.
      diffuseColor.rgb *= ( 1.0 - 0.78 * detailCrack ) * ( 1.0 - 0.07 * detailOpen * ( 1.0 - smoothstep( 0.1, 0.45, detailLine.r ) ) );
    }
  }
#endif
`,w9=`#include <color_fragment>
#if defined( DETAIL_CLEAR ) || defined( DETAIL_MIRROR )
  detailPane = 7.0;
#elif defined( DETAIL_WINDOW ) && defined( BAKE_FIXED ) && ( defined( USE_COLOR ) || defined( USE_COLOR_ALPHA ) )
  if ( ! detailFloor ) {
    detailPane = floor( dot( vColor.rgb, vec3( 65535.0 ) ) + 0.5 );
    vec2 window = vec2( vWindow.x + vWindow.y, vWindow.z + vWindow.w );
    vec3 detailOut = normalize( vDetailNormal ), detailLook = normalize( vDetailPos - cameraPosition );
    float detailInto = - dot( detailLook, detailOut );
    if ( min( window.x, window.y ) > 0.12 && detailInto > 0.0 ) {
      vec3 along = normalize( vec3( - detailOut.z, 0.0, detailOut.x ) );
      // One number for each window: from its middle, its head and the plane it lies in.
      float id = mod( floor( ( dot( vDetailPos, along ) + ( vWindow.y - vWindow.x ) * 0.5 ) * 3.0 + 0.3717 ) + 71.0 * floor( ( vDetailPos.y + vWindow.w ) * 3.0 + 0.3717 ) + 37.0 * floor( dot( vDetailPos, detailOut ) + 0.3717 ), 4093.0 );
      vec3 way = vec3( dot( detailLook, along ), detailLook.y, max( detailInto, 0.06 ) );
      bool lamps = detailHash( id + 4.7 ) < mix( 0.16, 0.34, uLampNight );
      // Glass down to the floor under a canopy whose lamps burn is an entrance, and the hall behind it is lit as well.
      bool lobby = ( window.y > 2.1 || window.y > 1.5 && window.x < 1.1 ) && uLampNight > 0.5 && lampLight( vDetailPos + along * ( vWindow.y - vWindow.x ) * 0.5 + vec3( 0.0, ( vWindow.w - vWindow.z ) * 0.5, 0.0 ), detailOut ).g > 0.06;
      lamps = lamps || lobby;
      vec3 lampTone = detailHash( id + 6.1 ) < 0.6 ? vec3( 0.88, 1.0, 1.06 ) : vec3( 1.12, 0.96, 0.7 );
      float lampLevel = lamps ? 1.0 : 0.0;
      if ( uDetailLevel < 0.5 ) {
        // Weak machines get an even glow where a lamp is on.
        #ifdef DETAIL_PANE
          detailLit = vColor.rgb * lampTone * lampLevel * ( 0.09 + 0.14 * vWindow.z / window.y );
        #else
          detailLit = vec3( 0.17, 0.16, 0.14 ) * lampTone * lampLevel * ( 0.4 + 0.5 * vWindow.z / window.y );
        #endif
      } else {
      #ifdef DETAIL_PANE
        // Figured glass scatters what is behind it: brighter towards the ceiling, darker where furniture stands against it.
        float low = smoothstep( 0.0, 0.7, vWindow.z + detailSlow.g * 0.6 );
        detailLit = vColor.rgb * lampTone * lampLevel * mix( 0.45, 1.0, low ) * 0.5
          // The nearest tube is a soft patch of its own, somewhere in the upper half.
          * ( 0.22 + 0.4 * smoothstep( 0.1, 1.0, vWindow.z / window.y ) + 0.75 * exp( - pow( ( vWindow.w - window.y * 0.18 ) * 2.6, 2.0 ) - pow( ( vWindow.x - window.x * ( 0.25 + 0.5 * detailHash( id + 14.9 ) ) ) * 0.95, 2.0 ) ) );
        diffuseColor.rgb *= mix( 0.84, 1.0, low );
      #else
        float deep = 3.4 + 3.0 * detailHash( id + 1.3 );
        float up = 0.3 + 0.35 * detailHash( id + 2.9 ), down = lobby || window.y > 2.1 ? 0.06 : 0.85;
        vec2 beside = 0.25 + 2.2 * vec2( detailHash( id + 3.3 ), detailHash( id + 7.7 ) );
        vec3 start = vec3( vWindow.x, vWindow.z + down, 0.0 );
        float tx = ( way.x > 0.0 ? vWindow.y + beside.y : vWindow.x + beside.x ) / max( abs( way.x ), 1e-4 );
        float ty = ( way.y > 0.0 ? vWindow.w + up : vWindow.z + down ) / max( abs( way.y ), 1e-4 );
        float t = min( deep / way.z, min( tx, ty ) );
        vec3 paint = mix( vec3( 0.62, 0.57, 0.48 ), vec3( 0.52, 0.58, 0.54 ), detailHash( id + 5.9 ) );
        float tube = 0.0;
        if ( t == ty ) {
          paint = way.y > 0.0 ? vec3( 0.66 ) : vec3( 0.3, 0.26, 0.22 );
          if ( way.y > 0.0 ) {
            vec2 cell = abs( fract( ( start.xz + way.xz * t ) / vec2( 2.4, 1.7 ) + 0.37 ) - 0.5 ) * vec2( 2.4, 1.7 );
            float soft = 0.02 + detailPixel;
            tube = ( 1.0 - smoothstep( 0.58, 0.58 + soft, cell.x ) ) * ( 1.0 - smoothstep( 0.05, 0.05 + soft, cell.y ) );
          }
        }
        // Chairs, tables and cupboards as plain shapes in two rows, the far row first.
        for ( int k = 0; k < 2; k ++ ) {
          float far = k == 0 ? deep - 0.5 : 0.9 + 1.1 * detailHash( id + 8.3 ), tf = far / way.z;
          if ( tf < t ) {
            vec3 at = start + way * tf;
            float place = at.x / ( k == 0 ? 0.95 : 0.7 ), n = floor( place ), edge = abs( place - n - 0.5 );
            float high = ( k == 0 ? 0.8 + 1.1 * detailHash( n + id * 1.7 ) : 0.5 + 0.45 * detailHash( n + id * 2.3 ) ) * step( 0.3, detailHash( n * 3.1 + id ) );
            if ( at.y < high && edge < 0.44 ) {
              t = tf;
              tube = 0.0;
              paint = mix( vec3( 0.17, 0.12, 0.08 ), vec3( 0.2, 0.23, 0.26 ), detailHash( n * 5.3 + id ) ) * ( 0.7 + 0.5 * at.y / high );
            }
          }
        }
        float back = way.z * t;
        detailRoom = paint * ( 0.02 + 0.17 * exp( - back * 0.55 ) );
        // Lamps under the ceiling light the upper walls most, and the corners least.
        vec3 found = start + way * t;
        float aloft = clamp( found.y / ( window.y + up + down ), 0.0, 1.0 ), nook = min( min( found.x + beside.x, window.x + beside.y - found.x ), deep - back );
        detailLit = lampTone * lampLevel * ( paint * ( 0.13 + 0.34 * aloft * aloft ) * ( 0.55 + 0.45 * smoothstep( 0.0, 1.1, nook ) ) + tube * 2.4 );
        // Narrow panes in doors have nothing in front of the room.
        if ( window.x > 0.9 && window.y > 0.7 && ! lobby ) {
          float s = dot( vDetailPos + detailLook * ( 0.12 / way.z ), along ), kind = detailHash( id + 9.1 ), size = detailHash( id + 10.7 );
          vec2 across = vec2( vWindow.x + way.x * 0.12 / way.z, vWindow.w - way.y * 0.12 / way.z );
          vec3 cloth = detailHash( id + 11.3 ) < 0.5 ? mix( vec3( 0.66, 0.6, 0.48 ), vec3( 0.6, 0.6, 0.56 ), size ) : mix( vec3( 0.4, 0.5, 0.56 ), vec3( 0.5, 0.56, 0.44 ), size );
          if ( kind < 0.62 ) {
            // Curtains, drawn to the sides or almost shut.
            vec2 open = kind < 0.42 ? vec2( 0.1 + 0.3 * size, 0.1 + 0.3 * detailHash( id + 12.1 ) ) : vec2( 0.47, 0.5 );
            float fold = s * 52.0 + sin( s * 9.0 + id ) * 2.2;
            float hem = sin( fold * 0.5 ) * 0.02;
            detailCover = max( 1.0 - smoothstep( 0.0, 0.02 + detailPixel, across.x - window.x * open.x + hem ), 1.0 - smoothstep( 0.0, 0.02 + detailPixel, window.x * ( 1.0 - open.y ) - across.x + hem ) );
            detailCloth = cloth * mix( 0.62 + 0.38 * sin( fold ), 0.62, smoothstep( 0.02, 0.07, detailPixel ) );
          } else if ( kind < 0.82 ) {
            // A blind, let down part of the way.
            float drop = window.y * ( 0.2 + 0.8 * size ), slat = fract( across.y / 0.028 );
            detailCover = 1.0 - smoothstep( 0.0, 0.01 + detailPixel, across.y - drop );
            detailCloth = vec3( 0.62, 0.6, 0.55 ) * mix( 0.55 + 0.45 * slat, 0.78, smoothstep( 0.005, 0.014, detailPixel ) );
          }
          detailLit = mix( detailLit, detailCloth * lampTone * lampLevel * ( 0.16 + 0.24 * smoothstep( 0.0, 1.0, vWindow.z / window.y ) ), detailCover );
          detailRoom *= 1.0 - detailCover;
          diffuseColor.rgb += detailCloth * detailCover * 0.27;
        }
      #endif
        // Dust and old putty along the frame, more of it at the bottom.
        float rim = min( min( vPane.x, vPane.y ), min( vPane.z * 0.7, vPane.w ) );
        float film = ( 0.06 + 0.5 * exp( - max( rim, 0.0 ) * 55.0 ) ) * clamp( 0.75 + detailFine.r * 1.6 + detailSlow.g, 0.1, 1.4 );
        diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.36, 0.33, 0.28 ), film * 0.42 );
      }
    }
  }
#endif

#if defined( DETAIL_WINDOW ) && ! defined( DETAIL_CLEAR ) && defined( BAKE_FIXED ) && ( defined( USE_COLOR ) || defined( USE_COLOR_ALPHA ) )
  if ( ! detailFloor && uDetailLevel > 0.5 && uBakeSky > 0.5 ) {
    vec2 wearSize = vec2( vWindow.x + vWindow.y, vWindow.z + vWindow.w );
    float wearBars = 0.0, wearLow = 0.0, wearRows = 4.0;
    if ( vDetailPos.x < -128.0 ) {
      if ( abs( wearSize.y - 1.89 ) < 0.02 ) wearLow = 1.505;
      else if ( wearSize.y > 1.94 && wearSize.y < 2.12 ) { wearLow = 1.125; wearRows = 3.0; }
      wearBars = max( 2.0, floor( wearSize.x / 0.391 + 0.5 ) );
    } else {
      if ( abs( wearSize.y - 1.825 ) < 0.02 ) wearLow = wearSize.y - 0.37;
      else if ( abs( wearSize.y - 2.07 ) < 0.02 ) wearLow = 1.32;
      wearBars = 2.0 * max( 1.0, floor( wearSize.x / 0.8 + 0.5 ) );
    }
    if ( wearLow > 0.0 && wearSize.x > 0.7 && wearSize.x < 7.0 ) {
      vec3 wearOut = normalize( vDetailNormal );
      float wearSide = dot( vDetailPos, normalize( vec3( - wearOut.z, 0.0, wearOut.x ) ) );
      float wearId = mod( floor( ( wearSide + ( vWindow.y - vWindow.x ) * 0.5 ) * 2.0 + 0.3717 ) * 5.0 + floor( ( vDetailPos.y + vWindow.w ) * 2.0 + 0.3717 ) * 11.0 + floor( dot( vDetailPos, wearOut ) + 0.3717 ) * 3.0, 509.0 );
      float wearColumn = floor( vWindow.x / wearSize.x * wearBars ), wearRow = floor( vWindow.z / wearLow * wearRows );
      if ( wearRow >= wearRows ) { wearRow = 7.0; wearColumn = floor( wearColumn * 0.5 ); }
      wearTile = detailHash( wearId * 1.37 + wearColumn * 7.13 + wearRow * 31.7 );
      float wearOther = detailHash( wearTile * 91.7 + 3.3 );
      #ifdef DETAIL_PANE
        diffuseColor.rgb *= 0.86 + 0.24 * wearTile;
        if ( wearOther < 0.016 ) diffuseColor.rgb = vec3( 0.045, 0.05, 0.052 ); // clear glass, and the room is dark
        else if ( wearOther < 0.034 ) diffuseColor.rgb *= 1.55;
      #else
        // Dust lies thicker on some than on others.
        diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.33, 0.33, 0.30 ), 0.03 + 0.11 * wearTile );
        if ( wearOther < 0.03 ) {
          diffuseColor.rgb = vec3( 0.23, 0.25, 0.225 ); // an obscured one among clear ones
          detailRoom *= 0.15;
          detailLit *= 0.8;
        }
      #endif
    }
  }
#endif
`,T9=`#include <lights_physical_fragment>
#ifdef DETAIL_WINDOW
  #ifdef DETAIL_PANE
    material.specularColor = vec3( 0.075 );
  #elif defined( DETAIL_CLEAR )
    // The glazing of the library shows the sky as brightly as a mirror in the photographs. From inside nothing of it is seen.
    material.specularColor = vec3( mix( 0.1, 0.26, uDetailOut ) );
  #else
    material.specularColor = vec3( 0.1 );
  #endif
  material.specularColorBlended = mix( material.specularColor, diffuseColor.rgb, metalnessFactor );
#endif
`,E9=`#include <roughnessmap_fragment>
roughnessFactor += ( detailSlow.g + detailFine.b ) * uDetailTone.z + 0.5 * length( detailGrain );
#ifdef BAKE_SUN_MAP
  #ifdef DETAIL_POURED
    if ( uDetailLevel > 0.5 && detailFloor ) {
      // One point of the traced map is a hand wide, and its grain draws clouds on the road. Stains larger than a metre stay.
      float detailWear = textureLod( lightMap, vLightMapUv, 2.6 ).a * 2.0;
      diffuseColor.rgb *= mix( 1.0, detailWear / max( bakeWear, 0.2 ), 0.88 );
      bakeWear = mix( bakeWear, detailWear, 0.88 );
    }
  #elif defined( DETAIL_PAINTED )
    if ( uDetailLevel > 1.5 ) {
      // On paint the same dirt is a third fainter.
      float detailWear = mix( 1.0, bakeWear, 0.65 );
      diffuseColor.rgb *= detailWear / max( bakeWear, 0.2 );
      bakeWear = detailWear;
    }
  #endif
  roughnessFactor += 0.22 * ( 1.0 - clamp( bakeWear, 0.0, 1.0 ) );
#endif
#ifdef DETAIL_WEATHERED
  if ( uDetailLevel > 0.5 && ! detailFloor && detailSide.y < 0.4 ) {
    float detailSoil = 0.3;
    #ifdef BAKE_SUN_MAP
      detailSoil = clamp( 1.05 - bakeWear, 0.0, 0.7 );
    #endif
    // Every face was painted at another time. The tone follows from the plane it lies in.
    float detailPlaneAt = dot( vDetailPos, normalize( vDetailNormal ) );
    diffuseColor.rgb *= 1.0 + 0.03 * sin( detailPlaneAt * 23.0 ) + 0.010 * sin( detailPlaneAt * 9.0 + vec3( 0.0, 0.8, 1.9 ) );
    // Rain has left thin runs: many where the traced map is dark, a few elsewhere.
    float detailSky = 1.0;
    #ifdef BAKE_FIXED
      detailSky = dot( bakedLight().rgb, vec3( 1.0 ) ) / dot( uBakeOpen, vec3( 1.0 ) );
    #endif
    // Only where the sky is in sight, not in corridors, and each run has an end.
    float detailRain = smoothstep( 0.2, 0.42, detailSky + detailSlow.r * 0.3 ) * smoothstep( -0.22, 0.12, texture2D( uDetailNoise, detailUv * vec2( 0.31, 0.19 ) + 0.7 ).b - 0.5 );
    // Nor in rooms, however bright their lamps are.
    float detailAir = wearRoofed( vDetailPos ) ? 0.0 : 1.0;
    #ifdef BAKE_FIXED
      detailAir *= uBakeSky;
    #endif
    if ( wearClean( vDetailPos ) ) {
      detailAir *= 0.06;
      #ifdef BAKE_SUN_MAP
        diffuseColor.rgb *= mix( 1.0, 0.96 / max( bakeWear, 0.3 ), 0.85 );
      #endif
    }
    detailRain *= detailAir;
    detailSoil *= 0.35 + 0.65 * detailAir;
    float detailRunA = texture2D( uDetailNoise, vec2( detailUv.x * 0.83, detailUv.y * 0.022 ) ).r - 0.5;
    float detailRunB = texture2D( uDetailNoise, vec2( detailUv.x * 2.9 + 0.3, detailUv.y * 0.05 + 0.6 ) ).g - 0.5;
    float detailRun = smoothstep( 0.02, 0.32, detailRunA * 0.8 + detailRunB * 0.75 + detailSlow.g * 0.35 );
    float detailGrime = detailRun * detailRain * ( 0.05 + 0.62 * detailSoil ) + detailSoil * 0.35 * max( 0.0, detailFine.r + detailFine.b );
    // A roller has gone over some spots with paint from another tin.
    vec2 detailCell = detailUv / vec2( 3.7, 2.3 ), detailTile = floor( detailCell );
    float detailMend = detailHash( detailTile.x * 7.3 + detailTile.y * 31.7 + floor( detailPlaneAt * 0.5 ) );
    if ( detailMend < 0.24 ) {
      vec2 apart = abs( ( detailCell - detailTile - 0.5 ) * vec2( 3.7, 2.3 ) ) - vec2( 0.3 + detailMend * 2.6, 0.75 - detailMend * 2.0 );
      float inside = 1.0 - smoothstep( -0.03, 0.03, max( apart.x, apart.y ) + ( detailFine.a + detailSlow.a ) * 0.22 );
      diffuseColor.rgb *= 1.0 + inside * ( detailMend < 0.12 ? 0.045 : -0.05 );
      detailGrime *= 1.0 - 0.6 * inside;
      roughnessFactor -= 0.08 * inside;
    }
    diffuseColor.rgb *= 1.0 - detailGrime * vec3( 0.80, 0.90, 1.0 );
    roughnessFactor += 0.15 * detailGrime;

    {
      float wearHere = wearOf( vDetailPos );
      #if defined( USE_COLOR ) || defined( USE_COLOR_ALPHA )
        float wearPale = smoothstep( 0.45, 0.75, dot( vColor.rgb, vec3( 0.3333 ) ) );
      #else
        float wearPale = 0.0;
      #endif
      // Mildew settles in spots where pale paint stays damp: they have a dark heart and no edge.
      float wearSpot = smoothstep( 0.22, 0.55, detailFine.r * 0.8 + detailSlow.a * 0.35 + detailSoil * 0.55 ) * detailRain;
      diffuseColor.rgb *= 1.0 - wearHere * wearPale * wearSpot * vec3( 0.27, 0.28, 0.30 );
      // Paint chalks and fades by the metre, a little warmer here and cooler there.
      diffuseColor.rgb *= 1.0 + 0.055 * ( detailSlow.b + detailFine.g * 0.5 ) * vec3( 0.9, 1.0, 1.15 );
    }
    #ifdef DETAIL_PAINTED
      if ( uDetailLevel > 1.5 && detailPixel < 0.006 ) {
        // Hairlines in the plaster.
        vec2 plan = detailUv.yx / 7.0 + 0.23;
        float open = smoothstep( 0.05, 0.16, detailSlow.a + detailSlow.r * 0.4 );
        vec2 line = textureLod( uDetailCracks, plan, 0.0 ).rg;
        float apart = max( abs( line.g - 0.50196 ) * 2.0, line.r - 0.2 ) * 0.047;
        diffuseColor.rgb *= 1.0 - 0.28 * open * ( 1.0 - smoothstep( 0.0004, 0.0012 + detailPixel * 0.6, apart ) ) * ( 1.0 - smoothstep( 0.003, 0.006, detailPixel ) );
      }
    #endif
  }
#endif

#if defined( DETAIL_EAVE ) && ( defined( USE_COLOR ) || defined( USE_COLOR_ALPHA ) )
  if ( ! detailFloor && max( vColor.r, vColor.g ) < 0.17 && vColor.r < vColor.b * 1.9 ) {
    float wearWide = texture2D( uDetailNoise, vec2( detailUv.x * 0.31 + 0.2, detailUv.y * 0.05 ) ).r - 0.5;
    vec2 wearThin = texture2D( uDetailNoise, vec2( detailUv.x * 1.07, detailUv.y * 0.16 + 0.4 ) ).gb - 0.5;
    float wearSpeck = texture2D( uDetailNoise, detailUv * vec2( 1.7, 1.1 ) ).a - 0.5;
    float wearRun = smoothstep( -0.2, 0.28, wearWide * 0.75 + wearThin.x * 0.55 + wearSpeck * 0.55 );
    float wearLime = smoothstep( 0.08, 0.34, wearThin.y - wearWide * 0.4 );
    diffuseColor.rgb *= ( mix( vec3( 1.12, 1.18, 1.24 ), vec3( 0.42, 0.45, 0.49 ), wearRun ) + 0.45 * wearLime * ( 1.0 - wearRun ) ) * ( 1.0 + 0.9 * wearSpeck );
    roughnessFactor = max( roughnessFactor, 0.85 );
  }
#endif

#if defined( DETAIL_METAL ) && defined( BAKE_FIXED ) && ( defined( USE_COLOR ) || defined( USE_COLOR_ALPHA ) )
  if ( uDetailLevel > 0.5 && uBakeSky > 0.5 && ! wearRoofed( vDetailPos ) ) {
    float wearPale = smoothstep( 0.25, 0.6, vColor.g ) * ( 0.1 + 0.9 * wearOf( vDetailPos ) );
    if ( wearPale > 0.05 ) {
      float wearFilm = smoothstep( -0.22, 0.30, detailSlow.b + detailFine.r * 0.7 );
      diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.80, 0.765, 0.69 ), wearFilm * wearPale );
      if ( detailPixel < 0.02 ) {
        float wearRun = texture2D( uDetailNoise, detailFloor ? detailUv * 1.9 : vec2( detailUv.x * 4.1, detailUv.y * 0.33 ) ).g - 0.5;
        diffuseColor.rgb *= 1.0 - wearPale * smoothstep( -0.05, 0.42, wearRun + detailFine.a * 0.4 ) * vec3( 0.13, 0.15, 0.19 );
        float wearRust = smoothstep( 0.30, 0.42, detailFine.b + wearRun * 0.45 ) * wearPale;
        diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.22, 0.10, 0.045 ), wearRust * 0.45 );
      }
      roughnessFactor += 0.15 * wearFilm * wearPale;
    }
  }
#endif

#if defined( DETAIL_METAL ) && ( defined( USE_COLOR ) || defined( USE_COLOR_ALPHA ) )
  if ( ! detailFloor && vColor.g > 0.3 && abs( vDetailPos.z + 12.216 ) < 0.012 && abs( vDetailPos.x + 13.0 ) < 0.48 ) {
    vec3 liftLook = normalize( vDetailPos - cameraPosition );
    float liftUp = mod( vDetailPos.y + 0.97, 3.47 ), liftLeaf = vDetailPos.x < -13.0 ? 1.0 : -1.0;
    vec4 liftBrush = texture2D( uDetailNoise, vec2( vDetailPos.x * 9.0, vDetailPos.y * 0.07 ) ) - 0.5, liftFine = texture2D( uDetailNoise, vec2( vDetailPos.x * 31.0, vDetailPos.y * 0.23 ) ) - 0.5;
    // Where the mirrored look meets the wall across the corridor. No two sheets hang quite alike, and none is quite flat.
    float liftHit = liftUp + liftLook.y / max( - liftLook.z, 0.2 ) * 5.37 + 0.035 * liftLeaf + 0.10 * detailSlow.r;
    float liftTone = mix( 0.15, 0.58, smoothstep( -0.10, 0.06, liftHit ) ) + 0.22 * exp( - pow( ( liftHit - 0.95 ) / 0.62, 2.0 ) ) + 0.10 * exp( - pow( ( liftHit - 0.34 ) / 0.10, 2.0 ) ) + 0.10 * exp( - pow( ( liftHit + 1.15 ) / 0.28, 2.0 ) );
    liftTone = mix( liftTone, 0.17, smoothstep( 1.35, 2.5, liftHit ) );
    // The windows at both sides brighten the middle of each leaf, and the seam lies darker.
    float liftSide = vDetailPos.x + 13.0;
    liftTone *= 0.86 + 0.22 * exp( - pow( ( abs( liftSide + 0.03 ) - 0.20 ) / 0.17, 2.0 ) ) + 0.05 * liftLeaf;
    liftTone *= 1.0 + 0.20 * liftBrush.r + 0.16 * liftFine.g * detailNear;
    diffuseColor.rgb = vec3( 1.04, 0.965, 0.89 ) * liftTone;
    roughnessFactor = 0.42;
  }
#endif
#ifdef DETAIL_POURED
  // Trodden smooth, with the grain of the ground stone, and a little of both windows in it.
  if ( detailFloor && wearClean( vDetailPos ) && vDetailPos.z > -12.3 && vDetailPos.x > -14.01 && vDetailPos.x < -11.99 && vDetailPos.y < cameraPosition.y ) {
    float liftGrain = uDetailLevel > 0.5 ? texture2D( uDetailNoise, vDetailPos.xz * 7.0 ).r + texture2D( uDetailNoise, vDetailPos.zx * 17.0 ).g - 1.0 : 0.0;
    diffuseColor.rgb *= 1.35 + 1.2 * liftGrain * detailNear;
    roughnessFactor = 0.36 + 0.10 * detailSlow.g + 0.06 * liftGrain;
  }
#endif

#ifdef DETAIL_BRICK
  if ( uDetailLevel > 0.5 && ! detailFloor ) {
    float wearCourse = texture2D( uDetailNoise, vec2( detailUv.x * 0.02, detailUv.y * 0.83 ) ).r - 0.5;
    float wearCloud = detailSlow.b + detailFine.g * 0.45;
    diffuseColor.rgb *= 1.0 + 0.34 * wearCourse + 0.15 * wearCloud;
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( dot( diffuseColor.rgb, vec3( 0.3333 ) ) ) * vec3( 1.25, 1.12, 1.0 ), 0.08 + 0.12 * smoothstep( -0.1, 0.3, wearCloud ) );
  }
#endif

#ifdef DETAIL_WEATHERED
  // The undersides of roofs and floors have dull paint, and walls shine only a little.
  roughnessFactor = max( roughnessFactor, detailFloor ? ( vDetailPos.y > cameraPosition.y ? ( wearRoofed( vDetailPos ) ? 0.97 : 0.66 ) : 0.0 ) : mix( 0.4, 0.62, uLampNight ) ); // or a spot lamp close to the wall draws every dent of the scan
#endif
#ifdef DETAIL_TROD
  if ( uDetailLevel > 0.5 && detailFloor && vDetailPos.y < cameraPosition.y ) {
    // Polished by feet in broad bands, dull and dusty between them, with the scuffs of shoes and chairs.
    vec4 detailWide = texture2D( uDetailNoise, vDetailPos.xz * 0.031 + 0.4 ) - 0.5;
    float detailTrod = smoothstep( -0.14, 0.16, detailWide.r + detailSlow.b * 0.3 );
    roughnessFactor += mix( 0.13, -0.05, detailTrod );
    vec2 detailDrag = mat2( 0.62, 0.78, -0.78, 0.62 ) * vDetailPos.xz;
    float detailScuff = smoothstep( 0.17, 0.32, texture2D( uDetailNoise, detailDrag * vec2( 0.5, 5.0 ) ).a - 0.5 ) * smoothstep( 0.0, 0.2, detailSlow.r + detailFine.g * 0.5 );
    diffuseColor.rgb *= ( 1.0 - 0.10 * detailScuff * detailNear ) * mix( vec3( 0.93, 0.915, 0.89 ), vec3( 1.0 ), detailTrod );
    roughnessFactor += 0.16 * detailScuff;
  }
#endif

#if defined( GROUND_HARD ) || defined( GROUND_SOFT )
if ( uDetailLevel > 0.5 && detailFloor && vDetailNormal.y > 0.0 ) {
  vec2 groundAt = vDetailPos.xz;
  vec3 use = texture2D( uDetailUse, ( groundAt - uDetailBounds.xy ) / ( uDetailBounds.zw - uDetailBounds.xy ) ).rgb;
  vec4 wide = texture2D( uDetailNoise, mat2( 0.62, 0.78, -0.78, 0.62 ) * groundAt * 0.029 + 0.4 ) - 0.5;
  // It repeats after a hand's width. The slow noises push it about, so that it never lines up in rows.
  vec2 stray = 1.5 * wide.rb + 0.9 * detailSlow.ga;
  groundTiny = texture2D( uDetailNoise, mat2( 0.93, -0.37, 0.37, 0.93 ) * groundAt * 3.7 + 0.17 + stray ) - 0.5;
  #if defined( GROUND_SOFT ) || defined( GROUND_ROAD )
    // Turf and roads show their finest noise from farther away, where one alone would still line up.
    groundTiny = groundTiny * 0.70 + ( texture2D( uDetailNoise, mat2( 0.28, 0.96, -0.96, 0.28 ) * groundAt * 1.37 + 0.53 - stray.yx ) - 0.5 ).gbar * 0.75;
  #endif
  // From afar the small noises would show their repeat as a weave. Across the view they stay visible far longer than along it.
  float groundAcross = min( length( dFdx( vDetailPos ) ), length( dFdy( vDetailPos ) ) );
  groundTiny *= 1.0 - smoothstep( 0.008, 0.035, min( detailPixel, groundAcross * 1.7 ) );
  vec4 fine = detailFine * ( 1.0 - smoothstep( 0.03, 0.12, detailPixel ) );
  // Two noises whose repeats never meet: one alone draws rows across a lawn.
  vec4 other = ( texture2D( uDetailNoise, mat2( 0.36, 0.93, -0.93, 0.36 ) * groundAt * 0.433 + 0.71 ) - 0.5 ) * ( 1.0 - smoothstep( 0.06, 0.2, detailPixel ) );
  fine = fine * 0.62 + other.brga * 0.72;
  #ifdef GROUND_ROAD
    vec2 tarPlan = mat2( 0.42, 0.91, -0.91, 0.42 ) * groundAt / 5.4, tarPlanX = dFdx( tarPlan ), tarPlanY = dFdy( tarPlan );
  #endif
  #ifdef GROUND_HARD
    
#ifdef GROUND_ROAD
{
  // Pale slabs keep more of their own look.
  float worn = 1.0 - 0.55 * smoothstep( 0.10, 0.30, dot( diffuseColor.rgb, vec3( 0.333 ) ) );
  #ifdef USE_MAP
    // The even grain of the scan would run from kerb to kerb like a carpet, so most of it makes way for the marks below.
    diffuseColor.rgb *= pow( clamp( dot( textureLod( map, vMapUv, 12.0 ).rgb, vec3( 0.333 ) ) / max( dot( detailTexel.rgb, vec3( 0.333 ) ), 0.02 ), 0.4, 2.5 ), 0.50 * worn );
  #endif
  // Sun and rain have bleached it unevenly, in clouds from a step to a lane wide.
  float pale = wide.g * 0.95 + wide.a * 0.50 + detailSlow.r * 0.26 + fine.g * 0.12;
  diffuseColor.rgb *= ( 1.08 + 1.25 * worn * clamp( pale, -0.27, 0.36 ) ) * ( 1.0 + ( 0.50 * groundTiny.a + 0.10 * fine.b ) * worn );
  diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 1.06, 1.0, 0.93 ), smoothstep( -0.05, 0.3, wide.r + detailSlow.g * 0.5 ) );
  // Here and there a square has been cut out and filled. New tar is darker, old filling paler, and a line of sealant runs round it.
  vec2 cutAt = groundAt / vec2( 7.3, 5.1 ), cutCell = floor( cutAt );
  vec4 cut = fract( sin( vec4( dot( cutCell, vec2( 127.1, 311.7 ) ), dot( cutCell, vec2( 269.5, 183.3 ) ), dot( cutCell, vec2( 419.2, 371.9 ) ), dot( cutCell, vec2( 88.3, 241.1 ) ) ) ) * 43758.5453 );
  if ( cut.x < 0.34 * worn ) {
    vec2 half_ = mix( vec2( 0.45, 0.35 ), vec2( 1.9, 1.05 ), cut.yz * cut.yz );
    vec2 off = abs( ( cutAt - cutCell - 0.3 - 0.4 * cut.zw ) * vec2( 7.3, 5.1 ) ) - half_;
    float rim = max( off.x, off.y ) + fine.r * 0.05 + groundTiny.b * 0.035;
    float soft = max( detailPixel, 0.012 );
    float inside = 1.0 - smoothstep( -soft, soft, rim );
    float seal = ( 1.0 - smoothstep( 0.012, 0.018 + soft, abs( rim ) ) ) * min( 1.0, 0.03 / soft );
    diffuseColor.rgb *= mix( 1.0, cut.w < 0.55 ? 0.76 : 1.20, inside );
    diffuseColor.rgb *= 1.0 - 0.34 * seal * smoothstep( -0.22, 0.05, fine.b + detailSlow.g * 0.5 );
  }
  groundLies = mix( 0.34, 0.62, worn );
  groundShows = mix( 0.75, 0.40, worn );
  // Hairline cracks: a net of them where the ground below has given way. Sand fills the wide ones, the others stay dark.
  if ( detailPixel < 0.07 ) {
    vec2 line = textureGrad( uDetailCracks, tarPlan, tarPlanX, tarPlanY ).rg;
    float open = smoothstep( 0.02, 0.16, wide.a * 0.7 + detailSlow.b * 0.55 + 0.05 * use.r ), apart = max( abs( line.g - 0.50196 ) * 2.0, line.r - 0.2 ) * 0.036;
    float width = 0.0027 * open * ( 1.0 + fine.a * 1.6 ), crack = ( 1.0 - smoothstep( width, width + max( detailPixel, 0.0012 ), apart ) ) * sqrt( min( 1.0, width * 2.4 / detailPixel ) ) * step( 0.001, open );
    diffuseColor.rgb = mix( diffuseColor.rgb, mix( diffuseColor.rgb * 0.30, vec3( 0.235, 0.205, 0.158 ), smoothstep( 0.02, 0.22, fine.b + wide.b ) * 0.75 ), 0.85 * crack );
  }
  // Stones in the tar. Their tops are worn bare, palest where wheels run, and crumbs have come out between them.
  float stones = uDetailLevel < 1.5 ? 0.0 : 1.0 - smoothstep( 0.005, 0.014, detailPixel );
  if ( stones > 0.0 ) {
    // Each grain of the finest noise moves them about, or they would stand in rows.
    vec2 q = mat2( 0.83, 0.56, -0.56, 0.83 ) * groundAt * 71.0 + 3.2 * groundTiny.rg + 2.4 * fine.rb, cell = floor( q );
    vec4 a = fract( sin( vec4( dot( cell, vec2( 127.1, 311.7 ) ), dot( cell, vec2( 269.5, 183.3 ) ), dot( cell, vec2( 419.2, 371.9 ) ), dot( cell, vec2( 88.3, 241.1 ) ) ) ) * 43758.5453 );
    float stone = step( 0.52, a.w ) * ( 1.0 - smoothstep( 0.55, 1.0, length( q - cell - 0.28 - 0.44 * a.xy ) / ( 0.12 + 0.24 * a.z ) ) );
    diffuseColor.rgb *= 1.0 + stones * worn * ( stone * ( 1.1 * a.x * a.y - 0.05 + 0.15 * use.r ) - 0.05 );
  }
  // It shines in places: bound tight here, open there.
  roughnessFactor = clamp( roughnessFactor + 0.05 + 0.30 * wide.b + 0.28 * fine.r - 0.10 * use.r, 0.35, 1.0 );
}
#endif

    float even = dot( diffuseColor.rgb, vec3( 0.333 ) );
    // Years of feet, tyres and rain: grey-brown stains whose outlines break up on the grain, and rubbed pale places between them.
    // Most of it lies where wheels pass and where water runs off, so the marks follow the lanes and the kerbs. Elsewhere they are faint.
    float grime = smoothstep( 0.02, 0.36, detailSlow.r * 0.45 + wide.g * 0.40 + fine.g * 0.85 + groundTiny.r * 0.55 ) * clamp( 0.34 + 1.1 * use.r + 0.7 * smoothstep( 0.55, 1.0, use.g ), 0.0, 1.0 );
    float rubbed = smoothstep( 0.04, 0.38, detailSlow.a * 0.45 + wide.r * 0.35 + fine.b * 0.85 + groundTiny.g * 0.6 );
    diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.70, 0.685, 0.65 ), grime ) * ( 1.0 + 0.15 * rubbed * ( 1.0 - grime ) );
    // Rubber lies in the lanes, in smears along the way that wheels take.
    float rubber = clamp( use.r * ( 1.05 + wide.b * 0.6 + detailSlow.g * 0.5 + fine.r * 0.9 + groundTiny.b * 0.8 ), 0.0, 1.0 );
    diffuseColor.rgb *= 1.0 - rubber * vec3( 0.46, 0.455, 0.44 );
    roughnessFactor -= 0.10 * rubber;
    // Engines drip where cars stand and wait.
    float oil = uDetailLevel < 1.5 ? 0.0 : groundSpot( groundAt, 0.83, 0.03 + 0.42 * use.r, 0.02, 0.15, fine.a * 2.4 + groundTiny.a * 1.4 );
    oil = max( oil, 0.7 * smoothstep( 0.55, 0.85, use.r + detailSlow.b * 0.5 + fine.g * 0.3 ) );
    diffuseColor.rgb *= 1.0 - 0.46 * oil;
    roughnessFactor -= 0.22 * oil;
    // Sand and dust that rain has washed to the kerbs, damp dirt and moss right in the corner.
    float toEdge = use.g + detailSlow.b * 0.55 + wide.a * 0.45 + fine.a * 0.4 + groundTiny.a * 0.15;
    float dust = smoothstep( 0.42, 1.15, toEdge );
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.305, 0.258, 0.190 ) * ( 1.0 + groundTiny.g * 0.7 ) * mix( 1.0, even * 3.4, groundShows ), groundLies * dust );
    float corner = smoothstep( 0.86, 1.02, use.g + detailSlow.r * 0.16 + fine.r * 0.22 + groundTiny.r * 0.12 );
    diffuseColor.rgb = mix( diffuseColor.rgb, mix( vec3( 0.085, 0.074, 0.052 ), vec3( 0.062, 0.075, 0.028 ), smoothstep( 0.0, 0.2, detailSlow.g ) ), 0.50 * corner );
    roughnessFactor += 0.2 * max( dust, corner );
    // Where one kind of ground ends at another, sand lies over the line and hides how straight it is. Both sides take the same tone there.
    float seam = smoothstep( 0.72, 0.95, use.g + 0.34 * fine.g + 0.22 * detailSlow.a + 0.22 * groundTiny.b );
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.235, 0.212, 0.172 ) * ( 1.0 + 0.8 * groundTiny.r + 0.5 * fine.a ), 0.52 * seam );
    // Under trees leaves rot and stain the ground. Crumbs of them lie about.
    float rot = use.b * smoothstep( -0.30, 0.35, detailSlow.b + wide.r * 0.5 + fine.b * 0.5 + 0.25 * use.g );
    diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.76, 0.72, 0.65 ), rot );
    float crumbs = smoothstep( 0.20, 0.30, groundTiny.b + fine.r * 0.55 + 0.16 * dust + 0.20 * rot - 0.06 );
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.115, 0.075, 0.038 ) * ( 1.0 + 2.0 * groundTiny.r ), 0.7 * crumbs * max( rot, dust * 0.2 ) );
    if ( uDetailLevel > 1.5 && detailPixel < 0.012 ) {
      // Old chewing gum and small stains, only where people walk about.
      float gum = groundSpot( groundAt + 3.3, 0.61, 0.24, 0.007, 0.024, fine.r );
      diffuseColor.rgb *= 1.0 - 0.45 * gum * ( 1.0 - smoothstep( 0.006, 0.012, detailPixel ) );
    }
    groundRelief = 0.055 * ( 1.0 - rubber * 0.5 );
  #else
    float ragged = detailSlow.a * 0.9 + fine.b * 0.9 + groundTiny.g * 0.6;
    float tufts = groundTiny.r * 1.5 + groundTiny.b * 0.9 + fine.g * 0.60;
    float bare = 0.5 + ragged * 1.7 + 0.25 * use.b;
    const vec3 turf = vec3( 0.150, 0.192, 0.044 );
    vec3 earth = vec3( 0.185, 0.137, 0.083 ) * ( 1.0 + 0.7 * groundTiny.a + 0.5 * detailSlow.g );
    #ifdef GROUND_EARTH
      // Turf creeps in from the rim.
      bare = clamp( bare + ( 1.0 - use.g ) * 3.4, 0.0, 1.0 );
      diffuseColor.rgb = mix( turf * ( 1.0 + 0.9 * tufts ), diffuseColor.rgb * ( 1.0 + 0.45 * groundTiny.a + 0.35 * fine.r ), smoothstep( 0.15, 0.85, bare ) );
    #else
      bare = clamp( bare - ( 1.0 - use.g ) * 3.4, 0.0, 1.0 );
      // Thin places, where many feet pass or little light comes.
      float thin = smoothstep( 0.10, 0.36, wide.b * 0.30 + detailSlow.a * 0.25 + fine.b * 0.95 + groundTiny.g * 0.8 + 0.10 * use.b );
      // Mown turf is a mix: old straw, fresh shoots, and the darker rosettes of weeds.
      float straw = smoothstep( -0.04, 0.34, wide.r * 0.28 + detailSlow.g * 0.25 + fine.r * 0.95 + groundTiny.a * 0.8 );
      float weeds = smoothstep( 0.10, 0.26, detailSlow.r * 0.25 + fine.a * 0.95 + groundTiny.b * 0.5 );
      vec3 grown = diffuseColor.rgb * ( 1.0 + 1.0 * tufts );
      float body = dot( diffuseColor.rgb, vec3( 0.4, 0.5, 0.1 ) );
      grown = mix( grown, body * vec3( 1.42, 1.22, 0.55 ) * ( 1.0 + 0.8 * tufts ), 0.42 * straw );
      grown = mix( grown, body * vec3( 0.52, 0.86, 0.22 ) * ( 1.0 + 1.1 * groundTiny.g ), 0.42 * weeds );
      // Grass is a duller and yellower green than it seems, and in the shade it keeps its tone.
      grown = mix( vec3( dot( grown, vec3( 0.30, 0.60, 0.10 ) ) ), grown, 0.82 ) * vec3( 1.24, 1.17, 1.10 );
      diffuseColor.rgb = mix( grown, earth, max( smoothstep( 0.2, 0.85, bare ) * 0.85, thin * 0.40 ) );
    #endif
    float fallen = use.b * smoothstep( 0.17, 0.27, groundTiny.b + fine.r * 0.6 + 0.10 * use.b );
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.185, 0.112, 0.050 ) * ( 1.0 + 2.4 * groundTiny.r ), 0.75 * fallen );
    groundRelief = 0.20;
  #endif
  diffuseColor.rgb = max( diffuseColor.rgb, vec3( 0.012 ) );
} else if ( detailFloor && vDetailNormal.y > 0.0 ) {
  // Phones get the same stains, lanes and edges in broad strokes, for two looks at a picture.
  vec3 use = texture2D( uDetailUse, ( vDetailPos.xz - uDetailBounds.xy ) / ( uDetailBounds.zw - uDetailBounds.xy ) ).rgb;
  vec4 blot = texture2D( uDetailNoise, mat2( 0.62, 0.78, -0.78, 0.62 ) * vDetailPos.xz * 0.37 ) - 0.5;
  #ifdef GROUND_HARD
    diffuseColor.rgb *= ( 1.0 - vec3( 0.24, 0.25, 0.28 ) * smoothstep( 0.0, 0.3, blot.r ) * clamp( 0.45 + use.r + 0.5 * use.g, 0.0, 1.0 ) + 0.07 * smoothstep( 0.05, 0.3, blot.g ) ) * ( 1.0 - 0.36 * clamp( use.r * ( 1.0 + 2.0 * blot.b ), 0.0, 1.0 ) );
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.25, 0.21, 0.15 ), 0.30 * smoothstep( 0.45, 1.1, use.g + blot.a * 0.9 ) );
    diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.66, 0.60, 0.50 ), use.b * smoothstep( -0.3, 0.3, blot.b ) );
  #else
    float bare = 0.5 + blot.a * 2.2;
    #ifdef GROUND_EARTH
      diffuseColor.rgb = mix( vec3( 0.150, 0.192, 0.044 ), diffuseColor.rgb, clamp( bare + ( 1.0 - use.g ) * 3.4, 0.0, 1.0 ) );
    #else
      diffuseColor.rgb = mix( diffuseColor.rgb * ( 1.0 + 0.6 * blot.g ), dot( diffuseColor.rgb, vec3( 0.4, 0.5, 0.1 ) ) * vec3( 1.62, 1.36, 0.62 ), 0.38 * smoothstep( 0.0, 0.35, blot.r ) );
      diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.185, 0.146, 0.098 ), 0.8 * clamp( bare - ( 1.0 - use.g ) * 3.4, 0.0, 1.0 ) );
    #endif
    diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.185, 0.112, 0.050 ), 0.35 * use.b );
  #endif
}
#elif defined( GROUND_PAINT )
if ( uDetailLevel > 0.5 ) {
  groundTiny = texture2D( uDetailNoise, mat2( 0.93, -0.37, 0.37, 0.93 ) * detailUv * 3.7 + 0.17 ) - 0.5;
  // Paint on kerbs and roads has gone thin, chipped down to the concrete, and is grey with rubber.
  float gone = smoothstep( 0.10, 0.24, detailSlow.r * 0.45 + detailFine.r * 0.75 + groundTiny.g * 0.75 );
  diffuseColor.rgb *= 1.0 + 0.5 * groundTiny.r + 0.35 * detailFine.b;
  diffuseColor.rgb = mix( diffuseColor.rgb, vec3( 0.235, 0.218, 0.188 ) * ( 1.0 + groundTiny.a ), 0.80 * gone );
  float soot = smoothstep( 0.0, 0.40, detailSlow.g + detailFine.g * 0.8 + groundTiny.b * 0.5 );
  diffuseColor.rgb *= mix( vec3( 1.0 ), vec3( 0.68, 0.655, 0.61 ), soot );
  roughnessFactor += 0.15 * gone;
  groundRelief = 0.05;
}
#endif

#ifdef BAKE_FIXED
  if ( uDetailWet > 0.0 && detailFloor && uBakeSky > 0.5 ) {
    // Rain falls where the traced light knows an open sky. Under a roof the ground stays dry.
    float detailSky = dot( bakedLight().rgb, vec3( 1.0 ) ) / dot( uBakeOpen, vec3( 1.0 ) );
    float detailWet = uDetailWet * smoothstep( 0.22, 0.42, detailSky + detailSlow.a * 0.12 );
    vec4 detailLow = texture2D( uDetailNoise, vDetailPos.xz * 0.043 + 0.13 ) - 0.5;
    detailPuddle = detailWet * uDetailPuddles * smoothstep( 0.13, 0.19, detailLow.r + detailSlow.b * 0.35 + detailFine.g * 0.06 );
    // Water fills the pores: the surface turns darker and smoother.
    diffuseColor.rgb *= 1.0 - detailWet * mix( 0.16, 0.38, uDetailPuddles ) - detailPuddle * 0.12;
    roughnessFactor = mix( roughnessFactor, mix( 0.62, 0.36 + detailFine.b * 0.25, uDetailPuddles ), detailWet );
    roughnessFactor = mix( roughnessFactor, 0.03, detailPuddle );
  }
#endif
roughnessFactor = clamp( roughnessFactor, 0.03, 1.0 );`,eS=`#include <normal_fragment_maps>
{
  vec2 detailSlope = ( detailSlow.ba + detailFine.ra * 0.35 ) * uDetailWaves * 2.0;
  vec3 detailLean = detailFloor ? vec3( detailSlope.x, 0.0, detailSlope.y ) : ( detailSide.x > detailSide.z ? vec3( 0.0, detailSlope.y, detailSlope.x ) : vec3( detailSlope, 0.0 ) );
  
#if defined( GROUND_HARD ) || defined( GROUND_SOFT ) || defined( GROUND_PAINT )
  if ( detailFloor ) detailLean += vec3( detailFine.g + groundTiny.r * 1.6, 0.0, detailFine.b + groundTiny.g * 1.6 ) * groundRelief * ( 1.0 - smoothstep( 0.02, 0.12, detailPixel ) );
#endif

  #ifdef DETAIL_WINDOW
    // No two panes hang alike in their frames.
    if ( detailPane > 0.0 ) detailLean += vec3( detailHash( detailPane + 1.7 ) - 0.5, detailHash( detailPane + 5.3 ) - 0.5, detailHash( detailPane + 8.9 ) - 0.5 ) * 0.045;
    // Each one is a little hollow or full, which bends what it mirrors.
    vec2 detailBow = clamp( vec2( vPane.x - vPane.y, vPane.z - vPane.w ), -1.2, 1.2 ) * ( detailHash( detailPane + 13.7 ) - 0.35 ) * 0.03;
    detailLean += vec3( - vDetailNormal.z * detailBow.x, detailBow.y, vDetailNormal.x * detailBow.x );

    if ( wearTile > 0.0 ) detailLean += vec3( - vDetailNormal.z, 0.0, vDetailNormal.x ) * ( fract( wearTile * 17.3 ) - 0.5 ) * 0.035 + vec3( 0.0, ( fract( wearTile * 41.9 ) - 0.5 ) * 0.035, 0.0 );

    #ifdef DETAIL_PANE
      // The figure rolled into obscured glass.
      vec2 detailFigure = ( texture2D( uDetailNoise, detailUv * 14.0 ).rg - 0.5 ) * 0.035 * detailNear;
      detailLean += detailSide.x > detailSide.z ? vec3( 0.0, detailFigure.y, detailFigure.x ) : vec3( detailFigure, 0.0 );
    #endif
  #endif
  normal = normalize( normal + ( viewMatrix * vec4( detailLean, 0.0 ) ).xyz );
  #if defined( DETAIL_GRAIN ) && defined( USE_NORMALMAP_TANGENTSPACE )
    normal = normalize( normal + tbn * vec3( detailGrain, 0.0 ) );
  #endif
  normal = normalize( mix( normal, nonPerturbedNormal, detailPuddle ) );
  #ifdef DETAIL_PAINTED
    // Packed relief comes in small squares, which a lamp close to the face shows as blisters. Paint fills most of it, above all under a roof.
    normal = normalize( mix( normal, nonPerturbedNormal, detailFloor && vDetailPos.y > cameraPosition.y ? 0.85 : 0.45 ) );
  #endif
  if ( uDetailRain.x > 0.02 && detailPuddle > 0.02 && length( vViewPosition ) < 16.0 ) {
    vec2 rings = detailRings( vDetailPos.xz ) * detailPuddle * uDetailRain.x * 0.34;
    normal = normalize( normal + ( viewMatrix * vec4( rings.x, 0.0, rings.y, 0.0 ) ).xyz );
  }
}`,tS=`#include <dithering_fragment>
#ifdef OPAQUE
  if ( normalize( vDetailNormal ).y > 0.97 ) gl_FragColor.a = smoothstep( 0.06, 0.46, roughnessFactor );
#endif`,nS=`
#if ( defined( DETAIL_WINDOW ) || defined( DETAIL_MIRROR ) ) && defined( BAKE_FIXED ) && defined( RE_IndirectSpecular ) && defined( USE_ENVMAP )
  #ifdef DETAIL_CLEAR
    float detailOpenAir = max( uBakeSky, uDetailOut );
  #else
    float detailOpenAir = uBakeSky;
  #endif
  if ( detailPane > 0.0 && detailOpenAir > 0.5 ) {
    vec3 detailMirror = inverseTransformDirection( reflect( - geometryViewDir, geometryNormal ), viewMatrix );
    float detailRise = detailMirror.y / max( length( detailMirror.xz ), 0.05 );
    vec3 detailAcross = vDetailPos + detailMirror * 25.0;
    vec4 detailTrees = textureLod( uDetailNoise, vec2( detailAcross.x + detailAcross.z, detailAcross.x - detailAcross.z ) * 0.011, 0.0 ) - 0.5;
    float detailSkyline = smoothstep( 0.0, 0.05, detailRise - 0.13 - detailTrees.r * 0.4 - detailTrees.g * 0.12 );
    #ifdef DETAIL_PANE
      detailSkyline = smoothstep( -0.25, 0.3, detailRise - 0.13 - detailTrees.r * 0.4 );
    #endif
    radiance = max( radiance, iblRadiance * 0.8 ) * mix( vec3( 0.36, 0.39, 0.32 ) * ( 1.0 + detailTrees.b * 1.4 ), vec3( 1.0 ), max( detailSkyline, 1.0 - smoothstep( -0.12, -0.02, detailRise ) ) );
  }
#endif
#include <lights_fragment_end>
#ifdef GROUND_SOFT
  // Blades stand up. In the shade they take in the light of the walls and the low sky from all sides, more than a flat floor does.
  reflectedLight.indirectDiffuse *= 1.45;
#endif
#if defined( DETAIL_WINDOW ) && defined( BAKE_FIXED )
  reflectedLight.indirectDiffuse += detailRoom * ( bakeLight.rgb * bakeTint + lampsHere( geometryNormal ) * 0.3 ) + detailLit * mix( 0.14, 0.36, uLampNight );
#endif`,rS=`#ifdef DETAIL_CLEAR
  outgoingLight += ( reflectedLight.directSpecular + reflectedLight.indirectSpecular ) * ( 1.0 / max( diffuseColor.a, 0.05 ) - 1.0 );
#endif
#include <opaque_fragment>`,iS=/^(hunters_floor|court_floor|ri_court|floorwood|stagewood|maple|marble|tiles|travertine)$/;function aS({name:e,userData:t}){let n=t.group===`ground`,r=/^soil/.test(e)&&!/texasphalt/.test(e);return[[`GROUND_HARD`,n&&/texasphalt|^(asphalt|concrete|castcrete|slab|roadconc|pavers|brickpave|crazy)/.test(e)],[`GROUND_ROAD`,n&&/^(tex)?(asphalt|concrete)/.test(e)&&/asphalt|floor_02/.test(e)],[`GROUND_SOFT`,/^(lawn|wildgrass)/.test(e)||n&&r],[`GROUND_EARTH`,n&&r],[`GROUND_PAINT`,n&&/^paint/.test(e)]]}var oS={low:0,medium:1,high:2};function sS(e){return e.wrapS=e.wrapT=pt,e.minFilter=O,e.magFilter=ct,e.generateMipmaps=!0,e.anisotropy=4,e.needsUpdate=!0,e}var cS=class{noise;cracks;level={value:oS.high};wet={value:0};out={value:1};rain={value:new wt};simple=typeof window<`u`&&window.matchMedia?.(`(pointer: coarse)`).matches===!0;off=typeof window<`u`&&new URLSearchParams(window.location.search).get(`detail`)===`0`;constructor(){this.noise=sS(new ft(m9(),p9,p9,ot)),this.cracks=sS(new ft(_9(),512,512,lt))}setQuality(e){this.level.value=oS[e]}setOutside(e){this.out.value=+!!e}setWet(e,t=0,n=0){this.rain.value.set(t,n%1e3),this.wet.value=e}apply(e){let t=(e=>f9.find(([t])=>t.test(e))?.[1]??null)(e.name);if(this.off||!t||e.userData.detail===!0)return;e.userData.detail=!0;let n=t.untile&&!this.simple,r=e.name.startsWith(`GLASS_`)&&e.transparent,i=[[`UNTILE`,n],[`GRAIN`,t.grain>0&&!this.simple],[`POURED`,t.cracks>0],[`PAINTED`,/^(stucco|smooth)/.test(e.name)],[`WINDOW`,/^(GLASS_glass|pane)/.test(e.name)||r],[`PANE`,/^pane/.test(e.name)],[`CLEAR`,r],[`MIRROR`,e.name===`GLASS_mirror`],[`WEATHERED`,/^(stucco|smooth|castcrete|concrete|slab)/.test(e.name)],[`EAVE`,e.name.startsWith(`castcrete`)],[`METAL`,/^(metal|steel)/.test(e.name)],[`BRICK`,e.name.startsWith(`tilebrick`)],[`TROD`,/^(tile|granite|terrazzo|smooth)/.test(e.name)],...aS(e)].filter(([,e])=>e).map(([e])=>`#define ${String(e).startsWith(`GROUND`)?``:`DETAIL_`}${e}
`).join(``),a=e.onBeforeCompile,o=e.customProgramCacheKey(),s={uDetailNoise:{value:this.noise},uDetailTone:{value:[...t.tone,t.gloss]},uDetailWaves:{value:t.waves},uDetailLevel:this.level,uDetailWet:this.wet,uDetailOut:this.out,uDetailRain:this.rain,uDetailPuddles:{value:+!!t.puddles},uDetailGrain:{value:t.grain},uDetailCalm:{value:t.calm},uDetailCrackWidth:{value:t.cracks},uDetailCracks:{value:this.cracks},...h7};e.onBeforeCompile=(t,n)=>{a.call(e,t,n),Object.assign(t.uniforms,s),t.vertexShader=i+v9+t.vertexShader.replace(`#include <project_vertex>`,y9),t.fragmentShader=(i+b9+t.fragmentShader).replace(`#include <map_fragment>`,x9+S9+C9).replace(`#include <color_fragment>`,w9).replace(`#include <lights_physical_fragment>`,T9).replace(`#include <lights_fragment_end>`,nS).replace(`#include <opaque_fragment>`,rS).replace(`#include <roughnessmap_fragment>`,E9).replace(`#include <normal_fragment_maps>`,eS).replace(`#include <dithering_fragment>`,tS)},e.customProgramCacheKey=()=>`${o}|detail-${i}`,e.needsUpdate=!0}dispose(){this.noise.dispose(),this.cracks.dispose()}},lS=2.4,uS=3,dS=new F(`#ffcf94`),fS=class{lamps=new Map;glass=new Map;seen=new Set;shared=new Map;foliageDepth=new Map;detail=new cS;share(e){e.traverse(e=>{if(I(e))for(let t of L(e))t.name=t.name.replace(/^S_/,``),ln(t)&&(t.vertexColors=!0),this.shared.set(t.name,t)})}lend(e){e.traverse(e=>{if(I(e))for(let t of L(e))this.shared.has(t.name)||this.shared.set(t.name,t)})}dress(e){e.traverse(e=>{I(e)&&!Array.isArray(e.material)&&(e.material=this.shared.get(e.material.name)??e.material)})}borrow(e,t){let n=e=>[e.name,e.vertexColors,e.flatShading].join(`|`),r=new Map;t.traverse(e=>{if(I(e))for(let t of L(e))r.set(n(t),t)}),e.traverse(e=>{I(e)&&!Array.isArray(e.material)&&(e.material=r.get(n(e.material))??e.material)})}prepare(e,t,n=!1){e.traverse(e=>{if(!I(e))return;let r=L(e);for(let e of r)this.prepareMaterial(e,t,n);e.castShadow=!r.every(e=>e.transparent),e.receiveShadow=!0,this.useFoliageShadow(e,r)})}useFoliageShadow(e,t=L(e)){let n=t.find(xa);if(!n)return;let r=n.map,i=this.foliageDepth.get(r)??function(){let e=new p;return e.onBeforeCompile=ca,e.customProgramCacheKey=()=>`foliage`,e}();this.foliageDepth.set(r,i),e.customDepthMaterial=i}setQuality(e){this.detail.setQuality(e),Q.uBakeFine.value=e===`low`?0:1}marks(e){return this.detail.off?null:function(e,t){if(e.length===0)return null;let n=new C(1,1),r=new h().setIndex(n.index).setAttribute(`position`,n.getAttribute(`position`));r.instanceCount=e.length;let i=(t,n)=>new f(Float32Array.from(e.flatMap(n)),t);r.setAttribute(`aRect`,i(4,e=>[e.u0,e.u1,e.v0,e.v1])),r.setAttribute(`aPlane`,i(4,e=>[e.nx,e.nz,e.out,e.form])),r.setAttribute(`aLeaves`,i(3,e=>e.leaves));let a=new gt({name:`wall-marks`,uniforms:{uNoise:{value:t}},vertexShader:l9,fragmentShader:u9,transparent:!0,depthWrite:!1,side:1,toneMapped:!1,blending:5,blendSrc:200,blendDst:202,blendSrcAlpha:200,blendDstAlpha:201,polygonOffset:!0,polygonOffsetFactor:-1,polygonOffsetUnits:-4}),o=new m(r,a);return o.name=`wall-marks`,o.frustumCulled=!1,o.renderOrder=-1,o}(e,this.detail.noise)}setOutside(e){this.detail.setOutside(e)}setWet(e,t=0,n=0){this.detail.setWet(e,t,n)}setNight(e){for(let[t,n]of this.lamps)t.emissiveIntensity=n*e;for(let[t,n]of this.glass)t.emissiveIntensity=n+e*.0035}dispose(){this.foliageDepth.forEach(e=>e.dispose()),this.detail.dispose()}prepareMaterial(e,t,n){if(!this.seen.has(e)&&(this.seen.add(e),xa(e)&&function(e){if(e.userData.foliage===!0)return;e.userData.foliage=!0,e.alphaToCoverage=!0,e.blending=5,e.blendSrc=201,e.blendDst=200,e.blendSrcAlpha=200,e.blendDstAlpha=201;let t=e.name.startsWith(`LEAF_palm`),n=e.name.startsWith(`LEAF_spray`),r=t?`#define LEAF_PALM
`:n?`#define LEAF_SPRAY
`:``;e.onBeforeCompile=e=>{ca(e),e.vertexShader=`${ya}${la}${e.vertexShader.replace(`#include <project_vertex>`,`${fa}
${ua}#include <project_vertex>`)}`,e.fragmentShader=(r+ya+ba+da+e.fragmentShader).replace(`#include <color_fragment>`,va).replace(`#include <map_fragment>`,pa).replace(`#include <alphatest_fragment>`,ma).replace(`#include <normal_fragment_begin>`,ga).replace(`#include <lights_fragment_end>`,_a)},e.customProgramCacheKey=()=>t?`foliage-palm`:n?`foliage-spray`:`foliage`,e.needsUpdate=!0}(e),function(e){if(e.userData.bark===!0||!/^(BARK_|PALM_trunk)/.test(e.name))return;e.userData.bark=!0;let t=e.onBeforeCompile,n=e.customProgramCacheKey();e.onBeforeCompile=(n,r)=>{t.call(e,n,r),n.vertexShader=`varying vec4 vBark;
${n.vertexShader.replace(`#include <project_vertex>`,Sa)}`,n.fragmentShader=`varying vec4 vBark;
${n.fragmentShader.replace(`#include <color_fragment>`,Ca)}`},e.customProgramCacheKey=()=>`${n}|bark`,e.needsUpdate=!0}(e),(e=>/^(BARK_|PALM_trunk|PLANT_stalk)/.test(e.name))(e)&&function(e){if(e.userData.windy===!0)return;e.userData.windy=!0;let t=e.onBeforeCompile,n=e.customProgramCacheKey();e.onBeforeCompile=(n,r)=>{t.call(e,n,r),ca(n)},e.customProgramCacheKey=()=>`${n}|stem`,e.needsUpdate=!0}(e),ln(e))){this.detail.apply(e),function(e){let t=e.userData.hanging;if(!t||e.userData.hangs===!0)return;e.userData.hangs=!0;let n=e.onBeforeCompile,r=e.customProgramCacheKey();e.onBeforeCompile=(r,i)=>{n.call(e,r,i),Object.assign(r.uniforms,na),r.vertexShader=`${aa}${t===`cable`?`attribute vec3 aSwing;
`:``}${r.vertexShader.replace(`#include <begin_vertex>`,ox[t])}`},e.customProgramCacheKey=()=>`${r}|${t}`,e.needsUpdate=!0}(e),function(e){if(!iS.test(e.name)||e.userData.polished===!0)return;e.userData.polished=!0;let t=e.onBeforeCompile,n=e.customProgramCacheKey();e.onBeforeCompile=(n,r)=>{t.call(e,n,r),n.fragmentShader=n.fragmentShader.replace(`#include <dithering_fragment>`,`#include <dithering_fragment>
#ifdef OPAQUE
if ( inverseTransformDirection( normal, viewMatrix ).y > 0.97 ) gl_FragColor.a = smoothstep( 0.06, 0.46, roughnessFactor );
#endif`)},e.customProgramCacheKey=()=>`${n}|polished`}(e),e.name===`GOODS_parts`&&function(e){let t=e.onBeforeCompile,n=e.customProgramCacheKey();e.onBeforeCompile=(n,r)=>{t.call(e,n,r),Object.assign(n.uniforms,vx),n.fragmentShader=`uniform vec4 uGrill;
uniform float uEmbers;
uniform float uGrillTime;
${n.fragmentShader.replace(`#include <emissivemap_fragment>`,yx)}`},e.customProgramCacheKey=()=>`${n}|embers`}(e),e.name===`fabric`&&(e.side=2),e.name.startsWith(`paint`)&&(e.polygonOffset=!0,e.polygonOffsetFactor=-1,e.polygonOffsetUnits=-4),/^psb_lobby/.test(e.name)&&(e.emissive.copy(dS).lerp(new F(1,1,1),.5),e.emissiveMap=e.map,this.lamps.set(e,uS));for(let n of[e.map,e.normalMap,e.roughnessMap])n&&(n.anisotropy=t);if(e.name.startsWith(`LAMP_`)){e.emissive.getHex()===0&&e.emissive.copy(dS);let t=Math.max(1,e.emissiveIntensity)*lS;n||/^LAMP_((utc|library|management|recreation|entrance)_|tube_light)/.test(e.name)?e.emissiveIntensity=t:this.lamps.set(e,t)}else e.name.startsWith(`GLASS_`)&&(e.isMeshPhysicalMaterial&&e.transmission>0&&(e.transmission=0,e.transparent=!0,e.opacity=Math.min(e.opacity,.35)),e.transparent?(e.depthWrite=!1,e.side=0):n||(e.emissive.getHex()===0&&(e.emissive.copy(dS),e.emissiveIntensity=0),this.glass.set(e,e.emissiveIntensity)))}}},pS=new u,mS=new g,hS=new Float64Array(24),gS=2**20,_S=new Float64Array(1024),vS=class{batch;order;reach;inside;balls;starts;counts;fresh=!1;constructor(e,t,n,r){this.batch=e,this.order=n,this.reach=r,this.inside=e,this.balls=Float64Array.from(t.flatMap(({center:{x:e,y:t,z:n},radius:r})=>[e,t,n,r]));let i=e.geometry.index?.array.BYTES_PER_ELEMENT??1,a=this.inside._instanceInfo.map(({geometryIndex:e})=>this.inside._geometryInfo[e]);this.starts=Int32Array.from(a,({start:e})=>e*i),this.counts=Int32Array.from(a,({count:e})=>e),this.inside._updateDrawParameters=e=>{this.fresh?this.fresh=!1:this.list(e)}}look(e){this.fresh=!1,this.list(e),this.batch.visible=this.inside._multiDrawCount>0,this.fresh=this.batch.visible}list(e){mS.setFromProjectionMatrix(pS.multiplyMatrices(e.projectionMatrix,e.matrixWorldInverse)),mS.planes.forEach(({normal:e,constant:t},n)=>{hS[n*4]=e.x,hS[n*4+1]=e.y,hS[n*4+2]=e.z,hS[n*4+3]=t});let{inside:t,balls:n}=this,{_instanceInfo:r,_multiDrawStarts:i,_multiDrawCounts:a}=t,o=e.isOrthographicCamera===!0,s=o?this.reach():null,c=o?`any`:this.order,l=t._indirectTexture.image.data,u=e.matrixWorldInverse.elements,d=c===`far`?256:-256;c!==`any`&&_S.length<r.length&&(_S=new Float64Array(r.length*2));let f=0,p=t._indirectTexture.version===0;e:for(let e=0;e<r.length;e++){if(!r[e].visible||!r[e].active)continue;let t=n[e*4],i=n[e*4+1],a=n[e*4+2],o=n[e*4+3];for(let e=0;e<24;e+=4)if(hS[e]*t+hS[e+1]*i+hS[e+2]*a+hS[e+3]<-o)continue e;(!s||s.touches(t,i,a,o))&&(c===`any`?(l[f]!==e&&(p=!0),l[f++]=e):_S[f++]=Math.round((u[2]*t+u[6]*i+u[10]*a+u[14])*d)*gS+e)}if(c!==`any`){let e=_S.subarray(0,f).sort();for(let t=0;t<f;t++){let n=e[t],r=n-Math.floor(n/gS)*gS;l[t]!==r&&(p=!0),l[t]=r}}for(let e=0;e<f;e++)i[e]=this.starts[l[e]],a[e]=this.counts[l[e]];p&&(t._indirectTexture.needsUpdate=!0),t._multiDrawCount=f,t._visibilityChanged=!1}},yS=3e3,bS=25;function xS(e){if(!e.isInterleavedBufferAttribute)return e;let{data:t,offset:n,itemSize:r,normalized:i,count:a}=e,{array:o,stride:s}=t,c=o.constructor;if(n===0&&s-r<=1)return new N(o.subarray(0,a*s),s,i);let l=new c(a*r);for(let e=0,t=0,i=n;e<a;e++,i+=s)for(let e=0;e<r;e++)l[t++]=o[i+e];return new N(l,r,i)}function SS(e,t){let{array:n,itemSize:r,count:i}=t;if(e===`color`&&n instanceof Uint16Array&&t.normalized){let e=new Uint8Array(n.length);for(let t=0;t<e.length;t++)e[t]=(n[t]+128)/257;return new N(e,r,!0)}if(e===`uv1`&&n instanceof Float32Array){let e=new Uint16Array(i*r);for(let r=0;r<e.length;r++){if(n[r]<0||n[r]>1)return t;e[r]=n[r]*65535+.5}return new N(e,r,!0)}return t}function CS(e){return e.transparent||e.alphaTest>0||e.alphaToCoverage||xa(e)?null:e.shadowSide??e.side}var wS=class{pieces=[];shapes=new Map;filled=null;add(e,t){this.shapes.has(e.geometry)||this.shapes.set(e.geometry,t);let n={mesh:e,shape:-1};return this.pieces.push(n),n}*fill(){let e=[...this.shapes.values()],t=t=>e.reduce((e,n)=>e+t(n),0),n=new Se(1,t(e=>e.getAttribute(`position`).count),t(e=>e.index?.count??0)),r=new Map;for(let[e,t]of this.shapes)r.set(e,n.addGeometry(t)),yield;for(let e of[n.geometry.index,...Object.values(n.geometry.attributes)])e?.clearUpdateRanges();for(let e of this.pieces)e.shape=r.get(e.mesh.geometry);this.filled=n}batch(e,t){let n=this.filled,r=new Se(e.length,0,0,t);r.geometry=n.geometry,Object.assign(r,{_geometryInfo:n._geometryInfo,_geometryCount:n._geometryCount,_geometryInitialized:!0});for(let{mesh:t,shape:n}of e)r.setMatrixAt(r.addInstance(n),t.matrixWorld);return r.computeBoundingSphere(),r}};function TS(e){let t=Object.entries(e.attributes).map(([e,t])=>`${e}:${t.itemSize}:${t.array.constructor.name}:${t.normalized}`);return[e.index!==null,...t.sort()].join(`|`)}var ES=class{detail=1;fine=[];casters=[];seen=[];darks=new Map;reach=null;lean=G();add(e,t){return Si(this.build(e,t))}*build(e,t){let n=new b,r=new Map,i=new Map;e.updateMatrixWorld(!0);let a=[];e.traverse(e=>{I(e)&&!Array.isArray(e.material)&&a.push(e)});for(let e of a){let t=new M().setIndex(e.geometry.index),n=this.lean&&!e.geometry.hasAttribute(`aPane`);for(let[r,i]of Object.entries(e.geometry.attributes))t.setAttribute(r,n?SS(r,xS(i)):xS(i));t.boundingBox=e.geometry.boundingBox,t.boundingSphere=e.geometry.boundingSphere;let a=TS(t),o=r.get(a)??new wS;r.set(a,o);let s=e.material,c=t.index&&!xa(s)?[a,s.uuid,e.castShadow].join(`|`):e.uuid,l=i.get(c)??{store:o,pieces:[]};i.set(c,l),l.pieces.push(o.add(e,t))}yield;for(let e of r.values())yield*e.fill();let o=Object.keys(t).sort((e,t)=>t.length-e.length),s=new Map,c=(e,n)=>{let r=n.map(({mesh:t,shape:n})=>(e.getBoundingSphereAt(n,new te)??new te).applyMatrix4(t.matrixWorld));return n.forEach(({mesh:n},i)=>{let a=s.get(n);if(a)return void a.places.push([e,i]);let c=o.find(e=>dn(n,e));if(!c)return;let l={places:[[e,i]],sphere:r[i],range:t[c],shown:!0};s.set(n,l),this.fine.push(l)}),r},l=new Map;for(let{store:e,pieces:t}of i.values()){let{material:r,castShadow:i,receiveShadow:a}=t[0].mesh,o=e.batch(t,r),s=i?CS(r):null;o.name=r.name,o.castShadow=i&&s===null,o.receiveShadow=a,n.add(o);let u=c(o,t);o.castShadow&&o.boundingSphere&&this.casters.push({batch:o,whole:o.boundingSphere});let d=t.reduce((e,{mesh:t})=>e+(t.geometry.index?.count??0)/3,0);if(t.length===1||d<yS&&(o.boundingSphere?.radius??1/0)<bS?o.perObjectFrustumCulled=o.sortObjects=!1:this.sortParts(o,u),s!==null){let n=l.get(e)??new Map;l.set(e,n),n.set(s,[...n.get(s)??[],...t])}yield}for(let[e,t]of l)for(let[r,i]of t){let t=e.batch(i,this.dark(r));t.name=`shadow`,t.castShadow=!0,t.layers.set(1),t.customDepthMaterial=eo(`parts`),n.add(t),this.sortParts(t,c(t,i)),t.boundingSphere&&this.casters.push({batch:t,whole:t.boundingSphere}),yield}return n}update(e,t=null){this.reach=t;let n=e.position;for(let{batch:e,whole:n}of this.casters)e.castShadow=!t||t.touches(n.center.x,n.center.y,n.center.z,n.radius);for(let e of this.fine){let t=n.distanceTo(e.sphere.center)-e.sphere.radius<e.range*this.detail;if(t!==e.shown){e.shown=t;for(let[n,r]of e.places)n.setVisibleAt(r,t)}}e.updateMatrixWorld();for(let t of this.seen)t.look(e)}dark(e){let t=this.darks.get(e)??new nt({name:`shadow`,side:e});return this.darks.set(e,t),t}sortParts(e,t){let n=new vS(e,t,e.material.transparent?`far`:`near`,()=>this.reach);e.castShadow||this.seen.push(n)}},eC=[.24,.27],tC=[.13,.34],nC=/chair/,rC=`
attribute vec4 aSpot; // place on the floor, and the turn
attribute vec2 aShade;
varying vec2 vAt;
varying vec2 vShade;
void main() {
  float reach = aShade.x + ${.3.toFixed(2)};
  vAt = position.xy * 2.0 * reach;
  vShade = aShade;
  float c = cos( aSpot.w ), s = sin( aSpot.w );
  gl_Position = projectionMatrix * viewMatrix * vec4( aSpot.xyz + vec3( vAt.x * c + vAt.y * s, 0.012, vAt.y * c - vAt.x * s ), 1.0 );
}`,iC=`
varying vec2 vAt;
varying vec2 vShade;
void main() {
  float away = length( max( abs( vAt ) - vShade.x + 0.08, 0.0 ) ) / ${.38.toFixed(2)};
  float left = max( 1.0 - away * away, 0.0 );
  gl_FragColor = vec4( vec3( 1.0 - vShade.y * left * left ), 1.0 );
}`,aC=class{mesh;spots;constructor(e){let t=new C(1,1).rotateX(Math.PI),n=[[0,-1e4,0,0,...tC],...e],r=new h().setIndex(t.index).setAttribute(`position`,t.getAttribute(`position`));r.instanceCount=n.length,this.spots=new f(Float32Array.from(n.flatMap(e=>e.slice(0,4))),4).setUsage(v),r.setAttribute(`aSpot`,this.spots),r.setAttribute(`aShade`,new f(Float32Array.from(n.flatMap(e=>e.slice(4))),2)),this.mesh=new m(r,new gt({name:`soft-shade`,vertexShader:rC,fragmentShader:iC,transparent:!0,depthWrite:!1,toneMapped:!1,blending:5,blendSrc:200,blendDst:202,blendSrcAlpha:200,blendDstAlpha:201,polygonOffset:!0,polygonOffsetFactor:-1,polygonOffsetUnits:-4})),this.mesh.name=`soft-shade`,this.mesh.frustumCulled=!1,this.mesh.renderOrder=-1}update(e,t){this.mesh.visible=e,e&&(this.spots.setXYZ(0,t?.x??0,t?.y??-1e4,t?.z??0),this.spots.clearUpdateRanges(),this.spots.addUpdateRange(0,4),this.spots.needsUpdate=!0)}dispose(){this.mesh.geometry.dispose(),this.mesh.material.dispose()}},oC=[`morning`,`golden`,`night`],sC=.56,cC=`sky/sky.json`,lC=e=>[`sky/${e}.webp`,`sky/${e}.hdr`];async function uC(e,t,n=!1){let r=JSON.parse(new TextDecoder().decode(t(cC))),i=Object.fromEntries(oC.map(e=>[e,{info:r[e],picture:new yt,light:new yt,blank:!0}]));return await Promise.all(e.map(e=>dC(i,e,t,n))),i}async function dC(e,t,n,r=!1){let[i,a]=lC(t),o=G()&&!r?1:0,s=await i4(n(i),`${t}.webp`,{wrap:!0,halve:o});w_()&&e1(s);let c=new we().parse(n(a)),l=new ft(c.data,c.width,c.height,ot,c.type);l.wrapS=pt,l.minFilter=l.magFilter=ct,l.needsUpdate=!0,Object.assign(e[t],{picture:s,light:l,blank:!1})}var fC=`
varying vec3 vDirection;
void main() {
  vDirection = position;
  gl_Position = projectionMatrix * modelViewMatrix * vec4( position, 1.0 );
  gl_Position.z = gl_Position.w; // Behind everything, however far that is.
}`,pC=`
#include <common>
uniform sampler2D uA;
uniform sampler2D uB;
uniform float uMix;
uniform vec2 uK;
uniform vec2 uTurn;
uniform vec2 uGain;
uniform vec3 uHaze;
uniform float uHazeTop;
uniform float uVeil;
uniform float uDim;
uniform vec3 uMoon;
uniform vec3 uSunDirection;
uniform vec3 uSunGlow;
uniform vec4 uStorm; // colour of rain clouds, and how much of the sky they cover
varying vec3 vDirection;

float veilCell( vec2 p ) { return fract( sin( dot( p, vec2( 127.1, 311.7 ) ) ) * 43758.5453 ); }
float veilNoise( vec2 p ) {
  vec2 i = floor( p ), f = fract( p );
  f = f * f * ( 3.0 - 2.0 * f );
  return mix( mix( veilCell( i ), veilCell( i + vec2( 1.0, 0.0 ) ), f.x ), mix( veilCell( i + vec2( 0.0, 1.0 ) ), veilCell( i + 1.0 ), f.x ), f.y );
}
/** Low ragged clouds below an even grey layer. */
vec3 veil( vec3 d ) {
  vec2 at = d.xz / ( max( d.y, 0.0 ) + 0.16 );
  float n = 0.0, size = 0.5;
  for ( int i = 0; i < 5; i ++ ) { n += veilNoise( at ) * size; at = mat2( 1.6, 1.2, -1.2, 1.6 ) * at + 3.1; size *= 0.5; }
  return uStorm.rgb * mix( 0.72, 1.28, smoothstep( 0.25, 0.75, n ) ) * mix( 1.12, 0.92, smoothstep( 0.0, 0.7, d.y ) );
}

vec3 radiance( sampler2D map, vec3 d, float turn, float k ) {
  // North is -Z. The picture's left edge stands at the angle 'turn', and it runs clockwise.
  float azimuth = atan( d.x, - d.z );
  vec2 uv = vec2( ( azimuth - turn ) * RECIPROCAL_PI2, 0.5 - asin( clamp( d.y, -1.0, 1.0 ) ) * RECIPROCAL_PI );
  #ifdef PICTURE
    // Explicit derivatives, because the wrap at the picture's edge would pick the smallest mip there.
    vec2 dx = dFdx( uv ), dy = dFdy( uv );
    dx.x -= floor( dx.x + 0.5 ); dy.x -= floor( dy.x + 0.5 );
    uv.y = min( uv.y / COVER, 0.996 ); dx.y /= COVER; dy.y /= COVER;
    vec3 c = pow( textureGrad( map, uv, dx, dy ).rgb, vec3( 2.2 ) );
    return - log( 1.0 - min( c, vec3( 0.995 ) ) ) / k;
  #else
    return texture2D( map, uv ).rgb;
  #endif
}

void main() {
  vec3 d = normalize( vDirection );
  vec3 color = radiance( uA, d, uTurn.x, uK.x ) * uGain.x;
  if ( uMix > 0.0 ) color = mix( color, radiance( uB, d, uTurn.y, uK.y ) * uGain.y, uMix );
  #ifdef PICTURE
    if ( uDim > 0.0 ) {
      // The scan's moon is a wide burnt-out spot. It is pressed down to the sky around it, and a moon of the right size with a soft glow takes its place.
      color /= 1.0 + uDim * 32.0 * dot( color, vec3( 0.2126, 0.7152, 0.0722 ) );
      float off = acos( clamp( dot( d, uMoon ), -1.0, 1.0 ) );
      color += uDim * vec3( 1.0, 0.94, 0.84 ) * ( 0.8 * ( 1.0 - smoothstep( 0.0046, 0.0058, off ) ) + 0.05 * exp( - off / 0.03 ) + 0.012 * exp( - off / 0.12 ) );
    }
    float toSun = dot( d, uSunDirection );
    color += uSunGlow * ( smoothstep( 0.99996, 0.999985, toSun ) * 40.0 + pow( max( toSun, 0.0 ), 900.0 ) * 0.9 + pow( max( toSun, 0.0 ), 90.0 ) * 0.16 );
    if ( uStorm.w > 0.0 ) color = mix( color, veil( d ), uStorm.w );
    // Humid air pales the blue up to the zenith, and closes at the horizon.
    color = mix( uHaze, color, smoothstep( -0.012, uHazeTop, d.y ) * ( 1.0 - uVeil ) );
  #else
    if ( uStorm.w > 0.0 ) color = mix( color, veil( d ), uStorm.w );
  #endif
  gl_FragColor = vec4( color, 1.0 );
  #include <tonemapping_fragment>
  #include <colorspace_fragment>
}`,mC=class{skies;kind;mesh;constructor(e,t,n){this.skies=e,this.kind=t;let r=new gt({name:`sky`,side:1,depthWrite:!1,fog:!1,toneMapped:t===`picture`,defines:{COVER:sC.toFixed(2),...t===`picture`?{PICTURE:``}:{}},uniforms:{uA:{value:null},uB:{value:null},uMix:{value:0},uK:{value:[1,1]},uTurn:{value:[0,0]},uGain:{value:[1,1]},uHaze:{value:new F},uHazeTop:{value:.24},uVeil:{value:0},uDim:{value:0},uMoon:{value:new E(0,1,0)},uSunDirection:{value:new E(0,1,0)},uSunGlow:{value:new F(0)},uStorm:{value:new c(0,0,0,0)}},vertexShader:fC,fragmentShader:pC});this.mesh=new m(new vt(n,48,24),r),this.mesh.frustumCulled=!1,this.mesh.renderOrder=10,this.mesh.name=`sky`}set(e,t,n,r,i){let a=this.mesh.material.uniforms;a.uA.value=this.skies[e][this.kind],a.uB.value=this.skies[t][this.kind],a.uMix.value=n,a.uK.value=[this.skies[e].info.k,this.skies[t].info.k],a.uTurn.value=[r[e],r[t]],a.uGain.value=[i[e],i[t]]}dispose(){this.mesh.geometry.dispose(),this.mesh.material.dispose()}},hC=`models/surfaces.glb`,gC=`models/surfaces.rest.glb`,_C=`models/props.close.glb`,vC=`models/hair.glb`,yC=e=>e.replace(/\.(glb|webp)$/,`.small.$1`),bC=e=>e.replace(`.glb`,`.tall.glb`),xC=e=>e.replace(`.glb`,`.walls.glb`),SC=e=>e.replace(`.webp`,`.half.webp`);async function CC(e,t,n,r){let i=new u6(e),[a]=await i.load([`data/campus.json`]),o;try{o=JSON.parse(new TextDecoder().decode(a))}catch{throw new H(`campus.json`,`campus.json is not valid JSON.`)}let s=ol(o),c=s.models.filter(e=>i.info(e.url)?.later),l=s.models.filter(e=>!c.includes(e)),u=[...new Set(l.map(e=>e.url))],d=s.light?[hC]:[],f=[...new Set(c.map(e=>e.url))].filter(e=>i.has(xC(e))),p=e=>T_()&&i.has(yC(e))?yC(e):e,m=s.crowd.slice(0,2).map(p),h=[`models/campus.glb`,`models/props.glb`,p(`models/student_f.glb`),p(`models/student_m.glb`),...u,...d,...f.map(xC),...m],g=i.packed?[n]:oC,_=c.flatMap(e=>i.info(e.url)?.maps??[]),v=u8(s,_),y=e=>G()&&i.has(yC(e))?yC(e):e,b=(e,t)=>y(e)===e?(t||G())&&i.has(SC(e))?SC(e):e:y(e),x=y(lC(n)[0])!==lC(n)[0],S=[...h,cC,...g.flatMap(lC).map(y),...v.map(e=>b(e,!0))],C=new Te;typeof Worker<`u`&&ge.useWorkers(G()?1:2),C.setMeshoptDecoder(ge);let w=new ne().setTranscoderPath(`./basis/`).detectSupport(t);G()&&w.setWorkerLimit(2),C.setKTX2Loader(w);let T=new g6(t),E=[],D=e=>{let t=T.squeeze(e,()=>Ci.next()).catch(()=>void 0);return E.push(t),t},O=new Map,ee=e=>i.tops(e).flatMap(e=>e.large&&T_()?[]:[e.name]),k=(e,t)=>TC(C,e,t,e=>{ee(t).length>0&&O.set(t,new p6(e))}),A=async(e,t)=>(T_()&&!t.endsWith(`.small.glb`)&&await s1(e.scene,1024),w_()&&i1(e.scene).forEach(e1),new Tf(e,t)),Z=new Map,M=(await i.load(S,e=>r(e,e.fraction<1?`download`:`prepare`),async(e,t)=>t<h.length?k(e,S[t]):(Z.set(S[t],e),null))).slice(0,h.length),te=e=>Z.get(e),re=await uC(g,e=>te(y(e)),x);if(w_())for(let{scene:e}of[M[2],M[3]])i1(e).forEach(e1);let ie=new d8(s.light,s.interiors),ae=new Set([...s.later.flatMap(e=>e.maps),..._]);await ie.add(Object.keys(s.light?.maps??{}).filter(e=>!ae.has(e)),e=>te(b(e,!0))),Z.clear();let[oe,se,ce,le,...ue]=M,de=d.length>0?ue[u.length].scene:null,fe=new Map,N=e=>{if(!re[e].blank)return null;let t=lC(e),n=fe.get(e)??i.load(t.map(y)).then(n=>dC(re,e,e=>n[t.indexOf(e)],x));return fe.set(e,n),n.catch(()=>fe.delete(e)),n.then(()=>D([re[e].picture])).catch(()=>void 0),n};return{base:e,data:s,campus:oe,props:se,surfaces:de,skies:re,light:ie,rooms:c,tall:s.later.filter(e=>i.has(bC(e.model))).map(e=>({...e,model:bC(e.model)})),walls:c.flatMap(e=>{let t=f.indexOf(e.url);return t<0?[]:[wC(ue[u.length+d.length+t].scene.clone(),e)]}),roomMaps:e=>i.info(e.url)?.maps??[],placed:l.map(e=>{let t=ue[u.indexOf(e.url)];return{...t,scene:wC(t.scene.parent?t.scene.clone():t.scene,e)}}),characters:{student_f:new Tf(ce,`student_f.glb`),student_m:new Tf(le,`student_m.glb`)},loadPart:async({model:e,maps:t})=>{let n=ie.mapFiles(t),[r,...a]=await i.load([e,...n.map(e=>b(e,!1))]);return await ie.add(t,e=>a[n.indexOf(e)]),k(r,e)},fineFace:async e=>{let t=[`head`,`nor`,`rough`].map(t=>`faces/${e}_${t}.webp`).map(e=>T_()&&i.has(yC(e))?yC(e):e);if(i.packed?!i.has(t[0]):s.crowd.length===0)return null;let n=await i.load(t),[r,a,o]=await Promise.all(n.map((e,n)=>i4(e,t[n],{wrap:!0})));for(let e of[r,a,o])e.wrapT=pt;if(r.colorSpace=mt,r.anisotropy=4,G())for(let e of[r,a,o])e1(e);return{map:r,normalMap:a,roughnessMap:o}},boxOf:e=>i.info(e)?.box??null,loadSky:N,refine:(e,t,n)=>{let r=[],a=(e,t,n,i)=>{r.push(_g({rank:()=>e,load:n,use:i,failed:e=>console.warn(`${t} did not load, so the campus stays plainer there.`,e)}))},o=[...h,...s.later.flatMap(e=>[bC(e.model),e.model]),s.traffic?.model??``,gC];for(let t of o)ee(t).forEach((r,o)=>{let s=t===hC&&o===0?e.nearPictures:e.pictures;a(s,r,()=>i.load([r]),async([e])=>O.get(t)?.sharpen(e,w,n))});i.has(gC)&&a(e.materials,gC,async()=>k((await i.load([gC]))[0],gC),({scene:e})=>t.materials(e)),(i.packed?i.has(vC):s.crowd.length>0)&&a(e.hair,vC,async()=>new hn(await k((await i.load([vC]))[0],vC)),t.hair),i.has(_C)&&a(e.close,_C,async()=>k((await i.load([_C]))[0],_C),({scene:e})=>t.close(e));for(let t of v)b(t,!0)!==b(t,!1)&&a(e.light,t,()=>i.load([t]),async([e])=>ie.refine(t,e,n));let c=[M[2],M[3],...ue.slice(ue.length-m.length)].flatMap(({scene:e})=>[...i1(e)]);if(a(e.squeeze,`The packed form of the first pictures`,async()=>void 0,()=>void D([...c,...g.map(e=>re[e].picture)])),!G())for(let t of oC)re[t].blank&&a(e.skies,t,async()=>N(t),()=>void 0);return r},settle:async e=>{await Promise.all(E);let t=new Set;return e.traverse(e=>I(e)&&L(e).forEach(e=>ln(e)&&e.lightMap&&t.add(e.lightMap))),D([...i1(e)].filter(e=>!t.has(e)))},finish:()=>{ge.useWorkers(0),w.dispose(),O.clear(),i.tidy()},people:await Promise.all(ue.slice(ue.length-m.length).map((e,t)=>A(e,m[t]))),loadPeople:async e=>{let t=p(e),[n]=await i.load([t]),r=await k(n,t),a=await A(r,t),o=D(i1(r.scene));return G()&&await o,a}}}function wC(e,{position:t,yaw:n,scale:r}){let i=new b;return i.add(e),i.position.set(...t),i.rotation.y=n,r&&i.scale.set(...r),i}async function TC(e,t,n,r){let i=n.split(`/`).pop()??n;if(t.byteLength<12||new DataView(t).getUint32(0,!0)!==0x46546c67)throw new H(i,`The file ${i} is not a 3D model. The site may be missing its assets.`);try{let n=await e.parseAsync(t,``);return r(n),n.parser=null,T_()&&(o1(n.scene,2048),await s1(n.scene,2048)),n}catch(e){throw new H(i,`The file ${i} is damaged: ${e instanceof Error?e.message:String(e)}`)}}var EC=class{assets;anisotropy;root=new b;outside=new b;collision;interiors;lights;materials=new fS;props;culler;grass;litter;flags;parts=new ES;rooms=new Map;grill;led;shade;sources;fittings=null;onFittings=null;disposed=!1;constructor(e,t){this.assets=e,this.anisotropy=t;let{data:n,light:r}=e,i=e.placed.map(e=>e.scene);this.root.name=`campus`,this.collision=p8.extractFrom([e.campus.scene,...i,...e.walls]),this.led=e7.from(e.campus.scene,G()),this.led&&this.outside.add(this.led.mesh),e.surfaces&&this.materials.share(e.surfaces),this.materials.dress(e.campus.scene);let a=this.materials.marks(c9(e.campus.scene));r9(e.campus.scene),sx(e.campus.scene),tw(e.campus.scene,e=>r.light(e)),this.materials.prepare(e.campus.scene,t),this.materials.prepare(e.props.scene,t),tw(e.props.scene,e=>r.stand(e));for(let e of i)tw(e,e=>r.light(e)),this.materials.prepare(e,t,!0);this.flags=new nx(e.props.scene,n.instances),this.props=new Co(e.props.scene,n.instances,this.materials);let[o,s,c,l]=n.map.bounds;this.grass=new u5(new s5(e.campus.scene,o,s,c,l));for(let e of this.grass.meshes)r.stand(e);this.litter=new S7({ground:(e,t,r,i)=>((e,t,r)=>n.interiors.some(({min:n,max:i})=>e>n[0]&&e<i[0]&&t>n[1]&&t<i[1]&&r>n[2]&&r<i[2]))(e,t,r)?null:this.collision.ground(e,t,r,i)}),r.stand(this.litter.mesh);let u=this.parts.add(e.campus.scene,n.detail);this.grill=new Sx(e.props.scene),a&&this.outside.add(a),this.outside.add(u,this.props.root,...this.grass.meshes,this.litter.mesh,this.grill.root,this.flags.root),this.root.add(this.outside,...i),[u,this.props.root,...i].forEach(nw),this.lights=new g5(this.props.lampPositions,n.lamps),this.root.add(this.lights.root),this.interiors=new v5(n.interiors);let d=e.props.scene.getObjectByName(`laid`)?.userData?.instances??{};this.shade=new aC(function(e,t,n){let r=({0:t,1:n,2:r})=>e.some(({min:e,max:i})=>t>e[0]&&t<i[0]&&n>e[1]-.3&&n<i[1]&&r>e[2]&&r<i[2]),i=Object.entries(t).filter(([e])=>nC.test(e)).flatMap(([,e])=>e).filter(r);return[...i.map(([e,t,n,r])=>[e,t,n,r,...eC]),...n.filter(({position:e})=>r(e)&&!(e=>i.some(([t,,n])=>Math.hypot(t-e[0],n-e[2])<.45))(e)).map(({position:e})=>[...e,0,...tC])]}(n.interiors,{...n.instances,...d},n.events.flatMap(e=>e.people))),this.root.add(this.shade.mesh),this.culler=new x5(i),this.sources=[u,...a?[a]:[],e.props.scene,...i,...e.surfaces?[e.surfaces]:[]],e.campus.scene.clear(),w_()&&a1(this.root)}lampLight(e){return _g({rank:e,load:()=>pb(`${this.assets.base}light/lamps.bin`),use:e=>{e&&!this.disposed&&this.lights.setField(e)},failed:()=>void 0})}roomLight(e){return _g({rank:e,load:()=>xb(`${this.assets.base}light/rooms.bin`),use:e=>{e&&!this.disposed&&function(e){let{texels:t,size:n,from:r}=function(e){let t=t=>Math.max(...e.map(e=>e.points[t])),n=[t(0),t(1)*2,e.reduce((e,t)=>e+t.points[2],0)],r=new Uint8Array(n[0]*n[1]*n[2]*4),i=[],a=0;for(let{points:[t,o,s],bytes:c}of e){i.push(a);let e=t*o*s;for(let i=0;i<e;i++){let[s,l,u]=[i%t,Math.floor(i/t)%o,Math.floor(i/(t*o))];for(let t of[0,1]){let o=(s+n[0]*(l+t*n[1]/2+n[1]*(u+a)))*4;for(let n=0;n<4;n++)r[o+n]=c[(t*4+n)*e+i]}}a+=s}return{texels:r,size:n,from:i}}(e.slice(0,mb)),i=new nn(t,...n);i.format=ot,i.minFilter=i.magFilter=ct,i.needsUpdate=!0,yb.uRoomAir.value.dispose(),yb.uRoomAir.value=i,r.forEach((t,n)=>{yb.uRoomMin.value[n].set(...e[n].min),yb.uRoomMax.value[n].set(...e[n].max),yb.uRoomSize.value[n].set(...e[n].points,e[n].roof?-t-1:t)}),yb.uRoomCount.value=r.length}(e)},failed:()=>void 0})}wear(e){return _g({rank:e,load:async()=>this.assets.data.light?_7(`${this.assets.base}light/wear.webp`,this.assets.data.light.bounds):null,use:e=>{this.disposed||this.litter.strew(e)},failed:()=>void 0})}smallThings(e,t){return _g({rank:e,load:()=>hx(`${this.assets.base}data/fittings.json`),use:async e=>{if(!e||this.disposed)return;this.onFittings?.(e);let n=new mx(e);if(this.materials.dress(n.root),tw(n.root,e=>this.assets.light.light(e)),this.materials.prepare(n.root,this.anisotropy),n.settle(),await t(n.root),this.disposed)return n.dispose();this.outside.add(n.root),this.fittings=n},failed:e=>console.warn(`The small fittings did not load, so doors stay plainer.`,e)})}part(e,t,n){return _g({rank:t,load:()=>this.assets.loadPart(e),use:async({scene:t})=>{if(this.disposed)return mn(t);this.assets.tall.includes(e)&&this.materials.lend(t),this.materials.dress(t),this.flags.take(t,e=>this.assets.light.stand(e));let r=this.materials.marks(c9(t));r9(t),sx(t);for(let e of ew(t))await Ci.rest(),this.assets.light.light(e);this.materials.prepare(t,this.anisotropy);let i=await Ci.run(this.parts.build(t,this.assets.data.detail));if(i.name=e.model,w_()&&a1(i),await n(i,this.assets.light.pictures(e.maps)),this.disposed)return mn(i);r&&i.add(r),this.outside.add(i),nw(i),this.sources.push(i)},failed:t=>console.warn(`${e.model} did not load, so this part of the campus stays empty.`,t)})}loadRooms(e){let t=this.assets.rooms.filter(e=>!this.placed.has(e));return t.length===0?null:Promise.all(t.map(t=>{let n=this.rooms.get(t)??this.addRoom(t,e).catch(e=>{this.rooms.delete(t),console.warn(`${t.url} did not load, so this room stays empty.`,e)});return this.rooms.set(t,n),n}))}placed=new Set;async addRoom(e,t){let n=this.assets.roomMaps(e),r=await this.assets.loadPart({model:e.url,maps:n});if(this.disposed)return mn(r.scene);let i=wC(r.scene,e);if(tw(i,e=>this.assets.light.light(e)),this.materials.prepare(i,this.anisotropy,!0),nw(i),w_()&&a1(i),await t(i,this.assets.light.pictures(n)),this.disposed)return mn(i);this.root.add(i),this.culler.add(i),this.sources.push(i),this.placed.add(e)}arrivals=e=>({materials:e=>{this.materials.share(e),this.sources.push(e)},close:async t=>{this.materials.borrow(t,this.assets.props.scene);let{meshes:n,show:r}=this.props.addClose(t);this.sources.push(t);for(let t of n)w_()&&a1(t),this.props.detail>=.5&&await e(t);r()}});update(e,t,n,r,i,a,o=null){let s=n.position;this.outside.visible=s.y>-40,this.outside.visible&&(this.props.update(n,r),this.parts.update(n,r.reach),this.fittings&&(this.fittings.detail=this.props.detail,this.fittings.update(s)),this.grass.update(t),this.led?.update(e,i),this.litter.update(t),this.flags.update(e,n)),this.culler.update(s),this.shade.update(this.interiors.current!==null,o),this.lights.update(e,t,i,this.interiors.lights),this.grill.update(e,n,i,a),this.materials.setNight(i),this.materials.setOutside(this.interiors.current===null)}dispose(){this.disposed=!0,this.props.dispose(),this.grass.dispose(),this.litter.dispose(),this.flags.dispose(),this.grill.dispose(),this.shade.dispose(),this.led?.dispose(),this.fittings?.dispose(),this.lights.dispose(),j.uLampAtlas.value.dispose(),j.uLampAtlas.value=ub(),j.uLampGrid.value.set(0,0,0),j.uLampNear.value=1,yb.uRoomAir.value.dispose(),yb.uRoomAir.value=vb(),yb.uRoomCount.value=0,h7.uDetailUse.value.dispose(),h7.uDetailUse.value=m7(),this.materials.dispose(),this.assets.light.dispose(),this.collision.dispose(),this.sources.forEach(mn),this.root.removeFromParent()}};function ew(e){let t=[];return e.traverse(e=>{I(e)&&t.push(e)}),t}var tw=(e,t)=>ew(e).forEach(t);function nw(e){e.updateMatrixWorld(!0),e.traverse(e=>{e.matrixAutoUpdate=!1}),e.updateMatrixWorld=()=>void 0}var rw=`
				// The whole part of shadowIntensity counts frames. The reads turn with it, and the gathered picture of render/temporal.ts smooths their dots away.
				phi += floor( shadowIntensity - 1.0 ) * 2.399963;
				shadowIntensity = 1.0;
				// shadowRadius holds the widening in texels for every metre between the caster and the ground.
				float metre = 1.0 / ${419 .toFixed(1)};
				vec2 wide = texelSize * clamp( shadowRadius * 14.0, 1.5, 7.0 );
				// The large map of the high level gets two heights and more reads. Elsewhere three reads for one height have to do.
				bool rich = shadowMapSize.x > 3000.0;
				float high = 0.0;
				for ( int i = 0; i < 4; i ++ ) {
					if ( i == 3 && ! rich ) break;
					vec3 at = vec3( shadowCoord.xy + vogelDiskSample( i, 4, phi ) * wide, shadowCoord.z );
					high += 1.0 - texture( shadowMap, at - vec3( 0.0, 0.0, 4.0 * metre ) );
					if ( rich ) high += 1.0 - texture( shadowMap, at - vec3( 0.0, 0.0, 11.0 * metre ) );
				}
				radius = texelSize * clamp( shadowRadius * ( 1.0 + high * ( rich ? 1.75 : 3.0 ) ), rich ? 1.6 : 1.0, 7.0 ); // less, and the edge of a thin ledge shows the steps of the map
				int reads = rich ? 8 : 5;
				shadow = 0.0;
				for ( int i = 0; i < 8; i ++ ) {
					if ( i == reads ) break;
					shadow += texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( i, reads, phi ) * radius, shadowCoord.z ) );
				}
				shadow /= float( reads );`,iw=e=>e.replace(/\s+/g,` `);n.shadowmap_pars_fragment=function(e,t,n){let r=iw(t).split(` `)[0];for(let i=e.indexOf(r);i>=0;i=e.indexOf(r,i+1))for(let r=i+556-200;r<Math.min(e.length,i+556+200);r++)if(e[r]===`;`&&iw(e.slice(i,r+1))===iw(t))return e.slice(0,i)+n+e.slice(r+1);throw Error(`three.js draws shadows in another way now, see soft-shadows.ts`)}(n.shadowmap_pars_fragment,`shadow = (
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 0, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 1, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 2, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 3, 5, phi ) * radius, shadowCoord.z ) ) +
					texture( shadowMap, vec3( shadowCoord.xy + vogelDiskSample( 4, 5, phi ) * radius, shadowCoord.z ) )
				) * 0.2;`,rw);var aw=[.55,.75,1];n.fog_fragment=n.fog_fragment.replace(`exp( - fogDensity * fogDensity * vFogDepth * vFogDepth )`,`exp( - fogDensity * vFogDepth - pow( vFogDepth / 1450.0, 8.0 ) )`).replace(`mix( gl_FragColor.rgb, fogColor, fogFactor )`,`mix( gl_FragColor.rgb, mix( fogColor, fogColor / vec3( ${aw.map(e=>e.toFixed(2)).join(`, `)} ), fogFactor * fogFactor ), fogFactor )`);var ow=152,sw=2.2,cw=.32,lw=[1.7,1.3,1],uw=96,dw=3.2,fw=.22,pw=1400,mw=.008,hw=class{scene;skies;sun=new a;fog=new ve(0xffffff,.001);state;time=`morning`;looks;turn;sky;envSky;envScene=new ht;envGround=new nt({toneMapped:!1});plain;pmrem;envTarget=null;from=null;fromTime=`morning`;progress=1;frame=0;cloudTime=0;envTimer=0;clouds=0;drawnClouds=0;flash=0;lightDirection=new E;center=new E;right=new E;up=new E;reach=new to;range=60;constructor(e,t,n,r){this.scene=t,this.skies=n,this.looks=function(e){let t=(e,t=1)=>new F(e[0]*t,e[1]*t,e[2]*t),n=(e,n=1)=>t([e[0]*aw[0],e[1]*aw[1],e[2]*aw[2]],n),r=e.morning.info,i=(e,t,n=[1,1,1])=>new F(e.sky[0]/r.sky[0]*t*n[0],e.sky[1]/r.sky[1]*t*n[1],e.sky[2]/r.sky[2]*t*n[2]),{golden:a,night:o}=e;return{morning:{lightElevation:r.elevation,lightAzimuth:ow,light:t(r.sun),gain:1,envIntensity:1,exposure:1,fogColor:n(r.haze),fogDensity:26e-5,veil:.1,mist:2e-4,groundColor:new F(.44,.4,.33),tint:new F(1,1,1),night:0},golden:{lightElevation:13,lightAzimuth:248,light:new F(`#ffae6a`).multiplyScalar(3.1),gain:.62,envIntensity:1,exposure:1.25,fogColor:n(a.info.haze,.62),fogDensity:34e-5,veil:.04,mist:9e-4,groundColor:new F(.24,.19,.14),tint:i(a.info,.62,[1.05,.96,.8]),night:0},night:{lightElevation:42,lightAzimuth:128,light:t(o.info.sun,.012),gain:.045,envIntensity:1,exposure:3.4,fogColor:n([o.info.haze[0]*lw[0],o.info.haze[1]*lw[1],o.info.haze[2]*lw[2]],.045*cw),fogDensity:2e-4,veil:.3,mist:5e-4,groundColor:new F(.012,.012,.014),tint:i(o.info,.045*sw),night:1}}}(n),this.state=Tw(this.looks.morning);let i=(e,t)=>(t-n[e].info.azimuthInPicture)*Math.PI/180;this.turn={morning:i(`morning`,ow),golden:i(`golden`,this.looks.golden.lightAzimuth),night:i(`night`,uw)},this.pmrem=new be(e),this.sky=new mC(n,`picture`,pw),Sw(n.night.info.elevation,uw,this.sky.mesh.material.uniforms.uMoon.value),this.envSky=new mC(n,`light`,60);let a=new m(new he(40,24).rotateX(-Math.PI/2).translate(0,-3,0),this.envGround);this.envScene.add(this.envSky.mesh,a);let o=new A({color:`#6e7466`,roughness:1});o.onBeforeCompile=e=>{e.fragmentShader=e.fragmentShader.replace(`#include <color_fragment>`,`#include <color_fragment>
diffuseColor.rgb *= mix( 0.3, 1.0, smoothstep( 120.0, 320.0, length( vViewPosition ) ) );`)},this.plain=new m(new he(4e3,64).rotateX(-Math.PI/2),o),this.plain.position.y=r,this.plain.receiveShadow=!0,this.plain.name=`plain`,t.fog=this.fog,this.sun.castShadow=!0,this.sun.shadow.camera.layers.enable(1),t.add(this.sky.mesh,this.plain,this.sun,this.sun.target);let s=n.morning.info.sky;Q.uBakeOpen.value.setRGB(s[0]/Math.PI,s[1]/Math.PI,s[2]/Math.PI),this.apply(),this.renderEnvironment()}setTime(e,t=!1){this.fromTime=this.time,this.time=e,t?(function(e,t){Ew(e,t,t,1)}(this.state,this.looks[e]),this.fromTime=e,this.progress=1,this.apply(),this.renderEnvironment()):(this.from=Tw(this.state),this.progress=0)}setStorm(e,t){(e!==this.clouds||t!==this.flash)&&(this.clouds=e,this.flash=t,this.apply(),Math.abs(e-this.drawnClouds)<.12&&e%1!=0||e!==this.drawnClouds&&(this.drawnClouds=e,this.renderEnvironment()))}setShadow(e,t){var n,r;let{shadow:a}=this.sun;if(a.mapSize.x!==e&&(a.mapSize.set(e,e),a.map?.depthTexture?.dispose(),a.map?.dispose(),a.map=(n=new y(e,e,{format:fe,colorSpace:``,minFilter:k,magFilter:k}),r=new s(e,e,i),r.compareFunction=515,r.minFilter=r.magFilter=ct,n.depthTexture=r,n)),this.range!==t||a.camera.right!==t){this.range=t;let e=a.camera;e.left=e.bottom=-t,e.right=e.top=t,e.near=1,e.far=420,e.updateProjectionMatrix()}a.radius=mw*e/(2*t),a.bias=-.02/(a.camera.far-a.camera.near)}update(e,t,n){this.frame=this.sun.shadow.mapSize.x>1024?(this.frame+1)%16:0,this.sun.shadow.intensity=1+this.frame,this.progress<1&&this.from&&(this.progress=Math.min(1,this.progress+e/dw),Ew(this.state,this.from,this.looks[this.time],ai(this.progress)),this.apply(),this.envTimer-=e,this.envTimer<=0||this.progress===1)&&(this.envTimer=fw,this.renderEnvironment()),this.sky.mesh.position.copy(n),this.drift(e),this.placeSun(t)}drift(e){if(na.uWindStrength.value===0)return;this.cloudTime+=e;let{morning:t}=this.turn,n=t+.087*Math.sin(this.cloudTime*Math.PI/300),r=this.progress<1?this.fromTime:this.time;this.sky.mesh.material.uniforms.uTurn.value=[r,this.time].map(e=>e===`morning`?n:this.turn[e])}renderEnvironment(){let e=this.pmrem.fromScene(this.envScene,0,.1,200);this.scene.environment=e.texture,this.envTarget?.dispose(),this.envTarget=e}dispose(){this.envTarget?.dispose(),this.pmrem.dispose(),this.sky.dispose(),this.envSky.dispose(),function(e){for(let{picture:t,light:n}of Object.values(e))t.dispose(),n.dispose()}(this.skies),this.envGround.dispose(),this.plain.geometry.dispose(),this.plain.material.dispose(),this.sun.dispose()}apply(){let e=this.state,t=this.progress<1?ai(this.progress):0,n=this.progress<1?this.fromTime:this.time,r={morning:this.looks.morning.gain,golden:this.looks.golden.gain,night:this.looks.night.gain};Sw(e.lightElevation,e.lightAzimuth,this.lightDirection),this.envSky.set(n,this.time,t,this.turn,r),this.sky.set(n,this.time,t,this.turn,{...r,night:r.night*cw}),this.sky.mesh.material.uniforms.uDim.value=e.night;for(let{mesh:e}of[this.sky,this.envSky])e.material.uniforms.uStorm.value.w=0;let i=this.sky.mesh.material.uniforms;i.uHaze.value.setRGB(e.fogColor.r/aw[0],e.fogColor.g/aw[1],e.fogColor.b/aw[2]),i.uVeil.value=e.veil,i.uSunDirection.value.copy(this.lightDirection),i.uSunGlow.value.copy(e.light).multiplyScalar(this.time===`morning`?n===`morning`?1:t:0),this.sun.color.copy(e.light),this.sun.intensity=1,this.fog.color.copy(e.fogColor),this.fog.density=e.fogDensity,this.envGround.color.copy(e.groundColor),Q.uBakeTint.value.copy(e.tint),Q.uBakeCity.value=ii(1,sw,e.night),(this.clouds>0||this.flash>0)&&this.cloud(e.night),Q.uBakeSun.value=+(this.time===`morning`&&this.progress===1)}cloud(e){let t=this.clouds,n=1+this.flash*(e>.5?14:2.4);this.sun.intensity=1-.985*t;let r=(this.fog.color.r*.35+this.fog.color.g*.45+this.fog.color.b*.2)*(1+1.9*e),i=1-.75*e;this.fog.color.lerp(xw.setRGB(r*.425,r*.43,r*.44),t).multiplyScalar(n),this.fog.density+=.002*t;let a=Q.uBakeTint.value;a.set(a.r*(1-.57*t*i),a.g*(1-.55*t*i),a.b*(1-.53*t*i)).multiplyScalar(n);for(let{mesh:i}of[this.sky,this.envSky]){let a=i.material.uniforms;a.uStorm.value.set(r*(.525+.1*e)*n,r*.53*n,r*(.545-.05*e)*n,t),a.uHaze.value.copy(this.fog.color)}this.sky.mesh.material.uniforms.uSunGlow.value.multiplyScalar(1-t)}placeSun(e){let{shadow:t}=this.sun,{right:n,up:r,lightDirection:i}=this,a=this.range*2/t.mapSize.x;n.crossVectors(_w,i).normalize(),r.crossVectors(gw,i).normalize(),yw.crossVectors(r,n).dot(i)<0&&r.negate();let o=n.dot(r),s=Math.round(e.dot(n)/a)*a,c=Math.round(e.dot(r)/a)*a,l=e.dot(i),u=1/(1-o*o);this.center.set(0,0,0).addScaledVector(n,(s-o*c)*u).addScaledVector(r,(c-o*s)*u).addScaledVector(i,l),this.sun.target.position.copy(this.center),this.sun.position.copy(this.center).addScaledVector(i,200),vw.crossVectors(bw,i).normalize(),yw.crossVectors(i,vw);let d=t.camera,f=d.projectionMatrix.elements;[f[0],f[4],f[1],f[5]]=[n.dot(vw),n.dot(yw),r.dot(vw),r.dot(yw)].map(e=>e/this.range),d.projectionMatrixInverse.copy(d.projectionMatrix).invert(),t.normalBias=3*this.range/t.mapSize.x*Math.sqrt(u)}},gw=new E(1,0,0),_w=new E(0,0,1),vw=new E,yw=new E,bw=new E(0,1,0),xw=new F;function Sw(e,t,n){let r=e*Math.PI/180,i=t*Math.PI/180;return n.set(Math.sin(i)*Math.cos(r),Math.sin(r),-Math.cos(i)*Math.cos(r))}var Cw=[`fogColor`,`groundColor`,`tint`],ww=[`gain`,`envIntensity`,`exposure`,`fogDensity`,`veil`,`mist`,`night`];function Tw(e){return{...e,light:e.light.clone(),fogColor:e.fogColor.clone(),groundColor:e.groundColor.clone(),tint:e.tint.clone()}}function Ew(e,t,n,r){for(let i of ww)e[i]=ii(t[i],n[i],r);for(let i of Cw)e[i].lerpColors(t[i],n[i],r);let i=r<.5?t:n;e.lightElevation=i.lightElevation,e.lightAzimuth=i.lightAzimuth,e.light.copy(i.light).multiplyScalar(t===n?1:Math.abs(r*2-1))}var eT=[19,11],tT=[.9,.35],nT={low:2400,medium:6500,high:12e3},rT={low:0,medium:140,high:280},iT=.34,aT=11,oT=`
attribute vec4 aSeed;
uniform float uTime, uShare;
varying float vStrength;
varying vec2 vPlace;
varying vec3 vLamps;
${db}

uniform sampler2D uBakeGround;
uniform vec4 uBakeBounds;
uniform vec3 uBakeOpen;
uniform float uBakeScale;
/** 1 under the open sky, 0 under a roof. */
float openSky( vec2 at ) {
  vec2 uv = ( at - uBakeBounds.xy ) / ( uBakeBounds.zw - uBakeBounds.xy );
  if ( uv.x < 0.0 || uv.y < 0.0 || uv.x > 1.0 || uv.y > 1.0 ) return 1.0;
  vec3 c = textureLod( uBakeGround, uv, 2.0 ).rgb;
  // At night a lamp under a tent would show every drop that this lets through at its edge, so it is stricter then.
  return smoothstep( 0.20 + 0.14 * uLampNight, 0.34 + 0.14 * uLampNight, dot( c * c * uBakeScale, vec3( 1.0 ) ) / dot( uBakeOpen, vec3( 1.0 ) ) );
}

void main() {
  vec3 fall = normalize( vec3( ${tT[0]}, - 9.2, ${tT[1]} ) );
  vec3 box = vec3( ${eT[0].toFixed(1)}, ${eT[1].toFixed(1)}, ${eT[0].toFixed(1)} );
  float speed = 9.2 * ( 0.85 + 0.3 * aSeed.w );
  vec3 at = aSeed.xyz * box + fall * speed * uTime;
  // Every drop comes in again at the other side, wherever the camera is.
  at = mod( at - cameraPosition + box * 0.5, box ) - box * 0.5 + cameraPosition;
  vec3 view = at - cameraPosition;
  float away = length( view );
  vec3 side = normalize( cross( fall, view ) );
  // Never thinner than most of a pixel: a thin line would flicker.
  float wide = max( 0.0012, away * 0.0007 );
  vPlace = position.xy;
  vStrength = openSky( at.xz ) * step( aSeed.w * 0.999, uShare ) * smoothstep( 0.5, 1.4, away ) * ( 1.0 - smoothstep( 6.0, 9.5, away ) ) * ( 0.0012 / wide * 0.6 + 0.4 );
  // A drop near a lamp lights up: it is a small lens. The rest of the rain is hardly seen at night.
  vLamps = vStrength < 0.01 ? vec3( 0.0 ) : lampGlow( at ) * 0.9;
  gl_Position = vStrength < 0.01 ? vec4( 2.0, 2.0, 2.0, 1.0 ) : projectionMatrix * viewMatrix * vec4( at + side * position.x * wide - fall * position.y * 0.30, 1.0 );
}`,sT=`
uniform vec3 uLight;
varying float vStrength;
varying vec2 vPlace;
varying vec3 vLamps;
void main() {
  float along = smoothstep( 0.0, 0.25, vPlace.y ) * ( 1.0 - smoothstep( 0.6, 1.0, vPlace.y ) ) * ( 1.0 - vPlace.x * vPlace.x );
  gl_FragColor = vec4( uLight + vLamps, vStrength * along * 0.44 );
}`,cT=`
attribute vec4 aSpot; // place and birth
uniform float uTime, uShare;
varying vec3 vPlace;
varying vec3 vLamps;
${db}
void main() {
  vLamps = lampGlow( aSpot.xyz + vec3( 0.0, 0.3, 0.0 ) ) * 0.9;
  float age = ( uTime - aSpot.w ) / ${iT};
  vPlace = vec3( position.xy, age );
  // The ring lies on the ground, the crown of small drops stands up and faces the camera.
  vec3 at = aSpot.xyz;
  if ( position.z < 0.5 ) at += vec3( position.x, 0.0, position.y ) * ( 0.018 + 0.075 * sqrt( max( age, 0.0 ) ) );
  else {
    vec3 side = normalize( cross( vec3( 0.0, 1.0, 0.0 ), cameraPosition - at ) );
    at += side * position.x * ( 0.02 + 0.035 * age ) + vec3( 0.0, ( position.y * 0.5 + 0.5 ) * 0.075, 0.0 );
  }
  gl_Position = age < 0.0 || age > 1.0 || uShare < 0.05 ? vec4( 2.0, 2.0, 2.0, 1.0 ) : projectionMatrix * viewMatrix * vec4( at, 1.0 );
  vPlace.z += position.z * 10.0;
}`,lT=`
uniform vec3 uLight;
varying vec3 vPlace;
varying vec3 vLamps;
void main() {
  bool crown = vPlace.z > 5.0;
  float age = crown ? vPlace.z - 10.0 : vPlace.z, a;
  if ( crown ) {
    // Five droplets on their way up and down again.
    a = 0.0;
    for ( int i = 0; i < 5; i ++ ) {
      float k = float( i ) - 2.0;
      vec2 p = vec2( k * 0.38 * ( 0.4 + age ), -0.95 + ( 3.4 - abs( k ) * 0.5 ) * age * ( 1.0 - age ) * 1.7 );
      a += 1.0 - smoothstep( 0.05, 0.13, length( ( vPlace.xy - p ) * vec2( 1.0, 1.6 ) ) );
    }
    a *= ( 1.0 - age ) * 0.55;
  } else {
    float r = length( vPlace.xy );
    a = smoothstep( 0.55, 0.85, r ) * ( 1.0 - smoothstep( 0.85, 1.0, r ) ) * ( 1.0 - age ) * 0.2;
  }
  if ( a < 0.01 ) discard;
  gl_FragColor = vec4( uLight + vLamps, a );
}`,uT=class{world;isOpen;root=new b;share=0;target=0;flash=0;onLightning=null;calm=!1;uniforms={...j,uTime:{value:0},uShare:{value:0},uLight:{value:new F(1,1,1)},uBakeGround:Q.uBakeGround,uBakeBounds:Q.uBakeBounds,uBakeOpen:Q.uBakeOpen,uBakeScale:Q.uBakeScale};drops;splashes;spots;next=0;due=0;storm=9;struck=-10;ahead=new E;constructor(e,t){this.world=e,this.isOpen=t,this.root.name=`rain`,this.root.visible=!1;let n=new N(new Float32Array([-1,0,0,1,0,0,1,1,0,-1,1,0]),3),r=Float32Array.from({length:nT.high*4},()=>Math.random());this.drops=this.mesh(n,[0,1,2,0,2,3],`aSeed`,new f(r,4),oT,sT,60);let i=new N(new Float32Array([-1,-1,0,1,-1,0,1,1,0,-1,1,0,-1,-1,1,1,-1,1,1,1,1,-1,1,1]),3);this.spots=new f(new Float32Array(rT.high*4).fill(-100),4).setUsage(v),this.splashes=this.mesh(i,[0,1,2,0,2,3,4,5,6,4,6,7],`aSpot`,this.spots,cT,lT,59),this.setQuality(`high`)}setQuality(e){this.drops.geometry.instanceCount=nT[e],this.splashes.geometry.instanceCount=rT[e]}update(e,t,n){this.share+=Math.max(-e/5,Math.min(e/3.5,this.target-this.share)),this.root.visible=this.share>.01;let r=this.uniforms;if(r.uTime.value+=e,r.uShare.value=this.share,this.lightning(e),!this.root.visible)return;r.uLight.value.copy(n).multiplyScalar(1.75+this.flash*2);let i=this.splashes.geometry.instanceCount;if(i!==0){for(t.getWorldDirection(this.ahead).setY(0).normalize(),this.due=Math.min(24,this.due+e*i*this.share/(iT*1.35));this.due>=1;this.due--)this.splash(t.position,r.uTime.value,i);this.spots.needsUpdate=!0}}dispose(){for(let{geometry:e,material:t}of[this.drops,this.splashes])e.dispose(),t.dispose();this.root.removeFromParent()}splash(e,t,n){let r=this.next=(this.next+1)%n,i=Math.random()*Math.PI*2,a=aT*Math.sqrt(Math.random()),o=e.x+Math.cos(i)*a+this.ahead.x*aT*.7,s=e.z+Math.sin(i)*a+this.ahead.z*aT*.7,c=this.isOpen(o,s)?this.world.ground(o,e.y+.4,s,6)?.y:void 0;c===void 0?this.spots.setXYZW(r,0,-1e3,0,-100):this.spots.setXYZW(r,o,c+.012,s,t)}lightning(e){let t=this.uniforms.uTime.value;this.share>.7&&(this.storm-=e),this.storm<=0&&(this.storm=14+Math.random()*24,this.struck=t,this.onLightning?.(500+Math.random()*1500));let n=t-this.struck,r=(e,t,r)=>r*Math.exp(-(((n-e)/t)**2));this.flash=this.calm||n>1.2?0:(r(.05,.035,1)+r(.19,.05,.55)+r(.42,.11,.35))*this.share}mesh(e,t,n,r,i,a,o){let s=new h,c=new M().setIndex(t);s.setIndex(c.index),s.setAttribute(`position`,e),s.setAttribute(n,r);let l=new gt({name:`rain-${n}`,uniforms:this.uniforms,vertexShader:i,fragmentShader:a,transparent:!0,depthWrite:!1,side:2,fog:!1,toneMapped:!1,blending:n===`aSeed`?1:2}),u=new m(s,l);return u.frustumCulled=!1,u.renderOrder=o,this.root.add(u),u}},dT=6,fT=9.81,pT=[14,40],mT=5.5,hT=40,gT=class{doing=`gone`;x=0;y=0;z=0;yaw=0;peck=0;open=0;beat=0;pitch=0;wait=0;alarm=1/0;nerve;vx=0;vy=0;vz=0;floor=0;pecks=0;target={x:0,y:0,z:0};flown=0;landing=!1;constructor(e){this.nerve=2.3+e()*1.5}},_T=class{yard;random;birds;wait=3;home={x:0,y:0,z:0};constructor(e,t,n=dT){this.yard=e,this.random=t,this.birds=Array.from({length:n},()=>new gT(t))}get settled(){return this.birds.some(e=>e.doing!==`gone`)}move(e,t,n,r){if(!this.settled){this.wait-=e,this.wait<=0&&r&&this.arrive(t,n);return}let i=Math.hypot(this.home.x-t.x,this.home.z-t.z)>hT;for(let a of this.birds)a.doing!==`gone`&&(i&&a.doing!==`fly`&&(a.doing=`gone`),a.doing===`fly`?this.fly(a,e):this.forage(a,e,t,n,r));this.settled||(this.wait=pT[0]+this.random()*(pT[1]-pT[0]))}arrive(e,t){this.wait=1.5;let{random:n,yard:r}=this,i=n()*Math.PI*2,a=mT+n()*9.5,[o,s]=[e.x+Math.sin(i)*a,e.z+Math.cos(i)*a],c=r.ground(o,s,e.y);if(c===null||t.some(e=>Math.hypot(e.x-o,e.z-s)<5))return;Object.assign(this.home,{x:o,y:c,z:s});let l=this.tree(o,s,45),u=0;for(let e of this.birds){let[t,i]=[n()*Math.PI*2,.3+n()*1.5],[a,d]=[o+Math.sin(t)*i,s+Math.cos(t)*i],f=r.ground(a,d,c);f===null||Math.abs(f-c)>.4||n()<.2||(Object.assign(e,{doing:`fly`,landing:!0,flown:-u,x:l.x+n()*2,y:l.y+n(),z:l.z+n()*2,vx:0,vy:0,vz:0,floor:f,alarm:1/0}),e.target={x:a,y:f,z:d},u+=.15+n()*.7)}}tree(e,t,n){let r=null,i=1/0;for(let[a,o,s]of this.yard.crowns){let c=Math.hypot(a-e,s-t),l=c*(.7+this.random()*.6);c<9||c>n||l>=i||(i=l,r={x:a,y:o,z:s})}if(r)return r;let a=this.random()*Math.PI*2;return{x:e+Math.sin(a)*45,y:this.home.y+14,z:t+Math.cos(a)*45}}forage(e,t,n,r,i){if(e.alarm===1/0&&(!i||vT(e,n,e.nerve)||r.some(t=>vT(e,t,e.nerve)))){e.alarm=0;for(let t of this.birds)t!==e&&t.alarm===1/0&&(t.alarm=.06+this.random()*.5)}if(e.alarm-=t,e.alarm<=0)return this.leave(e,n);if(e.doing===`hop`){e.vy-=fT*t,e.x+=e.vx*t,e.z+=e.vz*t,e.y+=e.vy*t,e.y<=e.floor&&e.vy<0&&(e.y=e.floor,e.doing=`stand`,e.wait=this.random()<.55?.05+this.random()*.12:.4+this.random()*1.4),e.pitch=yT(-e.vy*.25,-.3,.3);return}if(e.pitch*=Math.max(0,1-t*12),e.open*=Math.max(0,1-t*14),e.pecks>0){e.peck+=t*9,e.peck>=2&&(e.pecks--,e.peck=0,e.wait=e.pecks>0?0:.2+this.random()*.9);return}if(e.wait-=t,e.wait>0)return;let a=this.random();if(a<.34){e.pecks=1+Math.floor(this.random()*4);return}let o=Math.atan2(this.home.x-e.x,this.home.z-e.z);if(e.yaw=Math.hypot(this.home.x-e.x,this.home.z-e.z)>2.2?o+this.random()-.5:e.yaw+(this.random()-.5)*(a<.6?2.4:.7),a<.5){e.wait=.25+this.random()*1.1;return}let s=.07+this.random()*.1,c=.75+this.random()*.3,l=2*c/fT,[u,d]=[e.x+Math.sin(e.yaw)*s,e.z+Math.cos(e.yaw)*s],f=this.yard.ground(u,d,e.y);f===null||Math.abs(f-e.y)>.06?(e.yaw+=Math.PI,e.wait=.2):Object.assign(e,{doing:`hop`,floor:f,vx:Math.sin(e.yaw)*s/l,vz:Math.cos(e.yaw)*s/l,vy:c})}leave(e,t){e.doing=`fly`,e.landing=!1,e.flown=0,e.peck=e.pecks=0;let n=this.tree(e.x+(e.x-t.x)*2,e.z+(e.z-t.z)*2,60);e.target={x:n.x+this.random()*3-1.5,y:n.y+this.random()*1.5,z:n.z+this.random()*3-1.5};let r=Math.hypot(e.target.x-e.x,e.target.z-e.z)||1;e.vx=(e.target.x-e.x)/r*1.2,e.vz=(e.target.z-e.z)/r*1.2,e.vy=2.4}fly(e,t){if(e.flown+=t,e.flown<0)return;let[n,r,i]=[e.target.x-e.x,e.target.y-e.y,e.target.z-e.z],a=Math.hypot(n,i),o=Math.hypot(a,r);if(o<(e.landing?.12:1.2)||e.flown>14){if(!e.landing||e.flown>14){e.doing=`gone`;return}Object.assign(e,{doing:`stand`,x:e.target.x,y:e.target.y,z:e.target.z,wait:.3+this.random()*.8,alarm:1/0,landing:!1});return}let s=e.landing?yT(o*1.6,.7,7.5):Math.min(8,2.5+e.flown*6),c=e.landing?r+Math.min(1.2,a*.22):r+Math.min(a,6)*.25,l=Math.hypot(a,c)||1,u=Math.min(1,t*(e.landing?6:5));e.vx+=(n/l*s-e.vx)*u,e.vy+=(c/l*s-e.vy)*u,e.vz+=(i/l*s-e.vz)*u,e.x+=e.vx*t,e.y=Math.max(e.y+e.vy*t,e.landing?e.target.y:e.floor),e.z+=e.vz*t,e.yaw=Math.atan2(e.vx,e.vz);let d=e.flown<.7||o<2.5||(e.flown*2.6+e.nerve*3)%1<.72;e.open+=((d?1:.15)-e.open)*Math.min(1,t*22),e.beat+=t*(d?95:0),e.pitch=e.landing&&o<1.5?-.7:yT(-e.vy*.09,-.6,.25)}},vT=(e,t,n)=>Math.abs(t.x-e.x)<n&&Math.abs(t.z-e.z)<n&&Math.abs(t.y-e.y)<3&&Math.hypot(t.x-e.x,t.z-e.z)<n,yT=(e,t,n)=>Math.min(n,Math.max(t,e)),bT=0,xT=1,ST=2,CT=class{position=[];spread=[];color=[];part=[];index=[];point(e,t,n,r=e){return this.position.push(...e),this.spread.push(...r),this.color.push(t.r,t.g,t.b),this.part.push(n),this.part.length-1}hull(e,t,n,r=10){let i=this.part.length;e.forEach(([i,a,o,s],c)=>{for(let l=0;l<r;l++){let u=l/r*Math.PI*2,[d,f]=[Math.sin(u),Math.cos(u)];this.point([d*o,a+f*s,i],n(c/(e.length-1),f,d),t)}});for(let t=0;t+1<e.length;t++)for(let e=0;e<r;e++){let[n,a]=[i+t*r+e,i+t*r+(e+1)%r];this.index.push(n,n+r,a,a,n+r,a+r)}}geometry(){let e=new M;return e.setAttribute(`position`,new N(new Float32Array(this.position),3)),e.setAttribute(`color`,new N(new Float32Array(this.color),3)),e.setAttribute(`aSpread`,new N(new Float32Array(this.spread),3)),e.setAttribute(`aPart`,new N(new Float32Array(this.part),1)),e.setIndex(this.index),e.computeVertexNormals(),e}},wT=`#include <begin_vertex>
{
  float beat = aPose.y;
  if ( aPart > 1.5 ) {
    // The wing turns about the bird's long axis at the shoulder, and its hand lags behind the arm.
    vec3 wing = aSpread;
    float out1 = max( abs( wing.x ) - 0.012, 0.0 );
    float lift = 0.95 * sin( beat ) * out1 + 5.0 * out1 * out1 * sin( beat - 1.0 );
    wing.y += lift;
    wing.x *= 1.0 - 0.28 * abs( sin( beat ) );
    transformed = mix( transformed, wing, aPose.x );
  } else {
    // In the air the legs are drawn up.
    if ( transformed.y < 0.026 ) transformed = mix( transformed, vec3( transformed.x, 0.027, transformed.z - 0.02 ), aPose.x );
    // Down to the ground the whole bird tips over about its hips.
    float down = aPose.z * ( aPart > 0.5 ? 1.0 : smoothstep( 0.028, 0.036, transformed.y ) );
    vec2 hip = vec2( 0.034, -0.004 );
    float turn = down * ( aPart > 0.5 ? 1.02 : 0.80 );
    vec2 q = transformed.yz - hip;
    transformed.yz = hip + vec2( q.x * cos( turn ) - q.y * sin( turn ), q.x * sin( turn ) + q.y * cos( turn ) );
  }
}`,TT=class{root=new b;flock;sparrows;pose;swifts;middle=new E(NaN,0,0);m=new u;q=new P;e=new ye(0,0,0,`YXZ`);p=new E;s=new E;clock=0;constructor(e,t){this.root.name=`birds`,this.flock=new _T(e,t);let n=function(){let e=new CT,t=(e,t,n)=>new F(e,t,n),[n,r,i,a,o,s,c,l]=[t(.42,.37,.3),t(.33,.28,.22),t(.135,.078,.04),t(.04,.027,.018),t(.092,.036,.019),t(.5,.47,.42),t(.018,.016,.015),t(.03,.028,.028)];e.hull([[-.04,.043,.0045,.0045],[-.03,.041,.013,.012],[-.014,.04,.0205,.0195],[.004,.043,.0225,.0225],[.018,.049,.0195,.0205],[.029,.057,.0145,.0155],[.035,.062,.01,.011]],bT,(e,t,o)=>t>.3?Math.abs(o)>.35&&Math.abs(o)<.7?a:i:t>-.45?r:n),e.hull([[.02,.066,.009,.01],[.025,.069,.0135,.0135],[.034,.071,.0145,.0145],[.043,.0705,.0115,.0115],[.049,.069,.0055,.006]],xT,(e,t,n)=>t>.35?o:t<-.55&&e>.4||Math.abs(n)>.9&&e>.35&&e<.6?c:s),e.hull([[.0475,.0688,.0042,.0042],[.054,.0675,.0024,.0022],[.0595,.0665,3e-4,3e-4]],xT,()=>l,6);let u=(t,n,r)=>e.point([t,r,n],a,bT),[d,f,p,m,h]=[u(-.0065,-.034,.043),u(.0065,-.034,.043),u(.0115,-.088,.036),u(0,-.083,.037),u(-.0115,-.088,.036)];e.index.push(d,f,m,f,p,m,d,m,h,m,f,d,m,p,f,h,m,d);for(let t of[-.0085,.0085]){e.hull([[.004,.024,.0013,.0013],[.001,.012,9e-4,9e-4],[.008,.0015,9e-4,9e-4],[.014,8e-4,5e-4,5e-4]].map(([e,t,n,r])=>[e,t,n,r]),bT,()=>l,3);for(let n=e.part.length-12;n<e.part.length;n++)e.position[n*3]+=t,e.spread[n*3]+=t}let g=t(.27,.21,.15);for(let t of[-1,1]){let n=[[[.0165,.06,.018],[.0225,.047,.017],[.019,.036,.01]],[[.015,.06,.002],[.0238,.046,0],[.0205,.034,-.006]],[[.011,.056,-.02],[.02,.045,-.024],[.0165,.036,-.026]],[[.0035,.048,-.05],[.007,.044,-.054],[.006,.041,-.052]]],r=[[[.012,.056,.024],[.012,.055,.002],[.012,.053,-.028]],[[.045,.058,.032],[.045,.057,.006],[.045,.054,-.03]],[[.078,.058,.02],[.078,.057,-.004],[.078,.054,-.032]],[[.108,.057,-.012],[.106,.056,-.022],[.102,.054,-.032]]],o=e.part.length;n.forEach((n,o)=>n.forEach((n,s)=>{let c=r[o][s];e.point([n[0]*t,n[1],n[2]],o===1&&s<2?g:s===1?a:i,ST,[c[0]*t,c[1],c[2]])}));for(let n=0;n<3;n++)for(let r=0;r<2;r++){let i=o+n*3+r,a=[i,i+3,i+1,i+1,i+3,i+4];e.index.push(...t>0?a.reverse():a)}}return e.geometry()}();this.pose=new f(new Float32Array(18),3).setUsage(v),n.setAttribute(`aPose`,this.pose);let r=new A({name:`sparrow`,vertexColors:!0,roughness:.85,side:2});r.onBeforeCompile=e=>{e.vertexShader=`attribute vec3 aSpread;
attribute vec3 aPose;
attribute float aPart;
${e.vertexShader.replace(`#include <begin_vertex>`,wT)}`},r.customProgramCacheKey=()=>`sparrow`,this.sparrows=new S(n,r,dT),this.sparrows.name=`sparrows`,this.sparrows.receiveShadow=!0,this.swifts=new S(function(){let e=[[0,.045],[.02,.034],[.07,.024],[.125,-.03],[.075,-.004],[.018,-.01],[.014,-.055],[0,-.046]],t=[],n=[];for(let r of[1,-1]){let i=t.length/3;for(let[n,i]of e)t.push(n*r,.04*n*n*8,i);for(let[e,t,r]of[[0,1,7],[1,5,7],[1,2,5],[2,4,5],[2,3,4],[5,6,7]])n.push(i+e,i+t,i+r)}return new M().setAttribute(`position`,new N(new Float32Array(t),3)).setIndex(n)}(),new nt({name:`swift`,color:1776671,side:2}),ET),this.swifts.name=`swiftlets`;for(let e of[this.sparrows,this.swifts])e.instanceMatrix.setUsage(v),e.frustumCulled=!1,e.visible=!1,this.root.add(e)}get standing(){return this.sparrows}update(e,t,n,r,i){this.clock+=e,this.flock.move(Math.min(e,.05),t,r,i);let a=0;for(let e of this.flock.birds)e.doing===`gone`||e.flown<0||Math.hypot(e.x-n.x,e.y-n.y,e.z-n.z)>50||(this.q.setFromEuler(this.e.set(e.pitch,e.yaw,0)),this.sparrows.setMatrixAt(a,this.m.compose(this.p.set(e.x,e.y,e.z),this.q,this.s.setScalar(1))),this.pose.setXYZ(a++,e.open,e.beat,1-Math.abs(1-e.peck)));this.sparrows.count=a,this.sparrows.visible=a>0,a>0&&(this.sparrows.instanceMatrix.needsUpdate=this.pose.needsUpdate=!0),this.hunt(n,i)}hunt(e,t){if(this.swifts.visible=t,t){this.middle.distanceTo(e)<110||this.middle.copy(e);for(let e=0;e<ET;e++){this.swiftAt(e,this.clock,this.p);let{x:t,y:n,z:r}=this.p;this.swiftAt(e,this.clock+.12,this.p);let[i,a,o]=[this.p.x-t,this.p.y-n,this.p.z-r];this.swiftAt(e,this.clock+.24,this.p);let s=Math.atan2(this.p.x-t-i,this.p.z-r-o)-Math.atan2(i,o),c=yT(Math.atan2(Math.sin(s),Math.cos(s))*-4.5,-1.1,1.1),l=Math.sin(this.clock*.9+e*2.1)>.1?Math.sin(this.clock*48+e):.12;this.q.setFromEuler(this.e.set(-Math.atan2(a,Math.hypot(i,o)),Math.atan2(i,o),c)),this.swifts.setMatrixAt(e,this.m.compose(this.p.set(t,n,r),this.q,this.s.set(1-.35*Math.abs(l),1+3*l,1)))}this.swifts.instanceMatrix.needsUpdate=!0}}swiftAt(e,t,n){let r=t*(.16+.017*e)+e*2.4,i=26+7*(e*5%4);n.set(this.middle.x+18*Math.cos(e*1.9)+i*Math.sin(r)+9*Math.sin(r*2.7+e),Math.max(this.middle.y,0)+17+e%4*4+4.5*Math.sin(r*1.7+e*1.3)+1.5*Math.sin(r*4.1),this.middle.z+18*Math.sin(e*1.9)+i*Math.cos(r*1.13+e)+8*Math.cos(r*3.1))}dispose(){for(let e of[this.sparrows,this.swifts])e.geometry.dispose(),e.material.dispose(),e.dispose()}},ET=5,eE=9,tE=24,nE=class{crowns;ground;random;leaves=Array.from({length:eE},()=>({x:0,y:0,z:0,floor:0,turn:0,own:0,age:-1,rest:0,size:1}));wait=2;constructor(e,t,n){this.crowns=e,this.ground=t,this.random=n}move(e,t,n,r=1){this.wait-=e,this.wait<=0&&(this.wait=.5+this.random(),this.tear(t,n,r));for(let t of this.leaves){if(t.age<0)continue;if(t.rest>0){t.rest+=e,t.rest>20&&(t.age=-1);continue}t.age+=e;let i=ra(t.x,t.z,n)*r,a=t.age*(2.1+t.own)+t.own*9,o=Math.cos(a)*.75,s=.55+.75*Math.abs(Math.cos(a))-.35*i;t.x+=(ia[0]*i*2.2+Math.cos(t.turn)*o)*e,t.z+=(ia[1]*i*2.2+Math.sin(t.turn)*o)*e,t.y-=Math.max(s,.15)*Math.min(1,t.age*1.5)*e,t.y>t.floor+.012||(t.y=t.floor+.012,t.rest=.001)}}tear(e,t,n){let r=this.leaves.find(e=>e.age<0);if(!r||this.crowns.length===0)return;let[i,a,o]=this.crowns[Math.floor(this.random()*this.crowns.length)],s=Math.hypot(i-e.x,o-e.z)<tE?[i,a,o]:this.nearby(e);if(!s||this.random()>(ra(s[0],s[2],t)*n-.35)*1.1)return;let[c,l]=[this.random()*Math.PI*2,.6+this.random()*1.6],[u,d]=[s[0]+Math.cos(c)*l,s[2]+Math.sin(c)*l],f=this.ground(u,d,e.y);f!==null&&Object.assign(r,{x:u,z:d,y:Math.max(s[1]-1+this.random(),f+1.8),floor:f,turn:this.random()*6.28,own:this.random(),age:0,rest:0,size:.05+this.random()*.045})}nearby(e){let t=Math.floor(this.random()*this.crowns.length);for(let n=0;n<this.crowns.length;n++){let r=this.crowns[(t+n)%this.crowns.length];if(Math.hypot(r[0]-e.x,r[2]-e.z)<tE)return r}return null}},rE=[new F(.36,.22,.05),new F(.22,.12,.045),new F(.13,.155,.035)],iE=class{fall;mesh;m=new u;q=new P;e=new ye;p=new E;s=new E;constructor(e){this.fall=e;let t=new M;t.setAttribute(`position`,new N(new Float32Array([0,0,-.5,-.21,.07,-.1,.21,.07,-.1,0,0,.02,-.14,.06,.25,.14,.06,.25,0,.08,.5]),3)),t.setIndex([0,1,3,0,3,2,1,4,3,2,3,5,4,6,3,3,6,5]),t.computeVertexNormals(),this.mesh=new S(t,new A({name:`falling_leaf`,roughness:.8,side:2}),eE),this.mesh.name=`falling-leaves`,this.mesh.instanceMatrix.setUsage(v),this.mesh.frustumCulled=!1,this.mesh.visible=!1,this.mesh.receiveShadow=!0;for(let e=0;e<eE;e++)this.mesh.setColorAt(e,rE[e%rE.length])}update(e,t,n,r){this.fall.move(e,t,n,r);let i=!1;this.fall.leaves.forEach((e,t)=>{let{age:n,own:r,rest:a,size:o,turn:s}=e;n>=0&&(i=!0);let c=n*(2.1+r)+r*9,l=a>0?Math.max(0,1-a*6):1;this.q.setFromEuler(this.e.set(l*(.9*Math.sin(c)+.3),s+n*(r-.5)*3,l*.7*Math.sin(c*.7+r*5)));let u=n<0?0:Math.min(1,n*4)*Math.min(1,Math.max(0,20-a)/2);this.mesh.setMatrixAt(t,this.m.compose(this.p.set(e.x,e.y,e.z),this.q,this.s.setScalar(o*u)))}),this.mesh.visible=i,i&&(this.mesh.instanceMatrix.needsUpdate=!0)}dispose(){this.mesh.geometry.dispose(),this.mesh.material.dispose(),this.mesh.dispose()}},aE=11,oE=class{points;lamps=Array.from({length:3},()=>new c(0,-1e4,0,0));constructor(e){let t=new M;t.setAttribute(`position`,new N(new Float32Array(99),3)),t.setAttribute(`aSeed`,new N(Float32Array.from({length:132},e),4)),t.setAttribute(`aLamp`,new N(Float32Array.from({length:33},(e,t)=>Math.floor(t/aE)),1));let n=new gt({name:`insects`,transparent:!0,depthWrite:!1,blending:2,uniforms:{uTime:{value:0},uLamps:{value:this.lamps},uPixel:{value:1e3}},vertexShader:`
attribute vec4 aSeed;
attribute float aLamp;
uniform float uTime, uPixel;
uniform vec4 uLamps[ 3 ];
varying float vShine;
void main() {
  vec4 lamp = uLamps[ int( aLamp + 0.5 ) ];
  // Uneven loops round the light: a slow one that wanders, and quick dashes on top of it.
  float t = uTime * ( 1.6 + 2.6 * aSeed.x ) * ( aSeed.y > 0.5 ? 1.0 : -1.0 ) + aSeed.z * 6.283;
  float wide = 0.14 + 0.55 * aSeed.w * ( 0.7 + 0.3 * sin( uTime * 0.7 + aSeed.x * 20.0 ) );
  vec3 at = wide * vec3( cos( t ) + 0.35 * sin( t * 2.7 + aSeed.w * 9.0 ), 0.55 * sin( t * 1.31 + aSeed.x * 7.0 ) + 0.25 * sin( t * 3.9 ), sin( t * 1.07 ) + 0.35 * cos( t * 3.1 + aSeed.z * 9.0 ) );
  at.y -= 0.12;
  vec4 seen = viewMatrix * vec4( lamp.xyz + at, 1.0 );
  gl_Position = projectionMatrix * seen;
  float size = ( 0.008 + 0.011 * aSeed.y ) * uPixel * projectionMatrix[ 1 ][ 1 ] / max( - seen.z, 0.1 );
  gl_PointSize = clamp( size * 1.5, 3.8, 11.0 );
  // Wings flash as they beat, and what is smaller than a pixel is fainter instead. A dot is never drawn smaller than four pixels, or the
  // gathering of several frames into one picture would take it for noise.
  vShine = lamp.w * min( size * size * 0.25, 1.0 ) * ( 0.55 + 0.45 * sin( uTime * 41.0 * ( 0.7 + aSeed.x ) ) ) * 0.10 / ( 0.10 + dot( at, at ) );
}`,fragmentShader:`
varying float vShine;
void main() {
  float r = length( gl_PointCoord - 0.5 );
  gl_FragColor = vec4( vec3( 1.0, 0.88, 0.66 ) * vShine * ( 1.0 - smoothstep( 0.22, 0.5, r ) ), 1.0 );
}`});this.points=new tt(t,n),this.points.name=`insects`,this.points.frustumCulled=!1,this.points.visible=!1}update(e,t,n,r){let i=0;if(t>.3)for(let{x:e,y:r,z:a}of n)i<3&&this.lamps[i++].set(e,r,a,t*14);for(this.points.visible=i>0;i<3;i++)this.lamps[i].set(0,-1e4,0,0);this.points.material.uniforms.uTime.value=e%3600,this.points.material.uniforms.uPixel.value=r/2}dispose(){this.points.geometry.dispose(),this.points.material.dispose()}},sE=class{root=new b;birds;leaves;insects;others=[];clock=0;lit=[];look=0;constructor(e,t,n){this.root.name=`small-life`;let r=vv(t),i=tv(23),a=(t,n,r)=>{let i=e.ground(t,r+1.1,n,4);return i&&i.normalY>.965?i.y:null};this.birds=new TT({ground:a,crowns:r},i),this.leaves=new iE(new nE(r,a,i)),this.insects=new oE(i),n(this.birds.standing),n(this.leaves.mesh),this.root.add(this.birds.root,this.leaves.mesh,this.insects.points)}update(e,{camera:t,visitor:n,people:r,vehicles:i,lamps:a,night:o,rain:s,indoors:c,pixels:l}){let u=na.uWindStrength.value;if(this.root.visible=u>0&&n.y>-40,!this.root.visible)return;this.clock+=e;let{others:d}=this;d.length=0;for(let{position:e}of r)Math.abs(e.x-n.x)<30&&Math.abs(e.z-n.z)<30&&d.push(e);for(let e of i)Math.abs(e.x-n.x)<30&&Math.abs(e.z-n.z)<30&&d.push(e);this.birds.update(e,n,t.position,d,!c&&o<.4&&s<.2),this.leaves.update(e,n,na.uWindTime.value,u),this.look-=e,o>0&&this.look<=0&&(this.look=.7,this.lit=a(n,3)),this.insects.update(this.clock,c||s>.3?0:o,this.lit,l)}get flock(){return this.root.visible?this.birds.flock.birds.find(e=>e.doing===`stand`||e.doing===`hop`)??null:null}get takeOff(){return this.root.visible?this.birds.flock.birds.find(e=>e.doing===`fly`&&!e.landing&&e.flown<=.05)??null:null}dispose(){this.birds.dispose(),this.leaves.dispose(),this.insects.dispose(),this.root.removeFromParent()}},cE=50,lE=.1,uE=2.3,dE=1.1,fE=[`morning`,`golden`,`night`],pE=e=>typeof e==`boolean`,mE=e=>typeof e==`number`&&e>=0&&e<=1,hE=e=>typeof e?.chip==`string`&&typeof e.tuning==`object`&&e.tuning!==null,gE=class{uiRoot;assets;mode=`start`;paused=!1;complete=!1;packed=!1;mover;pipeline;camera=new x(cE,1,.15,1600);environment;campus;tour;npcs;events;still;fps=0;scene=new ht;ui;input;joystick;follow;stage;discovery;spawn;reducedMotion=window.matchMedia(`(prefers-reduced-motion: reduce)`);coarse=window.matchMedia(`(pointer: coarse)`);abort=new AbortController;character;crowd=[];hair=null;closeFaces;walkers=new Set;warmer;disposed=!1;characterId;quality;ground=Cg.ground??fg(`ground`,`dry`,hg(`dry`,`wet`,`rain`));rain;openSky=function(){let e=1024,t=null,n=()=>{let t=Q.uBakeGround.value?.image;if(!t)return null;let n=document.createElement(`canvas`);n.width=n.height=e;let r=n.getContext(`2d`,{willReadFrequently:!0});if(!r)return null;r.drawImage(t,0,0,e,e);let{data:i}=r.getImageData(0,0,e,e),a=Q.uBakeOpen.value,o=Q.uBakeScale.value/(65025*(a.r+a.g+a.b));return Uint8Array.from({length:e*e},(e,t)=>+((i[t*4]**2+i[t*4+1]**2+i[t*4+2]**2)*o>.27))};return(r,i)=>{if(!(t??=n()))return!0;let{x:a,y:o,z:s,w:c}=Q.uBakeBounds.value,l=Math.floor((r-a)/(s-a)*e),u=Math.floor((i-o)/(c-o)*e);return l<0||u<0||l>=e||u>=e||t[u*e+l]===1}}();wet=0;traffic=null;smallLife;foot=new E;lampsAround=(e,t)=>this.campus.lights.around(e,t);sound;soundOn=fg(`sound`,!0,pE);volume=fg(`volume`,.6,mE);musicOn=fg(`music`,!0,pE);musicVolume=fg(`music-volume`,.4,mE);muted=!1;cover=null;wantedTime=null;arriving=!1;auto;applied=null;endings=new u1;stats=null;showSpeed=Cg.stats||fg(`speed`,!1,pE);flight=null;handover=null;shift={x:0,y:0};glance={yaw:0,pitch:0,pan:0,own:!1};stills;currentStop=null;currentPortal=null;stageDistance=0;stageReach=0;stageYaw=0;walked=0;hudTimer=0;clock=0;roof=null;lastFrame=0;focus=new E;chest=new E;ahead=new E;constructor(e,t,n){this.uiRoot=t,this.assets=n;let{data:r}=n,i=e.domElement;this.pipeline=new r4(e,this.scene,this.camera),this.pipeline.calm(this.reducedMotion.matches),this.campus=new EC(n,Math.min(8,e.capabilities.getMaxAnisotropy())),this.scene.add(this.campus.root),this.spawn=new E(...r.spawn.position),this.mover=new vi(this.campus.collision,this.spawn,()=>this.ui.hud.say(`Back on solid ground`)),this.spawn.copy(this.mover.position),this.follow=new ug(this.camera,this.campus.collision),this.environment=new hw(e,this.scene,n.skies,Math.min(this.spawn.y,0)-6),this.environment.setTime(wg(),!0),this.closeFaces=new gh(n.fineFace,e=>this.warmer.warm(new Z,Object.values(e)),G()?2:4,T_()?512:1024),this.npcs=new oh(this.campus.collision,e=>n.light.stand(e,!0)),this.scene.add(this.npcs.root),this.events=new nm(r.events,e=>n.light.stand(e,!0),n.props.scene.getObjectByName(`volleyball`)??null),this.scene.add(this.events.root);for(let e of n.people)this.crowd.push(e),this.events.add(e);for(let[e,t]of this.missing(r.crowd.length===0))this.npcs.add([t],()=>this.person(t),e);this.warmer=new d4(e,this.camera,this.scene),this.rain=new uT(this.campus.collision,this.openSky),this.rain.calm=this.reducedMotion.matches,this.rain.onLightning=e=>this.sound.thunder(e),this.rain.target=this.rain.share=+(this.ground===`rain`),this.wet=this.ground===`dry`?0:1,this.scene.add(this.rain.root),this.smallLife=new sE(this.campus.collision,r.instances,e=>n.light.stand(e)),this.sound=new py(n.base,r),this.campus.onFittings=e=>this.sound.setFittings(e),this.applySound(),this.characterId=fg(`character`,`student_f`,hg(`student_f`,`student_m`)),this.stage=new yh(n.characters,this.spawn,r.spawn.yaw,this.campus.collision,this.characterId),this.scene.add(this.stage.root);for(let e of Object.values(this.stage.characters))e.eachMesh(e=>n.light.stand(e));this.character=this.stage.characters[this.characterId],this.still=new s4(n.base),this.scene.add(this.still.mesh),this.discovery=new gg(r.stops),this.tour=new _4(r.stops,{onTravel:()=>this.travelTour(),onChange:()=>this.showTourPanel(),onEnd:()=>this.exitTour()}),this.input=new b1(i,e=>this.act(e),()=>this.dialogOpen),this.input.runToggle=fg(`run`,!1,pE),this.input.pointerLock=fg(`lock`,!1,pE),this.joystick=new n0(this.input.stick),this.stills=fg(`stills`,!0,pE),this.ui=this.createUi(t),this.ui.hud.setTime(this.environment.time),this.ui.hud.setRun(this.input.runToggle),this.ui.hud.setSound(this.audible);let a=e4(e),o=G(),s=o&&this.endings.broken>0;this.quality=Cg.quality??(s?`auto`:fg(`quality`,`auto`,hg(`auto`,`low`,`medium`,`high`)));let c=window.devicePixelRatio>=o_?i_:a_,l=S_({gpu:a,touch:this.coarse.matches,strong:function(e){return e.getContext().getExtension(`WEBGL_compressed_texture_astc`)?.getSupportedProfiles?.().includes(`hdr`)??!1}(e)&&!s},c),u=fg(`found`,null,hE);this.auto=new C_(u?.chip===a&&!s&&c.some(e=>s_(e,u.tuning))?u.tuning:l,s?`careful`:o?`small`:`large`,c),this.setStats(this.showSpeed),this.applyQuality(),w_()&&this.openSky(0,0),this.listen(i),this.resize()}get tuning(){return this.quality===`auto`?this.auto.tuning:{level:this.quality,scale:1}}get settings(){return t_(this.tuning,G())}get discovered(){return[...this.discovery.found]}get dialogOpen(){return this.ui.map.isOpen||this.ui.settings.isOpen||this.ui.help.isOpen||(this.ui.film?.isOpen??!1)}get cameraDistance(){return this.follow.distance}async warmUp(){this.enterStart(),this.advance(1/60),await Promise.race([Ci.hurry(this.warmer.warm(this.scene)),new Promise(e=>window.setTimeout(e,6e3))]),this.draw()}async resume(){let e=function(){try{let e=JSON.parse(sessionStorage.getItem(pg)??`null`);return sessionStorage.removeItem(pg),Array.isArray(e)&&e.length===4&&e.every(Number.isFinite)?e:null}catch{return null}}();e&&(this.enterWalk(),this.teleport(...e),await this.placeReady())}async loadRest(){this.arriving=!0,this.sound.prepare();try{if(await bg(this.stepsToCome().map(e=>({...e,failed:t=>this.missed(e,t)})),()=>this.disposed),this.disposed)return;this.complete=!0,this.prepareNext()}finally{this.arriving=!1,this.auto.hold()}await this.assets.settle(this.scene),this.disposed||this.assets.finish(),this.packed=!0}missed(e,t){e.failed(t),t instanceof H&&t.outdated&&(this.mode===`start`?p1():this.ui.hud.say(`There is a new version of this page. Load it again to see all of the campus.`))}warm=async(e,t=[])=>{await this.warmer.warm(e,t),this.auto.hold()};stepsToCome(){let{data:e}=this.assets,{crowd:t,later:n,traffic:r}=e,i=this.assets.refine({nearPictures:0,materials:-2,light:3,skies:6,pictures:8,close:9,hair:-2.5,squeeze:.5},{...this.campus.arrivals(this.warm),hair:e=>this.groom(e)},()=>Ci.next());return t.forEach((e,n)=>n>=this.assets.people.length&&i.push(this.people(e,n,n===t.length-1))),e.light&&i.push(this.campus.wear(()=>-3),this.campus.lampLight(()=>1),this.campus.roomLight(()=>.5),this.campus.smallThings(()=>4.5,this.warm)),this.assets.tall.forEach(e=>i.push(this.campus.part(e,()=>-1,this.warm))),n.forEach((e,t)=>i.push(this.campus.part(e,()=>4+this.partRank(e.model,t),this.warm))),r&&i.push(this.roads(r)),i.push(_g({rank:()=>5.6,load:async()=>void 0,use:async()=>{await this.warm(this.smallLife.root),this.disposed||this.scene.add(this.smallLife.root)},failed:()=>void 0})),this.assets.rooms.length>0&&i.push(_g({rank:()=>7,load:async()=>this.campus.loadRooms(this.warm),use:()=>void 0,failed:()=>void 0})),i}partRank(e,t){let n=this.assets.boxOf(e);if(!n)return t/100;let[r,i,a,o]=n;if(a-r>500)return 1.1+t/100;let{x:s,z:c}=this.mode===`tour`?this.camera.position:this.mover.position;return Math.min(1,Math.hypot(Math.max(r-s,0,s-a),Math.max(i-c,0,c-o))/1e3)}placeReady(){let{y:e}=this.mode===`tour`?this.camera.position:this.mover.position,t=e<-40?this.campus.loadRooms(this.warm):null;return t&&Ci.hurry(t)}roads(e){return _g({rank:()=>5.5,load:()=>this.assets.loadPart({model:e.model,maps:[]}),use:async({scene:t})=>{await Ci.run(Ec(e,t));let n=new sc(e,t,e=>this.assets.light.stand(e),this.coarse.matches?.6:1);if(w_()&&a1(n.root),n.detail=this.settings.propDetail,n.update(0,this.camera,0,null),await this.warm(n.root),this.disposed)return n.dispose();this.scene.add(n.root),this.traffic=n},failed:e=>console.warn(`The roads stay empty.`,e)})}async groom(e){this.hair=e;let{light:t}=this.assets;for(let n of Object.values(this.stage.characters)){let r=n.groom(e,e=>t.stand(e));r&&await this.warm(r)}this.npcs.groom(e),await this.addWaiting(()=>this.events.groom(e))}async addWaiting(e){let{children:t}=this.events.root,n=t.length;e();let r=t.slice(n).map(e=>({mesh:e,mask:e.layers.mask}));for(let{mesh:e}of r)e.layers.set(e.layers.isEnabled(1)?3:2);for(let{mesh:e}of r)await this.warm(e);for(let{mesh:e,mask:t}of r)e.layers.mask=t}people(e,t,n){return _g({rank:()=>4.9+t/100,load:()=>this.assets.loadPeople(e),use:async e=>{this.crowd.push(e),await Ci.run(e.poses().bake),await this.addWaiting(()=>this.events.add(e)),await this.fillCampus(n)},failed:async t=>{console.warn(`${e} did not load, so some people are missing.`,t),n&&await this.fillCampus(!0)}})}async fillCampus(e){for(let[t,n]of this.missing(e)){await Ci.rest();let e=this.person(n);if(await this.warm(e.root),this.disposed)return e.dispose();this.npcs.add([n],()=>e,t)}}*missing(e){for(let[t,n]of this.assets.data.npcs.entries())this.walkers.has(t)||n.with&&!this.walkers.has(n.with.index)||(e||this.crowd.some(e=>e.has(n.model)))&&(this.walkers.add(t),yield[t,n])}person({model:e,tint:t}){let{characters:n,light:r}=this.assets,i=R(t,.02,1),a=this.crowd.find(t=>t.has(e)),o=a?a.create(i,e):n[/(^|_)m/.test(e)?`student_m`:`student_f`].create(i);return o.eachMesh(e=>r.stand(e)),o}photograph(e,t,n){this.camera.clearViewOffset(),this.camera.position.copy(e),this.camera.lookAt(t),this.camera.fov=n,this.camera.updateProjectionMatrix(),this.chest.copy(e),this.focusAhead(e,.6),this.focus.y=e.y-1.6;for(let e=0;e<40;e++)this.updateWorld(.1);this.pipeline.cut();for(let e=0;e<12;e++)this.updateWorld(0),this.draw()}run(){this.lastFrame=performance.now(),this.pipeline.renderer.setAnimationLoop(e=>this.frame(e))}stop(){this.pipeline.renderer.setAnimationLoop(null)}advance(e){this.clock+=e,hr.value=this.clock,function(e,t){na.uWindTime.value=e%ta,na.uWindStrength.value=t}(this.clock,this.reducedMotion.matches?0:1+.4*this.rain.share),this.mode===`start`?this.updateStart(e):this.mode===`walk`?this.updateWalk(e):this.updateTour(e),this.updateShift(e),this.updateWorld(e)}draw(){let{interiors:e}=this.campus,{state:t}=this.environment,n=e.blend;this.pipeline.air={sun:this.environment.sun,mist:this.environment.fog.color,ground:this.focus.y,density:t.mist*(1+.8*this.wet)*(1-.75*n)+7e-4*this.rain.share*(1-n)},this.pipeline.moving={player:this.mode===`walk`?this.mover.position:null,vehicles:this.traffic?.drivers.vehicles??[],people:this.walkersNear()},this.scene.environmentIntensity=ii(t.envIntensity,e.envIntensity,e.blend);let r=1-.24*this.rain.share*(1-n)*(1-t.night);this.pipeline.render(ii(t.exposure*r,e.exposure,e.blend),t.night,this.still.opacity,n)}*around(e){let{position:t}=this.camera,n=this.mode===`start`?Object.values(this.stage.characters):this.mode===`walk`?[this.character]:[];for(let r of n){let{x:n,y:i,z:a}=r.root.position,o=Math.hypot(n-t.x,i+1.5-t.y,a-t.z);r.root.visible&&o<e&&(yield{character:r,range:o})}yield*this.npcs.near(t,e)}walkersNear(){let e=[];for(let{character:t}of this.around(9))t.bones&&e.push(t.bones);return e}*facesNear(){for(let{character:e,range:t}of this.around(7))e.face&&(yield{...e.face,range:t});yield*this.events.faces(this.camera.position,7)}setTime(e,t=!1){if(this.wantedTime=e,e===this.environment.time&&!t)return;let n=this.assets.loadSky(e);n?n.then(()=>{this.wantedTime===e&&!this.disposed&&this.setTime(e,t)},()=>this.ui.hud.say(`This time of day could not be loaded`)):(this.environment.setTime(e,t),W(`time`,e),this.ui.hud.setTime(e),this.auto.hold(),this.showStill())}setGround(e){this.ground=e,W(`ground`,e),this.rain.target=+(e===`rain`),this.auto.hold(),this.showStill()}setQuality(e){this.quality=e,W(`quality`,e),this.applyQuality()}setStats(e){if(this.showSpeed=e,this.stats?.element.remove(),this.stats=null,!e)return;let{renderer:t}=this.pipeline;this.stats=new n3(t,this.scene,e4(t),()=>({tuning:this.tuning,automatic:this.quality===`auto`,loading:this.arriving,size:this.pipeline.size,broken:this.endings.broken,place:`${this.mode} ${this.camera.position.toArray().map(e=>e.toFixed(0)).join(` `)} ${this.environment.time}`})),this.uiRoot.append(this.stats.element)}chooseCharacter(e){this.characterId=e,W(`character`,e),this.stage.choose(e,!0)}teleport(e,t,n,r=this.mover.yaw){this.mover.teleport(new E(e,t,n),r),this.follow.reset(r),this.character.root.rotation.y=r,this.handover=null,this.pipeline.cut()}travelTo(e){this.mode===`tour`?this.tour.go(this.assets.data.stops.indexOf(e)):this.ui.curtain.through(()=>(this.placeAtStop(e),this.auto.hold(),this.placeReady()))}dispose(){this.traffic?.dispose(),this.sound.dispose(),this.disposed=!0,this.stop(),this.abort.abort(),this.input.dispose(),this.npcs.dispose(),this.closeFaces.dispose(),this.events.dispose(),this.stage.dispose(),this.campus.dispose();for(let e of Object.values(this.assets.characters))e.dispose();for(let e of this.crowd)e.dispose();this.hair?.dispose(),this.still.dispose(),this.rain.dispose(),this.smallLife.dispose(),this.environment.dispose(),this.warmer.dispose(),this.pipeline.dispose()}enterStart(){let e=this.mode!==`start`;this.leaveTour(),this.mode=`start`,this.closePanel(),this.ui.hud.show(!1),this.handover=null,this.stage.reset(),this.stage.choose(this.characterId,!1),this.ui.start.show(this.characterId,e),this.input.release()}enterWalk(){let{yaw:e}=this.assets.data.spawn;this.mode=`walk`,this.ui.start.hide(),this.character=this.stage.take(),this.mover.teleport(this.character.root.position,e),this.follow.reset(e),this.handOver(),this.showWalkHud()}enterTour(){this.assets.data.stops.length!==0&&(this.closePanel(),this.mode=`tour`,this.ui.start.hide(),this.character=this.stage.take(),this.character.root.visible=!1,this.handover=null,this.ui.hud.show(!0),this.ui.hud.setTour(!0),this.joystick.reset(),this.tour.start(),this.ui.panel.focusControls())}exitTour(){if(this.mode!==`tour`)return;let{stop:e}=this.tour;this.leaveTour(),this.mode=`walk`,this.ui.panel.hide(),this.placeAtStop(e),this.handOver(),this.showWalkHud()}leaveTour(){this.flight=null,this.still.hide(),this.ui.curtain.cancel(),this.ui.hud.setTour(!1)}showWalkHud(){this.ui.hud.show(!0),this.ui.hud.setTour(!1),this.hudTimer=0,document.getElementById(`view`)?.focus({preventScroll:!0})}placeAtStop(e){let[t,n,r]=e.position,[i,,a]=e.camera.target;this.teleport(t,n,r,ci(i-t,a-r)),this.character.root.visible=!0,this.hudTimer=0}handOver(){this.reducedMotion.matches||(this.handover={position:this.camera.position.clone(),rotation:this.camera.quaternion.clone(),t:0})}frame(e){let t=e-this.lastFrame;if(this.lastFrame=e,t<=0)return;this.fps+=(1e3/t-this.fps)*.1,this.quality===`auto`&&this.auto.sample(t,this.arriving)&&(this.applyQuality(),W(`found`,{chip:e4(this.pipeline.renderer),tuning:this.auto.tuning}));let n=performance.now();this.advance(Math.min(t/1e3,lE)),this.draw(),this.stats?.frame(n,t)}updateStart(e){this.input.takeLook(e),this.stage.update(e);let t=this.freeArea(),n=Math.tan(cE*Math.PI/360),r=uE/(2*n*t.height),i=1.9/(2*n*this.camera.aspect*t.width),a=R(Math.max(r,i),2.6,8)+.35;Math.abs(a-this.stageDistance)>.05&&this.aimStage(a),this.stageEye(this.stageYaw,this.stageReach,this.camera.position),this.camera.lookAt(this.spawn.x,this.spawn.y+.92,this.spawn.z),this.focus.copy(this.spawn),this.chest.copy(this.spawn).setY(this.spawn.y+1)}stageEye(e,t,n){return this.ahead.set(-Math.sin(e),.04,-Math.cos(e)).normalize(),n.set(this.spawn.x,this.spawn.y+1.25,this.spawn.z).addScaledVector(this.ahead,t)}aimStage(e){this.stageDistance=e,this.stageReach=0;let t=new E(this.spawn.x,this.spawn.y+1.25,this.spawn.z);for(let n=0;n<18;n++){let r=this.assets.data.spawn.yaw+Math.ceil(n/2)*(n%2?1:-1)*(Math.PI/9);this.stageEye(r,0,this.chest);let i=Math.min(e,this.campus.collision.distance(t,this.ahead,e+.3)-.3);if(!(i<=this.stageReach+.01)&&(this.stageReach=i,this.stageYaw=r,i>=e-.01))break}this.stage.face(this.stageYaw)}updateWalk(e){let{mover:t,follow:n,character:r}=this,i=this.input.takeLook(e);n.look(i.x,i.y),n.zoomBy(i.zoom);let a=this.input.move(),o=Math.sin(n.yaw),s=Math.cos(n.yaw);t.update(e,o*a.y-s*a.x,s*a.y+o*a.x,a.run),this.events.makeRoom(t.position),this.traffic?.makeRoom(t.position),this.reducedMotion.matches||n.trail(e,t.yaw,t.speed);let{root:c}=r;c.position.set(t.position.x,t.visualY,t.position.z),c.rotation.y=si(c.rotation.y,t.yaw,24,12,e),r.update(e,t.speed),n.update(e,c.position,this.campus.interiors.blend),c.visible=n.distance>sg,this.blendHandover(e),this.walked+=t.speed*e,this.walked>4&&this.ui.hud.hideHint(),this.chest.copy(c.position).setY(c.position.y+1),this.focusAhead(c.position,.4),this.updatePlaces(),this.hudTimer-=e,this.hudTimer<=0&&(this.hudTimer=.08,this.updateHud())}updateTour(e){let t=this.input.takeLook(e);this.tour.travelling?this.flight&&!this.tour.paused&&this.flight.update(e,this.camera)&&(this.flight=null,this.arriveTour()):this.lookAround(e,t.x,t.y),this.dialogOpen||this.tour.update(e),this.ui.panel.setProgress(this.tour.progress),this.chest.copy(this.camera.position),this.focusAhead(this.camera.position,.6)}lookAround(e,t,n){let r=this.glance,i=()=>.09*Math.sin(r.pan*.2);t!==0||n!==0?(r.own||(r.yaw+=i()),r.own=!0,r.yaw-=t,r.pitch=R(r.pitch-n,-1.3,1.3),this.tour.linger(10)):!this.tour.paused&&!this.reducedMotion.matches&&(r.pan+=e);let[a,o,s]=lg(r.pan,0,.45*Math.min(1,r.pan),0);this.camera.rotation.set(r.pitch+a,(r.own?r.yaw:r.yaw+i())+o,s,`YXZ`)}updateWorld(e){let{campus:t,environment:n,camera:r}=this;this.still.update(e,r.position),t.interiors.update(e,this.chest);let{shadowSize:i,shadowRange:a}=this.settings;this.weather(e),n.setShadow(i,this.mode===`tour`?a*1.35:a),n.update(e,this.focus,r.position),this.restShadows(n.center,n.up),n.reach.follow(r,n.right,n.up),t.update(e,this.chest,r,n,n.state.night,n.fog.color,this.mode===`walk`?this.mover.position:null);let o=this.mode===`walk`?this.mover.position:null;this.npcs.update(e,o,r.position,n.reach),this.events.update(e,r,n,o),this.closeFaces.update(e,r,this.pipeline.drawnHeight,()=>this.facesNear()),this.traffic?.update(e,r,n.state.night,o,this.npcs.root.children),this.smallLife.update(e,{camera:r,visitor:this.mode===`walk`?this.mover.position:this.foot.copy(r.position).setY(r.position.y-1.6),people:this.npcs.root.children,vehicles:this.traffic?.drivers.vehicles??[],lamps:this.lampsAround,night:n.state.night,rain:this.rain.share,indoors:t.interiors.current!==null,pixels:this.pipeline.renderer.domElement.height}),this.mode!==`start`&&this.hear(e)}restShadows(e,t){let{shadowMap:n}=this.pipeline.renderer,{map:r}=this.environment.sun.shadow,i=this.camera.position.y<-40&&this.arriving===!1;(!i||this.roof?.map!==r||this.roof.center.distanceTo(e)>1||this.roof.up.distanceTo(t)>.001)&&(n.needsUpdate=!0),n.autoUpdate=!i,i&&n.needsUpdate&&(this.roof={map:r,center:e.clone(),up:t.clone()}),i||(this.roof=null)}weather(e){let{rain:t,environment:n,camera:r}=this,i=this.ground===`dry`?0:1;this.wet+=Math.max(-e/9,Math.min(e/5,i-this.wet)),this.campus.materials.setWet(this.wet,t.share,this.clock),t.update(e,r,n.fog.color),n.setStorm(t.share,t.flash);let a=t.share>.3?this.openSky:null;this.npcs.raining=this.events.raining=a;let{x:o,z:s}=this.mover.position,c=this.campus.interiors.current!==null,l=!c&&(a?.(o,s)??!1);this.cover=this.mode!==`walk`||c||!a?null:l?`umbrella`:`tent`,this.mode===`walk`&&this.character.shelter(l,e=>this.assets.light.stand(e,!0)),this.sound.setRain(t.share)}hear(e){let t=this.mode===`walk`,{x:n,y:r,z:i}=t?this.mover.position:this.camera.position;this.camera.getWorldDirection(this.ahead),this.sound.update(e,{position:{x:n,y:t?r:r-1.6,z:i},yaw:ci(this.ahead.x,this.ahead.z),speed:t?this.mover.speed:0,grounded:this.mover.grounded,night:this.environment.state.night,inside:this.campus.interiors.current?.name??null,stride:this.character.stride,vehicles:this.traffic?.drivers.vehicles,clock:e=>this.events.clock(e),gust:ra(n,i,this.clock),birds:this.smallLife.flock,takeOff:this.smallLife.takeOff,wet:this.wet,cover:this.cover,walkers:this.npcs.walkers}),this.ui.hud.setWaiting(this.sound.waiting)}focusAhead(e,t){this.camera.getWorldDirection(this.ahead).setY(0),this.ahead.lengthSq()>1e-6&&this.ahead.normalize(),this.focus.copy(e).addScaledVector(this.ahead,this.settings.shadowRange*t),this.focus.y=this.mover.position.y}blendHandover(e){let t=this.handover;if(!t)return;t.t+=e/dE;let n=ai(t.t);this.camera.position.lerpVectors(t.position,this.camera.position,n),this.camera.quaternion.slerpQuaternions(t.rotation,this.camera.quaternion,n),t.t>=1&&(this.handover=null)}updatePlaces(){let{x:e,y:t,z:n}=this.mover.position;this.currentPortal=this.assets.data.portals.find(({position:[r,i,a],radius:o})=>Math.hypot(r-e,a-n)<o&&Math.abs(i-t)<2)??null;let r=this.currentStop&&this.discovery.stopAt(e,t,n,1.5)===this.currentStop?this.currentStop:this.discovery.stopAt(e,t,n);if(r===this.currentStop)return;if(this.currentStop=r,this.hudTimer=0,!r){this.closePanel();return}this.ui.panel.isOpen&&this.ui.panel.showStop(r,!1);let i=this.discovery.add(r.id),a=`${this.discovery.found.size} of ${this.assets.data.stops.length} visited`;i&&this.ui.hud.say(a),this.ui.announce(`You have reached ${r.title}.${i?` ${a}.`:``} Press E to read about it.`)}updateHud(){let{x:e,z:t}=this.mover.position,{hud:n,panel:r,minimap:i}=this.ui,a=this.currentStop??this.discovery.next(e,t);if(a){let[r,,i]=this.wayTo(a),o=r-e,s=i-t,c=this.currentStop?null:-oi(this.follow.yaw,ci(o,s));n.setSign(a.title,Math.hypot(o,s),c)}else n.setSign(null,0,null);this.currentPortal?n.setPrompt(this.currentPortal.label):this.currentStop&&!r.isOpen?n.setPrompt(`Read about ${this.currentStop.title}`):!this.currentStop&&this.somebodyNear&&!this.character.isWaving?n.setPrompt(`Wave hello`):n.setPrompt(null),i.draw(this.mapState())}wayTo(e){let{portals:t}=this.assets.data,n=([e,t,n],[r,i,a])=>Math.hypot(e-r,(t-i)*3,n-a),r=this.mover.position.toArray();return n(r,e.position)<40?e.position:this.campus.interiors.current?t.find(e=>n(r,e.position)<40)?.position??e.position:t.find(t=>n(t.to.position,e.position)<16)?.position??e.position}mapState(){let e=this.mode===`tour`,{x:t,z:n}=e?this.camera.position:this.mover.position;return this.camera.getWorldDirection(this.ahead),{x:t,z:n,yaw:e?ci(this.ahead.x,this.ahead.z):this.mover.yaw,discovered:this.discovery.found,active:e?this.tour.stop.id:(this.currentStop??this.discovery.next(t,n))?.id??null}}interact(){if(this.mode!==`walk`)return;let{currentPortal:e}=this;if(e){let{position:t,yaw:n}=e.to;this.sound.pass(e.label),this.ui.curtain.through(()=>(this.teleport(...t,n),this.auto.hold(),this.placeReady()))}else{if(this.ui.panel.isOpen)return this.closePanel();this.currentStop?(this.ui.panel.showStop(this.currentStop,!0),this.updateHud()):this.somebodyNear&&(this.npcs.greet(this.npcs.nearestTo(this.mover.position)),this.events.greet(this.mover.position),this.character.wave())}}get somebodyNear(){return this.npcs.nearestTo(this.mover.position)>=0||this.events.isNear(this.mover.position)}closePanel(){if(!this.ui.panel.isOpen)return;let e=this.ui.panel.element.contains(document.activeElement);this.ui.panel.hide(),this.hudTimer=0,e&&document.getElementById(`view`)?.focus({preventScroll:!0})}travelTour(){let{stop:e}=this.tour,t=Sh(e.camera);if(this.flight=null,this.still.hide(),this.stills&&e.render&&this.still.preload(e.render).catch(()=>void 0),this.ui.curtain.cancel(),this.ui.announce(`Stop ${this.tour.index+1} of ${this.assets.data.stops.length}: ${e.title}. ${e.body}`),!this.reducedMotion.matches){let e={position:this.camera.position.clone(),rotation:this.camera.quaternion.clone()};this.flight=Ch.plan(e,t,this.campus.collision)}this.flight||this.ui.curtain.through(()=>{if(this.mode!==`tour`||this.tour.stop!==e)return;this.camera.position.copy(t.position),this.camera.quaternion.copy(t.rotation),this.pipeline.cut();let n=this.placeReady();return n?n.then(()=>{this.mode===`tour`&&this.tour.stop===e&&this.arriveTour()}):this.arriveTour()})}arriveTour(){this.discovery.add(this.tour.stop.id),this.tour.arrived(),this.auto.hold();let{x:e,y:t}=new ye().setFromQuaternion(this.camera.quaternion,`YXZ`);Object.assign(this.glance,{yaw:t,pitch:e,pan:0,own:!1}),this.showStill()}showStill(){if(this.mode!==`tour`||this.tour.travelling)return;let{render:e,camera:t}=this.tour.stop;e&&this.stills&&this.environment.time===`morning`&&this.ground===`dry`?this.still.show(e,Sh(t).rotation):this.still.hide()}setStills(e){this.stills=e,W(`stills`,e),this.showStill(),this.showTourPanel()}showTourPanel(){this.mode===`tour`&&this.ui.panel.showTour(this.tour.stop,this.tour.index,this.assets.data.stops.length,this.tour.paused,this.stills)}freeArea(){let e=window.innerWidth,t=window.innerHeight,n=(this.mode===`start`?this.ui.start.element.firstElementChild:this.ui.panel.element)?.getBoundingClientRect();return!n||n.width===0?{width:1,height:1,x:0,y:0}:n.width>e*.9?{width:1,height:n.top/t,x:0,y:(n.top-t)/2}:n.height>t*.9?{width:(e-n.right)/e,height:1,x:n.right/2,y:0}:{width:1,height:1,x:this.mode===`tour`?n.right*.3:0,y:0}}updateShift(e){let t=this.freeArea(),n=this.mode===`start`||this.reducedMotion.matches?1:z(4,e);this.shift.x+=(t.x-this.shift.x)*n,this.shift.y+=(t.y-this.shift.y)*n;let{x:r,y:i}=this.shift;if(Math.abs(r)<.5&&Math.abs(i)<.5){this.camera.view?.enabled&&this.camera.clearViewOffset();return}let a=window.innerWidth,o=window.innerHeight;this.camera.setViewOffset(a,o,-r,-i,a,o)}act(e){this.mode!==`start`&&(e===`map`?this.ui.map.open():e===`help`?this.ui.help.open():e===`time`?this.cycleTime():e===`interact`?this.interact():e===`wave`&&this.mode===`walk`?this.character.wave():e===`close`&&(this.mode===`tour`?this.exitTour():this.closePanel()))}cycleTime(){let e=fE[(fE.indexOf(this.environment.time)+1)%fE.length];this.setTime(e),this.ui.announce(`Time of day: ${{morning:`morning`,golden:`golden hour`,night:`night`}[e]}`)}setAlwaysRun(e){this.input.runToggle=e,this.ui.hud.setRun(e),W(`run`,e)}applyQuality(){let{level:e,scale:t}=this.tuning,{settings:n}=this;this.pipeline.configure(n,t),this.applied===n||(this.applied=n,this.campus.lights.setCount(n.lampLights),this.campus.grass.configure(n.grassDensity,n.grassRadius),this.campus.litter.configure(n.litterReach),this.campus.materials.setQuality(e),ir.value=e===`low`?0:1,this.rain.setQuality(e),this.campus.props.detail=n.propDetail,this.campus.parts.detail=.3+.7*n.propDetail,this.npcs.setRange(n.crowdRange,n.crowdShadows),this.events.range=n.crowdRange,this.events.fullRange=n.crowdFull,this.events.shadows=n.crowdShadows>0,this.traffic&&(this.traffic.detail=n.propDetail)),this.auto.hold(),this.syncSettings(),this.complete&&this.prepareNext()}prepareNext(){let e=this.quality===`auto`?this.auto.next:null;e&&window.setTimeout(()=>!this.disposed&&void this.pipeline.prepare(t_(e,G())),1500)}syncSettings(){this.ui.settings.set({time:this.environment.time,ground:this.ground,quality:this.quality,alwaysRun:this.input.runToggle,pointerLock:this.input.pointerLock,sound:this.soundOn,volume:this.volume,music:this.musicOn,musicVolume:this.musicVolume,speed:this.showSpeed},this.tuning.level)}get audible(){return!this.muted&&(this.soundOn||this.musicOn)}applySound(){this.sound.setVolume(!this.muted&&this.soundOn?this.volume:0),this.sound.setMusic(!this.muted&&this.musicOn?this.musicVolume:0)}unmute(e){e&&(this.muted=!1),this.applySound(),this.ui.hud.setSound(this.audible)}toggleSound(){this.audible?this.muted=!0:(this.muted=!1,!this.soundOn&&!this.musicOn&&(this.soundOn=!0,W(`sound`,!0))),this.applySound(),this.ui.hud.setSound(this.audible),this.ui.hud.say(this.audible?`Sound on`:`Sound off`),this.audible&&this.sound.greet()}createUi(e){return new x3(e,this.assets.data,this.assets.base,this.joystick.element,{mapState:()=>this.mapState(),onCharacter:e=>this.chooseCharacter(e),onWalk:()=>this.enterWalk(),onTour:()=>this.enterTour(),onTravel:e=>this.travelTo(e),onPanelClose:()=>this.mode===`tour`?this.exitTour():this.closePanel(),onPrevious:()=>this.tour.previous(),onNext:()=>this.tour.next(),onPause:()=>this.tour.togglePause(),onStills:()=>this.setStills(!this.stills),onTime:()=>this.cycleTime(),onSetTime:e=>this.setTime(e),onGround:e=>this.setGround(e),onQuality:e=>this.setQuality(e),onMute:()=>this.toggleSound(),onSound:e=>{this.soundOn=e,W(`sound`,e),this.unmute(e)},onVolume:e=>{this.volume=e,W(`volume`,e),this.unmute(this.soundOn)},onMusic:e=>{this.musicOn=e,W(`music`,e),this.unmute(e)},onMusicVolume:e=>{this.musicVolume=e,W(`music-volume`,e),this.unmute(this.musicOn)},onSpeed:e=>{this.setStats(e),W(`speed`,e)},onAlwaysRun:e=>this.setAlwaysRun(e),onWave:()=>this.mode===`walk`&&this.character.wave(),onRunToggle:()=>this.setAlwaysRun(!this.input.runToggle),onPointerLock:e=>{this.input.pointerLock=e,W(`lock`,e)},onPrompt:()=>this.interact(),onChangeCharacter:()=>this.enterStart(),onOpenSettings:()=>{this.syncSettings(),this.ui.settings.open()},onDialog:()=>{this.sound.hush(this.ui.film?.isOpen??!1),this.input.release(),this.joystick.reset()}})}listen(e){let{signal:t}=this.abort;window.addEventListener(`resize`,()=>this.resize(),{signal:t}),document.addEventListener(`visibilitychange`,()=>{this.paused=document.hidden,this.endings.inSight(!document.hidden),document.hidden?(this.stop(),this.input.release(),this.joystick.reset()):(this.auto.hold(),this.run())},{signal:t}),window.addEventListener(`pagehide`,()=>this.endings.inSight(!1),{signal:t}),window.addEventListener(`pageshow`,()=>this.endings.inSight(!0),{signal:t});let n=()=>document.body.classList.add(`has-touch`);this.coarse.matches&&n(),window.addEventListener(`pointerdown`,e=>e.pointerType===`touch`&&n(),{signal:t,capture:!0}),e.addEventListener(`webglcontextrestored`,()=>{let{x:e,y:t,z:n}=this.mover.position;this.mode===`walk`&&function(e){try{sessionStorage.setItem(pg,JSON.stringify(e))}catch{}}([e,t,n,this.mover.yaw]),location.reload()},{signal:t}),e.addEventListener(`webglcontextlost`,()=>{this.endings.lost(),this.stop()},{signal:t})}resize(){let e=window.innerWidth,t=window.innerHeight;this.camera.fov=cE+R((.75-e/t)*28,0,9)*(this.mode===`start`?0:1),this.camera.aspect=e/t,this.camera.updateProjectionMatrix(),this.pipeline.resize(e,t),this.hudTimer=0,this.ui.map.refresh()}};function _E(e){window.__walk=function(e){return{get mode(){return e.mode},get paused(){return e.paused},get position(){return e.mover.position.toArray()},get yaw(){return e.mover.yaw},get speed(){return e.mover.speed},get grounded(){return e.mover.grounded},get camera(){return e.camera.position.toArray()},get look(){return e.camera.rotation.reorder(`YXZ`).y},get cameraDistance(){return e.cameraDistance},get interior(){return e.campus.interiors.current?.name??null},get placedVisible(){return e.campus.culler.visibleCount},get discovered(){return e.discovered},get tour(){let{index:t,paused:n,travelling:r,stop:i}=e.tour;return{index:t,paused:n,travelling:r,stop:i?.id??null}},get still(){return e.still.opacity},get time(){return e.environment.time},get quality(){return e.tuning},get fps(){return e.fps},get complete(){return e.complete},get packed(){return e.packed},get info(){let{render:t,memory:n,programs:r}=e.pipeline.renderer.info;return{calls:t.calls,triangles:t.triangles,...n,programs:r?.length??0}},teleport:(t,n,r,i)=>e.teleport(t,n,r,i),setTime:(t,n=!0)=>e.setTime(t,n),setQuality:t=>e.setQuality(t),setCharacter:t=>e.chooseCharacter(t),advance:t=>{for(let n=0;n<t;n+=1/60)e.advance(1/60)},freeze:t=>t?e.stop():e.run(),draw:()=>e.draw(),photograph:(t,n,r,i,a,o,s=50)=>e.photograph(new E(t,n,r),new E(i,a,o),s),dispose:()=>e.dispose()}}(e)}var vE=document.getElementById(`view`),yE=document.getElementById(`ui`),bE={label:`Try again`,run:()=>location.reload()},xE=()=>new Promise(e=>requestAnimationFrame(()=>window.setTimeout(e)));function SE(){let e=null,t=0,n=t=>{e?.remove(),e=t,yE.append(t)};vE.addEventListener(`webglcontextlost`,e=>{e.preventDefault(),n(_3(`One moment`,`Your device took the graphics away from this page. Bringing the campus back.`,null,null)),t=window.setTimeout(()=>n(_3(`The 3D view stopped`,`Your device did not give the graphics back. Reload the page to continue. Visited stops are kept.`,null,{...bE,label:`Reload`})),8e3)}),vE.addEventListener(`webglcontextrestored`,()=>{window.clearTimeout(t),e?.remove(),e=null})}(async function(){if(!function(){try{return document.createElement(`canvas`).getContext(`webgl2`)!==null}catch{return!1}}()){yE.append(_3(`This browser cannot show 3D`,`The walkthrough needs WebGL 2. Try a current version of Chrome, Edge, Firefox or Safari, and check that hardware acceleration is turned on.`,null,null));return}let e=new g3(`${Cg.assetBase}stills/loading.webp`);yE.append(e.element);try{let t=E2(vE),n=await CC(Cg.assetBase,t,wg(),(t,n)=>e.set(n===`download`?t.fraction:null,t.loadedBytes,t.totalBytes));e.set(null),await xE();let r=new gE(t,yE,n);SE(),yE.append(e.element),await r.warmUp(),await r.resume(),_E(r),r.run(),e.element.remove(),r.loadRest()}catch(t){if(t instanceof H&&t.outdated&&await p1())return;e.element.remove(),yE.replaceChildren(t instanceof H?_3(`The campus could not load`,t.message,null,bE):_3(`Something went wrong`,`The walkthrough could not start.`,t instanceof Error?t.message:String(t),bE)),t instanceof H||console.error(t)}})();