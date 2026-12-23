/* 3D view for the slides: one renderer that moves from slide to slide.  Same model, poses and springs as the two stand-alone 3D pages. */
const K=S.K,rad=Math.PI/180,$=i=>document.getElementById(i);
const el=document.createElement("canvas");el.className="gl";
let R=null;try{R=new THREE.WebGLRenderer({canvas:el,antialias:true,alpha:true,preserveDrawingBuffer:true})}catch(e){R=null}
if(!R)document.body.classList.add("nogl");
const sc=new THREE.Scene(),cam=new THREE.PerspectiveCamera(28,1,5,5000);let VW=1000,VH=600,SCALE=1;
if(R){R.outputEncoding=THREE.sRGBEncoding;R.localClippingEnabled=true;R.toneMapping=THREE.ACESFilmicToneMapping;R.toneMappingExposure=.92;
(function(){const e=new THREE.Scene(),g=new THREE.SphereGeometry(20,48,24),p=g.attributes.position,c=new Float32Array(p.count*3);for(let i=0;i<p.count;i++){const u=p.getY(i)/20*.5+.5,k=.16+.84*Math.pow(Math.max(0,(u-.12)/.88),1.4);c[3*i]=k*.97;c[3*i+1]=k*.985;c[3*i+2]=k}g.setAttribute("color",new THREE.BufferAttribute(c,3));e.add(new THREE.Mesh(g,new THREE.MeshBasicMaterial({vertexColors:true,side:THREE.BackSide})));
for(const [x,y,z,w,h] of [[-9,12,8,9,6],[10,9,7,3,9],[0,15,-4,12,4]]){const m=new THREE.Mesh(new THREE.PlaneGeometry(w,h),new THREE.MeshBasicMaterial({color:0xffffff,side:THREE.DoubleSide}));m.position.set(x,y,z);m.lookAt(0,0,0);e.add(m)}
const pm=new THREE.PMREMGenerator(R),tm=R.toneMapping;R.toneMapping=THREE.NoToneMapping;sc.environment=pm.fromScene(e,.03,.1,100).texture;R.toneMapping=tm})()}
const root=new THREE.Group();sc.add(root);
const L1=new THREE.DirectionalLight(0xffffff,1.05);L1.position.set(-200,420,380);sc.add(L1);sc.add(new THREE.HemisphereLight(0xffffff,0x8a939c,.35));
const dec=(b,A)=>{const s=atob(b),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return new A(u.buffer)};
const uB={wf:{value:new Float32Array(K.wf)},wb:{value:new Float32Array(K.wb)}},M={},GR={},lin=c=>new THREE.Color(c).convertSRGBToLinear(),Fu={value:0},Su={value:0};
function mat(p){const m=new THREE.MeshStandardMaterial({color:lin(p.c),metalness:p.m,roughness:p.r,side:THREE.DoubleSide,envMapIntensity:.72});if(p.a){m.vertexColors=true;m.color=new THREE.Color(1,1,1)}const k=(p.g=="front"||p.g=="latch")?1:(p.g=="back"&&!p.n.startsWith("Body"))?2:0;
 if(k)m.onBeforeCompile=s=>{s.uniforms.uF=Fu;s.uniforms.uS=Su;s.uniforms.w=k==1?uB.wf:uB.wb;s.vertexShader="uniform float uF,uS,w["+K.wf.length+"];\nfloat bend(float x){float q=clamp((x-("+K.bx[0].toFixed(3)+"))/"+K.bx[1].toFixed(4)+",0.,"+(K.wf.length-1.001).toFixed(3)+");int i=int(q);float a=0.,b=0.;for(int j=0;j<"+K.wf.length+";j++){if(j==i)a=w[j];if(j==i+1)b=w[j];}return mix(a,b,q-float(i))*uF*.001"+(k==1?"-uS*clamp(("+K.HUB[0].toFixed(1)+"-x)/"+K.c.toFixed(1)+",0.,2.)":"")+";}\n"+s.vertexShader.replace("#include <begin_vertex>","#include <begin_vertex>\ntransformed.z+=bend(position.x);")};
 m.customProgramCacheKey=()=>"b"+k+(p.a?"v":"");return m}
