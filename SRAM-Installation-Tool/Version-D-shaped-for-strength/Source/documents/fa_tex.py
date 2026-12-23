import json, re, subprocess, math
N = json.load(open("nums.json")); CL = json.load(open("/home/claude/d/clear_d.json")); B = N["bars"]; b0, b1, b2, b3 = B["flat 3/16 in"], B["curved, 5/16 in"], B["strip, 3/16 + 1/8 in"], B["tapered, 5/16 in"]; W = json.load(open("/home/claude/docs/words.json"))
pre = open("/home/claude/robertsinesi/sinesi-service-task/SRAM-Installation-Tool/Source/docs/force_analysis.tex").read().split(r"\begin{document}")[0].replace("SRAM installation tool -- force analysis", "SRAM installation tool, version D -- force analysis")
esc = lambda s: s.replace("%", r"\%").replace("'s", "'s")
def f3(q): return f"{q:.1f}" if q < 100 else f"{q:.0f}"
rows = []; g0 = None
for g, n, c, v, u, s, k in N["rows"]:
    if g != g0: rows.append(r"\multicolumn{5}{l}{\textit{" + esc(g) + r"}} \\"); g0 = g
    kk = f"{k:.1f}"; rows.append(f"{esc(n)} & {esc(c)} & {f3(v)} {u} & {s:.0f} {u} & " + (kk if k >= 2.95 else r"\textbf{\color{warn}" + kk + "}") + r" \\")
