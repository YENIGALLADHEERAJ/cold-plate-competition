"""Hand-calculation estimate of the baseline plate (NOT CFD).
Assumes: inlet at the central slot, flow splits +/-Z along the fins, exits at |z|=26.075.
All geometry from baseline_fin_geometry.md; chip powers from the guidance PDF.
Run: py baseline_estimate.py
"""
import math
from CoolProp.CoolProp import PropsSI

T_in = 45.0
Q = 2.25 / 1000 / 60              # m3/s total
P_gpu, P_hbm = 1108.8, 384.0      # W
t, g, H, L_fin = 0.1e-3, 0.1e-3, 2e-3, 52.15e-3
n_fin, W = 271, 54.1e-3
k_cu, k_tim, t_tim, t_base = 380.0, 20.0, 0.2e-3, 2e-3

def water(T, p=2e5):
    return {k: PropsSI(k, "T", T + 273.15, "P", p, "Water")
            for k in ("D", "V", "L", "C")}  # rho, mu, k, cp

# --- flow through fins (each half carries Q/2) ---
w = water(50)
A_flow = (n_fin - 1) * g * H                     # per half, m2 (270 gaps)
V = (Q / 2) / A_flow
Dh = 2 * g * H / (g + H)
Re = w["D"] * V * Dh / w["V"]
L_path = 24.6e-3                                 # z = 1.5 -> 26.075
dp_fins = (96 / Re) * (L_path / Dh) * 0.5 * w["D"] * V**2   # parallel-plate f=96/Re
print(f"gap velocity {V:.3f} m/s, Dh {Dh*1e3:.3f} mm, Re {Re:.0f}")
print(f"fin-gap dP (fully developed, no entrance/manifold) {dp_fins/6894.76:.2f} psi")

# --- heat transfer in gaps ---
Nu = 8.2                                         # parallel plates, constant flux
h = Nu * w["L"] / Dh
m = math.sqrt(2 * h / (k_cu * t))
eta = math.tanh(m * H) / (m * H)
A_side = n_fin * 2 * H * L_fin
A_base = (n_fin - 1) * g * L_fin
hA_per_area = h * (eta * A_side + A_base) / (W * L_fin)       # W/m2K on footprint
print(f"h {h:,.0f} W/m2K, fin efficiency {eta:.2f}, effective h on footprint {hA_per_area:,.0f} W/m2K")

# --- coolant temperature at each chip band (flow splits, heat from its half) ---
mdot_half = w["D"] * Q / 2
cp = w["C"]
dT_gpu_half = (P_gpu / 2) / (mdot_half * cp)
dT_hbm_half = (P_hbm / 2) / (mdot_half * cp)
T_after_gpu = T_in + dT_gpu_half
T_out = T_after_gpu + dT_hbm_half
print(f"coolant: GPU band exit {T_after_gpu:.1f} C, outlet mix {T_out:.1f} C  (total rise {T_out - T_in:.1f} K)")

# --- 1-D stack at hottest HBM cell (peak cell 2.0 W/(2x2mm) = 50 W/cm2) and GPU (8 W/cell = 200 W/cm2) ---
def stack(q_wcm2, T_cool):
    q = q_wcm2 * 1e4
    return T_cool + q / hA_per_area + q * t_base / k_cu + q * t_tim / k_tim
print()
print("1-D stack (conv + base + TIM only; chip die and spreading ignored):")
print(f"  HBM peak cell ~50 W/cm2 at coolant {T_out-1:.0f}C -> {stack(50, T_out-1):.1f} C   (limit 70)")
print(f"  GPU peak cell 200 W/cm2 at coolant {T_in+dT_gpu_half/2+1:.0f}C -> {stack(200, T_in+dT_gpu_half/2+1):.1f} C   (limit 100)")

# --- FoM sensitivity (using the stack numbers as stand-in baselines) ---
Tg = stack(200, T_in + dT_gpu_half / 2 + 1); Th = stack(50, T_out - 1)
print()
print("FoM sensitivity: 1 K lower T_GPU -> +%.3f ; 1 K lower T_HBM -> +%.3f" %
      (0.3 / (Tg - T_in), 0.7 / (Th - T_in)))
print("Pressure drop: penalty only above 4 psi, 0.1 per psi above.")