const LUT=S.lut;
for(const p of S.parts){const g=new THREE.BufferGeometry(),v=dec(p.v,Int16Array),f=new Float32Array(v.length);for(let i=0;i<v.length;i++)f[i]=v[i]/100;g.setAttribute("position",new THREE.BufferAttribute(f,3));
 if(p.k)g.setAttribute("normal",new THREE.BufferAttribute(dec(p.k,Int8Array),3,true));g.setIndex(new THREE.BufferAttribute(dec(p.i,p.w?Uint32Array:Uint16Array),1));if(!p.k)g.computeVertexNormals();
 if(p.a){const q=dec(p.a,Uint8Array),c=new Float32Array(q.length*3);for(let i=0;i<q.length;i++){const t=q[i]*3;for(let j=0;j<3;j++)c[3*i+j]=Math.pow(LUT[t+j]/255,2.2)}g.setAttribute("color",new THREE.BufferAttribute(c,3))}
 const m=new THREE.Mesh(g,mat(p));m.matrixAutoUpdate=false;m.frustumCulled=false;m.userData=p;m.visible=false;root.add(m);M[p.n]=m;(GR[p.g]=GR[p.g]||[]).push(p.n)}
/* springs */
const SPR={};function coil(k,L){const s=K.SP[k],r=(s.od-s.wire)/2,na=s.n-2,pi=(L-3*s.wire)/na,o=[];const N=Math.round(s.n*18);for(let i=0;i<=N;i++){const t=i/18;let z=t<=1?s.wire/2+s.wire*t:t>=s.n-1?L-s.wire/2-s.wire*(s.n-t):1.5*s.wire+pi*(t-1);const a=2*Math.PI*t;o.push(new THREE.Vector3(r*Math.cos(a),r*Math.sin(a),z))}return o}
class Poly extends THREE.Curve{constructor(p){super();this.p=p}getPoint(t,o){const q=t*(this.p.length-1),i=Math.min(Math.floor(q),this.p.length-2);return (o||new THREE.Vector3()).copy(this.p[i]).lerp(this.p[i+1],q-i)}getPointAt(t,o){return this.getPoint(t,o)}getTangentAt(t,o){const a=this.getPoint(Math.max(0,t-.004)),b=this.getPoint(Math.min(1,t+.004));return (o||new THREE.Vector3()).copy(b).sub(a).normalize()}}
for(const [n,k,c] of [["Limiter spring 1","limiter","#4d86b8"],["Limiter spring 2","limiter","#4d86b8"],["Return spring","return","#c9ced6"],["Lift spring","return","#c9ced6"],["Latch spring","latch","#c9ced6"]]){const m=new THREE.Mesh(new THREE.BufferGeometry(),new THREE.MeshStandardMaterial({color:lin(c),metalness:.7,roughness:.35}));m.frustumCulled=false;m.matrixAutoUpdate=false;m.visible=false;m.userData={n,g:"spring",k};root.add(m);SPR[n]=m;M[n]=m}
function putSpring(n,p,q){const m=SPR[n],k=m.userData.k,d=q.clone().sub(p),L=Math.max(3,Math.min(d.length(),K.SP[k].free));if(!m.L||Math.abs(m.L-L)>.02){m.geometry.dispose();m.geometry=new THREE.TubeGeometry(new Poly(coil(k,L)),Math.round(K.SP[k].n*18),K.SP[k].wire/2,6,false);m.L=L}
 m.base=new THREE.Matrix4().makeTranslation(p.x,p.y,p.z).multiply(new THREE.Matrix4().makeRotationFromQuaternion(new THREE.Quaternion().setFromUnitVectors(new THREE.Vector3(0,0,1),d.normalize())))}
