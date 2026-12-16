"""Write and compile the build guide (one guide, both versions; version-B steps marked) from the model's outputs:
parts lists (bom/), drawings (drawings/A), the assembly page's step texts (asm/asm_template.html) and the line-art figures of bg_figs.py.
python3 docs/bg_tex.py   -> docs/build_guide.pdf   (run bg_figs.py and bg_figs.py limiter first)"""
import os, sys, json, subprocess, datetime, re
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, HERE)
from fa_calc import calc

try:
    C = calc()
except Exception as e:                      # the force analysis inputs are being rebuilt: take the few numbers this guide needs from the model's logs
    print("fa_calc failed (%r): numbers from log_limiter.txt" % e)
    _lb = open(os.path.join(ROOT, "log_limiter.txt")).read()
    _m = re.search(r"gives at ([\d.]+) N on the card \(hand at the grip centre ([\d.]+) N\).*?at most ([\d.]+) N on the card", _lb)
    _f0, _h0, _f1 = (float(x) for x in _m.groups())
    C = {"B": dict(Fc0=_f0, Fc1=_f1, hands=[None, dict(Fh0=_h0, Fh1=_h0 * _f1 / _f0)]), "ratio": dict(seated=_f0 / _h0)}
else:                                       # 15 Dec night: the vertical-handle calculation's keys
    C["B"]["Fc0"] = C["IN"]["F_mate"]
    C["ratio"] = dict(seated=C["IN"]["F_mate"] / C["A"]["rows"][C["IN"]["F_mate"]][1]["Fh"])      # greased
ITEMS = json.load(open(os.path.join(HERE, "bg", "items.json")))
NUM = {r["part"]: r["n"] for r in ITEMS}
STEPS = {v: json.loads(subprocess.check_output(["node", os.path.join(HERE, "steps_asm.js"), os.path.join(ROOT, "asm", "asm_template.html"), var]))
         for v, var in (("A", "plain"), ("B", "limiter"))}
DN = json.load(open(os.path.join(ROOT, "drawings", "A", "drawing_numbers.json")))
DNB = json.load(open(os.path.join(ROOT, "drawings", "B", "drawing_numbers.json")))


def esc(s):
    s = str(s)
    for a, b in (("\\", "\\textbackslash{}"), ("&", "\\&"), ("%", "\\%"), ("_", "\\_"), ("#", "\\#"), ("$", "\\$"), ("~", "\\~{}"), ("^", "\\^{}")):
        s = s.replace(a, b)
    s = s.replace("×", "$\\times$").replace("±", "$\\pm$").replace("≥", "$\\geq$").replace("≤", "$\\leq$").replace("°", "\\textdegree{}").replace("→", "$\\rightarrow$")
    s = re.sub(r"(\d) x (\d)", r"\1 $\\times$ \2", s)
    return s


def tagged(v):
    return {"A": "\\tagA{}", "B": "\\tagB{}", "": ""}[v]


