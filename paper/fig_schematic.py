import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, FancyArrowPatch
fig, ax = plt.subplots(figsize=(3.5, 1.9), dpi=300)
cu, fin, gas, chip, tim = "#c8743c", "#e0a070", "#9a9a9a", "#4a6fa5", "#d8c060"
ax.add_patch(Rectangle((-26.6, 0), 53.2, 2, color=cu))                       # baseplate
ax.add_patch(Rectangle((-27, 2), 54, 2, color=fin, alpha=0.55))               # fin layer
for s in (-1, 1):
    ax.add_patch(Rectangle((s*1.5 if s>0 else -15.1, 4), 13.6, 1.4, color=gas))   # gasket
    z = 15.1
    while z < 25.0:
        a = s*z if s>0 else -z-0.4667
        ax.add_patch(Rectangle((a, 3.9), 0.4667, 0.1, color=cu)); z += 0.5667
ax.add_patch(Rectangle((-15, -0.9), 30, 0.7, color=chip)); ax.text(0, -0.55, "GPU1|GPU2", ha="center", va="center", fontsize=5, color="w")
for z0 in (15.07, -25.08):
    ax.add_patch(Rectangle((z0, -0.9), 10.01, 0.7, color=chip)); ax.text(z0+5, -0.55, "HBM", ha="center", va="center", fontsize=5, color="w")
ax.add_patch(Rectangle((-26, -0.2), 52, 0.2, color=tim))
kw = dict(arrowstyle="-|>", mutation_scale=6, color="#1060c0", lw=0.8)
for s in (-1, 1):
    for z in (17, 20, 23):
        ax.add_patch(FancyArrowPatch((s*z, 6.6), (s*z, 4.2), **kw))
    ax.add_patch(FancyArrowPatch((s*15.5, 3.0), (s*2.5, 3.0), **kw))
ax.add_patch(FancyArrowPatch((0, 3.6), (0, 6.6), **dict(kw, color="#c03020")))
ax.text(0, 6.9, "outlet slot", ha="center", fontsize=5.5, color="#c03020")
ax.text(20, 7.0, "inlet plenum", ha="center", fontsize=5.5, color="#1060c0"); ax.text(-20, 7.0, "inlet plenum", ha="center", fontsize=5.5, color="#1060c0")
ax.text(-8.3, 4.7, "gasket", ha="center", fontsize=5); ax.text(8.3, 4.7, "gasket", ha="center", fontsize=5)
ax.text(20, 1.0, "Cu baseplate", ha="center", fontsize=5, color="w"); ax.text(-8, 2.5, "fins 0.1/0.1 mm", ha="center", fontsize=5)
ax.annotate("slotted canopy\n0.467/0.1 mm", xy=(22, 4.0), xytext=(22, 5.3), fontsize=5, ha="center", arrowprops=dict(arrowstyle="-", lw=0.4))
ax.set_xlim(-27.5, 27.5); ax.set_ylim(-1.2, 7.6); ax.set_xlabel("z (mm), along the fins", fontsize=6)
ax.set_yticks([]); ax.tick_params(labelsize=5)
for sp in ("top", "right", "left"): ax.spines[sp].set_visible(False)
fig.tight_layout(); fig.savefig("fig/schematic.png")
