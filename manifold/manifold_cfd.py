"""3-D manifold CFD (Icepak, flow only): real manifold/flange/gasket/fitting-thread geometry from Assembly.stp,
fin array + canopy as calibrated porous (loss-curve) blocks.  Checks the x flow distribution and the manifold dP.
Usage: py manifold_cfd.py <tag> <y_entry_slope_Pa_per_mps> [turb|lam]"""
import json, os, sys, time, traceback
import numpy as np
from ansys.aedt.core import Icepak
HERE = r"D:\Cold Plate Competition\manifold"
TAG = sys.argv[1] if len(sys.argv) > 1 else "mf_canopy"
KY = float(sys.argv[2]) if len(sys.argv) > 2 else 11000.0
REG = sys.argv[3] if len(sys.argv) > 3 else "turb"
Q = 2.25e-3 / 60; R_BORE = 2.794
S_AX = 1.349e6                       # axial fin-channel loss per length per superficial velocity [Pa s/m2] (Icepak slice calibration)
res = {"tag": TAG, "ky": KY, "regime": REG}; ipk = None
try:
    t0 = time.time()
    ipk = Icepak(project=os.path.join(HERE, TAG + ".aedt"), design="manifold", version="2025.2",
                 student_version=True, non_graphical=True, new_desktop=True)
    ipk.modeler.model_units = "mm"
    names = {m.lower(): m for m in ipk.materials.mat_names_aedt}
    plastic = next((names[m] for m in ("polycarbonate", "abs_plastic", "fr4_epoxy") if m in names), "FR4_epoxy")
    for k in ("flange", "manifold", "gasket", "fitting1", "fitting2"):
        ipk.modeler.import_3d_cad(os.path.join(HERE, k + ".step"))
    solids = [o for o in ipk.modeler.solid_objects]
    for o in solids: o.material_name = plastic
    res["imported"] = [o.name for o in solids]
    water = ipk.materials.duplicate_material("Water(@320K)", "water50c")
    X0, X1 = -27.07, 27.07
    blocks = {"hbm_p": (15.07, 26.07), "hbm_n": (-26.07, -15.07), "gas_p": (1.5, 15.07), "gas_n": (-15.07, -1.5), "slot": (-1.5, 1.5)}
    objs = {}
    for n, (z0, z1) in blocks.items():
        objs[n] = ipk.modeler.create_box([X0, 7.5, z0], [X1 - X0, 2.0, z1 - z0], name=n, material="water50c")
    region = ipk.modeler["Region"]; region.material_name = "water50c"
    ipk.modeler.edit_region_dimensions([0, 0, 0, 0, 0, 0])
    res["region_bbox"] = region.bounding_box
    for n, (z0, z1) in blocks.items():
        L = (z1 - z0) * 1e-3
        ky = KY if n.startswith("hbm") else (500.0 if n == "slot" else 1e7)
        ipk.assign_resistance(n, boundary_name="res_" + n, fluid="water50c", laminar=True, loss_type="Loss Curve",
                              loss_curves_x=[[0, 1], [0, 1e8]], loss_curves_y=[[0, 1], [0, ky]],
                              loss_curves_z=[[0, 1], [0, S_AX * L]], loss_curve_flow_unit="m_per_sec",
                              loss_curve_pressure_unit="n_per_meter_sq")
    def circle(name, x, z):
        for orient in ("XZ", "ZX", "Y"):
            try:
                c = ipk.modeler.create_circle(orient, [x, 29.5, z], R_BORE, name=name)
            except Exception:
                continue
            bb = c.bounding_box
            if abs(bb[1] - 29.5) < 1e-6 and abs(bb[4] - 29.5) < 1e-6: return c
            c.delete()
        raise RuntimeError("circle " + name)
    cin = circle("in_disk", -34.575, 0.0); cout = circle("out_disk", 0.0, 0.0)
    v = Q / (np.pi * (R_BORE * 1e-3) ** 2); res["v_in"] = v
    ipk.assign_velocity_free_opening(cin.name, boundary_name="inlet", temperature="45cel", velocity=["0m_per_sec", "-%gm_per_sec" % v, "0m_per_sec"])
    ipk.assign_pressure_free_opening(cout.name, boundary_name="outlet", temperature="45cel")
    ipk.omeshmodule.EditGlobalMeshRegion(["NAME:Settings", "MeshMethod:=", "MesherHD", "UserSpecifiedSettings:=", True,
        "ComputeGap:=", True, "MaxElementSizeX:=", "0.5mm", "MaxElementSizeY:=", "0.5mm", "MaxElementSizeZ:=", "0.5mm",
        "MinElementsInGap:=", "3", "MinElementsOnEdge:=", "2", "MaxSizeRatio:=", "2", "NoOGrids:=", False,
        "EnableMLM:=", False, "EnforeMLMType:=", "3D", "MaxLevels:=", "0", "BufferLayers:=", "0",
        "UniformMeshParametersType:=", "Average", "StairStepMeshing:=", False,
        "MinGapX:=", "0.25mm", "MinGapY:=", "0.25mm", "MinGapZ:=", "0.25mm", "Objects:=", ["Region"]])
    s = ipk.create_setup("steady")
    s.props["Flow Regime"] = "Turbulent" if REG == "turb" else "Laminar"
    s.props["Include Temperature"] = False; s.props["Include Gravity"] = False
    s.props["Convergence Criteria - Max Iterations"] = 800; s.props["Convergence Criteria - Flow"] = "1e-4"
    s.update()
    res["setup"] = {k: s.props[k] for k in s.props if "Regime" in k or "Turb" in k and "Model" in k}
    ipk.save_project()
    res["solved"] = ipk.analyze(setup="steady", cores=4)
    ipk.save_project()
    post = ipk.post
    for b in ("inlet", "outlet"):
        try: res["p_" + b] = post.evaluate_boundary_quantity(b, "Pressure")
        except Exception as e: res["p_%s_error" % b] = repr(e)[:150]
    # downward velocity into the fin tops (y = 9.45, inside the HBM porous blocks): per 2-mm column x, per z
    xs = [round(-26.08 + 1 + 2 * k, 2) for k in range(13)] + [round(0.07 + 1 + 2 * k, 2) for k in range(13)]
    zs = [15.5 + k for k in range(11)]
    pts = [[x, 9.45, sg * z] for x in xs for sg in (1, -1) for z in zs]
    plen = [[x, 19.0, z] for x in (-38.0, -30.0, -20.0, -10.0, 0.0, 10.0, 20.0, 26.0) for z in (8.0, 20.0)]
    def export(q, p, tag):
        f = os.path.join(HERE, "%s_%s.fld" % (TAG, tag))
        try:
            post.export_field_file(q, solution="steady : SteadyState", output_file=f, sample_points=p, export_with_sample_points=True)
            return [[float(x) for x in l.split()] for l in open(f) if l[:1] in "-0123456789"]
        except Exception as e: return repr(e)[:200]
    res["vel_fintop"] = export("Velocity", pts, "vel")
    res["p_plenum"] = export("Pressure", plen, "pplen")
    res["p_fintop"] = export("Pressure", [[x, 9.6, 20.0] for x in xs] + [[x, 9.45, 0.0] for x in xs], "pfin")
    res["elapsed_s"] = round(time.time() - t0)
except Exception:
    res["error"] = traceback.format_exc()[-2500:]
finally:
    json.dump(res, open(os.path.join(HERE, TAG + "_result.json"), "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in res.items() if k not in ("vel_fintop", "p_plenum", "p_fintop")}, indent=1, default=str)[:3000])
    if ipk is not None:
        try: ipk.release_desktop(close_projects=True, close_desktop=True)
        except Exception: pass
