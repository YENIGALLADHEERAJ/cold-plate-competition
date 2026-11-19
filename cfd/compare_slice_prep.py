import numpy as np, plate_model as pm
zg = np.arange(pm.Z_SLOT + 0.025e-3, pm.Z_END, 0.05e-3)
geom = lambda z: pm.channel_props(100, 100)
q, p, dp = pm.solve_hydraulics(zg, geom, K=pm.K_IN)
qh = q[0]
print("plate model fin dP: %.0f Pa (%.2f psi)" % (dp, dp / pm.PSI))
for z in [0.75, 3, 6, 9, 12, 14.5, 15.5, 16.5, 18, 20, 22, 24, 25.5]:
    qq = float(np.interp(z * 1e-3, zg, q, left=qh, right=0))
    print("z=%5.2f mm  flow fraction in channel %.3f   mean gap speed %.3f m/s" % (z, qq / qh, 0.347 * qq / qh))
