"""Rasterised world for one floor: free-space mask, signed clearance field, pedestrian route fields, portals,
waiting zones, 3D wall segments and the robot route. Built from layout2 and cached on disk."""
import os, pickle
import numpy as np
from scipy import ndimage
from scipy.sparse import coo_matrix
from scipy.sparse.csgraph import dijkstra
import layout as L

RES = L.RES
CRES = 0.5           # coarse routing resolution for pedestrians
CACHE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'cache')
_NB = [(-1, 0), (1, 0), (0, -1), (0, 1), (-1, -1), (-1, 1), (1, -1), (1, 1)]


def _graph(freec, sdfc, res, k_pen=3.0, scale=0.7):
    H, W = freec.shape
    idx = -np.ones((H, W), int); idx[freec] = np.arange(freec.sum())
    rows, cols, ws = [], [], []
    pen = 1 + k_pen * np.exp(-sdfc / scale)
    for dj, di in _NB:
        j0, j1 = max(0, -dj), min(H, H - dj); i0, i1 = max(0, -di), min(W, W - di)
        a = idx[j0:j1, i0:i1]; b = idx[j0 + dj:j1 + dj, i0 + di:i1 + di]
        m = (a >= 0) & (b >= 0)
        pa = pen[j0:j1, i0:i1][m]; pb = pen[j0 + dj:j1 + dj, i0 + di:i1 + di][m]
        d = res * np.hypot(dj, di)
        rows.append(a[m]); cols.append(b[m]); ws.append(d * 0.5 * (pa + pb))
    n = int(freec.sum())
    G = coo_matrix((np.concatenate(ws), (np.concatenate(rows), np.concatenate(cols))), shape=(n, n)).tocsr()
    return G, idx


