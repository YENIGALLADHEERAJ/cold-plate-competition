import json, cadquery as cq
import finplate_gen as fg
d = json.load(open("design_canopy_A.json"))
ok, msgs = fg.check(d); print("DfAM:", "PASS" if ok else "FAIL"); [print("  -", m) for m in msgs]
prof = fg.canopy_strip_profile(d["zones"][0], d["canopy"])
print("profile vertices:", len(prof), "first", prof[:3], "last", prof[-3:])
w = fg.snap(d["canopy"]["w"])
st = cq.Workplane("XZ").polyline(prof).close().extrude(-w)
bb = st.val().BoundingBox()
print("one strip bbox x %.3f..%.3f y %.4f..%.4f z %.3f..%.3f  volume %.4f mm3 valid %s" % (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zmin, bb.zmax, st.val().Volume(), st.val().isValid()))