TAB = "\n".join(rows)
low = min(q[6] for q in N["rows"]); hub = [q for q in N["rows"] if "Lever" in q[1]]
H, HO, SP = N["hand"], N["hand_off"], N["springs"]; c79 = N["clear"][f"clear_{N['F']:.0f}"]; c107 = N["clear"][f"clear_{N['FJ']:.0f}"]
def spr(k): return f"{SP[k][0]:.1f} & {SP[k][1]:.0f}"
gaps = W["gaps"]
D = r"""\begin{document}
{\sffamily\color{brand}\Large\bfseries SRAM installation tool, version D: force analysis}\par
\vspace{2pt}{\sffamily\small Belle II KLM SRAM-card service task. Twist hub, bars with a glued strip, plastic shaped for strength.\quad 22 December 2026}\par
\vspace{2pt}{\sffamily\footnotesize\color{dim}Every number is computed from the 3D model (\texttt{tool\_d.py}) by \texttt{analysis\_d.py} (bars, thread, springs), \texttt{fea\_d.py} (finite elements) and \texttt{clear\_d.py} (clearances).}\par\medskip
\section*{Summary}
Squeezing the grips turns a steep thread by @OPSE@\textdegree{} and pulls two steel bars together with the card and the motherboard between them. A greased tool needs @H15@\,N at the grips to seat a 72\,N card. Two springs in the hinge give at @FTH@\,N on the card, so a full squeeze puts @F@\,N on a seated card, and at most @FJ@\,N if something 4\,mm high is in the way.

\textbf{Bars.} Bending is largest at the hub, so each flat 3/16\,in bar carries a second strip, 1/8\,in thick and 96\,mm long, glued on around the hub. Against the plain bars this cuts the highest stress from @S0@ to @S2@\,MPa and the flex at 72\,N from @X0@ to @X2@\,mm. Both pieces are sawn and drilled; nothing is milled.

\textbf{Plastic.} The weakest place of the tool is the root of the hub's thread on the printed lever. The hardest case for it is something 4\,mm high in the way with a dry thread, which the report of version C does not test: a factor of @FTB@ in version C, @FTA@ in version D. The outlines of the lever and the body come from a topology optimization whose only goal is the lowest peak stress; the body's falls from @BB@ to @BA@\,MPa.

@HUBTXT@

\begin{table}[htbp]\centering\footnotesize\caption{All strength checks. FE: finite elements, highest point of the part away from the surfaces it is held by. Orange: below the rule.}\label{tab:all}
\begin{tabular}{p{6.6cm}p{4.1cm}rrr}\toprule Part & load case & computed & strength & factor \\ \midrule
@TAB@
\bottomrule\end{tabular}\end{table}

\clearpage\section{Loads}
\begin{table}[htbp]\centering\small\caption{Inputs. The first two are assumed and scale every stress in proportion: they are the ones to measure.}
\begin{tabular}{p{6.2cm}p{3.4cm}p{5.6cm}}\toprule Input & value & where from \\ \midrule
Force to seat a card & 72\,N & 80 contacts at the 0.9\,N limit of TE's specification 108-5390; not measured \\
Force to pull a card off & 40\,N & assumed; not measured \\
Hard squeeze of the grips & 150\,N & assumed, as in versions A and B \\
Friction of the thread & 0.15 greased, 0.35 dry & assumed bounds, as in versions A and B \\
Strength of printed PETG & 36\,MPa along, 20\,MPa across the layers & as in versions A and B \\
Yield of the steel & 370\,MPa & cold-finished 1018 (annealed 304, 205\,MPa, is too soft) \\ \bottomrule\end{tabular}\end{table}

\section{Where the forces go}
Each bar is a lever held at three points (Fig.~\ref{fig:fbd}). The card pushes at the connector, $a = @a@$\,mm in front of the hub; the hinge holds the rear end, $c = @c@$\,mm behind it. Moments about the hinge give the pull of the hub,
\begin{equation} F_\mathrm{hub} = F_\mathrm{card}\,\frac{a+c}{c} = @ratio@\,F_\mathrm{card}, \end{equation}
that is @Fh@\,N at a full squeeze. The motherboard only feels the card's force, straight through the connector onto the anvil pad behind it.
\begin{figure}[htbp]\centering\includegraphics[width=.86\textwidth]{fig/fbd.pdf}\caption{Forces on the two bars at a full squeeze, card seated.}\label{fig:fbd}\end{figure}

\section{The bars: a second strip where they bend}
The bending moment rises in a straight line from the connector to the hub and falls again to the hinge (Fig.~\ref{fig:bend}). A bar's bending stress goes with $1/t^2$ and its flex with $1/t^3$, so steel is worth most at the hub and almost nothing at the tip. The tip is also where room is short: with the grips open the front bar tilts by 1.6\textdegree{} towards the next board.
\begin{figure}[htbp]\centering\includegraphics[width=.9\textwidth]{fig/bending.pdf}\caption{Bending moment and stress along the bars at a full squeeze (@F@\,N on the card). Steps and peaks are the screw holes, the strip's ends and the notch over the regulator and the power monitor.}\label{fig:bend}\end{figure}

Four shapes were compared (Fig.~\ref{fig:shape}, Table~\ref{tab:bars}). A curved or tapered back is the strongest, but it has to be milled on a tilted vise, and cold-finished bar bows when one face is milled off, because the rolling left stresses in its skin. The strip needs a saw, epoxy and a drill press.
\begin{figure}[htbp]\centering\includegraphics[width=.82\textwidth]{fig/shapes.pdf}\caption{Thickness of the front bar along the tool, and the room it has with the grips open.}\label{fig:shape}\end{figure}
\begin{table}[htbp]\centering\small\caption{The shapes at a full squeeze.}\label{tab:bars}
\begin{tabular}{lrrrrr}\toprule Bars & highest stress & flex at 72\,N & to the next board & both bars & made with \\ \midrule
Flat, 3/16\,in & @S0@\,MPa & @X0@\,mm & @G0@\,mm & @M0@\,g & saw, drill \\ Curved back, 5/16\,in & @S1@\,MPa & @X1@\,mm & @G1@\,mm & @M1@\,g & CNC mill \\ Straight taper, 5/16\,in (version C) & @S3@\,MPa & @X3@\,mm & @G3@\,mm & @M3@\,g & mill, tilted vise \\ \textbf{Flat 3/16\,in + 1/8\,in strip (version D)} & \textbf{@S2@\,MPa} & \textbf{@X2@\,mm} & \textbf{@G2@\,mm} & \textbf{@M2@\,g} & \textbf{saw, epoxy, drill} \\ \bottomrule\end{tabular}\end{table}

\textbf{The glue.} A finite-element model with the epoxy as a layer of its own (0.15\,mm, 3\,GPa) gives a mean shear stress of about 1\,MPa and a peak of @GP@\,MPa at the last tenths of a millimetre of the strip. J-B Weld states 1040\,psi (7.2\,MPa) as the mean shear strength of a standard lap joint on steel, which has the same kind of peak at its ends. The joint should therefore hold, but it does not have to: the pivot, body and jaw-block screws clamp the strips as well, and if the glue lets go altogether, the two pieces sliding on each other reach @GF@\,MPa and flex @GX@\,mm, still within the rule.

\section{The hub's thread and the hand}
The thread has ten starts, a mean radius of 9.95\,mm and a lead of @lead@\,mm per turn, a slope of @lam@\textdegree. The torque that pulls the bars together is
\begin{equation} T = F_\mathrm{hub}\,r\,\frac{\tan\lambda + \mu'}{1-\mu'\tan\lambda} + \mu F_\mathrm{hub}\, r_w , \end{equation}
with $\mu'$ the friction coefficient corrected for the slanted flanks and $r_w = 4.1$\,mm the washer's radius: @Tg@\,N\,m greased, @Td@\,N\,m dry. The hand acts 128\,mm from the hub and also closes the return spring. The thread is steep enough that it never locks: the grips open by themselves when the hand lets go.
\begin{figure}[htbp]\centering\includegraphics[width=.5\textwidth]{fig/hand.pdf}\caption{Force of the hand at the end of the squeeze, and when opening the grips to pull off a 40\,N card.}\label{fig:hand}\end{figure}

\section{The force limit}
The hinge screws pass through two springs, each set to @PRE@\,N by a 14.45\,mm gap between the bars. When the card pushes back with more than
\begin{equation} F_\mathrm{limit} = 2\,F_\mathrm{spring}\,\frac{c}{a} = @FTH@\,\mathrm{N}, \end{equation}
the rear end of the front bar sinks onto the springs instead of pushing harder on the card (Fig.~\ref{fig:lim}). Without the springs, a 4\,mm obstacle would see over @STIFF@\,N.
\begin{figure}[htbp]\centering\includegraphics[width=.92\textwidth]{fig/limiter.pdf}\caption{Force on the card during the last part of the squeeze.}\label{fig:lim}\end{figure}

The limit follows the springs one to one: springs 10\,\% soft or stiff move it to @tl@ or @th@\,N, and 0.1\,mm on the gap moves it by @tg@\,N. Check each pair on a kitchen scale and correct it with a thin washer. A jam loads the spring wire to @tj@\,MPa, so the limit should be checked again after one.

\section{Shaping the plastic for strength}
\textbf{The weak spot.} With the grips closed, a hard squeeze ends on the stop post and hardly loads the lever near the hub. Half way it is different: if something 4\,mm high is in the way and the thread is dry, the hand pushes @HJ@\,N on a 128\,mm arm and the bars pull on the hub with 278\,N. In version C the roots of the thread reach @TB@\,MPa along and @TBX@\,MPa across the layers. With the new teeth of version D (below) it is @TA@ and @TAX@\,MPa. The next place is the lever's neck, beside the hub, where the lever stops against the end of the foot rail. That inside corner has a radius of 1.2\,mm in version C. In version D the foot rail ends 5\,mm sooner (its rear screw moves along), the radius is @RC@\,mm, and the neck's stress falls from @NB@ to @NA@\,MPa. The arm outside falls from @AB@ to @AA@\,MPa with its new outline.

\textbf{The outlines.} Topology optimization starts from a block that fills all the room the lever and the body may take over the whole stroke, and repeats three steps: compute the stresses, add plastic where they peak, take it from where it carries nothing. The only quantity made as small as possible is the highest von Mises stress over six load cases at once: a 150\,N squeeze with the hand in three positions, the stroke with a sticky thread (40\,N), the grips pulled open against their stop (30\,N) and a 10\,N push sideways.

Rules built in: every wall runs straight up from the print bed, so the parts print flat without supports; no wall and no gap is thinner than 3.2\,mm; the finger holes, the hub, the stops, the spring seats and the screw holes stay as they are. The search ran 280 rounds on a flat model (about 12\,000 cells per part). A first run with a tight limit on the plastic made a lighter lever, but its neck reached 20\,MPa in the 4\,mm case; so the limit was raised until it no longer mattered. Allowing a quarter more plastic for the lever did not lower the peak any further (@PV58@ against @PV72@\,MPa in the stroke), and neither did filling the whole room: the neck between the bars decides, not the amount of plastic. The outlines were smoothed into splines, and the finished CAD parts were checked with the same finer finite elements as every other part.
@TOPOFIG@
\begin{table}[htbp]\centering\small\caption{Lowest factor of safety in versions C and D, from the finite elements of the finished CAD parts.}
\begin{tabular}{p{8.2cm}rr}\toprule & version C & version D \\ \midrule
@TOPOROWS@ \\ \bottomrule\end{tabular}\end{table}
@THREADTXT@

\section{Stresses in the parts}


Figure~\ref{fig:fe} shows the parts at their hardest loads. Besides the lever, three of them changed because of these checks:
\begin{itemize}
\item \textbf{Jaw block.} The mouth of the ring has a deep bevel. In version C each tooth ends in a thin wedge that carries load.
\item \textbf{Latch.} In an earlier model a 1.7\,mm printed floor held the slide when a card is pulled off, and it reached 31\,MPa. The slide now hangs on a screw in the front bar. That screw's hole sits 5\,mm behind the strip's end, where the strip still helps.
\item \textbf{Foot rail.} Version B's part with a 4.5\,mm hole over capacitor C2, cut 5\,mm shorter at the rear with that screw's hole moved to $x=-27.4$, was recalculated: @RF@\,MPa, a factor of @RK@.
\end{itemize}
\begin{figure}[htbp]\centering
\begin{minipage}{.49\textwidth}\centering\includegraphics[width=\linewidth]{fig/fea_frontbar.png}\\ {\sffamily\footnotesize Front bar from inside: peak @pf@\,MPa at the notch}\end{minipage}\hfill
\begin{minipage}{.49\textwidth}\centering\includegraphics[width=\linewidth]{fig/fea_backbar.png}\\ {\sffamily\footnotesize Back bar from inside: peak @pb@\,MPa}\end{minipage}\\[4pt] \includegraphics[width=.42\textwidth]{fig/scale_steel.pdf}\\[8pt]
\begin{minipage}{.32\textwidth}\centering\includegraphics[width=\linewidth]{fig/fea_jaw_use.png}\\ {\sffamily\footnotesize Jaw block's ring, from below}\end{minipage}\hfill
\begin{minipage}{.32\textwidth}\centering\includegraphics[width=\linewidth]{fig/fea_hub_close.png}\\ {\sffamily\footnotesize Hub on the lever, greased}\end{minipage}\hfill
\begin{minipage}{.32\textwidth}\centering\includegraphics[width=\linewidth]{fig/fea_lever_use_greased.png}\\ {\sffamily\footnotesize Whole lever, 150\,N squeeze}\end{minipage}\\[6pt]
\begin{minipage}{.32\textwidth}\centering\includegraphics[width=\linewidth]{fig/fea_latch.png}\\ {\sffamily\footnotesize Latch, 40\,N pull-off, from below}\end{minipage}\hfill
\begin{minipage}{.32\textwidth}\centering\includegraphics[width=\linewidth]{fig/fea_body.png}\\ {\sffamily\footnotesize Body, 150\,N squeeze}\end{minipage}\hfill
\begin{minipage}{.32\textwidth}\centering\includegraphics[width=\linewidth]{fig/fea_hook.png}\\ {\sffamily\footnotesize Pads and far hook, 40\,N pull-off}\end{minipage}\\[4pt] \includegraphics[width=.5\textwidth]{fig/scale_petg.pdf}
\caption{Finite-element stresses (curved quadratic tetrahedra, linear elastic, mesh refined at the peaks). Dark spots on screw seats are where the model holds the part, and are not counted.}\label{fig:fe}\end{figure}
The front bar's highest point is the rounded corner of the notch, @pf@\,MPa with a card 1\,mm high, a factor of @kf@ on cold-finished 1018. Annealed 304 is not strong enough for these bars.

\section{Springs and screws}
\begin{table}[htbp]\centering\small\caption{Springs. None can buckle: the first two are shorter than 2.6 times their mean diameter, the third runs on a pin and in a bore.}
\begin{tabular}{llrr}\toprule Spring & position & force (N) & wire stress (MPa) \\ \midrule
Limiter, Acxess PC051-360-7000-SST-0801 & as set & @s1@ \\ & 4\,mm jam & @s2@ \\ Return and lift, PC028-375-7750-MW-0880 & closed & @s3@ \\ Latch, PC015-125-18000-MW-1000 & pulled & @s4@ \\ \bottomrule\end{tabular}\end{table}
All screws are far below their proof loads (Table~\ref{tab:all}). They need thread locker because they are loaded and unloaded, not because they are weak.

\section{Clearances}
\begin{figure}[htbp]\centering\begin{minipage}{.7\textwidth}\includegraphics[width=\linewidth]{fig/clear_side.pdf}\end{minipage}\hfill\begin{minipage}{.28\textwidth}\includegraphics[width=\linewidth]{fig/clear_front.pdf}\end{minipage}
\caption{The tool between two boards, seen from the side and from the front of the crate, to scale.}\label{fig:clear}\end{figure}
\begin{table}[htbp]\centering\small\caption{Smallest gaps in the crate model over all eight boards (93, 94, 95, 97, 98, 99, 101, 102), grips open and closed, in place and at four points while sliding in. Cables are left out: they have to be moved aside.}
\begin{tabular}{p{7.6cm}p{4.6cm}r}\toprule Neighbour & nearest part of the tool & gap (mm) \\ \midrule
@GAPS@ \\ \bottomrule\end{tabular}\end{table}
The exact interference check finds no overlap at any of the eight boards, nor in 49 of 50 positions of closing, opening and sliding, with and without a card. The one exception is squeezing the tool shut with a card in it and no board: the card then lands on the foot rail, so do not do that. The gaps above and below are smaller than the crate's own dimensions are known (some were read off photographs), so they need the printed fit test. They only guide the tool; no force acts there.

On the card itself the front jaw stays off every soldered part at a full squeeze: @U1@\,mm over the memory chip U1, @R1@\,mm over R1 and R2, @D1@\,mm over D1, and about 1\,mm over R4 to R6. Nothing passes over the regulator U2, the new power monitor U3, C5 and R3. In a 4\,mm jam the closest approach is @JD@\,mm, over D1.

\section{What is still not known}
\begin{itemize}
\item The real force to seat a card and to pull it off. Both can be measured with a kitchen scale and one spare pair of connectors.
\item The distance from the motherboard's edge to the connector (64\,mm, known to about 2\,mm) and the height of the mated connectors (5.0\,mm).
\item Whether the motherboard is bare beside the connector, 4 to 13\,mm above its axis, where the foot rail lies.
\item The strength of the plastic as printed. The values used are those of versions A and B; one lever loaded to twice the normal squeeze would settle it.
\end{itemize}
\end{document}
"""
K = dict(OPSE=f"{N['OP'] - 30:.0f}", H15=f"{H['0.15']:.0f}", FTH=f"{N['FTH']:.0f}", F=f"{N['F']:.0f}", FJ=f"{N['FJ']:.0f}", TAB=TAB, a=f"{N['a']:.0f}", c=f"{N['c']:.0f}", ratio=f"{N['ratio']:.2f}", Fh=f"{N['Fh']:.0f}", DM=f"{b2['mass'] - b0['mass']:.0f}", lead=f"{N['lead']:.1f}", lam=f"{N['lam']:.0f}", Tg=f"{N['Tg']/1e3:.1f}", Td=f"{N['Td']/1e3:.1f}", PRE=f"{N['PRE']:.0f}", tl=f"{N['tol']['springs 10 % soft']:.0f}", th=f"{N['tol']['springs 10 % stiff']:.0f}", tg=f"{N['tol']['nominal'] - N['tol']['hinge gap 0.1 mm wide']:.1f}", tj=f"{SP['limiter, jammed'][1]:.0f}",
    pf=f"{[q for q in N['rows'] if 'corner of the notch' in q[1]][0][3]:.0f}", kf=f"{[q for q in N['rows'] if 'corner of the notch' in q[1]][0][6]:.1f}", pb=f"{[q for q in N['rows'] if 'Back bar, highest' in q[1]][0][3]:.0f}", s1=spr("limiter, set"), s2=spr("limiter, jammed"), s3=spr("return, closed"), s4=spr("latch, pulled"), GAPS=" \\\\ \n".join(" & ".join(q) for q in gaps), U1=c79["U1"], R1=c79["R1"], D1=c79["D1"], JD=c107["D1"])
for i, q in enumerate((b0, b1, b2, b3)): K.update({f"S{i}": f"{max(q['front'], q['back']):.0f}", f"X{i}": f"{q['flex']:.1f}", f"G{i}": f"{q['gap']:.1f}", f"K{i}": f"{q['gapb']:.1f}", f"M{i}": f"{q['mass']:.0f}"})
for i, q in enumerate((b0, b1, b2, b3)): K[f"X{i}"] = f"{q['flex']:.2f}"
K.update(W["fa"])
for _ in range(2):
  for k, v in K.items(): D = D.replace(f"@{k}@", str(v))
assert not re.search(r"@\w+@", D), re.findall(r"@\w+@", D)
open("force_analysis_D.tex", "w").write(pre + D)
for _ in range(2): p = subprocess.run(["pdflatex", "-interaction=nonstopmode", "force_analysis_D.tex"], capture_output=True, text=True)
print(p.stdout[-300:]); print([l for l in open("force_analysis_D.log", errors="ignore") if l.startswith("!") or "Overfull" in l][:10])