/* pose */
const V3=(x,y,z)=>new THREE.Vector3(x,y,z),T4=(x,y,z)=>new THREE.Matrix4().makeTranslation(x,y,z),mul=(...a)=>a.reduce((p,q)=>p.multiply(q),new THREE.Matrix4()),RZ=a=>new THREE.Matrix4().makeRotationZ(a),RX=a=>new THREE.Matrix4().makeRotationX(a),RY=a=>new THREE.Matrix4().makeRotationY(a);
const lev=(u,v,b)=>{b*=rad;return[K.HUB[0]-u*Math.cos(b)+v*Math.sin(b),K.HUB[1]+u*Math.sin(b)+v*Math.cos(b)]};
const phiOf=b=>{const l=(b-K.SEAT)/360*K.LEAD;return l/(K.HUB[0]-K.XR+(l>0?K.RTM:0))};
const bendAt=(w,x)=>{const q=Math.max(0,Math.min((x-K.bx[0])/K.bx[1],w.length-1.001)),i=Math.floor(q);return(w[i]*(1-q+i)+w[i+1]*(q-i))*Fu.value*.001};
function forceOf(b,stop){const d=(K.SEAT-b)/360*K.LEAD*K.RAT-K.off+(stop||0);if(d<=0)return 0;const F=d/K.flex;return F<=K.FTH?F:K.FTH+(d-K.FTH*K.flex)*K.KJ}
let cur={};const EXTRA={};
function pose(o){o=Object.assign({beta:K.OPEN,dx:0,latch:0,force:0,card:"jaw",stop:0,ex:{},cardOff:null,phi:null},o);cur=o;const ph=o.phi===null?phiOf(o.beta):o.phi;Fu.value=o.force;Su.value=Math.max(0,o.force-K.FTH)*K.a/K.c/(2*K.kl);
 const d=T4(o.dx,0,0),tilt=mul(T4(K.XR,0,K.ZPIV),RY(-ph),T4(-K.XR,0,-K.ZPIV)),Z={back:d,front:mul(d,tilt),latch:mul(d,tilt,T4(-o.latch*K.LATCH,0,0)),lever:mul(d,T4(K.HUB[0],K.HUB[1],0),RZ(-(o.beta-K.SEAT)*rad),T4(-K.HUB[0],-K.HUB[1],0)),mb:T4(0,0,0),mb2:T4(0,0,0),nb:T4(0,0,0)};
 let cm=T4(0,0,o.stop);if(o.card=="jaw")cm=mul(d,tilt,T4(K.XK,0,K.S+K.T),RY(K.KAPPA),T4(-K.XK,0,-K.S-K.T));if(o.card=="hooks")cm=mul(d,tilt,T4(0,0,K.LEDGE-K.S));if(o.cardOff)cm=mul(d,tilt,T4(...o.cardOff));Z.card=cm;
 const s=Su.value,q=(x,y,z)=>V3(x,y,z).applyMatrix4(Z.front),fz=x=>bendAt(K.wf,x)-s*Math.max(0,Math.min((K.HUB[0]-x)/K.c,2));
 for(const i of[0,1])putSpring("Limiter spring "+(i+1),V3(K.XR+o.dx,K.YH[i],K.ZB1),V3(K.XR+o.dx,K.YH[i],K.ZF0-s));const re=lev(K.RSU,K.RSV,o.beta);putSpring("Return spring",V3(K.RSB[0]+o.dx,K.RSB[1],K.RSZ),V3(re[0]+o.dx,re[1],K.RSZ));const a=q(K.LSP[0],K.LSP[1],K.ZF0);putSpring("Lift spring",V3(K.LSP[0]+o.dx,K.LSP[1],K.ZB1+1.6),V3(K.LSP[0]+o.dx,K.LSP[1],a.z+fz(K.LSP[0])));const b=q(-18.5,K.SPY,K.SPZ),c=q(3.4-o.latch*K.LATCH,K.SPY,K.SPZ);b.z+=fz(-18.5);c.z+=fz(0);putSpring("Latch spring",b,c);
 for(const n in M){const m=M[n],e=o.ex[n],g=m.userData.g;let x=g=="spring"?m.base:Z[g]||m.matrix;if(e)x=mul(T4(e[0],e[1],e[2]),x);if(g=="spring"||Z[g])m.matrix.copy(x)}}
function on(n,p){const m=M[n],v=V3(...p).applyMatrix4(m.matrix),g=m.userData.g;if(g=="front"||g=="latch")v.z+=bendAt(K.wf,p[0])-Su.value*Math.max(0,Math.min((K.HUB[0]-p[0])/K.c,2));return v.applyMatrix4(root.matrix)}
const CLIP=new THREE.Plane(V3(0,-1,0),.4);
function show(f){for(const n in M){const r=f(n,M[n].userData.g),m=M[n];m.visible=r!==false&&r!==0&&r!==undefined;const op=typeof r=="number"?r:1;m.material.transparent=op<1;m.material.opacity=op;m.material.depthWrite=op>=1;m.renderOrder=op<1?2:0}}
function cut(ns){for(const n in M)M[n].material.clippingPlanes=ns.includes(n)?[CLIP]:null}
/* labels, in slide pixels */
const ovl=document.createElementNS("http://www.w3.org/2000/svg","svg");ovl.setAttribute("class","ov");const labBox=document.createElement("div");labBox.className="labs";const labs=[];
function labels(L){while(labs.length<L.length){const d=document.createElement("div");d.className="lb";labBox.appendChild(d);const l=document.createElementNS("http://www.w3.org/2000/svg","line"),c=document.createElementNS("http://www.w3.org/2000/svg","circle");l.setAttribute("stroke-width","2");c.setAttribute("r","4.5");ovl.append(l,c);labs.push([d,l,c])}
 const k=Math.min(1.15,VW/1000+.1);labs.forEach(([d,l,c],i)=>{const q=L[i],s=q?"":"none";d.style.display=l.style.display=c.style.display=s;if(!q)return;const p=q.p.clone().project(cam),x=(p.x+1)/2*VW,y=(1-p.y)/2*VH;if(d.textContent!==q.t)d.textContent=q.t;d.className="lb"+(q.r?" r":"");const co=q.r?"#c62828":"#024731",w=d.offsetWidth,h=d.offsetHeight,X=Math.max(w/2+6,Math.min(VW-w/2-6,x+q.d[0]*k)),Y=Math.max(h/2+6,Math.min(VH-h/2-6,y+q.d[1]*k));d.style.transform="translate("+(X-w/2)+"px,"+(Y-h/2)+"px)";for(const [a,b] of [["x1",x],["y1",y],["x2",X],["y2",Y],["stroke",co]])l.setAttribute(a,b);c.setAttribute("cx",x);c.setAttribute("cy",y);c.setAttribute("fill",co)})}
