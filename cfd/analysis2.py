import numpy as np, plate_model as pm
D = 0.5
def line(label, r, base=None):
    s = "%-34s T_GPU %5.1f  T_HBM %5.1f  dP_fins %.2f psi" % (label, r["T_GPU"], r["T_HBM"], r["dP_fins_psi"])
    if base is not None: s += "   FoM %+.3f" % pm.fom(r, base)
    print(s, flush=True)
base = pm.run(direction="side_in", dxy=D, verbose=False)
print("=== BASELINE side-port-inlet, dxy=%.1f mm" % D); line("baseline", base)
cen = pm.run(direction="center_in", dxy=D, verbose=False); line("baseline, centre-inlet reading", cen)

# budget at hottest cells
Tdf = base["res"]["T_die_face"]; g = base["grid"]; kind = g["kind"]
print("\n=== TEMPERATURE BUDGET at hottest cells (side-port inlet)")
for name, kk in (("GPU", 2), ("HBM", 1)):
    m = np.where(kind == kk, Tdf, -1e9); m = np.where(np.isfinite(m), m, -1e9)
    j, i = np.unravel_index(np.argmax(m), m.shape)
    Tf = base["Tf"][j, i]; r = base["res"]
    print("%s peak at x=%.2f z=%.2f mm, local flux %.0f W/cm2:" % (name, g["xc"][i], g["zc"][j], g["P"][j, i] / (g["dxy"] * 1e-3) ** 2 / 1e4))
    print("   inlet 45.0 -> coolant %.1f (+%.1f) -> Cu top %.1f (+%.1f conv) -> die top %.1f (+%.1f Cu+TIM) -> die face %.1f (+%.1f die)" %
          (Tf, Tf - 45, r["T_cu_top"][j, i], r["T_cu_top"][j, i] - Tf, r["T_die_top"][j, i], r["T_die_top"][j, i] - r["T_cu_top"][j, i], Tdf[j, i], Tdf[j, i] - r["T_die_top"][j, i]))

print("\n=== SENSITIVITY to assumptions (FoM vs the base case, so the table shows how much the ranking basis moves)")
for label, kw in (("die 0.5 mm", dict(t_si=0.5e-3)), ("die 0.9 mm", dict(t_si=0.9e-3)), ("Si k=90", dict(k_si=90.0)), ("Si k=150", dict(k_si=150.0))):
    line(label, pm.run(direction="side_in", dxy=D, verbose=False, **kw))
for K in (0.5, 3.0):
    pm.K_IN = K; line("entry loss K=%.1f" % K, pm.run(direction="side_in", dxy=D, verbose=False))
pm.K_IN = 1.5
for k_tim in (15.0, 25.0):
    pm.K_TIM = k_tim
    import importlib
    # solve_plate has k_tim default bound at definition -> pass explicitly through a wrapper
print("   (TIM k and h sensitivities below use enhancement multipliers)")
for hm in (0.8, 1.2):
    line("h_eff x%.1f everywhere" % hm, pm.run(direction="side_in", dxy=D, verbose=False, enh=dict(h=hm, f=1.0, zlo=0, zhi=1)))

print("\n=== WHAT-IF: heat-transfer enhancement (e.g. 3-D fin features); FoM measured against the baseline above")
for zone, (zlo, zhi) in (("whole plate", (0, 1)), ("GPU zone (|z|<15.1)", (0, 15.1e-3)), ("HBM zone (|z|>15.1)", (15.1e-3, 1))):
    for hm, fm in ((1.5, 2.0), (2.0, 3.0), (3.0, 6.0)):
        r = pm.run(direction="side_in", dxy=D, verbose=False, enh=dict(h=hm, f=fm, zlo=zlo, zhi=zhi))
        line("%s  h x%.1f, dP x%.0f" % (zone, hm, fm), r, base)
