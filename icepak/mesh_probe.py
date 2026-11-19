"""Find Icepak global-mesh settings that keep the straight-channel unit cell under the Student mesh limit.
Builds the geometry once, then tries several global-mesh variants and reports the cell count of each."""
import json, re, time, traceback
from ansys.aedt.core import Icepak

L = 24.6
out = {"variants": []}
ipk = None
BASE = {"MaxElementSizeX": "0.00625mm", "MaxElementSizeY": "0.08mm", "MaxElementSizeZ": "0.3mm",
        "MinElementsInGap": "3", "MinGapX": "0.04mm", "MinGapY": "0.04mm", "MinGapZ": "0.04mm"}
VARIANTS = [
    ("base", {}),
    ("noMLM", {"EnableMLM": False}),
    ("noMLM_ratio20", {"EnableMLM": False, "MaxSizeRatio": "20"}),
    ("noMLM_noProx", {"EnableMLM": False, "MaxSizeRatio": "20", "ProximitySizeFunction": False, "CurvatureSizeFunction": False}),
    ("classic", {"EnableMLM": False, "MaxSizeRatio": "20", "ProximitySizeFunction": False, "CurvatureSizeFunction": False, "MeshMethod": "Classic"}),
]
try:
    ipk = Icepak(project=r"D:\Cold Plate Competition\icepak\mesh_probe.aedt", design="probe",
                 version="2025.2", student_version=True, non_graphical=True, new_desktop=True)
    ipk.modeler.model_units = "mm"
    ipk.modeler.create_box([0, 0, 0], [0.1, 2, L], name="base", material="copper")
    ipk.modeler.create_box([0.05, 2, 0], [0.05, 2, L], name="fin", material="copper")
    ipk.modeler.edit_region_dimensions([0, 0, 0, 0, 0, 0])
    ipk.materials.duplicate_material("Water(@320K)", "water50c")
    ipk.modeler["Region"].material_name = "water50c"
    ipk.create_setup("steady")
    gm = ipk.mesh.global_mesh_region
    gm.manual_settings = True
    for name, extra in VARIANTS:
        v = {"name": name}
        try:
            for k, val in {**BASE, **extra}.items():
                gm.settings[k] = val
            v["update"] = gm.update()
            t0 = time.time()
            v["generate"] = ipk.mesh.generate_mesh("steady")
            v["mesh_s"] = round(time.time() - t0)
            f = ipk.export_mesh_stats("steady")
            txt = open(f).read() if f and isinstance(f, str) else ""
            m = re.findall(r"(?i)(total|cells|elements)[^\n]*?(\d[\d,]*)", txt)
            v["stats_head"] = txt[:600]
        except Exception as e:
            v["error"] = repr(e)[:400]
        out["variants"].append(v)
        print(json.dumps(v, default=str)[:900], flush=True)
except Exception:
    out["error"] = traceback.format_exc()[-2500:]
finally:
    json.dump(out, open(r"D:\Cold Plate Competition\icepak\mesh_probe_result.json", "w"), indent=1, default=str)
    if ipk is not None:
        try: ipk.release_desktop(close_projects=True, close_desktop=True)
        except Exception: pass
