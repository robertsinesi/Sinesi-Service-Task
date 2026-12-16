"""Write and compile the force analysis (LaTeX) from fa_calc.py and the figures of fa_figs.py. 15 Dec night: vertical handles.
python3 docs/fa_tex.py   -> docs/force_analysis.pdf   (run fa_numbers.py for A and B, fa_extra.py and fa_figs.py first)"""
import os, sys, subprocess, datetime, math, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from fa_calc import calc

C = calc(); IN = C["IN"]; G = C["geo"]


def f(x, d=1):
    s = f"{x:,.{d}f}".replace(",", "{\\,}")
    return s.replace("-", "$-$") if x < 0 else s


def m(x, d=1):
    return f"{x:,.{d}f}".replace(",", "\\,")


def esc(s):
    return s.replace("&", "\\&").replace("%", "\\%").replace("_", "\\_").replace("#", "\\#")


def table(head, rows, spec=None, caption=None, label=None, size="\\small"):
    spec = spec or ("l" + "r" * (len(head) - 1))
    out = ["\\begin{table}[htbp]\\centering", size]
    if caption:
        out.append(f"\\caption{{{caption}}}" + (f"\\label{{{label}}}" if label else ""))
    out += [f"\\begin{{tabular}}{{{spec}}}", "\\toprule", " & ".join(head) + " \\\\", "\\midrule"]
    out += [" & ".join(re.sub(r"(?<!\\)%", r"\\%", str(c)) for c in r) + " \\\\" for r in rows]
    out += ["\\bottomrule", "\\end{tabular}", "\\end{table}"]
    return "\n".join(out)


def fig(name, caption, label, width="\\textwidth"):
    return f"\\begin{{figure}}[htbp]\\centering\\includegraphics[width={width}]{{fa/{name}}}\\caption{{{caption}}}\\label{{{label}}}\\end{{figure}}"


P = G["P"]; aH = G["aH"]; K = C["kin"]; A = C["A"]; B = C["B"]; OP = C["open"]; SP = C["springs"]; PN = C["pins"]; T = C["T"]; GD = C["guide"]; J = C["jaws"]; FT = C["foot"]
SS = C["ss"]; SN = G["spring_names"]; SFR = IN["SF"]; mu0, mu1 = IN["mu"]
cA = C["case"]["A"]; cB = C["case"]["B"]; cBL = C["case"]["B_lever"]
B1 = B["Fc1"]
from fa_extra import calc_extra
XR = calc_extra()

doc = []
w = doc.append
w(r"""\documentclass[10pt,a4paper]{article}
\usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}
\usepackage{mathpazo}\usepackage[scaled=0.92]{helvet}
\usepackage[a4paper,margin=22mm,top=20mm,bottom=22mm]{geometry}
\usepackage{graphicx,booktabs,array,amsmath,xcolor,microtype,enumitem,titlesec,fancyhdr,caption,tabularx}
\usepackage[hidelinks]{hyperref}
\definecolor{ink}{HTML}{1B2129}\definecolor{brand}{HTML}{024731}\definecolor{warn}{HTML}{B35C00}\definecolor{dim}{HTML}{5B6672}
\titleformat{\section}{\sffamily\large\bfseries\color{brand}}{\thesection}{0.7em}{}
\titleformat{\subsection}{\sffamily\normalsize\bfseries\color{ink}}{\thesubsection}{0.6em}{}
\titleformat{\paragraph}[runin]{\sffamily\small\bfseries}{}{}{}[.]
\captionsetup{font={small,sf},labelfont=bf,justification=raggedright,singlelinecheck=false}
\setlist{itemsep=1pt,topsep=3pt}
\pagestyle{fancy}\fancyhf{}\renewcommand{\headrulewidth}{0pt}
\fancyfoot[L]{\sffamily\scriptsize\color{dim}SRAM installation tool -- force analysis}\fancyfoot[R]{\sffamily\scriptsize\color{dim}\thepage}
\newcommand{\N}{\,\mathrm{N}}\newcommand{\mm}{\,\mathrm{mm}}\newcommand{\MPa}{\,\mathrm{MPa}}\newcommand{\Nmm}{\,\mathrm{N\,mm}}\newcommand{\Nm}{\,\mathrm{N\,m}}
\newcommand{\boxnote}[2]{\par\smallskip\noindent\colorbox{#1!8}{\parbox{\dimexpr\linewidth-2\fboxsep}{\small #2}}\par\smallskip}
\setlength{\parindent}{0pt}\setlength{\parskip}{4pt}
\renewcommand{\topfraction}{0.9}\renewcommand{\bottomfraction}{0.8}\renewcommand{\textfraction}{0.08}\renewcommand{\floatpagefraction}{0.75}\setcounter{topnumber}{3}\setcounter{totalnumber}{5}
\renewcommand{\arraystretch}{1.12}
\begin{document}
""")
today = datetime.date.today().strftime("%-d %B %Y")
w(r"""{\sffamily\color{brand}\Large\bfseries SRAM installation tool: force analysis}\par
\vspace{2pt}{\sffamily\small Belle II KLM SRAM-card service task. Vertical handles. Versions A (hard stop) and B (force limiter).\quad """ + today + r"""}\par
\vspace{2pt}{\sffamily\footnotesize\color{dim}Every number below is computed from the 3D model (\texttt{sram\_tool.py}): its constants, the geometry of its parts and cuts through its solids. The scripts \texttt{docs/fa\_numbers.py}, \texttt{fa\_calc.py}, \texttt{fa\_extra.py}, \texttt{fa\_figs.py} and \texttt{fa\_tex.py} rebuild this document.}\par\medskip
""")
# ================================================================================================ summary
rows_sum = []; low = []
def srow(what, load, val, strength, unit="MPa", d=1, ref=""):
    ratio = strength / val if val else float("inf")
    col = "" if ratio >= SFR else ("\\color{warn}" if ratio >= 1 else "\\color{red}")
    rows_sum.append([what, load, f"{f(val, d)} {unit}", f"{f(strength, 0)} {unit}", f"{col}{f(ratio, 2) if ratio < 100 else '$>$100'}"])
    if ratio < SFR:
        low.append((what, ratio, ref))
def group(t):
    rows_sum.append([f"\\multicolumn{{5}}{{l}}{{\\textit{{{t}}}}}", None, None, None, None])
mx = lambda rows: max(rows, key=lambda r: r["sig"])
fjw, bjw = J["front_push"]["worst"], J["back_push"]["worst"]
group("Steel bar: 304 annealed, minimum yield 205 MPa")
srow(f"Front jaw, worst section $x$ = {f(fjw['x'], 1)} (sec. \\ref{{sec:jaws}})", f"B, {f(B1)} N", fjw["sig"], IN["Sy_304"], ref="front jaw")
srow(f"Back jaw, worst section $x$ = {f(bjw['x'], 1)}", f"B, {f(B1)} N", bjw["sig"], IN["Sy_304"], ref="back jaw")
group(f"Steel sheet: 4130 normalized (AMS 6345), minimum yield {f(IN['Sy_301q'], 0)} MPa: foot rail")
_RN = dict(tab="tab, front corner", root_wall="wall's rear corner over the tab", bend_start="wall at the board edge", wall_on_board="flange: bend relief and bend")
for k_, v_ in sorted(FT["regions"].items(), key=lambda kv: -kv[1][0]):
    if k_ == "bridge_tail":
        continue
    srow(f"Foot rail, {_RN.get(k_, k_)} (FE, sec. \\ref{{sec:foot}})", f"pull-off {f(IN['F_pull'], 0)} N", v_[0], IN["Sy_301q"], d=0, ref="foot rail")
