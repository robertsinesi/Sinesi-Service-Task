import sys,json,numpy as np
for c in sys.argv[1:]:
    j=json.load(open(f'fea_{c}.json')); print({k:(round(v,2) if isinstance(v,float) else v) for k,v in j.items() if k!='loads'}, j['loads'])
    d=np.load(f'fea_{c}.npz'); p=d['p']
    for n in('vm','sz'):
        a=d[n]; o=np.argsort(-a);sel=[]
        for i in o:
            if all(np.linalg.norm(p[:,i]-p[:,k])>4 for k in sel): sel.append(i)
            if len(sel)==6:break
        print('  ',n,[(p[:,i].round(1).tolist(),round(float(np.hypot(p[0,i]+40,p[1,i]-0.8)),1),round(float(a[i]),1)) for i in sel])
