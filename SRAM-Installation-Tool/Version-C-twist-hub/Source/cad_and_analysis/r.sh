# r.sh out rnd case [use]
export OUT="$1"
timeout 560 python3 fea_c.py $3 $4 > log_$3.txt 2>&1 || tail -3 log_$3.txt
python3 - "$1" "$3" "$4" "$MU" "$LC" <<'P'
import sys,json,os,numpy as np
o,c,u,mu,lc=sys.argv[1:]; f=f"fea_{c}{o}{'_use' if u else ''}{'_greased' if mu and float(mu)<.3 else ''}{'_'+lc if lc else ''}"
r=json.load(open(f+'.json')); d=np.load(f+'.npz'); p,vm,sz=d['p'],d['vm'],d['sz']; S=[]
for i in np.argsort(-vm):
    if all(np.linalg.norm(p[:,i]-p[:,j])>4 for j in S): S.append(i)
    if len(S)==5: break
print(f,'away %.2f'%r['away'],r['at'],'| across %.2f'%r['across'],r['across_at'],'| n',r['nodes'],'| all peaks',[(round(float(vm[i]),1),[round(float(q),1) for q in p[:,i]]) for i in S])
P
