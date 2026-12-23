// the scroll-through: one long shot in the dark, from the whole tool to its thread, its parts and the crate
import {V3,clamp,sm} from "./stage.js";
import META from "meta";
import {PARTS} from "./content.js";
const LEVER="Lever with twist hub",BODY="Body with fixed grip",JAWS="Jaw block screws M3 x 12 button head";
const qz=x=>{x=clamp(x,0,1);return x*x*x*(x*(6*x-15)+10)},mix=(a,b,k)=>a+(b-a)*k;
const F=META.ver=="C"?79:78;
// h = millimetres of picture height at the place looked at; a, e = where the camera stands; ap = softness away from the focus
export const CH=[
{id:"tool",h:"One squeeze seats the card",p:"A hand tool for the new SRAM cards in the Belle II KLM crates. Version "+META.ver+", a proposal: nothing is built yet.",len:1.5},
{id:"thread",h:"The hub is a thread",p:"Squeezing the grips turns it by 22 degrees and pulls the two bars together.",len:2.2},
{id:"limit",h:"Two springs set the limit",p:"At about 72 N on the card they give way. A full squeeze ends at "+F+" N.",len:2},
{id:"card",h:"It holds the card for you",p:"A latch at the front, a hook at the far end. Pull the red tab and the card is free.",len:2.2},
{id:"parts",h:"All of it on the table",p:(matchMedia("(pointer:coarse)").matches?"Tap":"Click")+" a part to see its size and material.",len:2.9,top:1},
{id:"crate",h:"Between the boards",p:"It reaches in from the front and fits all eight boards, 93 to 102, in the crate model.",len:3.2},
{id:"drawing",h:"Drawn to size",p:"Drawings, print files and a parts list are done. A printed fit test comes first.",len:1.7},
{id:"free",h:"Now look for yourself",p:"Turn it, cut it open, take it apart, put it in the crate.",len:1.2,cta:1}];
export function makeStory(x){
 const {S,st,M,K,C,on,pose,show,path,tl,cratePt,ANI,bounds,frameBox,scr,dimU,select,$,el,sv,groupBox}=x,A=.10,B=.74;
 // poses that only the story needs; t is how far this chapter has been scrolled
 ANI._thread={dur:1,cap:()=>"",run(t){const b=mix(K.OPEN,K.SHUT,qz((t-.12)/.62));pose({beta:b,card:null});show((n,g)=>g!="card"&&g!="mb")}};
 ANI._limit={dur:1,cap:()=>"",run(t){const f=t<.15?0:t<.5?72*qz((t-.15)/.35):t<.85?72+(F-72)*qz((t-.5)/.3):F;pose({beta:K.SHUT,card:null,force:f});show((n,g)=>g!="card"&&g!="mb");this.f=f}};
 ANI._card={dur:1,cap:()=>"",run(t){const b=mix(K.SHUT,K.OPEN,qz((t+.18)/.2)),u=clamp((t-.1)/.62,0,1)*4.6,la=path(u,[0,0],[.7,1],[3.4,1],[4.2,0]),off=path(u,[.7,[-1.3,-70,-2.75]],[2.6,[-1.3,0,-2.75]],[3.2,[-1.3,0,-.46]],[3.9,[0,0,-.46]]);pose({beta:b,latch:la,card:"jaw",cardOff:off});show((n,g)=>g!="mb"&&(g!="card"||t>-.02))}};
 const inH=()=>S.w<820,ar=()=>{const i=inset();return(S.w-i.l-i.r)/(S.h-i.t-i.b)},fit=(h,k,ph)=>h*Math.max(1,(k||1.25)/ar())*(inH()?ph||1:1);
 let cur=0;const inset=()=>inH()?{l:0,r:0,t:cur>3.6&&cur<4.9?132:56,b:S.h*(cur>3.6&&cur<4.9?.04:.34)}:cur>3.7&&cur<4.85?{l:S.w*.30,r:24,t:40,b:40}:{l:S.w*(cur<1?.30:.20),r:0,t:30,b:30};
 // camera at the start and the end of each chapter
 const cam=(i,k)=>{const b=(a,e,f,pad)=>{const c=frameBox(bounds(),[a,e,f],pad);return c};switch(CH[i].id){
  case"tool":return{t:tl(-50,30,2),a:mix(-.62,-.46,k),e:mix(.34,.40,k),h:fit(mix(206,192,k),1.75,1.36),f:22,ap:0};
  case"thread":return{t:tl(mix(-54,-46,k),0,mix(-6,-5,k)),a:mix(-.42,.10,k),e:mix(.20,.27,k),h:fit(mix(84,72,k),1.25),f:24,ap:.022,fp:[-46,-14,2]};
  case"limit":return{t:tl(mix(-98,-96,k),-4,mix(-5,-4,k)),a:mix(-.20,.16,k),e:mix(.24,.30,k),h:fit(mix(58,50,k),1.15),f:24,ap:.022,fp:[-104,-13,2]};
  case"card":return{t:tl(mix(24,18,k),0,0),a:mix(.50,.26,k),e:mix(.62,.46,k),h:fit(mix(136,116,k),1.45,1.2),f:24,ap:.012,fp:[30,-6,8]};
  case"parts":return k<.5?{t:tl(-50,20,28),a:-.42,e:.42,h:fit(300,1.35,1.3),f:24,ap:0}:{t:tl(...layC),a:0,e:1.06,h:Math.max(layH*(inH()?1.24:1.13),layW/ar()*1.06),f:20,ap:0};
  case"crate":return k<.5?{t:V3(...cratePt(180,130,300)),a:-.70,e:.40,h:fit(1180,1.1),f:28,ap:0,room:1}:{t:tl(-30,14,2),a:-.62,e:.62,h:fit(330,1.3),f:28,ap:0,room:1};
  case"drawing":return Object.assign(b(0,0,1.4,inH()?1.8:1.5),{ap:0});
  case"free":return{t:tl(-50,30,4),a:mix(2.35,2.55,k),e:.32,h:fit(mix(230,222,k),1.75,1.28),f:22,ap:0}}};
 const LAB={thread:[["Hub","a ten-start thread",LEVER,[-40,-12,-3.5],[-40,150],.10,.98],["Jaw block","the nut for the thread","Jaw block",[-27,-19,8],[150,-150],.22,.98],["Lift spring","opens the bars again","Lift spring",[0,-3,6],[-120,150],.34,.98]],
  limit:[["Hinge spring","one on each hinge screw","Limiter spring 1",[0,-4.2,11],[-70,210],.10,.98],["Hinge screws","set the gap to 14.45 mm","Hinge screws M4 x 25 flat head","top",[190,-40],.3,.98]],
  card:[["Push pads","press on bare board only","Push pads with far hook",[60,-9,8],[40,150],.52,.98],["SRAM card","held at both ends","card PCB",[24,-5,7],[110,-190],.40,.98]],
  crate:[["Board 97","",null,null,[60,-190],.45,.98]]};
 // ---------- parts laid out in rows, at their true sizes
 let layC=[0,0,0],layW=380,layH=360,LAY={},ROT={},key="";
 const ORDER=[3,2,1,24,0,9,5,6,4,7,8,10,11,12,13,14,15,16,17,18,19,20,21,22,23];
 function layout(){const W=inH()?262:404,k=W+"";if(k==key)return;key=k;LAY={};ROT={};const rows=[];let row=null;
  for(const i of ORDER){const p=PARTS[i],r=/screw|standoff|insert|Hinge spring/i.test(p.n)?"y":p.n=="Foot rail"?"x":null,b=groupBox(i,r);if(!b)continue;const w=b.max.x-b.min.x,h=b.max.y-b.min.y,g=w<34?11:15;if(!row||row.w+w+g>W){row={w:0,h:0,L:[]};rows.push(row)}row.L.push({i,b,w,h,r});row.w+=w+(row.L.length>1?g:0);row.h=Math.max(row.h,h);row.g=g}
  const gap=20,H=rows.reduce((a,r)=>a+r.h+gap,-gap);let y=H/2;for(const r of rows){const n=r.L.length,free=Math.min(n>1?(W-r.L.reduce((a,l)=>a+l.w,0))/(n-1):0,n>6?16:26);let x=-(r.L.reduce((a,l)=>a+l.w,0)+free*(n-1))/2;for(const l of r.L){const c=l.b.getCenter(V3());LAY[l.i]=[x+l.w/2-c.x,y-r.h/2-c.y,-l.b.min.z];ROT[l.i]=l.r;l.x=x+l.w/2;l.y=y-r.h/2;x+=l.w+free}y-=r.h+gap}
  layW=W+14;layH=H*Math.sin(1.12)+34;layC=[0,-6,0]}
 // ---------- where the story stands: u = chapter + how far it is scrolled
 const box=$("story");let secs=[],tu=0,u=0,fade=1,focus=null,fk=0,fcam=null,hov=null,hid=-1;
 const measure=()=>{secs=[...box.querySelectorAll(".ch")].map(e=>[e.offsetTop,e.offsetHeight])};
 const read=()=>{const y=box.scrollTop;for(let i=secs.length-1;i>=0;i--)if(y>=secs[i][0]||!i)return i+clamp((y-secs[i][0])/secs[i][1],0,.9999)};
 function build(){box.textContent="";CH.forEach((c,i)=>{const s=el("section","ch"+(c.top?" top":"")),v=el("div","pin"),t=el("div","tx");s.style.height=c.len*100+"%";s.id="ch-"+c.id;t.append(el(i?"h2":"h1","",c.h),el("p","",c.p));if(!i){t.append(el("div","hint","Scroll"))}if(c.cta){const b=el("button","go","Open the 3D model");b.onclick=()=>x.leave();t.append(b)}v.append(t);s.append(v);box.append(s)});measure()}
 const state=(i,p)=>{const q=clamp((p-A)/(B-A),0,1),c=CH[i].id;Object.assign(st,{ani:null,t:0,play:false,cut:0,cutT:0,ex:0,exT:0,lay:0,cardOn:false,mode:"studio",place:"bench",alone:false,view:null,covers:false,toolIn:false});x.qk(0);
  if(c=="thread"){st.ani="_thread";st.t=q}
  if(c=="limit"){st.ani="_limit";st.t=q}
  if(c=="card"){st.ani="_card";st.t=(p-A)/(B-A)}
  if(c=="parts"){st.cardOn=true;st.ex=qz((q-.02)/.36);st.lay=qz((q-.46)/.36)}
  if(c=="crate"){st.place="crate";st.board="97";x.qk(1);st.ani="on";st.t=5.7+14.9*clamp((q-.16)/.84,0,1)}
  if(c=="drawing"){st.mode="blueprint";st.view="front"}};
 // black between places that do not connect
 const CUT={5:1,6:1,7:1};
 function camAt(i,p){const Cx=(j,k)=>cam(j,k);if(CH[i].id=="parts"){const q=clamp((p-A)/(B-A),0,1),k=qz((q-.40)/.42);return blend(Cx(i,0),Cx(i,1),k)}if(CH[i].id=="crate"){const q=clamp((p-0)/(B),0,1);return blend(Cx(i,0),Cx(i,1),qz(q/.42))}return Cx(i,CUT[i]||!i?clamp(p/B,0,1):clamp((p-A)/(B-A),0,1))}
 const blend=(a,b,k)=>({t:a.t.clone().lerp(b.t,k),a:mix(a.a,b.a,k),e:mix(a.e,b.e,k),h:a.h*Math.pow(b.h/a.h,k),f:mix(a.f,b.f,k),ap:mix(a.ap||0,b.ap||0,k),fp:(k<.5?a.fp:b.fp)||a.fp||b.fp});
 function apply(){const i=Math.min(CH.length-1,Math.floor(u)),p=u-i,N=CH.length;cur=u;fade=1;let c;
  if(p>B&&i<N-1){const k=(p-B)/(1-B);if(CUT[i+1]){fade=1-sm(k,0,.85);state(i,B);x.update();c=camAt(i,p)}else{const z=qz(k*.92);state(i,p);x.update();const a=camAt(i,B);state(i+1,0);const q=st;x.update();const b=camAt(i+1,0);state(k<.5?i:i+1,k<.5?p:0);if(CH[i+1].id=="card"&&k>=.5)st.t=-.16*(1-(k-.5)*2)-.0;x.update();c=blend(a,b,z)}}
  else{state(i,p);x.update();c=camAt(i,p);if(CUT[i])fade=sm(p,0,A*.9)}
  // a part that was clicked comes forward
  if(CH[i].id!="parts"||st.lay<.97)if(focus!==null)x.pickPart(null);
  if(fk>.001&&fcam)c=blend(c,fcam,qz(fk));
  C.t.copy(c.t);C.a=c.a;C.e=c.e;C.h=c.h;C.f=c.f;S.radius=st.place=="crate"?1500:Math.max(300,c.h);x.cam();
  if(c.ap>.0005&&c.fp){const w=tl(...c.fp),d=w.sub(S.cam.position).dot(V3(0,0,-1).applyQuaternion(S.cam.quaternion));S.lens(d,c.ap)}else S.lens(500,0);S.mOut.uniforms.fade.value=fade;S.scene.environmentRotation.x=CH[i].id=="parts"?-.62*st.lay:0;S.mOut.uniforms.ex.value=2.366*(1+(S.dark?.55:.10)*(CH[i].id=="parts"?st.lay*(p>B?1-sm(p,B,1):1):0));S.mBp.uniforms.fade.value=fade;
  secs.forEach((_,j)=>{const t=box.children[j].firstChild.firstChild,d=j==0?sm(u,.62,.80):1-sm(u,j-.02,j+A)+sm(u,j+B+.02,j+.96),o=clamp(1-(j==N-1&&u>j+.1?0:d),0,1);t.style.opacity=o;t.parentNode.style.setProperty("--o",o);t.style.visibility=o<.01?"hidden":"visible";t.style.transform=`translateY(${(u<j+.4?1:-1)*(1-o)*18}px)`});
  if(hid!=i){hid=i;document.querySelectorAll("#nav button[data-i]").forEach(b=>b.setAttribute("aria-current",+b.dataset.i==i));document.body.classList.toggle("bp",CH[i].id=="drawing")}
  box.classList.toggle("pick",CH[i].id=="parts"&&st.lay>.97)}
 function overlay(o,labs){const i=Math.floor(u),p=u-i,q=clamp((p-A)/(B-A),0,1),c=CH[i];if(p>B+.08||p<A*.5)return;
  if(c.id=="parts"){if(st.lay>.9&&fk<.3)for(const j in LAY){const b=x.liveBox(+j),n=scr(b.lo),d=el("div","nm2"+(hov==j?" on":""),hov==j?PARTS[j].n:String(+j+1));labs.appendChild(d);d.style.transform=`translate(${n[0]-d.offsetWidth/2}px,${n[1]+5}px)`;d.style.opacity=sm(st.lay,.9,1)}return}
  const k=inH()?.5:Math.min(1.1,S.h/860);for(const [t,s,n,a,d,q0,q1] of LAB[c.id]||[]){const al=sm(q,q0,q0+.12)*(1-sm(q,q1-.02,q1+.05))*(1-sm(p,B,B+.06));if(al<.01)continue;let w=null;if(n&&a=="top")w=on("Front bar",[K.XR,K.YH[0]+(META.ver=="C"?4.2:0),META.ver=="C"?16.3:14.4]);else if(n)w=on(n,a);else if(c.id=="card")w=on("card PCB",a);else if(c.id=="crate")w=V3(...cratePt(...x.anchor("97")));const [X,Y]=scr(w),e=el("div","co");e.append(el("b","",t));if(s)e.append(el("span","",s));labs.appendChild(e);const W=e.offsetWidth,H=e.offsetHeight,ins=inset();const x1=clamp(X+d[0]*k,W/2+12,S.w-W/2-12),y1=clamp(Y+d[1]*k,inH()?70:100,S.h-(inH()?S.h*.36:40));e.style.transform=`translate(${x1-W/2}px,${y1-H/2}px)`;e.style.opacity=al;const g=sv("g",{class:"cl",style:`opacity:${al}`},o),side=x1>X?-1:1,sx=x1+side*(W/2+8),y2=y1-H/2+11;sv("path",{d:`M${sx} ${y2}h${side*Math.min(26,Math.abs(sx-X)*.5)}L${X} ${Y}`},g);sv("circle",{cx:X,cy:Y,r:2.4},g)}}
 return{CH,inset,build,measure,layout,LAY,get lay(){return LAY},get rot(){return ROT},overlay,apply,
  get u(){return u},set u(v){u=tu=v},get focus(){return focus},get hov(){return hov},
  tick(dt){tu=read();let ch=false;const d=tu-u;if(Math.abs(d)>1e-5){u=Math.abs(d)<2e-4||x.reduce?tu:u+d*(1-Math.exp(-dt*(Math.abs(d)>1.5?11:7.5)));ch=true}const f=focus===null?0:1;if(fk!==f){fk=clamp(fk+Math.sign(f-fk)*dt*1.7,0,1);if(x.reduce)fk=f;ch=true}
   for(const n in dimU){const t=focus!==null&&!x.inPart(n,focus)?.12:1;if(Math.abs(dimU[n].value-t)>.002){dimU[n].value+=(t-dimU[n].value)*(1-Math.exp(-dt*7));ch=true}else dimU[n].value=t}return ch},
  scrollTo(v){const i=Math.floor(v);box.scrollTop=secs[i][0]+(v-i)*secs[i][1]},
  setFocus(i){focus=i;if(i!==null){const b=x.liveBox(i);fcam={t:b.c,a:-.34,e:.62,h:Math.max(b.r*2.5/Math.min(1,ar()),34),f:20,ap:0}}},setHover(i){if(hov!==i){hov=i;return true}return false},
  go(i){measure();const s=secs[i];box.scrollTo({top:s[0]+(i?s[1]*(i==4?.62:.2):0),behavior:x.reduce?"auto":"smooth"})}}}
