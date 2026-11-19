"""Generate an OpenFOAM-12 conjugate unit-cell case for the baseline fin channel.

Cell (mm): x across pitch 0..0.1 (gap half 0..0.05, fin half 0.05..0.1, symmetry planes at both x ends),
y vertical: 0..2 copper base (heat flux in at y=0), 2..4 fin/gap, top y=4 adiabatic wall (gasket),
z along the flow, 0..L.
Solid heat capacity is made tiny: steady-state result does not depend on it, convergence is faster.
Usage: py make_unitcell.py [case_dir] [flux_W_m2] [Vgap_m_s] [L_mm]
"""
import os, shutil, sys

case = sys.argv[1] if len(sys.argv) > 1 else r"D:\Cold Plate Competition\cfd\unitcell"
q = float(sys.argv[2]) if len(sys.argv) > 2 else 4e5
V = float(sys.argv[3]) if len(sys.argv) > 3 else 0.347
L = float(sys.argv[4]) if len(sys.argv) > 4 else 24.6
TUT = r"C:\blueCFD-Core\2024\OpenFOAM-12\tutorials\multiRegion\CHT\heatedDuct"

if os.path.exists(case):
    shutil.rmtree(case)
for sub in ("system/fluid", "system/metal", "constant/fluid", "constant/metal", "0/fluid", "0/metal"):
    os.makedirs(os.path.join(case, sub))
for f in ("system/fvSolution", "system/functions", "system/fluid/fvSchemes", "system/fluid/fvSolution",
          "system/metal/fvSchemes", "system/metal/fvSolution", "constant/fluid/g",
          "constant/fluid/momentumTransport", "0/fluid/p", "0/fluid/p_rgh"):
    shutil.copy(os.path.join(TUT, f), os.path.join(case, f))

HDR = """FoamFile
{
    format      ascii;
    class       %s;
    location    "%s";
    object      %s;
}
"""
def w(path, cls, obj, body, loc=None):
    loc = loc or os.path.dirname(path).replace("\\", "/")
    with open(os.path.join(case, path), "w", newline="\n") as fh:
        fh.write(HDR % (cls, loc, obj) + body)

# ---------------------------------------------------------------- mesh
import os
_m = [int(v) for v in os.environ.get("UC_MESH", "10,6,12,50,150").split(",")]
NX_G, NX_F, NY_B, NY_F, NZ = _m
xs, ys = [0, 0.05, 0.1], [0, 2, 4]
verts = [(x, y, z) for z in (0, L) for y in ys for x in xs]
v = lambda ix, iy, iz: ix + 3 * iy + 9 * iz
def hexv(ix, iy):
    return [v(ix, iy, 0), v(ix + 1, iy, 0), v(ix + 1, iy + 1, 0), v(ix, iy + 1, 0),
            v(ix, iy, 1), v(ix + 1, iy, 1), v(ix + 1, iy + 1, 1), v(ix, iy + 1, 1)]
FACES = {"x0": (0, 4, 7, 3), "x1": (1, 2, 6, 5), "y0": (0, 1, 5, 4),
         "y1": (3, 7, 6, 2), "z0": (0, 3, 2, 1), "z1": (4, 5, 6, 7)}
blocks = {"B1": (0, 0, NX_G, NY_B, "metal"), "B2": (1, 0, NX_F, NY_B, "metal"),
          "B3": (0, 1, NX_G, NY_F, None), "B4": (1, 1, NX_F, NY_F, "metal")}
def face(b, f):
    hv = hexv(blocks[b][0], blocks[b][1])
    return "(" + " ".join(str(hv[i]) for i in FACES[f]) + ")"
patches = [
    ("fluidInlet", "patch", [("B3", "z0")]),
    ("metalInlet", "patch", [("B1", "z0"), ("B2", "z0"), ("B4", "z0")]),
    ("fluidOutlet", "patch", [("B3", "z1")]),
    ("metalOutlet", "patch", [("B1", "z1"), ("B2", "z1"), ("B4", "z1")]),
    ("metalBottom", "wall", [("B1", "y0"), ("B2", "y0")]),
    ("fluidTop", "wall", [("B3", "y1")]),
    ("metalTop", "wall", [("B4", "y1")]),
    ("xmin", "symmetryPlane", [("B1", "x0"), ("B3", "x0")]),
    ("xmax", "symmetryPlane", [("B2", "x1"), ("B4", "x1")]),
]
s = "convertToMeters 0.001;\n\nvertices\n(\n" + "".join("    (%g %g %g)\n" % t for t in verts) + ");\n\nblocks\n(\n"
for b, (ix, iy, nx, ny, zone) in blocks.items():
    s += "    hex (%s) %s(%d %d %d) simpleGrading (1 1 1)\n" % (
        " ".join(map(str, hexv(ix, iy))), (zone + " ") if zone else "", nx, ny, NZ)
s += ");\n\nedges ();\n\nboundary\n(\n"
for name, typ, fl in patches:
    s += "    %s\n    {\n        type %s;\n        faces\n        (\n" % (name, typ)
    s += "".join("            %s\n" % face(b, f) for b, f in fl) + "        );\n    }\n"
