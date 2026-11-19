"""Reduced-order full-plate model of the cold plate (NOT CFD; use to compare designs and find limits).

Physics
  * Hydraulics (1-D per fin channel, along z, symmetric halves): flow enters/leaves the open HBM-zone fins from
    the top (entry/exit loss K), runs along the fins under the gasket zone to/from the central slot.
  * Coolant temperature marched along each channel (inflow at T_in, or outflow from the slot).
  * 3-D conduction in a stack: Si die (heat source at the face away from the cold plate) -> TIM -> Cu baseplate,
    Robin boundary at the baseplate top with h_eff from the conjugate unit-cell solver (unitcell_march.py).
Assumptions are listed in ASSUMPTIONS below and printed with every run.
"""
import functools
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

from powermap import chips as load_chips
from unitcell_march import solve_cell

# ------------------------------------------------------------------ constants / assumptions
RHO, CP, MU, K_W = 988.0, 4181.0, 5.47e-4, 0.64     # water at ~50 C
T_IN = 45.0
Q_TOT = 2.25e-3 / 60.0                              # m3/s
H_FIN = 2.0e-3
Z_SLOT, Z_OPEN, Z_END = 1.5e-3, 15.1e-3, 26.075e-3  # sealed zone [slot, open], open zone [open, end]
X_HALF, Z_HALF = 27.0, 26.0                          # model extent (mm); fin array is 54.1 x 52.15
K_IN = 3.0                                           # entry loss of the open fin tops, calibrated to the Icepak slice (icepak/slice.py)
OPEN_MASK = None                                     # optional f(z[m]) -> bool: fin tops open to the plenum (default: z >= Z_OPEN)
H_SCALE = 1.0                                        # h_eff calibration vs Icepak: straight channel 52.70 C (Icepak) vs 52.66 C (unitcell_march); slice T(z) best matched at 1.0-1.1 (OpenFOAM suggested 0.88)
K_CU, K_SI, K_TIM = 390.0, 120.0, 20.0
T_SI, T_TIM, T_CU = 0.70e-3, 0.20e-3, 2.0e-3
DP_MANIFOLD_PSI = 0.15                               # ports + slot + fittings (placeholder; needs CFD)
PSI = 6894.757
ASSUMPTIONS = [
    "uniform flow split across the 270 gaps (no x-maldistribution from the plenum)",
    "flow enters/leaves the open-zone fins through the top opening with loss K=%.1f" % K_IN,
    "h_eff from the developed conjugate unit cell (constant-property laminar water at ~50 C)",
    "Si die 0.7 mm (k=120) with heat generated on the face away from the cold plate",
    "TIM 0.2 mm k=20 over chip footprints only; no TIM/die between chips (adiabatic)",
    "manifold/port pressure drop is a placeholder of %.2f psi" % DP_MANIFOLD_PSI,
]

# ------------------------------------------------------------------ fin channel properties
@functools.lru_cache(maxsize=None)
def channel_props(g_um, t_um, h_um=2000):
    """Properties of a straight fin channel with gap g and fin thickness t (micrometres)."""
    g, t, h = g_um * 1e-6, t_um * 1e-6, h_um * 1e-6
    V = 0.347 * (0.1e-3 * 2e-3) / (g * h)            # same flow per channel as the baseline
    r = solve_cell(b=g / 2, tf_half=t / 2, H=h, V=V, nz=250, nxf=16, nxs=16, nyb=30, nyf=30, verbose=False)
    z, Tbt, Tb = r["z"], r["T_basetop"], r["T_bulk"]
    hh = 4e5 / (Tbt - Tb)
    m = z > 5e-3
    Dh = 2 * g * h / (g + h)
    return dict(g=g, t=t, pitch=g + t, h_eff=float(hh[m].mean()), fRe=float(r["fRe"]), Dh=Dh, A=g * h)

