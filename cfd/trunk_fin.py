"""Base-referred conductance of fin architectures (1-D fin chains, adiabatic tip under the gasket/canopy).
'Trunk' fins: a solid trunk of width W (<=0.5 mm rule) from the base to height h1, then split into n fins of 0.1 mm with 0.1 mm slots.
Channels between trunks are 0.1 mm wide over the full 2 mm height.  Wall h from fully developed laminar flow (h ~ Nu k / Dh)."""
import numpy as np
K = 390.0; KW = 0.64; H = 2.0e-3
def h_wall(gap, depth): Dh = 2 * gap * depth / (gap + depth); return 8.23 * KW / Dh
def chain(segs, tip_Y=0.0):
    """segs from tip to root: (A solid [m per m length], P wetted [m per m], L, h). Returns root admittance [W/K per m length]."""
    Y = tip_Y
    for A, P, L, h in segs:
        m = np.sqrt(h * P / (K * A)); kam = K * A * m; t = np.tanh(m * L)
        Y = kam * (Y + kam * t) / (kam + Y * t)
    return Y
def G(n, h1, g=1e-4, t=1e-4):
    """n fins per trunk (n=1 -> plain fins), trunk width W = n*t + (n-1)*g, pitch = W + g."""
    W = n * t + (n - 1) * g; pitch = W + g
    hd = h_wall(g, H)                              # full-depth channel between trunks
    hs = h_wall(g, H - h1) if h1 < H else hd       # shallow slots inside the trunk top
    up = (n * t, 2 * n * t / t * 0 + (2 * (n - 1) * 1.0 + 2) , H - h1)     # placeholder, replaced below
    # upper part: n fins, outer faces see the deep channel, inner faces see the slots
    P_up_deep, P_up_slot = 2.0, 2.0 * (n - 1)
    h_up = (P_up_deep * hd + P_up_slot * hs) / (P_up_deep + P_up_slot)
    Y = chain([(n * t, P_up_deep + P_up_slot, H - h1, h_up)], 0.0) if h1 < H else 0.0
    Y += hs * (n - 1) * g                          # slot floors on top of the trunk
    if h1 > 0: Y = chain([(W, 2.0, h1, hd)], Y)
    Y += hd * g                                    # channel floor on the base
    return Y / pitch, pitch
base, _ = G(1, 0.0)
print("plain 0.1/0.1 fins: %.0f W/m2K (base-referred)" % base)
for n in (2, 3):
    for h1 in (0.25e-3, 0.5e-3, 0.75e-3, 1.0e-3, 1.25e-3):
        g_, p = G(n, h1)
        flow_area = (1e-4 * H + (n - 1) * 1e-4 * (H - h1)) / p / (1e-4 * H / 2e-4)
        print("trunk n=%d (W=%.1f mm, pitch %.1f) h1=%.2f mm: G %.0f (x%.2f)  flow area x%.2f" % (n, (n*0.1+(n-1)*0.1), p*1e3, h1*1e3, g_, g_/base, flow_area))
