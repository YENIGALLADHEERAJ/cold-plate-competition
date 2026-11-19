"""Design lever study: printed roofs over the fin gaps in the open HBM zone (flow redistribution).
Roofs = 45-degree chamfered lips from each fin meeting at the gap centre (meets the 20-degree overhang rule).
Run: py roof_study.py   (side-port-inlet direction, calibrated K_IN, 0.5 mm plate grid)"""
import numpy as np, plate_model as pm

D = 0.5
def run(label, mask, base=None, direction="side_in"):
    pm.OPEN_MASK = mask
    r = pm.run(direction=direction, dxy=D, verbose=False)
    s = "%-40s T_GPU %5.1f  T_HBM %5.1f  dP_fins %.2f psi" % (label, r["T_GPU"], r["T_HBM"], r["dP_fins_psi"])
    if base is not None:
        s += "   FoM %+.3f" % pm.fom(r, base)
    print(s, flush=True)
    return r

base = run("baseline (open from 15.1 mm)", None)
for zc in (17.0, 18.0, 20.0, 22.0, 24.0):
    run("roof 15.1-%.0f mm, open beyond" % zc, (lambda zc: (lambda z: z * 1e3 >= zc))(zc), base)
run("windows: 1 mm open / 1 mm roofed, 15.1-26", lambda z: int((z * 1e3 - 15.1) // 1.0) % 2 == 1, base)
run("windows: 0.5 mm open every 2 mm", lambda z: ((z * 1e3 - 15.1) % 2.0) > 1.5, base)
pm.OPEN_MASK = None
print("\ncentre-inlet reading, baseline:")
run("baseline (centre inlet)", None, direction="center_in")
