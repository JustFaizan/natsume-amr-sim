"""2.5D kinematic crowd + robot simulation for the synthetic tertiary-hospital block (two floors).
Pedestrians: social-force model (Helbing-Molnar type). Robot: unicycle with DWA-style local planner,
360-deg ray-cast LiDAR, the paper's speed cap / acceleration / stopping-distance rules.
ALL parameters below are assumptions unless the comment says otherwise. Evidence tag: [S].
"""
import numpy as np
from dataclasses import dataclass
import layout as L
import world as WD
from scipy.spatial import cKDTree


@dataclass
class P:
    dt: float = 0.05
    # pedestrians
    tau: float = 0.5                 # relaxation time (0.5 s as used in Moussaid et al. 2010)
    A_p: float = 3.0                 # assumed ped-ped repulsion strength (m/s^2)
    B_p: float = 0.25                # assumed ped-ped range (m)
    lam: float = 0.75                # anisotropy (assumed)
    k_c: float = 300.0               # contact stiffness (1/s^2, assumed)
    A_w: float = 5.0
    B_w: float = 0.20
    k_home: float = 1.0
    noise: float = 0.15
    k_tan: float = 0.5               # assumed side-stepping (tangential) share of the repulsion
    r_walk: float = 0.20
    r_wheel: float = 0.35
    frac_slow: float = 0.20          # assumed mix
    frac_wheel: float = 0.10
    v0_norm: tuple = (1.3, 0.2)      # mean, sd: 1.3 +/- 0.2 m/s as in Moussaid et al. 2010
    v0_slow: tuple = (0.8, 0.15)     # assumed
    v0_wheel: tuple = (0.8, 0.10)    # assumed
    static_frac: tuple = (('G', 0.45), ('F1', 0.30))
    # robot (values from the manuscript where stated)
    R_rob: float = 0.275             # 0.55 m diameter circular base (design drawing, 'Chassis design & dimensions')
    vmax: float = 0.6                # patient-zone cap [T]
    a_lin: float = 0.6               # a_safe [T]
    a_ang: float = 1.5               # assumed
    w_max: float = 1.0               # = a_safe / v at 0.6 m/s
    t_lat: float = 0.3               # planning latency [T]
    a_dec: float = 0.6
    margin: float = 0.10
    pad: float = 0.05                # planner inflation radius on top of R_rob (tuned)
    lidar_n: int = 180
    lidar_range: float = 8.0
    lidar_sigma: float = 0.02
    horizon: float = 2.0
    w_head: float = 1.0
    w_clear: float = 0.6
    w_vel: float = 0.8
    w_path: float = 0.5
    t_max: float = 1200.0
    warm: float = 40.0
    stall_s: float = 1.0
    prox: bool = False               # variant: proximity-dependent speed cap near any obstacle (assumed mitigation)
    prox_gap: float = 0.10
    prox_ramp: float = 0.50
    prox_vmin: float = 0.25


def d_stop(v, p):
    return v * p.t_lat + v * v / (2 * p.a_dec)



