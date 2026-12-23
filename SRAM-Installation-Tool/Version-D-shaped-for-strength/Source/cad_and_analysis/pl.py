import numpy as np, matplotlib, sys; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.tri as mt
z=np.load(f'fea_{sys.argv[1]}.npz'); p,vm=z['p'].T,z['vm']; t=z['t'].T
fig,ax=plt.subplots(1,3,figsize=(24,8))
f=np.concatenate([t[:,[1,2,3]],t[:,[0,3,2]],t[:,[0,1,3]],t[:,[0,2,1]]]); k=np.sort(f,1); u,i,c=np.unique(k,axis=0,return_index=True,return_counts=True); f=f[i[c==1]]
n=np.cross(p[f[:,1]]-p[f[:,0]],p[f[:,2]]-p[f[:,0]]); n/=np.linalg.norm(n,axis=1)[:,None]; ce=p[f].mean(1); r=np.hypot(ce[:,0]+40,ce[:,1])
for a,(m,ti) in zip(ax,((np.abs(n[:,2])>.5)&(ce[:,2]>-1)&(ce[:,2]<3),'top of plate'),) if False else zip(ax,[((np.abs(n[:,2])>.5)&(ce[:,2]>-1)&(ce[:,2]<3),'top of plate'),((np.abs(n[:,2])>.5)&(ce[:,2]<-5.5),'underside')]):
    q=a.tripcolor(p[:,0],p[:,1],f[m],vm,shading='gouraud',cmap='turbo',vmin=0,vmax=14); a.set_aspect('equal'); a.set_xlim(-75,-24); a.set_ylim(-15,38); a.set_title(ti); a.grid(alpha=.3)
m=(np.abs(n[:,2])<.5)&(r<11.2)&(ce[:,2]>-.5); az=np.degrees(np.arctan2(p[:,1],p[:,0]+40))%360; ff=f[m]; ok=np.ptp(az[ff],axis=1)<90
ax[2].tripcolor(az,p[:,2],ff[ok],vm,shading='gouraud',cmap='turbo',vmin=0,vmax=16); ax[2].set_title('hub unrolled (azimuth, z)')
plt.tight_layout(); plt.savefig('/tmp/pl.png',dpi=50)
