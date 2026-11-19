"""Canopy start/end variants: leave an open band at the gasket edge, or stop the canopy earlier."""
import plate_model as pm

D = 0.5
P = 0.46667 + 0.1          # strip + slot period (print-grid values)
def canopy(start, end, w=0.46667):
    def m(z):
        zz = z * 1e3
        if zz < start or zz >= end:
            return True
        return ((zz - start) % P) >= w
    return m

pm.OPEN_MASK = None
base = pm.run(direction="side_in", dxy=D, verbose=False)
for start, end in ((15.1, 25.0), (15.6, 25.0), (16.1, 25.0), (15.1, 26.075), (15.1, 23.0), (15.6, 26.075)):
    pm.OPEN_MASK = canopy(start, end)
    r = pm.run(direction="side_in", dxy=D, verbose=False)
    print("canopy %5.2f-%6.3f mm (open band at edge %.1f mm): T_GPU %5.1f T_HBM %5.1f dP %.2f psi FoM %+.3f" %
          (start, end, start - 15.1, r["T_GPU"], r["T_HBM"], r["dP_fins_psi"], pm.fom(r, base)), flush=True)