doc = []
w = doc.append
w(r"""\documentclass[10pt,a4paper]{article}
\usepackage[T1]{fontenc}\usepackage[utf8]{inputenc}
\usepackage{mathpazo}\usepackage[scaled=0.92]{helvet}
\usepackage[a4paper,margin=20mm,top=18mm,bottom=20mm]{geometry}
\usepackage{graphicx,booktabs,array,longtable,xcolor,microtype,enumitem,titlesec,fancyhdr,caption,tabularx,pdflscape,amssymb}
\usepackage[hidelinks]{hyperref}
\definecolor{ink}{HTML}{1B2129}\definecolor{brand}{HTML}{024731}\definecolor{warn}{HTML}{B35C00}\definecolor{dim}{HTML}{5B6672}\definecolor{bcol}{HTML}{1F5FA8}\definecolor{acol}{HTML}{8E44AD}
\titleformat{\section}{\sffamily\large\bfseries\color{brand}}{\thesection}{0.7em}{}
\titleformat{\subsection}{\sffamily\normalsize\bfseries\color{ink}}{\thesubsection}{0.6em}{}
\captionsetup{font={small,sf},labelfont=bf,justification=raggedright,singlelinecheck=false}
\setlist{itemsep=1pt,topsep=3pt}
\pagestyle{fancy}\fancyhf{}\renewcommand{\headrulewidth}{0pt}
\fancyfoot[L]{\sffamily\scriptsize\color{dim}SRAM installation tool -- build guide}\fancyfoot[R]{\sffamily\scriptsize\color{dim}\thepage}
\newcommand{\tagB}{\colorbox{bcol}{\sffamily\scriptsize\bfseries\color{white}B only}}
\newcommand{\tagA}{\colorbox{acol}{\sffamily\scriptsize\bfseries\color{white}A only}}
\newcommand{\boxnote}[2]{\par\smallskip\noindent\colorbox{#1!8}{\parbox{\dimexpr\linewidth-2\fboxsep}{\small #2}}\par\smallskip}
\newcommand{\hw}[1]{\par{\sffamily\small\textbf{Hardware:} #1}\par}
\setlength{\parindent}{0pt}\setlength{\parskip}{4pt}
\renewcommand{\topfraction}{0.9}\renewcommand{\textfraction}{0.08}\renewcommand{\floatpagefraction}{0.75}
\begin{document}
""")
today = datetime.date.today().strftime("%-d %B %Y")
w(r"""{\sffamily\color{brand}\Large\bfseries SRAM installation tool: build guide}\par
\vspace{2pt}{\sffamily\small Belle II KLM SRAM-card service task. Versions A (hard stop) and B (force limiter).\quad """ + today + r"""}\par
\vspace{2pt}{\sffamily\footnotesize\color{dim}Every drawing, size and quantity here is taken from the 3D model (\texttt{sram\_tool.py}) and its parts lists; the pictures are hidden-line views of the model.}\par\medskip""")
B = C["B"]
w(f"""The tool pushes an SRAM card onto its 80-pin connector on the KLM motherboard, inside the 19.7\\,mm gap between boards in the crate, and pulls it off again.
A hand squeezes two grips, which stand out of the crate one above the other; a lever pushes a slider along the tool, and a slanted slot in the slider drives a jaw across on a small linear rail onto the card. The board is held between that jaw and a back jaw under it.
There are two versions, which share all but the handle parts:
\\begin{{itemize}}
\\item \\textbf{{Version A}} (hard stop): the moving grip is one piece with the lever; an adjustable set screw ends the stroke when the card is seated. It limits travel, not force.
\\item \\textbf{{Version B}} (force limiter): the moving grip is a part of its own, hung on the lever's pivot pin, and drives the lever only through a spring. The card gets {B['Fc0']:.0f}\\,N when the grip starts to give and at most {B['Fc1']:.0f}\\,N, however hard the hand squeezes. An M3 set screw over the spring sets the give-way force on the bench (Section~\\ref{{sec:tests}}).
\\end{{itemize}}
Text and steps that apply to one version only are marked \\tagA{{}} or \\tagB{{}}; everything else is the same for both. The force analysis (\\texttt{{force\\_analysis.pdf}}) checks every part.""")
w(r"{\small\setlength{\parskip}{0pt}\tableofcontents}")

# ------------------------------------------------------------------------------------------------ 1. parts
w(r"\section{Parts}")
w("Item numbers are the same in both versions and are the numbers in the balloons of every drawing. The quantity columns are per tool.")
rows = []
kind_name = {"Printed": "printed", "Stainless bar, cut": "metal", "Stainless, cut and bent": "metal", "Stainless, machined": "metal", "Bought": "bought"}
for r in ITEMS:
    mat = (r["material"] + ("; " + r["size"] if r["size"] else "")).strip("; ")
    src = r["std"] or r["supplier"] or ""
    rows.append([str(r["n"]), esc(r["part"]), esc(r["qA"] or "--"), esc(r["qB"] or "--"), kind_name.get(r["kind"], r["kind"]), esc(mat), esc(src)])
