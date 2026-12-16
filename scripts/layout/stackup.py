#!/usr/bin/env python3
"""Stackup, 50 ohm geometry, via-fence pitch and current-width maths for the
bay-station board.  Pure standard library; run it to print the tables that
docs/routing-plan.md quotes.

Stackup: 6 copper layers, the JLCPCB-listed build "JLC06161H-2116C" (docs/routing-plan.md s1):
  F.Cu 35um / 2116 prepreg 2 plies 246.4um / In1.Cu 15.2um (GND, cleared under each DW3210) /
  core 300um / In2.Cu 15.2um (signal V + GND island under each DW3210) / 2116 prepreg 3 plies
  365.8um / In3.Cu 15.2um (signal H + power pours) / core 300um / In4.Cu 15.2um (GND) /
  2116 prepreg 2 plies 246.4um / B.Cu 35um = 1.589 mm.  Thicknesses and Dk (2116 prepreg 4.16,
  core 4.6, mask 3.8) are what JLCPCB's web pages list (jlcpcb.com/impedance, the impedance
  calculator user guide; read 2026-11-23 through summarising web fetches): UNVERIFIED by an order
  quote or a fab stackup report (docs/routing-plan.md s9).  The rule it must keep is DW3000
  Datasheet v1.1 s7.3 / Fig 35: first solid ground >= 0.45 mm from the top layer, inner layers
  nearer than that cleared under the chip.  The earlier 4-layer stack (35/254/35/400/35/254/35 =
  1.048 mm, er 4.5 = KiCad's default) is gone; its 0.45 mm line is kept because this build's
  L1-L2 dielectric (0.2464 mm, er 4.16) is electrically within a few percent of the old 0.254 mm.

Formulas and where they come from:
  microstrip  Hammerstad & Jensen, "Accurate Models for Microstrip
              Computer-Aided Design", IEEE MTT-S Digest 1980, with their
              thickness correction (du1, dur); as reproduced in Pozar,
              Microwave Engineering 4th ed. s3.8 and Wadell, Transmission
              Line Design Handbook (1991). Quoted accuracy ~1 % for
              0.01 < w/h < 100, er < 128.
  dispersion  Getsinger/Edwards-Owens: er_eff(f) = er - (er-ee0)/(1+G(f/fp)^2),
              fp = Z0/(2 mu0 h), G = 0.6 + 0.009 Z0 (Edwards & Owens 1976;
              Gupta, Garg, Bahl, Microstrip Lines and Slotlines 2e s2.2).
  CPWG        conductor-backed coplanar waveguide by conformal mapping,
              Simons, Coplanar Waveguide Circuits, Components and Systems
              (2001) s2.2 / Ghione & Naldi 1987; thickness through the
              Gupta-Garg effective-width correction.
  current     IPC-2221A s6.2 (I = k dT^0.44 A^0.725, k = 0.048 external).
              IPC-2152 is less conservative; 2221 is used as the safe side.
All of these are closed-form approximations; none replaces a field solve or
the fab's own impedance report.
"""
import math

C0 = 299792458.0
ETA0 = 376.730313668
MU0 = 4e-7 * math.pi

# ---- stackup (mm) ----------------------------------------------------------
# STACK is the single source of truth: apply_stackup.py writes it into the .kicad_pcb and
# check_gates.py compares the file against it.  (name, kind, thickness mm, material, er, tan d)
T_CU = 0.035                          # outer copper, 1 oz (the fab guide text says ~0.041: open question)
T_CU_IN = 0.0152                      # inner copper, JLC default 0.5 oz
ER_PP = 4.16                          # 2116 prepreg Dk (JLC impedance page)
ER_CORE = 4.6                         # core Dk (impedance page; the capabilities page says 4.5: open question)
TAND_FILE = 0.02                      # NOT on any fab page: KiCad's FR4 default, an assumption
BUILD = "JLC06161H-2116C"
RF50_WIDTH_MM = 0.45                  # adopted 50 ohm line (bare / masked solve in routing-plan.md s1)
STACK = [
    ("F.Cu", "copper", T_CU, None, None, None),
    ("dielectric 1", "prepreg", 0.2464, "FR4 2116 prepreg, 2 plies (0.127 + 0.1194)", ER_PP, TAND_FILE),
    ("In1.Cu", "copper", T_CU_IN, None, None, None),
    ("dielectric 2", "core", 0.3, "FR4 core", ER_CORE, TAND_FILE),
    ("In2.Cu", "copper", T_CU_IN, None, None, None),
    ("dielectric 3", "prepreg", 0.3658, "FR4 2116 prepreg, 3 plies (0.1194 + 0.127 + 0.1194)", ER_PP, TAND_FILE),
    ("In3.Cu", "copper", T_CU_IN, None, None, None),
    ("dielectric 4", "core", 0.3, "FR4 core", ER_CORE, TAND_FILE),
    ("In4.Cu", "copper", T_CU_IN, None, None, None),
    ("dielectric 5", "prepreg", 0.2464, "FR4 2116 prepreg, 2 plies (0.1194 + 0.127)", ER_PP, TAND_FILE),
    ("B.Cu", "copper", T_CU, None, None, None),
]
COPPER_LAYERS = [r[0] for r in STACK if r[1] == "copper"]
TOTAL_MM = round(sum(r[2] for r in STACK), 4)
# Layer roles, the per-layer routing direction map and the cut-out / island layer lists live in
# hs_nets.json "stackup" (the one place the other scripts read them from).
QORVO_MIN_GND_DEPTH = 0.45            # DW3000 DS v1.1 s7.3 text under "Recommended chip layout and Stack-up"
MASK_MM = 0.020                       # solder mask thickness assumed (see ER_MASK below)


