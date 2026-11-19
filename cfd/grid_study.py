import time, numpy as np, plate_model as pm
for dxy in (1.0, 0.5, 0.25):
    t0 = time.time(); g = pm.build_chips(dxy); t1 = time.time()
    r = pm.run(direction="side_in", dxy=dxy, verbose=False)
    print("dxy %.2f  power %.1f W  T_GPU %.1f  T_HBM %.1f   (build %.1fs total %.1fs)" % (dxy, g["P"].sum(), r["T_GPU"], r["T_HBM"], t1 - t0, time.time() - t0))