group(f"Printed PETG: {f(IN['S_petg'], 0)} MPa in the layers, {f(IN['S_petg_z'], 0)} MPa across them (all parts print flat)")
srow("Lever A, long arm (sec. \\ref{sec:petg})", f"A, {f(IN['F_mate'], 0)} N, dry", mx(T["lever_A"])["sig"], IN["S_petg"], ref="lever")
srow("Lever A with the grip on the stop screw", f"{f(IN['F_sq'], 0)} N squeeze", mx(T["lever_A_stop"])["sig"], IN["S_petg"], ref="lever")
srow("Lever B, bar and long arm", "highest preload, full give", mx(T["lever_B"])["sig"], IN["S_petg"], ref="lever")
srow("Lever, short arm (A / B)", "as above", max(mx(T["arm_A"])["sig"], mx(T["arm_B"])["sig"]), IN["S_petg"], ref="lever")
srow("Moving grip B and its hinge plates", f"{f(IN['F_sq'], 0)} N squeeze", max(mx(g_["rows"])["sig"] for g_ in T["grip_B"]), IN["S_petg"], ref="grip")
srow("Fixed grip (every case)", "worst", max(mx(v)["sig"] for v in T["fixed"].values()), IN["S_petg"], ref="frame")
srow("Frame ears (pivot pin)", "worst", max(mx(T["ears"][v])["sig"] for v in "AB"), IN["S_petg"], ref="frame")
srow("Slider's guide channel, at the tower", "worst", max(mx(T["channel"][v])["sig"] for v in ("A", "B", "pull")), IN["S_petg"], d=2, ref="channel")
srow("Slider's guide channel, the wall the slider presses", f"B, {f(B1)} N", max(T["channel"]["wall_A"]["sig"], T["channel"]["wall_B"]["sig"]), IN["S_petg"], ref="channel")
srow("Slider", "worst", max(mx(T["slider"][v])["sig"] for v in "AB"), IN["S_petg"], d=2, ref="slider")
srow("Tower", "worst", max(mx(T["tower"][v])["sig"] for v in "AB"), IN["S_petg"], d=2, ref="tower")
srow("Carriage block (front part, riser)", f"B, {f(B1)} N", max(q["sig"] for v in "AB" for q in T["block"][v].values()), IN["S_petg"], d=2, ref="block")
srow("Riser: the drive pin's hole (bearing)", f"B, {f(B1)} N", max(PN[v]["dpin_bear_riser"] for v in "AB"), IN["S_petg"], ref="riser")
xlow = sorted([r for r in XR["rows"] if not r.get("local") and "PETG" in r["mat"]], key=lambda r: r["fos"])
for r in [q for q in xlow if q["fos"] < SFR] or xlow[:1]:
    srow(esc(r["part"]) + " (sec. \\ref{sec:extra})", esc(r["case"]), r["sig"], r["S"], d=2, ref="other parts")
group("Bought parts, screws, inserts")
g_B = GD["rows"]["B"]; g_A = GD["rows"]["A"]
srow("Linear guide MGN9H, use of its static rating (sec. \\ref{sec:guide})", f"B, {f(B1)} N", g_B["use"] * 100, 100, unit="\\%", d=0, ref="guide")
srow("Drive pin's bearing MR105ZZ, static rating", f"B, {f(B1)} N", PN["A"]["Q"] * 0 + max(PN[v]["Q"] for v in "AB"), IN["C0_MR105"], unit="N", d=0, ref="bearing")
srow("Carriage screws M3, tension", f"B, {f(B1)} N", GD["T_car"], GD["T_car_proof"], unit="N", d=0)
srow("Rail screws M3 into inserts, tension", f"B, {f(B1)} N", GD["T_rail"], IN["insert_M3"], unit="N", d=0, ref="the rail screws' inserts")
srow("Jaw screws M4 into inserts, tension", f"B, {f(B1)} N", max(J["jaw_screws"]["T"]), IN["insert_M4"], unit="N", d=0)
srow("Clamp screws M4 (back jaw), tension", f"B, {f(B1)} N", max(J["clamp_screws"]["T"]), J["clamp_screws"]["proof"], unit="N", d=0)
srow("Limiter set-screw insert M3, pushed out (sec. \\ref{sec:preload})", "highest setting, full give", SS["Smax"], IN["insert_M3"], unit="N", d=1)
srow("Pins (hardened dowels), bending: pivot / drive pin", "worst", max(max(PN[v]["piv_sig"], PN[v]["dpin_sig"]) for v in "AB"), IN["pin_Sy"], d=0)
guide_low = [q for q in low if q[2] in ("guide", "bearing")]
low[:] = [q for q in low if q[2] not in ("guide", "bearing")]
w(r"\section*{Summary}")
hA = A["rows"][IN["F_mate"]]
w(f"""The tool's lever turns about a pin along $z$; its short arm pushes a slider along the tool, and a slot in the slider, slanted {f(G['theta'], 0)}°, pushes the drive pin, the carriage block and the
front jaw {f(G['stroke'], 0)}\\,mm along $z$ onto the card. A ball bearing on the drive pin rolls in the slot. Without friction the hand's force is multiplied by {f(K['ideal'], 2)} at the end of the stroke;
with the slider's guide and the pins greased ($\\mu$ = {mu0:g}) a {f(IN['F_mate'], 0)}\\,N card needs {f(hA[1]['Fh'], 1)}\\,N at the grip, dry ($\\mu$ = {mu1:g}) {f(hA[2]['Fh'], 1)}\\,N.
Version~A ends the stroke on a stop screw. In version~B the grip drives the lever only through a spring: it is set on a kitchen scale so the grip gives at {f(IN['F_mate'], 0)}\\,N on the card, and the card then gets at most
{f(B1, 1)}\\,N when the grip lands {f(B['travel'], 1)}\\,mm later (the most at the lowest friction).
\\textbf{{Design rule:}} a factor of safety of at least {f(SFR, 0)} on the strength of ordinary materials (annealed 304 stainless, printed PETG). Table~\\ref{{tab:summary}} lists every check.""")
T_ = table(["Part, check", "load case", "computed", "strength", "factor"], rows_sum, spec="p{6.3cm}p{2.6cm}rrr",
           caption=f"All checks (sec.~\\ref{{sec:extra}}: the lowest only). Factors below {f(SFR, 0)} are marked.", label="tab:summary", size="\\footnotesize")
T_ = re.sub(r"(\\multicolumn\{5\}\{l\}\{\\textit\{[^}]*\}\}) & None & None & None & None", r"\1", T_)
w(T_)
worst_open = OP["worst"]
_lowtxt = ("Below a factor of " + f(SFR, 0) + " on ordinary materials: " + "; ".join(sorted(set(r for _, _, r in low if r))) + ".") if low else ("Every printed and steel part meets the factor of " + f(SFR, 0) + ".")
w(f"""\\boxnote{{{'warn' if (low or guide_low) else 'brand'}}}{{\\textbf{{Findings (vertical handles, model of 15 December night).}} {_lowtxt}
\\begin{{itemize}}
\\item \\textbf{{Friction decides the hand force.}} A pin sliding in the slot, dry, would have needed {f(A['rows'][IN['F_mate']][2]['Fh'] if False else 0, 0) if False else ''}about twice the hand force and the return spring could not have opened the jaw;
the bearing on the drive pin and the guide channel over the slider fix both: the return spring opens the jaw with a margin of at least {f(worst_open['margin'], 2)} (dry, the jaw lifted against its own weight; sec.~\\ref{{sec:open}}).
Grease the slider's sides and the pins.
\\item \\textbf{{MGN9H}}: {f(g_B['use'] * 100, 0)}\\,\\% of its static rating in B ({f(g_A['use'] * 100, 0)}\\,\\% in A), a factor of {f(1 / g_B['use'], 2)} (was 2.2, accepted on 15 December). The card is now {f(g_B['arm_x'], 0)}\\,mm in front of the drive pin and {f(g_B['arm_y'], 0)}\\,mm below it,
so the carriage holds a larger pitch and yaw moment. The static rating is the load that leaves dents of 0.0001 of a ball's diameter, not a failure load; the maker's guidance for normal loading is a factor of 1 to 3.5. To be accepted or not (sec.~\\ref{{sec:guide}}).
\\item \\textbf{{The drive pin's bearing}} (MR105ZZ) carries {f(max(PN[v]['Q'] for v in 'AB'), 0)}\\,N, {f(max(PN[v]['rb_use'] for v in 'AB') * 100, 0)}\\,\\% of its static rating; it rolls on the printed slot's wall, which beds in by about {f(max(PN[v]['bed_d'] for v in 'AB') * 1000, 0)}\\,$\\mu$m (sec.~\\ref{{sec:pins}}).
\\item \\textbf{{Version A does not limit the force}}: if a card jams before the stop, the card gets the hand's force times {f(K['ideal'], 1)} (no friction): a {f(IN['F_sq'], 0)}\\,N squeeze would put {f(A['blocked'], 0)}\\,N on it. Version~B does not have this problem.
\\item \\textbf{{To measure before use:}} the force to seat a card ({f(IN['F_mate'], 0)}\\,N assumed) and to pull it off ({f(IN['F_pull'], 0)}\\,N assumed), on a spare board, and calibrate version~B on the kitchen scale after greasing.
\\end{{itemize}}}}""")
w(r"{\small\setlength{\parskip}{0pt}\tableofcontents}")