w(r"""{\footnotesize\setlength{\tabcolsep}{3.5pt}
\begin{longtable}{r p{4.3cm} c c l p{4.3cm} p{3.1cm}}
\toprule No. & part & A & B & kind & material, size & standard or source \\ \midrule \endhead
""" + "\n".join(" & ".join(c) + r" \\" for c in rows) + r"""
\bottomrule
\end{longtable}}""")
CAPB = (f"the lever with moving grip ({NUM['Lever + moving grip (with thumb loop)']}), the grip-stop insert ({NUM['Heat-set insert M4 x 8.1 (grip stop)']}), set screw ({NUM['Set screw M4 x 16 (grip stop)']}) "
        f"and washer ({NUM['Washer M3 (grip-stop landing)']}) and the 24\\,mm pivot pin ({NUM['Lever pivot pin, dowel 5 x 24']}) by the lever ({NUM['Lever']}), the moving grip ({NUM['Moving grip with thumb loop']}), "
        f"the limiter spring ({NUM['Limiter spring']}) with its preload set screw ({NUM['Set screw M3 x 10 (limiter preload)']}), insert ({NUM['Heat-set insert M3 x 5.7 (limiter set screw)']}) "
        f"and printed spring seat ({NUM['Spring seat (limiter)']}), the guide pin ({NUM['Grip guide pin, dowel 4 x 24']}) and the 32\\,mm pivot pin ({NUM['Lever pivot pin, dowel 5 x 32']})")
w(r"""\begin{landscape}\begin{figure}[p]\centering\includegraphics[width=\linewidth,height=0.86\textheight,keepaspectratio]{bg/fig_A_exploded.pdf}
\caption{Version A, all parts pulled apart. Balloons: item numbers. Version B replaces """ + CAPB + r""" (Fig.~\ref{fig:explB}).}\label{fig:explA}\end{figure}
\begin{figure}[p]\centering\includegraphics[width=\linewidth,height=0.86\textheight,keepaspectratio]{bg/fig_B_exploded.pdf}
\caption{Version B, all parts pulled apart.}\label{fig:explB}\end{figure}\end{landscape}""")

# ------------------------------------------------------------------------------------------------ 2. tools
w(r"\section{Tools and supplies}")
w(r"""\begin{itemize}
\item Soldering iron with an insert tip (M3 and M4) for the heat-set inserts, set to about 230\,\textdegree C for PETG.
\item Hex keys 1.5\,mm (limiter set screw, \tagB{}), 2, 2.5 and 3\,mm (grip-stop set screw, M3 and M4 screws); small wrench or pliers for the M4 nuts.
\item For the metal parts (or a machine shop): hacksaw or bandsaw, files, drill press with 2, 2.5, 3.4, 4.5\,mm drills and a 90\textdegree{} countersink, M3 tap (back jaw's edge), a small brake or a vise with a hardwood block for the foot rail's bend; silver brazing for the far hook.
\item Abrasive cut-off wheel (angle grinder or rotary tool) for the hardened linear rail.
\item Arbor press or vise with soft jaws for the dowel pins.
\item Two-part epoxy (pads, latch guide, latch rod and knob; the grip-stop washer, \tagA{}); medium-strength thread locker (grip-stop set screw \tagA{}, limiter preload set screw \tagB{}); a light grease (PTFE or lithium) for the slider's sides, its slot and the pins.
\item Force gauge or luggage scale (tests); a kitchen scale reading to at least 10\,kg and a small wooden block (setting the force limiter, \tagB{}).
\end{itemize}""")

# ------------------------------------------------------------------------------------------------ 3. metal parts
w(r"\section{Metal parts}")
mrows = []
for nm, how in (("Back jaw", "3/16 $\\times$ 1\\,in 304 flat bar (4.76\\,mm): cut to length, square the ends, drill 3 $\\times$ 4.5\\,mm and countersink 90\\textdegree{}; in the SCROD-side edge drill 2 $\\times$ 2.5\\,mm, 6.5\\,mm deep, and tap M3 (foot rail tab)."),
                ("Front jaw", "3/16 $\\times$ 1\\,in 304 flat bar: cut, drill 3 $\\times$ 4.5\\,mm and countersink. Nothing milled."),
                ("Far hook", "Machined 304 (CNC mill or wire EDM), then silver-brazed to the tip of the front jaw."),
                ("Foot rail", "0.063\\,in 4130 steel sheet, normalized: cut the flat pattern (straight cuts, inside corners filed round), drill the 2\\,mm relief hole and the two 3.4\\,mm holes, saw the relief slot to the hole, then one 90\\textdegree{} bend, along the flange only; cold-blue or oil it (4130 rusts)."),
                ("Latch rod", "2\\,mm 304 rod, cut to length, ends deburred.")):
    sz = " $\\times$ ".join(f"{x:.2f}" for x in DN[nm]["size"])
    mrows.append([nm, sz, how])
