import numpy as np, plate_model as pm
pm.OPEN_MASK = lambda z: True if z * 1e3 >= 25.0 else (((z * 1e3 - 15.1) % 0.56667) >= 0.46667)
def go(fx=None):
    r = pm.run(direction="side_in", dxy=0.5, verbose=False, t_si=0.01e-3, fx_fun=fx); return pm.sensor_max(r)
g0, h0, w0 = go(); print("uniform: GPU %.1f HBM %.1f  %s %s" % (g0, h0, w0["GPU"], w0["HBM"]))
for lo, hi in ((5.5, 10.5), (3.5, 12.5)):
    for f in (1.25, 1.5):
        def fx(xc, f=f, lo=lo, hi=hi):
            w = np.where((np.abs(xc) > lo) & (np.abs(xc) < hi), f, 1.0); return w / w.mean()
        g, h, w = go(fx); d = 0.3 * (g0 - g) / (g0 - 45) + 0.7 * (h0 - h) / (h0 - 45)
        print("|x| %.1f-%.1f x%.2f: GPU %.1f HBM %.1f dFoM %+.3f  %s %s" % (lo, hi, f, g, h, d, w["GPU"], w["HBM"]))
