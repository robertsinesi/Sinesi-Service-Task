"""Glue line between bar and strip: plane-strain cut along the bar, 0.15 mm epoxy modelled.  Stress in the glue and in the steel beside the strip's end."""
import numpy as np, skfem, pypardiso, sys
from skfem.models.elasticity import linear_elasticity, lame_parameters
from skfem.helpers import *
F=float(sys.argv[1]) if len(sys.argv)>1 else 77.3; W=25.4
t1,tg,t2=4.7625,.15,3.175; x0,xe,x1=-104.,float(sys.argv[2]) if len(sys.argv)>2 else -10.,6.
xs=np.unique(np.concatenate([np.linspace(x0,-60,60),np.linspace(-60,-20,80),np.linspace(-20,-12,33),np.linspace(-12,-2,161),np.linspace(-2,x1,24)]))
zs=np.unique(np.concatenate([np.linspace(0,t1-.6,12),np.linspace(t1-.6,t1,9),np.linspace(t1,t1+tg,5),np.linspace(t1+tg,t1+tg+.6,9),np.linspace(t1+tg+.6,t1+tg+t2,8)]))
m=skfem.MeshQuad.init_tensor(xs,zs); c=m.p[:,m.t].mean(1); m=m.remove_elements(np.where((c[1]>t1)&(c[0]>xe))[0]); c=m.p[:,m.t].mean(1)
e=skfem.ElementVector(skfem.ElementQuad2()); ib=skfem.Basis(m,e)
E=np.where((c[1]>t1)&(c[1]<t1+tg),3000.,205e3); nu=np.where((c[1]>t1)&(c[1]<t1+tg),.35,.29); lm,mu=lame_parameters(E,nu)
p0=ib.with_element(skfem.ElementQuad0()); L,M=p0.interpolate(lm),p0.interpolate(mu)
@skfem.BilinearForm
def a(u,v,w): eu=sym_grad(u); return w['L']*trace(eu)*trace(sym_grad(v))+2*w['M']*ddot(eu,sym_grad(v))
K=skfem.asm(a,ib,L=L,M=M); f=np.zeros(K.shape[0]); X=ib.doflocs
# loads per mm of width: hinge end reaction, hub pull (at -40), section at x=0 carries V=F and M=F*64
def edge(sel): fb=m.facets_satisfying(sel,True); return skfem.FacetBasis(m,e,facets=fb,intorder=6)
fb=edge(lambda x:np.isclose(x[0],x1)); I=t1**3/12
f+=skfem.asm(skfem.LinearForm(lambda v,w: (-(F*58/W)*(w.x[1]-t1/2)/I)*v[0]+(F/W)*1.5/t1*(1-((w.x[1]-t1/2)/(t1/2))**2)*v[1]),fb)
Fh=F*168/64; fh=edge(lambda x:np.isclose(x[1],0)&(abs(x[0]+53.4)<3)); fk=edge(lambda x:np.isclose(x[1],0)&(abs(x[0]+26.6)<3))
for q in (fh,fk): Lq=skfem.asm(skfem.LinearForm(lambda v,w:v[1]),q); A=skfem.asm(skfem.Functional(lambda w:1+0*w.x[0]),q); f+=-Fh/2/W/A*Lq
D=np.where(np.isclose(X[0],x0)&np.isclose(X[1],t1/2,atol=.3))[0]; D=np.unique(np.concatenate([ib.get_dofs(lambda x:np.isclose(x[0],x0)&(x[1]<1)).all()]))
# rigid rotation: second vertical support at the hub is replaced by pinning a point there softly
K2=K.tolil(); u=np.zeros(K.shape[0]); u=skfem.solve(*skfem.condense(K,f,D=D),solver=lambda A,b,**k: pypardiso.spsolve(A.tocsr(),b))
g=sym_grad(ib.interpolate(u)); l,mm=L,M; tr=trace(g); s=np.array([[l*tr+2*mm*g[0,0],2*mm*g[0,1]],[2*mm*g[1,0],l*tr+2*mm*g[1,1]]]); szz=np.repeat(nu[:,None],s.shape[3],1)*(s[0,0]+s[1,1])
vm=np.sqrt(.5*((s[0,0]-s[1,1])**2+(s[1,1]-szz)**2+(szz-s[0,0])**2)+3*s[0,1]**2); x=np.array(ib.mapping.F(ib.X))
G=(E<1e4); gx=c[0,G]; tau=np.abs(s[0,1][G]).mean(1); peel=s[1,1][G].mean(1)
print(f"glue: mean shear hub..end {np.mean(tau[(gx>-40)]):.2f} MPa, peak shear {tau.max():.2f} at x {gx[tau.argmax()]:.2f}, peak peel {peel.max():.2f} MPa at {gx[peel.argmax()]:.2f}; averaged over the last 1 mm: shear {tau[gx>xe-1].mean():.2f}, peel {peel[gx>xe-1].mean():.2f}")
q=(~G)&(abs(c[0]+6.5)<1.5)&(c[1]<t1); print(f"steel bar beside the latch screw: {vm[q].max():.0f} MPa; at the strip's end {vm[(~G)&(abs(c[0]-xe)<1.5)&(c[1]<t1)].max():.0f}; plain 3/16 at -6.5: {F*70.5*6/25.4/t1**2:.0f}")
