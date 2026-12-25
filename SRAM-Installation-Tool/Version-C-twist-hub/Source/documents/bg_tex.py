import json, subprocess, os
N = json.load(open("/home/claude/docs_F/nums.json")); cost = open("/home/claude/cf/cost.txt").read().split()[0]
pre = open("/home/claude/robertsinesi/sinesi-service-task/SRAM-Installation-Tool/Source/docs/force_analysis.tex").read().split(r"\begin{document}")[0].replace("SRAM installation tool -- force analysis", "SRAM installation tool, version C -- build guide")
def crop(p, tr):
    x0, y0, x1, y1 = (4 * int(q) for q in tr.split()); o = f"fig/step_{p}.jpg"; subprocess.run(["convert", f"/tmp/bare/{p}.png", "-crop", f"{x1 - x0}x{y1 - y0}+{x0}+{y0}", "+repage", "-resize", "1500x", "-quality", "91", o], check=True); return o
os.chdir("/home/claude/docs_F")
step = lambda n, t, pics, hw, tx: r"\noindent\begin{minipage}{\textwidth}\subsection*{%s\quad %s}" % (n, t) + "".join(r"\includegraphics[width=%s\textwidth]{%s}\hfill" % (("0.49" if len(pics) == 2 else "0.47"), crop(p, tr)) for p, tr in pics) + r"\par\vspace{3pt}{\sffamily\footnotesize\color{dim}%s}\par\vspace{2pt} %s\end{minipage}\par\vspace{9pt}" % (hw, tx)
D = r"""\begin{document}
{\sffamily\color{brand}\Large\bfseries SRAM installation tool, version C: build guide}\par
\vspace{2pt}{\sffamily\small Belle II KLM SRAM-card service task. Final design.\quad 24 December 2026}\par\medskip
One tool is three metal parts, nine printed parts, five springs and a few screws. Parts for four tools cost about """ + cost.replace("$", r"\$") + r""" without shipping (\texttt{tool\_C\_parts\_list\_and\_cost.csv}). Everything goes together with hex keys, calipers and a soldering iron for the inserts. The same steps are in \texttt{tool\_C\_assembly.html}, in 3D.

\boxnote{warn}{\textbf{Before cutting steel:} print the whole tool in plastic (\texttt{cad/stl fit test}) and try it in the crate with the power off. The gaps above and below the tool are only 0.35 to 0.66\,mm in the model, and some of the crate's dimensions come from photographs.}

\section{Metal parts}
Drawings at full size, usable as drilling templates: \texttt{drawings/tool\_C\_metal\_parts\_1to1.pdf}.
\begin{itemize}
\item \textbf{Two bars}, 5/16 $\times$ 1\,in cold-finished 1018, 201.5 and 199.5\,mm. Drill, tap and countersink first, with both faces still parallel. Then cut the taper on the outer face: 7.94\,mm for the first 68\,mm, then a straight 1.95\textdegree{} down to 3.4\,mm at the tip. The same wedge serves all eight bars of four tools. A belt grinder also works; by hand it is 60\,g of steel per bar.
\item \textbf{Check the taper} with calipers against the table in the drawing, $\pm$0.3\,mm. A little thin is harmless; too thick takes room from the next board. Then sand along the bar: blend the line where the taper starts, break the edges, and polish the two corners of the notch. A curve instead of the straight taper would gain only 2\,\% in strength.
\item \textbf{The front bar's notch} has 6.35\,mm radii: a 1/2\,in end mill, or two 1/2\,in holes and a saw.
\item The front bar's two hinge holes are bored 9\,mm wide and 3.2\,mm deep before the countersink, so the screw heads sit below the surface.
\item \textbf{Foot rail}: 0.063\,in 4130 sheet, normalized. Cut it from its own flat pattern, \texttt{foot\_rail\_flat.dxf}, then bend the flange 90\textdegree. Do not use version B's flat pattern: its bend line is 1.7\,mm too low and its note bends the flange the wrong way.
\end{itemize}

\section{Printed parts}
\begin{table}[htbp]\centering\small\begin{tabular}{p{4.4cm}p{2.2cm}p{8.6cm}}\toprule Part & plastic & how \\ \midrule
Body with fixed grip & PETG & flat on its back face; 4 walls or more, 60\,\% infill \\
Lever with twist hub & PETG & flat, hub up; solid from the hub to the start of the grip \\
Jaw block & PETG & solid; bar side on the bed, small supports under the strip's ledge \\
Latch slide with finger tab & PETG & solid; bar side on the bed \\
Push pads with far hook, two anvil pads, foot rail cover and shoe & ESD-PETG & flat; glued on, two studs of the push pads go through the bar \\ \bottomrule\end{tabular}\end{table}
Run the lever's thread through the jaw block by hand before assembling. It must turn freely with grease; if it binds, scrape the flanks, do not force it.

\section{Assembly}
""" + step("1", "Body onto the back bar", [("1_body", "215 130 580 345")], r"2 inserts M4 $\times$ 8.1 \quad 2 flat-head screws M4 $\times$ 16 \quad thread locker", "Melt the inserts into the body, flush or slightly below. Screw the body on from behind.") \
+ step("2", "Lever and springs", [("2a_lever", "215 50 550 305"), ("2b_springs", "215 50 550 305")], r"standoff 6-32 $\times$ 3/8 \quad flat head 6-32 $\times$ 1/2 \quad button head 6-32 $\times$ 3/16 \quad 3 washers AN960-6 \quad 4 springs", "Standoff on two washers, screwed on from behind. Lever over it, one washer and the top screw. The lever must turn freely. The two stiff springs go into the body's holes; the two soft ones are the lift spring on its post and the return spring between body and lever.") \
+ step("3", "Front bar, on the bench", [("3_front_bar", "140 95 622 300"), ("3b_front_bar_screws", "140 95 622 300")], r"4 button heads M3 $\times$ 8 \quad 1 button head M3 $\times$ 10 with washer \quad latch spring \quad epoxy \quad thread locker", "Glue on the push pads, studs through the bar. Lay the latch's strip into the jaw block's channel with the spring on its pin, and screw the block down. The latch then hangs on the M3 $\\times$ 10 screw: tighten it until the slide just stops moving and turn back a quarter turn, about 0.1\\,mm. The tab must spring back by itself.") \
+ step("4", "Front bar onto the hub", [("4_thread", "215 85 560 300")], "PTFE or silicone grease", "Grease the thread. This is part of the strength, not only comfort. Hold the lever up and lower the bar: the thread turns the lever. If it ends at the wrong angle, lift off and turn the lever by one tooth, 36\\textdegree.") \
+ step("5", "Hinge", [("5_hinge", "125 75 610 325")], r"2 flat-head screws M4 $\times$ 25 \quad thread locker \quad calipers", "Tighten both screws until the bars are 14.45\\,mm apart at the hinge, with the bars parallel. This sets the force limit.") \
+ step("6", "Foot rail and pads", [("6_foot_rail", "190 105 640 305"), ("7_finished", "195 138 555 298")], r"2 button heads M3 $\times$ 8 \quad 2 washers M3 \quad epoxy", "Screw the foot rail to the back bar's edge. Glue on the two anvil pads, the shoe under the rail and the cover on top of it.") + r"""
\section{Bench tests, before it goes near a board}
\begin{enumerate}
\item \textbf{Force limit.} Hold the back bar in a vise with the front bar's pads on a kitchen scale and squeeze slowly. The hinge must start to give at """ + f"{N['FTH']/9.81:.1f}" + r"""\,kg (""" + f"{N['FTH']:.0f}" + r"""\,N). Every 0.1\,mm less gap at the hinge adds about """ + f"{N['tol']['nominal'] - N['tol']['hinge gap 0.1 mm wide']:.1f}" + r"""\,N. If the two springs differ, put a thin washer under the weaker one.
\item \textbf{Strength.} Put an 8\,mm strip of wood between the pads and the anvil and squeeze as hard as you can, ten times. Then look at the roots of the hub's thread. They are the most highly stressed plastic of the tool.
\item \textbf{Latch.} With a spare card in the jaw, pull it straight off the hooks by hand a few times.
\item Push along the grips, not sideways: the lever is a flat arm and carries a sideways push of 10\,N (1\,kg), not much more.
\item Never squeeze the tool shut with a card in it and no board: the card lands on the foot rail.
\end{enumerate}
\section{Using it}
\textbf{On.} Pull the red tab, set the card in from below, push it forward into the hook, let the tab go. Slide in until the tool stops at the board's edge. Squeeze until the grips stop. Ease off, pull the tab, push 2.5\,mm deeper, open the grips, slide out.

\textbf{Off.} Tab pulled and grips open, slide all the way in. Close until the pads touch, let the tab go, draw back until it stops. Open the grips: the card comes off.
\end{document}
"""
os.chdir("/home/claude/docs_F"); open("build_guide_C.tex", "w").write(pre + D)
for _ in range(2): p = subprocess.run(["pdflatex", "-interaction=nonstopmode", "build_guide_C.tex"], capture_output=True, text=True)
print([l for l in open("build_guide_C.log", errors="ignore") if l.startswith("!") or "Overfull" in l][:8], p.stdout[-140:])
