"""Uniform fin geometry variants (gap g, fin t, um) with the best slotted roof, corrected plate model.
All dimensions on the 33.3 um pixel grid (multiples of 100/3 um)."""
import plate_model as pm

D = 0.5
def slotted(zc, w, s):
    def m(z):
        zz = z * 1e3
        if zz >= zc: return True
        return ((zz - 15.1) % (w + s)) >= w
    return m

pm.OPEN_MASK = None
base = pm.run(direction="side_in", dxy=D, verbose=False)
print("baseline 100/100, no roof: T_GPU %.1f T_HBM %.1f dP %.2f psi" % (base["T_GPU"], base["T_HBM"], base["dP_fins_psi"]), flush=True)
roof = slotted(26.1, 0.4, 0.1)
for g, t in ((100, 100), (100, 133), (100, 167), (100, 200), (133, 133), (133, 100), (100, 267)):
    pr = pm.channel_props(g, t)
    pm.OPEN_MASK = roof
    r = pm.run(design=(lambda g, t: (lambda z: (g, t)))(g, t), direction="side_in", dxy=D, verbose=False)
    print("gap %3d fin %3d um (pitch %3d): unit-cell h_eff %6.0f  -> T_GPU %5.1f  T_HBM %5.1f  dP_fins %.2f psi  FoM %+.3f" %
          (g, t, g + t, pr["h_eff"], r["T_GPU"], r["T_HBM"], r["dP_fins_psi"], pm.fom(r, base)), flush=True)
