"""Parse ASME_K16_GPU_HBM_Power_Maps.xlsx into per-chip 2x2 mm cell arrays and plan-view positions.

Plan view convention (matches the sheet: H1-H4 on top, GPU1|GPU2 middle, H5-H8 bottom, x to the right):
  x in mm, z in mm (+z = top of the sheet).  Chip x/z extents come from Assembly.stp.
The assembly is mirror-symmetric in x and z for the power map, so the sign convention does not change results.
"""
import re, zipfile
import xml.etree.ElementTree as ET
import numpy as np

XLSX = r"D:\Cold Plate Competition\ASME_K16_GPU_HBM_Power_Maps.xlsx"
NS = {"m": "http://schemas.openxmlformats.org/spreadsheetml/2006/main"}

def _grid():
    z = zipfile.ZipFile(XLSX)
    ss = []
    for si in ET.fromstring(z.read("xl/sharedStrings.xml")).findall("m:si", NS):
        ss.append("".join(t.text or "" for t in si.iter("{%s}t" % NS["m"])))
    def colnum(ref):
        n = 0
        for ch in re.match(r"[A-Z]+", ref).group():
            n = n * 26 + ord(ch) - 64
        return n
    g = {}
    for r in ET.fromstring(z.read("xl/worksheets/sheet1.xml")).find("m:sheetData", NS):
        for c in r:
            v = c.find("m:v", NS)
            if v is not None:
                g[(int(r.get("r")), colnum(c.get("r")))] = ss[int(v.text)] if c.get("t") == "s" else v.text
    return g

def _block(g, r0, r1, c0, c1):
    return np.array([[float(g[(r, c)]) for c in range(c0, c1 + 1)] for r in range(r0, r1 + 1)])

def chips():
    """Return list of dicts: name, kind, x0, z_top (mm), W (rows x cols array, W per 2x2 mm cell)."""
    g = _grid()
    out = []
    hbm_x0 = [-25.15, -13.00, 1.00, 13.15]
    for i, (c0, c1) in enumerate([(3, 8), (10, 15), (17, 22), (24, 29)]):
        out.append(dict(name="H%d" % (i + 1), kind="HBM", x0=hbm_x0[i], z_top=25.08, W=_block(g, 15, 19, c0, c1)))
        out.append(dict(name="H%d" % (i + 5), kind="HBM", x0=hbm_x0[i], z_top=-15.07, W=_block(g, 37, 41, c0, c1)))
    out.append(dict(name="GPU1", kind="GPU", x0=-26.08, z_top=15.0, W=_block(g, 21, 35, 3, 15)))
    out.append(dict(name="GPU2", kind="GPU", x0=0.07, z_top=15.0, W=_block(g, 21, 35, 17, 29)))
    return out

def column_rows(x_mm):
    """Per-row heat of the chips crossing the vertical line x = x_mm.
    Returns {'gpu': [(z_hi, z_lo, W_cell)], 'hbm_top': [...], 'hbm_bot': [...]} (z in mm, W per 2x2 mm cell)."""
    out = {"gpu": [], "hbm_top": [], "hbm_bot": []}
    for c in chips():
        ncol = c["W"].shape[1]
        if not (c["x0"] <= x_mm < c["x0"] + 2 * ncol):
            continue
        col = int((x_mm - c["x0"]) // 2)
        key = "gpu" if c["kind"] == "GPU" else ("hbm_top" if c["z_top"] > 0 else "hbm_bot")
        for r in range(c["W"].shape[0]):
            out[key].append((c["z_top"] - 2 * r, c["z_top"] - 2 * r - 2, float(c["W"][r, col])))
    return out

if __name__ == "__main__":
    tot = 0
    for c in chips():
        p = c["W"].sum(); tot += p
        print("%-5s %-3s x0 %7.2f z_top %6.2f  cells %2dx%2d  power %7.1f W  peak %5.1f W/cm2" %
              (c["name"], c["kind"], c["x0"], c["z_top"], c["W"].shape[1], c["W"].shape[0], p, c["W"].max() / 0.04))
    print("total power %.1f W (sheet says 1492.8)" % tot)