# ------------------------------------------------------------------ hydraulics
def solve_hydraulics(zgrid, geom, K=K_IN):
    """geom(z) -> dict(g, pitch, fRe, Dh, A).  Flow per channel q(z) [m3/s] toward the centre, pressure p(z) [Pa, 0 = plenum],
    and the fin pressure drop [Pa].  The outward (centre-inlet) case has identical magnitudes."""
    n_gap = int(round(54.1e-3 / geom(zgrid[0])["pitch"] - 0.5))   # 270 for the 0.2 mm baseline pitch
    q_half = Q_TOT / 2 / n_gap
    dz = zgrid[1] - zgrid[0]
    Rp = np.array([geom(z)["fRe"] * MU / (2 * geom(z)["Dh"] ** 2 * geom(z)["A"]) for z in zgrid])  # dp/dz per unit q
    gw = np.array([geom(z)["g"] for z in zgrid])
    is_open = np.array([(OPEN_MASK(z) if OPEN_MASK else True) and z >= Z_OPEN for z in zgrid])
    first = int(np.argmax(is_open)) if is_open.any() else len(zgrid) - 1
    open_i = np.arange(first, len(zgrid))           # march region (inflow only where is_open)
    sealed_i = np.arange(0, first)
    gw = gw * is_open                               # no inflow under roofed (closed) fin tops

    def wall_flow(p_o):
        q, p = q_half, p_o
        for i in open_i:
            v = np.sqrt(max(-p, 0.0) * 2 / (K * RHO))
            q -= gw[i] * v * dz
            if q <= 0:
                return q
            p += Rp[i] * q * dz            # pressure rises toward the wall (toward 0)
        return q
    lo, hi = -5e6, -1e-3                    # wall_flow(lo) < 0 < wall_flow(hi)
    for _ in range(120):
        mid = 0.5 * (lo + hi)
        if wall_flow(mid) > 0: hi = mid     # still flow at the wall -> need more suction -> more negative
        else: lo = mid
    p_o = 0.5 * (lo + hi)
    q = np.zeros_like(zgrid); p = np.zeros_like(zgrid)
    qc, pc = q_half, p_o
    for i in open_i:
        v = np.sqrt(max(-pc, 0.0) * 2 / (K * RHO))
        q[i], p[i] = qc, pc
        qc = max(qc - gw[i] * v * dz, 0.0)
        pc += Rp[i] * qc * dz
    pc = p_o
    for i in sealed_i[::-1]:
        q[i], p[i] = q_half, pc
        pc -= Rp[i] * q_half * dz
    return q, p, 0.0 - p[0]
# ------------------------------------------------------------------ plate grid, chips, power
def build_chips(dxy=1.0, sub=0.1):
    """Model grid, per-cell power [W], chip-presence mask, chip kind (1 HBM, 2 GPU)."""
    nx, nz = int(round(2 * X_HALF / dxy)), int(round(2 * Z_HALF / dxy))
    xc = -X_HALF + (np.arange(nx) + 0.5) * dxy; zc = -Z_HALF + (np.arange(nz) + 0.5) * dxy
    P = np.zeros((nz, nx)); cover = np.zeros((nz, nx)); kind = np.zeros((nz, nx), int)
    cid = -np.ones((nz, nx), int); best = np.zeros((nz, nx))
    ns = int(round(2.0 / sub))
    off = (np.arange(ns) + 0.5) * sub
    for ci, c in enumerate(load_chips()):
        W = c["W"]
        for r in range(W.shape[0]):
            for cc in range(W.shape[1]):
                xs = c["x0"] + 2 * cc + off; zs = c["z_top"] - 2 * r - off
                ii = np.floor((xs + X_HALF) / dxy).astype(int); jj = np.floor((zs + Z_HALF) / dxy).astype(int)
                for j in np.unique(jj):
                    for i in np.unique(ii):
                        if 0 <= i < nx and 0 <= j < nz:
                            nsub = (jj == j).sum() * (ii == i).sum()
                            P[j, i] += W[r, cc] * nsub / (ns * ns); cover[j, i] += nsub * sub * sub / (dxy * dxy)
                            kind[j, i] = 1 if c["kind"] == "HBM" else 2
                            if nsub > best[j, i]: best[j, i] = nsub; cid[j, i] = ci
    mask = (cover > 0.3) | (P > 0)
    return dict(nx=nx, nz=nz, dxy=dxy, P=P, mask=mask, kind=kind, xc=xc, zc=zc, cid=cid)
