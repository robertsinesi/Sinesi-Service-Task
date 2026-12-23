// the drawing machine: light worked out beforehand by the path tracer, studio reflections blurred beforehand,
// surfaces worked out per pixel, and a see-through skeleton of the same model. Made to run on a laptop without a graphics card:
// moving pictures are drawn smaller and enlarged, standing pictures are drawn in full and averaged over several frames.
import * as THREE from "three";
export const V3=(x,y,z)=>new THREE.Vector3(x,y,z);
export const clamp=(x,a,b)=>Math.max(a,Math.min(b,x)),sm=(x,a,b)=>{const t=clamp((x-a)/(b-a),0,1);return t*t*(3-2*t)};
const LMAX=3,HF=THREE.HalfFloatType,LN=THREE.LinearFilter;
const VERT=K=>`precision highp float;
in vec3 position;
#ifdef SPRING
uniform vec4 uCoil; // radius, wire radius, turns, length
uniform float uWr;
#else
in vec3 normal;
#endif
#ifdef UV
in vec2 uv;out vec2 vQ;
#endif
#ifdef LIT
in vec2 uv1;out vec2 vL;out vec3 vNo;
#endif
#ifdef COL
in vec3 color;out vec3 vC;
#endif
uniform mat4 modelMatrix,viewMatrix,projectionMatrix;out vec3 vP,vN;
#ifdef BEND
uniform float uF,uS,wB[${K.wf.length}];
float bend(float x){float q=clamp((x-(${K.bx[0].toFixed(3)}))/${K.bx[1].toFixed(4)},0.,${(K.wf.length-1.001).toFixed(3)});int i=int(q);return mix(wB[i],wB[i+1],q-float(i))*uF*.001
#if BEND==1
-uS*clamp((${K.HUB[0].toFixed(1)}-x)/${K.c.toFixed(1)},0.,2.)
#endif
;}
#endif
void main(){
#ifdef SPRING
float t=position.x,a=position.y,w=uWr*2.,n=uCoil.z,L=uCoil.w,pi=(L-3.*w)/(n-2.),r=uCoil.x;
float z=t<=1.?w*.5+w*t:t>=n-1.?L-w*.5-w*(n-t):1.5*w+pi*(t-1.),dz=t<=1.||t>=n-1.?w:pi,p2=6.2831853;vec3 nr=vec3(cos(p2*t),sin(p2*t),0.),T=normalize(vec3(-nr.y*r*p2,nr.x*r*p2,dz)),b=normalize(cross(T,nr)),normal=position.z>.5?T*(t>1.?1.:-1.):nr*cos(a)+b*sin(a);
vec3 p=vec3(nr.xy*r,z)+(position.z>1.5?vec3(0.):uWr*(nr*cos(a)+b*sin(a)));
#else
vec3 p=position;
#endif
#ifdef BEND
p.z+=bend(p.x);
#endif
#ifdef UV
vQ=uv;
#endif
#ifdef LIT
vL=uv1;vNo=normal;
#endif
#ifdef COL
vC=color;
#endif
vec4 q=modelMatrix*vec4(p,1.);vP=q.xyz;vN=mat3(modelMatrix)*normal;gl_Position=projectionMatrix*viewMatrix*q;}`;
const SURF={
petgS:`{vec2 q=vQ*uTile;float y=q.y/.2,w=fwidth(y),i=floor(y),f=fract(y)-.5,on=1.-smoothstep(.15,.42,w),r=hh1(i),r2=hh1(i+.5);vec3 lo=texture(tN,q*vec2(.09,.13)/64.).rgb,l2=texture(tN,q*vec2(.2,.6)/64.).rgb;float gr=0.;
if(on>0.){vec3 na=textureLod(tN,vec2(q.x*.35,i*.71)/64.,0.).rgb,nb=textureLod(tN,vec2(q.x*2.6,i*1.31)/64.,0.).rgb;float wob=(na.r-.5)*.5+(nb.r-.5)*.35;pS.y=(sin(6.28318*(f+.04*wob))*.36+(r-.5)*.10)*on;pS.x=(na.g-.5)*.05*on;gr=smoothstep(.30,.5,abs(f));}
pS.x+=(lo.r*.6+l2.r*.4-.5)*.02;pD=1.-.20*gr*on;pD*=1.-.05*(r2-.5)*mix(1.,.35,smoothstep(1.,4.,w));pR=(r-.5)*.10*on+(1.-on)*.13+(lo.g*.6+l2.g*.4-.5)*.12+gr*.12*on;}`,
petgF:`{vec2 q=vQ*uTile;vec2 p=vec2(q.x+q.y,q.y-q.x)*.70711;float y=p.y/.42,w=fwidth(y),i=floor(y),f=fract(y)-.5,on=1.-smoothstep(.15,.42,w),r=hh1(i+7.);vec3 lo=texture(tN,q*.10/64.).rgb,l2=texture(tN,q*.21/64.+.3).rgb;vec3 l=lo*.6+l2*.4;float gr=0.;
if(on>0.){pS=vec2(-.70711,.70711)*(sin(6.28318*f)*.20+(r-.5)*.08+(textureLod(tN,vec2(p.x*.5,i)/64.,0.).r-.5)*.10)*on;gr=smoothstep(.36,.5,abs(f));}
pS+=(l.rg-.5)*.05;pD=1.-.13*gr*on;pR=(r-.5)*.10*on+(1.-on)*.09+(l.b-.5)*.16+gr*.14*on;}`,
steel:`{vec2 q=vQ*uTile;float fw=length(fwidth(q));vec3 a=texture(tN,vec2(q.x*.010,q.y*.62)/64.).rgb,b=texture(tN,vec2(q.x*.022+3.1,q.y*2.6)/64.).rgb,c=texture(tN,vec2(q.x*.08+6.2,q.y*12.)/64.).rgb,d=texture(tN,vec2(q.x*.30+9.3,q.y*48.)/64.).rgb;vec4 on=1.-smoothstep(.25,.9,fw*vec4(.62,2.6,12.,48.)),am=vec4(.034,.040,.050,.060);
float s=dot((vec4(a.g,b.g,c.g,d.g)-.5)*am*on,vec4(2.7)),al=dot((vec4(a.r,b.r,c.r,d.r)-.5)*on,vec4(.30,.36,.26,.14));pR=dot((1.-on)*am,vec4(.45));
vec3 t=vec3(0.);if(fw<.22)t=scr(q,17.,.045,fw)*(1.-smoothstep(.12,.22,fw));pS=vec2(0.,s)+t.yz*.20;vec3 l=texture(tN,q*.055/64.).rgb*.6+texture(tN,q*.12/64.+.2).rgb*.4;pR+=(l.r-.5)*.028+smoothstep(.40,.80,l.g)*.006+t.x*.08;pD=1.+al-smoothstep(.4,.8,l.g)*.015-.03*(texture(tN,q*.4/64.).r-.5)-t.x*.08;}`};
const FRAG=`precision highp float;precision highp samplerCube;
in vec3 vP,vN;layout(location=0) out vec4 O;
uniform vec3 cameraPosition,uBase,uC,uFar,uSH[9],uGlow;uniform vec4 uTint;uniform float uMetal,uRough,uKE,uR,uDim,uOpen,uW,uLift,uAl;uniform samplerCube uEnv;uniform mat3 uER;uniform sampler2D tN;
#ifdef UV
in vec2 vQ;uniform vec2 uTile;
#endif
#ifdef TEX
uniform sampler2D tMap;
#ifdef TNR
uniform sampler2D tNor;uniform float uNs;
#endif
#ifdef TMR
uniform sampler2D tMR;
#endif
#endif
#ifdef LIT
in vec2 vL;in vec3 vNo;uniform sampler2D tA,tB;uniform float uX,uAmb,uFree;
#endif
#ifdef COL
in vec3 vC;
#endif
#ifdef CUT
uniform vec4 uPl;uniform vec3 uCap;
#endif
float hh1(float n){return fract(sin(n*127.1)*43758.5453);}float hh2(vec2 p){p=fract(p*vec2(.1031,.1030));p+=dot(p,p.yx+33.33);return fract((p.x+p.y)*p.x);}
#ifdef SCR
vec3 scr(vec2 q,float s,float w,float fw){vec2 c=floor(q/s);float d=0.;vec2 sl=vec2(0.);for(int j=-1;j<=1;j++)for(int i=-1;i<=1;i++){vec2 g=c+vec2(float(i),float(j));float r=hh2(g+3.7);if(r<=.17){vec2 o=(g+vec2(hh2(g+11.),hh2(g+23.)))*s;float an=(hh2(g+31.)-.5)*(r<.025?3.:.34),L=s*(.20+.55*hh2(g+41.));vec2 t=vec2(cos(an),sin(an)),n=vec2(-t.y,t.x),p=q-o;float a=dot(p,t),b=dot(p,n)+.012*s*sin(a*1.7/s+r*20.),ww=max(w,fw*.6),k=exp(-b*b/(ww*ww))*smoothstep(L,L*.6,abs(a))*w/ww;d+=k;sl+=n*(-b/ww)*k*1.6;}}return vec3(d,sl);}
#endif
vec3 sh(vec3 n){n=uER*n;return max(uSH[0]*.282095+(uSH[1]*n.y+uSH[2]*n.z+uSH[3]*n.x)*.488603+(uSH[4]*(n.x*n.y)+uSH[5]*(n.y*n.z)+uSH[7]*(n.x*n.z))*1.092548+uSH[6]*(.315392*(3.*n.z*n.z-1.))+uSH[8]*(.546274*(n.x*n.x-n.y*n.y)),vec3(.004));}
// the soft boxes stand about 1.3 m away, so what a face mirrors changes along the part
vec3 env(vec3 P,vec3 d,float r){float b=dot(P,d),c=dot(P,P)-uR*uR;vec3 w=uER*(P+d*(-b+sqrt(max(b*b-c,0.))));return textureLod(uEnv,w,max(r*6.-1.,0.)).rgb;}
void main(){
#ifdef CUT
if(dot(vP,uPl.xyz)+uPl.w<0.)discard;
#endif
vec3 V=normalize(cameraPosition-vP),Ng=normalize(vN);if(!gl_FrontFacing)Ng=-Ng;vec3 N=Ng,col=uBase;float me=uMetal,ro=uRough;vec3 Tw=vec3(0.),Bw=vec3(0.);
#ifdef COL
col*=vC;
#endif
#ifdef UV
{vec3 a=dFdx(vP),b=dFdy(vP);vec2 c=dFdx(vQ),d=dFdy(vQ);float g=c.x*d.y-d.x*c.y;Tw=(a*d.y-b*c.y);Bw=(b*c.x-a*d.x);float s=g<0.?-1.:1.,m=max(length(Tw),length(Bw));if(m>0.){Tw=Tw/max(length(Tw),1e-9)*s;Bw=Bw/max(length(Bw),1e-9)*s;}
#ifdef TEX
vec4 q=texture(tMap,vQ);col*=q.rgb;
#ifdef MASK
if(q.a<.5)discard;
#endif
#ifdef TMR
vec3 z=texture(tMR,vQ).rgb;ro*=z.g;me*=z.b;
#endif
#ifdef TNR
vec3 nm=texture(tNor,vQ).xyz*2.-1.;nm.xy*=uNs;N=normalize(Tw*nm.x-Bw*nm.y+Ng*nm.z);
#endif
#else
vec2 pS=vec2(0.);float pR=0.,pD=1.;
/*SURF*/
col*=pD;ro=ro+pR;N=normalize(Ng-Tw*pS.x-Bw*pS.y);
#endif
}
#endif
col=mix(col,uTint.rgb,uTint.a);me*=1.-uTint.a;ro=clamp(ro,.09,1.);float nv=max(dot(N,V),1e-3);vec3 E0=sh(Ng),E;float oc;
#ifdef LIT
vec3 l0=texture(tA,vL).rgb,l1=uAmb>0.?l0:texture(tB,vL).rgb;const float LM=${(LMAX*Math.PI).toFixed(4)};
if(uAmb>0.)E=mix(l0*l0*LM*(1.-uAmb*.4)+E0*uKE*uAmb,E0*uKE*.72,uW);else{float k=max(uW,uLift);E=mix(l0*l0,l1*l1,k)*LM+E0*(.012+.10*k)*uKE;}
if(uX>.5){vec3 no=normalize(vNo)*(gl_FrontFacing?1.:-1.);oc=clamp(dot(l1*l1,vec3(.3333))*LM/max(dot(sh(vec3(no.x,no.z,-no.y)),vec3(.3333))*uKE,.03),0.,1.);E=E0*uKE*(oc*.82+.03);oc*=.85;}
else oc=clamp(dot(E,vec3(.3333))/max(dot(E0,vec3(.3333))*uKE,.03),0.,1.);
if(uFree>0.&&uAmb<=0.)E=mix(E,E0*uKE*(.10+.86*smoothstep(.01,.30,oc)),uFree);
#else
oc=uOpen;E=E0*uOpen*uKE;
#endif
#if defined(UV)
E*=clamp(sh(N)/max(E0,vec3(.02)),.35,2.2);
#endif
float so=clamp(pow(nv+oc,exp2(-16.*ro-1.))-1.+oc,0.,1.);vec3 Pw=vP-uC,rad,R=reflect(-V,N);
#ifdef BRUSH
{vec3 B=normalize(cross(N,Tw));float al=max(.012,ro*ro),asp=.57,wd=al/asp;float r=sqrt(al*asp);rad=vec3(0.);float w=0.;for(int i=-2;i<=2;i++){float x=float(i)*.62;vec3 H=normalize(N+B*(wd*x)),L=reflect(-V,H);float k=exp(-x*x*.9)*max(dot(L,N),0.);rad+=k*env(Pw,L,r);w+=k;}rad/=max(w,1e-3);}
#else
rad=env(Pw,me>.5?R:normalize(mix(R,N,ro*ro*ro*ro)),ro);
#endif
rad*=so;vec3 f0=mix(vec3(.045),col,me);vec4 rr=ro*vec4(-1.,-.0275,-.572,.022)+vec4(1.,.0425,1.04,-.04);float a4=min(rr.x*rr.x,exp2(-9.28*nv))*rr.x+rr.y;vec2 ab=vec2(-1.04,1.04)*a4+rr.zw;
vec3 fs=f0*ab.x+ab.y;float em=1.-ab.x-ab.y;vec3 fa=f0+(1.-f0)*.047619,fm=fs*fa/(1.-em*fa)*em,Ei=E*.318310;vec3 c=rad*fs+fm*Ei+col*(1.-me)*(1.-fs-fm)*Ei;
#ifdef COL
c=pow(vC,vec3(1.12))*(.24+.68*clamp(dot(sh(N),vec3(.3333))/3.8,0.,1.15))+.04*pow(max(dot(R,normalize(vec3(-.4,.8,.45))),0.),12.);
#endif
float ri=1.-nv;c+=uGlow*(.22+1.5*ri*ri);
#ifdef CUT
if(!gl_FrontFacing){float h=abs(fract((gl_FragCoord.x+gl_FragCoord.y)/14.)-.5);c=uCap*(.45+.55*smoothstep(.10,.16,h))*.62;}
#endif
c=mix(uFar,c,uDim);O=vec4(c*uAl,uAl);}`;
const AGX=`vec3 agx(vec3 c){const mat3 A=mat3(vec3(.856627153315983,.137318972929847,.11189821299995),vec3(.0951212405381588,.761241990602591,.0767994186031903),vec3(.0482516061458583,.101439036467562,.811302368396859));const mat3 B=mat3(vec3(1.1271005818144368,-.1413297634984383,-.14132976349843826),vec3(-.11060664309660323,1.157823702216272,-.11060664309660294),vec3(-.016493938717834573,-.016493938717834257,1.2519364065950405));const mat3 T=mat3(vec3(.6274,.0691,.0164),vec3(.3293,.9195,.0880),vec3(.0433,.0113,.8956));const mat3 I=mat3(vec3(1.6605,-.1246,-.0182),vec3(-.5876,1.1329,-.1006),vec3(-.0728,-.0083,1.1187));
c=A*(T*c);c=clamp((log2(max(c,1e-10))+12.47393)/16.5,0.,1.);vec3 x2=c*c,x4=x2*x2;c=15.5*x4*x2-40.14*x4*c+31.96*x4-6.868*x2*c+.4298*x2+.1191*c-.00232;
c=pow(max(c,vec3(0.)),vec3(1.884));float l=dot(c,vec3(.2126,.7152,.0722));c=l+(c-l)*1.084;c=pow(max(B*c,vec3(0.)),vec3(2.2));c=clamp(I*c,0.,1.);return mix(c*12.92,1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055,step(.0031308,c));}`;
export class Stage{
 constructor(canvas,K,o={}){this.K=K;const g=this.g=canvas.getContext("webgl2",{alpha:false,antialias:false,depth:false,stencil:false,preserveDrawingBuffer:!!o.keep,powerPreference:"high-performance"});if(!g)throw Error("no WebGL2");
  const R=this.R=new THREE.WebGLRenderer({canvas,context:g});R.autoClear=false;R.toneMapping=THREE.NoToneMapping;R.outputColorSpace=THREE.LinearSRGBColorSpace;R.info.autoReset=false;R.debug.checkShaderErrors=!!o.debug;R.setOpaqueSort((a,b)=>a.renderOrder-b.renderOrder||(a.object.crateMesh&&b.object.crateMesh?a.material.id-b.material.id:0)||a.z-b.z);
  this.tq=g.getExtension("EXT_disjoint_timer_query_webgl2");this.qq=[];this.ms=0;this.nq=0;
  const U=v=>({value:v});this.scene=new THREE.Scene();this.scene.matrixWorldAutoUpdate=false;this.cam=new THREE.PerspectiveCamera(28,1,1,9000);this.u0=U(0);this.u1=U(1);
  this.G={uLift:U(0),uKE:U(1),uR:U(1480),uC:U(V3(-50,12,-30)),uFar:U(new THREE.Color(0,0,0)),uSH:U([...Array(9)].map(()=>V3(0,0,0))),uEnv:U(null),uER:U(new THREE.Matrix3()),uPl:U(new THREE.Vector4(0,0,0,0)),uFree:U(0),tN:U(null)};this.uF=U(0);this.uS=U(0);this.uWf=U(new Float32Array(K.wf));this.uWb=U(new Float32Array(K.wb));
  this.n=0;this.max=14;this.radius=220;this.split=1;this.scale=1;this.lod=0;this.meshes=[];this.vs=VERT(K);
  // paper: only darkens, by a shadow drawn from above and blurred the more the higher the part is
  const F=this.fsz=320,T=()=>new THREE.WebGLRenderTarget(F,F,{depthBuffer:false,minFilter:LN,magFilter:LN,generateMipmaps:false});this.s0=T();this.s1=T();this.topCam=new THREE.OrthographicCamera(-1,1,1,-1,0,1);this.uH=U(0);
  this.floorMat=new THREE.ShaderMaterial({transparent:true,depthWrite:false,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneMinusSrcAlphaFactor,uniforms:{s:U(null),k:U(1)},vertexShader:"varying vec2 u;void main(){u=uv;gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position,1.);}",fragmentShader:"varying vec2 u;uniform sampler2D s;uniform float k;void main(){vec4 q=texture2D(s,u);float e=smoothstep(0.,.12,min(min(u.x,1.-u.x),min(u.y,1.-u.y)));float v=(1.-.90*q.r)*(1.-.70*q.g)*(1.-.52*q.b)*(1.-.36*q.a);gl_FragColor=vec4(0.,0.,0.,(1.-v)*e*k);}"});
  this.floor=new THREE.Mesh(new THREE.PlaneGeometry(1,1),this.floorMat);this.floor.rotation.x=-Math.PI/2;this.floor.renderOrder=-5;this.scene.add(this.floor);
  this.qs=new THREE.Scene();this.qc=new THREE.OrthographicCamera(-1,1,1,-1,0,1);const tri=new THREE.BufferGeometry();tri.setAttribute("position",new THREE.BufferAttribute(new Float32Array([-1,-1,0,3,-1,0,-1,3,0]),3));this.quad=new THREE.Mesh(tri);this.quad.frustumCulled=false;this.qs.add(this.quad);
  const M=(f,un)=>new THREE.ShaderMaterial({vertexShader:"varying vec2 u;void main(){u=position.xy*.5+.5;gl_Position=vec4(position.xy,0.,1.);}",fragmentShader:"varying vec2 u;\n"+f,uniforms:un,depthTest:false,depthWrite:false,blending:THREE.NoBlending}),v2=()=>new THREE.Vector2();
  this.mBlur=M("uniform sampler2D a;uniform vec2 d;uniform vec4 r;void main(){vec4 s=texture2D(a,u);float w=1.;for(int i=1;i<=6;i++){float x=float(i)/6.,g=exp(-3.*x*x);w+=2.*g;vec2 e=d*x;s.r+=g*(texture2D(a,u+e*r.r).r+texture2D(a,u-e*r.r).r);s.g+=g*(texture2D(a,u+e*r.g).g+texture2D(a,u-e*r.g).g);s.b+=g*(texture2D(a,u+e*r.b).b+texture2D(a,u-e*r.b).b);s.a+=g*(texture2D(a,u+e*r.a).a+texture2D(a,u-e*r.a).a);}gl_FragColor=s/w;}",{a:U(null),d:U(v2()),r:U(new THREE.Vector4())});
  this.mMix=M("uniform sampler2D a,b;uniform float k;void main(){gl_FragColor=mix(texture2D(a,u),min(texture2D(b,u),vec4(40.)),k);}",{a:U(null),b:U(null),k:U(1)});
  this.mOut=M(`uniform sampler2D a,f,b,b2,z;uniform float ex,bl,vg,fd,ap,near,far,fade,sp,xb,raw;uniform vec3 c0,c1,s0,s1;uniform vec2 res,mid;${AGX}
float lin(vec2 p){float d=texture2D(z,p).r*2.-1.;return 2.*near*far/(far+near-d*(far-near));}float coc(float d){return (d-fd)/d*ap*res.y;}float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}
void main(){vec4 q=texture2D(a,u);bool sk=u.x>sp;
if(ap>0.&&!sk){float cc=abs(coc(lin(u)));for(int i=0;i<8;i++){float t=float(i)*2.39996,r=.012*sqrt((float(i)+.5)/8.);vec2 o=vec2(cos(t)*res.y/res.x,sin(t))*r;float n=-coc(lin(u+o));if(n>r*res.y*.9)cc=max(cc,n);}q=mix(q,texture2D(f,u),smoothstep(.8,2.6,cc));}
vec2 p=(u-mid)*vec2(res.x/res.y,1.)/max(1.,.62*res.x/res.y);float rr=smoothstep(.0,1.,length(p*vec2(.95,1.15)));vec3 c;
if(sk){vec3 g=q.rgb+(bl+xb>0.?texture2D(b,u).rgb*.55+texture2D(b2,u).rgb*.5:vec3(0.))*xb;c=mix(s0,s1,rr);c=1.-(1.-c)*exp(-g);}
else{float al=clamp(q.a,0.,1.);c=al>0.?q.rgb/max(al,1e-4):vec3(0.);vec3 gl=vec3(0.);if(bl>0.)gl=(texture2D(b,u).rgb*.55+texture2D(b2,u).rgb*.45)*bl;c=raw>.5?mix(c*12.92,1.055*pow(max(c,vec3(0.)),vec3(1./2.4))-.055,step(.0031308,c)):agx((c+gl)*ex);vec3 bg=mix(c0,c1,rr);if(bl>0.){vec3 e=agx(gl*ex);bg=1.-(1.-bg)*(1.-max(e-agx(vec3(0.)),0.));}c=mix(bg,c,al);}
{vec2 w=(u-.5)*vec2(1.,.92);c*=1.-(sk?.3:vg)*smoothstep(.18,.62,dot(w,w)*1.6);}c*=fade;gl_FragColor=vec4(c+(h(gl_FragCoord.xy)-.5)/220.,1.);}`,{a:U(null),f:U(null),b:U(null),b2:U(null),z:U(null),bl:U(0),xb:U(0),vg:U(0),fd:U(500),ap:U(0),near:U(1),far:U(2),fade:U(1),ex:U(2.366),sp:U(1),raw:U(0),c0:U(new THREE.Color()),c1:U(new THREE.Color()),s0:U(new THREE.Color()),s1:U(new THREE.Color()),res:U(v2()),mid:U(new THREE.Vector2(.5,.6))});
  // the last step while something moves: smooths the steps along edges, enlarges with a sharp filter, adds fine grain
  this.mUp=M(`uniform sampler2D a;uniform vec2 px;uniform float one;float h(vec2 p){return fract(sin(dot(p,vec2(12.9898,78.233)))*43758.5453);}float lu(vec3 c){return dot(c,vec3(.299,.587,.114));}
void main(){vec3 m=texture2D(a,u).rgb;float M=lu(m),A=lu(texture2D(a,u+vec2(-.75,-.75)*px).rgb),B=lu(texture2D(a,u+vec2(.75,-.75)*px).rgb),C=lu(texture2D(a,u+vec2(-.75,.75)*px).rgb),D=lu(texture2D(a,u+vec2(.75,.75)*px).rgb),lo=min(M,min(min(A,B),min(C,D))),hi=max(M,max(max(A,B),max(C,D)));vec3 r;
if(hi-lo>max(.035,hi*.09)){vec2 d=vec2(-((A+B)-(C+D)),(A+C)-(B+D));float q=max((A+B+C+D)*.03,.0078),k=1./(min(abs(d.x),abs(d.y))+q);d=clamp(d*k,-6.,6.)*px;vec3 e=.5*(texture2D(a,u-d/6.).rgb+texture2D(a,u+d/6.).rgb),f=e*.5+.25*(texture2D(a,u-d*.5).rgb+texture2D(a,u+d*.5).rgb);float l=lu(f);r=l<lo||l>hi?e:f;}
else if(one>.5)r=m;else{vec2 p=u/px,c=floor(p-.5)+.5,f=p-c,w0=f*(-.5+f*(1.-.5*f)),w1=1.+f*f*(-2.5+1.5*f),w2=f*(.5+f*(2.-1.5*f)),w3=f*f*(-.5+.5*f),w=w1+w2,o=w2/w;vec2 q0=(c-1.)*px,q1=(c+o)*px,q3=(c+2.)*px;
r=texture2D(a,q1).rgb*(w.x*w.y)+texture2D(a,vec2(q0.x,q1.y)).rgb*(w0.x*w.y)+texture2D(a,vec2(q3.x,q1.y)).rgb*(w3.x*w.y)+texture2D(a,vec2(q1.x,q0.y)).rgb*(w.x*w0.y)+texture2D(a,vec2(q1.x,q3.y)).rgb*(w.x*w3.y);r/=w.x*w.y+(w0.x+w3.x)*w.y+w.x*(w0.y+w3.y);}
gl_FragColor=vec4(r+(h(gl_FragCoord.xy)-.5)/220.,1.);}`,{a:U(null),px:U(v2()),one:U(0)});
  this.mDof=M(`uniform sampler2D a,z;uniform vec2 px;uniform float near,far,fd,ap,hh;
float lin(vec2 p){float d=texture2D(z,p).r*2.-1.;return 2.*near*far/(far+near-d*(far-near));}float coc(float d){return clamp((d-fd)/d*ap*hh,-13.,13.);}
void main(){float zc=lin(u),cs=abs(coc(zc)),t=1.,r=.8,an=0.;vec4 c=min(texture2D(a,u),vec4(30.));
for(int i=0;i<40;i++){vec2 p=u+vec2(cos(an),sin(an))*px*r;vec4 s=min(texture2D(a,p),vec4(30.));float sd=lin(p),ss=abs(coc(sd));if(sd>zc)ss=clamp(ss,0.,cs*2.);c+=mix(c/t,s,smoothstep(r-.6,r+.6,ss));t+=1.;an+=2.39996;r+=2.0/r;}gl_FragColor=c/t;}`,{a:U(null),z:U(null),px:U(v2()),near:U(1),far:U(2),fd:U(500),ap:U(0),hh:U(400)});
  this.mBr=M(`uniform sampler2D a;uniform vec2 px;uniform float th,sp;void main(){vec3 s=vec3(0.);float t=u.x>sp?.25:th;for(int i=0;i<4;i++){vec2 o=vec2(i<2?-1.:1.,i==0||i==2?-1.:1.)*px;vec3 c=min(texture2D(a,u+o).rgb,vec3(24.));float l=max(c.r,max(c.g,c.b));s+=c*max(0.,l-t)/max(l,1e-3);}gl_FragColor=vec4(s*.25,1.);}`,{a:U(null),px:U(v2()),th:U(1.1),sp:U(1)});
  this.mGa=M("uniform sampler2D a;uniform vec2 d;void main(){vec4 s=texture2D(a,u);float w=1.;for(int i=1;i<=5;i++){float x=float(i)/5.,g=exp(-3.4*x*x);w+=2.*g;s+=g*(texture2D(a,u+d*x)+texture2D(a,u-d*x));}gl_FragColor=s/w;}",{a:U(null),d:U(v2())});
  this.xc=new THREE.Color("#a9d4ff");this.sk={};this.lineU={k:U(.5),c:U(this.xc)};
  this.lineMat=new THREE.ShaderMaterial({transparent:true,depthTest:false,depthWrite:false,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor,uniforms:this.lineU,vertexShader:"void main(){gl_Position=projectionMatrix*viewMatrix*modelMatrix*vec4(position,1.);}",fragmentShader:"uniform float k;uniform vec3 c;void main(){gl_FragColor=vec4(c*k,1.);}"});
  this.lines=new THREE.Scene();this.lines.matrixWorldAutoUpdate=false}
 // surfaces: o = {name, base, metal, rough, map, nor, mr, ns, lit:{L0,L1,amb}, uv, bend, spring, col, dim, uw, ux, open, cap, mask}
 material(o){const k=[],D={};let surf="";if(o.bend)D.BEND=o.bend;if(o.spring)D.SPRING=1;if(o.col)D.COL=1;if(o.lit)D.LIT=1;if(o.surf){D.UV=1;surf=SURF[o.surf];if(o.surf=="steel"){D.BRUSH=1;D.SCR=1}}else if(o.map||o.nor){D.UV=1;D.TEX=1;if(o.nor)D.TNR=1;if(o.mr)D.TMR=1;if(o.mask)D.MASK=1}
  const U=v=>({value:v}),b=o.base||[1,1,1],un=Object.assign({},this.G,{uBase:U(new THREE.Color(...b)),uMetal:U(o.metal||0),uRough:U(o.rough===undefined?.5:o.rough),uTile:U(new THREE.Vector2(...(o.tile||[1,1]))),uDim:o.dim||this.u1,uOpen:U(o.open===undefined?.62:o.open),uW:o.uw||U(0),uX:o.ux||this.u0,uAmb:U(o.lit&&o.lit.amb||0),uGlow:U(new THREE.Color(0,0,0)),uTint:U(new THREE.Vector4(0,0,0,0)),uAl:U(1),tMap:U(o.map||this.white1()),tNor:U(o.nor||null),tMR:U(o.mr||null),uNs:U(o.ns===undefined?1:o.ns),tA:o.lit?o.lit.L0:U(null),tB:o.lit?o.lit.L1||o.lit.L0:U(null),uCap:U(new THREE.Color(...(o.cap||b))),uF:this.uF,uS:this.uS,wB:o.bend==2?this.uWb:this.uWf,uCoil:o.coil||U(new THREE.Vector4()),uWr:U(o.wr||.5)});
  if(o.tool===false)un.uLift=this.u0;const m=new THREE.RawShaderMaterial({glslVersion:THREE.GLSL3,defines:D,uniforms:un,vertexShader:this.vs,fragmentShader:FRAG.replace("/*SURF*/",surf),side:o.two?THREE.DoubleSide:THREE.FrontSide});m.name=o.name||"";m.o=o;return m}
 white1(){if(!this.w1){this.w1=new THREE.DataTexture(new Uint8Array([255,255,255,255]),1,1);this.w1.needsUpdate=true}return this.w1}
 // section view: the same surface with a cutting plane, made when first needed
 cutOf(m){if(!m.cutM){const c=m.cutM=new THREE.RawShaderMaterial({glslVersion:THREE.GLSL3,defines:Object.assign({CUT:1},m.defines),uniforms:m.uniforms,vertexShader:m.vertexShader,fragmentShader:m.fragmentShader,side:THREE.DoubleSide});c.o=m.o}return m.cutM}
 alpha(m,a){const t=a<1;m.uniforms.uAl.value=a;if(m.transparent!==t){m.transparent=t;m.depthWrite=!t;m.blending=t?THREE.CustomBlending:THREE.NormalBlending;m.blendSrc=THREE.OneFactor;m.blendDst=THREE.OneMinusSrcAlphaFactor;m.needsUpdate=true}}
 add(mesh){this.meshes.push(mesh);mesh.matrixAutoUpdate=false}
 variant(set,m,mk){const d=m.defines||{},k=(d.BEND||0)+(m.o&&m.o.ghost?"g":"");let v=set[k];if(d.SPRING){v=m["_"+set.id];if(!v)v=m["_"+set.id]=mk(d,m.uniforms,m.o);return v}return v||(set[k]=mk(d,m.uniforms,m.o||{}))}
 skel(m){return this.variant(this.sk.id?this.sk:Object.assign(this.sk,{id:"sk"}),m,(d,u,o)=>{const D={};if(d.BEND)D.BEND=d.BEND;if(d.SPRING)D.SPRING=1;return new THREE.RawShaderMaterial({glslVersion:THREE.GLSL3,defines:D,uniforms:{uF:this.uF,uS:this.uS,wB:d.BEND==2?this.uWb:this.uWf,uCoil:u.uCoil,uWr:u.uWr,c:this.lineU.c,k:{value:d.SPRING?.5:o.ghost||1}},vertexShader:this.vs,fragmentShader:"precision highp float;in vec3 vP,vN;out vec4 O;uniform vec3 cameraPosition,c;uniform float k;void main(){float n=abs(dot(normalize(vN),normalize(cameraPosition-vP)));float r=1.-n;O=vec4(c*k*(.022+.30*r*r*r),1.);}",side:THREE.DoubleSide,transparent:true,depthTest:false,depthWrite:false,blending:THREE.CustomBlending,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor})})}
 caster(m){this.cs=this.cs||{id:"cs"};return this.variant(this.cs,m,(d,u)=>{const D={};if(d.BEND)D.BEND=d.BEND;if(d.SPRING)D.SPRING=1;return new THREE.RawShaderMaterial({glslVersion:THREE.GLSL3,defines:D,uniforms:{uF:this.uF,uS:this.uS,wB:d.BEND==2?this.uWb:this.uWf,uCoil:u.uCoil,uWr:u.uWr,y0:this.uH,sc:this.uSc||(this.uSc={value:1})},vertexShader:this.vs,fragmentShader:"precision highp float;in vec3 vP;out vec4 O;uniform float y0,sc;void main(){float q=(vP.y-y0)/sc;O=vec4(1.-smoothstep(2.,7.,q),smoothstep(2.,7.,q)*(1.-smoothstep(14.,26.,q)),smoothstep(14.,26.,q)*(1.-smoothstep(48.,80.,q)),smoothstep(48.,80.,q));}",side:THREE.DoubleSide,depthTest:false,depthWrite:false,transparent:true,blending:THREE.CustomBlending,blendEquation:THREE.MaxEquation,blendSrc:THREE.OneFactor,blendDst:THREE.OneFactor})})}
 // ---- light of a look
 cube(img){const c=document.createElement("canvas"),W=c.width=img.width,H=c.height=img.height,x=c.getContext("2d",{willReadFrequently:true});x.drawImage(img,0,0);const p=x.getImageData(0,0,W,H).data,w=W/2,hf=THREE.DataUtils.toHalfFloat,E=new Float32Array(256);for(let i=0;i<256;i++)E[i]=Math.pow(2,i/16-8)/255;const lev=[];let y0=0;for(let l=0;l<6;l++){const n=128>>l,X=l?128:0,F=[];for(let f=0;f<6;f++){const d=new Uint16Array(n*n*4);for(let j=0;j<n;j++)for(let i=0;i<n;i++){const a=4*((y0+f*n+j)*W+X+i),e=E[p[a+4*w]],k=4*(j*n+i);d[k]=hf(p[a]*e);d[k+1]=hf(p[a+1]*e);d[k+2]=hf(p[a+2]*e);d[k+3]=15360}F.push(d)}lev.push([n,F]);if(l)y0+=6*n;}
  // the last two steps, 2 and 1 pixels, repeat the average so that the chain is complete
  for(const n of [2,1])lev.push([n,lev[5][1].map(d=>{const o=new Uint16Array(n*n*4);for(let i=0;i<n*n;i++)for(let k=0;k<4;k++)o[4*i+k]=d[4*(5+i%2+4*(i>>1))+k];return o})]);
  const g=this.g,t=g.createTexture();const T=new THREE.CubeTexture();T.isRaw=true;g.activeTexture(g.TEXTURE0);g.bindTexture(g.TEXTURE_CUBE_MAP,t);g.pixelStorei(g.UNPACK_FLIP_Y_WEBGL,false);g.pixelStorei(g.UNPACK_PREMULTIPLY_ALPHA_WEBGL,false);g.pixelStorei(g.UNPACK_ALIGNMENT,4);g.texStorage2D(g.TEXTURE_CUBE_MAP,8,g.RGBA16F,128,128);lev.forEach(([n,F],l)=>F.forEach((d,f)=>g.texSubImage2D(g.TEXTURE_CUBE_MAP_POSITIVE_X+f,l,0,0,n,n,g.RGBA,g.HALF_FLOAT,d)));for(const [a,b] of [[g.TEXTURE_MIN_FILTER,g.LINEAR_MIPMAP_LINEAR],[g.TEXTURE_MAG_FILTER,g.LINEAR],[g.TEXTURE_WRAP_S,g.CLAMP_TO_EDGE],[g.TEXTURE_WRAP_T,g.CLAMP_TO_EDGE],[g.TEXTURE_MAX_LEVEL,7]])g.texParameteri(g.TEXTURE_CUBE_MAP,a,b);this.R.resetState();const pr=this.R.properties.get(T);pr.__webglTexture=t;pr.__webglInit=true;T.version=0;pr.__version=0;return T}
 light(img){const t=new THREE.Texture(img);t.flipY=false;t.generateMipmaps=false;t.minFilter=t.magFilter=LN;t.needsUpdate=true;return t}
 noise(img){const t=new THREE.Texture(img);t.flipY=false;t.wrapS=t.wrapT=THREE.RepeatWrapping;t.minFilter=THREE.LinearMipmapLinearFilter;t.magFilter=LN;t.anisotropy=4;t.needsUpdate=true;this.G.tN.value=t}
 setLook(l){this.look=l;const G=this.G;G.uEnv.value=l.cube;l.sh.forEach((c,i)=>G.uSH.value[i].set(...c));G.uKE.value=l.ke;G.uR.value=l.R;this.dark=!!l.dark;G.uFar.value.setScalar(l.dark?0:.30);const u=this.mOut.uniforms,s=(c,v)=>{c.value.set(v);c.value.convertLinearToSRGB()};u.ex.value=l.ex;u.bl.value=l.bloom;u.vg.value=l.vig;s(u.c0,l.c0);s(u.c1,l.c1);s(u.s0,"#132a47");s(u.s1,"#050b14");this.n=0}
 turnEnv(a){const c=Math.cos(a),s=Math.sin(a);this.G.uER.value.set(1,0,0,0,c,-s,0,s,c)}
 // ---- pictures in memory
 tgt(W,H,o){return new THREE.WebGLRenderTarget(Math.max(4,W),Math.max(4,H),Object.assign({type:HF,depthBuffer:false,minFilter:LN,magFilter:LN,generateMipmaps:false},o))}
 size(w,h,dpr){const W=Math.floor(w*dpr),H=Math.floor(h*dpr);if(W==this.W&&H==this.H)return;this.w=w;this.h=h;this.dpr=dpr;this.W=W;this.H=H;this.R.setPixelRatio(1);this.R.setSize(W,H,false);for(const k of ["fs","a0","a1","dfS"])this.drop(k);this.cam.aspect=w/h;this.n=0;this.fit()}
 drop(k){if(this[k]){this[k].dispose();this[k]=null}}
 // how large the moving picture is drawn: starts at a size that a laptop manages and follows the time it takes
 fit(s){const full=this.W*this.H;if(s===undefined)s=this.scale<1||this.tuned?this.scale:Math.min(1,Math.sqrt(2.2e6/full));s=clamp(s,Math.min(1,Math.sqrt(.45e6/full)),1);this.scale=s;const w=Math.round(this.W*s),h=Math.round(this.H*s);if(this.mv&&this.mv.width==w&&this.mv.height==h)return;for(const k of ["mv","ldr","df","b0","b1","c0","c1"])this.drop(k);this.mw=w;this.mh=h;this.mv=this.tgt(w,h,{depthBuffer:true,depthTexture:new THREE.DepthTexture(w,h,THREE.UnsignedIntType)});this.ldr=this.tgt(w,h,{type:THREE.UnsignedByteType})}
 pace(){const g=this.g,T=this.tq;for(let i=0;i<this.qq.length;i++){const q=this.qq[i];if(g.getQueryParameter(q,g.QUERY_RESULT_AVAILABLE)){this.qq.splice(i--,1);if(!g.getParameter(T.GPU_DISJOINT_EXT)){const t=g.getQueryParameter(q,g.QUERY_RESULT)/1e6;this.ms=this.nq++?this.ms*.8+t*.2:t}g.deleteQuery(q)}}
  if(this.nq>14){if(this.ms>11.5&&this.scale>.3){this.tuned=1;this.nq=0;this.up=(this.up||0)+1;this.fit(this.scale*Math.max(.7,Math.sqrt(9/this.ms)))}else if(this.ms<5.5&&this.scale<1&&(this.up||0)<4){this.tuned=1;this.nq=0;this.fit(this.scale*1.18)}}}
 timed(f){const g=this.g;if(this.tq&&this.qq.length<3){const q=g.createQuery();g.beginQuery(this.tq.TIME_ELAPSED_EXT,q);f();g.endQuery(this.tq.TIME_ELAPSED_EXT);this.qq.push(q)}else f()}
 pass(m,t){this.quad.material=m;this.R.setRenderTarget(t);this.R.render(this.qs,this.qc)}
 swap(f){const L=this.sw||(this.sw=[]);L.length=0;for(const o of this.meshes){L.push(o.material);o.material=f(o.material)}}
 back(){const L=this.sw;for(let i=0;i<this.meshes.length;i++)this.meshes[i].material=L[i]}
 // coarser triangles when a triangle would be smaller than a pixel
 setLod(k){if(k===this.lod)return;this.lod=k;for(const o of this.meshes)if(o.g1)o.geometry=k?o.g1:o.g0}
 // shadow on the paper, drawn anew only when something moved
 shadow(c,sx,sz,y,scale){const R=this.R,k=this.topCam,s=Math.max(sx,sz)/2,H=600*scale;k.left=-s;k.right=s;k.top=s;k.bottom=-s;k.near=0;k.far=H+10;k.position.set(c.x,y+H,c.z);k.up.set(0,0,-1);k.lookAt(c.x,y,c.z);k.updateProjectionMatrix();k.updateMatrixWorld();const f=this.floor;f.position.set(c.x,y,c.z);f.scale.set(2*s,2*s,1);f.updateMatrix();f.updateMatrixWorld(true);
  this.uH.value=y;const vis=f.visible,L=this.lod;this.setLod(1);f.visible=false;this.swap(m=>this.caster(m));this.uSc.value=scale;R.setRenderTarget(this.s0);R.setClearColor(0,0);R.clear();R.render(this.scene,k);this.back();this.setLod(L);f.visible=vis;
  const u=this.mBlur.uniforms,px=scale/(2*s);u.r.value.set(5,14,40,95).multiplyScalar(px);for(const [dx,dy,q] of [[1,0,1],[0,1,1],[.707,.707,.6],[.707,-.707,.6]]){u.d.value.set(dx*q,dy*q);u.a.value=this.s0.texture;this.pass(this.mBlur,this.s1);[this.s0,this.s1]=[this.s1,this.s0]}this.floorMat.uniforms.s.value=this.s0.texture}
 jitter(i,W,H,wide){const x=(((i*.7548777)%1)-.5)*(wide||1),y=(((i*.5698403)%1)-.5)*(wide||1),v=this.off||[0,0],k=W/this.w;this.cam.setViewOffset(W,H,v[0]*k+(i<0?0:x),v[1]*k+(i<0?0:y),W,H)}
 draw(t,i){const R=this.R,W=t.width,H=t.height,s=this.split,x=Math.round(clamp(s,0,1)*W);const mm=this.span/H;this.setLod(mm>.085?1:0);R.setRenderTarget(t);R.setClearColor(0,0);R.clear();t.scissorTest=true;
  if(x>0){this.jitter(i,W,H);t.scissor.set(0,0,x,H);R.setRenderTarget(t);R.render(this.scene,this.cam)}
  if(x<W){t.scissor.set(x,0,W-x,H);R.setRenderTarget(t);this.jitter(i,W,H,1.7);const f=this.floor.visible,L=this.lod;this.setLod(1);this.floor.visible=false;this.swap(m=>this.skel(m));this.lineU.k.value=clamp(.42*Math.sqrt(230/this.span),.16,.62);R.render(this.scene,this.cam);this.back();R.render(this.lines,this.cam);this.floor.visible=f;this.setLod(L)}
  t.scissorTest=false}
 lens(fd,ap){this.fd=fd;this.ap=ap}
 // glow, softness, tone: from the raw picture to what is shown
 out(src,depth,W,H,to,dfk){const u=this.mOut.uniforms,ap=this.split<=0?0:this.ap||0,c=this.cam;u.a.value=src;u.z.value=depth;u.near.value=c.near;u.far.value=c.far;u.fd.value=this.fd||500;u.ap.value=ap;u.res.value.set(W,H);u.sp.value=this.split;const sk=this.split<1;u.xb.value=sk?.8:0;
  if(ap>0){if(!this[dfk]){const f=Math.min(.5,520/H);this[dfk]=this.tgt(Math.round(W*f),Math.round(H*f))}const d=this.mDof.uniforms;d.a.value=src;d.z.value=depth;d.near.value=c.near;d.far.value=c.far;d.fd.value=this.fd;d.ap.value=ap;d.hh.value=this[dfk].height;d.px.value.set(1/this[dfk].width,1/this[dfk].height);this.pass(this.mDof,this[dfk]);u.f.value=this[dfk].texture}
  if(u.bl.value>0||sk){if(!this.b0){const w=this.mw,h=this.mh;this.b0=this.tgt(w>>2,h>>2);this.b1=this.tgt(w>>2,h>>2);this.c0=this.tgt(w>>4,h>>4);this.c1=this.tgt(w>>4,h>>4)}const b=this.mBr.uniforms,g=this.mGa.uniforms,P=(s,o,x,y)=>{g.a.value=s.texture;g.d.value.set(x/s.width,y/s.height);this.pass(this.mGa,o)};b.a.value=ap>0?this[dfk].texture:src;b.sp.value=this.split;b.px.value.set(1.5/this.mw,1.5/this.mh);this.pass(this.mBr,this.b0);const k=this.mh/900;P(this.b0,this.b1,9*k,0);P(this.b1,this.b0,0,9*k);P(this.b0,this.c0,9*k,0);P(this.c0,this.c1,0,9*k);P(this.c1,this.c0,7*k,0);P(this.c0,this.c1,0,7*k);u.b.value=this.b0.texture;u.b2.value=this.c1.texture}
  this.pass(this.mOut,to)}
 up2(){const u=this.mUp.uniforms;u.a.value=this.ldr.texture;u.px.value.set(1/this.mw,1/this.mh);u.one.value=this.scale>=1?1:0;this.pass(this.mUp,null)}
 move(){this.n=0;this.timed(()=>{this.draw(this.mv,-1);this.out(this.mv.texture,this.mv.depthTexture,this.mw,this.mh,this.ldr,"df");this.up2()})}
 // standing still: the picture in full size, averaged over shifted pixels, so that the edges get finer
 still(){if(!this.fs){this.fs=this.tgt(this.W,this.H,{depthBuffer:true,depthTexture:new THREE.DepthTexture(this.W,this.H,THREE.UnsignedIntType)});this.a0=this.tgt(this.W,this.H);this.a1=this.tgt(this.W,this.H)}const i=this.n++;this.draw(this.fs,i);const m=this.mMix.uniforms;m.a.value=this.a0.texture;m.b.value=this.fs.texture;m.k.value=1/(i+1);this.pass(this.mMix,this.a1);[this.a0,this.a1]=[this.a1,this.a0];if(this.n>=4&&(this.n%2==0||this.n==this.max))this.out(this.a0.texture,this.fs.depthTexture,this.W,this.H,null,"dfS")}
 // programs are made ready before the first picture, and pictures for the crate go to the graphics card one by one
 async warm(){const c=()=>this.R.compileAsync(this.scene,this.cam);await c();for(const f of [m=>this.caster(m),m=>this.skel(m)]){this.swap(f);const p=c();this.back();await p}const Q=[this.mBlur,this.mMix,this.mOut,this.mUp,this.mDof,this.mBr,this.mGa].map(m=>{const o=new THREE.Mesh(this.quad.geometry,m);o.frustumCulled=false;return o}),s=new THREE.Scene();s.add(...Q);await this.R.compileAsync(s,this.qc);await this.R.compileAsync(this.lines,this.cam)}
 // every kind of surface is really drawn once, on a tiny picture nobody sees: some graphics drivers only finish a program at its first use
 async prime(L){const T=this.tgt(8,8,{depthBuffer:true,depthTexture:new THREE.DepthTexture(8,8,THREE.UnsignedIntType)}),s=new THREE.Scene(),seen=new Set(),R=this.R;s.matrixWorldAutoUpdate=false;for(const [o,m] of L){const k=JSON.stringify(m.defines||{})+m.vertexShader.length+"|"+m.fragmentShader+m.side;if(seen.has(k))continue;seen.add(k);const q=new THREE.Mesh(o.geometry,m);q.matrixAutoUpdate=false;q.matrixWorld.copy(o.matrixWorld);q.frustumCulled=false;s.clear();s.add(q);const t=R.getRenderTarget();R.setRenderTarget(T);R.render(s,this.cam);R.setRenderTarget(t);await new Promise(r=>setTimeout(r,40))}T.depthTexture.dispose();T.dispose()}
 async preload(group,now){const T=new Set();group.traverse(o=>{if(o.isMesh)for(const k of ["tMap","tNor","tMR"]){const t=o.material.uniforms[k].value;if(t&&t.image)T.add(t)}});if(!now)await this.R.compileAsync(group,this.cam,this.scene);for(const t of T){this.R.initTexture(t);if(!now)await new Promise(r=>setTimeout(r,24))}if(!now){const P=[],N=[];group.traverse(o=>{if(!o.isMesh||!o.material.uniforms||!o.g0)return;P.push([o,o.material]);if(!o.solid&&!o.userData.crate&&!o.userData.solid){N.push([o,this.cutOf(o.plain||o.material)],[o,this.skel(o.plain||o.material)])}});for(const [o,m] of N)if(m.defines&&m.defines.CUT){await this.R.compileAsync(Object.assign(new THREE.Mesh(o.geometry,m)),this.cam,this.scene)}await this.prime([...P,...N])}}
}
