"""Second mesh probe: apply global mesh settings through the native AEDT call (no PyAEDT wrapper),
then fall back to a local mesh region.  Cell counts are read from batch.log after each GenerateMesh."""
import json, os, re, time, traceback
from ansys.aedt.core import Icepak

L = 24.6
HERE = r"D:\Cold Plate Competition\icepak"
out = {"variants": []}

def native_global(ipk, sx, sy, sz, extra=()):
    args = ["NAME:Settings", "MeshMethod:=", "MesherHD", "UserSpecifiedSettings:=", True, "ComputeGap:=", True,
            "MaxElementSizeX:=", sx, "MaxElementSizeY:=", sy, "MaxElementSizeZ:=", sz,
            "MinElementsInGap:=", "3", "MinElementsOnEdge:=", "2", "MaxSizeRatio:=", "2",
            "NoOGrids:=", False, "EnableMLM:=", False, "EnforeMLMType:=", "3D", "MaxLevels:=", "0",
            "BufferLayers:=", "0", "UniformMeshParametersType:=", "Average", "StairStepMeshing:=", False,
            "MinGapX:=", "0.04mm", "MinGapY:=", "0.04mm", "MinGapZ:=", "0.04mm"] + list(extra)
    ipk.omeshmodule.EditGlobalMeshRegion(args)

def last_count():
    try:
        txt = open(os.path.join(HERE, "batch.log"), errors="ignore").read()
    except Exception:
        return None
    m = re.findall(r"Mesh size \((\d+) volume elements\)", txt)
    return int(m[-1]) if m else None

ipk = None
try:
    ipk = Icepak(project=HERE + r"\mesh_probe2.aedt", design="probe",
                 version="2025.2", student_version=True, non_graphical=True, new_desktop=True)
    ipk.modeler.model_units = "mm"
    ipk.modeler.create_box([0, 0, 0], [0.1, 2, L], name="base", material="copper")
    ipk.modeler.create_box([0.05, 2, 0], [0.05, 2, L], name="fin", material="copper")
    ipk.modeler.edit_region_dimensions([0, 0, 0, 0, 0, 0])
    ipk.materials.duplicate_material("Water(@320K)", "water50c")
    ipk.modeler["Region"].material_name = "water50c"
    ipk.create_setup("steady")
    for name, (sx, sy, sz) in [("x6.25um_y80um_z300um", ("0.00625mm", "0.08mm", "0.3mm")),
                               ("x12.5um_y100um_z500um", ("0.0125mm", "0.1mm", "0.5mm"))]:
        v = {"name": name}
        before = last_count()
        try:
            native_global(ipk, sx, sy, sz)
            v["edit"] = "ok"
        except Exception as e:
            v["edit"] = repr(e)[:300]
        t0 = time.time()
        try:
            v["generate"] = ipk.mesh.generate_mesh("steady")
        except Exception as e:
            v["generate"] = repr(e)[:200]
        v["mesh_s"] = round(time.time() - t0)
        v["cells_reported_if_over_limit"] = last_count() if last_count() != before else "no new over-limit message"
        try:
            f = ipk.export_mesh_stats("steady")
            v["stats"] = open(f).read()[:500] if isinstance(f, str) and os.path.exists(f) else str(f)
        except Exception as e:
            v["stats"] = repr(e)[:200]
        out["variants"].append(v)
        print(json.dumps(v, default=str)[:900], flush=True)
except Exception:
    out["error"] = traceback.format_exc()[-2000:]
finally:
    json.dump(out, open(HERE + r"\mesh_probe2_result.json", "w"), indent=1, default=str)
    if ipk is not None:
        try: ipk.release_desktop(close_projects=True, close_desktop=True)
        except Exception: pass
