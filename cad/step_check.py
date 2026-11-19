import time, cadquery as cq
t0 = time.time()
s = cq.importers.importStep(r"D:\Cold Plate Competition\cad\canopy_A.step")
sol = s.solids().vals()
print("import %.0f s; solids: %d" % (time.time() - t0, len(sol)))
v = sum(x.Volume() for x in sol); print("total volume %.1f mm3 (generator reported 14800.6)" % v)
print("valid:", all(x.isValid() for x in sol))
bb = s.val().BoundingBox(); print("bbox x %.3f..%.3f y %.3f..%.3f z %.3f..%.3f" % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
# section checks: solid area at canopy height (z=3.95) inside and outside the canopy band, and at mid fin height
for zz, lab in ((3.0, "mid fin"), (3.95, "canopy layer")):
    sec = s.intersect(cq.Workplane("XY").box(200, 200, 0.002).translate((0, 0, zz)))
    A = sec.val().Volume() / 0.002
    print("solid area at z=%.2f (%s): %.1f mm2" % (zz, lab, A))
for y0, y1, lab in ((15.2, 24.9, "canopy band"), (3, 14, "gasket zone")):
    box = cq.Workplane("XY").box(54.1, y1 - y0, 0.002).translate((-0.025, 0.5 * (y0 + y1), 3.95))
    A = s.intersect(box).val().Volume() / 0.002
    print("  %s at z=3.95: solid fraction %.2f" % (lab, A / (54.1 * (y1 - y0))))
