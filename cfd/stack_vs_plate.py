"""Plate model in 'column mode' (x-uniform power from one power-map column, full die+TIM+Cu stack) vs the Icepak
full-stack slice (icepak/slice_stack.py).  Compares die-face temperature along z.
Usage: py stack_vs_plate.py [xcol]   (default -3.75)"""
import sys
import numpy as np
import plate_model as pm
from powermap import column_rows

XCOL = float(sys.argv[1]) if len(sys.argv) > 1 else -3.75
sys.argv = sys.argv[:1]
ICE = r"D:\Cold Plate Competition\icepak\stack_x%g_%s_%s.fld"

def column_grid(dxy):
    rows = column_rows(XCOL)
    nx, nz = int(round(2 * pm.X_HALF / dxy)), int(round(2 * pm.Z_HALF / dxy))
    xc = -pm.X_HALF + (np.arange(nx) + 0.5) * dxy
    zc = -pm.Z_HALF + (np.arange(nz) + 0.5) * dxy
    A = (dxy * 1e-3) ** 2
    P = np.zeros((nz, nx)); kind = np.zeros((nz, nx), int); cid = -np.ones((nz, nx), int); mask = np.zeros((nz, nx), bool)
    for key, ci, kd in (("gpu", 0, 2), ("hbm_top", 1, 1), ("hbm_bot", 2, 1)):
        for (zh, zl, wc) in rows[key]:
            for j, z in enumerate(zc):
                if zl <= z < zh:
                    P[j, :] = (wc / 0.04e-4) * A; kind[j, :] = kd; cid[j, :] = ci; mask[j, :] = True
    return dict(nx=nx, nz=nz, dxy=dxy, P=P, mask=mask, kind=kind, xc=xc, zc=zc, cid=cid)

pm.build_chips = column_grid

def plate(variant):
    pm.OPEN_MASK = None if variant == "none" else (lambda z: True if z * 1e3 >= 25.0 else (((z * 1e3 - 15.1) % 0.56667) >= 0.46667))
    r = pm.run(direction="side_in", dxy=0.5, verbose=False)
    zc = r["grid"]["zc"]; T = r["res"]["T_die_face"]; Tb = r["res"]["T_cu_top"]
    return r, zc, np.nanmean(T, axis=1), np.nanmean(Tb, axis=1)

def load(var, tag):
    try:
        return np.array([[float(v) for v in l.split()] for l in open(ICE % (XCOL, var, tag)) if l[:1] in "-0123456789"])
    except Exception as e:
        return None

summary = {}
for var in ("none", "canopy"):
    r, zc, tdie, tcu = plate(var)
    di = load(var, "die")
    print("\n=== %s, column x=%g mm (die-face temperature, C)" % (var, XCOL))
    if di is None:
        print("  no Icepak data yet; plate model only: max die %.1f at z=%.2f mm" % (np.nanmax(tdie), zc[np.nanargmax(tdie)])); continue
    zi, Ti = di[:, 2] * 1e3, di[:, 3]
    inchip = ((zi < 15.0) | ((zi > 15.1) & (zi < 25.08)))
    print("  z mm | plate | Icepak | diff")
    errs = []
    for z in (0.25, 1.75, 3.75, 6.25, 8.25, 10.25, 12.25, 14.75, 15.75, 17.25, 19.25, 21.25, 23.25, 24.75):
        tp = np.interp(z, zc[zc > 0], tdie[zc > 0]); ti = np.interp(z, zi, Ti)
        errs.append(tp - ti); print(" %5.2f | %5.1f | %5.1f  | %+5.1f" % (z, tp, ti, tp - ti))
    gp = (zi < 15.0); hp = (zi > 15.1) & (zi < 25.08)
    pg = np.nanmax(tdie[(zc > 0) & (zc < 15)]); ph = np.nanmax(tdie[(zc > 15.1) & (zc < 25.08)])
    summary[var] = (pg, ph, Ti[gp].max(), Ti[hp].max())
    print("  peak GPU die face: plate %.1f  Icepak %.1f  (diff %+.1f)" % (pg, Ti[gp].max(), pg - Ti[gp].max()))
    print("  peak HBM die face: plate %.1f  Icepak %.1f  (diff %+.1f)" % (ph, Ti[hp].max(), ph - Ti[hp].max()))
    print("  mean diff %+.1f K, max |diff| %.1f K" % (np.mean(errs), np.max(np.abs(errs))))
if len(summary) == 2:
    a, b = summary["none"], summary["canopy"]
    print("\nCanopy effect (Icepak full stack): GPU peak %+.1f K, HBM peak %+.1f K | plate model: GPU %+.1f K, HBM %+.1f K" %
          (b[2] - a[2], b[3] - a[3], b[0] - a[0], b[1] - a[1]))