def depth_to(layer, from_layer="F.Cu"):
    """mm from the BOTTOM face of from_layer's copper to the TOP face of `layer`'s copper.  Qorvo's
    '>= 0.45 mm away from the Top Layer' is read the strict way (from the F.Cu bottom face); from the
    top surface it would be T_CU more."""
    names = [r[0] for r in STACK]
    i, j = names.index(from_layer), names.index(layer)
    return round(sum(r[2] for r in STACK[i + 1:j]), 4)


def er_mix(layer, from_layer="F.Cu"):
    """Series (parallel-plate) effective er of the dielectrics between two copper layers: crude, used only for the
    neck-over-the-island estimate where the field crosses prepreg AND core."""
    names = [r[0] for r in STACK]
    i, j = names.index(from_layer), names.index(layer)
    d = [(r[2], r[4]) for r in STACK[i + 1:j] if r[1] != "copper"]
    return sum(t for t, _ in d) / sum(t / e for t, e in d)


H_F_IN1 = depth_to("In1.Cu")          # F.Cu -> In1 (GND plane): 0.2464; name kept, route_power.py imports it
H_F_IN2 = depth_to("In2.Cu")          # F.Cu -> In2, the first solid ground under a DW3210: 0.5616
H_B_IN4 = depth_to("B.Cu", "In4.Cu")  # In4 -> B.Cu: 0.2464
ER_FILE = ER_PP                       # er of the F.Cu-In1 dielectric; name kept, route_power.py imports it
F_CH5 = 6489.6e6


def _agm(a, b):
    for _ in range(40):
        a, b = 0.5 * (a + b), math.sqrt(a * b)
    return a


def ellipk(k):
    """Complete elliptic integral of the first kind K(k) (modulus k)."""
    return math.pi / (2.0 * _agm(1.0, math.sqrt(1.0 - k * k)))


def _F(u):
    return 6 + (2 * math.pi - 6) * math.exp(-((30.666 / u) ** 0.7528))


def _eeff_hj(u, er):
    a = 1 + math.log((u**4 + (u / 52) ** 2) / (u**4 + 0.432)) / 49 \
        + math.log(1 + (u / 18.1) ** 3) / 18.7
    b = 0.564 * ((er - 0.9) / (er + 3)) ** 0.053
    return (er + 1) / 2 + (er - 1) / 2 * (1 + 10 / u) ** (-a * b)


def microstrip(w, h, er, t=T_CU, f=None):
    """(Z0 ohm, er_eff) for microstrip of width w over height h (mm).
    With f (Hz) the Getsinger dispersion is applied."""
    u = w / h
    coth2 = (1 / math.tanh(math.sqrt(6.517 * u))) ** 2
    du1 = t / (math.pi * h) * math.log(1 + 4 * math.e / ((t / h) * coth2))
    dur = 0.5 * (1 + 1 / math.cosh(math.sqrt(er - 1))) * du1
    ur = u + dur
    z01 = ETA0 / (2 * math.pi) * math.log(_F(ur) / ur + math.sqrt(1 + (2 / ur) ** 2))
    ee = _eeff_hj(ur, er)
    z0 = z01 / math.sqrt(ee)
    if f:
        fp = z0 / (2 * MU0 * h * 1e-3)
        g = 0.6 + 0.009 * z0
        ee_f = er - (er - ee) / (1 + g * (f / fp) ** 2)
        return z0 * math.sqrt(ee / ee_f), ee_f
    return z0, ee


