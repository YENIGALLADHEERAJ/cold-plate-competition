"""Icepak manifold slice: one half-pitch (half gap + half fin, symmetry both sides in x), half length (symmetry at z=0).

Assembly-style coordinates (mm): x across fins (0..0.1), y vertical, z along fins (0 = plate centre line).
  base copper      y 5.5..7.5,  z 0..26.6
  half fin copper  x 0.05..0.1, y 7.5..9.5, z 0..26.075
  sealed zone      solid plastic y 9.5..17.5, z 1.5..15.1   (gasket + manifold block on the fin tops)
  plenum divider   solid plastic y 17.5..20.5, z 1.5..13.17
  end wall         solid plastic y 7.5..20.5,  z 26.075..26.6
  central slot     fluid z 0..1.5, y 9.5..20.5  -> opening on top (y=20.5)
  open HBM zone    fluid above fins z 15.1..26.075, y 9.5..17.5, plenum strip z 13.17..26.075, y 17.5..20.5 -> opening on top
Heat: GPU band 70.9 W/cm2 over z 0..15.0, HBM band 38.2 W/cm2 over z 15.0..25.08 (column averages of the power map).
Flow per slice = 0.347 m/s x (0.05 x 2 mm gap) = 3.47e-8 m3/s.
Usage: py slice.py side_in|center_in
"""
import json, sys, time, traceback
from ansys.aedt.core import Icepak

DIRN = sys.argv[1] if len(sys.argv) > 1 else "side_in"
ROOF = float(sys.argv[2]) if len(sys.argv) > 2 else 0.0          # roof over the gap from z=15.1 to ROOF (mm); 0 = none
SLOTS = [float(v) for v in sys.argv[3].split(",")] if len(sys.argv) > 3 else None   # "w,s": slotted roof strips w with slots s (mm)
TAGR = DIRN + ("" if ROOF <= 15.1 else "_roof%g" % ROOF) + ("" if not SLOTS else "_slot%gx%g" % tuple(SLOTS))
HERE = r"D:\Cold Plate Competition\icepak"
T_IN = 45.0
Q_SLICE = 0.347 * 0.05e-3 * 2e-3
W = 0.1                      # slice width (mm)
Z_END, Z_WALL = 26.075, 26.6
res = {"direction": DIRN, "roof_end": ROOF}
ipk = None

def rect_top(name, z0, z1, y):
    """Sheet on the plane y=const spanning x 0..W, z z0..z1 (checks orientation)."""
    for orient, origin, sizes in (("XZ", [0, y, z0], [W, z1 - z0]), ("XZ", [0, y, z0], [z1 - z0, W]),
                                  ("ZX", [0, y, z0], [z1 - z0, W]), ("ZX", [0, y, z0], [W, z1 - z0])):
        r = ipk.modeler.create_rectangle(orient, origin, sizes, name=name)
        bb = r.bounding_box
        if abs(bb[0]) < 1e-6 and abs(bb[3] - W) < 1e-6 and abs(bb[2] - z0) < 1e-6 and abs(bb[5] - z1) < 1e-6 \
                and abs(bb[1] - y) < 1e-6 and abs(bb[4] - y) < 1e-6:
            return r
        r.delete()
    raise RuntimeError("could not orient sheet " + name)

