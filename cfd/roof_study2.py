"""Roof designs that respect the 0.5 mm max positive XY feature rule (corrected coupled plate model).
Slotted roof: roof strips of width w (along z, <= 0.5 mm) separated by slots s (>= 0.1 mm) over z in [15.1, Zc];
fully open beyond Zc.  Also re-runs the heat-transfer-band what-ifs with the corrected model."""
import plate_model as pm

D = 0.5
def run(label, mask, base=None, enh=None):
    pm.OPEN_MASK = mask
    r = pm.run(direction="side_in", dxy=D, verbose=False, enh=enh)
    s = "%-46s T_GPU %5.1f  T_HBM %5.1f  dP_fins %.2f psi" % (label, r["T_GPU"], r["T_HBM"], r["dP_fins_psi"])
    if base is not None:
        s += "   FoM %+.3f" % pm.fom(r, base)
    print(s, flush=True)
    return r

def slotted(zc, w, s):
    def m(z):
        zz = z * 1e3
        if zz >= zc: return True
        return ((zz - 15.1) % (w + s)) >= w          # inside a slot
    return m

base = run("baseline", None)
print("-- solid roofs (reference; violate the 0.5 mm rule)")
for zc in (20.0, 24.0):
    run("solid roof 15.1-%g" % zc, (lambda zc: (lambda z: z * 1e3 >= zc))(zc), base)
print("-- slotted roofs (rule-compliant)")
for zc in (20.0, 24.0, 26.1):
    for w, s in ((0.5, 0.1), (0.4, 0.1), (0.5, 0.2)):
        run("slotted %.1f/%.1f mm over 15.1-%g" % (w, s, zc), slotted(zc, w, s), base)
print("-- heat-transfer bands, no roof (corrected model)")
pm.OPEN_MASK = None
for label, zlo, zhi in (("HBM zone 15.1-26", 15.1e-3, 1), ("GPU zone 0-15.1", 0, 15.1e-3), ("whole plate", 0, 1)):
    run("h x2, dP x3: " + label, None, base, enh=dict(h=2.0, f=3.0, zlo=zlo, zhi=zhi))