w(r"""{\small\begin{tabularx}{\textwidth}{l l X}\toprule part & size (mm) & how \\ \midrule """ + "\n".join(" & ".join(r) + r" \\" for r in mrows) + r"""\bottomrule\end{tabularx}}""")
w("The fabrication drawings (Appendix~\\ref{app:drawings}) give three views of each part, every hole from a datum corner, and the foot rail's flat pattern; STEP files of each part and the flat pattern as DXF are in \\texttt{drawings/}. The metal parts are the same in both versions. Both jaws are the same 3/16 $\\times$ 1\\,in bar, plain: nothing is milled.")
w("\\textbf{Linear rail.} The rail (item %d) is an unbranded MGN9 rail, bought 200\\,mm long with its MGN9H block (item %d). Cut it to 46\\,mm with an abrasive cut-off wheel (the rail is hardened; a hacksaw will not cut it), keeping the block parked on the long offcut, away from the cut: if it slides off a rail end, its balls fall out. Grind the cut end square, deburr it and wipe off the grit; the block is moved across onto the 46\\,mm piece in assembly step 2." % (NUM["Linear rail MGN9, 46 mm"], NUM["Rail carriage MGN9H"]))

# ------------------------------------------------------------------------------------------------ 4. printing
w(r"\section{Printed parts}")
pr = {r[0]: r for r in DN["printed"]}
for r in DNB["printed"]:
    pr.setdefault(r[0], r)
prow = []
onlyB, onlyA = {r[0] for r in DNB["printed"]} - {r[0] for r in DN["printed"]}, {r[0] for r in DN["printed"]} - {r[0] for r in DNB["printed"]}
for nm, r in pr.items():
    mat = "ESD-PETG" if nm.startswith(("Push pads", "Anvil pad", "Foot rail shoe")) else "PETG"
    tag = "\\tagB{}" if nm in onlyB else "\\tagA{}" if nm in onlyA else ""
    prow.append([esc(nm) + (" " + tag if tag else ""), esc(r[1]), esc(r[2]), mat])
w(r"""{\small\begin{tabularx}{\textwidth}{X l l l}\toprule part & size $x \times y \times z$ (mm) & orientation on the bed & material \\ \midrule """ + "\n".join(" & ".join(r) + r" \\" for r in prow) + r"""\bottomrule\end{tabularx}}""")
w(r"""\textbf{Settings:} 0.2\,mm layers, 4 perimeters, 40\,\% gyroid infill, PETG at its maker's temperatures. Print the frame, the lever, the moving grip, the slider and the carriage block flat, the $-z$ face on the bed: the tool bends in the $x$--$y$ plane, so the layers run along the load (the force analysis assumes this). The latch guide goes on the bed with its glue face (the top, which goes against the jaw) down, so that this face and its two glue flanges come out flat. The push pads, the anvil pads and the foot rail's shoe are ESD-safe PETG: they are the only parts that touch the boards.""")
w(r"\subsection{Heat-set inserts}")
irows = [[esc(r[0]), esc(r[1]), esc(r[2]), esc(r[3]), esc(r[4]), esc(r[5])] for r in DN["inserts"]]
for r in DNB["inserts"]:                   # inserts that only version B has
    if not any(r[0] == q[0] and r[1] == q[1] for q in DN["inserts"]):
        irows.append([esc(r[0]), esc(r[1]) + " \\tagB{}", esc(r[2]), esc(r[3]), esc(r[4]), esc(r[5])])
w(r"""{\small\begin{tabularx}{\textwidth}{X X l r r r}\toprule part & where & insert & hole d & depth & wall \\ \midrule """ + "\n".join(" & ".join(r) + r" \\" for r in irows) + r"""\bottomrule\end{tabularx}}""")
w(r"""Press each insert in with the iron square to the hole, to flush, without forcing it; let it cool before loading it. The grip-stop insert (\tagA{}) goes into the top of the stop boss on the fixed grip. The limiter insert (\tagB{}) goes into the top of the moving grip behind the thumb loop, 2\,mm down its 6.5\,mm access hole (wide enough for the iron tip); it is fitted in assembly step 9. The walls listed are the thinnest plastic around each hole; all meet CNC Kitchen's minimums.""")

