"""Parts table of the assembly page (short descriptions). Numbers that the model sets are read from the model (sram_tool) so the page cannot drift from it.
page_bom(LIM) -> [(kind, name, description, quantity, model-part prefix (for the colour), versions: "" both, "A", "B")]"""
import os, sys, io, contextlib


def page_bom(LIM):
    root = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
    os.environ["SRAM_VARIANT"] = "limiter" if LIM else "plain"; os.environ.setdefault("SRAM_THREADS", "0")
    sys.path.insert(0, root); cwd = os.getcwd(); os.chdir(root)
    with contextlib.redirect_stdout(io.StringIO()):
        import sram_tool as st
    os.chdir(cwd)
    rail_len = st.RAIL_Z1 - st.RAIL_Z0
    f_open, f_closed = st.rs_force(1), st.rs_force(0)
    hand_c, hand_o = (st.rs_force(s) * abs(st.rs_geometry(s)["T"][0] - st.PIV[0]) / abs(st.HAND_X - st.PIV[0]) for s in (0.0, 1.0))   # spring torque about the pivot / hand arm
    B = [
     ("print", "Frame with fixed grip", "One piece: base, tower (rail seat, slider tunnel and the guide channel over the slider), the two ears for the pivot pin, the fixed (lower) grip with the finger loop under it and the return spring's guide pin, the deep stop at the front", 1, "Frame +", ""),
     ("print", "Lever with moving grip", "Short arm into the slider's fork, long arm out to the moving (upper) grip with the thumb loop; pocket under the grip for the stop washer", 1, "Lever +", "A"),
     ("print", "Lever", "Short arm into the slider's fork; a bar runs back inside the moving grip (hole for the guide pin, pocket for the limiter spring's lower end)", 1, "Lever (", "B"),
     ("print", "Moving grip with thumb loop", "Hangs on the pivot pin by two hinge plates outside the ears; the guide pin in its arc slots stops it at rest and at the full give; the limiter spring stands in a bore behind the thumb loop, the preload set screw on top", 1, "Moving grip", "B"),
     ("print", "Slider", f"Runs {st.S_TRAV:g} mm along the tool in the tower's tunnel; fork for the lever's short arm; slot slanted {st.math.degrees(st.WEDGE):.0f} degrees for the drive pin", 1, "Slider", ""),
     ("print", "Carriage block", "Riser bolted to the rail carriage, front part on the jaw (two M4 inserts); press-fit hole on top for the drive pin", 1, "Carriage block", ""),
     ("print", "Latch slide", "Tongue under the card, tooth that stops the tool at the board edge (sets where the card lines up), ear for the rod", 1, "Latch slide", ""),
     ("print", "Latch guide", "One piece, glued under the front jaw", 1, "Latch guide", ""),
     ("print", "Latch pull knob", "2.1 mm x 6 mm blind hole for the rod, edges rounded 1 mm", 1, "Latch pull knob", ""),
     ("print", "Spring seat", "Solid disc 9.2 x 2 mm between the limiter spring and the set screw", 1, "Spring seat", "B"),
     ("esd", "Push pads", "One piece, glued under the front jaw", 1, "Push pads", ""),
     ("esd", "Anvil pads", "Glued onto the back jaw", 2, "Anvil pad", ""),
     ("esd", "Foot rail shoe", "Glued under the foot rail's flange: the only part of the foot rail that can touch the board", 1, "Foot rail shoe", ""),
     ("bar", "Back jaw", "3/16 x 1 in 304 bar, 156.5 mm, 3 countersunk holes, 2 tapped M3 holes", 1, "Back jaw", ""),
     ("bar", "Front jaw", f"3/16 x 1 in 304 bar, 130.5 mm, {st.NJ} countersunk holes; nothing milled", 1, "Front jaw", ""),
     ("bar", "Foot rail", "1/16 in (1.59 mm) 4130 steel sheet (normalized), cut and filed, one partial bend, 2 holes; cold-blued or oiled", 1, "Foot rail", ""),
     ("bar", "Far hook", "Machined (CNC or wire EDM) 304 stainless, silver-brazed to the tip of the front jaw", 1, "Far hook", ""),
     ("buy", "Linear rail MGN9", f"Unbranded MGN9 rail, bought 200 mm long with its MGN9H block; cut to {rail_len:.0f} mm with an abrasive cut-off wheel. Keep the offcut: the block goes from it onto the rail", 1, "Linear rail", ""),
     ("buy", "Carriage MGN9H", "Kept on the offcut while the rail is cut and screwed on, then slid across from the offcut, held end to end against the rail's top end (so no ball falls out)", 1, "Rail carriage", ""),
     ("buy", "Latch rod", "2 mm 304 stainless rod, 71 mm: 6 mm epoxied into the knob, 6 mm into the latch slide's ear", 1, "Latch rod", ""),
     ("buy", "Latch spring", f"Acxess Spring PC015-125-18000-MW (music wire): {st.LS_OD} mm outside diameter, {st.LS_WIRE} mm wire, {st.LS_FREE} mm free, {st.LS_RATE} N/mm; on the guide's 1.6 mm printed pin", 1, "Latch spring", ""),
     ("buy", "Return spring", f"Acxess Spring PC030-375-8500-SST (302 stainless): {st.RS_OD} mm outside diameter, {st.RS_WIRE} mm wire, {st.RS_FREE} mm free, {st.RS_RATE} N/mm; "
      f"stands between the ears, on a guide pin on the fixed grip, and pushes the lever's arm up {abs(st.RS_X - st.PIV[0]):g} mm behind the pivot: it opens the jaw by itself ({f_closed:.1f} N closed, {f_open:.1f} N open; about {hand_c:.1f} and {hand_o:.1f} N at the hand)", 1, "Return spring,", ""),
     ("buy", "Limiter spring", f"Acxess Spring PC038-375-12800-MW-1560 (music wire): {st.GL_OD:.2f} mm outside diameter, {st.GL_WIRE:.2f} mm wire, {st.GL_FREE} mm free, {st.GL_RATE} N/mm; the set screw above it sets the preload so the grip gives at {st.F_SET:.0f} N on the card", 1, "Limiter spring", "B"),
     ("buy", "Guide pin", "ISO 8734 dowel pin 4 x 24, pressed into the lever bar, in the arc slots of the moving grip", 1, "Grip guide", "B"),
     ("buy", "Pivot pin", f"ISO 8734 dowel pin 5 x {st.PIV_LEN}, pressed into the two frame ears, turns in the lever" + (" and the grip's hinge plates" if LIM else ""), 1, "Lever pivot", ""),
     ("buy", "Slider pin", f"ISO 8734 dowel pin 4 x {st.SPIN_LEN:g}, pressed into the slider's fork, through the short slot in the lever's short arm", 1, "Slider pin", ""),
     ("buy", "Drive pin", f"ISO 8734 dowel pin {st.TP_D:g} x {st.TP_LEN:g}, pressed into the riser through the bearing", 1, "Drive pin (", ""),
     ("buy", "Drive pin bearing", f"Miniature ball bearing MR105ZZ ({st.RB_ID:g} x {st.RB_OD:g} x {st.RB_W:g} mm) on the drive pin: it rolls in the slider's slot", 1, "Drive pin bearing", ""),
     ("hw", "M5 washer, DIN 433 (5.3 x 9 x 1)", "Under the drive pin's bearing, on the riser", 1, "Drive pin washer", ""),
     ("hw", "M4 x 30 flat-head screw", "Clamp screw into the nut in the tower", 1, "M4 flat-head", ""),
     ("hw", "M4 x 18 flat-head screw", "Clamp screws through back jaw and frame", 2, "M4 flat-head", ""),
     ("hw", "M4 x 16 set screw (ISO 4026, flat point)", "Grip stop, adjustable: up from below through the key hole into the insert; its tip is where the moving grip lands", 1, "Travel stop", "A"),
     ("hw", "M3 washer (3.2 x 7 x 0.5)", "Glued flush into the pocket under the moving grip, where the grip-stop screw lands", 1, "Stop washer", "A"),
     ("hw", f"M3 x {getattr(st, 'SS_LEN', 10)} set screw (ISO 4026, flat point)", "Limiter preload, on the spring seat; 1.5 mm hex key from above", 1, "Limiter preload", "B"),
     ("hw", "M4 x 12 flat-head screw", "Front jaw to carriage block", st.NJ, "Jaw screws", ""),
     ("hw", "M4 nut", "Two on the clamp screws, one in the tower slot (ISO 4032)", 3, "M4 nuts", ""),
     ("hw", "M4 x 8.1 threaded insert (heat-set)", f"{st.NJ} in the underside of the carriage block", st.NJ, "M4 threaded inserts, jaw", ""),
     ("hw", "M4 x 8.1 threaded insert (heat-set)", "In the top of the stop boss on the fixed grip, for the grip-stop set screw", 1, "M4 threaded insert, stop", "A"),
     ("hw", "M3 x 8 cap screw", "Rail to tower", 2, "M3 x 8", ""),
     ("hw", "M3 x 8 button-head screw", "Foot rail: through the tab and a washer into the tapped edge of the back jaw", 2, "M3 button-head", ""),
     ("hw", "M3 washer (3.2 x 7 x 0.5)", "Spacer between the foot rail's tab and the back jaw's edge", 2, "M3 washers, foot rail", ""),
     ("hw", f"M3 x {st.CAR_LEN} cap screw", "Carriage block to carriage, through the riser (hex key through the block's tunnels)", 4, f"M3 x {st.CAR_LEN}", ""),
     ("hw", "M3 x 5.7 threaded insert (heat-set)", "Two in the front of the tower, for the rail", 2, "M3 threaded inserts, rail", ""),
     ("hw", "M3 x 5.7 threaded insert (heat-set)", "In the top of the moving grip behind the thumb loop, for the preload set screw", 1, "M3 threaded insert, limiter", "B"),
    ]
    return [b for b in B if b[5] in ("", "B" if LIM else "A")]
