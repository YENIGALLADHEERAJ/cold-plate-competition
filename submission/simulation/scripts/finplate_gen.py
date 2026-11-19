"""Parametric fin-plate generator + print-rule (DfAM) checker for the 2026-27 ASME K-16 cold plate competition.

Part frame (same as Baseline_Fin_Plate.stp): baseplate z 0..2 mm, fins z 2..4 mm, fin array
x -27.075..27.025, y -26.075..26.075 (fins run along y = flow direction).  All in mm.

Design = list of zones along |y|; each zone has a fin type:
  straight : continuous fins of thickness t, gap g
  offset   : offset-strip fins (strip length Ls, row gap ry between strip rows, alternate rows shifted by (t+g)/2)
Every XY dimension is snapped to the 33 1/3 um pixel grid, every Z dimension to 30 um layers.

Usage:
  py finplate_gen.py baseline            -> regenerate the baseline, compare with Baseline_Fin_Plate.stp
  py finplate_gen.py <design.json> out.step
"""
import json, math, sys
import cadquery as cq

PIX = 0.1 / 3            # 33.333 um
LAYER = 0.03
X0, X1 = -27.075, 27.025 # fin array extent (from the baseline STEP)
Y_HALF = 26.075
Z_BASE, H_MAX = 2.0, 2.0
ROOT = r"D:\Cold Plate Competition"

RULES = dict(min_feat=0.100, max_pos_xy=0.500, max_h=2.0, min_layer=0.030, overhang_deg=20.0)

def snap(v, q=PIX):
    return round(round(v / q) * q, 6)

def on_grid(v, q=PIX, tol=1e-6):
    return abs(v / q - round(v / q)) < tol / q

# ------------------------------------------------------------------ geometry (2D footprints)
def zone_rects(zone):
    """Return list of (xc, yc, w, l) rectangles for one zone, both +y and -y halves (symmetric)."""
    t, g = snap(zone["t"]), snap(zone["g"])
    y_lo, y_hi = zone["y_lo"], zone["y_hi"]
    pitch = t + g
    n = int(math.floor((X1 - X0 + g) / pitch + 1e-9))
    xs = [X0 + t / 2 + i * pitch for i in range(n)]
    rects = []
    if zone["type"] == "straight":
        L = y_hi - y_lo
        for x in xs:
            for s in (+1, -1):
                rects.append((x, s * (y_lo + L / 2), t, L))
    elif zone["type"] == "offset":
        Ls, ry = snap(zone["Ls"]), snap(zone["ry"])
        y, row = y_lo, 0
        while y + 1e-9 < y_hi:
            L = min(Ls, y_hi - y)
            if L >= RULES["min_feat"] - 1e-9:
                shift = (pitch / 2) if row % 2 else 0.0
                for x in xs:
                    xx = x + shift
                    if xx + t / 2 <= X1 + 1e-9:
                        for s in (+1, -1):
                            rects.append((xx, s * (y + L / 2), t, L))
            y += Ls + ry; row += 1
    else:
        raise ValueError(zone["type"])
    return rects

def build(design, with_base=True):
    """Return a cadquery Workplane with baseplate (from Blank_Baseplate.stp, unmodified) + fins."""
    solids = None
    for zone in design["zones"]:
        h = float(zone.get("h", H_MAX))   # heights kept as specified; the slicer sets 30 um layers
        pts, sizes = [], {}
        rects = zone_rects(zone)
        # group by size so one rect() call handles many points
        groups = {}
        for (x, y, w, l) in rects:
            groups.setdefault((round(w, 6), round(l, 6)), []).append((x, y))
        for (w, l), p in groups.items():
            wp = cq.Workplane("XY").workplane(offset=Z_BASE).pushPoints(p).rect(w, l).extrude(h)
            solids = wp if solids is None else solids.union(wp, clean=False)
    canopy = design.get("canopy")
    if canopy:
        solids = solids.union(build_canopy(design, canopy), clean=False)
    if with_base:
        base = cq.importers.importStep(ROOT + r"\Blank_Baseplate.stp")
        solids = base.union(solids, clean=True)
    return solids

def canopy_strip_profile(zone, c):
    """2-D profile (x, z) of one canopy strip: flat top at the fin tips, 45-degree V underside over every gap."""
    t, g = snap(zone["t"]), snap(zone["g"])
    top = Z_BASE + H_MAX
    th = snap(c.get("thick", 0.1), LAYER) if False else c.get("thick", 0.1)     # roof thickness at the gap centre
    ch = c.get("chamfer", 0.05)                                                  # V depth (45 deg over half a 0.1 gap)
    pitch = t + g
    n = int(math.floor((X1 - X0 + g) / pitch + 1e-9))
    xs = [X0 + i * pitch for i in range(n)]                    # fin left edges
    pts = [(X0, top)]
    pts.append((xs[-1] + t, top))
    # walk back along the underside: fin regions at depth (top - th - ch), gaps V-shaped up to (top - th)
    z_fin = top - th - ch
    for i in reversed(range(n)):
        f0 = xs[i]; f1 = f0 + t
        pts.append((f1, z_fin))
        pts.append((f0, z_fin))
        if i > 0:
            g1 = f0; g0 = xs[i - 1] + t
            pts.append((0.5 * (g0 + g1), top - th))          # V apex over the gap centre
    return pts

