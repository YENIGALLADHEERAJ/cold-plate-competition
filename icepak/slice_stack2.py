"""Icepak hot-column model WITH the chip stack: Si die rows (heat at the die face) -> TIM -> Cu base -> fins -> water.

Same slice as slice.py (one half-pitch wide, symmetry at x=0, x=W, z=0, side-port inlet) plus
  TIM      y 5.3..5.5, z 0..25.08 (k=20)
  die rows y 4.6..5.3 (0.7 mm, k=120), one box per 2 mm power-map row, heat on the y=4.6 face (flip-chip)
Per-row power comes from the real power map for the column x = XCOL (all columns across x assumed identical).
Usage: py slice_stack2.py <xcol_mm> none|w,s,zlo,zhi <die_mm>
  canopy spec: strip width w, slot s, band zlo..zhi (mm); die_mm = 0 -> heat applied at the TIM bottom (guidance model)
"""
import json, os, sys, time, traceback
sys.path.insert(0, r"D:\Cold Plate Competition\cfd")
from ansys.aedt.core import Icepak
from powermap import column_rows

XCOL = float(sys.argv[1]) if len(sys.argv) > 1 else -12.75
VAR = sys.argv[2] if len(sys.argv) > 2 else "none"
DIE = float(sys.argv[3]) if len(sys.argv) > 3 else 0.0
MZ = float(sys.argv[4]) if len(sys.argv) > 4 else 0.3          # max element size along z (mm); mesh study
RIDGE = sys.argv[5] if len(sys.argv) > 5 else ""                 # "h,hw": outlet splitter ridge (height h, half-width hw at z=0), mm
TAG = ("vroof_" if os.environ.get("VROOF") == "1" else "") + "st2_x%g_%s_d%g" % (XCOL, VAR.replace(",", "-").replace("+", "_"), DIE) + ("" if MZ == 0.3 else "_mz%g" % MZ)       + ("" if not RIDGE else "_rg" + RIDGE.replace(",", "-"))
HERE = r"D:\Cold Plate Competition\icepak"
T_IN = 45.0
Q_SLICE = 0.347 * 0.05e-3 * 2e-3
W = 0.1
Z_END, Z_WALL = 26.075, 26.6
res = {"xcol": XCOL, "variant": VAR, "die_mm": DIE}
Y_HEAT = 5.3 - DIE
ipk = None

