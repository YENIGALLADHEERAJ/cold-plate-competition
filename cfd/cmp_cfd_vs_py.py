import numpy as np
from unitcell_march import solve_cell
r=solve_cell()
Tb=r["T_bottom"]; Tbulk=r["T_bulk"]
print("Python marching, same case: mean T_bottom %.3f C (%.2f K) ; T_bulk at exit %.3f C ; mean(T_bottom-T_bulk) %.3f K"%(Tb.mean(),Tb.mean()+273.15,Tbulk[-1],(Tb-Tbulk).mean()))
print("OpenFOAM mid mesh (8,5,8,24,80): mean T_bottom 326.142 K = %.3f C ; outlet area-avg T 325.112 K"%(326.142-273.15))
