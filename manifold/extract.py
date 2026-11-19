"""Clip the manifold-side parts of Assembly.stp to the flow domain and find the fluid volume.
Writes clipped solids (STEP) for Icepak and reports the fluid passages + port openings."""
import cadquery as cq
from OCP.STEPCAFControl import STEPCAFControl_Reader
from OCP.XCAFDoc import XCAFDoc_DocumentTool
from OCP.TDocStd import TDocStd_Document
from OCP.TCollection import TCollection_ExtendedString
from OCP.TDF import TDF_LabelSequence
from OCP.TDataStd import TDataStd_Name
DOM = dict(x0=-46.0, x1=29.0, y0=7.5, y1=29.5, z0=-30.0, z1=30.0)
doc = TDocStd_Document(TCollection_ExtendedString("doc"))
r = STEPCAFControl_Reader(); r.SetNameMode(True); r.ReadFile(r"D:\Cold Plate Competition\Assembly.stp"); r.Transfer(doc)
st = XCAFDoc_DocumentTool.ShapeTool_s(doc.Main())
top = TDF_LabelSequence(); st.GetFreeShapes(top)
comps = TDF_LabelSequence(); st.GetComponents_s(top.Value(1), comps)
def name(l):
    a = TDataStd_Name(); return a.Get().ToExtString() if l.FindAttribute(TDataStd_Name.GetID_s(), a) else "?"
want = {"FLANGE": "flange", "MANIFOLD": "manifold", "FIN_GASKETS_V1": "gasket"}
box = cq.Solid.makeBox(DOM["x1"] - DOM["x0"], DOM["y1"] - DOM["y0"], DOM["z1"] - DOM["z0"], cq.Vector(DOM["x0"], DOM["y0"], DOM["z0"]))
solids = {}; nfit = 0
for i in range(1, comps.Length() + 1):
    l = comps.Value(i); n = name(l); shp = cq.Shape.cast(st.GetShape_s(l))
    key = want.get(n)
    if n.startswith("53525K16"): nfit += 1; key = "fitting%d" % nfit
    if key:
        c = shp.intersect(box)
        if c.Volume() > 1e-6:
            solids[key] = c; cq.exporters.export(cq.Workplane().add(c), key + ".step")
            bb = c.BoundingBox(); print("%-9s clipped vol %9.1f  x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (key, c.Volume(), bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
allsol = None
for s in solids.values(): allsol = s if allsol is None else allsol.fuse(s)
fluid = box.cut(allsol)
parts = sorted(fluid.Solids(), key=lambda s: -s.Volume())
print("fluid pieces:", len(parts))
for k, p in enumerate(parts[:6]):
    bb = p.BoundingBox(); print("  piece %d vol %9.1f x %.2f..%.2f y %.2f..%.2f z %.2f..%.2f" % (k, p.Volume(), bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax))
main = parts[0]; cq.exporters.export(cq.Workplane().add(main), "fluid_main.step")
print("openings on the domain top (y = %.1f):" % DOM["y1"])
for f in main.Faces():
    c = f.Center(); bb = f.BoundingBox()
    if abs(bb.ymin - DOM["y1"]) < 1e-6 and abs(bb.ymax - DOM["y1"]) < 1e-6:
        print("  face area %.3f mm2 centre x %.3f z %.3f  (equiv dia %.3f mm) span x %.2f..%.2f z %.2f..%.2f" % (f.Area(), c.x, c.z, 2 * (f.Area() / 3.14159265) ** 0.5, bb.xmin, bb.xmax, bb.zmin, bb.zmax))
print("faces on the domain bottom (y = 7.5), i.e. where the fin plate is:")
for f in main.Faces():
    bb = f.BoundingBox()
    if abs(bb.ymin - DOM["y0"]) < 1e-6 and abs(bb.ymax - DOM["y0"]) < 1e-6:
        print("  bottom face area %.1f  x %.2f..%.2f z %.2f..%.2f" % (f.Area(), bb.xmin, bb.xmax, bb.zmin, bb.zmax))
