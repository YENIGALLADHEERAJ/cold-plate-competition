"""Graded slotted-roof optimisation (corrected plate model, side-port inlet).
Roof strips w (<= 0.5 mm, print rule) with slots: s1 for 15.1 <= z < z1, s2 for z1 <= z < z_end_open; fully open beyond."""
import itertools
import plate_model as pm

D = 0.5
def graded(w, s1, z1, s2, zopen):
    def m(z):
        zz = z * 1e3
        if zz >= zopen: return True
        if zz < z1:
            return ((zz - 15.1) % (w + s1)) >= w
        return ((zz - z1) % (w + s2)) >= w
    return m

pm.OPEN_MASK = None
base = pm.run(direction="side_in", dxy=D, verbose=False)
print("baseline: T_GPU %.1f T_HBM %.1f" % (base["T_GPU"], base["T_HBM"]), flush=True)
rows = []
for (s1, z1, s2, zopen) in [(0.1, 26.1, 0.1, 26.1), (0.1, 20.0, 0.2, 26.1), (0.1, 20.0, 0.3, 26.1), (0.1, 22.0, 0.3, 26.1),
                            (0.1, 18.0, 0.2, 26.1), (0.1, 20.0, 0.1, 25.0), (0.1, 22.0, 0.2, 25.0), (0.1, 20.0, 0.2, 24.0),
                            (0.1, 24.0, 0.1, 26.1), (0.15, 26.1, 0.15, 26.1)]:
    pm.OPEN_MASK = graded(0.5, s1, z1, s2, zopen)
    r = pm.run(direction="side_in", dxy=D, verbose=False)
    f = pm.fom(r, base)
    rows.append((f, s1, z1, s2, zopen, r))
    print("w0.5 s1 %.2f to z1 %4.1f, s2 %.2f, open from %4.1f: T_GPU %5.1f T_HBM %5.1f dP %.2f psi FoM %+.3f" %
          (s1, z1, s2, zopen, r["T_GPU"], r["T_HBM"], r["dP_fins_psi"], f), flush=True)
best = max(rows, key=lambda x: x[0])
print("BEST: s1 %.2f z1 %.1f s2 %.2f open from %.1f -> FoM %+.3f" % (best[1], best[2], best[3], best[4], best[0]))