# ================================================================================================ 1. tool and loads
w(r"\section{The tool, its coordinates and the loads}")
w(f"""Figure~\\ref{{fig:overview}} shows the tool from the component side, in the working position with a card seated. The coordinates are those of the model: $x$ is the depth from the motherboard's front edge
(the tool's grips are at negative $x$), $y$ is up in the crate (the RHIC modules are below, the SCROD above), and $z$ points out of the board's component side, the direction the card moves to go on.
The points used throughout:
\\begin{{itemize}}
\\item $P = ({m(P[0])},\\ {m(P[1])})$: the lever's pivot pin (5\\,mm), along $z$, in the frame's two ears.
\\item $S = ({m(G['spin'][0])},\\ {m(G['spin'][1], 2)})$: the slider pin (4\\,mm) in the slider's fork, $r$ = {m(K['r'][0], 2)}\\,mm from $P$ with the jaw closed ({m(K['r'][1], 2)} at mid-stroke).
\\item $D = ({m(G['D'][0])},\\ {m(G['D'][1], 2)},\\ {m(G['D'][2])})$: the drive pin (5\\,mm) in the carriage block's riser, with its bearing in the slider's slot.
\\item $H$: the hand on the grips, at $x_H$ = {m(G['xH'], 0)} (the grips' middle), $a_H$ = {m(aH, 0)}\\,mm from the pivot. $B$, $T$: the return spring's ends.
\\item $J$: the card force, the middle of the connector J1 ($x$ {m(G['j1'][0])} to {m(G['j1'][1])}): $x_J$ = {m(G['x_card'])}. $K$: the anvil under the board, $x_K$ = {m(G['x_anvil'], 2)}.
\\end{{itemize}}""")
w(fig("fig_overview.pdf", "The tool (version A) from the component side, card seated: lever bold, slider green, return spring blue; grey: frame, carriage block, jaws, card. Dimensions in mm.", "fig:overview"))
w(r"\subsection{Inputs and assumptions}")
w(table(["Input", "value", "where from"], [
    ["Force to seat a card (largest)", f"{f(IN['F_mate'], 0)} N", "assumed; to be measured"],
    ["Force to pull a card off", f"{f(IN['F_pull'], 0)} N", "assumed; to be measured"],
    ["Hard squeeze of the grips (over-squeeze case)", f"{f(IN['F_sq'], 0)} N", "assumed: a firm squeeze"],
    ["Friction: pins in printed holes, slider in its guide", f"{mu0:g} greased, {mu1:g} dry", "assumed bounds"],
    ["Friction: the drive pin's bearing rolling in the slot", "0.01", "rolling; taken high"],
    ["What resists the jaw opening by itself", f"{f(IN['F_drag'][0], 1)} N; {f(IN['F_drag'][1], 1)} N with the jaw lifted against its weight", "rail seals; jaw, block and carriage about 0.17 kg"],
    ["Hand position on the grips", f"$x$ = {f(G['xH'], 0)}; also $-119$ to $-165$", "the grips' middle; the loops' openings"],
], spec="p{5.6cm}lp{5.0cm}", caption="Loads and assumptions. The two connector forces are the inputs that matter most; they scale every stress in proportion."))
w(table(["Material", "property", "value", "source"], [
    ["PETG, printed (frame, lever, grips, slider, block)", "strength in the plane of the layers", f"{f(IN['S_petg'], 0)} MPa", "PolyMax PETG-ESD data sheet [1]"],
    ["", "across the layers", f"{f(IN['S_petg_z'], 0)} MPa", "same [1]"],
    ["", "allowable (factor 3)", f"{f(IN['S_petg'] / SFR, 0)} / {f(IN['S_petg_z'] / SFR, 1)} MPa", "design rule"],
    ["304 stainless, annealed (jaws, hook, rod)", "minimum yield; allowable", f"{f(IN['Sy_304'], 0)}; {f(IN['Sy_304'] / SFR, 0)} MPa", "ASTM A276"],
    ["4130 steel sheet, normalized (foot rail)", "minimum yield", f"{f(IN['Sy_301q'], 0)} MPa", "AMS 6345 [2]"],
    ["Dowel pins, hardened (ISO 8734)", "yield, taken low", f"{f(IN['pin_Sy'], 0)} MPa", ""],
    ["A2-70 screws", "proof stress", f"{f(IN['A2_70_proof'], 0)} MPa", "ISO 3506-1"],
    ["Heat-set inserts in PETG", "pull-out, M3 / M4 (average)", f"{f(IN['insert_M3'], 0)} / {f(IN['insert_M4'], 0)} N", "3D People white paper [3]"],
    ["MGN9H carriage", "$C_0$; $M_R$, $M_P$, $M_Y$", f"{f(IN['C0'] / 1000, 2)} kN; {f(IN['MR'], 2)}, {f(IN['MP'], 2)}, {f(IN['MY'], 2)} N\\,m", "lower of two data sheets [4]"],
    ["MR105ZZ bearing (5 $\\times$ 10 $\\times$ 4)", "static radial rating $C_0$", f"{f(IN['C0_MR105'], 0)} N", "makers' tables"],
], spec="p{4.3cm}p{3.4cm}lp{3.2cm}", caption="Materials and parts. The frame, lever, grips, slider and carriage block print flat ($x$--$y$ plane on the bed), so every stress below runs in the plane of the layers.", size="\\footnotesize"))