def cpwg(w, s, h, er, t=T_CU):
    """Grounded CPW: strip w, gap s each side, ground plane at depth h.
    Returns (Z0, er_eff)."""
    d = 1.25 * t / math.pi * (1 + math.log(4 * math.pi * w / t))
    we, se = w + d, s - d
    a, b = we / 2, we / 2 + se
    k = a / b
    k1 = math.tanh(math.pi * a / (2 * h)) / math.tanh(math.pi * b / (2 * h))
    kp, k1p = math.sqrt(1 - k * k), math.sqrt(1 - k1 * k1)
    q = ellipk(kp) * ellipk(k1) / (ellipk(k) * ellipk(k1p))
    ee = (1 + er * q) / (1 + q)
    z0 = 60 * math.pi / math.sqrt(ee) / (ellipk(k) / ellipk(kp) + ellipk(k1) / ellipk(k1p))
    return z0, ee


def solve_width(fn, target=50.0, lo=0.05, hi=5.0):
    """Bisection on width (Z0 falls as w grows)."""
    for _ in range(80):
        mid = 0.5 * (lo + hi)
        if fn(mid) > target:
            lo = mid
        else:
            hi = mid
    return 0.5 * (lo + hi)


def ms_width(h, er, z=50.0, f=None):
    return solve_width(lambda w: microstrip(w, h, er, f=f)[0], z)


def cpwg_width(s, h, er, z=50.0):
    return solve_width(lambda w: cpwg(w, s, h, er)[0], z)


def lam_g_mm(f, ee):
    return C0 / f / math.sqrt(ee) * 1e3


def delay_ps_per_mm(ee):
    return math.sqrt(ee) / C0 * 1e9      # s/m -> ps/mm: sqrt(ee)/c * 1e12 * 1e-3


def ipc2221_width_mm(i_a, d_t=10.0, t_mm=T_CU, external=True):
    k = 0.048 if external else 0.024
    area_mil2 = (i_a / (k * d_t**0.44)) ** (1 / 0.725)
    w_mil = area_mil2 / (t_mm / 0.0254)
    return w_mil * 0.0254


def fence_pitch_mm(er=ER_FILE, h=H_F_IN1, w=None, f=F_CH5, divisor=10):
    """(lambda_g, lambda_g/divisor) in mm for a 50 ohm line at f, using the
    dispersed er_eff."""
    w = w or ms_width(h, er)
    _, ee = microstrip(w, h, er, f=f)
    lg = lam_g_mm(f, ee)
    return lg, lg / divisor


# ---- solder mask over the line (bare vs masked) ------------------------------
# Mask Dk 3.8 is the "soldermask coating" value JLCPCB's impedance guide lists (read 2026-11-23 through a
# web fetch, unverified); the THICKNESS and tan d are ASSUMPTIONS (not fab data): 0.020 mm on the laminate AND
# on the copper (real mask is thinner on top of copper, 10-15 um, and thicker in the gaps; a uniform 20 um
# coat is the simple, slightly pessimistic case), tan d ~0.025.
ER_MASK = 3.8
TAND_MASK = 0.025
T_MASK = 0.020