class Crowd:
    def __init__(s, floor, density, rng, p):
        s.p, s.rng, s.floor = p, rng, floor
        s.w = w = WD.get(floor)
        s.rob = None
        s.area = w.area
        N = max(2, int(round(density * w.area)))
        sf = dict(p.static_frac)[floor]
        ns = int(round(sf * N))
        s.N, s.ns = N, ns
        s.pos = np.zeros((N, 2)); s.vel = np.zeros((N, 2))
        s.r = np.full(N, p.r_walk); s.v0 = np.zeros(N)
        s.kind = np.zeros(N, int)
        s.home = np.zeros((N, 2))
        s.dest = np.zeros(N, int)
        s.active = np.ones(N, bool)
        s.is_w = np.arange(N) >= ns
        s.stall = np.zeros(N)
        s.hand = s.rng.choice([-1.0, 1.0], N)
        zones = w.zones; zw = np.array([z[4] for z in zones]); zw = zw / zw.sum()
        for i in range(ns):
            q = None
            for _ in range(400):
                z = zones[s.rng.choice(len(zones), p=zw)]
                c = np.array([s.rng.uniform(z[0], z[2]), s.rng.uniform(z[1], z[3])])
                if s._free(c, p.r_walk + 0.05, upto=i):
                    q = c; break
            if q is None:   # fall back to any free spot
                q = s._rand_free(p.r_walk + 0.05, upto=i)
            s.pos[i] = q; s.home[i] = q; s.kind[i] = 1
        for i in range(ns, N):
            s._new_walker(i, init=True)
        for _ in range(int(3 / p.dt)):
            s.step()
        s.vel[:] = 0

    def _rand_free(s, r, upto=None):
        w = s.w
        for _ in range(2000):
            q = np.array([s.rng.uniform(1, L.W - 1), s.rng.uniform(1, L.D - 1)])
            if s._free(q, r, upto=upto): return q
        return None

    def _free(s, q, r, upto=None, gap=0.15):
        if not s.w.is_free(q, r)[0]:
            return False
        if s.rob is not None and np.hypot(*(q - s.rob)) < r + s.p.R_rob + 0.4:
            return False
        n = s.N if upto is None else upto
        if n > 0:
            idx = np.flatnonzero(s.active[:n])
            d = np.hypot(*(s.pos[idx] - q).T)
            if np.any(d < s.r[idx] + r + gap):
                return False
        return True

    def _set_kind(s, i):
        u = s.rng.random(); p = s.p
        if u < p.frac_wheel:
            s.kind[i] = 2; s.r[i] = p.r_wheel; m, sd = p.v0_wheel
        elif u < p.frac_wheel + p.frac_slow:
            s.kind[i] = 0; s.r[i] = p.r_walk; m, sd = p.v0_slow
        else:
            s.kind[i] = 0; s.r[i] = p.r_walk; m, sd = p.v0_norm
        s.v0[i] = np.clip(s.rng.normal(m, sd), 0.4, 1.8)

    def _new_walker(s, i, init=False):
        s._set_kind(i)
        w = s.w
        for _ in range(80):
            if init:
                q = np.array([s.rng.uniform(1, L.W - 1), s.rng.uniform(1, L.D - 1)])
            else:
                k = s.rng.choice(len(w.por), p=w.pw)
                q = w.por[k] + s.rng.uniform(-0.3, 0.3, 2)
            if s._free(q, s.r[i] + 0.05, upto=None if not init else i):
                s.active[i] = True
                s.pos[i] = q; s.vel[i] = 0; s.stall[i] = 0
                for _ in range(40):
                    d = s.rng.choice(len(w.por), p=w.pw)
                    if np.hypot(*(w.por[d] - q)) > 15:
                        break
                s.dest[i] = d
                return
        s.active[i] = False
        s.pos[i] = (-1e4 - 10 * i, -1e4)

    def step(s, robot=None):
        p = s.p; N = s.N; pos, vel = s.pos, s.vel; w = s.w
        act = s.active
        e = np.zeros((N, 2))
        wk = np.flatnonzero(s.is_w & act)
        if len(wk):
            e[wk] = w.route_dir(pos[wk], s.dest[wk])
            # steer straight to the portal when it is within 2 m
            dd = w.por[s.dest[wk]] - pos[wk]; dl = np.hypot(dd[:, 0], dd[:, 1])
            near = dl < 2.0
            e[wk[near]] = dd[near] / np.maximum(dl[near], 1e-6)[:, None]
        wt = np.flatnonzero(~s.is_w)
        tgt_vec = s.home - pos
        acc = np.zeros((N, 2))
        acc[s.is_w] = (s.v0[s.is_w, None] * e[s.is_w] - vel[s.is_w]) / p.tau
        acc[~s.is_w] = (0 - vel[~s.is_w]) / p.tau + p.k_home * tgt_vec[~s.is_w]
        # pedestrian-pedestrian (sparse pairs)
        ia = np.flatnonzero(act)
        if len(ia) > 1:
            tr = cKDTree(pos[ia]); pr = tr.query_pairs(1.6, output_type='ndarray')
            if len(pr):
                a = ia[pr[:, 0]]; b = ia[pr[:, 1]]
                diff = pos[a] - pos[b]; dd = np.maximum(np.hypot(diff[:, 0], diff[:, 1]), 1e-6)
                n = diff / dd[:, None]
                g = (s.r[a] + s.r[b]) - dd
                mag = p.A_p * np.exp(np.minimum(g / p.B_p, 30)) + p.k_c * np.maximum(g, 0)
                wa = p.lam + (1 - p.lam) * (1 + (-(n * e[a]).sum(1))) / 2     # a feels b
                wb = p.lam + (1 - p.lam) * (1 + ((n * e[b]).sum(1))) / 2      # b feels a (n reversed)
                ta = np.stack([-n[:, 1], n[:, 0]], 1) * s.hand[a][:, None]; tb = np.stack([-n[:, 1], n[:, 0]], 1) * s.hand[b][:, None]
                fa = (mag * wa)[:, None] * (n + p.k_tan * ta); fb = -(mag * wb)[:, None] * (n + p.k_tan * tb)
                acc[:, 0] += np.bincount(a, fa[:, 0], N) + np.bincount(b, fb[:, 0], N)
                acc[:, 1] += np.bincount(a, fa[:, 1], N) + np.bincount(b, fb[:, 1], N)
        if robot is not None:
            dv = pos - robot[:2]
            dr = np.maximum(np.hypot(dv[:, 0], dv[:, 1]), 1e-6)
            nr = dv / dr[:, None]
            gr = (s.r + p.R_rob) - dr
            m = (dr < 2.5) & act
            mr = np.where(m, p.A_p * np.exp(np.minimum(gr / p.B_p, 30)) + p.k_c * np.maximum(gr, 0), 0)
            cphr = -(nr * e).sum(-1)
            wr = p.lam + (1 - p.lam) * (1 + cphr) / 2
            acc += (mr * wr)[:, None] * (nr + p.k_tan * np.stack([-nr[:, 1], nr[:, 0]], 1) * s.hand[:, None])
        # walls via clearance field
        j, i = w.ij(np.where(act[:, None], pos, 0.0))
        sd = w.sdf[j, i]
        gw = s.r - sd
        magw = p.A_w * np.exp(np.minimum(gw / p.B_w, 30)) + p.k_c * np.maximum(gw, 0)
        magw = np.where(act & (sd < 2.0), magw, 0)
        acc[:, 0] += magw * w.gx[j, i]; acc[:, 1] += magw * w.gy[j, i]
        acc += s.rng.normal(0, p.noise, (N, 2))
        acc[~act] = 0
        vel += acc * p.dt
        vmx = np.where(s.is_w, 1.3 * s.v0, 0.5)
        sp = np.hypot(vel[:, 0], vel[:, 1])
        vel *= np.minimum(1, vmx / np.maximum(sp, 1e-6))[:, None]
        pos[act] += vel[act] * p.dt
        # arrival / stall handling
        if len(wk):
            dl = np.hypot(*(pos[wk] - w.por[s.dest[wk]]).T)
            s.stall[wk] = np.where(sp[wk] < 0.08, s.stall[wk] + p.dt, 0)
            for i_ in wk[(dl < 0.9) | (s.stall[wk] > 25)]:
                s._new_walker(i_)
        for i_ in np.flatnonzero(~act & s.is_w):
            s._new_walker(i_)


