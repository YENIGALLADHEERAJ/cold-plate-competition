"""Ideal x-redistribution of channel flow (upper bound): per-column flow multiplier f(x), mean 1, h unchanged."""
import numpy as np, plate_model as pm
from powermap import column_rows
base = pm.run(direction="side_in", dxy=0.5, verbose=False)
print("uniform: GPU %.1f HBM %.1f" % (base["T_GPU"], base["T_HBM"]))
xs = np.arange(-27, 27, 0.25)
gp = np.array([sum(wc*(zh-zl) for zh,zl,wc in column_rows(x)['gpu']) for x in xs]); 
hp = np.array([sum(wc*(zh-zl) for zh,zl,wc in column_rows(x)['hbm_top']) for x in xs])
def smooth(a, n): k=np.ones(n)/n; return np.convolve(np.pad(a,(n//2,n//2),mode='edge'),k,'valid')[:len(a)]
for alpha in (0.3, 0.6, 1.0):
  for wH in (0.0, 0.5):
    load = gp + wH*hp*(gp.mean()/max(hp.mean(),1e-9))
    load = smooth(load, 8)
    f0 = (load/load.mean())**alpha
    def fx(xc, f0=f0):
        f = np.interp(xc, xs, f0); return f/f.mean()
    r = pm.run(direction="side_in", dxy=0.5, verbose=False, fx_fun=fx)
    print("alpha %.1f wHBM %.1f  fmin %.2f fmax %.2f -> GPU %.1f (%+.1f) HBM %.1f (%+.1f)" % (alpha, wH, f0.min()/f0.mean(), f0.max()/f0.mean(), r["T_GPU"], r["T_GPU"]-base["T_GPU"], r["T_HBM"], r["T_HBM"]-base["T_HBM"]))
