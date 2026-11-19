import numpy as np, plate_model as pm
canopy = lambda z: True if z*1e3 >= 25.0 else (((z*1e3 - 15.1) % 0.56667) >= 0.46667)
for d in ("side_in","center_in"):
    out={}
    for name,mask in (("base",None),("canopy",canopy)):
        pm.OPEN_MASK = mask
        out[name]=pm.run(direction=d, dxy=0.5, verbose=False)
    b,c=out["base"],out["canopy"]
    print("%-9s base GPU %.1f HBM %.1f dP %.2f | canopy GPU %.1f HBM %.1f dP %.2f | FoM %.3f" % (d,b["T_GPU"],b["T_HBM"],b["dP_psi"],c["T_GPU"],c["T_HBM"],c["dP_psi"],pm.fom(c,b)))