# ===================================================================== robot
def lidar(crowd, robot, p, rng):
    ang = np.linspace(0, 2 * np.pi, p.lidar_n, endpoint=False)
    dirs = np.stack([np.cos(ang), np.sin(ang)], 1)
    o = robot[:2]
    best = np.full(p.lidar_n, p.lidar_range)
    idx = np.flatnonzero(crowd.active)
    if len(idx):
        c = crowd.pos[idx] - o
        near = np.hypot(c[:, 0], c[:, 1]) < p.lidar_range + 0.5
        c = c[near]; rr = crowd.r[idx][near]
        if len(c):
            b = dirs @ c.T
            cc = (c ** 2).sum(1) - rr ** 2
            disc = b ** 2 - cc[None]
            ok = (disc >= 0) & (b > 0)
            t = np.where(ok, b - np.sqrt(np.maximum(disc, 0)), np.inf)
            best = np.minimum(best, t.min(1))
    # static structure: ray-march the occupancy grid (0.05 m steps)
    w = crowd.w
    ts = np.arange(0.1, p.lidar_range, 0.05)
    X = o[0] + dirs[:, 0:1] * ts[None]; Y = o[1] + dirs[:, 1:2] * ts[None]
    ii = np.clip((X / L.RES).astype(int), 0, w.Wd - 1); jj = np.clip((Y / L.RES).astype(int), 0, w.H - 1)
    blocked = ~w.free[jj, ii]
    hit = blocked.any(1)
    first = np.where(hit, blocked.argmax(1), 0)
    tw = np.where(hit, ts[first], np.inf)
    best = np.minimum(best, tw)
    h = best < p.lidar_range - 1e-6
    r = best[h] + rng.normal(0, p.lidar_sigma, h.sum())
    return o + dirs[h] * r[:, None]


