import sys
import tool_c as T
from build123d import *
import cairocffi as c
l=T.moving("Lever with twist hub",(0,T.BETA_O))*T.PARTS["Lever with twist hub"]["s"]
f=(l & T.box(-90,-20,-20,60,-3,-2.9)).faces().sort_by(Axis.Z)[-1]
s=c.ImageSurface(c.FORMAT_RGB24,700,700); x=c.Context(s); x.set_source_rgb(1,1,1); x.paint(); S=lambda p:((p.X+92)*9, 640-(p.Y+15)*9)
x.set_source_rgb(0,0,0)
for w in f.wires():
    pts=[w.position_at(i/400) for i in range(401)]; x.move_to(*S(pts[0])); [x.line_to(*S(p)) for p in pts]; x.stroke()
x.set_source_rgb(1,0,0)
x.rectangle((-36.5+92)*9,640-(16.39+15)*9,36*9,1.6*9); x.stroke()
s.write_to_png('/tmp/n.png')
