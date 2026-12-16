"""Assembly order and paths of the SRAM tool, shared by the page builder (asm_build.py) and the path check (asm_check.py).

For every part: st = step in which it is fitted; K = key frames [u, dx, dy, dz] of that step (u = 0..1 progress of the
step, offsets in mm from the final position, straight lines between key frames, so a path can have corners and waits).
Parts that are first built into a sub-assembly somewhere else (the jaw, built on the bench) also have a group move B
(key frames) in step bs.  "split" gives each solid of a multi-solid part its own key frames (solids sorted by z, then x).
asm_check.py moves every part along these paths and reports any part passing through another.

Tool frame: x along the tool (0 = board front edge, the grips at negative x), y up, z out of the card's component side."""

def seg(*pts):
    """seg((u, (dx,dy,dz)), ...) -> key frames; the last point is normally (1 or earlier, (0,0,0))."""
    return [[u, o[0], o[1], o[2]] for u, o in pts]

Z = (0, 0, 0)

def spec(LIM):
    # 15 Dec night, vertical handles. Both versions:
    #   1 frame: inserts and the tower nut          2 rail, then the carriage slid on from the rail's top end
    #   3 back jaw, pads, nuts, clamp screws         4 foot rail (shoe glued on) and its two screws
    #   5 jaw on the bench (hook, inserts, carriage block, screws, pads, latch)
    #   6 slider into the tower's tunnel from the front, latch rod laid into the tower's notch from the front      7 jaw onto the carriage (lowered from above the frame), four screws
    #   8 drive pin down through the slider's slot into the riser
    # A: 9 return spring on its guide pin, lever (stop washer glued in) down between the ears, pivot pin, slider pin   10 grip stop   11 rod into the latch slide, knob onto the rod
    # B: 9 lever + moving grip on the bench (insert, set screw, limiter spring and seat, grip, guide pin)   10 return spring, then that into the frame, pivot pin, slider pin
    #    11 rod into the latch slide, knob onto the rod
    BENCH = 5; SLID = 6; JAWON = 7; DPIN = 8
    LEVB = 9 if LIM else -1; LEVER = 10 if LIM else 9; GS = -1 if LIM else 10; ROD = 11
    # the finished jaw comes in above the frame (z + 24, clear of the frame and the slider), slides back over the carriage, then down onto it
    JB = seg((0, (60, 0, 24)), (.3, (0, 0, 24)), (.55, Z))
    LB = seg((0, (0, 70, 0)), (.25, (0, 70, 0)), (.55, Z))           # the lever comes straight down between the ears, its short arm into the slider's fork
    GW = (0, 80, 0)                                # version B, bench: where the moving grip waits above the lever while the insert and set screw go in
    P = {
     # 1 frame
     "Frame +": dict(st=1, K=seg((0, Z))), "Deep stop": dict(st=1, K=seg((0, Z))),
     "M3 threaded inserts, rail": dict(st=1, K=seg((0, (32, 0, 0)), (.5, Z))), "M4 threaded insert, stop": dict(st=1, K=seg((0, (0, 30, 0)), (.5, Z))),
     "M4 nut in": dict(st=1, K=seg((0, (0, -34, 0)), (.5, (0, -34, 0)), (1, Z))),
     # 2 rail, its two screws, then the carriage: it stays on the long offcut while the rail is cut and screwed on, then slides across from the offcut, held end to end, onto the rail's top end (z = 47) and down
     "Linear rail": dict(st=2, K=seg((0, (38, 0, 0)), (.25, Z))),
     "M3 x 8": dict(st=2, K=seg((0, (60, 0, 0)), (.25, (60, 0, 0)), (.5, Z))),
     "Rail carriage": dict(st=2, K=seg((0, (0, 0, 60)), (.5, (0, 0, 60)), (1, Z))),
     # 3 back jaw, nuts, clamp screws: the nuts are set on the frame base from above, then the screws come up through them
     "Back jaw": dict(st=3, K=seg((0, (0, 0, -34)), (.3, Z))), "Anvil pad": dict(st=3, K=seg((0, (0, 0, -16)), (.3, Z))),
     "M4 nuts": dict(st=3, K=seg((0, (0, 0, 30)), (.5, Z))),
     "M4 flat-head": dict(st=3, K=seg((0, (0, 0, -72)), (.5, (0, 0, -72)), (1, Z))),
     # 4 foot rail with its shoe glued on (bench): slid down in its own plane from the component side (from above it would hit the slider's guide channel), with the
     #   two spacer washers held on its tab, then the two screws from the top
     "Foot rail shoe": dict(st=4, K=seg((0, (0, 0, 40)), (.45, Z))),
     "Foot rail": dict(st=4, K=seg((0, (0, 0, 40)), (.45, Z))),
     "M3 washers, foot rail": dict(st=4, K=seg((0, (0, 0, 40)), (.45, Z))),
     "M3 button-head": dict(st=4, K=seg((0, (0, 70, 0)), (.55, (0, 70, 0)), (1, Z))),
     # 5 jaw on the bench: hook, inserts, block, screws, then pads (slid in under the hook lip), then the latch
     "Front jaw": dict(st=BENCH, K=seg((0, Z))), "Far hook": dict(st=BENCH, K=seg((0, (16, 0, 0)), (.12, Z))),
     "M4 threaded inserts, jaw": dict(st=BENCH, K=seg((0, (0, 0, 13)), (.12, (0, 0, 13)), (.26, (0, 0, 30)), (.42, Z))),
     "Carriage block": dict(st=BENCH, K=seg((0, (0, 0, 30)), (.26, (0, 0, 30)), (.42, Z)), bl=True),
     "Jaw screws": dict(st=BENCH, K=seg((0, (0, 0, -28)), (.42, (0, 0, -28)), (.56, Z))),
     "Push pads": dict(st=BENCH, K=seg((0, (-8, 0, -14)), (.56, (-8, 0, -14)), (.64, (-8, 0, 0)), (.70, Z))),
     "Latch guide": dict(st=BENCH, K=seg((0, (0, 0, -62)), (.70, (0, 0, -62)), (.85, (0, 0, -42)), (1, Z))),
     # slide and spring are already in the guide (spring on the guide's pin, slide against it): the three go up to the jaw as one sub-assembly
     "Latch slide": dict(st=BENCH, K=seg((0, (0, 0, -62)), (.70, (0, 0, -62)), (.85, (0, 0, -42)), (1, Z))),
     "Latch spring": dict(st=BENCH, K=seg((0, (0, 0, -62)), (.70, (0, 0, -62)), (.85, (0, 0, -42)), (1, Z))),
     # 6 slider: from the front, back along the tool into the tunnel, over the carriage. Then the latch rod, also from the front, back through the notch
     #   in the tower; it stops 6 mm short (its tip at the latch slide's ear, which comes with the jaw). From behind it could not go in: the finger loop is in its way.
     "Slider": dict(st=SLID, K=seg((0, (90, 0, 0)), (.5, Z))),
     "Latch rod": dict(st=SLID, K=seg((0, (76, 0, 0)), (.5, (76, 0, 0)), (1, (-6, 0, 0))), B=seg((0, Z), (.4, (6, 0, 0))), bs=ROD),
     # 7 jaw onto the carriage, then the four carriage screws through the block's tunnels
     "M3 x 18": dict(st=JAWON, K=seg((0, (90, 0, 0)), (.6, (90, 0, 0)), (1, Z))),
     # 8 drive pin bearing and drive pin: down through the roof's opening and the slider's slot into the riser (slider and carriage are both free, so they line up by hand)
     "Drive pin washer": dict(st=DPIN, K=seg((0, (0, 40, 0)), (.3, Z))),
     "Drive pin bearing": dict(st=DPIN, K=seg((0, (0, 40, 0)), (.3, (0, 40, 0)), (.6, Z))),          # the MR105ZZ dropped through the roof's opening into the slot, onto the riser's top
     "Drive pin (": dict(st=DPIN, K=seg((0, (0, 40, 0)), (.6, (0, 40, 0)), (1, Z))),     # then the pin through it
     # lever: the return spring is stood on the frame's guide pin between the ears, then the lever comes straight down between the ears (its short arm into the
     #   slider's fork, its own guide pin into the spring's top), pushed down against the spring until the holes line up, then the two pins along z
     "Return spring,": dict(st=LEVER, K=seg((0, (0, 45, 0)), (.25, Z))),
     "Lever +": dict(st=LEVER, K=LB),
     "Stop washer": dict(st=LEVER, K=LB),            # version A: glued into its pocket under the moving grip on the bench, goes in with the lever
     "Lever pivot": dict(st=LEVER, K=seg((0, (0, 0, 46)), (.55, (0, 0, 46)), (.78, Z))),
     "Slider pin": dict(st=LEVER, K=seg((0, (0, 0, 46)), (.78, (0, 0, 46)), (1, Z))),
     # version B, bench (step 9, the lever lying still): the M3 insert into the top of the grip, the set screw a few turns into it; the limiter spring stood in the
     # pocket of the lever bar with the printed seat on top; the grip lowered over them (spring and seat into its bore), pushed down until the arc slots line up
     # with the bar's hole, the guide pin pressed in from the side; the set screw turned down onto the seat. Then (step 10) all of it goes into the frame like A's lever.
     "Lever (": dict(st=LEVB, K=seg((0, Z)), B=LB, bs=LEVER),
     "M3 threaded insert, limiter": dict(st=LEVB, K=seg((0, (0, 120, 0)), (.12, GW), (.5, GW), (.72, Z)), B=LB, bs=LEVER),
     "Limiter preload": dict(st=LEVB, K=seg((0, (0, 140, 0)), (.12, (0, 140, 0)), (.24, (0, 92, 0)), (.5, (0, 92, 0)), (.72, (0, 12, 0)), (.88, (0, 12, 0)), (1, Z)), B=LB, bs=LEVER),
     "Limiter spring,": dict(st=LEVB, K=seg((0, (0, 30, 0)), (.24, (0, 30, 0)), (.38, Z)), B=LB, bs=LEVER),
     "Spring seat": dict(st=LEVB, K=seg((0, (0, 30, 0)), (.24, (0, 30, 0)), (.38, Z)), B=LB, bs=LEVER),
     "Moving grip": dict(st=LEVB, K=seg((0, GW), (.5, GW), (.72, Z)), B=LB, bs=LEVER),
     "Grip guide": dict(st=LEVB, K=seg((0, (0, 0, 46)), (.72, (0, 0, 46)), (.88, Z)), B=LB, bs=LEVER),
     # grip stop (version A): the set screw goes up from below through the 4.5 mm key hole into the insert
     "Travel stop": dict(st=GS, K=seg((0, (0, -50, 0)), (1, Z))),
     # latch: the rod (lying in the notch since step 6) is pushed the last 6 mm into the latch slide's ear (epoxy on its tip); then the knob, dropped in between
     #   the finger loop and the ears, is pushed 6 mm onto the rod's rear end (epoxy)
     "Latch pull knob": dict(st=ROD, K=seg((0, (-6, 0, 40)), (.4, (-6, 0, 40)), (.7, (-6, 0, 0)), (1, Z))),
    }
    if LIM:
        for k in ("Travel stop", "M4 threaded insert, stop", "Stop washer"): del P[k]      # no hard stop in version B
    for k in [k for k, v in P.items() if v["st"] == -1]: del P[k]
    for k, v in P.items():
        if v["st"] == BENCH:
            v["B"] = JB; v["bs"] = JAWON
    solo = {BENCH: [BENCH]}
    if LIM: solo[LEVB] = [LEVB]
    # step time in ms (longer where parts go in one after another)
    dur = {2: 4000, 3: 5600, 4: 4000, BENCH: 6800, SLID: 4000, ROD: 3400, JAWON: 4600, DPIN: 2200, LEVER: 5600}
    if not LIM: dur[GS] = 2600
    if LIM: dur[LEVB] = 6400
    return dict(P=P, solo=solo, last=ROD, dur=dur,
                steps=dict(BENCH=BENCH, SLID=SLID, JAWON=JAWON, DPIN=DPIN, LEVB=max(LEVB, 0), LEVER=LEVER, GS=max(GS, 0), ROD=ROD))