def dwa(robot, pts, route, ri, p, dbg=None, poly=None):
    x, y, th, v, w = robot
    dtc = 0.1
    vlo = max(0.0, v - p.a_lin * dtc); vhi = min(p.vmax, v + p.a_lin * dtc)
    wlo = max(-p.w_max, w - p.a_ang * dtc); whi = min(p.w_max, w + p.a_ang * dtc)
    vs = np.unique(np.concatenate([np.linspace(vlo, vhi, 7), [0.0] if vlo == 0 else []]))
    ws = np.linspace(wlo, whi, 15)
    V, W = np.meshgrid(vs, ws, indexing='ij')
    # paper's rollover constraint: sqrt(a_x^2 + (v w)^2) <= a_safe, with a_x = commanded accel
    ax_ = (V - v) / dtc
    adm_roll = np.sqrt(ax_ ** 2 + (V * W) ** 2) <= p.a_lin + 1e-9
    K = int(p.horizon / 0.2)
    tk = (np.arange(1, K + 1) * 0.2)[None, None, :]
    Wm = np.where(np.abs(W) < 1e-3, 1e-3, W)[..., None]
    Vm = V[..., None]
    X = x + (Vm / Wm) * (np.sin(th + Wm * tk) - np.sin(th))
    Y = y - (Vm / Wm) * (np.cos(th + Wm * tk) - np.cos(th))
    TH = th + Wm * tk
    # local goal on route
    gi = min(ri + 15, len(route) - 1)
    gx, gy = route[gi]
    if len(pts):
        near = pts[np.hypot(pts[:, 0] - x, pts[:, 1] - y) < 5.0]
    else:
        near = np.zeros((0, 2))
    Rr = p.R_rob + p.pad
    if len(near):
        dx = X[..., None] - near[None, None, None, :, 0]
        dy = Y[..., None] - near[None, None, None, :, 1]
        dmin = np.sqrt(dx ** 2 + dy ** 2).min(-1)               # (nv,nw,K)
    else:
        dmin = np.full(X.shape, 9.0)
    coll = dmin <= Rr
    first = np.where(coll.any(-1), coll.argmax(-1), K)
    s_free = np.where(first < K, (first + 1) * 0.2 * V, 1e9)       # arc length until first predicted contact
    safe = s_free >= (d_stop(V, p) + p.margin) * (V > 1e-6) + 0 * V
    safe |= (V <= 1e-6)
    clear = np.clip(dmin.min(-1) - Rr, 0, 1.5) / 1.5
    hd = np.arctan2(gy - Y[..., -1], gx - X[..., -1]) - TH[..., -1]
    hd = np.abs((hd + np.pi) % (2 * np.pi) - np.pi)
    hs = 1 - hd / np.pi
    dev = np.full(V.shape, 1e9)
    ex, ey = X[..., -1], Y[..., -1]
    for (ax0, ay0), (bx0, by0) in zip(poly[:-1], poly[1:]):
        sx, sy = bx0 - ax0, by0 - ay0
        tt = np.clip(((ex - ax0) * sx + (ey - ay0) * sy) / (sx * sx + sy * sy), 0, 1)
        dev = np.minimum(dev, np.hypot(ex - (ax0 + tt * sx), ey - (ay0 + tt * sy)))
    ps = 1 - np.minimum(dev, 1.5) / 1.5
    score = p.w_head * hs + p.w_clear * clear + p.w_vel * V / p.vmax + p.w_path * ps
    if p.prox:
        d0 = np.hypot(near[:, 0] - x, near[:, 1] - y).min() if len(near) else 9.0
        cap = p.vmax * np.clip((d0 - p.R_rob - p.prox_gap) / p.prox_ramp, p.prox_vmin, 1.0)
        safe = safe & (V <= max(cap, vlo + 1e-9))
    score = np.where(safe & adm_roll, score, -1e9)
    if dbg is not None:
        dbg.update(V=V, W=W, safe=safe, roll=adm_roll, score=score, s_free=s_free, dmin=dmin)
    k = np.unravel_index(np.argmax(score), score.shape)
    if score[k] < -1e8:
        return 0.0, 0.0
    return float(V[k]), float(W[k])