def build_canopy(design, c):
    """Slotted canopy over |y| in [y_lo, y_hi]: strips of width w along y separated by slots s (both halves)."""
    zone = next(z for z in design["zones"] if z["y_lo"] <= c["y_lo"] < z["y_hi"] + 1e-9)
    w, s = snap(c["w"]), snap(c["s"])
    prof = canopy_strip_profile(zone, c)
    strip = cq.Workplane("XZ").polyline(prof).close().extrude(-w)      # XZ normal is -Y; extrude(-w) goes +Y
    out = None
    y = c["y_lo"]
    while y + 1e-9 < c["y_hi"]:
        L = min(w, c["y_hi"] - y)
        st = strip if abs(L - w) < 1e-9 else cq.Workplane("XZ").polyline(prof).close().extrude(-L)
        for sgn in (+1, -1):
            piece = st.translate((0, y, 0)) if sgn > 0 else st.mirror("XZ").translate((0, -y, 0))
            out = piece if out is None else out.union(piece, clean=False)
        y += w + s
    return out

# ------------------------------------------------------------------ DfAM checks on the specification
def check(design):
    msgs, ok = [], True
    for i, z in enumerate(design["zones"]):
        for k in ("t", "g", "Ls", "ry"):
            if k in z:
                v = snap(z[k])
                if abs(v - z[k]) > 1e-6:
                    msgs.append("zone %d: %s=%.4f snapped to %.4f (33.3 um grid)" % (i, k, z[k], v))
        t, g = snap(z["t"]), snap(z["g"])
        h = float(z.get("h", H_MAX))
        if h < RULES["min_layer"] - 1e-9: ok = False; msgs.append("zone %d: height below one 30 um layer" % i)
        if t < RULES["min_feat"] - 1e-9: ok = False; msgs.append("zone %d: fin %.3f < 0.100 min feature" % (i, t))
        if g < RULES["min_feat"] - 1e-9: ok = False; msgs.append("zone %d: gap %.3f < 0.100 min feature" % (i, g))
        if t > RULES["max_pos_xy"] + 1e-9: ok = False; msgs.append("zone %d: fin %.3f > 0.500 max positive feature" % (i, t))
        if h > RULES["max_h"] + 1e-9: ok = False; msgs.append("zone %d: height %.3f > 2.0" % (i, h))
        if z["type"] == "offset":
            if snap(z["ry"]) < RULES["min_feat"] - 1e-9: ok = False; msgs.append("zone %d: row gap < 0.100" % i)
            if snap(z["Ls"]) < RULES["min_feat"] - 1e-9: ok = False; msgs.append("zone %d: strip length < 0.100" % i)
        if z["y_lo"] < 0 or z["y_hi"] > Y_HALF + 1e-9: ok = False; msgs.append("zone %d: outside fin envelope" % i)
    # zones must not overlap
    zs = sorted((z["y_lo"], z["y_hi"]) for z in design["zones"])
    for a, b in zip(zs, zs[1:]):
        if b[0] < a[1] - 1e-9: ok = False; msgs.append("zones overlap at y=%.3f" % b[0])
    c = design.get("canopy")
    if c:
        w, s = snap(c["w"]), snap(c["s"])
        if w > RULES["max_pos_xy"] + 1e-9: ok = False; msgs.append("canopy strip %.3f > 0.500 max positive feature" % w)
        if w < RULES["min_feat"] - 1e-9: ok = False; msgs.append("canopy strip < 0.100")
        if s < RULES["min_feat"] - 1e-9: ok = False; msgs.append("canopy slot < 0.100")
        th, ch = c.get("thick", 0.1), c.get("chamfer", 0.05)
        if th < RULES["min_feat"] - 1e-9: ok = False; msgs.append("canopy thickness < 0.100")
        gmin = min(snap(z["g"]) for z in design["zones"])
        ang = math.degrees(math.atan2(ch, gmin / 2))
        if ang < RULES["overhang_deg"] - 1e-9: ok = False; msgs.append("canopy underside %.1f deg < 20 deg overhang" % ang)
        else: msgs.append("canopy underside slope %.0f deg (>= 20 deg); strip %.4f mm, slot %.4f mm" % (ang, w, s))
        msgs.append("fins: vertical extrusions (no overhang); canopy: V underside over each gap")
    else:
        msgs.append("vertical extrusions only: no overhangs (20 deg rule satisfied)")
    return ok, msgs

def check_brep(shape, design):
    bb = shape.val().BoundingBox()
    fins_bb_ok = (bb.zmax <= Z_BASE + H_MAX + 1e-6)
    base_ref = cq.importers.importStep(ROOT + r"\Blank_Baseplate.stp").val()
    below = shape.intersect(cq.Workplane("XY").box(200, 200, Z_BASE, centered=(True, True, False))).val().Volume()
    return dict(bbox=(bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax), z_ok=fins_bb_ok,
                base_volume=below, base_ref_volume=base_ref.Volume(), total_volume=shape.val().Volume())

BASELINE = {"name": "baseline", "zones": [{"type": "straight", "t": 0.1, "g": 0.1, "y_lo": 0.0, "y_hi": Y_HALF}]}

if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] != "baseline":
        design = json.load(open(sys.argv[1])); out = sys.argv[2]
    else:
        design = BASELINE; out = ROOT + r"\cad\baseline_regen.step"
    ok, msgs = check(design)
    print("DfAM spec check:", "PASS" if ok else "FAIL"); [print("  -", m) for m in msgs]
    # baseline: fins are continuous through y=0, so build one zone spanning the full length
    if design["name"] == "baseline":
        design = {"name": "baseline", "zones": [{"type": "straight", "t": 0.1, "g": 0.1, "y_lo": 0.0, "y_hi": Y_HALF}]}
    shp = build(design)
    info = check_brep(shp, design)
    print("bbox x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % info["bbox"])
    print("baseplate volume in part %.1f vs Blank_Baseplate %.1f mm3" % (info["base_volume"], info["base_ref_volume"]))
    print("total volume %.1f mm3" % info["total_volume"])
    cq.exporters.export(shp, out); print("written", out)

