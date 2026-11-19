"""Bisect why the Icepak region (fluid) is not meshed.  Usage: py region_bisect.py <variant>
  A: air region, default padding        B: water50c region, default padding
  C: water50c region, zero padding      D: water50c, zero padding x/y but 1 mm plenum in z
Each variant: copper base + fin, 1 W source, inlet/outlet on region z faces, generate mesh + 20 iterations.
Writes region_bisect_<variant>.json with the solver cell/face zones parsed from the Fluent transcript."""
import glob, json, os, re, sys, traceback
from ansys.aedt.core import Icepak

var = sys.argv[1]
HERE = r"D:\Cold Plate Competition\icepak"
L = 24.6
res = {"variant": var}
ipk = None
try:
    ipk = Icepak(project=HERE + r"\bisect_%s.aedt" % var, design="b", version="2025.2",
                 student_version=True, non_graphical=True, new_desktop=True)
    ipk.modeler.model_units = "mm"
    base = ipk.modeler.create_box([0, 0, 0], [0.1, 2, L], name="base", material="copper")
    ipk.modeler.create_box([0.05, 2, 0], [0.05, 2, L], name="fin", material="copper")
    region = ipk.modeler["Region"]
    if var in ("B", "C", "D"):
        ipk.materials.duplicate_material("Water(@320K)", "water50c")
        region.material_name = "water50c"
    if var == "C":
        ipk.modeler.edit_region_dimensions([0, 0, 0, 0, 0, 0])
    if var == "D":
        ipk.modeler.edit_region_dimensions([0, 0, 0, 0, 4.065, 4.065])
    bb = region.bounding_box; res["region_bbox"] = bb
    zf = {round(f.center[2], 4): f.id for f in region.faces}
    zin, zout = zf[round(bb[2], 4)], zf[round(bb[5], 4)]
    ipk.assign_velocity_free_opening(zin, boundary_name="inlet", temperature="45cel",
                                     velocity=["0m_per_sec", "0m_per_sec", "0.05m_per_sec"])
    ipk.assign_pressure_free_opening(zout, boundary_name="outlet", temperature="45cel")
    bottom = [f.id for f in base.faces if abs(f.center[1]) < 1e-6][0]
    ipk.assign_source(bottom, "Total Power", "1W", boundary_name="heater")
    ipk.omeshmodule.EditGlobalMeshRegion(["NAME:Settings", "MeshMethod:=", "MesherHD", "UserSpecifiedSettings:=", True,
        "ComputeGap:=", True, "MaxElementSizeX:=", "0.0125mm", "MaxElementSizeY:=", "0.1mm", "MaxElementSizeZ:=", "0.5mm",
        "MinElementsInGap:=", "3", "MinElementsOnEdge:=", "2", "MaxSizeRatio:=", "2", "NoOGrids:=", False,
        "EnableMLM:=", False, "EnforeMLMType:=", "3D", "MaxLevels:=", "0", "BufferLayers:=", "0",
        "UniformMeshParametersType:=", "Average", "StairStepMeshing:=", False,
        "MinGapX:=", "0.04mm", "MinGapY:=", "0.04mm", "MinGapZ:=", "0.04mm"])
    s = ipk.create_setup("steady")
    s.props["Flow Regime"] = "Laminar"; s.props["Include Gravity"] = False
    s.props["Convergence Criteria - Max Iterations"] = 20
    s.update()
    ipk.save_project()
    res["solved"] = ipk.analyze(setup="steady", cores=4)
except Exception:
    res["error"] = traceback.format_exc()[-1500:]
finally:
    outs = glob.glob(HERE + r"\bisect_%s.aedtresults\**\current.uns_out" % var, recursive=True)
    if outs:
        t = open(outs[0], errors="ignore").read()
        res["zones"] = re.findall(r"^\s*\d+ \w+ (?:cells|faces), zone\s+\d+\.$", t, re.M)[:12]
        res["residual_lines"] = re.findall(r"^\s+\d+\s+[\d.]+e[+-]\d+.*$", t, re.M)[-2:]
    json.dump(res, open(HERE + r"\region_bisect_%s.json" % var, "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))
    if ipk is not None:
        try: ipk.release_desktop(close_projects=True, close_desktop=True)
        except Exception: pass
