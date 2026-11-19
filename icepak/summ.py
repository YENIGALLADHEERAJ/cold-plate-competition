import json, sys, glob, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from rtd import rtd
b = rtd("st2_x-3.75_none_d0")
for f in sorted(glob.glob("st2_x-3.75_*_d0_result.json")):
    t = f[:-12]; d = json.load(open(f))
    if "error" in d: print(t, "ERROR"); continue
    g, h, gp, hp = rtd(t)
    fo = 0.3*(b[0]-g)/(b[0]-45) + 0.7*(b[1]-h)/(b[1]-45)
    print("%-55s GPU %.2f HBM %.2f dP %5.0f Pa FoM %.3f" % (t, g, h, float(d["p_inlet"]["Mean"]), fo))
