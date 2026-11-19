"""GPU/HBM RTD-cell maxima vs assumed die thickness (guidance specifies only the 0.2 mm k=20 TIM)."""
import numpy as np, plate_model as pm
canopy = lambda z: True if z*1e3 >= 25.0 else (((z*1e3 - 15.1) % 0.56667) >= 0.46667)
for t in (0.7e-3, 0.4e-3, 0.05e-3):
    res = {}
    for name, mask in (("base", None), ("canopy", canopy)):
        pm.OPEN_MASK = mask
        r = pm.run(direction="side_in", dxy=0.5, verbose=False, t_si=t)
        res[name] = r; r["G"], r["H"], _ = pm.sensor_max(r)
    b, c = res["base"], res["canopy"]
    f = 0.3*(b["G"]-c["G"])/(b["G"]-45) + 0.7*(b["H"]-c["H"])/(b["H"]-45)
    print("die %.2f mm | point GPU base %.1f | RTD base GPU %.1f HBM %.1f | canopy GPU %.1f HBM %.1f | FoM(model) %.3f" % (t*1e3, b["T_GPU"], b["G"], b["H"], c["G"], c["H"], f))
