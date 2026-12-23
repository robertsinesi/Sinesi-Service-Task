Source of version C. Python 3 with build123d, gmsh, scikit-fem, pypardiso, mmapy, manifold3d, trimesh, matplotlib, opencv, cairocffi.
cad_and_analysis/    tool_c.py is the model (all sizes at the top; the lever's and body's outlines are in outlines.json). analysis_c.py: bars,
                     thread, springs. bars_c.py: bar shapes compared. fea_c.py <part> [use]: finite elements (MU=0.15 for a greased thread,
                     LC=jam for something 4 mm high in the way, LC=open for the grips pulled open). check_*.py: interference in all positions
                     and slots, loading a card, assembly, springs. clear_c.py: clearances. make_files.py: STL, STEP, parts list.
                     drawings_c.py: full-size drawings.
shape_optimization/  topo.py: stress-minimizing topology optimization (density method, MMA). lever_setup.py, body_setup.py: room, loads, runs.
                     make_outlines.py: result -> smooth outlines. thread/: search for the thread's teeth (Bayesian optimization).
documents/           nums.py collects the numbers, figs.py, feafig.py and topofig.py draw, fa_tex.py and bg_tex.py write the PDFs.
web/                 build_web.py makes the two 3D pages, stills.py the assembly pictures.
slides/              build_deck.py makes tool_C_presentation.html (needs crate.mp4 from video/crate_clip.py).
video/               meshes.py, video.py, mux.py make the film; pics.py the renders.
The paths in the scripts point to /home/claude/... and to a clone of Sinesi-Service-Task: adjust them.