try:
    t0 = time.time()
    ipk = Icepak(project=HERE + r"\slice_%s.aedt" % TAGR, design="slice", version="2025.2",
                 student_version=True, non_graphical=True, new_desktop=True)
    ipk.modeler.model_units = "mm"
    plastic = next((m for m in ("Polycarbonate", "ABS_plastic", "Teflon (tm)", "FR4_epoxy")
                    if m in ipk.materials.mat_names_aedt or m.lower() in [x.lower() for x in ipk.materials.mat_names_aedt]), "FR4_epoxy")
    res["plastic"] = plastic
    b1 = ipk.modeler.create_box([0, 5.5, 0], [W, 2, 15.0], name="base_gpu", material="copper")
    b2 = ipk.modeler.create_box([0, 5.5, 15.0], [W, 2, 10.08], name="base_hbm", material="copper")
    b3 = ipk.modeler.create_box([0, 5.5, 25.08], [W, 2, Z_WALL - 25.08], name="base_end", material="copper")
    ipk.modeler.create_box([0.05, 7.5, 0], [0.05, 2, Z_END], name="fin", material="copper")
    roof_objs = []
    if ROOF > 15.1 and not SLOTS:   # printed roof: 0.1 mm copper cap closing the gap top (y 9.4-9.5) from z=15.1 to ROOF
        roof_objs.append(ipk.modeler.create_box([0, 9.4, 15.1], [0.05, 0.1, ROOF - 15.1], name="roof", material="copper"))
    if ROOF > 15.1 and SLOTS:       # slotted roof: strips of width w (along z) separated by slots s
        w_, s_ = SLOTS; z_ = 15.1; k_ = 0
        while z_ + 1e-9 < ROOF:
            L_ = min(w_, ROOF - z_)
            roof_objs.append(ipk.modeler.create_box([0, 9.4, z_], [0.05, 0.1, L_], name="roof%d" % k_, material="copper"))
            z_ += w_ + s_; k_ += 1
        res["roof_strips"] = k_
    ipk.modeler.create_box([0, 9.5, 1.5], [W, 8.0, 15.1 - 1.5], name="seal", material=plastic)
    ipk.modeler.create_box([0, 17.5, 1.5], [W, 3.0, 13.17 - 1.5], name="divider", material=plastic)
    ipk.modeler.create_box([0, 7.5, Z_END], [W, 13.0, Z_WALL - Z_END], name="endwall", material=plastic)
    region = ipk.modeler["Region"]
    ipk.materials.duplicate_material("Water(@320K)", "water50c")
    region.material_name = "water50c"
    # zero padding except a 1 mm dead pocket beyond the end wall (pure zero padding crashes the Student solver)
    ipk.modeler.edit_region_dimensions([0, 0, 0, 0, 3.76, 0])
    res["region_bbox"] = region.bounding_box
    # symmetry: x=0, x=W, z=0
    bb = region.bounding_box
    fx0 = [f.id for f in region.faces if abs(f.center[0] - bb[0]) < 1e-6]
    fx1 = [f.id for f in region.faces if abs(f.center[0] - bb[3]) < 1e-6]
    fz0 = [f.id for f in region.faces if abs(f.center[2] - bb[2]) < 1e-6]
    ipk.assign_symmetry_wall(fx0 + fx1 + fz0, boundary_name="sym")
    # openings on the top (y = 20.5)
    slot = rect_top("slot_top", 0.0, 1.5, 20.5)
    plen = rect_top("plenum_top", 13.17, Z_END, 20.5)
    if DIRN == "side_in":
        v = Q_SLICE / (W * 1e-3 * (Z_END - 13.17) * 1e-3)
        ipk.assign_velocity_free_opening(plen.name, boundary_name="inlet", temperature="%gcel" % T_IN,
                                         velocity=["0m_per_sec", "-%gm_per_sec" % v, "0m_per_sec"])
        ipk.assign_pressure_free_opening(slot.name, boundary_name="outlet", temperature="%gcel" % T_IN)
    else:
        v = Q_SLICE / (W * 1e-3 * 1.5e-3)
        ipk.assign_velocity_free_opening(slot.name, boundary_name="inlet", temperature="%gcel" % T_IN,
                                         velocity=["0m_per_sec", "-%gm_per_sec" % v, "0m_per_sec"])
        ipk.assign_pressure_free_opening(plen.name, boundary_name="outlet", temperature="%gcel" % T_IN)
    res["inlet_velocity_m_s"] = v
    # heat: bottom faces of the base segments
    for box, P in ((b1, 70.9e4 * W * 1e-3 * 15.0e-3), (b2, 38.2e4 * W * 1e-3 * 10.08e-3)):
        f = [x.id for x in box.faces if abs(x.center[1] - 5.5) < 1e-6][0]
        ipk.assign_source(f, "Total Power", "%.6gW" % P, boundary_name="q_" + box.name)
    # sample points (exported after the solve): mid-gap at mid fin height, and base bottom
    zs = [round(0.25 + 0.5 * i, 3) for i in range(52)]
    res["sample_z"] = zs
    gap_pts = [[0.005, 8.5, z] for z in zs]
    base_pts = [[0.05, 5.51, z] for z in zs]
    # mesh (native call; Objects must include the Region or the fluid is not meshed)
    ipk.omeshmodule.EditGlobalMeshRegion(["NAME:Settings", "MeshMethod:=", "MesherHD", "UserSpecifiedSettings:=", True,
        "ComputeGap:=", True, "MaxElementSizeX:=", "0.00625mm", "MaxElementSizeY:=", "0.1mm", "MaxElementSizeZ:=", "0.3mm",
        "MinElementsInGap:=", "3", "MinElementsOnEdge:=", "2", "MaxSizeRatio:=", "2", "NoOGrids:=", False,
        "EnableMLM:=", False, "EnforeMLMType:=", "3D", "MaxLevels:=", "0", "BufferLayers:=", "0",
        "UniformMeshParametersType:=", "Average", "StairStepMeshing:=", False,
        "MinGapX:=", "0.04mm", "MinGapY:=", "0.04mm", "MinGapZ:=", "0.04mm", "Objects:=", ["Region"]])
    if roof_objs and SLOTS:
        ipk.omeshmodule.AssignMeshRegion(["NAME:roofmesh", "Enable:=", True, "MeshMethod:=", "MesherHD",
            "UserSpecifiedSettings:=", True, "ComputeGap:=", True, "MaxElementSizeX:=", "0.00625mm",
            "MaxElementSizeY:=", "0.05mm", "MaxElementSizeZ:=", "0.025mm", "MinElementsInGap:=", "3",
            "MinElementsOnEdge:=", "2", "MaxSizeRatio:=", "2", "NoOGrids:=", False, "EnableMLM:=", False,
            "EnforeMLMType:=", "3D", "MaxLevels:=", "0", "BufferLayers:=", "0", "UniformMeshParametersType:=", "Average",
            "StairStepMeshing:=", False, "MinGapX:=", "0.02mm", "MinGapY:=", "0.02mm", "MinGapZ:=", "0.02mm",
            "Objects:=", [o.name for o in roof_objs]])
    s = ipk.create_setup("steady")
    s.props["Flow Regime"] = "Laminar"; s.props["Include Gravity"] = False
    s.props["Convergence Criteria - Max Iterations"] = 800
    s.props["Convergence Criteria - Flow"] = "1e-4"
    s.update()
    ipk.save_project()
    res["solved"] = ipk.analyze(setup="steady", cores=4)
    try:
        ipk.save_project()
    except Exception as e:
        res["save_error"] = repr(e)[:150]
    post = ipk.post
    for b in ("inlet", "outlet"):
        try:
            res["p_" + b] = post.evaluate_boundary_quantity(b, "Pressure")
        except Exception as e:
            res["p_%s_error" % b] = repr(e)[:150]
    import os, re
    def export(q, pts, tag):
        f = os.path.join(HERE, "slice_%s_%s.fld" % (TAGR, tag))
        try:
            ok = post.export_field_file(q, solution="steady : SteadyState", output_file=f, sample_points=pts,
                                        export_with_sample_points=True)
            vals = []
            for line in open(f, errors="ignore"):
                parts = line.split()
                if len(parts) >= 4:
                    try: vals.append([float(x) for x in parts[:4]])
                    except ValueError: pass
            return vals
        except Exception as e:
            return repr(e)[:200]
    res["gap_speed"] = export("Speed", gap_pts, "speed")
    res["gap_pressure"] = export("Pressure", gap_pts, "pgap")
    res["base_T"] = export("Temperature", base_pts, "tbase")
    res["elapsed_s"] = round(time.time() - t0)
except Exception:
    res["error"] = traceback.format_exc()[-2500:]
finally:
    json.dump(res, open(HERE + r"\slice_%s_result.json" % TAGR, "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in res.items() if k != "monitors"}, indent=1, default=str)[:3000])
    if ipk is not None:
        try: ipk.release_desktop(close_projects=True, close_desktop=True)
        except Exception: pass





