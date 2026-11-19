"""Full-map plate model, canopy design: shift flow toward the columns beside the GPU edge cells (|x| 14-22 mm)."""
import numpy as np, plate_model as pm
pm.OPEN_MASK = lambda z: True if z * 1e3 >= 25.0 else (((z * 1e3 - 15.1) % 0.56667) >= 0.46667)
def go(fx=None):
    r = pm.run(direction="side_in", dxy=0.5, verbose=False, t_si=0.01e-3, fx_fun=fx)
    g, h, w = pm.sensor_max(r); return g, h, w
g0, h0, w0 = go(); print("canopy uniform flow: GPU %.1f HBM %.1f at %s / %s" % (g0, h0, w0["GPU"], w0["HBM"]))
for f in (1.25, 1.5, 2.0):
    def fx(xc, f=f):
        m = (np.abs(xc) > 13.5) & (np.abs(xc) < 22.5); w = np.where(m, f, 1.0); return w / w.mean()
    g, h, w = go(fx); d = 0.3 * (g0 - g) / (g0 - 45) + 0.7 * (h0 - h) / (h0 - 45)
    print("edge columns x%.2f: GPU %.1f HBM %.1f  (dFoM vs canopy %+.3f)  at %s / %s" % (f, g, h, d, w["GPU"], w["HBM"]))