def run(floor, density, seed=0, vmax=0.6, capture=0.0, p=None, robot_on=True, tmax=None):
    p = p or P()
    p = P(**{**p.__dict__, 'vmax': vmax})
    if tmax:
        p.t_max = tmax
    rng = np.random.default_rng(seed)
    cr = Crowd(floor, density, rng, p)
    w = cr.w
    for _ in range(int(p.warm / p.dt)):
        cr.step()
    rt = np.array(w.route)
    seg = np.hypot(*np.diff(rt, axis=0).T)
    n_s = np.maximum(1, (seg / 0.1).astype(int))
    route = np.vstack([np.linspace(rt[i], rt[i + 1], n_s[i], endpoint=False) for i in range(len(rt) - 1)] + [rt[-1:]])
    th0 = np.arctan2(*(route[min(10, len(route) - 1)] - route[0])[::-1])
    robot = np.array([route[0][0], route[0][1], th0, 0.0, 0.0])
    cr.rob = robot[:2]
    for i in np.flatnonzero(cr.active):
        for q in (rt[0], rt[-1]):
            if np.hypot(*(cr.pos[i] - q)) < 1.0:
                if cr.is_w[i]:
                    cr.active[i] = False; cr.pos[i] = (-1e4 - 10 * i, -1e4)
                else:
                    cr.pos[i] += (cr.pos[i] - q) / max(np.hypot(*(cr.pos[i] - q)), 1e-3) * 1.2
    route_len = float(seg.sum())
    out = dict(floor=floor, density=density, seed=seed, vmax=vmax, N=cr.N, area=round(cr.area, 1), route_len=route_len, success=0, t=np.nan, length=0.0,
               stops=0, stop_time=0.0, min_clear=9.0, contact_events=0, contact_moving=0, contact_deep=0, max_overlap=0.0, contact_time=0.0,
               t_clear05=0.0, walker_speed=np.nan, wall_time=0.0, wall_depth=0.0, rho_local_sum=0.0, rho_n=0)
    if not robot_on:
        sp = []; depths = []; npers = []
        for k in range(int(120 / p.dt)):
            cr.step()
            if k % 20 == 0:
                m = cr.active & cr.is_w & (cr.kind == 0) & (cr.v0 > 1.0)
                sp.append(np.hypot(*cr.vel[m].T).mean())
                ia = np.flatnonzero(cr.active)
                tr = cKDTree(cr.pos[ia]); pr = tr.query_pairs(1.0, output_type='ndarray')
                a = ia[pr[:, 0]]; b = ia[pr[:, 1]]
                ov = (cr.r[a] + cr.r[b]) - np.hypot(*(cr.pos[a] - cr.pos[b]).T)
                pos_ = ov > 0
                depths += list(ov[pos_])
                hit = np.zeros(cr.N, bool); hit[a[pos_]] = True; hit[b[pos_]] = True
                npers.append(hit[ia].mean())
        out['walker_speed'] = float(np.mean(sp))
        out['pp_frac_persons_overlapping'] = float(np.mean(npers))
        out['pp_depth_med_cm'] = float(np.median(depths) * 100) if depths else 0.0
        out['pp_depth_p95_cm'] = float(np.percentile(depths, 95) * 100) if depths else 0.0
        out['pp_depth_max_cm'] = float(np.max(depths) * 100) if depths else 0.0
        return out
    ri = 0; t = 0.0; nstep = 0
    cmd = (0.0, 0.0); pts = np.zeros((0, 2))
    stopped_for = 0.0; in_stop = False; in_contact = False; cur_depth = 0.0
    sp_samples = []; frames = []
    cap_every = int(round(capture / p.dt)) if capture else 0
    while t < p.t_max:
        if nstep % 2 == 0:
            pts = lidar(cr, robot, p, rng)
            lo, hi = ri, min(ri + 60, len(route) - 1)
            ri = lo + int(np.argmin(np.hypot(route[lo:hi + 1, 0] - robot[0], route[lo:hi + 1, 1] - robot[1])))
            cmd = dwa(robot, pts, route, ri, p, poly=rt)
        v, wv = robot[3], robot[4]
        v += np.clip(cmd[0] - v, -p.a_lin * p.dt, p.a_lin * p.dt)
        wv += np.clip(cmd[1] - wv, -p.a_ang * p.dt, p.a_ang * p.dt)
        robot[2] += wv * p.dt
        robot[0] += v * np.cos(robot[2]) * p.dt
        robot[1] += v * np.sin(robot[2]) * p.dt
        robot[3], robot[4] = v, wv
        out['length'] += v * p.dt
        cr.step(robot)
        t += p.dt; nstep += 1
        idx = np.flatnonzero(cr.active)
        dist = np.hypot(*(cr.pos[idx] - robot[:2]).T)
        gap = dist - cr.r[idx] - p.R_rob
        gmin = float(gap.min()) if len(gap) else 9.0
        out['min_clear'] = min(out['min_clear'], gmin)
        if gmin < 0.5:
            out['t_clear05'] += p.dt
        if nstep % 10 == 0:
            out['rho_local_sum'] += float((dist < 5.0).sum() / (np.pi * 25.0)); out['rho_n'] += 1
        cw = float(w.clearance(robot[:2])[0])
        if cw < p.R_rob:
            out['wall_time'] += p.dt; out['wall_depth'] = max(out['wall_depth'], p.R_rob - cw)
        if gmin <= 0:
            out['contact_time'] += p.dt
            if not in_contact:
                out['contact_events'] += 1
                if v > 0.05:
                    out['contact_moving'] += 1
            out['max_overlap'] = max(out['max_overlap'], -gmin)
            cur_depth = max(cur_depth, -gmin)
            in_contact = True
        else:
            if in_contact and cur_depth >= 0.10:
                out['contact_deep'] += 1
            if in_contact:
                cur_depth = 0.0
            in_contact = False
        if v < 0.05:
            stopped_for += p.dt
            out['stop_time'] += p.dt
            if stopped_for >= p.stall_s and not in_stop:
                out['stops'] += 1; in_stop = True
        else:
            stopped_for = 0.0; in_stop = False
        if nstep % 20 == 0:
            m = cr.active & cr.is_w & (cr.kind == 0) & (cr.v0 > 1.0)
            if m.any():
                sp_samples.append(np.hypot(*cr.vel[m].T).mean())
        if cap_every and nstep % cap_every == 0:
            near = dist < 40
            frames.append(dict(t=t, robot=robot.copy(), vel=cr.vel[idx][near].copy(), pos=cr.pos[idx][near].copy(), r=cr.r[idx][near].copy(), kind=cr.kind[idx][near].copy(), pts=pts.copy()))
        if np.hypot(*(robot[:2] - route[-1])) < 0.6:
            out['success'] = 1; out['t'] = t
            break
    if in_contact and cur_depth >= 0.10:
        out['contact_deep'] += 1
    out['walker_speed'] = float(np.mean(sp_samples)) if sp_samples else np.nan
    out['free_time'] = float(len(route) * 0.1 / vmax)
    out['rho_local'] = out['rho_local_sum'] / max(out['rho_n'], 1)
    if capture:
        out['frames'] = frames
    return out


if __name__ == '__main__':
    import time, sys
    fl = sys.argv[1] if len(sys.argv) > 1 else 'G'
    dens = float(sys.argv[2]) if len(sys.argv) > 2 else 0.10
    t0 = time.time()
    r = run(fl, dens, seed=1)
    print({k: (round(v, 3) if isinstance(v, float) else v) for k, v in r.items()}, 'wall s', round(time.time() - t0, 1))
