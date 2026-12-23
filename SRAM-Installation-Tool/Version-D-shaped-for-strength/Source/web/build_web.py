"""Interactive 3D pages of version D, straight from the CAD model: tool_D_how_it_works.html and tool_D_assembly.html"""
import sys, json, base64, contextlib, io, os, csv, numpy as np
sys.path.insert(0, "/home/claude/d")
with contextlib.redirect_stdout(io.StringIO()): import tool_d as T, analysis_d as S
from build123d import *
N = json.load(open("/home/claude/docs/nums.json"))
import packer as K_
P = K_.scene_parts(T); K = K_.constants(T, S, N)
bom = []
with open("/mnt/user-data/outputs/D_drive/tool_D_parts_list_and_cost.csv") as f:
    for r in csv.DictReader(f):
        if (r.get("item") or "").isdigit(): bom.append([r["part"], r["qty_per_tool"], r["kind"], r["material"], r["specification"], r["note"]])
SC = json.dumps(dict(parts=P, K=K, bom=bom), separators=(",", ":"), default=float); three = open(T.REPO + "/Source/figs/three.min.js").read(); tpl = open("template.html").read()
for pg, ti, fn in (("how", "SRAM tool, version D: how it works", "tool_D_how_it_works.html"), ("asm", "SRAM tool, version D: assembly", "tool_D_assembly.html")):
    h = tpl.replace("/*PAGE*/", pg).replace("<!--TITLE-->", ti).replace("<!--SEARCH-->", {"how": "Interactive 3D page of a hand tool that pushes a small memory card onto its connector between two circuit boards. Seven animated steps show the thread, the bars and their strips, the force limit and how a card goes on and off. Drag to turn, step with the buttons, see the parts list.", "asm": "Interactive 3D assembly guide of a hand tool that installs memory cards in an electronics crate. Seven animated steps with labelled parts and screws, an exploded view with a slider, and a parts list. Drag to turn, step with the buttons."}[pg]).replace("/*THREE*/", three).replace("/*STEPS*/", open(f"steps_{pg}.js").read()).replace('"/*SCENE*/"', SC); open(fn, "w").write(h); print(fn, round(len(h) / 1e6, 1), "MB")
