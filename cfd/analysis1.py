import numpy as np, plate_model as pm
base = pm.run(direction="side_in", verbose=False)
Tdf = base["res"]["T_die_face"]; g = base["grid"]; kind = g["kind"]
print("BASELINE (side port inlet): T_GPU %.1f  T_HBM %.1f  dP fins %.2f psi" % (base["T_GPU"], base["T_HBM"], base["dP_fins_psi"]))
# budget at hottest GPU / HBM cell
for name, kk in (("GPU", 2), ("HBM", 1)):
    m = np.where(kind == kk, Tdf, -1e9); j, i = np.unravel_index(np.argmax(m), m.shape)
    P = g["P"][j, i]; q = P / (g["dxy"] * 1e-3) ** 2
    Tf = base["Tf"][j, i]; Ttop = base["res"]["T_cu_top"][j, i]; Tdt = base["res"]["T_die_top"][j, i]
    print("%s hottest cell at x=%.1f z=%.1f mm: local flux %.0f W/cm2 (1mm cell avg)" % (name, g["xc"][i], g["zc"][j], q / 1e4))
    print("   coolant %.1f | convection+base-top %.1f | Cu plate %.1f | TIM+die %.1f -> die face %.1f" %
          (Tf, base["res"]["T_cu_top"][j, i] - Tf, 0.0, 0.0, Tdf[j, i]))
    print("   T_cool %.1f  T_Cu_top %.1f  T_die_top %.1f  T_die_face %.1f" % (Tf, Ttop, Tdt, Tdf[j, i]))
print()
print("SENSITIVITY (side port inlet):")
for label, kw in (("die 0.5 mm", dict(t_si=0.5e-3)), ("die 0.9 mm", dict(t_si=0.9e-3)), ("Si k=90", dict(k_si=90.0)), ("Si k=150", dict(k_si=150.0))):
    r = pm.run(direction="side_in", verbose=False, **kw); print("  %-12s T_GPU %.1f  T_HBM %.1f" % (label, r["T_GPU"], r["T_HBM"]))
for K in (0.5, 3.0):
    pm.K_IN = K
    import importlib
    r = pm.run(direction="side_in", verbose=False); print("  K_IN=%.1f      T_GPU %.1f  T_HBM %.1f  dP fins %.2f psi" % (K, r["T_GPU"], r["T_HBM"], r["dP_fins_psi"]))
pm.K_IN = 1.5
r = pm.run(direction="side_in", verbose=False, dxy=0.5); print("  grid 0.5 mm   T_GPU %.1f  T_HBM %.1f  (grid-converged check)" % (r["T_GPU"], r["T_HBM"]))
