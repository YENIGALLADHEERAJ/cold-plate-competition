"""Conjugate fin-channel unit cell: developed laminar flow, thermal marching in z.

Cross-section (x across pitch, y vertical), symmetry at x=0 (gap centre) and x=pitch/2 (fin centre):
  y in [0, t_base]            copper base, heat flux q into y=0
  y in [t_base, t_base+H]     fin (x in [b, b+tf/2]) and gap (x in [0, b]), adiabatic top (gasket)
Velocity: fully developed (Poisson).  Energy: rho*cp*u*dT/dz = div(k grad T) in the cross-section
(axial conduction neglected, Pe >> 1), backward Euler in z, solids conduct in the cross-section only.
Usage: py unitcell_march.py   (prints validation, then baseline results)
"""
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla

def solve_cell(b=0.05e-3, tf_half=0.05e-3, H=2e-3, t_base=2e-3, L=24.6e-3,
               V=0.347, q=4e5, Tin=45.0, rho=988., cp=4181., k_f=0.64, mu=5.47e-4, k_s=380.,
               nxf=20, nxs=20, nyb=40, nyf=40, nz=500, verbose=True):
    nx = nxf + nxs; ny = nyb + nyf
    dx = np.r_[np.full(nxf, b / nxf), np.full(nxs, tf_half / nxs)]
    dy = np.r_[np.full(nyb, t_base / nyb), np.full(nyf, H / nyf)]
    idx = lambda i, j: i + nx * j
    N = nx * ny
    fluid = np.zeros((nx, ny), bool); fluid[:nxf, nyb:] = True
    k = np.where(fluid, k_f, k_s)

    # ---------- velocity: laplacian(w) = -1 on gap cells, w=0 at fin wall (x=b), base (y=t_base), top (y=t_base+H)
    gi = -np.ones((nx, ny), int); n_g = 0
    for j in range(nyb, ny):
        for i in range(nxf):
            gi[i, j] = n_g; n_g += 1
    A = sp.lil_matrix((n_g, n_g)); rhs = -np.ones(n_g) * 0
    r = np.zeros(n_g)
    for j in range(nyb, ny):
        for i in range(nxf):
            p = gi[i, j]; r[p] = -dx[i] * dy[j]
            # west: symmetry at x=0 -> no flux
            if i > 0:
                c = dy[j] / (0.5 * (dx[i] + dx[i - 1])); A[p, p] -= c; A[p, gi[i - 1, j]] += c
            # east: neighbour is fin wall -> Dirichlet 0 at face for last gap cell
            if i < nxf - 1:
                c = dy[j] / (0.5 * (dx[i] + dx[i + 1])); A[p, p] -= c; A[p, gi[i + 1, j]] += c
            else:
                c = dy[j] / (0.5 * dx[i]); A[p, p] -= c
            # south / north walls
            if j > nyb:
                c = dx[i] / (0.5 * (dy[j] + dy[j - 1])); A[p, p] -= c; A[p, gi[i, j - 1]] += c
            else:
                c = dx[i] / (0.5 * dy[j]); A[p, p] -= c
            if j < ny - 1:
                c = dx[i] / (0.5 * (dy[j] + dy[j + 1])); A[p, p] -= c; A[p, gi[i, j + 1]] += c
            else:
                c = dx[i] / (0.5 * dy[j]); A[p, p] -= c
    w = spla.spsolve(A.tocsr(), r)
    area = np.array([dx[i] * dy[j] for j in range(nyb, ny) for i in range(nxf)])
    wbar = (w * area).sum() / area.sum()
    u = np.zeros((nx, ny))
    for j in range(nyb, ny):
        for i in range(nxf):
            u[i, j] = V * w[gi[i, j]] / wbar
    dpdz = mu * V / wbar                       # Pa/m (magnitude)
    Dh = 2 * (2 * b) * H / (2 * b + H)          # full channel 2b x H
    Re = rho * V * Dh / mu
    fRe_darcy = (dpdz * Dh / (0.5 * rho * V**2)) * Re

    # ---------- cross-section conduction operator K (heat out of cell per K), per unit length
    rows, cols, vals = [], [], []
    def add(p, qn, c):
        rows.extend([p, p, qn, qn]); cols.extend([p, qn, qn, p]); vals.extend([c, -c, c, -c])
    for j in range(ny):
        for i in range(nx):
            p = idx(i, j)
            if i < nx - 1:
                d1, d2 = 0.5 * dx[i], 0.5 * dx[i + 1]
                c = dy[j] / (d1 / k[i, j] + d2 / k[i + 1, j]); add(p, idx(i + 1, j), c)
            if j < ny - 1:
                d1, d2 = 0.5 * dy[j], 0.5 * dy[j + 1]
                c = dx[i] / (d1 / k[i, j] + d2 / k[i, j + 1]); add(p, idx(i, j + 1), c)
    K = sp.csr_matrix((vals, (rows, cols)), shape=(N, N))
    vol = np.array([dx[i] * dy[j] for j in range(ny) for i in range(nx)])   # order p = i + nx*j
    cap = np.zeros(N)
    for j in range(ny):
        for i in range(nx):
            if fluid[i, j]: cap[idx(i, j)] = rho * cp * u[i, j] * dx[i] * dy[j]   # W/K per unit z
    src = np.zeros(N)
    for i in range(nx): src[idx(i, 0)] = q * dx[i]        # W per unit z into bottom row
    dz = L / nz
    M = sp.diags(cap / dz) + K
    lu = spla.splu(M.tocsc())
    T = np.full(N, Tin)
    zs, Tb, Tint, Tbulk = [], [], [], []
    fl = np.array([fluid[i, j] for j in range(ny) for i in range(nx)])
    for n in range(nz):
        T = lu.solve(cap / dz * T + src)
        T2 = T.reshape(ny, nx)
        zs.append((n + 1) * dz)
        Tb.append(np.average(T2[0, :], weights=dx))
        Tint.append(np.average(T2[nyb - 1, :], weights=dx))
        wt = cap[fl]; Tbulk.append((T[fl] * wt).sum() / wt.sum())
    zs, Tb, Tint, Tbulk = map(np.array, (zs, Tb, Tint, Tbulk))
    Q_in = q * dx.sum(); Q_out = cap.sum() * (Tbulk[-1] - Tin) / 1.0
    out = dict(z=zs, T_bottom=Tb, T_basetop=Tint, T_bulk=Tbulk, dpdz=dpdz, Re=Re, Dh=Dh, fRe=fRe_darcy,
               energy_balance=Q_out / Q_in if False else (cap.sum() * (Tbulk[-1] - Tin)) / (Q_in * L))
    if verbose:
        pass
    return out

