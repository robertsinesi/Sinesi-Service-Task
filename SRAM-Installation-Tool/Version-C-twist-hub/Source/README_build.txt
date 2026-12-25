Source of version C. Python 3 with build123d, gmsh, scikit-fem, pypardiso, manifold3d, matplotlib, opencv, cairocffi, ezdxf.
cad_and_analysis/  tool_c.py is the model (all sizes at the top; the rounded corners are marked RND). analysis_c.py: bars, thread, springs.
                   bars_c.py: flat, curved and tapered bars compared. slant.py: the straight taper against the best curve, and errors made
                   while grinding. fea_c.py <part> [use]: finite elements (MU=0.15 for a greased thread, LC=in|out|open|side|jam for other
                   loads, HMIN, RB, HS for the mesh at the peaks); r.sh prints the peaks; fe_runs.sh holds the runs of the force analysis.
                   check_*.py: interference in all positions and slots, the lever's stroke, loading a card, assembly, springs.
                   clear_c.py: clearances. make_files.py: STL, STEP, parts list. drawings_c.py: full-size drawings and the foot rail's
                   flat pattern (DXF).
documents/         nums.py collects the numbers, figs.py and feafig.py draw, fa_tex.py and bg_tex.py write the PDFs.
model_3d/          the detailed 3D model: geo.py (CAD to triangles, VER=C), tex.py and tex_hi.py (surfaces), pcb.py, boards.py, crate_geo.py,
                   cables.py (cards and crate), atlas.py (light map layout), build.py, pack.mjs and export.py (.glb files). light/: Blender
                   scripts that calculate the light (bake.py C 2048 128, bake_crate.py 2560 96, enc.py) and the studio scene.
pages/             the four HTML files and the pictures of the film. src/gfx.js is the drawing engine (WebGL 2, light maps from Blender,
                   three.js only for loading and matrices), src/model.js the parts and their motion, main.js + story.js the 3D page,
                   viewer*.js the step pages, deck_*.js the slides, film.js the film. "node bundle.mjs 3D|how|asm|deck|film C" writes one
                   file each. meta_c.py: constants from the model. stills.py: the assembly pictures. pdfdeck.py: the slides as a PDF.
video/             video.py holds the scenes and their timing, scene.py the poses; the pictures come from pages/ (film.js) in a browser
                   without a window. run.sh renders, mux.py joins the scenes and the voice (say.py, lines.json). pics.py: Pictures/.
The paths at the top of the scripts point to /home/claude/... and to a clone of Sinesi-Service-Task: adjust them.
