import numpy as np, sys
sys.argv = sys.argv[:1]
import plate_model as pm
import plate_vs_slice as pvs
pm.H_SCALE = 1.0
F = r"D:\Cold Plate Competition\icepak\slice_%s_%s.fld"
ice = lambda tag, q: np.array([[float(v) for v in l.split()] for l in open(F % (tag, q)) if l[:1] in "-0123456789"])
def slotted(zc, w, s):
    return lambda z: True if z * 1e3 >= zc else ((z * 1e3 - 15.1) % (w + s)) >= w
pm.OPEN_MASK = slotted(26.075, 0.4, 0.1)
r = pm.run(direction="side_in", dxy=0.5, verbose=False); zc = r["grid"]["zc"]; prof = np.nanmean(r["res"]["T_die_face"], axis=1)
pm.OPEN_MASK = None
r0 = pm.run(direction="side_in", dxy=0.5, verbose=False); prof0 = np.nanmean(r0["res"]["T_die_face"], axis=1)
T0 = ice("side_in", "tbase"); T1 = ice("side_in_roof26.075_slot0.4x0.1", "tbase"); V1 = ice("side_in_roof26.075_slot0.4x0.1", "speed")
V0 = ice("side_in", "speed"); ur = np.median(-V0[(V0[:, 2] > 3e-3) & (V0[:, 2] < 13e-3), 5])
print("\nSLOTTED roof 0.4/0.1 mm over 15.1-26.075, side-port inlet")
print("  z mm | Icepak no roof | Icepak slotted | change || plate no roof | plate slotted | change || Icepak flow frac")
for z in (0.25, 5.25, 9.25, 13.25, 15.25, 16.75, 18.25, 19.75, 20.75, 22.25, 24.25, 25.25):
    a = np.interp(z, T0[:, 2] * 1e3, T0[:, 3]); b = np.interp(z, T1[:, 2] * 1e3, T1[:, 3])
    c = np.interp(z, zc[zc > 0], prof0[zc > 0]); d = np.interp(z, zc[zc > 0], prof[zc > 0])
    print(" %5.2f |     %5.2f      |     %5.2f      | %+5.2f  ||    %5.2f      |    %5.2f      | %+5.2f  ||  %.2f" %
          (z, a, b, b - a, c, d, d - c, np.interp(z, V1[:, 2] * 1e3, -V1[:, 5]) / ur))
print("max base T, z>15: Icepak %.2f -> %.2f ; plate %.2f -> %.2f" %
      (T0[T0[:, 2] > 0.015, 3].max(), T1[T1[:, 2] > 0.015, 3].max(), prof0[zc > 15].max(), prof[zc > 15].max()))