# ------------------------------------------------------------------------------------------------ 5. assembly
w(r"\section{Assembly}")
w(r"""Each picture shows the step at its start: parts already fitted are grey; the new parts are black, drawn where they come from, with a dash-dot line to where they go. Every path was checked in the 3D model: no part passes through another. The 3D assembly pages (\texttt{tool\_A\_assembly.html}, \texttt{tool\_B\_assembly.html}) show each step moving.""")
SA, SB = STEPS["A"], STEPS["B"]
def stepA(n): return next(s for s in SA if str(s.get("ch")) == str(n))
def stepB(n): return next(s for s in SB if str(s.get("ch")) == str(n))
PLAN = [(1, 1, 1), (2, 2, 2), (3, 3, 3), (4, 4, 4), (5, 5, 5), (6, 6, 6), (7, 7, 7), (8, 8, 8), (9, None, 9), (10, 9, 10), (11, 10, None), (12, 11, 11)]
def figure(path, cap, width="\\textwidth", h="0.42\\textheight"):
    return f"\\begin{{center}}\\begin{{minipage}}{{\\linewidth}}\\centering\\includegraphics[width={width},height={h},keepaspectratio]{{{path}}}\\par{{\\sffamily\\scriptsize\\color{{dim}}{cap}}}\\end{{minipage}}\\end{{center}}"
for n, a, b in PLAN:
    if a and b:
        sa, sb = stepA(a), stepB(b)
        same = sa["tx"] == sb["tx"]
        w(f"\\subsection{{Step {n}: {esc(sa['ti'])}}}")
        if n <= 8:
            w(figure(f"bg/fig_A_step{a:02d}.pdf", ""))
            w(esc(sa["tx"]))
            if sa["hw"]:
                w("\\hw{" + esc(", ".join(sa["hw"])) + "}")
            if not same:
                w("\\boxnote{bcol}{\\tagB{} " + esc(sb["tx"]) + "}")
        else:
            w(figure(f"bg/fig_A_step{a:02d}.pdf", "Version A", h="0.32\\textheight"))
            w("\\textbf{Version A.} " + esc(sa["tx"]))
            if sa["hw"]:
                w("\\hw{" + esc(", ".join(sa["hw"])) + "}")
            if not same:
                w(figure(f"bg/fig_B_step{b:02d}.pdf", "Version B", h="0.32\\textheight"))
                w("\\boxnote{bcol}{\\tagB{} \\textbf{" + esc(sb["ti"]) + ".} " + esc(sb["tx"]) + ("\\hw{" + esc(", ".join(sb["hw"])) + "}" if sb["hw"] else "") + "}")
    elif b:
        sb = stepB(b)
        w(f"\\subsection{{Step {n}: {esc(sb['ti'])} \\tagB{{}}}}")
        w(figure(f"bg/fig_B_step{b:02d}.pdf", ""))
        w(esc(sb["tx"]))
        if sb["hw"]:
            w("\\hw{" + esc(", ".join(sb["hw"])) + "}")
    else:
        sa = stepA(a)
        w(f"\\subsection{{Step {n}: {esc(sa['ti'])} \\tagA{{}}}}")
        w(figure(f"bg/fig_A_step{a:02d}.pdf", ""))
        w(esc(sa["tx"]))
        if sa["hw"]:
            w("\\hw{" + esc(", ".join(sa["hw"])) + "}")
fa, fb = SA[-1], SB[-1]
w(r"\subsection{Finished}")
w(figure("bg/fig_A_finished.pdf", "Version A", h="0.25\\textheight"))
w("\\textbf{Version A.} " + esc(fa["tx"]))
w(figure("bg/fig_B_finished.pdf", "Version B", h="0.25\\textheight"))
w("\\boxnote{bcol}{\\tagB{} " + esc(fb["tx"]) + "}")

