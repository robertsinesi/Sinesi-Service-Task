"""Write and compile the force analysis (LaTeX) from fa_calc.py and the figures of fa_figs.py.
python3 docs/fa_tex.py   -> docs/force_analysis.pdf   (run fa_numbers.py for A and B and fa_figs.py first)"""
import os, sys, subprocess, datetime, math, re
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from fa_calc import calc

C = calc(); IN = C["IN"]; G = C["geo"]


def f(x, d=1):
    """number for the text: d decimals, thin space for thousands"""
    s = f"{x:,.{d}f}".replace(",", "{\\,}")
    return s.replace("-", "$-$") if x < 0 else s


def m(x, d=1):
    """number inside math"""
    s = f"{x:,.{d}f}".replace(",", "\\,")
    return s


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


def sf(val, allow):
    return allow / val if val else float("inf")


P, L = G["P"], G["L"]
aH = G["aH"]; lk = C["link"]; A0 = C["A"]["seated"]; A1 = C["A"]["open"]; Af = C["A"]["seated_fric"]
B = C["B"]; hands = B["hands"]; pins = C["pins"]; bend = C["bend"]; gd = C["guide"]; J = C["jaws"]; FT = C["foot"]
allow_petg = IN["S_petg"] / IN["SF"]
SFR = IN["SF"]
from fa_extra import calc_extra
XR = calc_extra()                                            # the checks of the section "Other parts and joints" (fa_extra.py)
SS = C["ss"]; SN = G["spring_names"]
mu0, mu1 = IN["mu"]

doc = []
w = doc.append