/* camera */
const C={t:V3(-40,20,0),a:-.7,e:.45,d:620},Cg={t:V3(-40,20,0),a:-.7,e:.45,d:620};let user=false;
function setCam(c,now){Cg.t.set(...c.t);Cg.a=c.a;Cg.e=c.e;Cg.d=c.d;user=false;if(now){C.t.copy(Cg.t);C.a=Cg.a;C.e=Cg.e;C.d=Cg.d}}
function applyCam(){const d=C.d*Math.max(1,1.55/(VW/VH));cam.position.set(C.t.x+d*Math.sin(C.a)*Math.cos(C.e),C.t.y+d*Math.sin(C.e),C.t.z+d*Math.cos(C.a)*Math.cos(C.e));cam.lookAt(C.t);cam.updateMatrixWorld()}
let dr=null;const pt=new Map();el.addEventListener("contextmenu",e=>e.preventDefault());
el.addEventListener("pointerdown",e=>{el.setPointerCapture(e.pointerId);pt.set(e.pointerId,[e.clientX,e.clientY]);dr={b:e.button};user=true;Cg.t.copy(C.t);Cg.a=C.a;Cg.e=C.e;Cg.d=C.d});
el.addEventListener("pointermove",e=>{const o=pt.get(e.pointerId);if(!o)return;const x=e.clientX-o[0],y=e.clientY-o[1];if(pt.size==2){const [p,q]=[...pt.values()],d0=Math.hypot(p[0]-q[0],p[1]-q[1]);pt.set(e.pointerId,[e.clientX,e.clientY]);const [r,s]=[...pt.values()],d1=Math.hypot(r[0]-s[0],r[1]-s[1]);C.d=Cg.d=Math.max(90,Math.min(1600,C.d*d0/Math.max(d1,1)));return}
 pt.set(e.pointerId,[e.clientX,e.clientY]);if(dr.b==2||e.shiftKey){const k=C.d/(VH*SCALE)*.5,r=V3(Math.cos(C.a),0,-Math.sin(C.a)),u=V3(-Math.sin(C.a)*Math.sin(C.e),Math.cos(C.e),-Math.cos(C.a)*Math.sin(C.e));C.t.addScaledVector(r,-x*k).addScaledVector(u,y*k);Cg.t.copy(C.t)}else{C.a=Cg.a=C.a-x*.007;C.e=Cg.e=Math.max(-1.55,Math.min(1.55,C.e+y*.007))}});
for(const n of["pointerup","pointercancel"])el.addEventListener(n,e=>pt.delete(e.pointerId));el.addEventListener("wheel",e=>{e.preventDefault();user=true;Cg.t.copy(C.t);Cg.a=C.a;Cg.e=C.e;C.d=Cg.d=Math.max(90,Math.min(1600,C.d*Math.exp(e.deltaY*.001)))},{passive:false});
const ez=(t,a,b)=>{const x=Math.max(0,Math.min(1,(t-a)/(b-a)));return x*x*x*(x*(6*x-15)+10)},path=(t,...k)=>{for(let i=0;i<k.length-1;i++)if(t<k[i+1][0])return t<=k[i][0]?k[i][1]:Array.isArray(k[i][1])?k[i][1].map((v,j)=>v+(k[i+1][1][j]-v)*ez(t,k[i][0],k[i+1][0])):k[i][1]+(k[i+1][1]-k[i][1])*ez(t,k[i][0],k[i+1][0]);return k[k.length-1][1]};
