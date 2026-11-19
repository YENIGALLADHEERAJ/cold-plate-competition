"""Aggregate the Icepak column-slice results into Table I numbers + figures.
Run after icepak/batch.py jobs_final.txt.  Writes paper/results.json and paper/fig/*.png"""
import json, os, sys, glob, numpy as np
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
ICE = r"D:\Cold Plate Competition\icepak"; sys.path.insert(0, ICE)
from rtd import rtd
T_IN, PSI = 45.0, 6894.757
CAN = "0.46667-0.1-15.1-25.0"
XS = [round(-26.08 + 1 + 2 * k, 2) for k in range(13)] + [round(0.07 + 1 + 2 * k, 2) for k in range(13)]
def tag(x, v, d=0, mz=None): return "st2_x%g_%s_d%g" % (x, v, d) + ("" if mz is None else "_mz%g" % mz)
def res(t): return json.load(open(os.path.join(ICE, t + "_result.json")))
def die(t): return np.array([[float(v) for v in l.split()] for l in open(os.path.join(ICE, t + "_die.fld")) if l[:1] in "-0123456789"])

# ---- manifold + fittings pressure drop (not in the slice model): 2 barbed 90-deg elbows, bore 5.59 mm (Assembly.stp r = 2.794 mm)
RHO, MU, Q = 988.0, 5.47e-4, 2.25e-3 / 60
def dp_manifold():
    d = 5.588e-3; v = Q / (np.pi / 4 * d * d); q = 0.5 * RHO * v * v
    Re = RHO * v * d / MU; f = 0.316 / Re ** 0.25; L = 0.035
    K_fit = 0.5 + 1.2 + 1.0 + f * L / d                       # contraction + sharp drilled elbow + sudden expansion + bore friction [Idelchik]
    dport = 10e-3; qp = 0.5 * RHO * (Q / (np.pi / 4 * dport ** 2)) ** 2
    plen = 2 * qp                                            # manifold ports/plenum turning (K~1 each side, conservative)
    return 2 * K_fit * q + plen, dict(v_fit=v, Re_fit=Re, K_fit=K_fit, q_fit=q)
dpm, dpm_info = dp_manifold()

out = {"dp_manifold_Pa": dpm, "dp_manifold_info": dpm_info, "columns": {}}
for name, v in (("baseline", "none"), ("design", CAN)):
    cols = []
    for x in XS:
        t = tag(x, v)
        if not os.path.exists(os.path.join(ICE, t + "_die.fld")): continue
        g, h, gp, hp = rtd(t); cols.append((x, g, h, float(res(t)["p_inlet"]["Mean"])))
    a = np.array(cols); out["columns"][name] = a.tolist()
    ig, ih = int(np.argmax(a[:, 1])), int(np.argmax(a[:, 2]))
    dpf = float(a[:, 3].mean())
    out[name] = dict(T_GPU=float(a[ig, 1]), x_GPU=float(a[ig, 0]), T_HBM=float(a[ih, 2]), x_HBM=float(a[ih, 0]),
                     dp_fins_Pa=dpf, dp_Pa=dpf + dpm, dp_psi=(dpf + dpm) / PSI, n_cols=len(cols))
b, d = out["baseline"], out["design"]
pen = 0.1 * max(d["dp_psi"] - 4, 0)
out["FoM"] = 0.3 * (b["T_GPU"] - d["T_GPU"]) / (b["T_GPU"] - T_IN) + 0.7 * (b["T_HBM"] - d["T_HBM"]) / (b["T_HBM"] - T_IN) - pen
# ---- sensitivity: 0.7 mm Si die from the CAD, heat at the active face
sens = {}
for name, v in (("baseline", "none"), ("design", CAN)):
    vals = [rtd(tag(x, v, 0.7)) for x in (-3.08, -1.08, 1.07, 3.07, 5.07, 7.07) if os.path.exists(os.path.join(ICE, tag(x, v, 0.7) + "_die.fld"))]
    if vals: sens[name] = dict(T_GPU=max(r[0] for r in vals), T_HBM=max(r[1] for r in vals))