# ================================================================================================ 2. mechanism, version A
w(r"\section{The mechanism and the hand force (version A)}\label{sec:lever}")
d0 = K["dx"][0]; dy = abs(K["dy"])
w(f"""\\paragraph{{The chain}} The hand turns the lever about $P$. The lever's short arm pushes the slider pin at $S$; the pin can only move along $x$ with the slider, and the lever's hole is a short slot along the arm,
so the lever pushes the pin across the arm (tangentially) with $F_t$. Its $x$ part drives the slider, $F_s = F_t\\,|d_y|/r$ ($d_y$ = {m(dy, 0)}\\,mm, the pin's depth below $P$). The slider's slot, slanted $\\theta$ = {m(G['theta'], 1)}°
to $x$, turns $F_s$ into the drive pin's push along $z$, and that is the card force $F_c$. Free bodies in Fig.~\\ref{{fig:fbdA}}.
\\paragraph{{Without friction}} Moments about $P$, $F_H a_H = F_t\\,r$, and the slot's work, $F_s\\,\\Delta x = F_c\\,\\Delta z$ with $\\Delta z/\\Delta x$ = $\\tan\\theta$ = {m(G['stroke'], 0)}/{m(G['s_trav'], 0)}:
\\begin{{equation}} \\frac{{F_c}}{{F_H}} = \\frac{{a_H}}{{r}}\\cdot\\frac{{|d_y|}}{{r}}\\cdot\\frac{{1}}{{\\tan\\theta}} = \\frac{{{m(aH, 0)}\\times{m(dy, 0)}}}{{{m(K['r'][0], 2)}^2\\times{m(math.tan(math.radians(G['theta'])), 3)}}} = {m(K['ideal'], 3)} \\end{{equation}}
with the jaw closed ({m(K['ideal_mid'], 3)} at mid-stroke, where $r$ = {m(K['r'][1], 0)}). The hand moves {f(K['hand_travel'], 1)}\\,mm at $x_H$ for the jaw's {f(G['stroke'], 0)}\\,mm.
\\paragraph{{With friction}} Three things resist, and each is in the calculation:
\\begin{{itemize}}
\\item the slot: the bearing's normal force $N$ and its rolling friction $\\mu_r N$ ($\\mu_r$ = 0.01) give $F_{{slot}} = F_c\\tan(\\theta + \\arctan\\mu_r)$ along $x$ and $F_c$ along $z$;
\\item the slider's guide: the slot pushes the slider sideways (along $z$) with $F_c$; the guide channel over the slider takes it right at the drive pin, with friction $\\mu F_c$; the lever's push across the slider ($F_t$'s $y$ part, $F_t d_x/r$) adds $\\mu\\,|F_{{ty}}|$:
$F_s = F_{{slot}} + \\mu\\,(F_c + |F_{{ty}}|)$;
\\item the pins: the pivot (radius 2.5\\,mm, load $R$) and the slider pin (2.0\\,mm, load $F_t$) turn in printed holes: $\\mu(2.5R + 2.0F_t)$ on the lever.
\\end{{itemize}}
The return spring pushes the lever's arm up {f(SP['rs']['arm_seat'], 0)}\\,mm behind $P$, against the squeeze. So the hand gives
\\begin{{equation}} F_H\\,a_H = F_t\\,r + F_{{rs}}\\,a_{{rs}} + \\mu\\,(2.5\\,R + 2.0\\,F_t),\\qquad F_t = F_s\\,\\frac{{r}}{{|d_y|}} \\end{{equation}}
solved by iteration ($R$ depends on $F_H$).""")
w(fig("fig_fbd_A.pdf", f"Version A, card seated at {f(IN['F_mate'], 0)}\\,N, dry. (a) The lever, forces on it to scale. (b) The slider and the jaw side from the RHIC side: the forces that make the slider push the jaw.", "fig:fbdA"))
rowsA = []
for F, rr in A["rows"].items():
    for r in rr:
        rowsA.append([f(F, 0), f"{r['mu']:g}", f(r["F_slot"], 1), f(r["Fs"], 1), f(r["Ft"], 1), f(r["R"], 1), f(r["Fh"], 1), f(F / r["Fh"], 2)])
w(table(["card (N)", "$\\mu$", "$F_{slot}$ (N)", "$F_s$ (N)", "$F_t$ (N)", "$R$ (N)", "$F_H$ (N)", "$F_c/F_H$"], rowsA, spec="rrrrrrrr",
        caption=f"Version A, jaw closed: what the hand must give, without friction, greased and dry; the return spring ({f(SP['rs']['F_seat'], 1)}\\,N) included. To start closing from fully open the hand gives {f(A['start']['Fh'], 1)}\\,N (the return spring alone: {f(A['start_ideal']['Fh'], 1)})."))
st = A["stop"]
w(f"""\\boxnote{{warn}}{{\\textbf{{Version A does not limit the force.}} Its stop screw ends the stroke where a card is seated; if a card jams before that, the card gets whatever the hand gives times up to {f(K['ideal'], 2)}:
a {f(IN['F_sq'], 0)}\\,N squeeze could put {f(A['blocked'], 0)}\\,N on it. With the grip on the stop screw ($x$ = {m(st['x'], 1)}, {m(st['a'], 1)}\\,mm from $P$) and a card seated at {f(IN['F_mate'], 0)}\\,N,
a {f(IN['F_sq'], 0)}\\,N squeeze puts $C$ = {m(st['C'], 1)}\\,N on the screw; the lever's chain stays at the card's {f(IN['F_mate'], 0)}\\,N.}}""")

# ================================================================================================ 3. version B
w(r"\section{The force limiter (version B)}\label{sec:limiter}")
gl = SP["gl"]
w(f"""In version B the moving grip is a part of its own. It hangs on the lever's pivot pin by two hinge plates outside the frame's ears and drives the lever only through the limiter spring
(""" + esc(SN['gl']) + f"""), which stands in a pocket of the lever's bar, $a_S$ = {m(B['aS'], 1)}\\,mm behind $P$, under a set screw in the grip (Fig.~\\ref{{fig:fbdB}}). A 4\\,mm guide pin in the bar runs in a loose arc slot in the grip:
it holds the grip at rest against the spring's preload and pulls the lever when a card is pulled off.
\\paragraph{{The give}} The lever sees only the spring: $S\\,a_S = F_t\\,r + F_{{rs}}a_{{rs}} + \\mu(\\ldots)$, as in version A with $S a_S$ in place of $F_H a_H$. Squeezing harder only compresses the spring:
the grip gives up to {f(B['travel'], 1)}\\,mm at the spring ($\\Delta S$ = {m(B['k'], 3)} $\\times$ {m(B['travel'], 1)} = {m(B['dS'], 2)}\\,N) and then lands on the stop boss of the fixed grip.
\\paragraph{{Calibration}} The card force at the give depends on the friction, so the preload is not trusted to the drawing: on the bench the set screw is turned until the grip gives at {f(IN['F_mate'], 0)}\\,N on a kitchen scale
({f(IN['F_mate'] / 9.81, 1)}\\,kg). The table gives, for each friction, the preload that calibration ends at and what the card gets at the full give:""")
calrows = [[f"{mu:g}", f(c_["S0"], 2), f(c_["S1"], 2), f(c_["Fc1"], 1)] for mu, c_ in B["cal"].items()]
w(table(["$\\mu$", "preload $S_0$ (N)", "full give $S_1$ (N)", "card at the full give (N)"], calrows, spec="rrrr",
        caption=f"Version B calibrated to give at {f(IN['F_mate'], 0)}\\,N. The model's nominal preload is set for $\\mu$ = {mu0:g}: {f(B['S0'], 2)}\\,N at {f(B['L0'], 2)}\\,mm. The set screw reaches every friction from {f(SS['mu_lo'], 2)} to {f(SS['mu_hi'], 2)}: grease the guide and the pins before calibrating."))
w(fig("fig_fbd_B.pdf", "Version B. (a) The moving grip landed on the fixed grip in an over-squeeze; (b) the lever at the highest preload the set screw allows, full give, dry (the largest lever-side forces).", "fig:fbdB"))
hands = B["hands"]
w(f"""\\paragraph{{The grip}} Moments about $P$ on the grip (no load on the guide pin during the give): $F_H a_H = S\\,a_S$; the hinge carries the rest, $R_G = F_H - S$, and once landed
$C = (F\\,a_H - S_1 a_S)/a_C$ goes into the stop boss ($a_C$ = {m(B['aC'], 1)}\\,mm):""")
w(table(["hand at $x$", "$a_H$ (mm)", "$F_H$ at the give (N)", "$F_H$ full give (N)", f"$C$, {f(IN['F_sq'], 0)} N (N)", f"$R_G$, {f(IN['F_sq'], 0)} N (N)"],
        [[f(r["xh"], 0), f(r["ah"], 0), f(r["Fh0"], 1), f(r["Fh1"], 1), f(r["sq"][IN["F_sq"]]["C"], 1), f(r["sq"][IN["F_sq"]]["RG"], 1)] for r in hands],
        spec="rrrrrr", caption="Hand forces at the nominal preload, and the loads of a hard over-squeeze, along the loops."))
