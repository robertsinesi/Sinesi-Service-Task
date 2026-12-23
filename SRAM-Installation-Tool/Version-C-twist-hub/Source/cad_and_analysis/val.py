import numpy as np, sys
z=np.load(f'fea_{sys.argv[1]}.npz'); p,vm,sz=z['p'].T,z['vm'],z['sz']; d=p[:,:2]-np.array([-40.,0]); r=np.hypot(*d.T); az=np.degrees(np.arctan2(d[:,1],d[:,0]))
q=(az-360*p[:,2]/42.5)%360   # follow the thread's twist
m=(r>9.0)&(r<10.9)&(p[:,2]>.3)
for lab,v in (('across',sz),('vm',vm)):
    a=np.array([v[m&(q>=k)&(q<k+36)].max() for k in range(0,360,36)]); print(lab,'by groove',a.round(1),'median',np.median(a).round(2),'max',a.max().round(2))
for a,b in ((.3,.8),(.8,1.4),(1.4,2),(2,2.6),(2.6,3.4),(3.4,4.4),(4.4,5.4),(5.4,7)): k=m&(p[:,2]>=a)&(p[:,2]<b); print(f'  z {a}-{b}: across max {sz[k].max():.1f} p95 {np.percentile(sz[k],95):.1f}')