s += ");\n"
w("system/blockMeshDict", "dictionary", "blockMeshDict", s)

# ---------------------------------------------------------------- run control
Tin = 318.15
w("system/controlDict", "dictionary", "controlDict", """
application     foamMultiRun;
regionSolvers { fluid fluid; metal solid; }
startFrom       startTime;
startTime       0;
stopAt          endTime;
endTime         0.1;
deltaT          1e-5;
writeControl    adjustableRunTime;
writeInterval   0.05;
purgeWrite      2;
writeFormat     ascii;
writePrecision  8;
timeFormat      general;
timePrecision   6;
runTimeModifiable true;
adjustTimeStep  yes;
maxCo           1.0;
maxDi           1e9;
maxDeltaT       1e-3;
""")

# ---------------------------------------------------------------- properties (water ~50 C, copper)
w("constant/fluid/physicalProperties", "dictionary", "physicalProperties", """
thermoType
{
    type            heRhoThermo;
    mixture         pureMixture;
    transport       const;
    thermo          hConst;
    equationOfState rhoConst;
    specie          specie;
    energy          sensibleEnthalpy;
}
mixture
{
    specie { molWeight 18; }
    equationOfState { rho 988; }
    thermodynamics { Cp 4181; hf 0; }
    transport { mu 5.47e-4; Pr 3.57; }
}
""")
w("constant/metal/physicalProperties", "dictionary", "physicalProperties", """
thermoType
{
    type            heSolidThermo;
    mixture         pureMixture;
    transport       constIsoSolid;
    thermo          eConst;
    equationOfState rhoConst;
    specie          specie;
    energy          sensibleInternalEnergy;
}
mixture
{
    specie { molWeight 63.5; }
    equationOfState { rho 8960; }
    transport { kappa 380; }
    thermodynamics { hf 0; Cv 385; }
}
""")

# ---------------------------------------------------------------- fields
SCT = '    #includeEtc "caseDicts/setConstraintTypes"\n'
w("0/fluid/U", "volVectorField", "U", """
dimensions      [0 1 -1 0 0 0 0];
internalField   uniform (0 0 %g);
boundaryField
{
%s    fluidInlet  { type fixedValue; value uniform (0 0 %g); }
    fluidOutlet { type pressureInletOutletVelocity; value $internalField; }
    fluidTop    { type noSlip; }
    fluid_to_metal { type noSlip; }
}
""" % (V, SCT, V))
w("0/fluid/T", "volScalarField", "T", """
dimensions      [0 0 0 1 0 0 0];
internalField   uniform %g;
boundaryField
{
%s    fluidInlet  { type fixedValue; value $internalField; }
    fluidOutlet { type inletOutlet; value $internalField; inletValue $internalField; }
    fluidTop    { type zeroGradient; }
    fluid_to_metal { type coupledTemperature; value $internalField; }
}
""" % (Tin, SCT))
w("0/metal/T", "volScalarField", "T", """
dimensions      [0 0 0 1 0 0 0];
internalField   uniform %g;
boundaryField
{
%s    "metal(Inlet|Outlet|Top)" { type zeroGradient; }
    metalBottom
    {
        type            externalWallHeatFluxTemperature;
        mode            flux;
        q               uniform %g;
        kappaMethod     solidThermo;
        value           $internalField;
    }
    metal_to_fluid { type coupledTemperature; value $internalField; }
}
""" % (Tin, SCT, q))

# ---------------------------------------------------------------- steady-state (pseudo-time) numerics
if os.environ.get("UC_STEADY", "1") == "1":
    import re
    for reg in ("fluid", "metal"):
        p = os.path.join(case, "system", reg, "fvSchemes")
        t = open(p).read()
        t = re.sub(r"ddtSchemes\s*\{\s*default\s+\w+;", "ddtSchemes\n{\n    default         steadyState;", t)
        open(p, "w", newline="\n").write(t)
    p = os.path.join(case, "system", "fluid", "fvSolution")
    t = open(p).read()
    t = t[: t.index("PIMPLE")] + """PIMPLE
{
    momentumPredictor   yes;
    nOuterCorrectors    1;
    nCorrectors         2;
    nNonOrthogonalCorrectors 0;
    consistent          yes;
}

relaxationFactors
{
    equations
    {
        U               0.9;
        h               0.9;
    }
    fields
    {
        p_rgh           1;
        rho             1;
    }
}

// ************************************************************************* //
"""
    open(p, "w", newline="\n").write(t)
    c = open(os.path.join(case, "system", "controlDict")).read()
    c = re.sub(r"endTime\s+[^;]+;", "endTime 1500;", c)
    c = re.sub(r"deltaT\s+[^;]+;", "deltaT 1;", c)
    c = re.sub(r"writeInterval\s+[^;]+;", "writeInterval 500;", c)
    c = re.sub(r"adjustTimeStep\s+yes;", "adjustTimeStep no;", c)
    c = re.sub(r"writeControl\s+\w+;", "writeControl timeStep;", c)
    c = re.sub(r"purgeWrite\s+\d+;", "purgeWrite 2;", c)
    open(os.path.join(case, "system", "controlDict"), "w", newline="\n").write(c)
print("case written:", case, "flux", q, "V", V, "L", L)