def rect_top(name, z0, z1, y):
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
    rows = column_rows(XCOL)
    res["rows"] = {k: v for k, v in rows.items()}
    ipk = Icepak(project=HERE + r"\%s.aedt" % TAG, design="stack", version="2025.2",
                 student_version=True, non_graphical=True, new_desktop=True)
    ipk.modeler.model_units = "mm"
    names = {m.lower(): m for m in ipk.materials.mat_names_aedt}
    plastic = next((names[m] for m in ("polycarbonate", "abs_plastic", "teflon (tm)", "fr4_epoxy") if m in names), "FR4_epoxy")
    si_src = names.get("silicon", names.get("si", None)) or "silicon"
    si = ipk.materials.duplicate_material(si_src, "si_k120"); si.thermal_conductivity = 120
    tim = ipk.materials.duplicate_material(plastic, "tim_k20"); tim.thermal_conductivity = 20
    res["materials"] = {"plastic": plastic, "silicon_src": si_src}
    # ---- solids
    ipk.modeler.create_box([0, 5.5, 0], [W, 2, Z_WALL], name="base", material="copper")
    ipk.modeler.create_box([0.05, 7.5, 0], [0.05, 2, Z_END], name="fin", material="copper")
    if DIE > 0:
        ipk.modeler.create_box([0, 5.3, 0], [W, 0.2, 25.08], name="tim", material="tim_k20")
    die_rows = []
    def add_row(tag, z_hi, z_lo, wcell):
        zl, zh = max(z_lo, 0.0), z_hi
        if zh - zl <= 1e-9:
            return
        if DIE > 0:
            box = ipk.modeler.create_box([0, Y_HEAT, zl], [W, DIE, zh - zl], name="die_%s" % tag, material="si_k120")
        else:                         # no die: per-row TIM boxes, heat on the TIM bottom face
            box = ipk.modeler.create_box([0, 5.3, zl], [W, 0.2, zh - zl], name="tim_%s" % tag, material="tim_k20")
        die_rows.append((box, wcell, zh - zl))
    for k, (zh, zl, wc) in enumerate(rows["gpu"]):
        add_row("g%d" % k, zh, zl, wc)
    for k, (zh, zl, wc) in enumerate(rows["hbm_top"]):
        add_row("h%d" % k, zh, zl, wc)
    roof_objs = []
    if VAR != "none":             # slotted canopy: strips w / slots s over zlo..zhi (mm)
        k_ = 0
        for seg in VAR.split("+"):               # graded canopy: segments joined by '+'
            w_, s_, z_, zend = [float(v) for v in seg.split(",")]
            while z_ + 1e-9 < zend:
                L_ = min(w_, zend - z_)
                roof_objs.append(ipk.modeler.create_box([0, 9.4, z_], [0.05, 0.1, L_], name="roof%d" % k_, material="copper"))
                if os.environ.get("VROOF") == "1":     # conservative bound on the 45-deg V underside: extra 0.05 mm over the outer half-gap
                    roof_objs.append(ipk.modeler.create_box([0.025, 9.35, z_], [0.025, 0.05, L_], name="roofv%d" % k_, material="copper"))
                z_ += w_ + s_; k_ += 1
        res["roof_strips"] = k_
    if RIDGE:                     # copper splitter ridge filling the gap at the outlet stagnation line (symmetry plane z=0)
        rh, rw = [float(v) for v in RIDGE.split(",")]
        ipk.modeler.create_box([0, 7.5, 0], [0.05, rh, rw], name="ridge", material="copper")
        res["ridge"] = [rh, rw]
    ipk.modeler.create_box([0, 9.5, 1.5], [W, 8.0, 15.1 - 1.5], name="seal", material=plastic)
    ipk.modeler.create_box([0, 17.5, 1.5], [W, 3.0, 13.17 - 1.5], name="divider", material=plastic)
    ipk.modeler.create_box([0, 7.5, Z_END], [W, 13.0, Z_WALL - Z_END], name="endwall", material=plastic)
    # ---- fluid region
    region = ipk.modeler["Region"]
    ipk.materials.duplicate_material("Water(@320K)", "water50c")
    region.material_name = "water50c"
    ipk.modeler.edit_region_dimensions([0, 0, 0, 0, 3.76, 0])
    bb = region.bounding_box; res["region_bbox"] = bb
    sym = [f.id for f in region.faces if abs(f.center[0] - bb[0]) < 1e-6 or abs(f.center[0] - bb[3]) < 1e-6
           or abs(f.center[2] - bb[2]) < 1e-6]
    ipk.assign_symmetry_wall(sym, boundary_name="sym")
    slot = rect_top("slot_top", 0.0, 1.5, 20.5)
    plen = rect_top("plenum_top", 13.17, Z_END, 20.5)
    v = Q_SLICE / (W * 1e-3 * (Z_END - 13.17) * 1e-3)
    ipk.assign_velocity_free_opening(plen.name, boundary_name="inlet", temperature="%gcel" % T_IN,
                                     velocity=["0m_per_sec", "-%gm_per_sec" % v, "0m_per_sec"])
    ipk.assign_pressure_free_opening(slot.name, boundary_name="outlet", temperature="%gcel" % T_IN)
    # ---- heat at the die face (y = 4.6)
    tot = 0.0
    for box, wc, L in die_rows:
        if wc <= 0:
            continue
        P = (wc / 0.04e-4) * (W * 1e-3) * (L * 1e-3)         # W per cell -> W/m2 -> W on this row slice
        f = [x.id for x in box.faces if abs(x.center[1] - Y_HEAT) < 1e-6][0]
        ipk.assign_source(f, "Total Power", "%.6gW" % P, boundary_name="q_" + box.name)
        tot += P
    res["slice_power_W"] = tot
    zs = [round(0.25 + 0.5 * i, 3) for i in range(51)]
    res["sample_z"] = zs
    die_pts = [[0.05, Y_HEAT + 0.005, z] for z in zs]
    base_pts = [[0.05, 5.51, z] for z in zs]
    gap_pts = [[0.005, 8.5, z] for z in zs]
    ipk.omeshmodule.EditGlobalMeshRegion(["NAME:Settings", "MeshMethod:=", "MesherHD", "UserSpecifiedSettings:=", True,
        "ComputeGap:=", True, "MaxElementSizeX:=", "0.00625mm", "MaxElementSizeY:=", "0.1mm", "MaxElementSizeZ:=", "%gmm" % MZ,
        "MinElementsInGap:=", "3", "MinElementsOnEdge:=", "2", "MaxSizeRatio:=", "2", "NoOGrids:=", False,
        "EnableMLM:=", False, "EnforeMLMType:=", "3D", "MaxLevels:=", "0", "BufferLayers:=", "0",
        "UniformMeshParametersType:=", "Average", "StairStepMeshing:=", False,
        "MinGapX:=", "0.04mm", "MinGapY:=", "0.04mm", "MinGapZ:=", "0.04mm", "Objects:=", ["Region"]])
    if roof_objs:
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
    ipk.save_project()                                     # save after solve: keep the solved fields in .aedtresults
    post = ipk.post
    def export(q, pts, tag):
        f = os.path.join(HERE, "%s_%s.fld" % (TAG, tag))
        try:
            post.export_field_file(q, solution="steady : SteadyState", output_file=f, sample_points=pts, export_with_sample_points=True)
            vals = []
            for line in open(f, errors="ignore"):
                p = line.split()
                if len(p) >= 4:
                    try: vals.append([float(x) for x in p])
                    except ValueError: pass
            return vals
        except Exception as e:
            return repr(e)[:200]
    res["die_T"] = export("Temperature", die_pts, "die")
    res["base_T"] = export("Temperature", base_pts, "base")
    res["gap_speed"] = export("Speed", gap_pts, "speed")
    for b in ("inlet", "outlet"):
        try: res["p_" + b] = post.evaluate_boundary_quantity(b, "Pressure")
        except Exception as e: res["p_%s_error" % b] = repr(e)[:120]
    res["elapsed_s"] = round(time.time() - t0)
except Exception:
    res["error"] = traceback.format_exc()[-2500:]
finally:
    json.dump(res, open(HERE + r"\%s_result.json" % TAG, "w"), indent=1, default=str)
    print(json.dumps({k: v for k, v in res.items() if k not in ("die_T", "base_T", "gap_speed", "rows")}, indent=1, default=str)[:2500])
    if ipk is not None:
        try: ipk.release_desktop(close_projects=True, close_desktop=True)
        except Exception: pass
