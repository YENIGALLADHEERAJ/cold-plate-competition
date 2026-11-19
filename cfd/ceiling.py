"""Physics ceiling at the HBM-limiting column (x=-21.08, GPU edge 8 W cells next to the HBM).
Plate model in column mode (TIM-only chip model, RTD row means) vs Icepak, then convection multipliers."""
import numpy as np, sys
import plate_model as pm
from powermap import column_rows
XCOL = float(sys.argv[1]) if len(sys.argv) > 1 else -21.08
def column_grid(dxy):
    rows = column_rows(XCOL)
    nx, nz = int(round(2 * pm.X_HALF / dxy)), int(round(2 * pm.Z_HALF / dxy))
    xc = -pm.X_HALF + (np.arange(nx) + 0.5) * dxy; zc = -pm.Z_HALF + (np.arange(nz) + 0.5) * dxy
    A = (dxy * 1e-3) ** 2
    P = np.zeros((nz, nx)); kind = np.zeros((nz, nx), int); cid = -np.ones((nz, nx), int); mask = np.zeros((nz, nx), bool)
    for key, ci, kd in (("gpu", 0, 2), ("hbm_top", 1, 1), ("hbm_bot", 2, 1)):
        for (zh, zl, wc) in rows[key]:
            for j, z in enumerate(zc):
                if zl <= z < zh: P[j, :] = (wc / 0.04e-4) * A; kind[j, :] = kd; cid[j, :] = ci; mask[j, :] = True
    return dict(nx=nx, nz=nz, dxy=dxy, P=P, mask=mask, kind=kind, xc=xc, zc=zc, cid=cid)
pm.build_chips = column_grid
CAN = lambda z: True if z * 1e3 >= 25.0 else (((z * 1e3 - 15.1) % 0.56667) >= 0.46667)
def rowmax(r):
    zc = r["grid"]["zc"]; T = np.nanmean(r["res"]["T_die_face"], axis=1)
    def mx(lo, hi, step):
        best = -1e9; z0 = lo
        while z0 < hi - 1e-9:
            m = (zc > z0) & (zc < z0 + 2);  best = max(best, T[m].mean()) if m.any() else best; z0 += 2
        return best
    return mx(-15, 15, 2), mx(15.08, 25.08, 2)
def run(mask, hs=1.0, enh=None):
    pm.OPEN_MASK = mask; pm.H_SCALE = hs
    r = pm.run(direction="side_in", dxy=0.25, verbose=False, t_si=0.01e-3, enh=enh)
    g, h = rowmax(r); return g, h, r["dP_fins_psi"]
print("column x=%.2f (Icepak TIM-only: baseline GPU 81.0 HBM 64.6 | canopy GPU 79.4 HBM 61.6)" % XCOL)
for name, mask in (("baseline", None), ("canopy", CAN)):
    g, h, dp = run(mask); print("  plate %-8s GPU %.1f HBM %.1f" % (name, g, h))
print("convection multipliers on the canopy design (h_eff x k everywhere):")
for k in (1.25, 1.5, 2.0, 4.0, 100.0):
    g, h, dp = run(CAN, k); print("  h x%-6g GPU %.1f HBM %.1f" % (k, g, h))
print("local multiplier only in the GPU/HBM boundary band z 11-19 mm:")
for k in (1.5, 2.0, 100.0):
    g, h, dp = run(CAN, 1.0, dict(zlo=11e-3, zhi=19e-3, h=k, f=1.0)); print("  band h x%-6g GPU %.1f HBM %.1f" % (k, g, h))
pm.H_SCALE = 1.0
