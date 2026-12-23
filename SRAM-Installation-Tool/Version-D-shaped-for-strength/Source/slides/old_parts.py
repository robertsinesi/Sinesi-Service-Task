import sys; sys.path.insert(0, "/home/claude/c_taper_backup")
import tool_d as T; from build123d import export_brep
export_brep(T.PARTS["Lever with twist hub"]["s"], "/home/claude/web/deck/old_lever.brep"); export_brep(T.PARTS["Body with fixed grip"]["s"], "/home/claude/web/deck/old_body.brep"); print(T.BETA_S)