def _fd_solve(w, h, er, t, tm, erm, step=1.0, xmax=3.0, ymax=3.0):
    """2-D quasi-static finite-element solve (bilinear rectangles, graded mesh, Jacobi-CG)
    of the strip of width w and thickness t at height h over a ground plane, in a grounded
    box xmax x ymax (half domain, symmetry at x = 0).  Substrate er below y = h; a CONFORMAL
    mask layer of thickness tm (relative permittivity erm) on the laminate, the strip top and
    the strip sides when tm > 0.  Returns (C / eps0 per metre for the FULL strip).  Pure
    stdlib: slow (tens of seconds), used to calibrate and cross-check the closed-form
    mask correction, not inside loops."""
    def graded(points, lo_n, xend, growth=1.25, hmax=0.4):
        # insert refinement between the fixed lines `points` (sorted) and grow out to xend
        out = [points[0]]
        for a, b in zip(points, points[1:]):
            n = max(1, int(round((b - a) / (0.0125 / step))))
            out += [a + (b - a) * k / n for k in range(1, n + 1)]
        d = (out[-1] - out[-2])
        x = out[-1]
        while x < xend - 1e-9:
            d = min(d * growth, hmax)
            x = min(x + d, xend)
            out.append(x)
        return out
    hw = w / 2
    tmm = tm if tm > 0 else 0.0
    xs_fixed = sorted({0.0, hw - 0.0, hw + (tmm if tmm else 0.0)})
    xs = graded(xs_fixed, 0, xmax)
    ys_fixed = [0.0, h * 0.5, h]
    lines = [0.0]
    ys = [0.0]
    # fixed y lines above the substrate: h, h+tm, h+t, h+t+tm
    top = sorted({h, h + t} | ({h + tmm, h + t + tmm} if tmm else set()))
    # lower part, refined toward the strip
    n_low = 14
    for k in range(1, n_low + 1):
        f = k / n_low
        ys.append(h * (1 - (1 - f) ** 1.6))
    ys[-1] = h
    prev = h
    for yv in top[1:]:
        n = max(1, int(round((yv - prev) / (0.0125 / step))))
        ys += [prev + (yv - prev) * k / n for k in range(1, n + 1)]
        prev = yv
    d = ys[-1] - ys[-2]
    y = ys[-1]
    while y < ymax - 1e-9:
        d = min(d * 1.25, 0.4)
        y = min(y + d, ymax)
        ys.append(y)
    nx, ny = len(xs), len(ys)
    eps_cell = [[1.0] * (ny - 1) for _ in range(nx - 1)]
    cu = [[False] * ny for _ in range(nx)]
    ymid = lambda j: 0.5 * (ys[j] + ys[j + 1])
    xmid = lambda i: 0.5 * (xs[i] + xs[i + 1])
    for i in range(nx - 1):
        for j in range(ny - 1):
            x_, y_ = xmid(i), ymid(j)
            e = 1.0
            if y_ < h:
                e = er
            else:
                in_cu = x_ < hw and y_ < h + t
                if in_cu:
                    e = er          # inside the conductor (irrelevant: potential fixed)
                elif tmm:
                    a_ = y_ < h + tmm
                    b_ = x_ < hw + tmm and h + t <= y_ < h + t + tmm
                    c_ = hw <= x_ < hw + tmm and h <= y_ < h + t + tmm
                    if a_ or b_ or c_:
                        e = erm
            eps_cell[i][j] = e
    for i in range(nx):
        for j in range(ny):
            if xs[i] <= hw + 1e-9 and h - 1e-9 <= ys[j] <= h + t + 1e-9:
                cu[i][j] = True
    # stencil assembly: nodes (i, j); neighbours (di, dj) in -1..1
    idx = lambda i, j: i * ny + j
    N = nx * ny
    sten = [dict() for _ in range(N)]
    for i in range(nx - 1):
        a = xs[i + 1] - xs[i]
        for j in range(ny - 1):
            b = ys[j + 1] - ys[j]
            e = eps_cell[i][j]
            k1 = b / (6 * a)
            k2 = a / (6 * b)
            X = ((2, -2, -1, 1), (-2, 2, 1, -1), (-1, 1, 2, -2), (1, -1, -2, 2))
            Y = ((2, 1, -1, -2), (1, 2, -2, -1), (-1, -2, 2, 1), (-2, -1, 1, 2))
            nodes = (idx(i, j), idx(i + 1, j), idx(i + 1, j + 1), idx(i, j + 1))
            for p in range(4):
                for q in range(4):
                    v = e * (k1 * X[p][q] + k2 * Y[p][q])
                    sd = sten[nodes[p]]
                    sd[nodes[q]] = sd.get(nodes[q], 0.0) + v
    # symmetry plane x = 0: natural (Neumann) boundary comes for free (half-domain mesh)
    fixed = [None] * N
    for i in range(nx):
        for j in range(ny):
            n_ = idx(i, j)
            if cu[i][j]:
                fixed[n_] = 1.0
            elif j == 0 or j == ny - 1 or i == nx - 1:
                fixed[n_] = 0.0
    free = [n for n in range(N) if fixed[n] is None]
    pos = {n: k for k, n in enumerate(free)}
    rows = []
    for n in free:
        r = [(pos[m], v) for m, v in sten[n].items() if fixed[m] is None]
        rows.append(r)
    rhs = [-sum(v * fixed[m] for m, v in sten[n].items() if fixed[m] is not None) for n in free]
    diag = [sum(v for (m, v) in r if m == k) for k, r in enumerate(rows)]
    xk = [0.0] * len(free)
    # warm start: 1 near strip decaying, just zeros is fine for CG
    def matvec(v):
        return [sum(c * v[m] for m, c in r) for r in rows]
    r_ = rhs[:]
    z = [r_[k] / diag[k] for k in range(len(free))]
    p_ = z[:]
    rz = sum(a * b for a, b in zip(r_, z))
    tol = 1e-10 * math.sqrt(sum(a * a for a in rhs))
    for it in range(4000):
        Ap = matvec(p_)
        pAp = sum(a * b for a, b in zip(p_, Ap))
        al = rz / pAp
        xk = [a + al * b for a, b in zip(xk, p_)]
        r_ = [a - al * b for a, b in zip(r_, Ap)]
        if math.sqrt(sum(a * a for a in r_)) < tol:
            break
        z = [r_[k] / diag[k] for k in range(len(free))]
        rz2 = sum(a * b for a, b in zip(r_, z))
        be = rz2 / rz
        rz = rz2
        p_ = [a + be * b for a, b in zip(z, p_)]
    phi = [0.0] * N
    for n in range(N):
        phi[n] = fixed[n] if fixed[n] is not None else 0.0
    for n, k in pos.items():
        phi[n] = xk[k]
    # energy: C = sum phi_i K_ij phi_j  (V = 1), x2 for the full strip; the mesh cells
    # inside the conductor carry zero gradient (all nodes at 1)
    W = 0.0
    for n in range(N):
        pn = phi[n]
        if pn == 0.0:
            continue
        W += pn * sum(v * phi[m] for m, v in sten[n].items())
    return 2.0 * W      # C/eps0 for the full structure (V = 1, W = C/2 -> C = 2W, halved domain x2)


