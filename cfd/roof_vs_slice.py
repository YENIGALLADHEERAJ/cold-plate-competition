"""Icepak slice with a printed roof vs no roof, and the corrected plate model under the same slice conditions.
Usage: py roof_vs_slice.py 20   (roof from z=15.1 to 20 mm)"""
import sys
import numpy as np
import plate_model as pm
import plate_vs_slice as pvs          # reuses slice_grid and the solve_plate override (prints its own table first)
pm.H_SCALE = 1.0

ROOF = float(sys.argv[1]) if len(sys.argv) > 1 else 20.0
sys.argv = sys.argv[:1]                # plate_vs_slice reads argv[1] as H_SCALE; keep the default
F = r"D:\Cold Plate Competition\icepak\slice_%s_%s.fld"

def ice(tag, q):
    a = np.array([[float(v) for v in l.split()] for l in open(F % (tag, q)) if l[:1] in "-0123456789"])
    return a

pm.OPEN_MASK = (lambda z: z * 1e3 >= ROOF)
r = pm.run(direction="side_in", dxy=0.5, verbose=False)
zc = r["grid"]["zc"]; prof = np.nanmean(r["res"]["T_die_face"], axis=1)
pm.OPEN_MASK = None
r0 = pm.run(direction="side_in", dxy=0.5, verbose=False)
prof0 = np.nanmean(r0["res"]["T_die_face"], axis=1)

T0 = ice("side_in", "tbase"); T1 = ice("side_in_roof%g" % ROOF, "tbase")
V0 = ice("side_in", "speed"); V1 = ice("side_in_roof%g" % ROOF, "speed")
u0 = -V0[:, 5]; u1 = -V1[:, 5]; zr = V1[:, 2] * 1e3
ur = np.median(u0[(V0[:, 2] > 3e-3) & (V0[:, 2] < 13e-3)])
print("\nRoof 15.1-%g mm, side-port inlet, base-bottom T (C) and channel-flow fraction" % ROOF)
print("  z mm | Icepak no roof | Icepak roof | change || plate no roof | plate roof | change || flow frac roof (Icepak)")
for z in (0.25, 5.25, 9.25, 13.25, 15.25, 16.75, 18.25, 19.75, 20.75, 22.25, 24.25, 25.25):
    a = np.interp(z, T0[:, 2] * 1e3, T0[:, 3]); b = np.interp(z, T1[:, 2] * 1e3, T1[:, 3])
    c = np.interp(z, zc[zc > 0], prof0[zc > 0]); d = np.interp(z, zc[zc > 0], prof[zc > 0])
    print(" %5.2f |     %5.2f      |    %5.2f    | %+5.2f  ||    %5.2f      |   %5.2f    | %+5.2f  ||   %.2f" %
          (z, a, b, b - a, c, d, d - c, np.interp(z, zr, u1) / ur))
print("max base T, z>15: Icepak %.2f -> %.2f ; plate %.2f -> %.2f" %
      (T0[T0[:, 2] > 0.015, 3].max(), T1[T1[:, 2] > 0.015, 3].max(), prof0[zc > 15].max(), prof[zc > 15].max()))