rg = SS["rng"]
w(r"\subsection{Setting the preload: the set screw over the spring}\label{sec:preload}")
w(f"""The spring's upper end sits on a printed solid disc ({f(SS['wash_t'], 1)} $\\times$ {f(SS['wash_od'], 1)}\\,mm) pushed down by an M3 $\\times$ {SS['len']} ISO 4026 set screw in an M3 $\\times$ {f(SS['ins_l'], 1)} heat-set insert at the top of the grip,
{f(SS['rec'], 0)}\\,mm down a {f(SS['access_d'], 1)}\\,mm hole; a 1.5\\,mm hex key reaches it from above. The screw's tip at height $y_s$ sets the spring's length $L = y_s - t_w - y_{{bot}}$.""")
w(table(["setting", "tip $y_s$", "$L$ (mm)", "$S$ (N)", "card, give (N)", "card, full give (N)"], [
    [name, f(rg[k]['tip'], 2), f(rg[k]['L'], 2), f(rg[k]['S'], 2), f(rg[k]['Fc'], 1), f(rg[k]['Fc1'], 1)]
    for k, name in (("max", "screw end flush with the top"), ("nom", "nominal"), ("min", "3 mm (6 threads) left in the insert"))],
    spec="p{4.6cm}rrrrr", size="\\footnotesize", caption=f"Range of the set screw (card forces greased, $\\mu$ = {mu0:g})."))
w(f"""One turn moves the seat {f(SS['pitch'], 1)}\\,mm: {f(SS['per_turn_S'], 2)}\\,N of spring, about {f(SS['per_turn_F'], 1)}\\,N on the card ({f(SS['per_turn_F'] / 9.81 * 1000, 0)}\\,g on the scale).
\\paragraph{{Calibration on the bench}} (1) Fix the tool by its frame with the front jaw over a kitchen scale, a small block on the pan where the card would be; tare. (2) Squeeze slowly until the grip starts to turn on the lever
(the landing gap starts to close); read the scale. (3) Screw in to raise the force, out to lower it, until it gives at {f(IN['F_mate'] / 9.81, 1)}\\,kg. (4) Repeat three times. (5) A drop of removable thread locker.
\\paragraph{{Screw, insert and seat}} The largest spring force the screw can see is the shortest setting at the full give, {f(SS['Smax'], 1)}\\,N: the insert would need about {f(SS['insert'], 0)}\\,N to push out;
thread shear in the insert {f(SS['tau_thr'], 1)}\\,MPa; the screw's flat point on the disc {f(SS['sig_point'], 1)}\\,MPa; the disc as a plate on the point under the spring's end ring {f(SS['sig_disc'], 1)}\\,MPa (factor {f(IN['S_petg'] / SS['sig_disc'], 1)}).""")

# ================================================================================================ 4. opening
w(r"\section{Opening: the return spring, and pulling a card off}\label{sec:open}")
wo = OP["worst"]
oprows = [[("closed" if q["s"] == 0 else "open"), f(q["Fd"], 1), f"{q['mu']:g}", f(q["have"], 0), f(q["need"], 0), f(q["margin"], 2)] for q in OP["rows"]]
w(f"""When the hand lets go, the return spring ({esc(SN['rs'])}, between the fixed grip's top and the lever's arm) turns the lever back. The lever pulls the slider back, and the slot's other wall lifts the drive pin,
so the jaw opens. What resists is small: the jaw side's drag $F_d$ on the slot (the same chain as above with $F_d$ in place of $F_c$), the slider's guide and the pins. The spring's torque against what it needs:""")
w(table(["position", "$F_d$ (N)", "$\\mu$", "spring (N mm)", "needed (N mm)", "margin"], oprows, spec="lrrrrr",
        caption=f"The return spring opening the jaw. The smallest margin, {f(wo['margin'], 2)}, is dry with the jaw lifted against its own weight; in use (jaw horizontal) and greased it is several times larger."))
pl = OP["pull"]
w(f"""\\paragraph{{Pulling a card off}} The hand opens the grips with force: fingers on the finger loop's bottom bar, thumb on the thumb loop's top bar, at $x$ = {m(OP['xloop'], 0)} ({m(OP['aL'], 0)}\\,mm from $P$).
For {f(IN['F_pull'], 0)}\\,N at the card it gives {f(pl[0.0]['Fo'], 1)}\\,N without friction, {f(pl[mu0]['Fo'], 1)}\\,N greased and {f(pl[mu1]['Fo'], 1)}\\,N dry (the return spring helps).
In version B the grip pulls the lever through the guide pin, {m(OP['rho'], 1)}\\,mm from $P$: {f(OP['Gpin'], 1)}\\,N on the pin (dry).""")

# ================================================================================================ 5. springs
w(r"\section{Springs}\label{sec:springs}")
rows = []
for k, name in (("rs", "return spring: " + esc(SN["rs"])), ("ls", "latch spring: " + esc(SN["ls"])), ("gl", "limiter spring, B: " + esc(SN["gl"]) + " (nominal)")):
    q = SP[k]
    if k == "rs":
        L1_, L2_, F1_, F2_ = q["L_seat"], q["L_open"], q["F_seat"], q["F_open"]; lab = "closed / open"
    elif k == "ls":
        L1_, L2_, F1_, F2_ = q["L_closed"], q["L_pulled"], q["F_closed"], q["F_pulled"]; lab = "closed / pulled"
    else:
        L1_, L2_, F1_, F2_ = q["L0"], q["L1"], q["F0"], q["F1"]; lab = "installed / full give"
    rows.append([name, f"{f(q['k'], 3)}", f"{f(q['free'], 2)}", lab, f"{f(L1_, 2)} / {f(L2_, 2)}", f"{f(F1_, 2)} / {f(F2_, 2)}", f"{f(q['fmax'], 1)}", f"{f(q['pct'], 0)} %"])
w(f"""Stock compression springs from Acxess Spring. Each force is $F = k(L_f - L)$ with the length the model gives; the last column is the largest force as a share of the maker's maximum.
The limiter spring at the shortest setting and full give reaches {f(SS['Smax'] / SP['gl']['fmax'] * 100, 0)}\\,\\%. The return spring's upper end turns with the lever, so it leans by up to {f(SP['rs']['tilt'], 1)}° when open;
its guide pins (a {f(G['rs']['guide_d'], 1)}\\,mm one on the fixed grip, a short {f(G['rs']['guide_dt'], 1)}\\,mm one under the arm) keep it in place, and the model checks they never touch the coil.
At the hand it gives {f(SP['rs']['hand_open'], 2)}\\,N with the grips open and {f(SP['rs']['hand_seat'], 2)}\\,N closed.""")
w(table(["spring", "$k$ (N/mm)", "$L_f$ (mm)", "positions", "$L$ (mm)", "$F$ (N)", "$F_{max}$ (N)", "use"], rows, spec="p{3.4cm}rrlrrrr", size="\\footnotesize",
        caption="Springs: lengths from the model, forces from the rates; rates, free lengths and maximum loads from the maker's catalogue pages [5]."))

