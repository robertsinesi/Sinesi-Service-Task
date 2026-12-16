"""Stills of the assembly for one version: python3 asm_stills.py A|B  -> visA/ or visB/
Every step is shown at its start: the parts of the step wait where they come from, dashed lines show their paths."""
import sys, os, subprocess, shutil, glob
from PIL import Image, ImageChops
V = sys.argv[1]; page = f"assembly_{V}.html"; out = f"vis{V}"
names = ["frame", "rail_and_carriage", "back_jaw_and_clamp_screws", "foot_rail", "jaw_on_the_bench"] + (["jaw_onto_carriage", "lever_and_grip_on_the_bench", "lever_and_grip_into_the_frame", "return_spring"] if V == "B" else ["jaw_onto_carriage", "lever_and_pins", "return_spring", "grip_stop"]) + ["latch_rod"]   # B: no grip stop (no hard stop); its limiter is in the moving grip
n = len(names); shutil.rmtree(out, ignore_errors=True); os.makedirs(out); tmp = "t_" + V; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
run = lambda steps, extra, pre: subprocess.run([sys.executable, "asm_shots.py", steps, "1500", "950", extra, f"{tmp}/{pre}", page], check=True, stdout=subprocess.DEVNULL)
run("0", "&x=1", "all"); run(",".join(str(i) for i in range(1, n + 1)), "&e=0", "st"); run(str(n + 1), "&e=1", "fin")
shutil.copy(f"{tmp}/all_00.png", f"{out}/tool_{V}_assembly_all_parts.png"); shutil.copy(f"{tmp}/fin_{n + 1:02d}.png", f"{out}/tool_{V}_assembly_finished.png")
w = 2 if n > 9 else 1
for i, nm in enumerate(names, 1): shutil.copy(f"{tmp}/st_{i:02d}.png", f"{out}/tool_{V}_assembly_step{i:0{w}d}_{nm}.png")
cols = 5 if n > 9 else 3; rows = -(-n // cols); S = Image.new("RGB", (cols * 1000, rows * 633), "white")
for i in range(n):
    S.paste(Image.open(f"{tmp}/st_{i + 1:02d}.png").resize((1000, 633), Image.LANCZOS), ((i % cols) * 1000, (i // cols) * 633))
S.save(f"{out}/tool_{V}_assembly_steps_sheet.png"); print(out, len(os.listdir(out)), "files")