# ------------------------------------------------------------------ conduction stack (vectorised)
def solve_plate(grid, h_top, Tf, k_si=K_SI, t_si=T_SI, t_tim=T_TIM, k_tim=K_TIM, nsi=2, ncu=4, fluid=None):
    """h_top, Tf: (nz, nx) arrays (W/m2K, C) at the baseplate top.  Returns temperature fields."""
    nx, nz, d = grid["nx"], grid["nz"], grid["dxy"] * 1e-3
    mask = grid["mask"]; P = grid["P"]
    layers = [("si", t_si / nsi, k_si, mask) for _ in range(nsi)] + [("tim", t_tim, k_tim, mask)] + \
             [("cu", T_CU / ncu, K_CU, np.ones_like(mask)) for _ in range(ncu)]
    L = len(layers)
    idx = -np.ones((L, nz, nx), np.int64)
    n = 0
    for l in range(L):
        m = layers[l][3]; cnt = int(m.sum()); idx[l][m] = np.arange(n, n + cnt); n += cnt
    rows, cols, vals = [], [], []
    diag = np.zeros(n); b = np.zeros(n)
    def add(a, c, G):
        rows.append(a); cols.append(c); vals.append(-G); rows.append(c); cols.append(a); vals.append(-G)
        np.add.at(diag, a, G); np.add.at(diag, c, G)
    A_xy = d * d
    for l in range(L):
        th, k = layers[l][1], layers[l][2]
        I = idx[l]
        cid = grid["cid"]; chip_layer = layers[l][0] != "cu"
        a = I[:, :-1]; c = I[:, 1:]; ok = (a >= 0) & (c >= 0)
        if chip_layer: ok &= cid[:, :-1] == cid[:, 1:]
        add(a[ok], c[ok], np.full(ok.sum(), k * th))
        a = I[:-1, :]; c = I[1:, :]; ok = (a >= 0) & (c >= 0)
        if chip_layer: ok &= cid[:-1, :] == cid[1:, :]
        add(a[ok], c[ok], np.full(ok.sum(), k * th))
        if l + 1 < L:
            th2, k2 = layers[l + 1][1], layers[l + 1][2]
            a = I; c = idx[l + 1]; ok = (a >= 0) & (c >= 0)
            add(a[ok], c[ok], np.full(ok.sum(), A_xy / (th / (2 * k) + th2 / (2 * k2))))
    b[idx[0][idx[0] >= 0]] += P[idx[0] >= 0]
    top = L - 1
    half = layers[top][1] / (2 * K_CU)
    Gt_cell = A_xy / (1.0 / h_top + half)
    it = idx[top].ravel()
    if fluid is None:
        # prescribed coolant temperature Tf (legacy path)
        Gc = np.zeros(n); Gc[it] = Gt_cell.ravel(); b[it] += Gt_cell.ravel() * Tf.ravel()
        M = sp.coo_matrix((np.concatenate(vals), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsr() + sp.diags(diag + Gc)
        T = spla.spsolve(M.tocsc(), b)
        Tf_field = Tf
    else:
        # coupled solid + coolant: one fluid unknown per plan cell, exact upwind energy balance along each channel
        ns = n; nf = nz * nx; N = ns + nf
        fid = ns + np.arange(nf).reshape(nz, nx)
        diag = np.concatenate([diag, np.zeros(nf)]); b = np.concatenate([b, np.zeros(nf)])
        Gt = Gt_cell
        a_top = idx[top]
        # solid top node <-> its fluid cell
        rows.append(a_top.ravel()); cols.append(fid.ravel()); vals.append(-Gt.ravel())
        rows.append(fid.ravel()); cols.append(a_top.ravel()); vals.append(-Gt.ravel())
        diag[a_top.ravel()] += Gt.ravel(); diag[fid.ravel()] += Gt.ravel()
        zc = grid["zc"]; az = np.abs(zc) * 1e-3; dzm = d
        qa = fluid["q_at"]
        fx = fluid.get('fx'); fx = np.ones(nx) if fx is None else fx
        q_near = np.outer([qa(z - dzm / 2) for z in az], fx); q_far = np.outer([qa(z + dzm / 2) for z in az], fx)
        C = RHO * CP * (d / fluid["pitch"])                       # (nz, nx): rho*cp per unit channel flow x channels in the cell
        direction = fluid["direction"]
        for j in range(nz):
            outer = j + 1 if zc[j] > 0 else j - 1               # neighbour farther from the centre line
            inner = j - 1 if zc[j] > 0 else j + 1               # neighbour closer to the centre line
            inner_ok = 0 <= inner < nz and np.sign(zc[inner]) == np.sign(zc[j])
            outer_ok = 0 <= outer < nz
            Cj = C[j]
            if direction == "side_in":                           # flow toward the centre; fresh inflow dq at T_in
                dq = np.maximum(q_near[j] - q_far[j], 0.0)
                diag[fid[j]] += Cj * q_near[j]
                b[fid[j]] += Cj * dq * T_IN
                if outer_ok and (q_far[j] > 0).any():
                    rows.append(fid[j]); cols.append(fid[outer]); vals.append(-Cj * q_far[j])
            else:                                                # flow away from the centre; outflow leaves at cell temperature
                diag[fid[j]] += Cj * q_near[j]
                if inner_ok:
                    rows.append(fid[j]); cols.append(fid[inner]); vals.append(-Cj * q_near[j])
                else:
                    b[fid[j]] += Cj * q_near[j] * T_IN
        R = np.concatenate([np.atleast_1d(r) for r in rows]); Cc = np.concatenate([np.atleast_1d(c) for c in cols])
        V = np.concatenate([np.atleast_1d(v) for v in vals])
        M = sp.coo_matrix((V, (R, Cc)), shape=(N, N)).tocsr() + sp.diags(diag)
        Tall = spla.spsolve(M.tocsc(), b)
        T = Tall[:ns]
        Tf_field = Tall[ns:].reshape(nz, nx)
    def field(l):
        f = np.full((nz, nx), np.nan); m = idx[l] >= 0; f[m] = T[idx[l][m]]; return f
    out = {"T_die_face": field(0), "T_die_top": field(nsi - 1), "T_cu_bot": field(nsi + 1), "T_cu_top": field(top), "Gt": Gt_cell, "Tf": Tf_field}
    # heater-face correction: node 0 sits half a sub-layer above the heated face (q*dz/2k); fixes a ~2-3 K low bias at 200 W/cm2
    q_flux = np.where(mask, P / A_xy, 0.0)
    out["T_die_face"] = out["T_die_face"] + q_flux * (layers[0][1] / 2) / layers[0][2]
    out["Qconv"] = Gt_cell * (out["T_cu_top"] - Tf_field)
    return out
# ------------------------------------------------------------------ coupled solve
def run(design=None, direction="side_in", dxy=1.0, iters=10, verbose=True, k_si=K_SI, t_si=T_SI, enh=None, fx_fun=None):
    """design: callable z[m] -> (gap_um, fin_um); default baseline (100, 100)."""
    if design is None:
        design = lambda z: (100, 100)
    zg = np.arange(Z_SLOT + 0.025e-3, Z_END, 0.05e-3)
    def geom(z):
        pr = dict(channel_props(int(round(design(z)[0])), int(round(design(z)[1]))))
        if enh and enh["zlo"] <= z < enh["zhi"]:
            pr["h_eff"] *= enh["h"]; pr["fRe"] *= enh["f"]
        return pr
    q, p, dp_fins = solve_hydraulics(zg, geom, K=K_IN)
    q_at = lambda z: float(np.interp(z, zg, q, left=q[0], right=0.0))
    grid = build_chips(dxy)
    nx, nz = grid["nx"], grid["nz"]
    az = np.abs(grid["zc"]) * 1e-3
    hcell = np.zeros((nz, nx)); pitch = np.zeros((nz, nx))
    for j in range(nz):
        pr = geom(float(np.clip(az[j], zg[0], zg[-1])))
        hcell[j, :] = pr["h_eff"] * H_SCALE; pitch[j, :] = pr["pitch"]
    dz = dxy * 1e-3
    Tf = np.full((nz, nx), T_IN)
    Ttop = None
    # coupled solid + coolant solve (replaces the old Picard iteration, which under-heated low-flow regions)
    res = solve_plate(grid, hcell, None, k_si=k_si, t_si=t_si,
                      fluid=dict(q_at=q_at, pitch=pitch, direction=direction, fx=None if fx_fun is None else fx_fun(grid['xc'])))
    Tf = res["Tf"]
    for it in range(0):
        res = solve_plate(grid, hcell, Tf, k_si=k_si, t_si=t_si)
        Ttop, Gt = res["T_cu_top"], res["Gt"]
        Tnew = np.full((nz, nx), T_IN)
        for half in (+1, -1):
            js = [j for j in range(nz) if half * grid["zc"][j] > 0]
            order = sorted(js, key=lambda j: -az[j]) if direction == "side_in" else sorted(js, key=lambda j: az[j])
            for i in range(nx):
                Tprev, qprev = T_IN, 0.0
                for j in order:
                    gch = Gt[j, i] * pitch[j, i] / dz / (RHO * CP)          # m3/s per channel
                    q_far, q_near = q_at(az[j] + dz / 2), q_at(az[j] - dz / 2)
                    if direction == "side_in":
                        dq = max(q_near - q_far, 0.0)
                        if q_near <= 1e-14:
                            Tnew[j, i] = Ttop[j, i] if False else T_IN; Tprev, qprev = T_IN, 0.0; continue
                        Tc = (q_far * Tprev + dq * T_IN + gch * Ttop[j, i]) / (q_near + gch)
                        Tnew[j, i] = Tc; Tprev = Tc
                    else:
                        qq = max(q_near, 1e-14)
                        Tout = (Tprev * (qq - gch / 2) + gch * Ttop[j, i]) / (qq + gch / 2)
                        Tnew[j, i] = 0.5 * (Tprev + Tout); Tprev = Tout
        Tf = Tnew if it == 0 else 0.5 * Tf + 0.5 * Tnew
    kind = grid["kind"]
    Tdf = res["T_die_face"]
    T_gpu = np.nanmax(np.where(kind == 2, Tdf, np.nan)); T_hbm = np.nanmax(np.where(kind == 1, Tdf, np.nan))
    Qrem = float(np.nansum(res["Qconv"]))
    out = dict(T_GPU=T_gpu, T_HBM=T_hbm, dP_fins_psi=dp_fins / PSI, dP_psi=dp_fins / PSI + DP_MANIFOLD_PSI,
               Q_removed=Qrem, Tf=Tf, res=res, grid=grid, q=q, zg=zg)
    if verbose:
        print("direction %-9s  T_GPU %.1f  T_HBM %.1f  dP(fins) %.2f psi  dP(total est) %.2f psi  heat out %.0f W of %.0f" %
              (direction, T_gpu, T_hbm, out["dP_fins_psi"], out["dP_psi"], Qrem, float(grid["P"].sum())))
    return out
def fom(r, base):
    dp_pen = 0.1 * max(r["dP_psi"] - 4.0, 0.0)
    return (0.3 * (base["T_GPU"] - r["T_GPU"]) / (base["T_GPU"] - T_IN)
            + 0.7 * (base["T_HBM"] - r["T_HBM"]) / (base["T_HBM"] - T_IN) - dp_pen)

if __name__ == "__main__":
    print("Assumptions:"); [print("  -", a) for a in ASSUMPTIONS]
    pr = channel_props(100, 100)
    print("baseline channel: h_eff %.0f W/m2K, fRe %.1f, Dh %.3f mm" % (pr["h_eff"], pr["fRe"], pr["Dh"] * 1e3))
    for d in ("side_in", "center_in"):
        run(direction=d)








# ------------------------------------------------------------------ RTD-sensor metric (competition: max over the 2x2 mm cell sensors)
def sensor_max(r):
    """Max over chips of the 2x2-mm-cell-averaged die-face temperature (what the TTV RTDs report)."""
    g = r["grid"]; T = r["res"]["T_die_face"]; xc, zc = g["xc"], g["zc"]
    best = {"GPU": -1e9, "HBM": -1e9}; where = {}
    for c in load_chips():
        W = c["W"]
        for rr in range(W.shape[0]):
            for cc in range(W.shape[1]):
                x0 = c["x0"] + 2 * cc; z1 = c["z_top"] - 2 * rr
                mi = (xc > x0) & (xc < x0 + 2); mj = (zc < z1) & (zc > z1 - 2)
                v = np.nanmean(T[np.ix_(mj, mi)])
                if v > best[c["kind"]]:
                    best[c["kind"]] = v; where[c["kind"]] = (c["name"], rr, cc, round(x0 + 1, 2), round(z1 - 1, 2))
    return best["GPU"], best["HBM"], where
