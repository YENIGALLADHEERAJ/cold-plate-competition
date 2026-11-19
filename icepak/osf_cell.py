"""Icepak unit cell: straight fins vs offset-strip fins (OSF), same length, same flow per unit width.

Cell (mm): x 0..0.2 (one pitch; symmetry planes at x=0 and x=0.2 = fin centres of even rows / gap centres of odd rows)
           y 0..2 copper base (heat flux into y=0), 2..4 fins, top y=4 adiabatic (gasket)
           z: 1 mm inlet plenum, N rows of strips (length Ls, row gap ry), 1 mm outlet plenum
Fins 0.1 thick, gaps 0.1.  Even rows: half fins at x 0..0.05 and 0.15..0.2; odd rows: fin at x 0.05..0.15.
Flow per 0.2 mm width = 0.347 m/s x (0.1 x 2 mm) = 6.94e-8 m3/s (baseline straight-channel flow).
Usage: py osf_cell.py straight|osf1|osf05
"""
import json, sys, time, traceback
from ansys.aedt.core import Icepak

CASE = sys.argv[1] if len(sys.argv) > 1 else "straight"
LZ_ARG = float(sys.argv[2]) if len(sys.argv) > 2 else 8.8
DZ_ARG = sys.argv[3] if len(sys.argv) > 3 else "0.1"
TAG = CASE + ("" if len(sys.argv) <= 2 else "_L%g_dz%s" % (LZ_ARG, DZ_ARG))
HERE = r"D:\Cold Plate Competition\icepak"
T_IN, Q_FLUX = 45.0, 4e5
W, LZ = 0.2, LZ_ARG                  # cell width, finned length (mm)
Q_W = 6.94e-8                        # m3/s through the cell
cfg = {"straight": None, "osf1": (1.0, 0.1), "osf05": (0.5, 0.1)}[CASE]
res = {"case": CASE, "tag": TAG, "Ls_ry": cfg, "LZ": LZ, "dz": DZ_ARG}
ipk = None
try:
    t0 = time.time()
    ipk = Icepak(project=HERE + r"\osf_%s.aedt" % TAG, design="cell", version="2025.2",
                 student_version=True, non_graphical=True, new_desktop=True)
    ipk.modeler.model_units = "mm"
    base = ipk.modeler.create_box([0, 0, 0], [W, 2, LZ], name="base", material="copper")
    fins = []
    if cfg is None:
        fins.append(ipk.modeler.create_box([0, 2, 0], [0.05, 2, LZ], name="f_a", material="copper"))
        fins.append(ipk.modeler.create_box([0.15, 2, 0], [0.05, 2, LZ], name="f_b", material="copper"))
    else:
        Ls, ry = cfg
        z, row = 0.0, 0
        while z < LZ - 1e-9:
            L = min(Ls, LZ - z)
            if row % 2 == 0:
                fins.append(ipk.modeler.create_box([0, 2, z], [0.05, 2, L], name="f%d_a" % row, material="copper"))
                fins.append(ipk.modeler.create_box([0.15, 2, z], [0.05, 2, L], name="f%d_b" % row, material="copper"))
            else:
                fins.append(ipk.modeler.create_box([0.05, 2, z], [0.1, 2, L], name="f%d" % row, material="copper"))
            z += Ls + ry; row += 1
        res["rows"] = row
    # fins and base as one conducting solid (unite keeps the strips attached to the base)
    try:
        ipk.modeler.unite([base.name] + [f.name for f in fins])
    except Exception as e:
        res["unite_note"] = repr(e)[:150]
    region = ipk.modeler["Region"]
    ipk.materials.duplicate_material("Water(@320K)", "water50c")
    region.material_name = "water50c"
    pad = 100.0 * 1.0 / LZ                                       # 1 mm plenum each end, in %
    ipk.modeler.edit_region_dimensions([0, 0, 0, 0, pad, pad])
    bb = region.bounding_box; res["region_bbox"] = bb
    def faces(axis, val):
        return [f.id for f in region.faces if abs(f.center[axis] - val) < 1e-6]
    ipk.assign_symmetry_wall(faces(0, bb[0]) + faces(0, bb[3]), boundary_name="sym")
    ipk.assign_stationary_wall_with_heat_flux(faces(1, bb[4])[0], name="gasket", heat_flux="0irrad_W_per_m2")
    v_face = Q_W / (W * 1e-3 * 4e-3)
    ipk.assign_velocity_free_opening(faces(2, bb[2])[0], boundary_name="inlet", temperature="%gcel" % T_IN,
                                     velocity=["0m_per_sec", "0m_per_sec", "%gm_per_sec" % v_face])
    ipk.assign_pressure_free_opening(faces(2, bb[5])[0], boundary_name="outlet", temperature="%gcel" % T_IN)
    solid = ipk.modeler[base.name]
    bottom = [f.id for f in solid.faces if abs(f.center[1]) < 1e-6 and f.area > 0.5 * W * LZ][0]
    Q_W_heat = Q_FLUX * W * 1e-3 * LZ * 1e-3
    ipk.assign_source(bottom, "Total Power", "%.6gW" % Q_W_heat, boundary_name="heater")
    res["heat_W"] = Q_W_heat
    ipk.omeshmodule.EditGlobalMeshRegion(["NAME:Settings", "MeshMethod:=", "MesherHD", "UserSpecifiedSettings:=", True,
        "ComputeGap:=", True, "MaxElementSizeX:=", "0.00625mm", "MaxElementSizeY:=", "0.08mm", "MaxElementSizeZ:=", DZ_ARG + "mm",
        "MinElementsInGap:=", "3", "MinElementsOnEdge:=", "2", "MaxSizeRatio:=", "2", "NoOGrids:=", False,
        "EnableMLM:=", False, "EnforeMLMType:=", "3D", "MaxLevels:=", "0", "BufferLayers:=", "0",
        "UniformMeshParametersType:=", "Average", "StairStepMeshing:=", False,
        "MinGapX:=", "0.04mm", "MinGapY:=", "0.04mm", "MinGapZ:=", "0.04mm", "Objects:=", ["Region"]])
    s = ipk.create_setup("steady")
    s.props["Flow Regime"] = "Laminar"; s.props["Include Gravity"] = False
    s.props["Convergence Criteria - Max Iterations"] = 1000
    s.props["Convergence Criteria - Flow"] = "1e-4"
    s.update()
    ipk.save_project()
    res["solved"] = ipk.analyze(setup="steady", cores=4)
    post = ipk.post
    for b, q in (("inlet", "Pressure"), ("outlet", "Pressure"), ("heater", "Temperature")):
        try:
            res[b + "_" + q] = post.evaluate_boundary_quantity(b, q)
        except Exception as e:
            res[b + "_" + q + "_error"] = repr(e)[:150]
    res["elapsed_s"] = round(time.time() - t0)
except Exception:
    res["error"] = traceback.format_exc()[-2000:]
finally:
    json.dump(res, open(HERE + r"\osf_%s_result.json" % TAG, "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in res.items() if k != "region_bbox"}, default=str)[:1500])
    if ipk is not None:
        try: ipk.release_desktop(close_projects=True, close_desktop=True)
        except Exception: pass