# ------------------------------------------------------------------------------------------------ 6. tests
w(r"\section{Adjust and test}\label{sec:tests}")
ratio = C["ratio"]["seated"]
tests = [
    "The jaw slides down and up the rail over the whole 5\\,mm stroke without catching; the return spring opens the grips by itself from any position.",
    "With the slider's sides, its slot and the pins greased, the slider pin and the drive pin's bearing run freely over the whole stroke (no point where the lever binds), and the return spring opens the jaw by itself.",
    "Latch: pull the knob; it moves about 5\\,mm and springs back. With a card in the tool, the latch holds it. Slid onto a spare board, the tool stops with the latch tooth on the board edge and the card over the connector (the tooth only sets where the card lines up; it is not a stop on the squeeze).",
    f"On a spare board: put a card on and measure the hand force with a gauge on the finger loop (card force = hand force $\\times$ {ratio:.2f}). Pull it off and measure that too. If the pull-off is above about 35\\,N, tell whoever checks the foot rail (force analysis, section on the foot rail).",
    "\\tagA{} Set the grip-stop screw (2\\,mm key, from the top of the fixed grip) so that the moving grip, on its washer, lands on it just as the card is fully seated (check the seating by eye under a light), then lock it with thread locker. This is the tool's only hard stop on the squeeze.",
    f"\\tagB{{}} \\textbf{{Set the force limiter.}} Put a small block on a kitchen scale, zero it, and stand the jaw's push pads on the block. Squeeze slowly and read the scale at the moment the grip gives (the moving grip goes on moving while the jaw stops). Grease the slider first (the setting depends on the friction). Turn the M3 set screw over the spring with a 1.5\\,mm key from above the thumb loop, in for a stiffer limiter or out for a softer one, until the grip gives at 7.3\\,kg ({C['B']['Fc0']:.0f}\\,N). One turn is 0.5\\,mm, about 3.4\\,N at the card; the screw's range is about 54--86\\,N (greased). Then put a drop of thread locker on it. Squeezed on until the grip lands on the fixed grip, the scale should show {min(c_['Fc1'] for c_ in C['B']['cal'].values()) / 9.81:.1f} to {max(c_['Fc1'] for c_ in C['B']['cal'].values()) / 9.81:.1f}\\,kg ({min(c_['Fc1'] for c_ in C['B']['cal'].values()):.0f} to {max(c_['Fc1'] for c_ in C['B']['cal'].values()):.0f}\\,N, more with less friction). At the middle of the grips the hand pushes about {C['B']['hands'][1]['Fh0']:.1f}\\,N at the give and {C['B']['hands'][1]['Fh1']:.1f}\\,N at the landing; the card force does not depend on where the fingers are.",
    "After 20 on/off cycles on the spare board: no cracks at the pivot ears, the hinge plates (B) or the inserts; screws still tight; card and connector undamaged under a magnifier.",
]
w(r"\begin{itemize}[label=$\square$]" + "\n".join("\\item " + t for t in tests) + r"\end{itemize}")

# ------------------------------------------------------------------------------------------------ 7. files
w(r"\section{Files}")
w(r"""\begin{itemize}
\item \texttt{cad/}: STEP of the whole tool; STL of every printed part (each version).
\item \texttt{drawings/}: fabrication drawings (PDF), STEP of each metal part, the foot rail's flat pattern (DXF).
\item \texttt{tool\_A\_parts\_list.csv}, \texttt{tool\_B\_parts\_list.csv}: the parts lists, with suppliers and links.
\item \texttt{force\_analysis.pdf}: the mechanical check.
\item \texttt{tool\_A\_assembly.html}, \texttt{tool\_B\_assembly.html}: the 3D assembly pages; \texttt{tool\_A\_how\_it\_works.html}, \\ \texttt{tool\_B\_how\_it\_works.html}: how the tool works (open them in a browser).
\end{itemize}""")

# ------------------------------------------------------------------------------------------------ appendix: drawings
w(r"\appendix\section{Fabrication drawings}\label{app:drawings}")
dpdf = os.path.join(ROOT, "drawings", "A", "tool_A_drawings.pdf")
npg = int(re.search(r"Pages:\s+(\d+)", subprocess.check_output(["pdfinfo", dpdf], text=True)).group(1))
for i in range(1, npg + 1):
    w(f"\\begin{{landscape}}\\centering\\includegraphics[page={i},width=\\linewidth,height=0.93\\textheight,keepaspectratio]{{../drawings/A/tool_A_drawings.pdf}}\\end{{landscape}}")
w(r"\end{document}")

TEX = os.path.join(HERE, "build_guide.tex")
open(TEX, "w").write("\n\n".join(doc))
for _ in range(2):
    r = subprocess.run(["pdflatex", "-interaction=nonstopmode", "-halt-on-error", "build_guide.tex"], cwd=HERE, capture_output=True, text=True)
    if r.returncode:
        print(r.stdout[-3000:]); sys.exit(1)
print(os.path.join(HERE, "build_guide.pdf"))
