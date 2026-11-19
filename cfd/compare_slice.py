import json, numpy as np, plate_model as pm
D = r"D:\Cold Plate Competition\icepak\slice_side_in_"
def load(tag):
    rows = [l.split() for l in open(D + tag + ".fld") if l[:1] in "-0123456789"]
    return np.array([[float(v) for v in r] for r in rows])
V = load("speed"); P = load("pgap"); T = load("tbase")
z = V[:, 2] * 1e3; uz = -V[:, 5]; uy = V[:, 4]
u_ref = np.median(uz[(z > 3) & (z < 13)])
zg = np.arange(pm.Z_SLOT + 0.025e-3, pm.Z_END, 0.05e-3)
q, p, dp = pm.solve_hydraulics(zg, lambda zz: pm.channel_props(100, 100), K=pm.K_IN)
j = json.load(open(D + "result.json"))
print("Icepak slice dP inlet->outlet %.0f Pa (%.2f psi) | plate-model fin dP %.0f Pa (%.2f psi)" % (float(j["p_inlet"]["Mean"]), float(j["p_inlet"]["Mean"]) / pm.PSI, dp, dp / pm.PSI))
print("Icepak mid-gap axial velocity in sealed zone %.3f m/s (laminar centreline for 0.347 mean ~0.52)" % u_ref)
print("  z mm | Icepak flow frac | plate frac | Icepak gap p (Pa) | Icepak base-bottom T (C)")
for k in range(len(z)):
    zz = z[k]
    if k % 2 == 0 or 14.5 < zz < 19:
        qq = float(np.interp(zz * 1e-3, zg, q, left=q[0], right=0)) / q[0]
        print(" %5.2f |      %6.3f      |   %5.3f    |      %7.0f      |    %.2f" % (zz, uz[k] / u_ref, qq, P[k, 3], T[k, 3]))