# ================================================================================================ 6. pins
w(r"\section{Pins, the drive pin's bearing and their holes}\label{sec:pins}")
pA, pB = PN["A"], PN["B"]
w(f"""The pins are hardened dowels (ISO 8734); the holes are printed PETG. Shear $\\tau = F/(2\\pi d^2/4)$ for a pin held at both ends, bearing $\\sigma_b = F/(d\\,t)$ in each printed part of width $t$,
the pivot pin bending between the ears' mid-planes ($\\ell$ = {m(pA['piv_span'], 1)}\\,mm, $M = R\\ell/4$). The drive pin is pressed {m(pA['emb'], 1)}\\,mm into the riser and its bearing's load acts {m(pA['a_load'], 1)}\\,mm above the riser:
it is a short cantilever, $M = Q a$, and its hole sees the largest bearing pressure $6Qa/(d e^2) + Q/(d e)$ ($e$ the depth pressed in).""")
w(table(["", f"A ({f(cA['Fc'], 0)} N, dry)", f"B ({f(cB['Fc'], 1)} N / highest preload)"], [
    ["pivot pin load $R$ (N)", f(pA["R"], 1), f(pB["R"], 1)],
    ["pivot pin: shear, bending (MPa)", f"{f(pA['piv_tau'], 2)}, {f(pA['piv_sig'], 1)}", f"{f(pB['piv_tau'], 2)}, {f(pB['piv_sig'], 1)}"],
    ["bearing: lever / frame ears (MPa)", f"{f(pA['piv_bear_lev'], 2)} / {f(pA['piv_bear_ear'], 2)}", f"{f(pB['piv_bear_lev'], 2)} / {f(pB['piv_bear_ear'], 2)}"],
    ["slider pin load $F_t$ (N)", f(pA["Ft"], 1), f(pB["Ft"], 1)],
    ["slider pin: shear (MPa); bearing in the lever / the fork (MPa)", f"{f(pA['spin_tau'], 2)}; {f(pA['spin_bear_lev'], 2)} / {f(pA['spin_bear_cheek'], 2)}", f"{f(pB['spin_tau'], 2)}; {f(pB['spin_bear_lev'], 2)} / {f(pB['spin_bear_cheek'], 2)}"],
    ["drive pin load $Q$ (N)", f(pA["Q"], 1), f(pB["Q"], 1)],
    ["drive pin: shear, bending (MPa)", f"{f(pA['dpin_tau'], 2)}, {f(pA['dpin_sig'], 1)}", f"{f(pB['dpin_tau'], 2)}, {f(pB['dpin_sig'], 1)}"],
    ["riser's hole round the drive pin, largest bearing (MPa)", f(pA["dpin_bear_riser"], 2), f(pB["dpin_bear_riser"], 2)],
    ["bearing MR105ZZ: share of its static rating", f"{f(pA['rb_use'] * 100, 0)} %", f"{f(pB['rb_use'] * 100, 0)} %"],
    ["bearing on the slot's wall: Hertz peak (MPa), half-width (mm)", f"{f(pA['hertz_p'], 0)}, {f(pA['hertz_b'], 2)}", f"{f(pB['hertz_p'], 0)}, {f(pB['hertz_b'], 2)}"],
], spec="lrr", caption="Pins and the drive pin's bearing at the design loads. The pins are at a few percent of their strength; the printed holes see a few MPa."))
hp = PN["hinge"]; gp = PN["guide"]
w(f"""\\paragraph{{The bearing on the slot's wall}} A steel ring (radius {f(5.0, 1)}\\,mm, {f(4.0, 0)}\\,mm wide) on a flat printed wall is a line contact: its peak pressure, $p = \\sqrt{{Q E^*/(\\pi R L)}}$
($E^*$ = {m(pA['Es'], 0)}\\,MPa), is above PETG's strength only along the line. The wall beds in until the contact is {f(max(pA['bed_w'], pB['bed_w']), 2)}\\,mm wide and the pressure {f(IN['S_petg'], 0)}\\,MPa: about {f(max(pA['bed_d'], pB['bed_d']) * 1000, 0)}\\,$\\mu$m deep,
which changes nothing (a 0.3\\,mm clearance runs all round the slider). The bearing itself carries {f(max(pA['rb_use'], pB['rb_use']) * 100, 0)}\\,\\% of its static rating; it turns only a fraction of a turn per stroke.
\\paragraph{{Hinge plates on the pivot pin (B)}} Worst over-squeeze ({f(IN['F_sq'], 0)}\\,N, hand nearest the pivot): $R_G$ = {m(hp['RG'], 1)}\\,N, {m(hp['per_plate'], 1)}\\,N per plate, bearing {m(hp['bear'], 2)}\\,MPa;
the pin, loaded {m(hp['arm'], 2)}\\,mm outside the ear, {m(hp['sig'], 1)}\\,MPa.
\\paragraph{{Guide pin (B)}} Only in the pull-off: {m(gp['G'], 1)}\\,N, shear {f(gp['tau'], 2)}\\,MPa, bearing {f(gp['bear'], 2)}\\,MPa.""")

# ================================================================================================ 7. printed parts
w(r"\section{Printed parts}\label{sec:petg}")
w(f"""Each printed part is checked at cuts through its solid in the model (holes, pockets and steps included). For each cut the script takes the area, the centroid and the second moments about both axes of the cut
and their product, sums the forces and moments of everything on one side of the cut, and finds the largest normal stress $\\sigma = N/A + $ (the bending of both moments) over the cut's outline.
All these parts print flat, so the stresses run in the plane of the layers: allowable {f(IN['S_petg'] / SFR, 0)}\\,MPa.""")
w(fig("fig_lever_bending.pdf", "Largest stress at each cut along the levers and grips.", "fig:levbend"))
def trow(name, rows):
    r = mx(rows); return [name, f(r["pos"], 1), f(r["A"], 0), f(r["sig"], 2), f(IN["S_petg"] / r["sig"], 1) if r["sig"] > 0 else "--"]
prow = [trow("lever A, long arm and grip (72 N, dry)", T["lever_A"]), trow("lever A, grip on the stop (150 N squeeze)", T["lever_A_stop"]),
        trow("lever B, bar and arm (highest preload, full give)", T["lever_B"]), trow("lever A, short arm (cut along $y$)", T["arm_A"]), trow("lever B, short arm", T["arm_B"]),
        trow("moving grip B (150 N squeeze, worst hand)", max((g_["rows"] for g_ in T["grip_B"]), key=lambda rr: mx(rr)["sig"])),
        trow("fixed grip, closing (A)", T["fixed"]["A_close"]), trow("fixed grip, on the stop (A, 150 N)", T["fixed"]["A_stop"]),
        trow("fixed grip, grip landed (B, 150 N)", T["fixed"]["B_land"]), trow("fixed grip, pulling a card off (dry)", T["fixed"]["A_pull"]),
        trow("frame ears at the pivot (A)", T["ears"]["A"]), trow("frame ears (B)", T["ears"]["B"]),
        trow("guide channel at the tower (A)", T["channel"]["A"]), trow("guide channel (B)", T["channel"]["B"]), trow("guide channel, pull-off", T["channel"]["pull"]),
        trow("slider (A)", T["slider"]["A"]), trow("slider (B)", T["slider"]["B"]), trow("tower (A)", T["tower"]["A"]), trow("tower (B)", T["tower"]["B"])]
for v in "AB":
    for k_, nm in (("y16", "carriage block, front part (cut at $y$ = 16)"), ("x_front", "carriage block, front part (cut at $x$ = $-$22)"), ("x_riser", "carriage block, riser (cut at $x$ = $-$25.5)")):
        q = T["block"][v][k_]; prow.append([f"{nm} ({v})", "", f(q["A"], 0), f(q["sig"], 2), f(IN["S_petg"] / q["sig"], 1)])
w(table(["part, case", "worst cut at", "$A$ (mm$^2$)", "$\\sigma$ (MPa)", "factor"], prow, spec="p{7.2cm}rrrr", size="\\footnotesize",
        caption="The printed parts: the worst cut of each, its area, the largest normal stress and the factor on 36\\,MPa."))