out["die07"] = sens
# ---- mesh study (x=-3.75, z cell 0.3 -> 0.15 mm)
ms = {}
for name, v in (("baseline", "none"), ("design", CAN)):
    try: ms[name] = dict(coarse=rtd(tag(-3.75, v))[:2], fine=rtd(tag(-3.75, v, 0, 0.15))[:2],
                         dp_coarse=float(res(tag(-3.75, v))["p_inlet"]["Mean"]), dp_fine=float(res(tag(-3.75, v, 0, 0.15))["p_inlet"]["Mean"]))
    except Exception as e: ms[name] = repr(e)
out["mesh"] = ms
json.dump(out, open("results.json", "w"), indent=1)
print(json.dumps({k: out[k] for k in ("baseline", "design", "FoM", "die07", "mesh", "dp_manifold_Pa")}, indent=1))

# ---- figures
os.makedirs("fig", exist_ok=True)
plt.rcParams.update({"font.size": 7, "font.family": "serif"})
xg = b["x_GPU"]
fig, ax = plt.subplots(figsize=(3.4, 2.1), dpi=300)
for v, lab, c in (("none", "baseline", "#888888"), (CAN, "canopy design", "#c8743c")):
    for x, ls in ((xg, "-"),):
        a = die(tag(x, v)); ax.plot(a[:, 2] * 1e3, a[:, 3], ls, color=c, lw=1, label=lab)
ax.axvspan(0, 15, color="#4a6fa5", alpha=0.08); ax.axvspan(15.07, 25.08, color="#2a9d5c", alpha=0.08)
ax.text(7.5, ax.get_ylim()[1] - 3, "GPU", ha="center"); ax.text(20, ax.get_ylim()[1] - 3, "HBM", ha="center")
ax.set_xlabel("z from outlet slot centre (mm)"); ax.set_ylabel("chip-face temperature (°C)"); ax.legend(frameon=False, loc="center right")
ax.set_title("Icepak, power column x = %.2f mm" % xg, fontsize=7); fig.tight_layout(); fig.savefig("fig/Tz.png")
fig, ax = plt.subplots(figsize=(3.4, 2.0), dpi=300)
for name, c in (("baseline", "#888888"), ("design", "#c8743c")):
    a = np.array(out["columns"][name]); ax.plot(a[:, 0], a[:, 1], "o-", ms=2, lw=0.8, color=c, label=name + " GPU")
    ax.plot(a[:, 0], np.where(a[:, 2] > 0, a[:, 2], np.nan), "s--", ms=2, lw=0.8, color=c, label=name + " HBM")
ax.set_xlabel("power-map column centre x (mm)"); ax.set_ylabel("max sensor temperature (°C)"); ax.legend(frameon=False, ncol=2, fontsize=6)
fig.tight_layout(); fig.savefig("fig/columns.png")
fig, ax = plt.subplots(figsize=(3.4, 1.9), dpi=300)
for v, lab, c in (("none", "baseline", "#888888"), (CAN, "canopy design", "#c8743c")):
    a = np.array(res(tag(-3.75, v))["gap_speed"]); ax.plot(a[:, 2] * 1e3, -a[:, 5], color=c, lw=1, label=lab)
ax.axvspan(1.5, 15.1, color="k", alpha=0.06); ax.axvspan(15.07, 25.08, color="#2a9d5c", alpha=0.08); ax.text(8.3, 0.62, "under gasket", ha="center"); ax.text(20, 0.62, "HBM dies", ha="center"); ax.set_ylim(0, 0.7)
ax.set_xlabel("z (mm)"); ax.set_ylabel("axial channel velocity (m/s)"); ax.legend(frameon=False, loc="lower center"); fig.tight_layout(); fig.savefig("fig/speed.png")
