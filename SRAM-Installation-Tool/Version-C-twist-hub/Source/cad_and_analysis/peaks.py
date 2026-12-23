import numpy as np, sys
for c in sys.argv[1:]:
    d=np.load(f"/home/claude/c/fea_{c}.npz"); p,vm=d["p"],d["vm"]; o=np.argsort(-vm); s=[]
    for i in o:
        if all(np.linalg.norm(p[:,i]-p[:,j])>4 for j in s): s.append(i)
        if len(s)==8: break
    print(c,[(round(float(vm[i]),1),[round(float(q),1) for q in p[:,i]]) for i in s])
