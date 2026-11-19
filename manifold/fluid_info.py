import cadquery as cq
DOM_y0, DOM_y1 = 7.5, 29.5
box = cq.importers.importStep("fluid_main.step")  # placeholder to load cadquery
parts = []
for k in ("flange", "manifold", "gasket", "fitting1", "fitting2"):
    parts.append(cq.importers.importStep(k + ".step").val())
dom = cq.Solid.makeBox(75, 22, 60, cq.Vector(-46, 7.5, -30))
u = parts[0]
for p in parts[1:]: u = u.fuse(p)
fl = sorted(dom.cut(u).Solids(), key=lambda s: -s.Volume())
pas = [s for s in fl if abs(s.BoundingBox().xmin + 40.08) < 0.1][0]
cq.exporters.export(cq.Workplane().add(pas), "fluid_passage.step")
print("passage vol %.1f" % pas.Volume())
for f in pas.Faces():
    bb = f.BoundingBox(); c = f.Center()
    if abs(bb.ymax - bb.ymin) < 1e-6 and abs(bb.ymin - DOM_y1) < 1e-6:
        print("TOP  area %.3f centre x %.3f z %.3f eqdia %.3f span x %.2f..%.2f z %.2f..%.2f" % (f.Area(), c.x, c.z, 2 * (f.Area() / 3.14159) ** .5, bb.xmin, bb.xmax, bb.zmin, bb.zmax))
    if abs(bb.ymax - bb.ymin) < 1e-6 and abs(bb.ymin - DOM_y0) < 1e-6:
        print("BOT  area %.1f span x %.2f..%.2f z %.2f..%.2f" % (f.Area(), bb.xmin, bb.xmax, bb.zmin, bb.zmax))
# horizontal sections through the passage
for y in (8.5, 10.0, 12.0, 15.0, 17.0, 19.0, 21.0, 25.0, 28.0):
    s = pas.intersect(cq.Solid.makeBox(75, 0.01, 60, cq.Vector(-46, y, -30)))
    for sol in s.Solids():
        bb = sol.BoundingBox(); print("  y=%5.1f piece area %8.2f x %.2f..%.2f z %.2f..%.2f" % (y, sol.Volume() / 0.01, bb.xmin, bb.xmax, bb.zmin, bb.zmax))
