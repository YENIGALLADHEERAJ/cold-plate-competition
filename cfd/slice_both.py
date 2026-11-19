import numpy as np
for d in ("side_in", "center_in"):
    D = r"D:\Cold Plate Competition\icepak\slice_%s_" % d
    try:
        V = np.array([[float(v) for v in l.split()] for l in open(D + "speed.fld") if l[:1] in "-0123456789"])
        T = np.array([[float(v) for v in l.split()] for l in open(D + "tbase.fld") if l[:1] in "-0123456789"])
    except Exception as e:
        print(d, "no data", e); continue
    z = V[:, 2] * 1e3; uz = np.abs(V[:, 5]); ur = np.median(uz[(z > 3) & (z < 13)])
    print("%s: flow frac @16.75 %.2f @18.75 %.2f @21.25 %.2f | base T: z=1 %.1f, z=15.75 %.1f, z=24.25 %.1f, max %.1f at z=%.1f" % (
        d, np.interp(16.75, z, uz / ur), np.interp(18.75, z, uz / ur), np.interp(21.25, z, uz / ur),
        np.interp(1, z, T[:, 3]), np.interp(15.75, z, T[:, 3]), np.interp(24.25, z, T[:, 3]), T[:, 3].max(), z[np.argmax(T[:, 3])]))
