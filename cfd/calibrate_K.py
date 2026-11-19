import numpy as np, plate_model as pm
D = r"D:\Cold Plate Competition\icepak\slice_side_in_"
rows = [l.split() for l in open(D + "speed.fld") if l[:1] in "-0123456789"]
V = np.array([[float(v) for v in r] for r in rows]); z = V[:, 2]; uz = -V[:, 5]
u_ref = np.median(uz[(z > 3e-3) & (z < 13e-3)]); frac_ice = uz / u_ref
m = (z > 15.0e-3)
zg = np.arange(pm.Z_SLOT + 0.025e-3, pm.Z_END, 0.05e-3)
best = None
for K in [0.5, 1, 1.5, 3, 6, 12, 25, 50, 100, 200, 400]:
    q, p, dp = pm.solve_hydraulics(zg, lambda zz: pm.channel_props(100, 100), K=K)
    f = np.interp(z[m], zg, q / q[0], right=0)
    err = np.sqrt(np.mean((f - frac_ice[m]) ** 2))
    print("K=%6.1f  rms error vs Icepak %.3f   fin dP %.0f Pa   frac@16.75 %.2f  @18.75 %.2f  @21.25 %.2f" %
          (K, err, dp, np.interp(16.75e-3, zg, q / q[0]), np.interp(18.75e-3, zg, q / q[0]), np.interp(21.25e-3, zg, q / q[0])))
    if best is None or err < best[1]: best = (K, err)
print("best K_IN = %.1f (rms %.3f).  Icepak: frac@16.75 0.30, @18.75 0.09, @21.25 0.02" % best)
