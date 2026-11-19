import plate_model as pm
pm.OPEN_MASK = None
D = 0.5
base = pm.run(direction="side_in", dxy=D, verbose=False)
print("baseline (K=3)                         T_GPU %.1f  T_HBM %.1f  dP_fins %.2f psi" % (base["T_GPU"], base["T_HBM"], base["dP_fins_psi"]), flush=True)
for label, zlo, zhi in (("band 13-18 mm (GPU edge + HBM hot edge)", 13e-3, 18e-3), ("band 14-17 mm", 14e-3, 17e-3),
                        ("HBM zone 15.1-26", 15.1e-3, 1), ("GPU zone 0-15.1", 0, 15.1e-3), ("whole plate", 0, 1)):
    r = pm.run(direction="side_in", dxy=D, verbose=False, enh=dict(h=2.0, f=3.0, zlo=zlo, zhi=zhi))
    print("%-38s T_GPU %.1f  T_HBM %.1f  dP_fins %.2f psi  FoM %+.3f" % ("h x2, dP x3: " + label, r["T_GPU"], r["T_HBM"], r["dP_fins_psi"], pm.fom(r, base)), flush=True)
