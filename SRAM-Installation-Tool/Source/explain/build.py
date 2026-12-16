import sys
sfx = "_limiter" if len(sys.argv) > 1 and sys.argv[1] == "limiter" else ""
t = open('template.html').read()
three = open('../figs/three.min.js').read()
scene = open(f'scene{sfx}.json').read()
assert '</script>' not in three.replace('<\\/script>', '')
import json, os
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'web'))
from pack import pack
sc = json.loads(scene); sc['parts'] = [pack(p) for p in sc['parts']]
scene = json.dumps(sc, separators=(',', ':'))
out = t.replace('/*THREE*/', three).replace('/*MOTION*/', open('../web/motion.js').read()).replace('/*SCENE*/', scene)
if sfx: out = out.replace('<title>SRAM tool: how it works</title>', '<title>SRAM tool with force limiter: how it works</title>')
open(f'index{sfx}.html', 'w').write(out); print(len(out))
