"""Reopen a solved OSF cell and sample velocity/temperature at diagnostic points."""
import json, os, sys, traceback
from ansys.aedt.core import Icepak
CASE = sys.argv[1] if len(sys.argv) > 1 else "osf1"
HERE = r"D:\Cold Plate Competition\icepak"
out = {}
ipk = None
try:
    ipk = Icepak(project=HERE + r"\osf_%s.aedt" % CASE, design="cell", version="2025.2",
                 student_version=True, non_graphical=True, new_desktop=True)
    out["objects"] = {n: [round(v, 4) for v in ipk.modeler[n].bounding_box] for n in ipk.modeler.object_names}
    out["solid_volume"] = {n: ipk.modeler[n].volume for n in ipk.modeler.solid_names}
    # odd row 1 spans z 1.1..2.1 (Ls=1, ry=0.1): fin at x 0.05..0.15 ; gaps at x 0..0.05 and 0.15..0.2
    pts = [[0.10, 3.0, 1.6], [0.025, 3.0, 1.6], [0.175, 3.0, 1.6],      # odd row: inside fin, gap, gap
           [0.10, 3.0, 0.5], [0.025, 3.0, 0.5],                         # even row 0: gap centre, inside half fin
           [0.10, 3.0, 1.05], [0.05, 3.0, 1.05]]                        # row gap between rows 0 and 1
    f = os.path.join(HERE, "osf_%s_probe.fld" % CASE)
    ipk.post.export_field_file("Speed", solution="steady : SteadyState", output_file=f, sample_points=pts)
    out["probe"] = [l.strip() for l in open(f) if l[:1] in "-0123456789"]
except Exception:
    out["error"] = traceback.format_exc()[-1500:]
finally:
    print(json.dumps(out, indent=1, default=str)[:4000])
    if ipk is not None:
        try: ipk.release_desktop(close_projects=True, close_desktop=True)
        except Exception: pass
