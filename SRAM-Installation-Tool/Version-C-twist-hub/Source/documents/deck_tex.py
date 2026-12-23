import json, subprocess, os
N = json.load(open("/home/claude/docs/nums.json")); b0, b2 = N["bars"]["flat 3/16 in"], N["bars"]["tapered, 5/16 in"]; cost, lines = open("/home/claude/c/cost.txt").read().split()
src = open("/mnt/user-data/uploads/KLM/Weekly Meetings/December 2026/Weekly_KLM_Meeting_121626.tex").read(); pre = src[src.index(r"\usetheme{default}"):src.index(r"% numbers from the force analysis")] 
head = r"""\documentclass[aspectratio=169,12pt]{beamer}

% =========================================================================
% SRAM-card installation tool, VERSION C (twist hub, tapered bars)
% Same template as Weekly_KLM_Meeting_121626.tex. Compile with pdflatex, twice.
% Pictures are in Graphs/: renders of the CAD model (vid/pics.py), charts
% (docs/figs.py) and stress pictures (docs/feafig.py) of the model source.
% =========================================================================

"""
pre = pre.replace("../Attachments/UH_Manoa_Logo.png", "../../../Weekly Meetings/Attachments/UH_Manoa_Logo.png").replace(r"\firstfile{\seallogo}{../Attachments/uh_logo.png}{uh_logo.png}", r"\firstfile{\seallogo}{Graphs/uh_logo.png}{uh_logo.png}")
title = src[src.index(r"\begin{frame}[plain]"):src.index("% THE TOOL")]; title = title[:title.index(r"\end{frame}") + len(r"\end{frame}")].replace("still_title.jpg", "11_tool_closed.jpg").replace("width=6.6cm,height=7.4cm,keepaspectratio", "width=7.0cm,trim=170 110 250 90,clip")
body = r"""
\title{SRAM Card\\Installation Tool}
\subtitle{Version C: the twist hub,\\ now with tapered bars}
\author{Robbie Sinesi}
\institute{UH KLM/TOP Meeting\\University of Hawai\kern0pt`i at M\=anoa}
\date{December 2026}

\begin{document}

""" + title + r"""

\begin{frame}{The Tool}
  \begin{columns}[c,onlytextwidth]
    \begin{column}{0.66\textwidth}\centering\fit{\linewidth}{6.3cm}{5_exploded.jpg}\end{column}
    \begin{column}{0.31\textwidth}\footnotesize
      \begin{itemize}\setlength\itemsep{4pt}
        \item Two steel bars and one printed lever.
        \item Squeeze: the card goes on. Open: it comes off.
        \item No rail, no bearing, no brazing.
      \end{itemize}\vspace{0.25cm}
      {\scriptsize\renewcommand{\arraystretch}{1.25}\begin{tabular}{@{}lrr@{}}
        & \textbf{B} & \textbf{C}\\\hline
        Parts for four tools & \$294 & \textbf{@cost@}\\
        Lines to buy or print & 43 & \textbf{@lines@}\\
        Rails and bearings & 2 & \textbf{0}\\
      \end{tabular}}
    \end{column}
  \end{columns}
\end{frame}

\begin{frame}{From Squeeze to Jaw Travel}
  \begin{columns}[c,onlytextwidth]
    \begin{column}{0.68\textwidth}\centering\fit{\linewidth}{6.2cm}{2_cutaway_hub.jpg}\end{column}
    \begin{column}{0.30\textwidth}\centering
      \fit{\linewidth}{3.9cm}{s_hand.pdf}\par\vspace{0.1cm}
      {\scriptsize The lever turns @turn@\textdegree{} and the thread pulls the bars together. @hand@\,N at the grips seats a card with a greased thread.}
    \end{column}
  \end{columns}
\end{frame}

\begin{frame}{Where the Bars Bend}
  \vtag{full squeeze, @F@\,N on the card}
  \centering
  \fit{\textwidth}{6.35cm}{s_bending.pdf}
\end{frame}

\begin{frame}{Thick at the Hub, Thin at the Tip}
  \begin{columns}[c,onlytextwidth]
    \begin{column}{0.56\textwidth}\centering
      \fit{\linewidth}{4.6cm}{s_shapes.pdf}\par\vspace{0.15cm}
      {\scriptsize A curved back and one straight taper are equally strong. The taper is a single cut, the same on both bars.}
    \end{column}
    \begin{column}{0.42\textwidth}\centering\footnotesize\setlength\tabcolsep{4pt}\renewcommand{\arraystretch}{1.45}
      \begin{tabular}{@{}lrr@{}}
        & flat & \textbf{tapered}\\\hline
        Highest stress & @s0@\,MPa & \textbf{@s2@\,MPa}\\
        Flex at 72\,N & @x0@\,mm & \textbf{@x2@\,mm}\\
        To the next board & @g0@\,mm & \textbf{@g2@\,mm}\\
        Both bars & @m0@\,g & \textbf{@m2@\,g}\\
      \end{tabular}
    \end{column}
  \end{columns}
\end{frame}

\begin{frame}{The Force Limit}
  \begin{columns}[c,onlytextwidth]
    \begin{column}{0.50\textwidth}\centering
      \includegraphics[width=\linewidth,trim=0 520 0 30,clip]{3_force_limit.jpg}\par\vspace{0.15cm}
      {\scriptsize Two springs hold the hinge. They give at @lim@\,N on the card.}
    \end{column}
    \begin{column}{0.48\textwidth}\centering\fit{\linewidth}{5.6cm}{s_limiter.pdf}\end{column}
  \end{columns}
\end{frame}

\begin{frame}{Protecting the Card}
  \vtag{clearances at a full squeeze}
  \centering
  \fit{0.94\textwidth}{6.2cm}{4_pads_and_clearances.jpg}
\end{frame}

\begin{frame}{Between Two Boards}
  \vtag{drawn from the 3D model}
  \begin{columns}[c,onlytextwidth]
    \begin{column}{0.70\textwidth}\centering\fit{\linewidth}{5.2cm}{clear_side.pdf}\par{\scriptsize\color{muted}Side view}\end{column}
    \begin{column}{0.28\textwidth}\centering\fit{\linewidth}{5.2cm}{clear_front.pdf}\par{\scriptsize\color{muted}From the front of the crate}\end{column}
  \end{columns}
  \credit{Board to board: 19.7\,mm. The gaps above and below only guide the tool. They need the printed fit test.}
\end{frame}

\begin{frame}{In the Crate}
  \centering
  \fit{\textwidth}{6.2cm}{6_in_the_crate_board_97.jpg}
  \credit{No overlap in the crate model at any of the eight boards, 93 to 102. Cables are moved aside.}
\end{frame}

\begin{frame}{Putting a Card On}
  \centering
  \begin{columns}[T,onlytextwidth]
    \begin{column}{0.325\textwidth}\centering\fit{\linewidth}{2.42cm}{on_1.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}1.} Pull the tab, card in, let go.}\end{column}
    \begin{column}{0.325\textwidth}\centering\fit{\linewidth}{2.42cm}{on_2.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}2.} Slide in until it stops.}\end{column}
    \begin{column}{0.325\textwidth}\centering\fit{\linewidth}{2.42cm}{on_3.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}3.} Squeeze until the grips stop.}\end{column}
  \end{columns}\vspace{0.3cm}
  \begin{columns}[T,onlytextwidth]
    \begin{column}{0.325\textwidth}\centering\fit{\linewidth}{2.42cm}{on_4.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}4.} Pull the tab, 2.5\,mm deeper.}\end{column}
    \begin{column}{0.325\textwidth}\centering\fit{\linewidth}{2.42cm}{on_5.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}5.} Open the grips.}\end{column}
    \begin{column}{0.325\textwidth}\centering\fit{\linewidth}{2.42cm}{on_6.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}6.} Slide out. The card stays.}\end{column}
  \end{columns}\vspace{0.3cm}
\end{frame}

\begin{frame}{Taking a Card Off}
  \centering
  \begin{columns}[T,onlytextwidth]
    \begin{column}{0.49\textwidth}\centering\fit{\linewidth}{2.42cm}{off_1.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}1.} Tab pulled, grips open: slide all the way in.}\end{column}
    \begin{column}{0.49\textwidth}\centering\fit{\linewidth}{2.42cm}{off_2.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}2.} Close the grips until the pads touch.}\end{column}
  \end{columns}\vspace{0.3cm}
  \begin{columns}[T,onlytextwidth]
    \begin{column}{0.49\textwidth}\centering\fit{\linewidth}{2.42cm}{off_3.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}3.} Let go of the tab, draw back until it stops.}\end{column}
    \begin{column}{0.49\textwidth}\centering\fit{\linewidth}{2.42cm}{off_4.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}4.} Open the grips: the card comes off.}\end{column}
  \end{columns}\vspace{0.3cm}
\end{frame}

\begin{frame}{Free-Body Diagrams}
  \vtag{full squeeze, card seated}
  \centering\fit{0.9\textwidth}{6.0cm}{fbd.pdf}
  \credit{Moments about the hinge: hub pull = card force $\times$ (104 + 64)/64.}
\end{frame}

\begin{frame}{Stresses (FEA)}
  \centering
  \begin{columns}[T,onlytextwidth]
    \begin{column}{0.33\textwidth}\centering
      \fit{\linewidth}{2.2cm}{fea_frontbar.jpg}\par{\scriptsize\bfseries\color{uhgreen}Front bar:} {\scriptsize @pf@\,MPa}\par\vspace{0.1cm}
      \fit{0.85\linewidth}{0.85cm}{s_scale_steel.pdf}\par\vspace{0.1cm}
      \fit{\linewidth}{1.9cm}{fea_hook.jpg}\par{\scriptsize\bfseries\color{uhgreen}Far hook:} {\scriptsize @ph@\,MPa}
    \end{column}
    \begin{column}{0.33\textwidth}\centering
      \fit{\linewidth}{2.5cm}{fea_jaw_use.jpg}\par{\scriptsize\bfseries\color{uhgreen}Jaw block:} {\scriptsize @pj@\,MPa}\par\vspace{0.1cm}
      \fit{\linewidth}{2.0cm}{fea_latch.jpg}\par{\scriptsize\bfseries\color{uhgreen}Latch:} {\scriptsize @pl@\,MPa}
    \end{column}
    \begin{column}{0.33\textwidth}\centering
      \fit{\linewidth}{2.5cm}{fea_hub_close.jpg}\par{\scriptsize\bfseries\color{uhgreen}Hub, greased:} {\scriptsize @pg@\,MPa}\par\vspace{0.1cm}
      \fit{\linewidth}{2.0cm}{fea_body.jpg}\par{\scriptsize\bfseries\color{uhgreen}Body:} {\scriptsize @pb@\,MPa}
    \end{column}
  \end{columns}\vspace{0.05cm}
  \fit{0.42\textwidth}{0.85cm}{s_scale_petg.pdf}
\end{frame}

\begin{frame}{Factor of Safety}
  \vtag{rule: factor $\geq$ 3}
  \centering
  \fit{\textwidth}{5.6cm}{s_factors.pdf}\par\vspace{0.02cm}
  {\scriptsize Below 3 only at the hub's thread roots, under a hard 150\,N squeeze: grease them, and test the first lever on the bench.}
\end{frame}

\begin{frame}{Assembly}
  \vtag{hand tools only}
  \centering
  \begin{columns}[T,onlytextwidth]
    \begin{column}{0.325\textwidth}\centering\fit{\linewidth}{2.42cm}{asm_1.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}1.} Body onto the back bar.}\end{column}
    \begin{column}{0.325\textwidth}\centering\fit{\linewidth}{2.42cm}{asm_2.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}2.} Lever and springs.}\end{column}
    \begin{column}{0.325\textwidth}\centering\fit{\linewidth}{2.42cm}{asm_3.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}3.} Front bar, built on the bench.}\end{column}
  \end{columns}\vspace{0.3cm}
  \begin{columns}[T,onlytextwidth]
    \begin{column}{0.325\textwidth}\centering\fit{\linewidth}{2.42cm}{asm_4.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}4.} Thread greased, bar lowered.}\end{column}
    \begin{column}{0.325\textwidth}\centering\fit{\linewidth}{2.42cm}{asm_5.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}5.} Two hinge screws.}\end{column}
    \begin{column}{0.325\textwidth}\centering\fit{\linewidth}{2.42cm}{asm_6.jpg}\par\vspace{1pt}{\scriptsize\textbf{\color{uhgreen}6.} Foot rail and anvil pads.}\end{column}
  \end{columns}\vspace{0.3cm}
\end{frame}

\begin{frame}{Before Cutting Steel}
  \begin{columns}[c,onlytextwidth]
    \begin{column}{0.52\textwidth}\centering\fit{\linewidth}{5.4cm}{1_tool_open_with_card.jpg}\end{column}
    \begin{column}{0.45\textwidth}\small
      \begin{enumerate}\setlength\itemsep{8pt}
        \item \textbf{Push and pull force.} 72\,N and 40\,N are assumed.
        \item \textbf{Board edge to connector.} Known to about 2\,mm.
        \item \textbf{Printed fit test} in the crate, all plastic.
      \end{enumerate}\vspace{0.35cm}
      {\footnotesize\bfseries\color{uhgreen}To decide: build version B or C?}
    \end{column}
  \end{columns}
\end{frame}

\end{document}
"""
q = lambda s: [r for r in N["rows"] if s in r[1]][0][3]
K = dict(cost=cost.replace("$", r"\$"), lines=lines, turn=f"{N['OP'] - 30:.0f}", hand=f"{N['hand']['0.15']:.0f}", F=f"{N['F']:.0f}", lim=f"{N['FTH']:.0f}", s0=f"{b0['front']:.0f}", s2=f"{b2['front']:.0f}", x0=f"{b0['flex']:.1f}", x2=f"{b2['flex']:.1f}", g0=f"{b0['gap']:.1f}", g2=f"{b2['gap']:.1f}", m0=f"{b0['mass']:.0f}", m2=f"{b2['mass']:.0f}", pf=f"{q('latch screw'):.0f}", ph=f"{q('Far hook'):.0f}", pj=f"{q('ring wall'):.0f}", pl=f"{q('Latch slide, over'):.0f}", pg=f"{[r for r in N['rows'] if 'Lever' in r[1]][0][3]:.0f}", pb=f"{q('Body and'):.0f}")
for k, v in K.items(): body = body.replace(f"@{k}@", v)
os.chdir("/home/claude/deck"); open("tool_C_presentation.tex", "w").write(head + pre + body)
for _ in range(2): p = subprocess.run(["pdflatex", "-interaction=nonstopmode", "tool_C_presentation.tex"], capture_output=True, text=True)
L = open("tool_C_presentation.log", errors="ignore").read().splitlines(); print([l for l in L if l.startswith("!") or "Overfull" in l][:12], p.stdout[-160:])
