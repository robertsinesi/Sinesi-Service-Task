import json, subprocess, os
N = json.load(open("/home/claude/docs/nums.json")); cost = open("/home/claude/d/cost.txt").read().split()[0]
pre = open("/home/claude/robertsinesi/sinesi-service-task/SRAM-Installation-Tool/Source/docs/force_analysis.tex").read().split(r"\begin{document}")[0].replace("SRAM installation tool -- force analysis", "SRAM installation tool, version D -- build guide")
def crop(p, tr):
    l, b, r, t = map(int, tr.split()); o = f"fig/step_{p}.jpg"; subprocess.run(["convert", f"/home/claude/web/stills/bare_{p}.png", "-crop", f"{1600 - l - r}x{950 - b - t}+{l}+{t}", "+repage", "-quality", "90", o], check=True); return o
os.chdir("/home/claude/docs")
step = lambda n, t, pics, hw, tx: r"\noindent\begin{minipage}{\textwidth}\subsection*{%s\quad %s}" % (n, t) + "".join(r"\includegraphics[width=%s\textwidth]{%s}\hfill" % (("0.49" if len(pics) == 2 else "0.47"), crop(p, tr)) for p, tr in pics) + r"\par\vspace{3pt}{\sffamily\footnotesize\color{dim}%s}\par\vspace{2pt} %s\end{minipage}\par\vspace{9pt}" % (hw, tx)
D = r"""\begin{document}
{\sffamily\color{brand}\Large\bfseries SRAM installation tool, version D: build guide}\par
\vspace{2pt}{\sffamily\small Belle II KLM SRAM-card service task. Twist hub, bars with a glued strip, plastic shaped for strength.\quad 22 December 2026}\par\medskip
One tool is two bars with a glued-on strip each, a bent foot rail, nine printed parts, five springs and a few screws. Parts for four tools cost about """ + cost.replace("$", r"\$") + r""" without shipping (\texttt{tool\_D\_parts\_list\_and\_cost.csv}). Everything goes together with hex keys, calipers and a soldering iron for the inserts. The same steps are in \texttt{tool\_D\_assembly.html}, in 3D.

\boxnote{warn}{\textbf{Before cutting steel:} print the whole tool in plastic (\texttt{cad/STL fit test}) and try it in the crate with the power off. The gaps above and below the tool are only 0.35 to 0.66\,mm in the model, and some of the crate's dimensions come from photographs.}

\section{Metal parts}
Drawings at full size, usable as drilling templates: \texttt{drawings/tool\_D\_metal\_parts\_1to1.pdf}.
\begin{itemize}
\item \textbf{Two bars}, 3/16 $\times$ 1\,in cold-finished 1018, 201.5 and 199.5\,mm, and \textbf{two strips}, 1/8 $\times$ 1\,in, 96\,mm. Four tools need one 72\,in and one 36\,in length. Use cold-finished 1018, not annealed stainless.
\item \textbf{Glue first.} Sand both faces with 80 grit, wipe them with alcohol, spread a thin layer of J-B Weld and clamp bar and strip flat overnight. The strip starts 14.0\,mm from the rear end on the front bar and 11.5\,mm on the back bar.
\item \textbf{Then drill, tap and countersink} bar and strip as one piece. The front bar's hinge holes lie behind the strip, in the plain bar.
\item \textbf{Notch} in the front bar: a 1/2\,in hole in each inner corner, saw out the rest, file smooth. No milling machine is needed.
\item \textbf{Foot rail}: version B's part from 0.063\,in 4130 sheet, with three changes: one 4.5\,mm hole over capacitor C2, the flange 1.3\,mm shorter, and the rear end 5\,mm shorter with that screw's hole moved 5.6\,mm forward (12.4\,mm between the two holes). The rear end stops the opening lever: file it flat and break the edges.
\end{itemize}

\section{Printed parts}
\begin{table}[htbp]\centering\small\begin{tabular}{p{4.4cm}p{2.2cm}p{8.6cm}}\toprule Part & plastic & how \\ \midrule
Body with fixed grip & PETG & flat on its back face, no supports; 5 walls, 60\,\% infill \\
Lever with twist hub & PETG & flat, hub up, no supports; 5 walls, solid for 30\,mm around the hub, 60\,\% elsewhere \\
Jaw block & PETG & solid; bar side on the bed, small supports under the strip's ledge \\
Latch slide with finger tab & PETG & solid; bar side on the bed \\
Push pads with far hook, two anvil pads, foot rail cover and shoe & ESD-PETG & flat; glued on, two studs of the push pads go through the bar \\ \bottomrule\end{tabular}\end{table}
The lever is the most highly stressed plastic part. If your printer can handle it, print this one part in a polycarbonate blend: tests by CNC Kitchen (cnckitchen.com, Prusament PC Blend) found 35\,MPa between its layers, against the 20\,MPa assumed here for PETG.

Run the lever's thread through the jaw block by hand before assembling. It must turn freely with grease; if it binds, scrape the flanks, do not force it.

\section{Assembly}
""" + step("1", "Body onto the back bar", [("1_body", "250 50 140 210")], r"2 inserts M4 $\times$ 8.1 \quad 2 flat-head screws M4 $\times$ 16 \quad thread locker", "Melt the inserts into the body, flush or slightly below. Screw the body on from behind.") \
+ step("2", "Lever and springs", [("2a_lever", "180 180 150 40"), ("2b_springs", "180 180 150 40")], r"standoff 6-32 $\times$ 3/8 \quad flat head 6-32 $\times$ 1/2 \quad button head 6-32 $\times$ 3/16 \quad 3 washers AN960-6 \quad 4 springs", "Standoff on two washers, screwed on from behind. Lever over it, one washer and the top screw. The lever must turn freely. The two stiff springs go into the body's holes; the two soft ones are the lift spring on its post and the return spring between body and lever.") \
+ step("3", "Front bar, on the bench", [("3_front_bar", "180 180 140 190"), ("3b_front_bar_screws", "180 180 140 190")], r"5 button heads M3 $\times$ 12, one with a washer \quad latch spring \quad epoxy \quad thread locker", "Glue on the push pads, studs through the bar. Lay the latch's strip into the jaw block's channel with the spring on its pin, and screw the block down. The latch then hangs on the fifth screw, the one with the washer: tighten it until the slide just stops moving and turn back a quarter turn, about 0.1\\,mm. The tab must spring back by itself.") \
+ step("4", "Front bar onto the hub", [("4_thread", "200 160 250 210")], "PTFE or silicone grease", "Grease the thread. This is part of the strength, not only comfort. Hold the lever up and lower the bar: the thread turns the lever. If it ends at the wrong angle, lift off and turn the lever by one tooth, 36\\textdegree.") \
+ step("5", "Hinge", [("5_hinge", "60 130 60 240")], r"2 flat-head screws M4 $\times$ 25 \quad thread locker \quad calipers", "Tighten both screws until the bars are 14.45\\,mm apart at the hinge, with the bars parallel. This sets the force limit.") \
+ step("6", "Foot rail and pads", [("6_foot_rail", "250 200 60 160"), ("7_finished", "250 200 60 160")], r"2 button heads M3 $\times$ 8 \quad 2 washers M3 \quad epoxy", "Screw the foot rail to the back bar's edge. Glue on the two anvil pads, the shoe under the rail and the cover on top of it.") + r"""
\section{Bench tests, before it goes near a board}
\begin{enumerate}
\item \textbf{Force limit.} Hold the back bar in a vise with the front bar's pads on a kitchen scale and squeeze slowly. The hinge must start to give at """ + f"{N['FTH']/9.81:.1f}" + r"""\,kg (""" + f"{N['FTH']:.0f}" + r"""\,N). Every 0.1\,mm less gap at the hinge adds about """ + f"{N['tol']['nominal'] - N['tol']['hinge gap 0.1 mm wide']:.1f}" + r"""\,N. If the two springs differ, put a thin washer under the weaker one.
\item \textbf{Strength.} Put an 8\,mm strip of wood between the pads and the anvil and squeeze as hard as you can, ten times. Then look at the roots of the hub's thread. They are the most highly stressed plastic of the tool.
\item \textbf{Latch.} With a spare card in the jaw, pull it straight off the hooks by hand a few times.
\item Never squeeze the tool shut with a card in it and no board: the card lands on the foot rail.
\end{enumerate}
\section{Using it}
\textbf{On.} Pull the red tab, set the card in from below, push it forward into the hook, let the tab go. Slide in until the tool stops at the board's edge. Squeeze until the grips stop. Ease off, pull the tab, push 2.5\,mm deeper, open the grips, slide out.

\textbf{Off.} Tab pulled and grips open, slide all the way in. Close until the pads touch, let the tab go, draw back until it stops. Open the grips: the card comes off.
\end{document}
"""
os.chdir("/home/claude/docs"); open("build_guide_D.tex", "w").write(pre + D)
for _ in range(2): p = subprocess.run(["pdflatex", "-interaction=nonstopmode", "build_guide_D.tex"], capture_output=True, text=True)
print([l for l in open("build_guide_D.log", errors="ignore") if l.startswith("!") or "Overfull" in l][:8], p.stdout[-140:])
