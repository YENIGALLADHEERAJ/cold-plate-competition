"""Robustness and next-lever checks for the slotted canopy (corrected plate model)."""
import numpy as np
import plate_model as pm

D = 0.5
canopy = lambda z: True if z * 1e3 >= 25.0 else (((z * 1e3 - 15.1) % 0.6) >= 0.5)   # 0.5 strip / 0.1 slot, open beyond 25

def run(label, mask, base, direction="side_in", **kw):
    pm.OPEN_MASK = mask
    r = pm.run(direction=direction, dxy=D, verbose=False, **kw)
    print("%-52s T_GPU %5.1f  T_HBM %5.1f  dP_fins %.2f psi  FoM %+.3f" % (label, r["T_GPU"], r["T_HBM"], r["dP_fins_psi"], pm.fom(r, base)), flush=True)
    return r

pm.OPEN_MASK = None
b_side = pm.run(direction="side_in", dxy=D, verbose=False)
b_cent = pm.run(direction="center_in", dxy=D, verbose=False)
print("baselines: side-in %.1f/%.1f, centre-in %.1f/%.1f" % (b_side["T_GPU"], b_side["T_HBM"], b_cent["T_GPU"], b_cent["T_HBM"]))
r = run("canopy, side-port inlet", canopy, b_side)
run("canopy, centre inlet (if the organizers say so)", canopy, b_cent, direction="center_in")
run("canopy + HBM-zone h x1.5, dP x2", canopy, b_side, enh=dict(h=1.5, f=2.0, zlo=15.1e-3, zhi=1))
run("canopy + GPU-zone h x1.5, dP x2", canopy, b_side, enh=dict(h=1.5, f=2.0, zlo=0, zhi=15.1e-3))
run("canopy + fins 100 gap / 167 um fin", canopy, b_side, design=lambda z: (100, 167))

# where is the remaining HBM hot spot and what is its budget?
pm.OPEN_MASK = canopy
r = pm.run(direction="side_in", dxy=D, verbose=False)
g = r["grid"]; T = r["res"]["T_die_face"]; kind = g["kind"]
for name, kk in (("HBM", 1), ("GPU", 2)):
    m = np.where((kind == kk) & np.isfinite(T), T, -1e9)
    j, i = np.unravel_index(np.argmax(m), m.shape)
    Tf = r["res"]["Tf"][j, i]; Tcu = r["res"]["T_cu_top"][j, i]; Tdt = r["res"]["T_die_top"][j, i]
    print("%s peak at x=%.2f z=%.2f mm, local flux %.0f W/cm2: inlet 45 -> coolant %.1f (+%.1f) -> Cu top %.1f (+%.1f conv) -> die top %.1f (+%.1f Cu+TIM) -> die face %.1f (+%.1f)" %
          (name, g["xc"][i], g["zc"][j], g["P"][j, i] / (g["dxy"] * 1e-3) ** 2 / 1e4, Tf, Tf - 45, Tcu, Tcu - Tf, Tdt, Tdt - Tcu, T[j, i], T[j, i] - Tdt))
