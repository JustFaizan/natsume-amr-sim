import json, numpy as np, layout as L, world as WD
def rects_from_mask(m, cell):
    """merge a boolean mask (0.1 m) sampled on a coarse cell grid into rectangles (rows with equal runs are stacked)"""
    st = int(round(cell / L.RES)); c = m[::st, ::st] if False else m.reshape(m.shape[0] // st, st, m.shape[1] // st, st).mean((1, 3)) > 0.5
    out = []; open_ = {}
    for j in range(c.shape[0] + 1):
        runs = []
        if j < c.shape[0]:
            row = c[j]; d = np.diff(np.concatenate([[0], row.astype(int), [0]]))
            runs = list(zip(np.flatnonzero(d == 1), np.flatnonzero(d == -1)))
        nxt = {}
        for r in runs:
            if r in open_: nxt[r] = open_.pop(r)
            else: nxt[r] = j
        for r, j0 in open_.items(): out.append([r[0] * cell, j0 * cell, r[1] * cell, j * cell])
        open_ = nxt
    return out
out = dict(plate=[L.W, L.D], wall_h=L.WALL_H, storey=L.STOREY, floors={})
for fl in ('G', 'F1'):
    w = WD.get(fl); f = L.FLOORS[fl]
    walls, gaps = w.walls()
    if fl == 'G':
        walk = rects_from_mask(w.walk, 0.5)
        rooms = []
        for k in ('lab', 'rad', 'pharm', 'er', 'support', 'opd', 'icu', 'ward', 'wait', 'ot'):
            pass
        # footprint blocks (2 m) coloured by room function
        cell = 2.0; st = int(cell / L.RES)
        foot = L._G_FOOT.reshape(L.shape()[0] // st, st, L.shape()[1] // st, st).mean((1, 3)) > 0.5
        for j in range(foot.shape[0]):
            i = 0
            while i < foot.shape[1]:
                if not foot[j, i]: i += 1; continue
                k = L._kind_at((i + .5) * cell, (j + .5) * cell); i0 = i
                while i < foot.shape[1] and foot[j, i] and L._kind_at((i + .5) * cell, (j + .5) * cell) == k: i += 1
                rooms.append(dict(name='', kind=k, x0=i0 * cell, y0=j * cell, x1=i * cell, y1=(j + 1) * cell))
        cores = [dict(name='A', x0=L.LOBBY[0], y0=L.LOBBY[1], x1=L.LOBBY[2], y1=L.LOBBY[3], far='N')]
        obst = []
    else:
        walk = [list(r) for _, r in f['walk']]
        rooms = [dict(name=n, kind=k, x0=a, y0=b, x1=c, y1=d) for n, k, a, b, c, d in f['rooms']]
        cores = [dict(name='A', x0=L.LOBBY[0], y0=L.LOBBY[1], x1=L.LOBBY[2], y1=L.LOBBY[3], far='N')]
        obst = []
    out['floors'][fl] = dict(rooms=rooms, walk=walk, obst=obst, walls=[list(s) for s in walls], gaps=[list(g) for g in gaps],
        doors=[dict(room=d['room'], kind=d['kind'], side=d['side'], c=d['c'], t=d['t'], w=d['w']) for d in w.doors], cores=cores, route=w.route)
json.dump(out, open('hospital_layout.json', 'w'))
print({k: (len(v['walls']), len(v['doors']), len(v['rooms']), len(v['walk'])) for k, v in out['floors'].items()})
