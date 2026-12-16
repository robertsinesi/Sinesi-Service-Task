"""Assembly order and paths of the SRAM tool, shared by the page builder (asm_build.py) and the path check (asm_check.py).

For every part: st = step in which it is fitted; K = key frames [u, dx, dy, dz] of that step (u = 0..1 progress of the
step, offsets in mm from the final position, straight lines between key frames, so a path can have corners and waits).
Parts that are first built into a sub-assembly somewhere else (the jaw, built on the bench) also have a group move B
(key frames) in step bs.  "split" gives each solid of a multi-solid part its own key frames (solids sorted by z, then x).
asm_check.py moves every part along these paths and reports any part passing through another."""

def seg(*pts):
    """seg((u, (dx,dy,dz)), ...) -> key frames; the last point is normally (1 or earlier, (0,0,0))."""
    return [[u, o[0], o[1], o[2]] for u, o in pts]

Z = (0, 0, 0)

def spec(LIM):
    # version A: 5 bench, 6 jaw onto carriage, 7 lever, 8 return spring, 9 grip stop, 10 latch rod
    # version B (13 Dec, limiter in the grip): 5 bench, 6 jaw onto carriage, 7 lever, 8 return spring, 9 moving grip with the limiter spring and two guide pins, 10 latch rod
    # version B (13 Dec night, grip hinged on the pivot pin): 5 jaw bench, 6 jaw onto carriage, 7 lever + moving grip + limiter spring + guide pin on the
    # bench, 8 that sub-assembly into the frame and the two pins, 9 return spring, 10 latch rod (the grip's hinge plates sit outside the frame ears,
    # so the grip has to be on the lever before the lever goes in and the pivot pin goes through plates, ears and lever)
    BENCH = 5; LIMS = -1; JAWON = 6
    LEVB = 7 if LIM else -1; LEVER = 8 if LIM else 7; RET = 9 if LIM else 8; GS = -1 if LIM else 9; GRIP = LEVB; ROD = 10
    # the finished jaw comes in above the frame and is lowered onto the carriage (the latch tooth goes down through the foot rail)
    JB = seg((0, (60, 0, 24)), (.3, (0, 0, 24)), (.55, Z))
    LB = seg((0, (-52, 0, -34)), (.25, (-52, 0, 0)), (.6, Z))          # the lever's way in: up behind the tower, forward under the fixed grip
    P = {
     # 1 frame
     "Frame +": dict(st=1, K=seg((0, Z))), "Deep stop": dict(st=1, K=seg((0, Z))),
     "M3 threaded inserts, rail": dict(st=1, K=seg((0, (32, 0, 0)), (1, Z))), "M4 threaded insert, stop": dict(st=1, K=seg((0, (0, 0, -30)), (1, Z))),
     "M4 nut in": dict(st=1, K=seg((0, (0, -34, 0)), (1, Z))),
     # 2 rail and carriage: the carriage is moved out of the way of each rail screw.  This has to come before the clamp
     #   nuts of step 3: the nut behind the carriage would stop it 0.65 mm short of uncovering the upper rail screw.
     "Linear rail": dict(st=2, K=seg((0, (38, 0, 0)), (.25, Z))),
     "Rail carriage": dict(st=2, K=seg((0, (38, 0, 0)), (.25, Z), (.38, (0, 0, 6)), (.56, (0, 0, 6)), (.70, (0, 0, -4)), (.88, (0, 0, -4)), (1, Z))),
     "M3 x 8": dict(st=2, split=[seg((0, (60, 0, 0)), (.38, (60, 0, 0)), (.56, Z)), seg((0, (60, 0, 0)), (.70, (60, 0, 0)), (.88, Z))]),
     # 3 back jaw, nuts, clamp screws: the nuts (clear of the carriage, x = -36 and -23.5) are set on the frame base from above, then the screws come up through them
     "Back jaw": dict(st=3, K=seg((0, (0, 0, -34)), (.3, Z))), "Anvil pad": dict(st=3, K=seg((0, (0, 0, -16)), (.3, Z))),
     "M4 nuts": dict(st=3, K=seg((0, (0, 0, 30)), (.5, Z))),
     "M4 flat-head": dict(st=3, K=seg((0, (0, 0, -72)), (.5, (0, 0, -72)), (1, Z))),
     # 4 foot rail (15 Dec): comes in from the SCROD side with the two spacer washers held on its tab, then the two M3 x 8 button-head screws go through tab and washers into the back jaw's edge
     "Foot rail": dict(st=4, K=seg((0, (0, 60, 0)), (.45, Z))),
     "M3 washers, foot rail": dict(st=4, K=seg((0, (0, 60, 0)), (.45, Z))),
     "M3 button-head": dict(st=4, K=seg((0, (0, 70, 0)), (.55, (0, 70, 0)), (1, Z))),
     # 5 jaw on the bench: hook, inserts, block, screws, then pads (slid in under the hook lip), then the latch
     "Front jaw": dict(st=BENCH, K=seg((0, Z))), "Far hook": dict(st=BENCH, K=seg((0, (16, 0, 0)), (.12, Z))),
     "M4 threaded inserts, jaw": dict(st=BENCH, K=seg((0, (0, 0, 13)), (.12, (0, 0, 13)), (.26, (0, 0, 30)), (.42, Z))),
     "Carriage block": dict(st=BENCH, K=seg((0, (0, 0, 30)), (.26, (0, 0, 30)), (.42, Z)), bl=True),
     "Jaw screws": dict(st=BENCH, K=seg((0, (0, 0, -28)), (.42, (0, 0, -28)), (.56, Z))),
     "Push pads": dict(st=BENCH, K=seg((0, (-8, 0, -14)), (.56, (-8, 0, -14)), (.64, (-8, 0, 0)), (.70, Z))),
     "Latch guide": dict(st=BENCH, K=seg((0, (0, 0, -62)), (.70, (0, 0, -62)), (.85, (0, 0, -42)), (1, Z))),
     # slide and spring are already in the guide (spring on the guide's pin, slide against it): the three go up to the jaw as one sub-assembly (the pin cannot enter the spring sideways)
     "Latch slide": dict(st=BENCH, K=seg((0, (0, 0, -62)), (.70, (0, 0, -62)), (.85, (0, 0, -42)), (1, Z))),
     "Latch spring": dict(st=BENCH, K=seg((0, (0, 0, -62)), (.70, (0, 0, -62)), (.85, (0, 0, -42)), (1, Z))),
     # jaw onto the carriage, four screws
     "M3 x 10": dict(st=JAWON, K=seg((0, (200, 0, 0)), (.6, (200, 0, 0)), (1, Z))), "M3 x 30": dict(st=JAWON, K=seg((0, (200, 0, 0)), (.6, (200, 0, 0)), (1, Z))),
     # lever: up behind the tower, forward through the channel under the fixed grip, then the two pins
     "Lever +": dict(st=LEVER, K=LB),
     "Stop washer": dict(st=LEVER, K=LB),            # version A: glued into its pocket in the moving grip on the bench, goes in with the lever
     "Lever (": dict(st=LEVB, K=seg((0, Z)), B=LB, bs=LEVER),
     # version B: the limiter spring is dropped into the pocket in the back wall of the finger loop; grip and spring come up from below over the lever bar (the spring's upper end
     # into the pocket under the bar), the grip is pushed up against the spring until its arcs line up with the holes in the bar, and the two guide pins are pressed in from the side
     # 14 Dec night: first the M3 insert is heat-set into the grip from below, the preload set screw goes in from below, the washer and the spring are dropped into the bore from above,
     # then the grip comes up over the lever bar (the spring's upper end into the pocket under the bar) and the guide pin is pressed in from the side
     "M3 threaded insert, limiter": dict(st=GRIP, K=seg((0, (0, 0, -72)), (.12, (0, 0, -42)), (.4, (0, 0, -42)), (.75, Z)), B=LB, bs=LEVER),
     "Limiter preload": dict(st=GRIP, K=seg((0, (0, 0, -92)), (.12, (0, 0, -92)), (.24, (0, 0, -42)), (.4, (0, 0, -42)), (.75, Z)), B=LB, bs=LEVER),
     "Spring seat": dict(st=GRIP, K=seg((0, (0, 0, -22)), (.24, (0, 0, -22)), (.3, (0, 0, -42)), (.4, (0, 0, -42)), (.75, Z)), B=LB, bs=LEVER),
     "Moving grip": dict(st=GRIP, K=seg((0, (0, 0, -42)), (.4, (0, 0, -42)), (.75, Z)), B=LB, bs=LEVER),
     "Limiter spring,": dict(st=GRIP, K=seg((0, (0, 0, -12)), (.3, (0, 0, -12)), (.4, (0, 0, -42)), (.75, Z)), B=LB, bs=LEVER),
     "Grip guide": dict(st=GRIP, K=seg((0, (0, -50, 0)), (.8, (0, -50, 0)), (1, Z)), B=LB, bs=LEVER),
     "Lever pivot": dict(st=LEVER, K=seg((0, (0, -46, 0)), (.6, (0, -46, 0)), (.8, Z))),
     "Link pin": dict(st=LEVER, K=seg((0, (0, -46, 0)), (.8, (0, -46, 0)), (1, Z))),
     # grip return spring: the lever is in, so the spring goes down through the 10.2 mm hole in the fixed grip into the pocket of the moving grip, the cap follows (stem in the hole, guide pin into the spring),
     # last the 4 mm cross pin is tapped in from the side through the cap's cross hole into the two press-fit holes
     "Return spring,": dict(st=RET, K=seg((0, (0, 0, 36)), (.4, Z))),
     "Return spring cap": dict(st=RET, K=seg((0, (0, 0, 52)), (.4, (0, 0, 52)), (.7, Z))),
     "Return spring cross": dict(st=RET, K=seg((0, (0, 50, 0)), (.7, (0, 50, 0)), (1, Z))),
     # grip stop (version A only): the set screw goes in from the top, straight down through the 4.5 mm access hole into the insert (it sticks into the gap the lever slides through, so after the lever)
     "Travel stop": dict(st=GS, K=seg((0, (0, 0, 40)), (1, Z))),
     # latch rod
     # the rod is epoxied into the pull knob on the bench first, then rod and knob slide in as one (same path for both)
     "Latch rod": dict(st=ROD, K=seg((0, (-48, 0, 0)), (1, Z))), "Latch pull knob": dict(st=ROD, K=seg((0, (-48, 0, 0)), (1, Z))),
    }
    if LIM:
        for k in ("Travel stop", "M4 threaded insert, stop", "Stop washer"): del P[k]      # no hard stop in version B
    else:
        for k in ("M3 threaded insert, limiter", "Limiter preload", "Spring seat"): del P[k]
    for k in [k for k, v in P.items() if v["st"] == -1]: del P[k]
    for k, v in P.items():
        if v["st"] in (BENCH, LIMS):
            v["B"] = JB; v["bs"] = JAWON
    solo = {BENCH: [BENCH]}
    if LIM: solo[LEVB] = [LEVB]
    # step time in ms (longer where parts go in one after another)
    dur = {3: 5600, 4: 4000, BENCH: 6800, JAWON: 4600, LEVER: 4600, RET: 4400}
    if not LIM: dur[GS] = 2600
    if LIM: dur[LEVB] = 4600
    return dict(P=P, solo=solo, last=ROD, dur=dur, steps=dict(BENCH=BENCH, LIMS=0, GRIP=max(GRIP, 0), LEVB=max(LEVB, 0), JAWON=JAWON, LEVER=LEVER, RET=RET, GS=max(GS, 0), ROD=ROD))