if __name__ == "__main__":
    # ---- validation 1: Poiseuille number. Rectangular duct alpha=0.05 -> Fanning f*Re = 22.477 -> Darcy 89.9
    r = solve_cell(nz=20, nxf=40, nyf=80, nyb=2, nxs=2)   # tiny base/fin so only the velocity solve matters
    print("Validation (velocity): Darcy f*Re = %.2f   (table value for alpha=0.05: 89.9)" % r["fRe"])
    # ---- baseline cell
    r = solve_cell()
    z = r["z"]
    print("\nBaseline unit cell: V=0.347 m/s  Re=%.0f  Dh=%.3f mm  fRe=%.1f" % (r["Re"], r["Dh"] * 1e3, r["fRe"]))
    dp = r["dpdz"] * 24.6e-3
    print("Developed-flow pressure drop over 24.6 mm: %.0f Pa = %.2f psi" % (dp, dp / 6894.76))
    print("Energy balance (bulk rise vs heat in): %.4f" % r["energy_balance"])
    q = 4e5
    for zz in (2e-3, 5e-3, 10e-3, 15e-3, 24.6e-3):
        i = np.searchsorted(z, zz)
        i = min(i, len(z) - 1)
        h = q / (r["T_basetop"][i] - r["T_bulk"][i])
        print("z=%5.1f mm  T_bulk %.2f  T_baseTop %.2f  T_bottom %.2f  h(base-top vs bulk) %7.0f W/m2K" %
              (z[i] * 1e3, r["T_bulk"][i], r["T_basetop"][i], r["T_bottom"][i], h))
    print("Bottom-to-bulk rise at exit: %.2f K  (of which base conduction q*t/k = %.2f K)" %
          (r["T_bottom"][-1] - r["T_bulk"][-1], q * 2e-3 / 380))
