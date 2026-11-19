"""Icepak validation: straight-fin unit cell (same case as cfd/make_unitcell.py and cfd/unitcell_march.py).

Domain (mm): x 0..0.1 (gap half 0..0.05, fin half 0.05..0.1; symmetry at x=0 and x=0.1)
             y 0..2 copper base, 2..4 fin + water gap, top y=4 adiabatic wall (gasket)
             z 0..24.6 flow direction.  Inlet water 45 C at 0.347 m/s; 0.984 W into the base bottom (40 W/cm2).
Targets:  dP ~ 5.6 kPa (laminar theory; OpenFOAM reported 2x this), mean base-bottom T ~ 52.7-52.9 C.
"""
import json, time, traceback
from ansys.aedt.core import Icepak

L, V, Q_W, T_IN = 24.6, 0.347, 0.984, 45.0
OUT = r"D:\Cold Plate Competition\icepak\validate_channel_result.json"
t0 = time.time()
res = {}
ipk = None
try:
    ipk = Icepak(project=r"D:\Cold Plate Competition\icepak\validate_channel.aedt", design="channel",
                 version="2025.2", student_version=True, non_graphical=True, new_desktop=True)
    ipk.modeler.model_units = "mm"
    mats = [m for m in ipk.materials.mat_names_aedt if "water" in m.lower()]
    res["water_materials"] = mats
    base = ipk.modeler.create_box([0, 0, 0], [0.1, 2, L], name="base", material="copper")
    fin = ipk.modeler.create_box([0.05, 2, 0], [0.05, 2, L], name="fin", material="copper")
    region = ipk.modeler["Region"]
    # region = exact bounding box of the solids, fluid = water
    region.padding_values = ["0", "0", "0", "0", "0", "0"] if hasattr(region, "padding_values") else None
    try:
        ipk.modeler.edit_region_dimensions([0, 0, 0, 0, 4.065, 4.065])   # % padding: 1 mm plenum at each end
    except Exception as e:
        res["region_note"] = str(e)
    mat = ipk.materials.duplicate_material("Water(@320K)", "water50c")   # library fluid -> keeps the Fluid type
    mat.thermal_conductivity = 0.64
    mat.mass_density = 988
    mat.specific_heat = 4181
    mat.viscosity = 5.47e-4
    res["mat_type"] = getattr(mat, "thermal_material_type", "?")
    region.material_name = "water50c"
    try:
        region.solve_inside = True
    except Exception as e:
        res["solve_inside_error"] = repr(e)[:200]
    res["region_props"] = {"solve_inside": getattr(region, "solve_inside", "?"), "model": getattr(region, "model", "?"),
                           "material": region.material_name, "bbox": region.bounding_box}
    res["fluid_material"] = "water50c (rho 988, cp 4181, k 0.64, mu 5.47e-4)"

    def face_at(obj, axis, value):
        for f in obj.faces:
            c = f.center
            if abs(c[axis] - value) < 1e-6:
                return f.id
        return None
    bb = region.bounding_box; res["region_bbox"] = bb
    rf = {k: face_at(region, *k) for k in [(0, 0.0), (0, 0.1), (1, 0.0), (1, 4.0)]}
    rf[(2, 0.0)] = face_at(region, 2, bb[2]); rf[(2, L)] = face_at(region, 2, bb[5])
    res["region_faces"] = {str(k): v for k, v in rf.items()}
    ipk.assign_symmetry_wall([rf[(0, 0.0)], rf[(0, 0.1)]], boundary_name="sym")
    ipk.assign_stationary_wall_with_heat_flux(rf[(1, 4.0)], name="gasket", heat_flux="0irrad_W_per_m2")
    # openings on the region end faces; full face is 0.1 x 4 mm, gap is 0.05 x 2 mm -> scale velocity by 1/4
    V_face = V * (0.05 * 2.0) / (0.1 * 4.0)
    ipk.assign_velocity_free_opening(rf[(2, 0.0)], boundary_name="inlet", temperature="%gcel" % T_IN,
                                     velocity=["0m_per_sec", "0m_per_sec", "%gm_per_sec" % V_face])
    ipk.assign_pressure_free_opening(rf[(2, L)], boundary_name="outlet", temperature="%gcel" % T_IN)
    res["inlet_face_velocity"] = V_face
    bottom = face_at(base, 1, 0.0)
    ipk.assign_source(bottom, "Total Power", "%gW" % Q_W, boundary_name="heater")

    # mesh: resolve the 50 um half-gap with 8 cells, 2 mm fin height with ~48, length with 80
    # global mesh through the native call (the PyAEDT wrapper's edit is rejected as read-only in 2025.2SV)
    ipk.omeshmodule.EditGlobalMeshRegion(["NAME:Settings", "MeshMethod:=", "MesherHD", "UserSpecifiedSettings:=", True,
        "ComputeGap:=", True, "MaxElementSizeX:=", "0.00625mm", "MaxElementSizeY:=", "0.08mm", "MaxElementSizeZ:=", "0.3mm",
        "MinElementsInGap:=", "3", "MinElementsOnEdge:=", "2", "MaxSizeRatio:=", "2", "NoOGrids:=", False,
        "EnableMLM:=", False, "EnforeMLMType:=", "3D", "MaxLevels:=", "0", "BufferLayers:=", "0",
        "UniformMeshParametersType:=", "Average", "StairStepMeshing:=", False,
        "MinGapX:=", "0.04mm", "MinGapY:=", "0.04mm", "MinGapZ:=", "0.04mm",
        "Objects:=", ["Region"]])
    setup = ipk.create_setup("steady")
    setup.props["Flow Regime"] = "Laminar"
    setup.props["Include Gravity"] = False
    setup.props["Convergence Criteria - Max Iterations"] = 500
    setup.update()
    res["mesh_note"] = "requested ~16 x 48 x 82 cells"
    ok = ipk.analyze(setup="steady", cores=4)
    res["solved"] = bool(ok)
    try:
        ipk.save_project()
    except Exception as e:
        res["save_error"] = repr(e)[:200]
    post = ipk.post
    for key, fn in (("p_inlet", lambda: post.evaluate_boundary_quantity("inlet", "Pressure")),
                    ("p_outlet", lambda: post.evaluate_boundary_quantity("outlet", "Pressure")),
                    ("T_heater", lambda: post.evaluate_boundary_quantity("heater", "Temperature")),
                    
                    ("T_bottom_field", lambda: post.get_scalar_field_value("Temperature", "Mean", object_name="base", object_type="volume"))):
        try:
            res[key] = fn()
        except Exception as e:
            res[key + "_error"] = repr(e)[:200]
except Exception:
    res["error"] = traceback.format_exc()
finally:
    res["elapsed_s"] = round(time.time() - t0)
    json.dump(res, open(OUT, "w"), indent=1, default=str)
    print(json.dumps(res, indent=1, default=str))
    if ipk is not None:
        ipk.release_desktop(close_projects=True, close_desktop=True)







