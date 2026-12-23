import META from "meta";
const LEVER="Lever with twist hub",BODY="Body with fixed grip";
// m = names in the CAD model, b = lines of the parts list
export const PARTS=[
{n:"Back bar",m:["Back bar"],bC:[11],b:[11,12],q:"1 bar with 1 strip",dC:"Goes behind the motherboard and takes the reaction, so the board is squeezed and never bent. One piece, tapered from the hub to the tip.",qC:"1",d:"Goes behind the motherboard and takes the reaction, so the board is squeezed and never bent. A second strip is glued on where the bar bends most."},
{n:"Front bar",m:["Front bar"],bC:[10],b:[10,12],q:"1 bar with 1 strip",dC:"Carries the card and pushes it on. One piece, tapered from the hub to the tip, with a notch that keeps the steel clear of the regulator and the power monitor.",qC:"1",d:"Carries the card and pushes it on. The notch keeps the steel clear of the regulator and the power monitor."},
{n:"Body with fixed grip",m:[BODY],bC:[1],b:[1],d:"The finger loop. Screwed to the back bar with two M4 screws into brass inserts."},
{n:"Lever with twist hub",m:[LEVER],bC:[2],b:[2],d:"The thumb loop. Its hub is a steep ten-start screw: 22 degrees of squeeze pull the two bars together."},
{n:"Jaw block",m:["Jaw block"],bC:[3],b:[3],d:"The nut for the hub's thread. Four screws hold it to the front bar."},
{n:"Latch slide with finger tab",m:["Latch slide with finger tab"],bC:[4],b:[4],d:"Holds the front end of the card. Pull the red tab and the card is free."},
{n:"Push pads with far hook",m:["Push pads with far hook"],bC:[5],b:[5],d:"The only faces that press on the card. They sit on bare board, right over the connector, on both sides of the memory chip."},
{n:"Anvil pad",m:["Anvil pad"],bC:[6],b:[6],d:"Rests against the back of the motherboard behind the connector."},
{n:"Front anvil with deep stop",m:["Front anvil with deep stop"],bC:[7],b:[7],d:"Finds the front edge of the motherboard, so the tool stops in the right place by itself."},
{n:"Foot rail",m:["Foot rail"],bC:[12],b:[13],d:"Bent from sheet steel. Guides the tool along the edge of the SCROD board."},
{n:"Foot rail cover",m:["Foot rail cover"],bC:[8],b:[8],d:"Keeps the steel of the foot rail away from the board."},
{n:"Foot rail shoe",m:["Foot rail shoe"],bC:[9],b:[9],d:"Slides on the motherboard under the foot rail."},
{n:"Pivot standoff and washers",m:["Pivot standoff 6-32 x 3/8","Washers under the standoff (2)"],bC:[16,19],b:[17,20],q:"1 standoff, 2 washers",d:"The axle of the lever."},
{n:"Pivot top screw",m:["Pivot top screw 6-32 x 3/16 and washer"],bC:[17],b:[18],d:"Keeps the lever on its axle."},
{n:"Pivot flat-head screw",m:["Pivot flat-head screw 6-32 x 1/2"],bC:[18],b:[19],d:"Holds the axle to the back bar from behind."},
{n:"Hinge screws",m:["Hinge screws M4 x 25 flat head"],bC:[20],b:[21],d:"Join the two bars at the rear. Tightened until the bars are 14.45 mm apart, which sets the force limit."},
{n:"Body screws",m:["Body screws M4 x 16 flat head"],bC:[21],b:[22],d:"Hold the body to the back bar."},
{n:"Threaded inserts",m:["Threaded inserts M4 x 8.1"],bC:[22],b:[23],d:"Melted into the body with a soldering iron."},
{n:"Jaw block screws",m:["Jaw block screws M3 x 12 button head"],bC:[23],b:[25],q:"4",d:"Hold the jaw block to the front bar."},
{n:"Latch screw",m:["Latch screw M3 x 12 button head and washer"],bC:[24,25],b:[25,26],q:"1 screw, 1 washer",d:"The latch slide hangs on it and still slides freely."},
{n:"Foot rail screws",m:["Foot rail screws M3 x 8 and washers"],bC:[23,25],b:[24,26],q:"2 screws, 2 washers",d:"Hold the foot rail to the edge of the back bar."},
{n:"Hinge springs",m:["Limiter spring 1","Limiter spring 2"],bC:[13],b:[14],d:"The force limit. At about 72 N on the card they give way, so the card never sees much more."},
{n:"Return spring and lift spring",m:["Return spring","Lift spring"],bC:[14],b:[15],d:"One opens the grips, the other lifts the front bar."},
{n:"Latch spring",m:["Latch spring"],bC:[15],b:[16],d:"Pushes the latch shut."},
{n:"SRAM card",m:[],card:1,k:"SRAM expansion card, not part of the tool",d:"Drawn from the KiCad layout of the INA226 version: real tracks, pads and silk screen. 80 pins at 0.8 mm underneath."}];
if(META.ver=="C")for(const p of PARTS){if(p.bC)p.b=p.bC;if(p.dC)p.d=p.dC;if(p.qC)p.q=p.qC}
// how far each part moves when the tool is taken apart (mm, tool axes; the 4th number is the delay)
export const EXPL={"Front bar":[0,0,118],"Jaw block":[0,0,84],"Jaw block screws M3 x 12 button head":[0,0,58,.1],"Latch slide with finger tab":[0,0,94],"Latch spring":[0,0,94],"Latch screw M3 x 12 button head and washer":[0,0,64,.1],"Push pads with far hook":[0,0,88],"Hinge screws M4 x 25 flat head":[0,0,150,.05],[LEVER]:[0,0,36],"Pivot top screw 6-32 x 3/16 and washer":[0,0,56,.1],"Limiter spring 1":[0,0,30],"Limiter spring 2":[0,0,30],"Lift spring":[0,0,24],"Return spring":[0,0,20],"Pivot standoff 6-32 x 3/8":[0,0,13],"Washers under the standoff (2)":[0,0,5],[BODY]:[0,0,0],"Threaded inserts M4 x 8.1":[0,0,-16],"Body screws M4 x 16 flat head":[0,0,-66,.1],"Pivot flat-head screw 6-32 x 1/2":[0,0,-66,.1],"Back bar":[0,0,-34],"Anvil pad":[0,0,-16],"Front anvil with deep stop":[0,0,-16],"Foot rail":[0,-46,-34],"Foot rail cover":[0,-46,-24],"Foot rail shoe":[0,-46,-43],"Foot rail screws M3 x 8 and washers":[0,-74,-34,.1],card:[0,0,-4]};
// crate: what a group is and where it goes when the crate is taken apart (room axes: right, front, up)
export const CRATE={
"Rack posts":{n:"Rack posts",d:"Cut off above the patch panel here; the real ones go on to 1.8 m.",ex:[0,-60,0]},
"Front frame":{n:"Front frame",d:"Aluminium frame that carries the front modules.",ex:[0,900,0]},
"Ribbon combs":{n:"Ribbon combs",d:"Bars that keep the ribbon cables in order.",ex:[0,900,-120]},
"Rear crate shell":{n:"Crate floor and flanges",ex:[0,-60,-190]},"Top cover":{n:"Perforated top cover",ex:[0,0,260]},"Side wall left":{n:"Side wall"},"Side wall right":{n:"Side wall"},
"Card rails":{n:"Card rails",d:"Hold the red card guides at the front and the rear.",ex:[0,0,130]},"Card guides":{n:"Card guides",d:"One pair for each of the 21 slots.",ex:[0,0,130]},
"Backplane":{n:"Backplane",d:"The board pattern is only representative.",ex:[0,-170,0]},"Backplane connectors":{n:"Backplane connectors",ex:[0,-170,0]},
"Power supplies":{n:"Power supplies",ex:[0,-420,0]},"Fiber tray and patch panel":{n:"Fiber tray and patch panel",ex:[0,60,230]},"Network and fiber cables":{n:"Network and fiber cables",d:"JTAG blue, timing burgundy, fiber aqua.",ex:[0,560,240]},"Conduits":{n:"Conduits",ex:[-330,0,0]},"High-voltage cables":{n:"High-voltage cables",ex:[0,900,0]},
"RTM supply board":{n:"RTM +5 V supply board",d:"New. Drawn from its KiCad layout.",ex:[0,-300,0]},"Fanout board":{n:"Fanout board",d:"New: one cable in, eight out. Drawn from its KiCad layout.",ex:[0,300,130]},"Power harness":{n:"Power harness",d:"New: +5 V from the RTM board to the fanout and on to the SRAM cards.",ex:[0,300,130]},
"Motherboard":{n:"Motherboard",d:"The surface pattern is only representative; size and place are measured."},"Readout cards":{n:"Readout cards",d:"Ten to a motherboard. The surface pattern is only representative.",ex:[0,0,0]},"SCROD":{n:"SCROD",d:"Sits in front of the SRAM card's connector, with two RJ45 jacks and the fiber.",ex:[0,190,0]},"Slot label":{n:"Board number",ex:[0,190,40]},"SRAM card":{n:"SRAM card",d:"New: the card that the tool pushes on and pulls off. Drawn from its KiCad layout.",ex:[0,95,0]},"Front module":{n:"Front module",ex:[0,430,0]},"Ribbon cables":{n:"Ribbon cables",ex:[0,430,0]}};
let X;export function buildAni(x){X=x}
const e=(t,a,b)=>1-X.ez(t,a,b),L=(t,n,p,d)=>({t,p:X.on(n,p),d}),lv=(u,v,z)=>[...X.lev(u,v,X.K.SEAT),z];
const CARD=(n,g)=>g=="card",TOOL=(n,g)=>g!="card"&&g!="mb";
const FR=["Front bar","Jaw block","Jaw block screws M3 x 12 button head","Latch slide with finger tab","Latch spring","Latch screw M3 x 12 button head and washer","Push pads with far hook"];
const ORDER=[["Back bar"],[BODY,"Threaded inserts M4 x 8.1","Body screws M4 x 16 flat head"],["Pivot standoff 6-32 x 3/8","Washers under the standoff (2)","Pivot flat-head screw 6-32 x 1/2",LEVER,"Pivot top screw 6-32 x 3/16 and washer","Limiter spring 1","Limiter spring 2","Lift spring","Return spring"],FR,[],["Hinge screws M4 x 25 flat head"],["Foot rail","Foot rail cover","Foot rail shoe","Foot rail screws M3 x 8 and washers","Anvil pad","Front anvil with deep stop"]],FIRST={};ORDER.forEach((l,i)=>l.forEach(n=>FIRST[n]=i));
const DUR=[0,5,8.5,7,6,6.2,7.4],AT=[0];DUR.forEach((d,i)=>AT.push(AT[i]+d));
function stage(i,ex,o){const H=78,E={};if(i<=3)FR.forEach(n=>E[n]=[0,0,H]);Object.assign(E,ex);X.pose(Object.assign({beta:i<4?X.K.SEAT+5.6/X.K.LEAD*360:X.K.SEAT,phi:0,card:null,ex:E},o||{}));X.show(n=>FIRST[n]!==undefined&&FIRST[n]<=i)}
const ASM=[null,
t=>stage(1,{[BODY]:[-10*e(t,.4,1.8),0,70*e(t,.4,1.8)],"Threaded inserts M4 x 8.1":[-10*e(t,.4,1.8),0,70*e(t,.4,1.8)],"Body screws M4 x 16 flat head":[0,0,-46*e(t,2.2,3.6)]}),
t=>{const s=60*e(t,.3,1.3);stage(2,{"Pivot standoff 6-32 x 3/8":[0,0,s],"Washers under the standoff (2)":[0,0,s],"Pivot flat-head screw 6-32 x 1/2":[0,0,-40*e(t,.8,1.8)],[LEVER]:[0,0,80*e(t,1.9,3.2)],"Pivot top screw 6-32 x 3/16 and washer":[0,0,60*e(t,3.4,4.5)],"Limiter spring 1":[0,0,60*e(t,4.8,5.8)],"Limiter spring 2":[0,0,60*e(t,5,6)],"Lift spring":[0,0,60*e(t,5.3,6.3)],"Return spring":[0,0,60*e(t,5.6,6.6)]})},
t=>{const H=78,g=(d,a,b)=>[0,0,H+d*e(t,a,b)],A=[0,0,H+60*e(t,0,1)];stage(3,{"Front bar":A,"Push pads with far hook":g(-34,.8,2),"Jaw block":g(-34,1.9,3.2),"Latch slide with finger tab":g(-34,1.9,3.2),"Latch spring":g(-34,1.9,3.2),"Jaw block screws M3 x 12 button head":g(-52,3.3,4.5),"Latch screw M3 x 12 button head and washer":g(-52,4.5,5.7)})},
t=>{const d=78*(1-Math.pow(X.ez(t,.4,4.6),.8)),E={};FR.forEach(n=>E[n]=[0,0,d]);stage(4,E,{beta:X.K.SEAT+Math.min(d,5.6)/X.K.LEAD*360})},
t=>{const b=X.path(t,[3.4,X.K.SEAT],[4.6,X.K.OPEN]);stage(5,{"Hinge screws M4 x 25 flat head":[0,0,60*e(t,.4,2.4)]},{beta:b,phi:b>X.K.SEAT+.01?null:0})},
t=>{const y=60*e(t,.4,1.8),E={};["Foot rail","Foot rail cover","Foot rail shoe"].forEach(n=>E[n]=[0,y,0]);E["Foot rail screws M3 x 8 and washers"]=[0,-60*e(t,1.8,3.2),0];E["Anvil pad"]=[60*e(t,3,4.4),0,0];E["Front anvil with deep stop"]=[110*e(t,3.2,4.6),0,0];stage(6,E,{beta:X.path(t,[4.8,X.K.SEAT],[5.8,X.K.OPEN]),phi:t>4.8?null:0})}];
const CAPS=[0,"1  Melt the two inserts into the body, then screw it to the back bar from behind","2  Standoff on two washers, lever over it, top screw, then the four springs","3  On the front bar: glue the pads, screw on the jaw block, hang the latch on its screw","4  Grease the thread and lower the front bar: the thread turns the lever","5  Hinge screws through the springs, until the bars are 14.45 mm apart","6  Foot rail with two screws, then glue on the ESD faces"];
const seg=t=>{let i=1;while(i<6&&t>=AT[i+1])i++;return[i,t-AT[i]]};
export const ANI={
squeeze:{name:"Squeeze",dur:7,hold:.3,cam:{t:[-52,20,0],a:-.55,e:.62,h:250},
 run(t){const K=X.K,b=X.path(t,[.8,K.OPEN],[2.8,K.SHUT],[3.8,K.SHUT],[5.8,K.OPEN]);X.pose({beta:b,card:b<K.SEAT+.2?"board":"jaw",force:0});X.show((n,g)=>TOOL(n,g)||(CARD(n,g)&&X.st.cardOn))},
 cap:t=>"The grips turn a steep thread, and the thread pulls the two bars together",
 labels:t=>[L("Thread hub",LEVER,[-40,10,6],[60,-120]),L("Hinge springs","Limiter spring 1",[0,-4,8],[-90,90])]},
on:{name:"Put a card on",dur:21,cam:{t:[-36,0,4],a:-.62,e:.60,h:330},crate:{t:[-50,10,6],a:-.50,e:.62,h:420},
 run(t){const K=X.K,OP=K.OPEN,SE=K.SEAT,CL=K.SHUT,out=-128,la=X.path(t,[.6,0],[1.4,1],[5,1],[5.6,0],[13,0],[13.8,1]),dx=X.path(t,[6,out],[8.8,0],[14,0],[15.2,K.DEEP],[17.2,K.DEEP],[20.4,out-10]),b=X.path(t,[9.2,OP],[11.2,CL],[12,CL],[12.9,SE-.4],[15.4,SE-.4],[16.8,OP]),onb=t>11,f=t>9&&b<SE?X.forceOf(b):0,off=X.path(t,[1.4,[-1.3,-62,-2.75]],[3,[-1.3,0,-2.75]],[3.8,[-1.3,0,-.46]],[4.6,[0,0,-.46]]);X.pose({beta:b,dx,latch:la,force:f,card:onb?"board":t<9.2?null:"jaw",cardOff:t<9.2?off:null});X.show(()=>true);this.f=f},
 cap(t){return t<5.8?"1  Pull the red tab, set the card in, let go":t<9?"2  Slide in until the tool stops at the edge of the board":t<12.2?"3  Squeeze until the grips stop: "+Math.round(this.f||0)+" N on the card":t<15.4?"4  Ease off, pull the tab, push 2.5 mm deeper":"5  Open the grips and slide out. The card stays"},
 labels:t=>t<5?[L("Pull here","Latch slide with finger tab",[-77,28,7],[-70,-80])]:[]},
off:{name:"Take a card off",dur:17,cam:{t:[-36,0,4],a:-.62,e:.60,h:330},crate:{t:[-50,10,6],a:-.50,e:.62,h:420},
 run(t){const K=X.K,OP=K.OPEN,SE=K.SEAT,out=-128,la=X.path(t,[.4,0],[1.1,1],[7,1],[7.8,0]),dx=X.path(t,[1.2,out],[4.2,K.DEEP],[8.2,K.DEEP],[9.6,0],[13.4,0],[16.6,out-10]),b=X.path(t,[4.6,OP],[6.4,SE-.4],[10.4,SE-.4],[12.6,OP]),lift=t>10.4&&(b>SE+1||t>12);X.pose({beta:b,dx,latch:la,card:lift?null:"board",cardOff:lift?[0,0,-.46]:null});X.show(()=>true)},
 cap:t=>t<4.4?"1  Tab pulled, grips open: slide all the way in":t<6.8?"2  Close the grips until the pads touch":t<10.2?"3  Let go of the tab and draw back until it stops: hook and latch are under the card":"4  Open the grips: they lift the card off. Slide out"},
assembly:{name:"Assembly",dur:AT[7],hold:1.6,cam:{t:[-52,14,22],a:-.62,e:.5,h:330},
 run(t){const [i,u]=seg(t);ASM[i](u)},cap:t=>CAPS[seg(t)[0]],labels:t=>{const [i]=seg(t);return i==5?[L("14.45 mm between the bars","Back bar",[-113,-11,X.K.ZB1],[-60,110])]:[]}}};
