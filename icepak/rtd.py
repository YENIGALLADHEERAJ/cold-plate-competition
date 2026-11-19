"""RTD-cell (2 mm row) maxima from an st2 die-face export.  Usage: py rtd.py <tag> [...]"""
import sys, numpy as np
HERE = r"D:\Cold Plate Competition\icepak"
def rtd(tag):
    d = np.array([[float(v) for v in l.split()] for l in open(r"%s\%s_die.fld" % (HERE, tag)) if l[:1] in "-0123456789"])
    z, T = d[:, 2] * 1e3, d[:, 3]
    rows_g = [(15.0 - 2 * k - 2, 15.0 - 2 * k) for k in range(8)]           # GPU rows z 15..-1 (only z>0 present)
    rows_h = [(25.08 - 2 * k - 2, 25.08 - 2 * k) for k in range(5)]
    def mx(rows):
        best = -1e9
        for lo, hi in rows:
            m = (z > max(lo, 0)) & (z < hi)
            if m.any(): best = max(best, T[m].mean())
        return best
    return mx(rows_g), mx(rows_h), T[z < 15].max(), T[(z > 15.07) & (z < 25.08)].max()
if __name__ == "__main__":
    for t in sys.argv[1:]:
        g, h, gp, hp = rtd(t); print("%-45s RTD GPU %.2f HBM %.2f | point GPU %.2f HBM %.2f" % (t, g, h, gp, hp))