class World:
    def __init__(s, floor):
        s.floor = floor
        walk, obst = L.masks(floor)
        s.walk = walk; s.free = walk & ~obst
        # clearance (m) from cell centres to nearest blocked cell, minus half cell
        s.sdf = (ndimage.distance_transform_edt(s.free) * RES - RES / 2).astype(np.float32)
        s.sdf[~s.free] = 0
        sm = ndimage.gaussian_filter(s.sdf, 1.0)
        gy, gx = np.gradient(sm)
        nrm = np.maximum(np.hypot(gx, gy), 1e-6)
        s.gx = (gx / nrm).astype(np.float32); s.gy = (gy / nrm).astype(np.float32)
        s.H, s.Wd = s.free.shape
        s.area = float(s.free.sum() * RES * RES)
        s.walk_area = float(s.walk.sum() * RES * RES)
        # coarse
        step = int(round(CRES / RES))
        cc = s.free[step // 2::step, step // 2::step] & (s.sdf[step // 2::step, step // 2::step] >= 0.3)
        s.coarse_free = cc; s.coarse_sdf = s.sdf[step // 2::step, step // 2::step]
        s.G, s.cidx = _graph(cc, s.coarse_sdf, CRES)
        s.doors = L.doors(floor)
        s._portals(); s._zones()
        s._fields()

    # ------------------------------------------------------------------ geometry helpers
    def ij(s, pos):
        i = np.clip((pos[:, 0] / RES).astype(int), 0, s.Wd - 1); j = np.clip((pos[:, 1] / RES).astype(int), 0, s.H - 1)
        return j, i

    def clearance(s, pos):
        j, i = s.ij(np.atleast_2d(pos)); return s.sdf[j, i]

    def is_free(s, q, r):
        q = np.atleast_2d(q); j, i = s.ij(q)
        return s.free[j, i] & (s.sdf[j, i] >= r)

    def snap(s, q, minc=0.5, rad=2.5):
        q = np.array(q, float)
        if s.clearance(q)[0] >= minc: return q
        best = None
        for r in np.arange(0.2, rad, 0.2):
            for a in np.linspace(0, 2 * np.pi, 24, endpoint=False):
                p = q + r * np.array([np.cos(a), np.sin(a)])
                if 0 < p[0] < L.W and 0 < p[1] < L.D and s.clearance(p)[0] >= minc: return p
        return q

    # ------------------------------------------------------------------ portals & zones
    def _portals(s):
        P = []
        for d in s.doors:
            if d['kind'] not in L.PORTAL_W: continue
            nx, ny = d['nrm']
            if d['side'] in 'SN': q = (d['t'], d['c'] + ny * 0.9)
            else: q = (d['c'] + nx * 0.9, d['t'])
            q = s.snap(q, 0.45)
            P.append((q[0], q[1], L.PORTAL_W[d['kind']], d['room']))
        for name, x, y, w in L.ENTRANCES[s.floor]: P.append((x, y, w, name))
        for k, (x, y) in L.CORE_LOBBY[s.floor].items():
            P.append((x, y, {'A': 5.0, 'B': 2.0, 'C': 2.0}[k], f'Lift core {k}'))
        for x, y in L.STAIR_PORTALS[s.floor]: P.append((x, y, 0.8, 'Stairs'))
        # corridor ends
        for x, y in L.CORR_ENDS[s.floor]: P.append((x, y, 0.4, 'Corridor end'))
        P = [(*s.snap((x, y), 0.45), w, n) for x, y, w, n in P]
        s.portals = P
        s.por = np.array([[p[0], p[1]] for p in P]); w = np.array([p[2] for p in P]); s.pw = w / w.sum()

    def _zones(s):
        Z = []
        for d in s.doors:
            if d['kind'] not in L.ZONE_KINDS: continue
            nx, ny = d['nrm']; w = d['w']
            if d['side'] in 'SN':
                y0, y1 = sorted((d["c"] + ny * 0.3, d["c"] + ny * 1.5)); Z.append((d['t'] - w - 1.0, y0, d['t'] + w + 1.0, y1, L.ZONE_KINDS[d['kind']]))
            else:
                x0, x1 = sorted((d["c"] + nx * 0.3, d["c"] + nx * 1.5)); Z.append((x0, d['t'] - w - 1.0, x1, d['t'] + w + 1.0, L.ZONE_KINDS[d['kind']]))
        s.zones = Z

    def _fields(s):
        s.nd = len(s.por)
        pc = np.array([[int(p[1] / CRES), int(p[0] / CRES)] for p in s.por])
        H, W = s.coarse_free.shape
        pc[:, 0] = np.clip(pc[:, 0], 0, H - 1); pc[:, 1] = np.clip(pc[:, 1], 0, W - 1)
        src = []
        for j, i in pc:
            if s.cidx[j, i] < 0:   # nearest coarse free cell
                dj = ndimage.distance_transform_edt(~s.coarse_free, return_indices=True)[1]
                j, i = dj[0][j, i], dj[1][j, i]
            src.append(s.cidx[j, i])
        D = dijkstra(s.G, directed=True, indices=src)             # (nd, nfree)
        Df = np.full((s.nd, H, W), np.inf, np.float32)
        Df[:, s.coarse_free] = D
        s.Df = Df
        # direction field: step to the neighbour with the smallest D
        pad = np.pad(Df, ((0, 0), (1, 1), (1, 1)), constant_values=np.inf)
        best = Df.copy(); dx = np.zeros_like(Df); dy = np.zeros_like(Df)
        for dj, di in _NB:
            nb = pad[:, 1 + dj:1 + dj + H, 1 + di:1 + di + W]
            m = nb < best - 1e-6
            best = np.where(m, nb, best); dx = np.where(m, di, dx); dy = np.where(m, dj, dy)
        nrm = np.maximum(np.hypot(dx, dy), 1e-6)
        s.dirx = (dx / nrm).astype(np.float32); s.diry = (dy / nrm).astype(np.float32)

    def route_dir(s, pos, dest):
        """Desired unit direction for people at pos heading to portal index dest (array)."""
        ci = np.clip((pos[:, 0] / CRES).astype(int), 0, s.coarse_free.shape[1] - 1)
        cj = np.clip((pos[:, 1] / CRES).astype(int), 0, s.coarse_free.shape[0] - 1)
        return np.stack([s.dirx[dest, cj, ci], s.diry[dest, cj, ci]], 1)

    # ------------------------------------------------------------------ robot route
    def robot_route(s, a=None, b=None, res=0.2, eps=0.4, minclr=0.55):
        if a is None: a, b = L.ROUTE_ENDS[s.floor]
        step = int(round(res / RES))
        fr = s.free[step // 2::step, step // 2::step] & (s.sdf[step // 2::step, step // 2::step] >= 0.45)
        G, idx = _graph(fr, s.sdf[step // 2::step, step // 2::step], res, k_pen=6.0, scale=0.9)
        def node(q):
            j = int(np.clip(q[1] / res, 0, fr.shape[0] - 1)); i = int(np.clip(q[0] / res, 0, fr.shape[1] - 1))
            if idx[j, i] >= 0: return j, i
            dj, di = ndimage.distance_transform_edt(~fr, return_indices=True)[1]
            return dj[j, i], di[j, i]
        ja, ia = node(a); jb, ib = node(b)
        d, pred = dijkstra(G, directed=True, indices=idx[ja, ia], return_predecessors=True)
        inv = np.argwhere(idx >= 0); lut = {int(idx[j, i]): (j, i) for j, i in inv}
        k = int(idx[jb, ib]); path = []
        while k >= 0:
            j, i = lut[k]; path.append(((i + 0.5) * res, (j + 0.5) * res)); k = pred[k]
        path = np.array(path[::-1])
        path = _dp(path, eps)
        path[0] = a; path[-1] = b
        # refine any segment that comes closer than minclr to a wall
        for _ in range(4):
            out = [path[0]]
            for p0, p1 in zip(path[:-1], path[1:]):
                n = max(2, int(np.hypot(*(p1 - p0)) / 0.1))
                pts = np.linspace(p0, p1, n)
                c = s.clearance(pts)
                if c.min() < minclr and np.hypot(*(p1 - p0)) > 1.0:
                    m = pts[int(np.argmin(c))]; out.append(s.snap(m + (0, 0), 0.9)); out.append(p1)
                else: out.append(p1)
            path = np.array(out)
        return [tuple(map(float, p)) for p in path]

    # ------------------------------------------------------------------ 3D walls
    def walls(s):
        """Wall segments (x0,y0,x1,y1,railing_flag) tracing the walkable region boundary, door gaps removed."""
        wk = s.walk
        segs = []
        up = wk[1:, :] != wk[:-1, :]           # horizontal edges between row j and j+1 -> y=(j+1)*RES
        for j in range(up.shape[0]):
            row = up[j]
            if not row.any(): continue
            d = np.diff(np.concatenate([[0], row.astype(int), [0]]))
            for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
                segs.append(('h', round((j + 1) * RES, 2), round(a * RES, 2), round(b * RES, 2)))
        lf = wk[:, 1:] != wk[:, :-1]
        for i in range(lf.shape[1]):
            col = lf[:, i]
            if not col.any(): continue
            d = np.diff(np.concatenate([[0], col.astype(int), [0]]))
            for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)):
                segs.append(('v', round((i + 1) * RES, 2), round(a * RES, 2), round(b * RES, 2)))
        # outer boundary of the walkable region on the plate edge
        for j, edge in ((0, 0.0), (s.H - 1, L.D)):
            row = wk[j]
            if row.any():
                d = np.diff(np.concatenate([[0], row.astype(int), [0]]))
                for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)): segs.append(('h', edge, round(a * RES, 2), round(b * RES, 2)))
        for i, edge in ((0, 0.0), (s.Wd - 1, L.W)):
            col = wk[:, i]
            if col.any():
                d = np.diff(np.concatenate([[0], col.astype(int), [0]]))
                for a, b in zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)): segs.append(('v', edge, round(a * RES, 2), round(b * RES, 2)))
        gaps = [L.door_gap(d) for d in s.doors]
        # remove duplicates
        segs = list(dict.fromkeys(segs))
        voids = [r[2:] for r in L.FLOORS[s.floor]['rooms'] if r[1] == 'void']
        out = []; lint = []
        for ax, c, a, b in segs:
            pieces = [(a, b)]
            for g in gaps:
                if g[0] == ax and abs(g[1] - c) < 0.06:
                    new = []
                    for (p, q) in pieces:
                        if g[3] <= p or g[2] >= q: new.append((p, q)); continue
                        if g[2] > p: new.append((p, g[2]))
                        if g[3] < q: new.append((g[3], q))
                    pieces = new
            for p, q in pieces:
                if q - p < 0.05: continue
                mid = ((p + q) / 2, c) if ax == 'h' else (c, (p + q) / 2)
                rail = any(r[0] - 0.3 <= mid[0] <= r[2] + 0.3 and r[1] - 0.3 <= mid[1] <= r[3] + 0.3 for r in voids)
                out.append((ax, c, p, q, int(rail)))
        for g in gaps: lint.append(g)
        return out, lint


