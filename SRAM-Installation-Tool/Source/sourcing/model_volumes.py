#!/usr/bin/env python3
"""Volumes of every part of the tool (group "d2") from the CAD model, for the plastic fit-prototype estimate.
    SRAM_VARIANT=limiter python3 sourcing/model_volumes.py   -> sourcing/model_volumes_B.csv
    python3 sourcing/model_volumes.py                        -> sourcing/model_volumes_A.csv
Imports sram_tool with SRAM_THREADS=0 (plain shanks); importing does not export anything."""
import os, sys, csv, io, contextlib
HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT); os.chdir(ROOT)
os.environ["SRAM_THREADS"] = "0"
VAR = "B" if os.environ.get("SRAM_VARIANT", "") == "limiter" else "A"
with open(os.devnull, "w") as dn, contextlib.redirect_stdout(dn):
    import sram_tool as st
out = os.path.join(HERE, f"model_volumes_{VAR}.csv")
with open(out, "w", newline="") as f:
    w = csv.writer(f); w.writerow(["part", "kind", "n_solids", "volume_mm3"])
    for p in st.PARTS:
        if p["group"] != "d2": continue
        s = p["solid"]
        w.writerow([p["name"], p["kind"], len(s.solids()), f"{s.volume:.1f}"])
print("wrote", out)
