Source of version C. Python 3 with build123d, gmsh, scikit-fem, pypardiso, manifold3d, matplotlib, opencv, cairocffi.
cad_and_analysis/  tool_c.py is the model (all sizes at the top). analysis_c.py: bars, thread, springs. bars_c.py: flat, curved
                   and tapered bars compared. fea_c.py <part> [use]: finite elements (MU=0.15 for a greased thread).
                   check_*.py: interference in all positions and slots, loading a card, assembly, springs. clear_c.py: clearances.
                   make_files.py: STL, STEP, parts list. drawings_c.py: full-size drawings.
documents/         nums.py collects the numbers, figs.py and feafig.py draw, fa_tex.py, bg_tex.py and deck_tex.py write the PDFs.
web/               build_web.py makes the two 3D pages.
video/             meshes.py, video.py, mux.py make the film; pics.py the renders.
The paths at the top of the scripts point to /home/claude/... and to a clone of Sinesi-Service-Task: adjust them.
