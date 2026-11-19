"""Check the plate model against the Icepak manifold slice under identical conditions.

Slice conditions: heat applied straight into the copper base bottom (no die, no TIM), uniform in x,
GPU band 70.9 W/cm2 for |z|<15.0 mm, HBM band 38.2 W/cm2 for 15.0<|z|<25.08 mm.
Compares base-bottom temperature vs z with icepak/slice_<dir>_tbase.fld.
"""
import numpy as np
import plate_model as pm

ICE = r"D:\Cold Plate Competition\icepak\slice_%s_tbase.fld"

def slice_grid(dxy):
    nx, nz = int(round(2 * pm.X_HALF / dxy)), int(round(2 * pm.Z_HALF / dxy))
    xc = -pm.X_HALF + (np.arange(nx) + 0.5) * dxy
    zc = -pm.Z_HALF + (np.arange(nz) + 0.5) * dxy
    A = (dxy * 1e-3) ** 2
    P = np.zeros((nz, nx)); kind = np.zeros((nz, nx), int)
    for j, z in enumerate(np.abs(zc)):
        if z < 15.0:
            P[j, :] = 70.9e4 * A; kind[j, :] = 2
        elif z < 25.08:
            P[j, :] = 38.2e4 * A; kind[j, :] = 1
    return dict(nx=nx, nz=nz, dxy=dxy, P=P, mask=np.ones((nz, nx), bool), kind=kind,
                xc=xc, zc=zc, cid=np.zeros((nz, nx), int))

orig_solve = pm.solve_plate
pm.solve_plate = lambda grid, h, Tf, **kw: orig_solve(grid, h, Tf, k_si=1e4, t_si=1e-6, t_tim=1e-6, k_tim=1e6, nsi=1, ncu=4, fluid=kw.get("fluid"))
pm.build_chips = slice_grid

import sys
pm.H_SCALE = float(sys.argv[1]) if len(sys.argv) > 1 else pm.H_SCALE
print("H_SCALE", pm.H_SCALE)
for d in ("side_in", "center_in"):
    r = pm.run(direction=d, dxy=0.5, verbose=False)
    g = r["grid"]; Tb = r["res"]["T_die_face"]
    zc = g["zc"]; prof = np.nanmean(Tb, axis=1)          # uniform in x -> average over x
    try:
        ice = np.array([[float(v) for v in l.split()] for l in open(ICE % d) if l[:1] in "-0123456789"])
        zi, Ti = ice[:, 2] * 1e3, ice[:, 3]
    except Exception as e:
        print(d, "no Icepak data", e); continue
    print("\n%s  (plate model vs Icepak, base-bottom T, C)" % d)
    print("  z mm | plate | Icepak | diff")
    errs = []
    for z in (0.25, 2.25, 5.25, 9.25, 13.25, 14.75, 15.25, 15.75, 16.75, 18.25, 20.25, 22.25, 24.25, 25.25):
        tp = np.interp(z, zc[zc > 0], prof[zc > 0]); ti = np.interp(z, zi, Ti)
        errs.append(tp - ti)
        print(" %5.2f | %5.2f | %5.2f  | %+5.2f" % (z, tp, ti, tp - ti))
    print("  mean diff %+.2f K, max |diff| %.2f K" % (np.mean(errs), np.max(np.abs(errs))))


