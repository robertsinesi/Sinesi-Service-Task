Source of version C. Python 3 with build123d, gmsh, scikit-fem, pypardiso, manifold3d, matplotlib, opencv, cairocffi.
cad_and_analysis/  tool_c.py is the model (all sizes at the top). analysis_c.py: bars, thread, springs. bars_c.py: flat, curved
                   and tapered bars compared. fea_c.py <part> [use]: finite elements (MU=0.15 for a greased thread).
                   check_*.py: interference in all positions and slots, loading a card, assembly, springs. clear_c.py: clearances.
                   make_files.py: STL, STEP, parts list. drawings_c.py: full-size drawings.
documents/         nums.py collects the numbers, figs.py and feafig.py draw, fa_tex.py, bg_tex.py and deck_tex.py write the PDFs.
web/, slides/        earlier versions of the pages; stills.py makes the assembly pictures, gen_deck.py reads the old slides.
pages/               the four HTML files and the film's pictures. src/gfx.js is the drawing engine (WebGL 2, light maps from Blender, three.js
                     only for loading and matrices), src/model.js the parts and their motion, main.js + story.js the 3D page, viewer*.js the
                     step pages, deck_*.js the slides, film.js the film. "node bundle.mjs 3D|how|asm|deck|film C|D" writes one file each.
                     It needs tool.glb, crate.glb and the light maps from version D's Source/model_3d (VER=C).
video/               video.py holds the scenes and their timing, scene.py the poses; the pictures come from pages/ (film.js) in a browser
                     without a window. mux.py joins the scenes and the voice (say.py, lines.json). pictures/ is the earlier renderer,
                     used for Pictures/.
web/, slides/        earlier versions of the pages; stills.py makes the assembly pictures, gen_deck.py reads the old slides.
The paths at the top of the scripts point to /home/claude/... and to a clone of Sinesi-Service-Task: adjust them.