def _dp(pts, eps):
    if len(pts) < 3: return pts
    a, b = pts[0], pts[-1]; ab = b - a; n = np.hypot(*ab)
    if n < 1e-9: d = np.hypot(*(pts - a).T)
    else: d = np.abs(ab[0] * (pts[:, 1] - a[1]) - ab[1] * (pts[:, 0] - a[0])) / n
    k = int(np.argmax(d))
    if d[k] > eps:
        return np.vstack([_dp(pts[:k + 1], eps)[:-1], _dp(pts[k:], eps)])
    return np.vstack([a, b])


_cache = {}


def get(floor):
    if floor in _cache: return _cache[floor]
    os.makedirs(CACHE, exist_ok=True)
    fn = os.path.join(CACHE, f'world_{floor}.pkl')
    if os.path.exists(fn):
        w = pickle.load(open(fn, 'rb'))
    else:
        w = World(floor); w.route = w.robot_route(); pickle.dump(w, open(fn, 'wb'), protocol=4)
    _cache[floor] = w
    return w


if __name__ == '__main__':
    import time
    for fl in ('G', 'F1'):
        t = time.time(); w = get(fl)
        rt = np.array(w.route)
        print(fl, 'free m2', round(w.area), 'walk m2', round(w.walk_area), 'portals', w.nd, 'zones', len(w.zones), 'route pts', len(rt),
              'len', round(float(np.hypot(*np.diff(rt, axis=0).T).sum()), 1), 'min clr', round(float(min(w.clearance(np.linspace(a, b, 60)).min() for a, b in zip(rt[:-1], rt[1:]))), 2),
              'time', round(time.time() - t, 1))
        print(np.round(rt, 1).tolist())