def fd_z0(w, h, er, t=T_CU, tm=0.0, erm=ER_MASK, **kw):
    """(Z0, er_eff) of the strip from the finite-element solve (quasi-static, lossless)."""
    c_d = _fd_solve(w, h, er, t, tm, erm, **kw) if tm > 0 else _fd_solve(w, h, er, t, 0.0, 1.0, **kw)
    c_a = _fd_solve(w, h, 1.0, t, 0.0, 1.0, **kw)
    ee = c_d / c_a
    z0 = 1.0 / (C0 * 8.8541878128e-12 * math.sqrt(c_d * c_a)) * 1.0
    return z0, ee


def ms_width_fd(h, er, mask, w0=None, target=50.0):
    """Width for `target` ohm from the finite-element solve (secant on w; each solve takes tens of
    seconds, hence only behind `stackup.py --fd`).  mask=True: conformal ER_MASK / T_MASK coat."""
    w0 = w0 or ms_width(h, er)
    f = lambda w: fd_z0(w, h, er, tm=T_MASK if mask else 0.0)[0] - target
    w1, w2 = w0, w0 * 0.92
    f1, f2 = f(w1), f(w2)
    for _ in range(6):
        if abs(f2) < 0.05 or f2 == f1:
            break
        w1, w2, f1 = w2, w2 - f2 * (w2 - w1) / (f2 - f1), f2
        f2 = f(w2)
    return w2


# stack alternatives weighed in docs/routing-plan.md s1 (L1-L2 dielectric, er): all JLC-listed builds are from
# the fetched jlcpcb.com/impedance page (unverified); "old" is the 4-layer stack of the earlier board.
ALTERNATIVES = [
    ("JLC06161H-7628 (adopted)", 0.2104, 4.4),
    ("JLC06161H-3313 / -3313A", 0.0994, 4.1),
    ("JLC06161H-1080 / -1080A", 0.0764, 3.91),
    ("JLC06161H-2116A / -2116B", 0.1164, 4.16),
    ("old 4-layer (KiCad FR4 default)", 0.254, 4.5),
]


