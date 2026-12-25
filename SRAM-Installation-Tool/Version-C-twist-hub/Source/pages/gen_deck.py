"""the slides' script for both versions, put together from the shared pieces -> src/deck_D.js, src/deck_C.js"""
D = "/home/claude/web/deck/"
def sub(s, *p):
    for a, b in p: assert a in s, a[:110]; s = s.replace(a, b, 1)
    return s
def cutout(s, a, b): i = s.index(a); j = s.index(b, i); return s[:i] + s[j:]
HEAD = r'''import {makeEngine} from "./engine.js";import {load,text} from "./model.js";
(async()=>{
let STILL=false,STILL_T=0;const $=i=>document.getElementById(i),QS=new URLSearchParams(location.search);
const [N,IMG,TOPO]=await Promise.all([text("nums.json"),text("img.json"),$("a-topo.json")?text("topo.json"):null]);
const el=document.createElement("canvas");el.className="gl";let E=null,VW=1000,VH=600,SCALE=1;
try{E=makeEngine(el,{keep:QS.has("keep"),debug:QS.has("debug"),look:{c0:"#fdfefe",c1:"#dbe1e5",f:["light_a.webp","light_b.webp","crate_light.webp","cube_l.png"]}})}catch(e){document.body.classList.add("nogl");$("load").textContent="The slides need WebGL 2, which this browser has switched off.";throw e}
const {K,M,V3,T4,mul,RX,RY,RZ,rad,lev,forceOf,pose,show,on,cut,path,ez,THREE,lin,root,C,Cg,G}=E,GS=E.S,setCam=E.setCam;await E.boot();const S=E.data,LUT=S.lut,HOLD=matchMedia("(prefers-reduced-motion: reduce)").matches;
if(N.gapb!==undefined&&K.gapb===undefined)K.gapb=N.gapb;
const dec=(b,A)=>{const s=atob(b),u=new Uint8Array(s.length);for(let i=0;i<s.length;i++)u[i]=s.charCodeAt(i);return new A(u.buffer)};
/* labels, in slide pixels: made once, then only moved */
const ovl=document.createElementNS("http://www.w3.org/2000/svg","svg");ovl.setAttribute("class","ov");const labBox=document.createElement("div");labBox.className="labs";const labs=[];
function labels(L){while(labs.length<L.length){const d=document.createElement("div");d.className="lb";labBox.appendChild(d);const l=document.createElementNS("http://www.w3.org/2000/svg","line"),c=document.createElementNS("http://www.w3.org/2000/svg","circle");l.setAttribute("stroke-width","2");c.setAttribute("r","4.5");ovl.append(l,c);labs.push({d,l,c,on:true,t:null,w:0})}
 const k=Math.min(1.15,VW/1000+.1),dark=GS.split<.5;labs.forEach((b,i)=>{const {d,l,c}=b,q=L[i],v=!!q;if(b.on!==v){b.on=v;d.style.display=l.style.display=c.style.display=v?"":"none"}if(!q)return;const p=q.p.clone().project(GS.cam),x=(p.x+1)/2*VW,y=(1-p.y)/2*VH;if(b.t!==q.t||b.r!==q.r||!b.w){d.textContent=b.t=q.t;b.r=q.r;d.className="lb"+(q.r?" r":"");b.w=d.offsetWidth;b.h=d.offsetHeight}const co=q.r?"#c62828":dark?"#cfe2f5":"#024731",w=b.w,h=b.h,X=Math.max(w/2+6,Math.min(VW-w/2-6,x+q.d[0]*k)),Y=Math.max(h/2+6,Math.min(VH-h/2-58,y+q.d[1]*k));d.style.transform="translate("+(X-w/2)+"px,"+(Y-h/2)+"px)";for(const [a,z] of [["x1",x],["y1",y],["x2",X],["y2",Y],["stroke",co]])l.setAttribute(a,z);c.setAttribute("cx",x);c.setAttribute("cy",y);c.setAttribute("fill",co)})}
E.drag(el,()=>SCALE);
'''
DIMS = r'''
/* the slide with the outer sizes: two pictures of the model without perspective, the lines drawn over them to scale */
let dimsDone=0;async function dimsDraw(){const s=wipe($("dims")),Q=N.dim,f1=x=>x.toFixed(1),W=900,x0=-206,x1=112,k=W/(x1-x0),fx=x=>(x-x0)*k,A={h:182,yc:63.5,top:0},B={h:58,yc:-3,top:A.h*k+4};
 const put=(id,o)=>{const c=$(id);c.width=o.width;c.height=o.height;c.getContext("2d").drawImage(o,0,0)};
 if(!dimsDone){dimsDone=1;const r=E.G.floor,q=2,c0=GS.mOut.uniforms.c0.value.clone(),c1=GS.mOut.uniforms.c1.value.clone();GS.mOut.uniforms.c0.value.set(1,1,1);GS.mOut.uniforms.c1.value.set(1,1,1);const tool=(n,g)=>["back","front","latch","lever","spring"].includes(g);cut([]);pose({beta:K.SEAT,phi:0,card:null});show(tool);put("dA",E.plan("front",[(x0+x1)/2,A.yc,0],A.h,W,Math.round(A.h*k),q));put("dB",E.plan("edge",[(x0+x1)/2,0,B.yc],B.h,W,Math.round(B.h*k),q));GS.mOut.uniforms.c0.value.copy(c0);GS.mOut.uniforms.c1.value.copy(c1)}
 const ya=y=>A.top+(A.yc+A.h/2-y)*k,yb=z=>B.top+(B.yc+B.h/2-z)*k,L=(a)=>sv(s,"path",{d:a,fill:"none",stroke:INK,"stroke-width":1.6}),ar=(x,y,dx,dy)=>sv(s,"path",{d:`M${x} ${y}l${dx*13-dy*4} ${dy*13-dx*4}l${dy*8} ${dx*8}z`,fill:INK}),G_=[];
 const H=(a,b,y,from,t,o={})=>{const X=[fx(a),fx(b)];for(const [x,f] of [[X[0],from[0]],[X[1],from[1]]])L(`M${x} ${f}V${y+(f<y?8:-8)}`);if(o.out){L(`M${X[0]-34} ${y}H${X[0]}M${X[1]} ${y}H${X[1]+34}`);ar(X[0],y,-1,0);ar(X[1],y,1,0)}else{L(`M${X[0]} ${y}H${X[1]}`);ar(X[0],y,1,0);ar(X[1],y,-1,0)}const e=sv(s,"text",{x:o.tx||((X[0]+X[1])/2),y:y-8,"text-anchor":o.an||"middle",class:"dm"},t);return e};
 const Vv=(p,q,x,from,t,o={})=>{for(const [y,f] of [[p,from[0]],[q,from[1]]])L(`M${f} ${y}H${x+(f<x?8:-8)}`);if(o.out){L(`M${x} ${p-30}V${p}M${x} ${q}V${q+30}`);ar(x,p,0,-1);ar(x,q,0,1)}else{L(`M${x} ${p}V${q}`);ar(x,p,0,1);ar(x,q,0,-1)}return sv(s,"text",{x:x+(o.dx===undefined?10:o.dx),y:o.ty||((p+q)/2+7),"text-anchor":o.an||"start",class:"dm"},t)};
 const l0=Math.min(Q.body[0],Q.lever[0]),l1=Q.front[1],yt=Q.lever[3],y0=Math.min(Q.front[2],Q.lever[2]),z0=Q.back[4],z1=Math.max(Q.front[5],Q.foot[5]);
 H(l0,l1,ya(yt)-22,[ya(yt)+34,ya(Q.front[3])-26],f1(l1-l0));H(Q.xr,Q.hub[0],ya(-27),[ya(4),ya(-6)],f1(Q.hub[0]-Q.xr));H(Q.hub[0],64,ya(-27),[ya(-6),ya(-12)],f1(64-Q.hub[0]));
 Vv(ya(yt),ya(y0),fx(l1)+34,[fx(-128),fx(l1)+4],f1(yt-y0),{ty:ya(62)});Vv(ya(Q.front[3]),ya(Q.front[2]),fx(l1)+10,[fx(l1)+2,fx(l1)+2],"");sv(s,"text",{x:fx(l1)-8,y:ya(24),"text-anchor":"end",class:"dm"},f1(Q.front[3]-Q.front[2]));
 Vv(yb(z1),yb(z0),fx(l1)+34,[fx(84.5),fx(-3)],f1(z1-z0));H(0,l1,yb(-27),[yb(-14.6),yb(8)],f1(l1)+" board edge to tip");
 sv(s,"text",{x:fx(-203),y:ya(148),class:"tx b"},"from the front");sv(s,"text",{x:fx(-203),y:yb(24),class:"tx b"},"from below")}
'''
views = open(D + "views.js").read(); charts = open(D + "charts.js").read(); slides = open(D + "slides.js").read(); main = open(D + "main.js").read()
views = sub(views, ('if(M["mk bar"]){const h=30*dn;', 'if(M["mk bar"]){const h=30*dn;'), ("fea:{set:", '''crate:{room:1,dur:22,cam:{t:[-40,14,6],a:-.56,e:.62,d:760},phase:t=>VIEWS.on.phase(t),run(t){VIEWS.on.run(t);show((n,g)=>TOOL(n,g)||CARD(g))},labels:t=>t<5.8?[LL("pull","Latch slide with finger tab",[-77,28,7],[-90,-70],1)]:t>17.4?[LL("the card stays","card PCB",[40,10,7],[70,-120])]:[]},
fea:{set:"fea",'''.replace('fea:{set:"fea",', "fea:{set:")))
# charts: numbers of the bars for either version
bars_C = ('const prof=(xs,on)=>x=>4.7625+(on&&x>xs[0]&&x<xs[1]?3.175:0);', '')
charts = sub(charts, ('const dec=', 'const dec=')) if 'const dec=' in charts else charts
main = sub(main, ('if(!box){return}', 'if(!box){E.room(null);return}'), ('$("stage"),secs=[]', '$("stage"),secs=[]'),
 ('ctl.innerHTML=\'<button id="vpl">Pause</button>', 'ctl.innerHTML=\'<button id="vpl">Pause</button><button id="vsk" aria-pressed="false">Skeleton</button>'),
 ('ovl.setAttribute("viewBox","0 0 "+VW+" "+VH);if(R){R.setPixelRatio(1);const q=Math.min(2.2,SCALE*(devicePixelRatio||1));R.setSize(Math.round(VW*q),Math.round(VH*q),false)}\n cam.aspect=VW/VH;cam.updateProjectionMatrix();root.rotation.x=V.asm?-Math.PI/2:0;root.updateMatrixWorld(true);',
  'ovl.setAttribute("viewBox","0 0 "+VW+" "+VH);for(const l of labs)l.w=0;sizeView();G.zoom=V.room?1:Math.max(1,1.55/(VW/VH));G.off=[0,0];G.floor=V.flat?0:undefined;GS.mOut.uniforms.raw.value=V.flat?1:0;E.lying=!!(V.asm||V.room);{const u=GS.mOut.uniforms,w=VN=="title"||VN=="last";GS.setLook(Object.assign({},GS.look,w?{c0:"#ffffff",c1:"#ffffff"}:{c0:"#fdfefe",c1:"#dbe1e5"}))}E.room(V.room?"97":null);'),
 ('cut(V.cut||[]);setCam(V.cam,true);', 'cut(V.cut||[]);if(M["Motherboard plug"])M["Motherboard plug"].material.color.copy(lin("#1a1c20"));{const n=VN;if(n!="title"||1){V.i=-1;E.table(t=>{V.i=-1;V.run(t)},V.dur);V.i=-1}}setCam(V.room?Object.assign({},V.cam,{t:V3(...V.cam.t).applyQuaternion(root.quaternion).toArray()}):V.cam,true);'),
 ('playing=true;$("vpl").textContent="Pause";$("vread").textContent="";', 'playing=!HOLD;$("vpl").textContent=playing?"Pause":"Play";$("vread").textContent="";'),
 ('function drawView(){if(!V||!R)return;', 'function sizeView(){const q=Math.min(2.2,SCALE*(devicePixelRatio||1),Math.sqrt(4.2e6/(VW*VH)));GS.size(VW,VH,q)}\nfunction drawView(){if(!V)return;'),
 ('if(V.orbit&&!user)', 'if(V.orbit&&!G.user)'), ('applyCam();R.render(sc,cam);labels(', 'E.draw();labels('),
 ('function tick(n){if(!V)return;const dt=lastN?Math.min(.05,(n-lastN)/1000):0;lastN=n;if(playing){T0+=dt;if(T0>V.dur+.9)T0=0}const k=1-Math.exp(-dt*3.2);if(!user){C.t.lerp(Cg.t,k);if(!V.orbit)C.a+=(Cg.a-C.a)*k;C.e+=(Cg.e-C.e)*k;C.d+=(Cg.d-C.d)*k}drawView();raf=requestAnimationFrame(tick)}',
  'function tick(n){if(!V)return;const dt=lastN?Math.min(.05,(n-lastN)/1000):0;lastN=n;GS.pace();let ch=G.dirty;if(playing){T0+=dt;ch=true;if(T0>V.dur+.9)T0=0}if(V.orbit?!G.user&&playing:E.glide(dt))ch=true;const go_=SK?0:1;if(Math.abs(GS.split-go_)>.001){GS.split+=(go_-GS.split)*(1-Math.exp(-dt*7));if(Math.abs(GS.split-go_)<.003)GS.split=go_;ch=true}if(ch)drawView();else E.rest();raf=requestAnimationFrame(tick)}\nlet SK=false;'),
 ('if(curS>=0&&V&&R){const q=Math.min(2.2,SCALE*(devicePixelRatio||1));R.setSize(Math.round(VW*q),Math.round(VH*q),false);drawView()}', 'if(curS>=0&&V){sizeView();G.dirty=true}'),
 ('ctl.querySelector("button").onclick=()=>{playing=!playing;$("vpl").textContent=playing?"Pause":"Play"};', 'ctl.querySelector("#vpl").onclick=()=>{playing=!playing;$("vpl").textContent=playing?"Pause":"Play"};const skel=()=>{SK=!SK;$("vsk").setAttribute("aria-pressed",SK)};ctl.querySelector("#vsk").onclick=skel;'),
 ('else if(e.key=="f"||e.key=="F")full()', 'else if(e.key=="f"||e.key=="F")full();else if(e.key=="s"||e.key=="S")skel()'),
 ('window.deck={go,', 'window.api={E,GS,V:()=>V};window.deck={go,'))