# ================================================================================================ preamble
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
\vspace{2pt}{\sffamily\small Belle II KLM SRAM-card service task. Versions A (hard stop) and B (force limiter).\quad """ + today + r"""}\par
\vspace{2pt}{\sffamily\footnotesize\color{dim}Every number below is computed from the 3D model (\texttt{sram\_tool.py}): its constants, the geometry of its parts and sections sliced from its solids. The scripts \texttt{docs/fa\_numbers.py}, \texttt{fa\_calc.py}, \texttt{fa\_figs.py} and \texttt{fa\_tex.py} rebuild this document.}\par\medskip
""")

# ================================================================================================ summary
B1 = B["Fc1"]
rows_sum = []
low = []                                                     # everything below the factor of 3, for the findings
def srow(what, load, val, strength, unit="MPa", d=1, ref=""):
    ratio = strength / val if val else float("inf")
    col = "" if ratio >= SFR else ("\\color{warn}" if ratio >= 1 else "\\color{red}")
    rows_sum.append([what, load, f"{f(val, d)} {unit}", f"{f(strength, 0)} {unit}", f"{col}{f(ratio, 2) if ratio < 100 else '$>$100'}"])
    if ratio < SFR:
        low.append((what, ratio, ref))
    return ratio
lev_A = max(bend["lev_A"], key=lambda r: r["sig"]); lev_B = max(bend["lev_B"], key=lambda r: r["sig"])
fjw, bjw = J["front_push"]["worst"], J["back_push"]["worst"]
cB, cA = J["crit_B"], J["crit_A"]
hinge_w = max(bend["hinge"], key=lambda r: r["sig"])
grip_w = max((r for g in bend["grip_B"] for r in g["rows"] if r["x"] < -100), key=lambda r: r["sig"])
fixed_w = max((r for v in "AB" for c in bend["fixed"][v] for r in c["rows"]), key=lambda r: r["sig"])
tower_w = max((t for v in "AB" for t in bend["tower"][v]), key=lambda t: t["sig"])
def group(t):
    rows_sum.append([f"\\multicolumn{{5}}{{l}}{{\\textit{{{t}}}}}", None, None, None, None])
group("Steel bar: 304 annealed, minimum yield 205 MPa")
srow(f"Front jaw at the end of the carriage block, $x$ = {f(cB['block']['x'], 1)}, {f(cB['block']['t'], 2)} mm (sec. \\ref{{sec:jaws}})", f"B, {f(B1)} N", cB["block"]["sig"], IN["Sy_304"], ref="front jaw")
MILLED = G['fj_gap_t'] < G['bar_t'] - 1e-6
if MILLED:
    srow(f"Front jaw at the milled step, $x$ = {f(cB['step']['x'], 1)}, {f(cB['step']['t'], 2)} mm, nominal", f"B, {f(B1)} N", cB["step"]["sig_nom"], IN["Sy_304"], ref="front jaw")
    srow(f"Front jaw at the milled step, with $K_t$ = {f(cB['step']['Kt'], 2)}", f"B, {f(B1)} N", cB["step"]["sig"], IN["Sy_304"], ref="front jaw")
    srow("Front jaw at the milled step, with $K_t$", f"A, {f(IN['F_mate'], 0)} N", cA["step"]["sig"], IN["Sy_304"], ref="front jaw")
srow(f"Front jaw at the end of the carriage block", f"A, {f(IN['F_mate'], 0)} N", cA["block"]["sig"], IN["Sy_304"], ref="front jaw")
srow(f"Back jaw, worst section ($x$ = {f(bjw['x'], 1)}), {f(G['bar_t'], 2)} mm", f"B, {f(B1)} N", bjw["sig"], IN["Sy_304"], ref="back jaw")
group(f"Steel sheet: 4130, normalized (AMS 6345), minimum yield {f(IN['Sy_301q'], 0)} MPa: foot rail")
_RN = dict(tab="tab, front corner (R4.5)", root_wall="wall's rear corner over the tab (R2)", bend_start="wall at the board edge", wall_on_board="flange: bend relief and bend", bridge_tail="tab")
for k_, v_ in sorted(FT["regions"].items(), key=lambda kv: -kv[1][0]):
    if k_ == "bridge_tail":
        continue
    srow(f"Foot rail, {_RN.get(k_, k_)} (FE, sec. \\ref{{sec:foot}})", f"pull-off {f(IN['F_pull'], 0)} N", v_[0], IN["Sy_301q"], d=0, ref="foot rail")
group(f"Printed PETG: {f(IN['S_petg'], 0)} MPa in the layers, {f(IN['S_petg_z'], 0)} MPa across them")
srow("Lever, thinnest section $x=-70$ (sec. \\ref{sec:petg})", f"A, {f(IN['F_mate'], 0)} N", lev_A["sig"], IN["S_petg"], ref="lever")
srow("Lever, thinnest section $x=-70$", f"B, {f(B1)} N", lev_B["sig"], IN["S_petg"], ref="lever")
srow("Hinge plates (B)", f"{f(IN['F_sq'], 0)} N squeeze", hinge_w["sig"], IN["S_petg"], ref="hinge plates")
srow("Moving grip (B), loop", f"{f(IN['F_sq'], 0)} N squeeze", grip_w["sig"], IN["S_petg"])
srow("Fixed grip", "worst case", fixed_w["sig"], IN["S_petg"])
srow("Tower of the frame", "worst case", tower_w["sig"], IN["S_petg"], d=2)
xlow = sorted([r for r in XR["rows"] if not r.get("local") and "PETG" in r["mat"]], key=lambda r: r["fos"])
for r in [q for q in xlow if q["fos"] < SFR] or xlow[:1]:
    srow(esc(r["part"]) + " (sec. \\ref{sec:extra})", esc(r["case"]), r["sig"], r["S"], d=2, ref="other parts")
group("Bought parts, screws, inserts")
srow("Linear guide MGN9H, use of its static rating (sec. \\ref{sec:guide}); accepted, see sec. \\ref{sec:guide}", f"B, {f(B1)} N", gd["rows"]["B"]["use"] * 100, 100, unit="\\%", d=0, ref="guide")
low[:] = [q for q in low if q[2] != "guide"]                  # 15 Dec (Robbie): the MGN9H's 2.2 on its catalogue rating is accepted (sec. guide)
srow("Carriage screws M3, tension", f"B, {f(B1)} N", gd["T_car"], gd["T_car_proof"], unit="N", d=0)
srow("Jaw screws M4 into inserts, tension", f"B, {f(B1)} N", max(J["jaw_screws"]["T"]), IN["insert_M4"], unit="N", d=0)
srow("Clamp screws M4 (back jaw), tension", f"B, {f(B1)} N", max(J["clamp_screws"]["T"]), J["clamp_screws"]["proof"], unit="N", d=0)
srow("Rail screws M3 into inserts, tension", f"B, {f(B1)} N", gd["T_rail"], IN["insert_M3"], unit="N", d=0)
srow("Limiter set-screw insert M3, pushed out (sec. \\ref{sec:preload})", "highest setting, full give", SS["Smax"], IN["insert_M3"], unit="N", d=1)
q_ = C["springs"]["gl"]
rows_sum.append(["Limiter spring, share of the maker's maximum load (not a factor of safety; sec. \\ref{sec:springs})", "nominal setting, full give",
                 f"{f(q_['F1'], 2)} N", f"{f(q_['fmax'], 1)} N", f"{f(q_['F1'] / q_['fmax'] * 100, 0)} \\%"])
w(r"\section*{Summary}")
w(f"""The tool pushes an SRAM card onto its 80-pin connector with a lever: the hand force is multiplied by {f(C['ratio']['seated'], 2)} at the end of the stroke.
Version~A has a hard stop that limits travel, not force. In version~B the moving grip drives the lever only through a spring, so the card gets
{f(B['Fc0'])}\\,N when the grip starts to give and at most {f(B1)}\\,N when it lands on the fixed grip {f(B['travel'], 1)}\\,mm later, wherever the hand squeezes
(the lever's own pivot and link-pin friction lower both by up to {f((1 - B['Fc1_mu'] / B1) * 100, 0)}\\,\\%); the spring's preload is set on the bench with a set screw.
\\textbf{{Design rule:}} a factor of safety of at least {f(SFR, 0)} on the strength of ordinary materials (annealed 304 stainless, printed PETG).
Table~\\ref{{tab:summary}} lists every check; the factor is the strength divided by the computed value.""")
T_ = table(["Part, check", "load case", "computed", "strength", "factor"], [r for r in rows_sum], spec="p{6.3cm}p{2.5cm}rrr",
           caption=f"All checks (the other parts of sec.~\\ref{{sec:extra}}: the lowest only). Factors below {f(SFR, 0)} are marked.", label="tab:summary", size="\\footnotesize")
T_ = re.sub(r"(\\multicolumn\{5\}\{l\}\{\\textit\{[^}]*\}\}) & None & None & None & None", r"\1", T_)
w(T_)
fpk = FT["F_local_304"]; fgn = FT["F_general_304"]
lowlist = "; ".join(sorted(set(r for _, _, r in low if r)))
_lowtxt = ("Below a factor of " + f(SFR, 0) + ": " + "; ".join(sorted(set(r for _, _, r in low if r))) + ".") if low else ("Every check meets the factor of " + f(SFR, 0) + " except the MGN9H's catalogue rating, accepted (sec.~\\ref{sec:guide}).")
w(f"""\\boxnote{{{'warn' if low else 'brand'}}}{{\\textbf{{Findings (model of 15 December).}} {_lowtxt}
\\begin{{itemize}}
\\item \\textbf{{Front jaw}}: plain 3/16\\,in bar, nothing milled (solder stubs on the next board taken as at most 1\\,mm): factor {f(IN['Sy_304'] / cB['block']['sig'], 2)} at the end of the carriage block (B, {f(B1)}\\,N); the open jaw clears the stubs by {f(J['clear'], 2)}\\,mm.
The back jaw: {f(IN['Sy_304'] / bjw['sig'], 2)}.
\\item \\textbf{{Foot rail}} (redesigned 15 December, sec.~\\ref{{sec:foot}}): a {f(G['wall_top'] - 0.3, 1)}\\,mm wall in the free strip beside the jaws, bolted to the back jaw's edge in front of the board, with a short flange bent off it beside the connector.
Highest stress {f(FT['peak'], 0)}\\,MPa at {f(IN['F_pull'], 0)}\\,N (was 555): factor {f(IN['Sy_301q'] / FT['peak'], 2)} in 4130 sheet, normalized ({f(IN['Sy_4130a'] / FT['peak'], 2)} even if annealed sheet were supplied); annealed 304 sheet would give only {f(IN['Sy_304'] / FT['peak'], 2)}.
\\item \\textbf{{Lever neck}} ($x=-70$, top raised to {f(G['lev_top'], 0)}): {f(IN['S_petg'] / lev_A['sig'], 2)} (A) and {f(IN['S_petg'] / lev_B['sig'], 2)} (B); \\textbf{{hinge plates}} (B, top raised to {f(G['hinge_ztop'], 1)}, {f(IN['F_sq'], 0)}\\,N squeeze): {f(IN['S_petg'] / hinge_w['sig'], 2)}.
\\item \\textbf{{MGN9H}}: static factor {f(1 / gd['rows']['B']['use'], 2)} on the catalogue ratings, accepted: that rating is the load leaving dents of 0.0001 of a ball's diameter, not a failure load, and the maker's own guidance for normal loading is a factor of 1 to 3.5.
\\item \\textbf{{To measure before use:}} the force to seat a card (72\\,N assumed) and to pull it off ({f(IN['F_pull'], 0)}\\,N assumed), on a spare board, with a force gauge on the finger loop (card force = hand force $\\times$ {f(C['ratio']['seated'], 2)}).
\\end{{itemize}}}}""")
w(r"{\small\setlength{\parskip}{0pt}\tableofcontents}")

# ================================================================================================ 1. tool and loads
w(r"\section{The tool, its coordinates and the loads}")
w(f"""Figure~\\ref{{fig:overview}} shows the tool from the side, in the working position with a card seated. The coordinates are those of the model:
$x$ is the depth from the motherboard's front edge, $z$ points out of the board's component side (the direction the card moves to go on), and $y$ is
across the tool (up in the crate: the RHIC modules are below, at $y<-8.9$). The points used throughout:
\\begin{{itemize}}
\\item $P = ({m(P[0])},\\ {m(P[1])})$: the lever's pivot pin (5\\,mm) in the frame.
\\item $L = ({m(L[0])},\\ {m(L[1])})$: the link pin (4\\,mm) in the carriage block; the lever's hole is a slot along the lever.
\\item $H$: the hand on the moving grip, taken at $x_H = {m(G['xH'], 0)}$ (the middle of the grip), so $a_H = {m(aH, 0)}\\mm$ from the pivot.
\\item $J$: the card force, the middle of the connector J1 ($x$ {m(G['j1'][0])} to {m(G['j1'][1])}): $x_J = {m(G['x_card'])}$.
\\item $K$: the anvil under the board ($x$ {m(G['anvil'][0])} to {m(G['anvil'][1])}): $x_K = {m(G['x_anvil'], 2)}$.
\\end{{itemize}}
The handles, lever and link pin sit {m(G['h_shift'], 0)}\\,mm above the rail's centre line in $y$ ($y_H = {m(G['yh'])}$, rail $y = {m(G['yc'])}$): moved up on 13 December to clear the RHIC modules.
The forces in the side view are all along $z$ except where stated, so the moments are about $y$.""")
w(fig("fig_overview.pdf", "The tool (version A) seen from the RHIC side, card seated. Lever bold; grey: frame, rail, back jaw; brown: board and card. Dimensions in mm.", "fig:overview"))
w(r"\subsection{Inputs and assumptions}")
w(table(["Input", "value", "where from"], [
    ["Force to seat a card (largest)", f"{f(IN['F_mate'], 0)} N", "assumed; to be measured"],
    ["Force to pull a card off", f"{f(IN['F_pull'], 0)} N", "assumed; to be measured"],
    ["Hard squeeze of the grips (over-squeeze case)", f"{f(IN['F_sq'], 0)} N", "assumed: a firm two-finger squeeze"],
    ["Friction, steel pin in a printed hole (dry)", f"{mu0:g} to {mu1:g}", "assumed range; used as bounds"],
    ["Hand position on the grip", f"$x$ = {f(G['xH'], 0)}; also $-121$ to $-171$", "middle of the grip; the finger-loop opening"],
], spec="p{5.6cm}lp{5.0cm}", caption="Loads and assumptions. The two connector forces are the inputs that matter most; they scale every stress in proportion."))
w(table(["Material", "property", "value", "source"], [
    ["PETG, printed (frame, lever, grips, block)", "strength in the plane of the layers", f"{f(IN['S_petg'], 0)} MPa", "PolyMax PETG-ESD data sheet [1]"],
    ["", "across the layers", f"{f(IN['S_petg_z'], 0)} MPa", "same [1]"],
    ["", "allowable (factor 3)", f"{f(IN['S_petg'] / SFR, 0)} / {f(IN['S_petg_z'] / SFR, 1)} MPa", "design rule"],
    ["304 stainless, annealed (jaws, hook, rod)", "minimum yield; allowable", f"{f(IN['Sy_304'], 0)}; {f(IN['Sy_304'] / SFR, 0)} MPa", "ASTM A276"],
    ["4130 steel sheet, normalized (foot rail)", "minimum yield; annealed, typical", f"{f(IN['Sy_301q'], 0)}; {f(IN['Sy_4130a'], 0)} MPa", "AMS 6345 [2]"],
    ["Stainless steel", "Young's modulus", f"{f(IN['E_st'] / 1000, 0)} GPa", ""],
    ["A2-70 screws", "proof stress", f"{f(IN['A2_70_proof'], 0)} MPa", "ISO 3506-1"],
    ["Heat-set inserts in PETG", "pull-out, M3 / M4 (average)", f"{f(IN['insert_M3'], 0)} / {f(IN['insert_M4'], 0)} N", "3D People white paper [3]"],
    ["MGN9H carriage", "$C_0$; $M_R$, $M_P$, $M_Y$", f"{f(IN['C0'] / 1000, 2)} kN; {f(IN['MR'], 2)}, {f(IN['MP'], 2)}, {f(IN['MY'], 2)} N\\,m", "lower of two data sheets [4]"],
], spec="p{4.3cm}p{3.4cm}lp{3.2cm}", caption="Materials and parts. The design rule is a factor of 3 on these strengths. The frame, lever and grips are printed lying on their side, so their bending in the $x$--$z$ plane runs along the layers.", size="\\footnotesize"))

# ================================================================================================ 2. lever A
w(r"\section{The lever and the card force (version A)}\label{sec:lever}")
w(f"""The lever (Fig.~\\ref{{fig:fbdA}}) turns about $P$. The hand pushes the moving grip up at $H$; the lever pushes the link pin, and with it the carriage block and the front jaw, down the rail onto the card.
The card pushes back, so the link pin pushes the lever up. The pin can only push across the slot (no friction), so its force $F_n$ is normal to the slot, at the angle $\\theta$ the slot makes with $x$.
The card force $F_c$ is its $z$ component, because the rail takes everything across $z$.""")
w(fig("fig_fbd_A.pdf", f"Free body of the version-A lever (with its moving grip), card seated, {f(IN['F_mate'], 0)}\\,N on the card. Arrows to scale. Red: applied; blue: reactions.", "fig:fbdA"))
w(f"""\\paragraph{{Slot geometry}} The pin moves straight along $z$ with the carriage, so its distance $r$ from $P$ and the slot's angle change over the stroke ($s=0$ seated, $s=1$ open, {m(G['stroke'], 0)}\\,mm higher):
\\begin{{equation}} r(s) = \\sqrt{{(x_L-x_P)^2 + (z_L + s\\,\\Delta - z_P)^2}},\\qquad \\theta(s) = \\arctan\\frac{{z_L + s\\,\\Delta - z_P}}{{x_L - x_P}} \\end{{equation}}
Seated: $r = \\sqrt{{{m(L[0]-P[0])}^2 + {m(L[1]-P[1])}^2}} = {m(lk[0]['r'], 2)}\\mm$, $\\theta = {m(lk[0]['th'], 2)}^\\circ$. Open: $r = {m(lk[2]['r'], 2)}\\mm$, $\\theta = {m(lk[2]['th'], 2)}^\\circ$.
The slot in the lever is long enough for $r$ from the stroke's $-20\\,\\%$ to $130\\,\\%$ (the model checks the pin's clearance, 0.15--0.20\\,mm, at five points).
\\paragraph{{Moments about $P$}} $F_n$ is perpendicular to the slot, so its arm about $P$ is $r$; the hand's force is vertical, so its arm is $a_H$:
\\begin{{equation}} F_H\\,a_H = F_n\\,r,\\qquad F_n = \\frac{{F_c}}{{\\cos\\theta}}\\quad\\Rightarrow\\quad \\frac{{F_c}}{{F_H}} = \\frac{{a_H\\cos\\theta}}{{r}} \\end{{equation}}
Seated: $F_c/F_H = {m(aH, 0)}\\times\\cos {m(lk[0]['th'], 2)}^\\circ / {m(lk[0]['r'], 2)} = {m(C['ratio']['seated'], 3)}$. For $F_c = {m(IN['F_mate'], 0)}\\N$:
$F_n = {m(IN['F_mate'], 0)}/\\cos{m(lk[0]['th'], 2)}^\\circ = {m(A0['Fn'], 2)}\\N$ and $F_H = {m(A0['Fn'], 2)}\\times{m(lk[0]['r'], 2)}/{m(aH, 0)} = {m(A0['Fh'], 2)}\\N$.
\\paragraph{{Forces on the pivot}} The slot force has an $x$ part $F_x = F_c\\tan\\theta = {m(A0['Fx'], 2)}\\N$ (it pushes the carriage sideways, into the rail). Force balance gives the pivot reaction:
\\begin{{equation}} R = \\sqrt{{F_x^2 + (F_c + F_H)^2}} = \\sqrt{{{m(A0['Fx'], 2)}^2 + ({m(IN['F_mate'], 0)} + {m(A0['Fh'], 2)})^2}} = {m(A0['R'], 1)}\\N \\end{{equation}}
\\paragraph{{Friction}} The pivot (radius 2.5\\,mm) and the link pin (2.0\\,mm) turn in printed holes. With $\\mu$ up to {mu1:g} their friction moments, $\\mu R\\times2.5$ and $\\mu F_n\\times2.0$, add to what the hand must give:
$F_H = (F_n r + \\mu R\\,2.5 + \\mu F_n\\,2.0)/a_H = {m(Af['Fh'], 1)}\\N$ (iterated, since $R$ depends on $F_H$).""")
w(table(["", "seated ($s=0$)", "open ($s=1$)"], [
    ["$r$ (mm), $\\theta$", f"{f(lk[0]['r'], 2)}, {f(lk[0]['th'], 1)}°", f"{f(lk[2]['r'], 2)}, {f(lk[2]['th'], 1)}°"],
    ["ratio $F_c/F_H$", f(C['ratio']['seated'], 3), f(C['ratio']['open'], 3)],
    [f"hand force for {f(IN['F_mate'], 0)} N on the card", f"{f(A0['Fh'], 1)} N (with friction {f(Af['Fh'], 1)} N)", f"{f(A1['Fh'], 1)} N"],
    ["sideways force on the carriage $F_x$", f"{f(A0['Fx'], 1)} N", f"{f(A1['Fx'], 1)} N"],
    ["pivot load $R$", f"{f(A0['R'], 1)} N", f"{f(A1['R'], 1)} N"],
], spec="lrr", caption=f"Version A at {f(IN['F_mate'], 0)}\\,N on the card. At the open end the ratio includes the lever's turn (the hand's arm shortens by $\\cos\\Delta\\theta$)."))
w(f"""\\boxnote{{warn}}{{\\textbf{{Version A does not limit the force.}} Its stop screw ends the stroke where a card is seated; if a card jams before that, the card gets whatever the hand gives times {f(C['ratio']['seated'], 2)}:
a {f(IN['F_sq'], 0)}\\,N squeeze puts {f(C['A']['blocked'], 0)}\\,N on the card. With the grip on the stop screw ($x = {m(C['A']['stop']['x'], 0)}$, ${m(C['A']['stop']['a'], 0)}\\mm$ from $P$) and a card seated at {f(IN['F_mate'], 0)}\\,N,
a {f(IN['F_sq'], 0)}\\,N squeeze puts $C = ({m(IN['F_sq'], 0)}\\times{m(aH, 0)} - {m(A0['Fn'], 1)}\\times{m(lk[0]['r'], 2)})/{m(C['A']['stop']['a'], 0)} = {m(C['A']['stop']['C'], 1)}\\N$ on the screw.}}""")

# ================================================================================================ 3. version B
w(r"\section{The force limiter (version B)}\label{sec:limiter}")
gl = C["springs"]["gl"]
w(f"""In version B the moving grip is a part of its own. It hangs on the lever's pivot pin through two hinge plates outside the frame ears, and it drives the lever only through the limiter spring
(""" + esc(SN['gl']) + f""") in the back wall of its finger loop, at $x = {m(-180.5)}$, $a_S = {m(B['aS'], 1)}\\mm$ from $P$ (Fig.~\\ref{{fig:fbdB}}). One 4\\,mm guide pin in the lever bar runs in a slot in the grip:
it only stops the grip at rest (so a card can be pulled off) and just past the full give.""")
w(fig("fig_fbd_B.pdf", f"Version B at the full give, hand at the grip centre. (a) The moving grip: hand, spring, hinge on the pivot pin; $C$ appears only once the grip lands on the fixed grip. (b) The lever: spring, link pin, pivot. Arrows to scale except $R_G$ (2.5$\\times$).", "fig:fbdB"))
w(f"""\\paragraph{{Spring}} Rate $k = {m(gl['k'], 3)}$\\,N/mm, free length $L_f = {m(gl['free'], 2)}\\mm$ (maker's catalogue [5]). Its lower end sits on a washer on a set screw, which sets the preload
(sec.~\\ref{{sec:preload}}); at the nominal setting it is installed at $L_0 = {m(gl['L0'], 2)}\\mm$; when the grip has given {m(B['travel'], 1)}\\,mm at the spring, $L_1 = {m(gl['L1'], 2)}\\mm$:
\\begin{{equation}} S_0 = k(L_f - L_0) = {m(gl['k'], 3)}\\times({m(gl['free'], 2)} - {m(gl['L0'], 2)}) = {m(B['S0'], 2)}\\N,\\qquad S_1 = k(L_f - L_1) = {m(B['S1'], 2)}\\N \\end{{equation}}
\\paragraph{{The lever}} The only forces on the lever are the spring, the link pin and the pivot. Moments about $P$:
\\begin{{equation}} S\\,a_S = F_n\\,r\\quad\\Rightarrow\\quad F_c = \\frac{{S\\,a_S\\cos\\theta}}{{r}}:\\qquad F_{{c0}} = \\frac{{{m(B['S0'], 2)}\\times{m(B['aS'], 1)}\\times\\cos{m(lk[0]['th'], 2)}^\\circ}}{{{m(lk[0]['r'], 2)}}} = {m(B['Fc0'], 2)}\\N,\\quad F_{{c1}} = {m(B['Fc1'], 2)}\\N \\end{{equation}}
The hand does not appear: the card force is set by the spring alone, so it is the same wherever the hand squeezes and however hard. (The model's printed values, {f(B['Fc0_model'], 1)} and {f(B['Fc1_model'], 1)}\\,N, use $r = 34$ and $\\theta = 0$.)
\\paragraph{{Friction}} The lever's own pivot and link pin resist its turn, so they \\emph{{lower}} the card force: $F_n = (S a_S - \\mu R\\,2.5)/(r + \\mu\\,2.0)$, which with $\\mu = {mu1:g}$ gives
{f(B['Fc0_mu'], 1)}\\,N at the give and {f(B['Fc1_mu'], 1)}\\,N at the full give. The grip's hinge turns on the same pin but touches the lever only through the spring, so its friction adds to the hand's effort and does not reach the card.
\\paragraph{{The grip}} Moments about $P$ on the grip (no load on the guide pin during the give): $F_H a_H = S\\,a_S$; the hinge carries the rest, $R_G = F_H - S$:""")
w(table(["hand at $x$", "$a_H$ (mm)", "$F_H$ at the give (N)", "$F_H$ full give (N)", "$R_G$ full give (N)", "hinge friction on the hand (N)"],
        [[f(r["xh"], 0), f(r["ah"], 0), f(r["Fh0"], 1), f(r["Fh1"], 1), f(r["RG1"], 1), f"{f(r['hinge_fric'][0], 2)}--{f(r['hinge_fric'][1], 2)}"] for r in hands],
        spec="rrrrrr", caption=f"Hand forces for the give ({f(B['Fc0'], 1)}\\,N on the card) and the full give ({f(B1, 1)}\\,N), along the finger loop. Hinge friction: $\\mu R_G\\times2.5/a_H$, $\\mu$ = {mu0:g}--{mu1:g}."))
w(f"""\\paragraph{{Over-squeeze}} After the full give the back corner of the grip's walls lands on the fixed grip at $x_C = {m(B['xC'], 1)}$ ($a_C = {m(B['aC'], 1)}\\mm$; the model's gap there is {f(B['landing_gap'], 3)}\\,mm with the grip turned {f(B['psi_deg'], 2)}°).
Any further squeeze goes into the fixed grip: the spring stays at $S_1$, so the card stays at $F_{{c1}}$. Moments and forces on the grip:
\\begin{{equation}} C = \\frac{{F\\,a_H - S_1 a_S}}{{a_C}},\\qquad R_G = F - S_1 - C \\end{{equation}}""")
w(table(["hand at $x$", f"$C$, {f(100, 0)} N (N)", f"$R_G$, {f(100, 0)} N (N)", f"$C$, {f(IN['F_sq'], 0)} N (N)", f"$R_G$, {f(IN['F_sq'], 0)} N (N)"],
        [[f(r["xh"], 0), f(r["sq"][100.0]["C"], 1), f(r["sq"][100.0]["RG"], 1), f(r["sq"][IN["F_sq"]]["C"], 1), f(r["sq"][IN["F_sq"]]["RG"], 1)] for r in hands],
        spec="rrrrr", caption="Grip landed: force on the fixed grip $C$ and on the hinge $R_G$ for a 100 and a 150\\,N squeeze. The hinge is loaded most when the hand is nearest the pivot."))
# ---------------------------------------------------------------- preload set screw
rg = SS["rng"]
w(r"\subsection{Setting the preload: the set screw under the spring}\label{sec:preload}")
w(f"""The spring's lower end sits on a printed solid PETG disc, no hole ({f(SS['wash_t'], 1)}\\,mm thick, {f(SS['wash_od'], 1)}\\,mm outside) carried by an M3 $\\times$ {SS['len']} ISO 4026 set screw in an M3 $\\times$ {f(SS['ins_l'], 1)} heat-set insert,
which sits {f(SS['rec'], 0)}\\,mm up a {f(SS['access_d'], 1)}\\,mm access hole in the underside of the finger loop's back wall; the hex key reaches the screw from below. The screw's tip at height $z_s$ sets the spring's length
$L = z_{{top}} - z_s - t_w$ ($z_{{top}}$ = {m(SS['gs_ztop'], 1)}, the pocket roof in the lever bar; $t_w$ the seat disc), and the card force follows from sec.~\\ref{{sec:limiter}}:
\\begin{{equation}} S = k\\,(L_f - L),\\qquad F_c = \\frac{{S\\,a_S\\cos\\theta}}{{r}} \\end{{equation}}""")
w(table(["setting", "tip $z_s$", "$L$ (mm)", "$S$ (N)", "card, give (N)", "card, full give (N)"], [
    [name, f(rg[k]['tip'], 2), f(rg[k]['L'], 2), f(rg[k]['S'], 2), f(rg[k]['Fc'], 1), f(rg[k]['Fc1'], 1)]
    for k, name in (("min", "lowest: screw end flush with the grip's underside"), ("nom", "nominal: gives at 72 N"), ("max", "highest: 3 mm (6 threads) left in the insert"))],
    spec="p{4.6cm}rrrrr", size="\\footnotesize", caption=f"Range of the set screw with the reference spring ({esc(SN['gl'])}). The full give adds {f(B['travel'], 1)}\\,mm of compression."))
w(f"""\\paragraph{{Sensitivity}} One turn of the M3 $\\times$ 0.5 screw moves the seat {f(SS['pitch'], 1)}\\,mm: {f(SS['per_turn_S'], 2)}\\,N of spring force, {f(SS['per_turn_F'], 1)}\\,N on the card
({f(SS['per_turn_F'] / 9.81 * 1000, 0)}\\,g on a kitchen scale). A quarter turn is about {f(SS['per_turn_F'] / 4, 1)}\\,N, finer than the spread of the connector's own force, so the setting is easy to make.
Any other spring of about this size works if the range still reaches {f(B['S0'], 1)}\\,N of preload.
\\paragraph{{Calibration on the bench}} (1) Fix the tool by its frame (for example the back jaw in a vise) with the front jaw over a kitchen scale and a small block on the pan under the jaw, where the card would be; tare.
(2) Squeeze the grips slowly until the moving grip starts to turn on the lever (the gap at the landing starts to close); read the scale. (3) Turn the screw up (in) to raise the force, down to lower it, about
{f(SS['per_turn_F'] / 9.81 * 1000, 0)}\\,g per turn, until the grip gives at {f(IN['F_mate'] / 9.81, 1)}\\,kg ({f(IN['F_mate'], 0)}\\,N). (4) Repeat three times; friction in the pivot and link pin makes the reading
up to {f((1 - B['Fc0_mu'] / B['Fc0']) * 100, 0)}\\,\\% lower than the spring alone would give, which this calibration includes. (5) A drop of removable thread locker holds the setting.
\\paragraph{{Screw, insert and seat}} The largest spring force the screw can ever see is the highest setting at the full give, {f(SS['Smax'], 1)}\\,N. Against it: the insert's push-out (about {f(SS['insert'], 0)}\\,N, factor {f(SS['insert'] / SS['Smax'], 0)});
thread shear in the insert with at least 3\\,mm engaged, $\\tau \\approx S/(0.5\\,\\pi d L_e)$ = {f(SS['tau_thr'], 1)}\\,MPa; the screw as a strut, {f(SS['L_free'], 1)}\\,mm free above the insert, buckles at
$\\pi^2 E I/(4L^2)$ = {f(SS['Pcr'], 0)}\\,N. All are small. The seat is the weak point, and not by strength:
The seat is a printed PETG disc without a hole (a washer's hole would let the screw through, and the seat would drop to the floor of the bore with no preload: this is why it is solid).
The {f(SS['screw_dp'], 0)}\\,mm flat point presses on it with $S/(\\pi r_0^2)$ = {f(SS['sig_point'], 1)}\\,MPa in compression (factor {f(IN['S_petg'] / SS['sig_point'], 1)} on {f(IN['S_petg'], 0)}\\,MPa;
PETG is stronger in compression than this tensile value, so the factor is a floor). As a plate on the point, loaded by the spring's end ring (radius {f(SS['b_ring'], 2)}\\,mm):
$\\sigma = \\frac{{3S}}{{2\\pi t^2}}\\big[(1+\\nu)\\ln\\frac{{b}}{{r_0}} + 1 - \\frac{{(1-\\nu) r_0^2}}{{4b^2}}\\big]$ = {f(SS['sig_disc'], 1)}\\,MPa, in the layers (the disc prints flat): factor {f(IN['S_petg'] / SS['sig_disc'], 1)}.""")
w(r"\subsection{Why the grip hangs on the pivot pin}")
od = C["old"]
oldrows = []
for r in od["rows"]:
    if r["lock"]:
        oldrows.append([f(r["xh"], 0), f"{r['mu']:g}", "--", "--", "jams (no solution)"])
    else:
        jam = r["Fh"] > IN["F_sq"]
        oldrows.append([f(r["xh"], 0), f"{r['mu']:g}", f"{f(abs(r['N'][0]), 0)}, {f(abs(r['N'][1]), 0)}", f(r["Fh"], 1), ("jams: needs " + f(r["Fh"], 0) + " N at the hand") if jam else f(r["Fc"], 1)])
w(f"""In the design of 12 December the grip had no hinge: it hung on two guide pins at $x = {m(od['pins'][0][0], 0)}$ and ${m(od['pins'][1][0], 0)}$ ($z = {m(od['pins'][0][1], 1)}$), in arcs about $P$ (Fig.~\\ref{{fig:old}}).
An arc can only push along its radius, and the two radii are {f(od['ang'][0], 1)}° and {f(od['ang'][1], 1)}° from horizontal. To carry the grip's vertical load $F_H - S$ the pins therefore needed large,
opposite radial forces $N_1, N_2$. Their friction, $\\mu|N_i|$ along the arcs, passes into the lever with moment $\\mu\\sum|N_i|\\rho_i$ and adds to the spring's:
\\begin{{equation}} F_c = \\frac{{\\cos\\theta}}{{r}}\\Big(S\\,a_S + \\mu\\sum_i |N_i|\\,\\rho_i\\Big) \\end{{equation}}
with $N_i$, $F_H$ from the grip's three equilibrium equations (friction included). At the full give:""")
w(fig("fig_old.pdf", "The 12 December design: two guide pins in arcs about $P$. Their radial lines are almost horizontal, so they carried large opposite forces.", "fig:old"))
w(table(["hand at $x$", "$\\mu$", "$|N_1|$, $|N_2|$ (N)", "$F_H$ (N)", "card force (N)"], oldrows, spec="rrrrl",
        caption=f"The old design at the full give (spring at $S_1$). Without friction the limit held ({f(B1, 1)}\\,N); with any friction it did not, and near the pivot the grip jammed. With the hinge the grip's load goes into the pin and none of it reaches the lever."))

# ================================================================================================ 4. springs
w(r"\section{Springs}\label{sec:springs}")
sp = C["springs"]
rows = []
for k, name, job in (("rs_A", "return spring, A: " + esc(SN["rs"]), "opens the grips"), ("rs_B", "return spring, B: " + esc(SN["rs"]), "opens the grips"),
                     ("ls", "latch spring: " + esc(SN["ls"]), "holds the latch on the board edge"), ("gl", "limiter spring, B: " + esc(SN["gl"]) + " (nominal setting)", "sets the card force")):
    q = sp[k]
    if k.startswith("rs"):
        L1_, L2_, F1_, F2_ = q["L_seat"], q["L_open"], q["F_seat"], q["F_open"]; lab = "seated / open"
    elif k == "ls":
        L1_, L2_, F1_, F2_ = q["L_closed"], q["L_pulled"], q["F_closed"], q["F_pulled"]; lab = "closed / pulled"
    else:
        L1_, L2_, F1_, F2_ = q["L0"], q["L1"], q["F0"], q["F1"]; lab = "installed / full give"
    rows.append([name, f"{f(q['k'], 3)}", f"{f(q['free'], 2)}", lab, f"{f(L1_, 2)} / {f(L2_, 2)}", f"{f(F1_, 2)} / {f(F2_, 2)}", f"{f(q['fmax'], 2)}", f"{f(q['pct'], 0)} %"])
w(f"""All are cheap stock compression springs from Acxess Spring (return spring 302 stainless, latch and limiter springs music wire). Each force is $F = k(L_f - L)$ with the length $L$ the model gives in that position; the last column is the largest force
as a share of the maker's suggested maximum (for the latch spring, which has none on its page, 80\\,\\% of the travel to solid). The largest is {f(max(q['pct'] for q in sp.values()), 0)}\\,\\%, so none should take a set;
the limiter spring at the highest setting of its screw, full give, reaches {f(SS['Smax'] / sp['gl']['fmax'] * 100, 0)}\\,\\%.""")
w(table(["spring", "$k$ (N/mm)", "$L_f$ (mm)", "positions", "$L$ (mm)", "$F$ (N)", "$F_{max}$ (N)", "use"], rows, spec="p{3.3cm}rrlrrrr", size="\\footnotesize",
        caption="Springs: lengths from the model, forces from the rates. Rates, free lengths and maximum loads from the maker's catalogue pages [5]."))
rA, rB = sp["rs_A"], sp["rs_B"]
w(f"""The return spring sits {f(rA['arm'], 0)}\\,mm (A) and {f(rB['arm'], 0)}\\,mm (B) from the pivot, so at the hand it gives $F\\,a/a_H$: {f(rA['hand_open'], 2)}--{f(rA['hand_seat'], 2)}\\,N (A) and {f(rB['hand_open'], 2)}--{f(rB['hand_seat'], 2)}\\,N (B),
enough to open the grips and small against the 22--41\\,N the hand gives. Its lower end rides on the lever and its upper end on the fixed cap, so it leans by up to {f(rA['tilt'], 1)}° (A) / {f(rB['tilt'], 1)}° (B) as the lever turns;
the cap's {f(G['rs_guide_d'], 1)}\\,mm guide pin has {f((G['rs_id'] - G['rs_guide_d']) / 2, 2)}\\,mm of radial room in the spring's {f(G['rs_id'], 2)}\\,mm bore.""")

# ================================================================================================ 5. pins
w(r"\section{Pins and bearings}\label{sec:pins}")
pA, pB = pins["A"], pins["B"]
w(f"""The pins are hardened steel dowels (ISO 8734, HRC 52--62); the holes are printed PETG. For each pin: double shear $\\tau = F/(2\\pi d^2/4)$, bearing in each printed part $\\sigma_b = F/(d\\,t)$ with $t$ its width,
and for the pivot pin bending as a beam between the frame ears' mid-planes (span $\\ell = {m(pins['w_lev'], 1)} + 0.6 + {m(pins['t_ear'], 1)} = {m(pA['piv_span'], 1)}\\mm$, load in the middle, $M = R\\ell/4$, $\\sigma = 32M/\\pi d^3$).
Lever width {f(pins['w_lev'], 1)}\\,mm; frame ears 2 $\\times$ {f(pins['t_ear'], 1)}\\,mm; carriage-block ears 2 $\\times$ {f(pins['cb_t'], 1)}\\,mm.""")
w(table(["", "A (72 N)", f"B ({f(B1, 1)} N)"], [
    ["pivot pin load $R$ (N)", f(pA["R"], 1), f(pB["R"], 1)],
    ["pivot pin shear (MPa)", f(pA["piv_tau"], 2), f(pB["piv_tau"], 2)],
    ["pivot pin bending (MPa)", f(pA["piv_sig"], 1), f(pB["piv_sig"], 1)],
    ["bearing, lever on the pivot pin (MPa)", f(pA["piv_bear_lev"], 2), f(pB["piv_bear_lev"], 2)],
    ["bearing, frame ears (MPa)", f(pA["piv_bear_ear"], 2), f(pB["piv_bear_ear"], 2)],
    ["link pin load $F_n$ (N)", f(pA["Fn"], 1), f(pB["Fn"], 1)],
    ["link pin shear (MPa)", f(pA["link_tau"], 2), f(pB["link_tau"], 2)],
    ["bearing, lever slot on the link pin (MPa)", f(pA["link_bear_lev"], 2), f(pB["link_bear_lev"], 2)],
    ["bearing, carriage-block ears (MPa)", f(pA["link_bear_cb"], 2), f(pB["link_bear_cb"], 2)],
], spec="lrr", caption="Pivot and link pins at the largest card force. The pins are at a few percent of their strength; the printed holes see a few MPa."))
hp = pins["hinge"]; gp = pins["guide"]
w(f"""\\paragraph{{Hinge plates on the pivot pin (B)}} At the worst over-squeeze ({f(IN['F_sq'], 0)}\\,N, hand nearest the pivot) $R_G = {m(hp['RG'], 1)}\\N$, {m(hp['per_plate'], 1)}\\,N per plate:
bearing ${m(hp['per_plate'], 1)}/(5\\times{m(C['bend']['hinge_sec']['t'], 1)}) = {m(hp['bear'], 2)}\\MPa$. Each plate sits {m(hp['arm'], 2)}\\,mm (0.3 gap + half its thickness) outside the ear that holds the pin:
$M = {m(hp['per_plate'], 1)}\\times{m(hp['arm'], 2)} = {m(hp['M'], 0)}\\Nmm$, $\\sigma = {m(hp['sig'], 1)}\\MPa$ in the pin.
\\paragraph{{Guide pin (B)}} It carries load only when a card is pulled off: the grip turns the lever through it, at $\\rho = {m(gp['rho'], 1)}\\mm$ from $P$:
$G = F_{{pull}}\\,r/\\rho = {m(IN['F_pull'], 0)}\\times{m(lk[0]['r'], 2)}/{m(gp['rho'], 1)} = {m(gp['G'], 1)}\\N$; shear {f(gp['tau'], 2)}\\,MPa, bearing {f(gp['bear'], 2)}\\,MPa.
\\paragraph{{Return-spring cross pin}} The seated spring force, {f(pins['cross']['F'], 2)}\\,N, in double shear: {f(pins['cross']['tau'], 2)}\\,MPa.""")

# ================================================================================================ 6. printed parts
w(r"\section{Printed parts in bending}\label{sec:petg}")
w(f"""Each printed part is checked at sections cut from the model's solid (holes, pockets and steps included): area $A$, second moment $I$ about the section's own centroid, and the section modulus
$Z = I/c_{{max}}$ with $c_{{max}}$ the farther fibre. The bending moment at a section $x$ is the sum of the moments of the forces on one side, $M(x) = \\sum_i F_i\\,(x - x_i)$, and the stress is $\\sigma = |M|/Z$.
The allowable is {f(allow_petg, 0)}\\,MPa ({f(IN['S_petg'], 0)}\\,MPa in the plane of the layers, factor {f(SFR, 0)}). Before 14 December this section used 47\\,MPa and a factor of 2 (23.5\\,MPa).""")
w(r"\subsection{Levers}")
def lev_rows(key):
    return [[f(r["x"], 0), f(r["A"], 1), f(r["I"], 0), f(r["Z"], 1), f(r["M"], 0), f(r["sig"], 1)] for r in bend[key]]
w(f"""Version A: the hand, $F_H = {m(A0['Fh'], 2)}\\N$ at $x_H$, bends the lever between the hand and the pivot: $M(x) = F_H(x - x_H)$.
Version B: the lever bar runs inside the grip to the spring, so $M(x) = S_1(x - x_S)$ with $S_1 = {m(B['S1'], 2)}\\N$ at $x_S = -180.5$. The thinnest section is the neck behind the pivot boss ($x = -70$),
deepened on 13 December from $Z = 51.7$ to {f(bend['lev_A'][[r['x'] for r in bend['lev_A']].index(-70.0)]['Z'], 1)}\\,mm$^3$.""")
w(fig("fig_lever_bending.pdf", "Bending stress along the levers at the sections cut from the model.", "fig:levbend"))
w(table(["$x$", "$A$ (mm$^2$)", "$I$ (mm$^4$)", "$Z$ (mm$^3$)", "$M$ (N mm)", "$\\sigma$ (MPa)"], lev_rows("lev_A"), spec="rrrrrr", size="\\footnotesize",
        caption=f"Lever A, {f(IN['F_mate'], 0)}\\,N on the card."))
w(table(["$x$", "$A$ (mm$^2$)", "$I$ (mm$^4$)", "$Z$ (mm$^3$)", "$M$ (N mm)", "$\\sigma$ (MPa)"], lev_rows("lev_B"), spec="rrrrrr", size="\\footnotesize",
        caption=f"Lever B at the full give ({f(B1, 1)}\\,N on the card). An over-squeeze does not add to it: the extra goes from the grip into the fixed grip."))
st = C["A"]["stop"]
mx = max(bend["lev_A_stop"], key=lambda r: r["sig"])
w(f"""Version A with the grip on its stop screw and a {f(IN['F_sq'], 0)}\\,N squeeze: the stop's push $C = {m(st['C'], 1)}\\N$ at $x = {m(st['x'], 0)}$ takes most of the hand's moment, so the largest stress
stays at the neck, {f(mx['sig'], 1)}\\,MPa (lower than in normal use).""")
w(r"\subsection{Moving grip and hinge plates (B)}")
hs = bend["hinge_sec"]
w(f"""The grip carries the hand $F$, the spring $S_1$, the landing $C$ and the hinge $R_G$ (Fig.~\\ref{{fig:hinge}}). The hinge plates are cantilevers from the grip's side walls ($x = -96$) to the pin:
$M = R_G\\,(x_P - (-96)) = 35\\,R_G$. Both plates are in the cut: $A = {m(hs['A'], 1)}\\,$mm$^2$, $I = 2\\times{m(hs['t'], 1)}\\times{m(hs['h'], 0)}^3/12 = {m(hs['I'], 0)}\\,$mm$^4$, $Z = {m(hs['Z'], 1)}\\,$mm$^3$.
At the full give in normal use (hand nearest the pivot) $R_G = {m(bend['hinge_normal']['RG'], 1)}\\N$: $\\sigma = {m(bend['hinge_normal']['sig'], 1)}\\MPa$. The plates were made 14\\,mm tall (from 8) for the over-squeeze:""")
w(fig("fig_hinge.pdf", f"Moving grip (B) landed on the fixed grip, {f(IN['F_sq'], 0)}\\,N squeeze with the hand nearest the pivot: the worst case for the hinge plates (dashed).", "fig:hinge", width="0.82\\textwidth"))
w(table(["hand at $x$", "$R_G$ (N)", "$M$ at $x=-96$ (N mm)", "$\\sigma$ (MPa)", "grip loop, worst (MPa)"],
        [[f(r["xh"], 0), f(r["RG"], 1), f(r["M"], 0), f(r["sig"], 1), f(max(q["sig"] for q in g["rows"] if q["x"] < -100), 1)] for r, g in zip(bend["hinge"], bend["grip_B"])],
        spec="rrrrr", caption=f"Hinge plates and the grip's loop, {f(IN['F_sq'], 0)}\\,N squeeze."))
w(r"\subsection{Fixed grip and tower}")
w(f"""The thumb pushes the fixed grip down, opposite the fingers (taken at the same $x$); the moving grip's landing (B) or the stop screw (A) pushes it up. The fixed grip is a cantilever from the tower:""")
frows = []
for v in "AB":
    for c in bend["fixed"][v]:
        wv = max(c["rows"], key=lambda r: r["sig"])
        frows.append([v, c["case"], f(wv["x"], 0), f(wv["M"], 0), f(wv["Z"], 1), f(wv["sig"], 1)])
w(table(["", "case", "worst $x$", "$M$ (N mm)", "$Z$ (mm$^3$)", "$\\sigma$ (MPa)"], frows, spec="llrrrr", size="\\footnotesize",
        caption="Fixed grip, worst section in each case. The thin sections are where the return-spring hole and the grip-stop insert cut it."))
tw = bend["tower"]
w(f"""\\paragraph{{Tower}} The tower (the frame's column, $x$ $-70$ to $-52$) carries everything above it to the base. Above a cut at height $z$: the pivot pin pushes up with the lever's and the grip's loads,
the thumb pushes down, and (B, landed) the grip pushes the fixed grip up. Summing them about the cut's centroid $x_g$, the squeeze terms cancel (the hand's squeeze closes on itself through the grips):
\\begin{{equation}} \\sum F_z = F_c,\\qquad M = F_c\\,(x_P - x_g) + F_n\\,r \\end{{equation}}
so $\\sigma = F_c/A + |M|/Z$: worst at $z = {m(tw['A'][0]['z'], 0)}$ (a nut pocket): A {f(tw['A'][0]['sig'], 2)}\\,MPa ($M = {m(tw['A'][0]['M'], 0)}\\Nmm$), B {f(tw['B'][0]['sig'], 2)}\\,MPa ($M = {m(tw['B'][0]['M'], 0)}\\Nmm$), in every squeeze case.""")

# ================================================================================================ 7. linear guide
w(r"\section{Linear guide and its screws}\label{sec:guide}")
g = gd["rows"]["B"]; ga = gd["rows"]["A"]
w(f"""The carriage block and front jaw move as one body on the MGN9H carriage (Fig.~\\ref{{fig:guide}}). Along the rail ($z$) the link pin pushes down with $F_c$ and the card pushes up with $F_c$: a couple, which the carriage
must hold as moments. The rail is screwed to the tower's face (normal $x$), so moments about $y$ are pitch ($M_P$), about $x$ yaw ($M_Y$), about the rail's axis $z$ roll ($M_R$).
\\begin{{align}} M_P &= F_c\\,(x_J - x_L) = {m(g['Fc'], 1)}\\times{m(g['arm'], 0)} = {m(g['MP'] * 1000, 0)}\\Nmm = {m(g['MP'], 2)}\\Nm \\\\
M_Y &= F_c\\,(y_H - y_J) = {m(g['Fc'], 1)}\\times{m(G['yh'], 1)} = {m(g['MY'], 3)}\\Nm\\quad(\\text{{before the handles moved up: }}{m(g['MY_old'], 3)}\\Nm) \\\\
M_R &= F_x\\,(y_H - y_{{rail}}) = {m(g['Fx1'], 1)}\\times{m(G['yh'] - G['yc'], 1)} = {m(g['MR'], 3)}\\Nm \\end{{align}}
with $F_x = F_c\\tan\\theta$ the slot's sideways push, largest at the open end ({f(g['Fx1'], 1)}\\,N). The usual combined check against the static ratings:
\\begin{{equation}} \\frac{{M_P}}{{M_{{P0}}}} + \\frac{{M_Y}}{{M_{{Y0}}}} + \\frac{{M_R}}{{M_{{R0}}}} + \\frac{{F_x}}{{C_0}} = {m(g['MP'] / IN['MP'], 3)} + {m(g['MY'] / IN['MY'], 3)} + {m(g['MR'] / IN['MR'], 4)} + {m(g['Fx1'] / IN['C0'], 4)} = {m(g['use'], 3)} \\end{{equation}}
a static factor of {f(1 / g['use'], 1)} for B ({f(1 / ga['use'], 1)} for A). The 6\\,mm move of the handles added {f((g['MY'] - g['MY_old']) / IN['MY'] * 100, 1)}\\,\\% of the yaw rating.""")
w(fig("fig_guide.pdf", "Loads on the carriage block and jaw. Side view: the card and the link pin, 91\\,mm apart, make the pitch moment. End view: the link pin is 7.6\\,mm above the card in $y$, the yaw arm.", "fig:guide", width="0.95\\textwidth"))
w(f"""\\paragraph{{Carriage screws}} The block is held to the carriage by four M3 $\\times$ 30 screws in two rows {m(gd['dz'], 0)}\\,mm apart in $z$. Taking the pitch moment as tension in one row only (the block's
contact on the carriage helps, so this is conservative): $T = M_P/(2\\times{m(gd['dz'], 0)}) = {m(gd['T_car'], 0)}\\N$ per screw, against the M3 A2-70 proof load ${m(IN['As_M3'], 2)}\\times{m(IN['A2_70_proof'], 0)} = {m(gd['T_car_proof'], 0)}\\N$.
\\paragraph{{Rail screws}} The same moment reaches the frame through the rail's two M3 screws, {m(gd['dzr'], 0)}\\,mm apart, in heat-set inserts: $T = M_P/{m(gd['dzr'], 0)} = {m(gd['T_rail'], 0)}\\N$, against about {f(IN['insert_M3'], 0)}\\,N to pull an M3 insert out.""")

# ================================================================================================ 8. jaws
w(r"\section{Jaws and their screws}\label{sec:jaws}")
fp, bp = J["front_push"], J["back_push"]
w(f"""Both jaws are 3/16 $\\times$ 1\\,in ({m(G['bar_t'], 4)} $\\times$ {m(G['bar_w'], 1)}\\,mm) annealed 304 bar: with the {m(G['gap'], 1)}\\,mm board gap measured on 14 December
(less {m(G['stub'], 1)}\\,mm for the neighbour's solder stubs) the thicker bar fits. The front jaw is screwed under the carriage block (three M4 $\\times$ 12 into inserts) and is free from the block's end ($x = {m(G['blk_x1'], 0)}$) to the card;
""" + (f"""from $x = {m(G['fj_step_x'], 1)}$ to its tip, the part that goes between the boards, it is milled to {m(G['fj_gap_t'], 2)}\\,mm with an R0.5 inside corner.""" if MILLED else f"""nothing is milled: the full {m(G['bar_t'], 2)}\\,mm bar goes between the boards (the open jaw clears the next board's assumed {m(G['stub'], 1)}\\,mm solder stubs).""") + f"""
The back jaw is full thickness, clamped under the frame base, and free from the base's front edge ($x = {m(G['bx'], 1)}$) to the anvil (Fig.~\\ref{{fig:jaws}}). Each is a cantilever with the card force at the connector's middle:
\\begin{{equation}} M(x) = F_c\\,(x_J - x),\\qquad \\sigma(x) = \\frac{{M(x)}}{{Z(x)}},\\qquad \\delta_J = \\int \\frac{{M(x)\\,(x_J - x)}}{{E\\,I(x)}}\\,dx \\end{{equation}}
with $Z(x)$, $I(x)$ cut from the parts every 0.5--1\\,mm (the full bar has $Z = {m(J['bar_Z'], 1)}\\,$mm$^3$, $I = {m(J['bar_I'], 1)}\\,$mm$^4$""" + (f"""; the milled part $Z = {m(J['gap_Z'], 1)}\\,$mm$^3$""" if MILLED else "") + ").")
w(fig("fig_jaws.pdf", "The jaws and the bending stress along them. Top: the front jaw (under the carriage block) and the back jaw (under the board). Bottom: stress from the sections cut from the parts" + ("; the square marks the milled step with its stress concentration." if MILLED else "."), "fig:jaws"))
cpl = J["crit_pull"]
wm = w if MILLED else (lambda *a, **k: None)
if not MILLED:
    w(r"\paragraph{The front jaw's critical section} The front jaw is a plain bar, full thickness to its tip: the section is the same everywhere, so the largest stress is where the moment is largest, at the block's end. "
      r"There is no step and no stress concentration ($K_t = 1$):")
wm(r"\paragraph{The front jaw's two critical sections} The moment is largest at the block's end, where the bar is full; the section is smallest from the milled step on, where the moment is a little lower and the step's inside corner adds a stress concentration $K_t$. "
  + f"""For this shallow one-sided step (depth {m(G['bar_t'] - G['fj_gap_t'], 2)}\\,mm, $r/d$ = {m(0.5 / G['fj_gap_t'], 2)}) $K_t \\approx {m(IN['Kt_step'], 2)}$ is taken (an estimate; a ductile bar under a static load
can yield locally at the corner without harm, so the nominal value is the one that matters for the bar as a whole, and both are given):""")
crow = lambda name, c, F: [name, f(F, 1), f(c['x'], 1), f(c['t'], 2), f(c['M'], 0), f(c['Z'], 1), f(c.get('sig_nom', c['sig']), 1), f(c['sig'], 1), f(IN['Sy_304'] / c['sig'], 2)]
w(table(["section", "$F_c$ (N)", "$x$", "$t$ (mm)", "$M$ (N mm)", "$Z$ (mm$^3$)", "$\\sigma_{nom}$ (MPa)", "$\\sigma$ (MPa)", "factor"], [
    crow("block end, B", cB["block"], B1)] + ([crow("milled step, B", cB["step"], B1)] if MILLED else []) + [
    crow("block end, A", cA["block"], IN["F_mate"])] + ([crow("milled step, A", cA["step"], IN["F_mate"]),
    crow("milled step, pull-off", cpl["step"], IN["F_pull"])] if MILLED else [crow("block end, pull-off", cpl["block"], IN["F_pull"])]),
spec="lrrrrrrrr", size="\\footnotesize", caption=f"Front jaw, critical sections." + (" $\\sigma = K_t\\,\\sigma_{{nom}}$ at the step." if MILLED else "") + f" Factor on the 205\\,MPa minimum yield of annealed 304; the rule asks for {f(SFR, 0)}."))
w(table(["jaw, load", "worst $x$", "$M$ (N mm)", "$Z$ (mm$^3$)", "$\\sigma$ (MPa)", "factor on 205 MPa", "sag at J (mm)"], [
    [f"front, push {f(IN['F_mate'], 0)} N (A)", f(J['front_push_A']['worst']['x'], 1), f(J['front_push_A']['worst']['M'], 0), f(J['front_push_A']['worst']['Z'], 1), f(J['front_push_A']['worst']['sig'], 0), f(IN['Sy_304'] / J['front_push_A']['worst']['sig'], 2), f(J['front_push_A']['sag'], 2)],
    [f"front, push {f(B1, 1)} N (B)", f(fp['worst']['x'], 1), f(fp['worst']['M'], 0), f(fp['worst']['Z'], 1), f(fp['worst']['sig'], 0), f(IN['Sy_304'] / fp['worst']['sig'], 2), f(fp['sag'], 2)],
    [f"front, pull-off {f(IN['F_pull'], 0)} N", f(J['front_pull']['worst']['x'], 1), f(J['front_pull']['worst']['M'], 0), f(J['front_pull']['worst']['Z'], 1), f(J['front_pull']['worst']['sig'], 0), f(IN['Sy_304'] / J['front_pull']['worst']['sig'], 2), f(J['front_pull']['sag'], 2)],
    [f"back, push {f(IN['F_mate'], 0)} N (A)", f(J['back_push_A']['worst']['x'], 1), f(J['back_push_A']['worst']['M'], 0), f(J['back_push_A']['worst']['Z'], 1), f(J['back_push_A']['worst']['sig'], 0), f(IN['Sy_304'] / J['back_push_A']['worst']['sig'], 2), f(J['back_push_A']['sag'], 2)],
    [f"back, push {f(B1, 1)} N (B)", f(bp['worst']['x'], 1), f(bp['worst']['M'], 0), f(bp['worst']['Z'], 1), f(bp['worst']['sig'], 0), f(IN['Sy_304'] / bp['worst']['sig'], 2), f(bp['sag'], 2)],
], spec="lrrrrrr", size="\\footnotesize", caption="Jaw bars along their length, nominal stresses (no $K_t$). The sag is taken up by the push pads and does not move the card: the back jaw and the hook bear on it directly."))
wm(f"""\\boxnote{{warn}}{{\\textbf{{Front jaw: below the rule at the milled step.}} At the largest force of version~B the step has a factor of {f(IN['Sy_304'] / cB['step']['sig_nom'], 2)} on the nominal stress and {f(IN['Sy_304'] / cB['step']['sig'], 2)} with $K_t$
({f(IN['Sy_304'] / cA['step']['sig_nom'], 2)} and {f(IN['Sy_304'] / cA['step']['sig'], 2)} for version~A at 72\\,N; nothing limits version~A's force if a card jams: {f(C['A']['blocked'], 0)}\\,N for a {f(IN['F_sq'], 0)}\\,N squeeze).
The block's end ({f(IN['Sy_304'] / cB['block']['sig'], 2)}) and the back jaw ({f(IN['Sy_304'] / bp['worst']['sig'], 2)}) meet it. A factor of 3 at the step needs a milled thickness of {f(J['need_t_nom'], 2)}\\,mm on the nominal stress
({f(J['need_t_kt'], 2)}\\,mm with $K_t$, i.e.\\ no milling); the open jaw clears the limit by {f(J['clear'], 2)}\\,mm at {f(G['fj_gap_t'], 2)}\\,mm, so {f(J['need_t_nom'], 2)}\\,mm would leave {f(J['clear'] - (J['need_t_nom'] - G['fj_gap_t']), 2)}\\,mm.
Other ways: move the step towards the tip, or a stronger bar (e.g.\\ 304 cold-finished, whose yield is not guaranteed by the standard). Real annealed 304 bar usually yields at 240--290\\,MPa, but the rule does not rely on that.}}""")
js = J["jaw_screws"]; cs = J["clamp_screws"]
w(f"""\\paragraph{{Jaw screws}} The front jaw tips about the block's front face; the three M4 screws behind it (at {', '.join(f(x, 1) for x in G['jawx'])}) pull it back, in proportion to their distance $d_i$ from the face:
\\begin{{equation}} T_i = \\frac{{M\\,d_i}}{{\\sum d_j^2}},\\quad M = F_c\\,(x_J - x_{{face}}) = {m(B1, 1)}\\times{m(G['x_card'] - js['edge'], 0)} = {m(js['M'], 0)}\\Nmm,\\quad d = {', '.join(m(q, 1) for q in js['d'])}\\mm \\end{{equation}}
$T = {', '.join(m(t, 0) for t in js['T'])}\\N$, against about {f(IN['insert_M4'], 0)}\\,N to pull an M4 insert out of PETG (factor {f(IN['insert_M4'] / max(js['T']), 1)}).
\\paragraph{{Back-jaw clamp screws}} The back jaw is under the frame base, which can only push it down; the board pushes it down at $K$. It is held by the three M4 clamp screws pulling it up, and turns about its rear end
($x_r = {m(cs['x_r'], 0)}$) bearing on the base: $M = F_c(x_K - x_r) = {m(cs['M'], 0)}\\Nmm$, $d = {', '.join(m(q, 1) for q in cs['d'])}\\mm$, so $T = {', '.join(m(t, 0) for t in cs['T'])}\\N$ in the M4 $\\times$ 30 (rear) and M4 $\\times$ 18 (front two) screws. M4 A2-70 proof load: {f(cs['proof'], 0)}\\,N (factor {f(cs['proof'] / max(cs['T']), 0)}).""")

# ================================================================================================ 9. foot rail
w(r"\section{Foot rail (pulling a card off)}\label{sec:foot}")
fe = FT["fea"]; bm = FT["beam"]; ct = fe["contact"]
w(f"""To pull a card off, the front jaw lifts it and the board must be held down. The foot rail does that (Fig.~\\ref{{fig:foot}}): the board pushes up on its flange, which lies on the board beside the connector,
with the whole pull-off force, and the rail carries it back past the board's edge to the tool. That is a cantilever about {m(G['x_card'] - bm['x'], 0)}\\,mm long, and between the boards there is little room for its depth:
the front jaw passes 1\\,mm above the old rail's leg (factor 0.37 at the pull-off, 13 December design).
\\paragraph{{The 15 December design}} The model has a strip with nothing in it on the SCROD side of the jaws, from the jaws' edge ($y$ = {m(G['wall_y'][0] - 0.5, 1)}) to the SCROD board ({m(17.1, 1)}), all the way up to the next board;
the motherboard is bare there (checked on the crate). The rail's wall now stands in that strip, {m(G['wall_y'][0], 1)} to {m(G['wall_y'][1], 2)}, from the board up to $z$ = {m(G['wall_top'], 1)} (0.9\\,mm under the next board's stubs):
{m(G['wall_top'] - 0.3, 1)}\\,mm deep instead of 7.2. In front of the board's edge, where there is no board yet, the wall reaches down past the board plane as a tab ($x$ {m(G['tab_x'][0], 1)} to {m(G['tab_x'][1], 1)}),
bolted to the SCROD-side edge of the steel back jaw by two M3 button-head screws (an M3 washer fills the 0.5\\,mm between them). So the wall carries the moment into the back jaw itself,
which is clamped to the frame by the three M4 screws; nothing has to cross flat sheet sideways (the first try, with the wall held only through the old flat tail, had 490\\,MPa there).
The flange is bent off the wall only beside the connector ($x \\ge$ {m(G['flange_x0'], 1)}): its bend relief then sits where the moment is small. Still one 90\\textdegree{{}} bend in 1/16\\,in sheet.""")
w(fig("fig_foot.pdf", f"Foot rail in the pull-off: {f(IN['F_pull'], 0)}\\,N spread over the connector, carried by the wall to the tab, bolted to the back jaw.", "fig:foot"))
w(f"""\\paragraph{{Beam check}} At the board's edge the section is the wall alone: $M = F_{{pull}}(x_J - x) = {m(IN['F_pull'], 0)}\\times{m(G['x_card'] - bm['x'], 1)} = {m(bm['M'], 0)}\\Nmm$, $I = {m(bm['I'], 0)}\\,$mm$^4$, $Z = {m(bm['Z'], 1)}\\,$mm$^3$, $\\sigma = {m(bm['sig'], 1)}\\MPa$ nominal.
\\paragraph{{Finite elements}} The rail solid from the model, quadratic tetrahedra (mesh {f(ct['mesh_mm'], 2)}\\,mm, {f(ct['nodes'], 0)} nodes), linear elastic, {f(IN['F_pull'], 0)}\\,N on the flange's underside over the connector.
The tab is held where the washers clamp it (all three directions) and at the walls of its two holes ($x$, $z$). Stresses are read more than 1.2\\,mm away from these held nodes
(a clamp edge is a singularity in a linear model). A mesh of 1.0\\,mm gave the same peaks within 2\\,\\%.""")
w(fig("fig_fea_contact.pdf", "Foot rail, 15 December design: von Mises stress at the pull-off.", "fig:feac", width="0.92\\textwidth"))
if "dec13_contact" in fe:
    w(fig("fig_fea_compare.pdf", "The 13 December rail (left, held in the frame's slot) and the 15 December rail (right, bolted to the back jaw), same load and colour scale.", "fig:feacomp", width="0.92\\textwidth"))
rows = []
_RN = dict(tab="tab, front corner (R4.5)", root_wall="wall's rear corner over the tab (R2)", bend_start="wall at the board's edge", wall_on_board="flange: bend relief and bend")
for k_, v_ in sorted(FT["regions"].items(), key=lambda kv: -kv[1][0]):
    if k_ == "bridge_tail":
        continue
    rows.append([_RN.get(k_, k_), f"({', '.join(f(c, 1) for c in v_[1])})", f(v_[0], 0), f(IN['Sy_301q'] / v_[0], 2), f(IN['Sy_304'] / v_[0], 2)])
w(table(["region", "at ($x, y, z$)", "$\\sigma_{vM}$ (MPa)", "4130 normalized", "304 annealed"], rows, spec="llrrr",
        caption=f"Finite-element peaks at {f(IN['F_pull'], 0)}\\,N and the factors on the minimum yield ({f(IN['Sy_301q'], 0)} and {f(IN['Sy_304'], 0)}\\,MPa). Tip lift {f(ct['tip_lift'], 2)}\\,mm."))
w(f"""\\paragraph{{Material}} The peaks sit at the corners the shape needs: the tab's front edge slopes down from 2\\,mm in front of the board's edge (in the deep position), and the wall's rear edge meets the tab with an R3 round 2\\,mm under the latch slide's ear.
The wall cannot be thicker than about 2\\,mm (the SCROD board beside it), so the stress cannot come down much further by geometry. In 4130 steel sheet, normalized (AMS 6345, minimum yield {f(IN['Sy_301q'], 0)}\\,MPa;
Aircraft Spruce sells 6 $\\times$ 12\\,in pieces, enough for four rails) the factor is {f(IN['Sy_301q'] / FT['peak'], 2)}; a supplier may substitute annealed 4130 (about {f(IN['Sy_4130a'], 0)}\\,MPa), which still gives {f(IN['Sy_4130a'] / FT['peak'], 2)}.
In annealed 304 sheet it would be {f(IN['Sy_304'] / FT['peak'], 2)}. Yield in normalized 4130 would start at a pull-off of {f(FT['F_local_yield'], 0)}\\,N. 4130 rusts: the rail is cold-blued or oiled (no paint on the flange's underside, which lies on the board).""")

# ================================================================================================ 10. screws and inserts tables
w(r"\section{Screws and heat-set inserts}\label{sec:screws}")
w("""Every screw's engagement and the plastic around every insert, as the model prints them in its two logs (\\texttt{log.txt} for A, \\texttt{log\\_limiter.txt} for B). The insert walls are checked against CNC Kitchen's recommended minimums for heat-set inserts in printed parts.""")
for v in "AB":
    lg = C["logs"][v]
    w(table(["part", "insert", "size", "hole d", "depth", "wall", "minimum"], [[esc(c) for c in r] for r in lg["inserts"]], spec="llrrrrr", size="\\footnotesize", caption=f"Version {v}: heat-set inserts (mm)."))
    w(table(["screw", "type", "clamps (mm)", "thread engagement", "margin"], [[esc(c) for c in r] for r in lg["fast"]], spec="p{2.4cm}p{2.3cm}p{3.6cm}p{3.6cm}p{2.3cm}", size="\\scriptsize", caption=f"Version {v}: screws."))

# ================================================================================================ 11. interference
w(r"\section{Interference checks}")
w("The model checks every pair of parts for overlap in the working position, the deep position (latch pulled, card on the board) and, in version B, with the grip fully given; both 3D pages and the assembly paths are checked the same way. The build this document came from:")
w("\\begin{verbatim}\n" + "\n".join(C["logs"]["A"]["interf"] + C["logs"]["B"]["interf"]) + "\n\\end{verbatim}")

# ================================================================================================ references
w(r"\input{fa_extra_section}")
w(r"""\section*{References}
\small\raggedright
\begin{enumerate}[label={[\arabic*]}]
\item Polymaker PolyMax PETG-ESD TDS V5.4 (tensile strength $X$--$Y$ 36.1\,MPa, $Z$ 20.7\,MPa): the values used. For comparison: 3DXTech 3DXSTAT ESD-PETG TDS rev 2.1 (46\,MPa); Prusament PETG (47\,MPa horizontal), used before 14 December.
\item Aircraft Spruce, 4130 steel sheet 6 $\times$ 12 $\times$ 0.063\,in, normalized, part 03-23400; AMS 6345 minimum properties (normalized, 0.062--0.125\,in: yield 75\,ksi) as listed by Aircraft Materials. \url{https://www.aircraftspruce.com/catalog/pnpages/03-23400.php}, \url{https://aircraftmaterials.com/data/alstst/4130.html}
\item 3D People, Threaded Inserts White Paper V1 (average pull strength over PA12, Onyx, PLA, PETG).
\item MGN9H static ratings: LILY datasheet ($M_R$ 17.91, $M_P = M_Y$ 21.47\,N\,m, $C_0$ 3.93\,kN) and a second listing ($M_R$ 19.6, $M_P = M_Y$ 18.62\,N\,m, $C_0$ 4.02\,kN); the lower value of each is used.
\item Acxess Spring catalogue pages: return spring PC030-375-8500-SST, \url{https://www.acxesspring.com/pc030-375-8500-sst-1440-c-n-in.html};
latch spring PC015-125-18000-MW, \url{https://www.acxesspring.com/pc015-125-18000-mw-1000-c-n-in.html};
limiter spring PC038-360-9000-MW, \url{https://www.acxesspring.com/pc038-360-9000-mw-1380-c-n-in.html}.
\end{enumerate}
\end{document}""")

TEX = os.path.join(HERE, "force_analysis.tex")
open(TEX, "w").write("\n\n".join(doc))
for _ in range(2):
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "force_analysis.tex"], cwd=HERE, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-3000:]); sys.exit(1)
print(os.path.join(HERE, "force_analysis.pdf"))
