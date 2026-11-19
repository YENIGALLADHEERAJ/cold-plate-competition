"""1-D dividing-manifold model of the inlet plenum (geometry from Assembly.stp, extract.py / fluid_info.py):
plenum 3.0 mm tall (y 17.5-20.5), 52.15 mm wide in z, fed at x = -34.6 mm, flow along +x; it discharges into the fin
array (x -27.07..27.07) through the HBM openings. Fin path = linear (laminar) resistance calibrated to the Icepak
column slice: 5.17 kPa at the design flow per unit width.  Plenum: momentum (recovery) + friction (Blasius/laminar)."""
import numpy as np
RHO, MU, Q = 988.0, 5.47e-4, 2.25e-3 / 60
H, W = 3.0e-3, 52.15e-3                      # plenum height, width (z)
A = H * W; Dh = 2 * H * W / (H + W)
X0, X1, XF = -34.6e-3, 27.07e-3, -27.07e-3   # inlet, far end, fin array start
DP_FIN = 5167.0                               # Pa at uniform flow (Icepak canopy slice)
N = 541; x = np.linspace(XF, X1, N); dx = x[1] - x[0]
Rfin = DP_FIN / (Q / (X1 - XF))               # Pa per (m3/s per m of x)
def solve(beta=1.0):
    q = np.full(N, Q / (X1 - XF))             # outflow per unit length (initial guess uniform)
    for it in range(200):
        Qp = Q - np.concatenate([[0], np.cumsum(0.5 * (q[1:] + q[:-1]) * dx)])   # plenum flow at x
        V = Qp / A
        Re = RHO * np.abs(V) * Dh / MU
        f = np.where(Re < 2300, 64 / np.maximum(Re, 1), 0.316 / np.maximum(Re, 1) ** 0.25)
        dpdx = -f / Dh * 0.5 * RHO * V * np.abs(V) - beta * RHO * np.gradient(V * V, dx)   # friction + momentum (beta=1 full recovery)
        # entry run from the inlet to the fin start (no outflow)
        V0 = Q / A; Re0 = RHO * V0 * Dh / MU; f0 = 0.316 / Re0 ** 0.25
        p0 = -f0 / Dh * 0.5 * RHO * V0 ** 2 * (XF - X0)
        p = p0 + np.concatenate([[0], np.cumsum(0.5 * (dpdx[1:] + dpdx[:-1]) * dx)])
        qn = (p - (p.mean() - DP_FIN)) / Rfin       # outlet side at uniform pressure; fin dP = p_plenum - p_out
        qn *= Q / np.trapezoid(qn, x)
        if np.max(np.abs(qn - q)) / q.mean() < 1e-10: break
        q = 0.5 * q + 0.5 * qn
    return x, q / q.mean(), p, Re
for beta, lab in ((1.0, "full momentum recovery"), (0.5, "half recovery"), (0.0, "friction only")):
    xx, qr, p, Re = solve(beta)
    cols = [qr[(xx * 1e3 >= -27.07 + 2 * k) & (xx * 1e3 < -25.07 + 2 * k)].mean() for k in range(27)]
    print("%-24s inlet Re %.0f | plenum dp range %.1f Pa | column flow min %.4f max %.4f (spread %.2f%%) | at x=+/-8: %.4f / %.4f"
          % (lab, Re[0], p.max() - p.min(), min(cols), max(cols), 100 * (max(cols) - min(cols)), np.interp(-8e-3, xx, qr), np.interp(8e-3, xx, qr)))