main = main.replace("fit();document.fonts", 'GS.split=1;fit();document.fonts').replace('drawView();return}raf=', 'GS.scale=1;GS.tuned=1;GS.fit(1);drawView();for(let i=0;i<GS.max;i++)GS.still();return}raf=')
TAIL = '\n$("load").remove();window.ready=true;if(!QS.has("still")){await GS.warm();GS.preload(root);setTimeout(()=>E.A.loadCrate().then(c=>GS.preload(c)).catch(()=>{}),1500)}\n})().catch(e=>{console.error(e);const l=document.getElementById("load");if(l)l.textContent="The slides did not load. Reload the page to try again."});\n'
crate_slide = '{t:"In the Crate",tag:"drag to look around",html:()=>live("crate","left:40px;top:105px;width:1180px;height:690px")+`<div class="side" style="left:1245px;top:170px;width:320px">${steps(["Card in, tab let go.","Slide in until it stops.","Squeeze.","2.5 mm deeper.","Open, slide out."])}<p class="cap2" style="text-align:left">No overlap in the crate model at any of the eight boards, 93 to 102. Cables are moved aside.</p></div>`},\n'
dims_slide = '{t:"Dimensions",tag:"mm, grips closed",html:()=>`<div style="position:absolute;left:60px;top:112px;width:900px;height:690px"><canvas id="dA" style="position:absolute;left:0;top:0;width:900px;height:${Math.round(182*900/318)}px"></canvas><canvas id="dB" style="position:absolute;left:0;top:${182*900/318+4}px;width:900px;height:${Math.round(58*900/318)}px"></canvas><svg id="dims" viewBox="0 0 900 690" style="position:absolute;left:0;top:0;width:900px;height:690px;overflow:visible"></svg></div><div class="side" style="left:1080px;top:140px;width:460px">${table(DIMT)}</div>`,go:dimsDraw},\n'
i = slides.index('{t:"In the Crate"'); j = slides.index('{t:"Putting a Card On"'); slides = slides[:i] + crate_slide + slides[j:]
i = slides.index('{t:"Before Cutting Steel"'); slides = slides[:i] + dims_slide + slides[i:]
def dimt(v): return 'const DIMT=[["","mm"],["Length",(N.dim.front[1]-Math.min(N.dim.body[0],N.dim.lever[0])).toFixed(0)],["Height, grips closed",(N.dim.lever[3]-N.dim.lever[2]).toFixed(0)],["Height, grips open",(N.dim.lever_open[3]-N.dim.lever_open[2]).toFixed(0)],["Thickness over both bars",(N.dim.front[5]-N.dim.back[4]).toFixed(1)],["Grips travel at the hand",N.dim.travel.toFixed(0)],["Between the bars at the hinge",N.dim.gap.toFixed(2)],["Bar, thick end",(N.dim.front[5]-N.dim.front[4]).toFixed(1)],["Bar, at the tip","%s"]];\n' % v
body = lambda v, s, c, t: HEAD + v.replace("cur.", "E.cur.") + "\n" + c + DIMS + dimt(t) + s + "\n" + main + TAIL
open("src/deck_D.js", "w").write(body(views, slides, charts, "4.8"))
# ---------- version C: tapered bars, no strip, no shape optimization
vC = cutout(views, "grow:{asm:1", "protect:{"); vC = cutout(vC, "weak:{set", "assembly:{asm:1")
i = vC.index("make:{dur:17"); j = vC.index("limit:{dur:11"); vC = vC[:i] + r'''make:{dur:17,cam:{t:[-10,2,10],a:-.42,e:.62,d:520},asm:0,phase:t=>t<4?0:t<8.4?1:t<12.4?2:3,
 run(t){pose({beta:SE,phi:0,card:null});const off=path(t,[.4,0],[2.2,1]),mv=path(t,[4.6,0],[7.6,1]);
  const vis={"mk bar":t<4.2,"mk rest1":t<4,"mk wedge":t>=4.2&&t<8.2,"mk tapered":t>=4.2&&t<9.8,"mk drilled":t>=9.8&&t<12.4,"mk notch":t>=12.4&&t<15.6,"Front bar":t>=12.4};show(n=>!!vis[n]);M["mk rest1"].matrix.copy(T4(14*off,0,0));M["mk wedge"].matrix.copy(T4(70*mv,0,26*mv+(mv>0?.05:0)));for(const n of ["mk bar","mk tapered","mk drilled"])M[n].matrix.identity();M["mk notch"].matrix.copy(T4(0,-34*ez(t,13,15),-3*ez(t,13,15)));
  const dz=60*(1-ez(t,8.4,9.6))+60*ez(t,10.1,11.6);S.drills.forEach((d,i)=>{const m=M["mk drill "+i];m.visible=t>8.2&&t<11.8;m.matrix.copy(T4(d[0],d[1],K.ZF0+dz-6))})},
 labels:t=>t<4?[W3("5/16 × 1 in flat bar",[30,-11,14],[90,110])]:t<8.2?[W3("one straight cut, 1.95°",[20,-11,13.6],[60,130])]:t<12.4?[W3("drill, tap, countersink",[-52,-8,16],[60,150])]:[W3("notch: two 1/2 in holes, then a saw",[20,-3,13],[60,150])]},
''' + vC[j:]
vC = sub(vC, ("fea:{set:", r'''round:{asm:1,dur:22.5,cam:{t:[-124,16,4],a:-.5,e:.62,d:175},R:[
 {n:[BODY],cam:{t:[-124,16,4],a:-.5,e:.62,d:175},l:()=>[W3("5 mm",[-122.5,14,6],[-120,120]),W3("5 mm",[-131,22,14],[-150,-60])]},
 {n:[LEVER],cam:{t:[-72,16,0],a:-.55,e:.85,d:185},l:()=>[W3("no step here",[-73,12,2.4],[-90,110]),W3("neck 2.3 mm thicker",[-84,28,2.4],[140,-70])]},
 {n:["Push pads with far hook"],cam:{t:[78,-1,5],a:-.55,e:-.65,d:115},l:()=>[W3("1 mm, sunk into the wall",[84.8,0,4.9],[-60,-130]),W3("wall 0.8 mm thicker",[88,-6,5],[20,130])]},
 {n:["Foot rail"],cam:{t:[46,14,5],a:-.35,e:.35,d:150},l:()=>[W3("slot 4 mm wide, round end",[44.5,14.8,4.6],[-120,-130])]},
 {n:["Front bar"],cam:{t:[12,0,11],a:-.3,e:.95,d:230},l:()=>[W3("6.35 mm",[-3,-4,14],[-90,-130]),W3("6.35 mm",[41.5,-4,12.5],[100,-120])]}],
 phase(t){return Math.min(4,Math.floor(t/4.5))},at(i){return i*4.5},run(t){const i=this.phase(t),r=this.R[i];if(this.i!==i){this.i=i;setCam(r.cam,STILL)}pose({beta:SE,phi:0,card:null,ex:{}});show((n,g)=>TOOL(n,g)&&r.n.includes(n))},labels(t){return this.R[this.phase(t)].l()},off(){this.i=-1}},
fea:{set:'''))
cC = sub(charts, ('Fs=sv(s,"path",{fill:"#8fa3b5",stroke:INK,"stroke-width":1.5}),Bs=sv(s,"path",{fill:"#8fa3b5",stroke:INK,"stroke-width":1.5});', ';'),
 ('"stroke-width":1.5}),;', '"stroke-width":1.5});'),
 ('Q.push([fx(X[i]),yb+d-sg*t1*z])', 'Q.push([fx(X[i]),yb+d-sg*N.bend.tf[i]*z])'),
 ('Fs.setAttribute("d",barPath(N.bend.wf,1,top,N.xsf[0],N.xsf[1],4.7625,7.9375));', ''), ('Bs.setAttribute("d",barPath(N.bend.wb,-1,top+62,N.xsb[0],N.xsb[1],4.7625,7.9375));', ''),
 ('"with the strip: "', '"with the taper: "'), ('Math.round(N.bend.sf[ja]*K_)', 'Math.round(N.bars[0].s*K_)'), ('tc.setAttribute("y",y0-N.bend.ss[jc]*K_*h-8)', 'tc.setAttribute("y",y0-N.bend.ss[jc]*K_*h-8+86*K_)'),
 ('const bar=(y,sg,xe,xs)=>{sv(s,"rect",{x:fx(-113),y:sg>0?y-4.7625*z:y,width:fx(xe)-fx(-113),height:4.7625*z,fill:STL,stroke:INK,"stroke-width":1.5});sv(s,"rect",{x:fx(xs[0]),y:sg>0?y-7.9375*z:y+4.7625*z,width:fx(xs[1])-fx(xs[0]),height:3.175*z,fill:"#8fa3b5",stroke:INK,"stroke-width":1.5})};\n bar(y1,1,88.5,N.xsf);bar(y2,-1,86.5,N.xsb);',
  'const bar=(y,sg,xe)=>{const a=N.bend.tf[0]*z,b=N.bend.tf[N.bend.tf.length-1]*z;sv(s,"path",{d:`M${fx(-113)} ${y}V${y-sg*a}H${fx(-45)}L${fx(xe)} ${y-sg*b}V${y}Z`,fill:STL,stroke:INK,"stroke-width":1.5})};\n bar(y1,1,88.5);bar(y2,-1,86.5);'))
