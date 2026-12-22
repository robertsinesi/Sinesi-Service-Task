import json,sys
for c in sys.argv[1:]:
    r=json.load(open(f"/home/claude/c/fea_{c}.json")); print(c,{k:(round(v,2) if isinstance(v,float) else v) for k,v in r.items()})
