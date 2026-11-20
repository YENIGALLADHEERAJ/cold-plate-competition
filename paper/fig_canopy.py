"""Figure: (a) 3-D view of a patch of the canopy_A fin plate (CadQuery geometry, same rules as cad/finplate_gen.py),
(b) section across the fins through one canopy strip showing the self-supporting 45-deg V underside."""
import numpy as np, cadquery as cq
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
T, G, H = 0.1, 0.1, 2.0                    # fin, gap, height (mm)
W, S, TH, CH = 0.46667, 0.1, 0.1, 0.05     # strip width, slot, roof thickness at gap centre, V depth
NF, ZL = 12, 2.4                            # fins in the patch, patch length along z
pitch = T + G
# geometry: fins along z (CadQuery: x across, y up, z along)
solid = cq.Workplane("XY").box(NF * pitch - G, 0.3, ZL, centered=False).translate((0, -0.3, 0))
for i in range(NF):
    solid = solid.union(cq.Workplane("XY").box(T, H, ZL, centered=False).translate((i * pitch, 0, 0)))
def strip_profile():
    pts = [(0, H), ((NF - 1) * pitch + T, H)]
    for i in reversed(range(NF)):
        f0 = i * pitch; f1 = f0 + T
        pts += [(f1, H - TH - CH), (f0, H - TH - CH)]
        if i > 0: pts.append((0.5 * ((i - 1) * pitch + T + f0), H - TH))
    return pts
z = 0.1
while z + W <= ZL + 1e-9:
    st = cq.Workplane("XY").polyline(strip_profile()).close().extrude(W).translate((0, 0, z))
    solid = solid.union(st); z += W + S
shape = solid.val()
vs, tris = shape.tessellate(0.005)
V = np.array([[v.x, v.z, v.y] for v in vs])            # plot axes: x across, (z along) as y, height as z
F = [V[list(t)] for t in tris]
light = np.array([-0.4, -0.5, 0.75]); light /= np.linalg.norm(light)
cols = []
for f in F:
    n = np.cross(f[1] - f[0], f[2] - f[0]); nn = np.linalg.norm(n); n = n / nn if nn > 0 else n
    s = 0.35 + 0.65 * abs(np.dot(n, light))
    cols.append((0.80 * s, 0.47 * s, 0.24 * s))
fig = plt.figure(figsize=(3.45, 3.3), dpi=300)
ax = fig.add_subplot(2, 1, 1, projection="3d")
ax.add_collection3d(Poly3DCollection(F, facecolors=cols, edgecolors="none"))
ax.set_xlim(0, NF * pitch); ax.set_ylim(0, ZL); ax.set_zlim(-0.3, 2.1)
ax.set_box_aspect((NF * pitch, ZL, 2.4)); ax.view_init(elev=32, azim=-62); ax.set_axis_off()
ax.text2D(0.0, 0.95, "(a)", transform=ax.transAxes, fontsize=7, weight="bold")
ax.text2D(0.80, 0.62, "canopy:\n0.467 mm strips\n0.1 mm slots", transform=ax.transAxes, fontsize=5.5)
ax.text2D(-0.02, 0.12, "fins 0.1 mm,\ngaps 0.1 mm,\n2 mm tall", transform=ax.transAxes, fontsize=5.5)
# (b) section across the fins through a strip
bx = fig.add_subplot(2, 1, 2)
cu = "#c8743c"
for i in range(4):
    bx.add_patch(plt.Rectangle((i * pitch, 1.5), T, 0.5, color=cu))
prof = [(p[0], p[1]) for p in strip_profile() if p[0] <= 3 * pitch + T + 1e-9]
xs = [0, 3 * pitch + T] + [p[0] for p in prof[2:]]
sec = [(0, H), (3 * pitch + T, H)] + [p for p in strip_profile()[2:] if p[0] <= 3 * pitch + T + 1e-9]
bx.add_patch(plt.Polygon(sec, closed=True, color=cu))
bx.annotate("", xy=(0.15, H - TH), xytext=(0.15, H), arrowprops=dict(arrowstyle="<->", lw=0.5))
bx.text(0.158, H - 0.06, "0.1", fontsize=5)
bx.annotate("45°", xy=(0.125, H - TH - CH + 0.025), xytext=(0.33, 1.72), fontsize=5.5, arrowprops=dict(arrowstyle="-", lw=0.4))
bx.annotate("gap 0.1", xy=(0.15, 1.6), xytext=(0.36, 1.55), fontsize=5.5, arrowprops=dict(arrowstyle="-", lw=0.4))
bx.text(0.02, 1.52, "fin", fontsize=5.5, color="w")
bx.text(0.0, 2.04, "(b) section through a canopy strip (mm)", fontsize=6)
bx.set_xlim(-0.02, 3 * pitch + T + 0.02); bx.set_ylim(1.5, 2.1); bx.set_aspect("equal"); bx.axis("off")
fig.subplots_adjust(left=0.02, right=0.98, top=0.99, bottom=0.01, hspace=0.02)
fig.savefig("fig/canopy_cad.png")
print("ok", len(F), "triangles")