cw = T["channel"]["wall_B"]
w(f"""\\paragraph{{The guide channel's wall}} Besides the channel as a whole (above), the wall the slider presses is a plate held by the roof along its top edge: the slider's side load $F_c$ over about {f(cw['lc'], 0)}\\,mm of it,
{f(cw['arm'], 2)}\\,mm below the roof: $m$ = {m(cw['m'], 1)}\\,N\\,mm/mm, $\\sigma = 6m/t^2$ = {m(cw['sig'], 1)}\\,MPa with $t$ = {f(cw['t'], 0)}\\,mm (B), a factor of {f(IN['S_petg'] / cw['sig'], 1)}.""")

# ================================================================================================ 8. linear guide
w(r"\section{Linear guide and its screws}\label{sec:guide}")
g = GD["rows"]["B"]; ga = GD["rows"]["A"]
w(f"""The carriage block and the front jaw move as one body on the MGN9H carriage (Fig.~\\ref{{fig:guide}}). Along the rail ($z$) the drive pin pushes them with $F_c$ one way and the card pushes back with $F_c$
the other: a couple, which the carriage must hold as moments. The drive pin also pushes along $x$ with $F_{{slot}}$, onto the rail. With the rail on the tower's face (normal $x$) and the carriage's middle at
$({m(GD['Cc'][0])},\\ {m(GD['Cc'][1])},\\ {m(GD['Cc'][2])})$: pitch about $y$, yaw about $x$, roll about the rail ($z$):
\\begin{{align}} M_P &\\approx F_c\\,(x_J - x_D) = {m(g['Fc'], 1)}\\times{m(g['arm_x'], 0)}:\\quad {m(g['MP'], 2)}\\Nm \\text{{ (exact, with $F_{{slot}}$)}} \\\\
M_Y &= F_c\\,(y_D - y_J) = {m(g['Fc'], 1)}\\times{m(g['arm_y'], 1)} = {m(g['MY'], 2)}\\Nm,\\qquad M_R = {m(g['MR'], 2)}\\Nm \\end{{align}}
The usual combined check against the static ratings:
\\begin{{equation}} \\frac{{M_P}}{{M_{{P0}}}} + \\frac{{M_Y}}{{M_{{Y0}}}} + \\frac{{M_R}}{{M_{{R0}}}} + \\frac{{F_{{slot}}}}{{C_0}} = {m(g['MP'] / IN['MP'], 3)} + {m(g['MY'] / IN['MY'], 3)} + {m(g['MR'] / IN['MR'], 3)} + {m(g['Fx'] / IN['C0'], 3)} = {m(g['use'], 3)} \\end{{equation}}
a static factor of {f(1 / g['use'], 2)} for B ({f(1 / ga['use'], 2)} for A).""")
w(fig("fig_guide.pdf", "The two forces along $z$ on the carriage block and jaw, seen from the component side: their offsets in $x$ and $y$ make the pitch and yaw moments.", "fig:guide", width="0.95\\textwidth"))
w(f"""\\boxnote{{warn}}{{\\textbf{{MGN9H below the 2.2 accepted on 15 December.}} The vertical handles put the drive pin at the slider's level, {f(g['arm_y'], 0)}\\,mm above the card, and {f(g['arm_x'], 0)}\\,mm behind it:
the factor on the catalogue rating is {f(1 / g['use'], 2)} (B, {f(g['Fc'], 0)}\\,N) and {f(1 / ga['use'], 2)} (A, {f(ga['Fc'], 0)}\\,N). The rating is the load that leaves a permanent dent of 0.0001 of a ball's diameter, not a failure;
the maker's guidance for the static factor in normal use is 1 to 3.5. Options: accept it (the tool sees a few hundred strokes in its life); or keep version B's give lower; or a larger carriage, which the space between the post and the slider does not allow.}}""")
w(f"""\\paragraph{{Carriage screws}} Four M3 $\\times$ 18 screws, two rows {m(GD['dz'], 0)}\\,mm apart in $z$ and {m(GD['dy'], 0)}\\,mm apart in $y$. Taking pitch and yaw each as tension in one row (the block's face on the carriage helps,
so this is conservative): $T = M_P/(2\\times{m(GD['dz'], 0)}) + M_Y/(2\\times{m(GD['dy'], 0)})$ = {m(GD['T_car'], 0)}\\,N on the worst screw, against the M3 A2-70 proof load {m(GD['T_car_proof'], 0)}\\,N.
\\paragraph{{Rail screws}} The pitch moment reaches the tower through the rail's two M3 screws in heat-set inserts. The steel rail tips about one end on the tower's face; taking the pivot 3\\,mm in from the end (the PETG under the edge gives a little), the screws are {m(GD['rail_d'][0], 0)} and {m(GD['rail_d'][1], 0)}\\,mm from it and the farther one pulls $T = M_P d/\\sum d^2$ = {m(GD['T_rail'], 0)}\\,N (the method used for the jaw screws below), against about {f(IN['insert_M3'], 0)}\\,N to pull an M3 insert out. With no contact at all, a pure couple across the two screws {m(GD['dzr'], 0)}\\,mm apart, it would be {m(GD['T_rail_couple'], 0)}\\,N, a factor of {f(IN['insert_M3'] / GD['T_rail_couple'], 1)}: the bound. (The drive pin's push along $x$ presses the rail onto the tower and adds nothing to it).""")

# ================================================================================================ 9. jaws
w(r"\section{Jaws and their screws}\label{sec:jaws}")
fp, bp = J["front_push"], J["back_push"]
w(f"""Both jaws are 3/16 $\\times$ 1\\,in ({m(G['bar_t'], 4)} $\\times$ {m(G['bar_w'], 1)}\\,mm) annealed 304 bar, unchanged by the vertical handles. The front jaw is screwed under the carriage block (two M4 $\\times$ 12 into inserts) and is free
from the block's front face ($x$ = {m(G['blk_x1'], 0)}) to the card; the back jaw is clamped under the frame base and free from the base's front edge ($x$ = {m(G['bx'], 1)}) to the anvil (Fig.~\\ref{{fig:jaws}}). Each is a cantilever:
$M(x) = F_c(x_J - x)$, $\\sigma = M/Z(x)$, sag $\\delta = \\int M(x_J - x)/(EI)\\,dx$, with $Z$ and $I$ cut from the parts every 0.5--1\\,mm. The open front jaw clears the next board's assumed {m(G['stub'], 1)}\\,mm solder stubs by {f(J['clear'], 2)}\\,mm.""")
w(fig("fig_jaws.pdf", "The jaws and the bending stress along them.", "fig:jaws"))
w(table(["jaw, load", "worst $x$", "$M$ (N mm)", "$Z$ (mm$^3$)", "$\\sigma$ (MPa)", "factor on 205 MPa", "sag at J (mm)"], [
    [f"front, push {f(IN['F_mate'], 0)} N (A)", f(J['front_push_A']['worst']['x'], 1), f(J['front_push_A']['worst']['M'], 0), f(J['front_push_A']['worst']['Z'], 1), f(J['front_push_A']['worst']['sig'], 0), f(IN['Sy_304'] / J['front_push_A']['worst']['sig'], 2), f(J['front_push_A']['sag'], 2)],
    [f"front, push {f(B1, 1)} N (B)", f(fp['worst']['x'], 1), f(fp['worst']['M'], 0), f(fp['worst']['Z'], 1), f(fp['worst']['sig'], 0), f(IN['Sy_304'] / fp['worst']['sig'], 2), f(fp['sag'], 2)],
    [f"front, pull-off {f(IN['F_pull'], 0)} N", f(J['front_pull']['worst']['x'], 1), f(J['front_pull']['worst']['M'], 0), f(J['front_pull']['worst']['Z'], 1), f(J['front_pull']['worst']['sig'], 0), f(IN['Sy_304'] / J['front_pull']['worst']['sig'], 2), f(J['front_pull']['sag'], 2)],
    [f"back, push {f(IN['F_mate'], 0)} N (A)", f(J['back_push_A']['worst']['x'], 1), f(J['back_push_A']['worst']['M'], 0), f(J['back_push_A']['worst']['Z'], 1), f(J['back_push_A']['worst']['sig'], 0), f(IN['Sy_304'] / J['back_push_A']['worst']['sig'], 2), f(J['back_push_A']['sag'], 2)],
    [f"back, push {f(B1, 1)} N (B)", f(bp['worst']['x'], 1), f(bp['worst']['M'], 0), f(bp['worst']['Z'], 1), f(bp['worst']['sig'], 0), f(IN['Sy_304'] / bp['worst']['sig'], 2), f(bp['sag'], 2)],
], spec="lrrrrrr", size="\\footnotesize", caption="Jaw bars along their length. The sag is taken up by the push pads and does not move the card."))
js = J["jaw_screws"]; cs = J["clamp_screws"]
w(f"""\\paragraph{{Jaw screws}} The front jaw tips about the block's front face; the two M4 screws behind it (at {', '.join(f(x, 1) for x in G['jawx'])}) pull it back in proportion to their distance from the face:
$T_i = M d_i/\\sum d_j^2$, $M = F_c(x_J - x_{{face}})$ = {m(js['M'], 0)}\\,N\\,mm: $T$ = {', '.join(m(t, 0) for t in js['T'])}\\,N against about {f(IN['insert_M4'], 0)}\\,N to pull an M4 insert out (factor {f(IN['insert_M4'] / max(js['T']), 1)}).
\\paragraph{{Back-jaw clamp screws}} The back jaw turns about its rear end ($x_r$ = {m(cs['x_r'], 0)}) bearing on the base: $M$ = {m(cs['M'], 0)}\\,N\\,mm, $T$ = {', '.join(m(t, 0) for t in cs['T'])}\\,N against the M4 A2-70 proof load {f(cs['proof'], 0)}\\,N (factor {f(cs['proof'] / max(cs['T']), 0)}).""")

