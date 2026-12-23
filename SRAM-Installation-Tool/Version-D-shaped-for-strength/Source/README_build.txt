Source of version D. Python 3 with build123d, gmsh, scikit-fem, pypardiso, mmapy, manifold3d, trimesh, matplotlib, opencv, cairocffi.
cad_and_analysis/    tool_d.py is the model (all sizes at the top; the lever's and body's outlines are in outlines.json). analysis_d.py: bars,
                     thread, springs. bars_d.py: bar shapes compared. fea_d.py <part> [use]: finite elements (MU=0.15 for a greased thread,
                     LC=jam for something 4 mm high in the way, LC=open for the grips pulled open). check_*.py: interference in all positions
                     and slots, loading a card, assembly, springs. clear_d.py: clearances. make_files.py: STL, STEP, parts list.
                     drawings_d.py: full-size drawings.
shape_optimization/  topo.py: stress-minimizing topology optimization (density method, MMA). lever_setup.py, body_setup.py: room, loads, runs.
                     make_outlines.py: result -> smooth outlines. thread/: search for the thread's teeth (Bayesian optimization).
documents/           nums.py collects the numbers, figs.py, feafig.py and topofig.py draw, fa_tex.py and bg_tex.py write the PDFs.
model_3d/            tool_D_3D_model.html and the .glb files. geo.py: CAD to triangles with softened edges; tex.py: steel and layer lines;
                     pcb.py: boards from KiCad; boards.py, crate_geo.py, cables.py: the crate; build.py, pack.mjs, bundle.mjs: the page
                     (three.js, npm); export.py: the .glb files with animations.
                     The light in the page is calculated in Blender (bpy) and stored in the model: atlas.py lays out the surfaces,
                     light/bake.py and bake_crate.py calculate (LOOK=bright or LOOK=dark), enc.py cleans and packs. light/hero.py: pictures. VER=C makes version C.
web/, slides/        earlier versions of the pages; stills.py makes the assembly pictures, gen_deck.py reads the old slides.
pages/               the four HTML files and the film's pictures. src/gfx.js is the drawing engine (WebGL 2, light maps from Blender, three.js
                     only for loading and matrices), src/model.js the parts and their motion, main.js + story.js the 3D page, viewer*.js the
                     step pages, deck_*.js the slides, film.js the film. "node bundle.mjs 3D|how|asm|deck|film C|D" writes one file each.
                     It needs tool.glb, crate.glb and the light maps from model_3d.
video/               video.py holds the scenes and their timing, scene.py the poses; the pictures come from pages/ (film.js) in a browser
                     without a window. mux.py joins the scenes and the voice (say.py, lines.json). pictures/ is the earlier renderer,
                     used for Pictures/.
web/, slides/        earlier versions of the pages; stills.py makes the assembly pictures, gen_deck.py reads the old slides.
The paths in the scripts point to /home/claude/... and to a clone of Sinesi-Service-Task: adjust them.