i = cC.index("/* topology optimization"); cC = cC[:i] + r'''
function shapeDraw(){const s=wipe($("shp")),B=N.bend.sh,X=B.X,fx=x=>66+(x+104)/192*820,y0=330,h=27;for(const v of [0,4,8])sv(s,"line",{x1:66,x2:886,y1:y0-v*h,y2:y0-v*h,stroke:GRID}),sv(s,"text",{x:54,y:y0-v*h+6,"text-anchor":"end",class:"ax"},v);sv(s,"text",{x:66,y:22,class:"ax"},"thickness of the front bar (mm)");
 const L=B.lim;sv(s,"path",{d:`M${fx(L[0][0])} ${y0-L[0][1]*h}L${fx(L[2][0])} ${y0-L[2][1]*h}V${y0-11.4*h}H${fx(L[0][0])}Z`,fill:"#f6e0de"});sv(s,"text",{x:fx(46),y:y0-10.2*h,"text-anchor":"middle",class:"ax",fill:RD},"next board’s solder pins");
 for(const [x,l] of [[-104,"hinge"],[-40,"hub"],[0,"board’s edge"],[64,"connector"]])sv(s,"text",{x:fx(x),y:y0+30,"text-anchor":"middle",class:"ax"},l);
 const P=[["flat",MUT,4,"12 7","flat 3/16 in",-86,3.3],["curved",ORG,4,"","curved back",24,4.0],["tapered",GRN,6,"","one straight taper",-84,8.7]].map(([k,c,w,d,t,x,y])=>{sv(s,"text",{x:fx(x),y:y0-y*h,class:"tx b",fill:c},t);const p=sv(s,"path",{d:pathd(X.map((x,i)=>[fx(x),y0-B[k][i]*h])),fill:"none",stroke:c,"stroke-width":w});const n=p.getTotalLength();if(d&&!STILL){p.setAttribute("stroke-dasharray",d);return[p,n,1]}if(d)p.setAttribute("stroke-dasharray",d);return[p,n,0]});
 anim(1.6,k=>P.forEach(([p,n,d],i)=>{if(d)return;const q=sm(Math.max(0,Math.min(1,k*1.6-i*.3)));p.setAttribute("stroke-dasharray",n*q+" "+n)}))}
'''
i = slides.index('{t:"A Second Strip Where It Bends"'); j = slides.index('{t:"The Force Limit"')
sC = slides[:i] + '''{t:"Thick at the Hub, Thin at the Tip",html:()=>`<svg id="shp" viewBox="0 0 900 380" style="position:absolute;left:40px;top:130px;width:900px;height:380px"></svg><div class="side" style="left:960px;top:128px;width:600px">${table([["","flat","<b>tapered</b>"],["Highest stress",...[0,2].map(i=>f0(N.bars[i].s)+" MPa")],["Flex at 72 N",...[0,2].map(i=>f1(N.bars[i].x)+" mm")],["To the next board",...[0,2].map(i=>f1(N.bars[i].g)+" mm")],["Both bars",...[0,2].map(i=>f0(N.bars[i].m)+" g")]].map((r,i)=>i?[r[0],r[1],"<b>"+r[2]+"</b>"]:r))}</div><div class="side notes" style="left:60px;top:560px;width:1480px"><ul><li>The best curve with the same room to the next board would be only 1 MPa lower. So: one straight cut, the same on both bars.</li><li>Cold-finished bar bows a little when one face is milled off, so the shop may have to straighten it.</li></ul></div>`,go:shapeDraw},
{t:"Making the Bars",tag:"saw, mill, drill press",html:()=>live("make","left:40px;top:110px;width:1060px;height:680px")+`<div class="side" style="left:1130px;top:190px;width:420px">${steps(["Saw the bar to length.","Mill the taper, vise tilted by 1.95°.","Drill, tap and countersink.","Two ½ in holes and a saw for the notch."])}<p class="cap2" style="text-align:left">Check the thickness with calipers, ±0.3 mm. Sand only to blend the start of the taper and to polish the notch.<br><br>Front bar shown. The back bar has the same taper and no notch.</p></div>`},
''' + slides[j:]
ROUND = r'''{t:"Sharp Corners Are Gone",tag:"highest stress: sharp corner → rounded",html:()=>live("round","left:40px;top:110px;width:980px;height:680px")+`<div class="side" style="left:1050px;top:112px;width:510px">${steps(N.round.map(r=>`${r[0]}: ${r[1]}<br><b>${r[2]} → ${r[3]} MPa</b>`),"click")}<p class="cap2" style="text-align:left;width:440px">At a sharp corner the result grows with a finer mesh. The first force analysis had stopped too early.</p></div>`},
'''
sC = cutout(sC, '{t:"Where the Lever Is Weakest"', '{t:"Protecting the Card"')
sC = sub(sC, ('Version D: the twist hub,<br>shaped for strength', 'Version C: the twist hub,<br>with tapered bars'), ('["","B","<b>D</b>"]', '["","B","<b>C</b>"]'), ('To decide: build version B, C or D?', 'Then: metal and plastic parts for the first tool.'), ('{t:"Factor of Safety"', ROUND + '{t:"Factor of Safety"'))
open("src/deck_C.js", "w").write(body(vC, sC, cC, "3.4").replace("${N.lines}", "${N.lines}"))
print(len(open("src/deck_D.js").read()), len(open("src/deck_C.js").read()))