def table(fd=False):
    o = []
    o.append("stackup (%d copper layers, total %.4f mm):" % (len(COPPER_LAYERS), TOTAL_MM))
    for (n, kind, t, mat, er, td) in STACK:
        o.append("  %-13s %-8s %7.4f mm  %s" % (n, kind, t, "" if er is None else "%s er=%.2f tand=%.3f" % (mat, er, td)))
    o.append("h(F.Cu->In1 GND) = %.4f mm   first solid ground under a DW3210 = In2 at %.4f mm (Qorvo >= %.2f: %s)" %
             (H_F_IN1, H_F_IN2, QORVO_MIN_GND_DEPTH, "OK" if H_F_IN2 >= QORVO_MIN_GND_DEPTH else "FAILS"))
    o.append("")
    o.append("50 ohm microstrip width, closed form (Hammerstad-Jensen, t=%.3f), over In1; In2 where In1 is cleared:" % T_CU)
    for name, h, er in ALTERNATIVES:
        w = ms_width(h, er)
        _, ee = microstrip(w, h, er, f=F_CH5)
        o.append("  %-34s h=%.4f er=%.2f  w=%.3f mm  er_eff@6.49GHz=%.2f" % (name, h, er, w, ee))
    o.append("")
    w1 = ms_width(H_F_IN1, ER_PP)
    o.append("adopted stack, w over In1 vs er (prepreg Dk window):")
    for er in (3.9, 4.2, 4.4, 4.6, 4.8):
        o.append("  er=%.2f  w=%.3f mm   w=0.35 gives %.1f ohm" % (er, ms_width(H_F_IN1, er), microstrip(0.35, H_F_IN1, er)[0]))
    er_in2 = (ER_PP * 0.2104 + ER_CORE * 0.4) / (0.2104 + 0.4)     # crude series mix, only for the neck estimate
    o.append("neck over In2 (h=%.4f, er~%.2f): 50 ohm needs w=%.3f mm; the 0.24 mm DW3210 pad neck is %.0f ohm there" %
             (H_F_IN2, er_in2, ms_width(H_F_IN2, er_in2), microstrip(0.24, H_F_IN2, er_in2)[0]))
    o.append("width tol -/+0.03 mm at 0.35 -> " + ", ".join("%.1f ohm" % microstrip(0.35 + d, H_F_IN1, ER_PP)[0] for d in (-0.03, 0.03)))
    o.append("Z0 at 6.49 GHz with w=0.35: %.1f ohm (dispersion)" % microstrip(0.35, H_F_IN1, ER_PP, f=F_CH5)[0])
    o.append("")
    o.append("CPWG, reference In1, er=%.1f:" % ER_PP)
    for s in (0.2, 0.3, 0.5):
        wc = cpwg_width(s, H_F_IN1, ER_PP)
        o.append("  gap %.2f -> w=%.3f mm, er_eff=%.2f" % (s, wc, cpwg(wc, s, H_F_IN1, ER_PP)[1]))
    o.append("  w=0.35 with a top GND pour at gap 0.3/0.5/0.75/inf: %s ohm" % (" / ".join(
        "%.1f" % cpwg(0.35, g, H_F_IN1, ER_PP)[0] for g in (0.3, 0.5, 0.75)) + " / %.1f" % microstrip(0.35, H_F_IN1, ER_PP)[0]))
    o.append("")
    for div in (10, 20):
        lg, p = fence_pitch_mm(divisor=div)
        o.append("lambda_g(6489.6 MHz)=%.2f mm -> lambda/%d = %.2f mm" % (lg, div, p))
    _, ee = microstrip(w1, H_F_IN1, ER_PP, f=F_CH5)
    o.append("delay: %.2f ps/mm  (1 cm = %.1f ps)" % (delay_ps_per_mm(ee), delay_ps_per_mm(ee) * 10))
    o.append("")
    o.append("IPC-2221 external 35um, dT=10C: " + ", ".join(
        "%.2fA -> %.2f mm" % (i, ipc2221_width_mm(i)) for i in (0.1, 0.5, 1.0, 1.2, 1.8, 3.4)))
    o.append("IPC-2221 internal 15.2um, dT=10C: " + ", ".join(
        "%.2fA -> %.2f mm" % (i, ipc2221_width_mm(i, t_mm=T_CU_IN, external=False)) for i in (0.5, 1.2, 1.8)))
    if fd:
        o.append("")
        o.append("finite-element solve (quasi-static; mask %.0f um conformal, er %.1f, an assumption):" % (T_MASK * 1e3, ER_MASK))
        for name, h, er in ALTERNATIVES[:2]:
            wb, wm = ms_width_fd(h, er, False), ms_width_fd(h, er, True)
            o.append("  %-30s 50 ohm: bare w=%.3f mm, masked w=%.3f mm" % (name, wb, wm))
    return "\n".join(o)


if __name__ == "__main__":
    import sys
    print(table(fd="--fd" in sys.argv))