# ================================================================================================ 10. foot rail
w(r"\section{Foot rail (pulling a card off)}\label{sec:foot}")
ct = FT["fea"]["contact"]; bm = FT["beam"]
w(f"""To pull a card off, the front jaw lifts it and the board must be held down: the foot rail does that (Fig.~\\ref{{fig:foot}}). Since 15 December (evening) its wall and flange stand {f(G['foot_z0'], 1)}\\,mm off the board and an ESD-plastic shoe
({f(G['shoe_t'], 1)}\\,mm, glued under the flange) is the only part of it that can touch the board: no metal on the board. The board pushes up on the shoe over the connector with the whole pull-off force, and the rail carries it
back past the board's edge to its tab, bolted to the back jaw's edge by two M3 screws.
\\paragraph{{Beam check}} At the board's edge the section is the wall alone: $M = F(x_J - x)$ = {m(bm['M'], 0)}\\,N\\,mm, $Z$ = {m(bm['Z'], 1)}\\,mm$^3$, $\\sigma$ = {m(bm['sig'], 1)}\\,MPa nominal.
\\paragraph{{Finite elements}} The rail solid from the model, quadratic tetrahedra (mesh {f(ct['mesh_mm'], 2)}\\,mm, {f(ct['nodes'], 0)} nodes; a 0.6\\,mm mesh no longer fits this workspace's memory, and on 15 December 1.0 and 0.6\\,mm gave the same peaks within 2\\,\\%),
linear elastic, {f(IN['F_pull'], 0)}\\,N on the flange's underside over the connector, the tab held where the washers clamp it and at its holes; stresses read more than 1.2\\,mm away from the held nodes.""")
w(fig("fig_foot.pdf", f"Foot rail in the pull-off: {f(IN['F_pull'], 0)}\\,N over the connector, carried by the wall to the tab, bolted to the back jaw.", "fig:foot"))
w(fig("fig_fea_contact.pdf", "Foot rail, raised 2 mm with its ESD shoe: von Mises stress at the pull-off.", "fig:feac", width="0.92\\textwidth"))
rows = []
for k_, v_ in sorted(FT["regions"].items(), key=lambda kv: -kv[1][0]):
    if k_ == "bridge_tail":
        continue
    rows.append([_RN.get(k_, k_), f"({', '.join(f(c, 1) for c in v_[1])})", f(v_[0], 0), f(IN['Sy_301q'] / v_[0], 2)])
w(table(["region", "at ($x, y, z$)", "$\\sigma_{vM}$ (MPa)", "factor, 4130 normalized"], rows, spec="llrr",
        caption=f"Finite-element peaks at {f(IN['F_pull'], 0)}\\,N. Tip lift {f(ct['tip_lift'], 2)}\\,mm."))

# ================================================================================================ 11. screws, inserts, interference
w(r"\section{Screws and heat-set inserts}\label{sec:screws}")
w("""Every screw's engagement and the plastic around every insert, as the model prints them in its two logs (\\texttt{log.txt} for A, \\texttt{log\\_limiter.txt} for B), against CNC Kitchen's recommended walls.""")
for v in "AB":
    lg = C["logs"][v]
    w(table(["part", "insert", "size", "hole d", "depth", "wall", "minimum"], [[esc(c) for c in r] for r in lg["inserts"]], spec="llrrrrr", size="\\footnotesize", caption=f"Version {v}: heat-set inserts (mm)."))
    w(table(["screw", "type", "clamps (mm)", "thread engagement", "margin"], [[esc(c) for c in r] for r in lg["fast"]], spec="p{2.4cm}p{2.3cm}p{3.6cm}p{3.6cm}p{2.3cm}", size="\\scriptsize", caption=f"Version {v}: screws."))
w(r"\section{Interference checks}")
w("The model checks every pair of parts for overlap in the working position (jaw closed and open), the deep position (latch pulled, card on the board) and, in version B, with the grip fully given; the crate model is checked at all eight board slots (93 to 102) in the same poses, and both 3D pages and the assembly paths are checked the same way. The build this document came from:")
w("\\begin{verbatim}\n" + "\n".join(C["logs"]["A"]["interf"] + C["logs"]["B"]["interf"]) + "\n\\end{verbatim}")
w(r"\input{fa_extra_section}")
w(r"""\section*{References}
\small\raggedright
\begin{enumerate}[label={[\arabic*]}]
\item Polymaker PolyMax PETG-ESD TDS V5.4 (tensile strength $X$--$Y$ 36.1\,MPa, $Z$ 20.7\,MPa).
\item Aircraft Spruce, 4130 steel sheet 6 $\times$ 12 $\times$ 0.063\,in, normalized, part 03-23400; AMS 6345 minimum properties (yield 75\,ksi). \url{https://www.aircraftspruce.com/catalog/pnpages/03-23400.php}
\item 3D People, Threaded Inserts White Paper V1 (average pull strength over PA12, Onyx, PLA, PETG).
\item MGN9H static ratings: LILY datasheet ($M_R$ 17.91, $M_P = M_Y$ 21.47\,N\,m, $C_0$ 3.93\,kN) and a second listing ($M_R$ 19.6, $M_P = M_Y$ 18.62\,N\,m, $C_0$ 4.02\,kN); the lower value of each is used.
\item Acxess Spring catalogue pages: return spring PC030-375-8500-SST-1440, \url{https://www.acxesspring.com/pc030-375-8500-sst-1440-c-n-in.html};
latch spring PC015-125-18000-MW-1000, \url{https://www.acxesspring.com/pc015-125-18000-mw-1000-c-n-in.html};
limiter spring PC038-375-12800-MW-1560, \url{https://www.compressionspring.com/pc038-375-12800-mw-1560-c-n-in.html}.
\end{enumerate}
\end{document}""")
TEX = os.path.join(HERE, "force_analysis.tex")
open(TEX, "w").write("\n\n".join(doc))
for _ in range(2):
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "force_analysis.tex"], cwd=HERE, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-3000:]); sys.exit(1)
print(os.path.join(HERE, "force_analysis.pdf"))
