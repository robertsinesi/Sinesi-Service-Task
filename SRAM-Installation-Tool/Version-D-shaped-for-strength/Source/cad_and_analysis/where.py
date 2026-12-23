import numpy as np, sys, json
hub=np.array([-40.,0.])
for f in sys.argv[1:]:
    z=np.load(f'fea_{f}.npz'); p,vm,sz=z['p'].T,z['vm'],z['sz']; r=np.hypot(*(p[:,:2]-hub).T); print(f, 'nodes',len(vm))
    for lab,m in (('hub r<11',r<11),('plate 11-25',(r>=11)&(r<25)),('arm 25-60',(r>=25)&(r<60)),('arm 60-100',(r>=60)&(r<100)),('grip >100',r>=100)):
        if m.sum()==0: continue
        i=np.where(m)[0][np.argmax(vm[m])]; j=np.where(m)[0][np.argmax(sz[m])]; print(f'  {lab:12s} vm {vm[i]:5.1f} (f {36/vm[i]:.2f}) at {p[i].round(1)}   across {sz[j]:5.1f} (f {20/sz[j]:.2f}) at {p[j].round(1)}')
