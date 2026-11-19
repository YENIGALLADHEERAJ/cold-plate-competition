"""Measure Icepak's 'Device' volumetric-resistance law: duct 2x2x30 mm, block length L, uniform v, symmetric side walls."""
import json, os, sys, time, traceback
from ansys.aedt.core import Icepak
HERE = r"D:\Cold Plate Competition\manifold"
L = float(sys.argv[1]); A = float(sys.argv[2]); V = float(sys.argv[3]); TAG = "rescal_L%g_A%g_V%g" % (L, A, V)
res = {"L_mm": L, "A": A, "V": V}; ipk = None
try:
    ipk = Icepak(project=os.path.join(HERE, TAG + ".aedt"), design="d", version="2025.2", student_version=True, non_graphical=True, new_desktop=True)
    ipk.modeler.model_units = "mm"
    ipk.materials.duplicate_material("Water(@320K)", "water50c")
    dom = ipk.modeler.create_box([0, 0, 0], [2, 2, 30], name="dom", material="water50c")
    blk = ipk.modeler.create_box([0, 0, 10], [2, 2, L], name="blk", material="water50c")
    region = ipk.modeler["Region"]; region.material_name = "water50c"; ipk.modeler.edit_region_dimensions([0] * 6)
    ipk.omeshmodule.EditGlobalMeshRegion(["NAME:Settings", "MeshMethod:=", "MesherHD", "UserSpecifiedSettings:=", True,
        "ComputeGap:=", True, "MaxElementSizeX:=", "0.25mm", "MaxElementSizeY:=", "0.25mm", "MaxElementSizeZ:=", "0.5mm",
        "MinElementsInGap:=", "3", "MinElementsOnEdge:=", "2", "MaxSizeRatio:=", "2", "NoOGrids:=", False,
        "EnableMLM:=", False, "EnforeMLMType:=", "3D", "MaxLevels:=", "0", "BufferLayers:=", "0",
        "UniformMeshParametersType:=", "Average", "StairStepMeshing:=", False,
        "MinGapX:=", "0.1mm", "MinGapY:=", "0.1mm", "MinGapZ:=", "0.1mm", "Objects:=", ["Region"]])
    ipk.assign_device_resistance("blk", boundary_name="r", fluid="water50c", laminar=True,
        linear_loss=["1m_per_sec", "1m_per_sec", "%gm_per_sec" % A], quadratic_loss=[0, 0, 0])
    bb = region.bounding_box
    side = [f.id for f in region.faces if abs(f.center[2] - bb[2]) > 1e-6 and abs(f.center[2] - bb[5]) > 1e-6]
    ipk.assign_symmetry_wall(side, boundary_name="sym")
    def sheet(name, z):
        for o in ("XY", "YX"):
            r_ = ipk.modeler.create_rectangle(o, [0, 0, z], [2, 2], name=name); b_ = r_.bounding_box
            if abs(b_[2] - z) < 1e-6 and abs(b_[5] - z) < 1e-6 and abs(b_[3] - 2) < 1e-6 and abs(b_[4] - 2) < 1e-6: return r_
            r_.delete()
        raise RuntimeError(name)
    sin = sheet("s_in", bb[2]); sout = sheet("s_out", bb[5])
    ipk.assign_velocity_free_opening(sin.name, boundary_name="inlet", temperature="45cel", velocity=["0m_per_sec", "0m_per_sec", "%gm_per_sec" % V])
    ipk.assign_pressure_free_opening(sout.name, boundary_name="outlet", temperature="45cel")
    s = ipk.create_setup("steady"); s.props["Flow Regime"] = "Laminar"; s.props["Include Temperature"] = False
    s.props["Convergence Criteria - Max Iterations"] = 300; s.update()
    res["solved"] = ipk.analyze(setup="steady", cores=4)
    f = os.path.join(HERE, TAG + "_p.fld")
    ipk.post.export_field_file("Pressure", solution="steady : SteadyState", output_file=f,
                               sample_points=[[1, 1, z] for z in (2, 5, 8, 9.5, 25, 28)], export_with_sample_points=True)
    res["p_axis"] = [[float(x) for x in l.split()] for l in open(f) if l[:1] in "-0123456789"]
except Exception:
    res["error"] = traceback.format_exc()[-1500:]
finally:
    json.dump(res, open(os.path.join(HERE, TAG + ".json"), "w"), indent=1, default=str); print(json.dumps(res, default=str)[:1500])
    if ipk is not None:
        try: ipk.release_desktop(close_projects=True, close_desktop=True)
        except Exception: pass
