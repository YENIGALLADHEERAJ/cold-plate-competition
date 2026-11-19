import numpy as np, plate_model as pm
canopy = lambda z: True if z*1e3 >= 25.0 else (((z*1e3 - 15.1) % 0.56667) >= 0.46667)
for name, mask in (("baseline", None), ("canopy", canopy)):
    pm.OPEN_MASK = mask
    r = pm.run(direction="side_in", dxy=0.5, verbose=False)
    g, h, w = pm.sensor_max(r)
    print("%-8s point max GPU %.1f HBM %.1f | RTD-cell max GPU %.1f HBM %.1f | at %s %s" % (name, r["T_GPU"], r["T_HBM"], g, h, w["GPU"], w["HBM"]))
