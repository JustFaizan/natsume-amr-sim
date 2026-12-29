"""Hospital block used for the crowd simulation, two floors on a 240 m x 140 m plate (metres).
GROUND FLOOR: the walkable network (green circulation corridors + central lobby) is traced from a ground-floor plan
supplied by the authors (data/G_raster.npz, made by gen_ground_raster.py). Image scale is ASSUMED: the long east-west
corridor labelled 3.2 m on the plan is set to 3.2 m (8.5 px/m). Door positions are placed every ~8 m along corridor
edges that face the building footprint; room function (kind) of each door is assigned by region from the plan labels
(partly illegible in the source image), so it is an interpretation.
FIRST FLOOR: no plan available; ASSUMED ward / ICU / OT floor designed by the authors (few OPD rooms, many wards,
two ICU rings, an OT ring, CSSD/PACU) on the same plate and the same central lift lobby.
All coordinates are metres; y points up. Same interface as the earlier layout2 module."""
import os
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
_d = np.load(os.path.join(HERE, 'data', 'G_raster.npz'))
W, D = float(_d['W']), float(_d['D'])
RES = 0.1
STOREY = 4.2
WALL_H = 3.2
_X0, _Y1, _PXM, _MARG = float(_d['x0']), float(_d['y1']), float(_d['PXM']), float(_d['MARG'])
_S = 2720 / 2576.0


def to_m(dx, dy):
    """display-image coordinates of the supplied plan (2576 px wide) -> metres"""
    return ((dx * _S - _X0) / _PXM + _MARG, (_Y1 - dy * _S) / _PXM + _MARG)


def R(x0, y0, x1, y1):
    return (round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1))


def split(x0, x1, y0, y1, n, prefix, kind, start=1, vertical=False):
    out = []
    for i in range(n):
        if not vertical:
            a = x0 + (x1 - x0) * i / n; b = x0 + (x1 - x0) * (i + 1) / n
            out.append((f'{prefix} {start + i}' if prefix else '', kind, *R(a, y0, b, y1)))
        else:
            a = y0 + (y1 - y0) * i / n; b = y0 + (y1 - y0) * (i + 1) / n
            out.append((f'{prefix} {start + i}' if prefix else '', kind, *R(x0, a, x1, b)))
    return out


LOBBY = R(96.7, 61.0, 115.9, 77.1)

# ------------------------------------------------------------------------------------------ first floor (assumed)
F_WALK = [
    ('lobby', LOBBY), ('spineW', R(30, 67.4, 96.7, 70.6)), ('spineE', R(115.9, 67.4, 210, 70.6)),
    # north ward ring
    ('nN', R(103, 77.1, 106.2, 118.2)), ('nTop', R(103, 115, 175, 118.2)), ('nBot', R(103, 80, 175, 83.2)), ('nE', R(171.8, 80, 175, 118.2)),
    # south corridor + ICU ring
    ('sS', R(103, 32, 106.2, 61.0)), ('icuB', R(85, 8, 130, 11.2)), ('icuW', R(85, 8, 88.2, 32)), ('icuE', R(126.8, 8, 130, 32)), ('icuT', R(85, 28.8, 130, 32)),
    # OT ring
    ('otB', R(150, 36, 210, 39.2)), ('otW', R(150, 36, 153.2, 67.4)), ('otE', R(206.8, 36, 210, 67.4)),
    # west ward ring
    ('wTop', R(30, 100, 96.7, 103.2)), ('wW', R(30, 67.4, 33.2, 103.2)), ('wE', R(93.5, 67.4, 96.7, 103.2)),
]
F_ROOMS = (
    split(33.2, 93.5, 70.6, 83, 6, 'Ward', 'ward', 1) + split(33.2, 93.5, 87, 100, 6, 'Ward', 'ward', 7) + [('Nursing station', 'support', *R(33.2, 83, 93.5, 87))]
    + split(30, 96.7, 103.2, 125, 6, 'Ward', 'ward', 13)
    + split(8, 30, 67.4, 103.2, 4, 'Ward', 'ward', 19, vertical=True)
    + split(60, 96.7, 48, 67.4, 4, 'OPD', 'opd', 1) + split(30, 60, 48, 67.4, 3, 'Ward', 'ward', 23)
    + split(106.2, 171.8, 83.2, 95, 7, 'Ward', 'ward', 26) + split(106.2, 171.8, 103, 115, 7, 'Ward', 'ward', 33)
    + [('Nursing station', 'support', *R(106.2, 95, 171.8, 103))]
    + split(103, 175, 118.2, 135, 8, 'Ward', 'ward', 40)
    + split(175, 215, 80, 118.2, 4, 'Ward', 'ward', 48, vertical=True)
    + split(115.9, 171.8, 70.6, 80, 5, 'Ward', 'ward', 52)
    + split(88.2, 126.8, 11.2, 19, 6, 'ICU', 'icu', 1) + split(88.2, 126.8, 21, 28.8, 6, 'ICU', 'icu', 7)
    + [('ICU station', 'support', *R(88.2, 19, 126.8, 21))]
    + split(153.2, 206.8, 56, 67.4, 6, 'OT', 'ot', 1) + split(153.2, 189, 39.2, 50, 3, 'CSSD', 'support', 1)
    + [('PACU', 'icu', *R(189, 39.2, 206.8, 50)), ('Scrub / sterile', 'support', *R(153.2, 50, 206.8, 56))]
    + split(106.2, 150, 39.2, 61, 3, 'ICU', 'icu', 13) + split(106.2, 150, 61, 67.4, 1, 'Pre-op', 'wait', 1)
    + split(60, 103, 32, 48, 4, 'Ward', 'ward', 56, vertical=False)
)
F_OBST = []

# ------------------------------------------------------------------------------------------ ground floor (traced)
# room function by region of the supplied plan, display-image coordinates (x0, y0, x1, y1, kind); first match wins
KIND_REGIONS = [
    (1210, 238, 1335, 272, 'pharm'), (1195, 180, 1335, 350, 'lab'),
    (430, 195, 645, 340, 'er'), (430, 95, 560, 200, 'er'),
    (1960, 380, 2250, 540, 'ot'), (1960, 540, 2250, 595, 'pharm'), (1960, 740, 2250, 820, 'icu'),
    (1700, 470, 1880, 560, 'icu'), (1360, 255, 1700, 460, 'ward'), (2150, 420, 2250, 740, 'ward'), (1960, 820, 2150, 900, 'ward'),
    (1390, 950, 1620, 1110, 'pharm'), (1390, 800, 1620, 950, 'rad'), (770, 940, 1190, 1060, 'rad'),
    (770, 820, 1190, 940, 'ward'), (1225, 700, 1330, 1110, 'opd'),
    (960, 95, 1195, 340, 'support'), (600, 480, 960, 600, 'support'), (960, 560, 1160, 690, 'support'),
]
ENTRANCES = {
    'G': [('Exit NW', *to_m(470, 212), 3.0), ('Exit W', *to_m(622, 607), 3.0), ('Exit S', *to_m(1072, 1095), 2.5),
          ('Exit C', *to_m(1335, 675), 2.5), ('Exit NE', *to_m(1485, 300), 2.5), ('Exit SE', *to_m(2078, 885), 2.5)],
    'F1': []}
CORE_LOBBY = {'G': {'A': (106.3, 69.0)}, 'F1': {'A': (106.3, 69.0), 'B': (32.0, 69.0), 'C': (208.0, 69.0)}}
STAIR_PORTALS = {'G': [(100.0, 63.0)], 'F1': [(100.0, 63.0)]}
CORR_ENDS = {'G': [], 'F1': [(31.5, 69.0), (208.5, 69.0)]}
ROUTE_ENDS = {'G': ((153.8, 106.0), (99.5, 103.5)),    # NE ward-wing station -> pathology laboratory door (north corridor)
              'F1': ((173.4, 116.6), (106.3, 69.0))}    # far end of north ward ring -> lift lobby
ROUTE_NAMES = {'G': ('NE ward station', 'Pathology lab'), 'F1': ('North ward station', 'Lift lobby')}
DOOR_W = {'opd': 1.2, 'lab': 1.8, 'rad': 1.8, 'pharm': 4.0, 'er': 2.4, 'ward': 1.5, 'icu': 1.8, 'ot': 1.8,
          'support': 1.2, 'wait': 2.0, 'stairs': 1.4, 'lift': 2.0}
PORTAL_W = {'opd': 1.0, 'lab': 2.5, 'rad': 1.6, 'pharm': 3.5, 'er': 2.0, 'ward': 1.0, 'icu': 1.2, 'ot': 0.8,
            'support': 0.3, 'wait': 1.0, 'stairs': 0.7}
ZONE_KINDS = {'opd': 1.0, 'lab': 1.5, 'rad': 1.0, 'pharm': 2.0, 'er': 1.2, 'ward': 0.6, 'icu': 2.0, 'wait': 1.5}
SPACING = 8.0   # ground-floor door spacing along corridor edges (m)

_G_WALK = _d['walk']; _G_FOOT = _d['foot']


def rects_mask(rects, shape):
    m = np.zeros(shape, bool)
    for r in rects:
        i0, i1 = int(round(r[0] / RES)), int(round(r[2] / RES)); j0, j1 = int(round(r[1] / RES)), int(round(r[3] / RES))
        m[j0:j1, i0:i1] = True
    return m


def shape():
    return (int(round(D / RES)), int(round(W / RES)))


FLOORS = {'G': dict(walk=[('corridors+lobby', LOBBY)], rooms=[], obst=[]),
          'F1': dict(walk=F_WALK, rooms=F_ROOMS, obst=F_OBST)}


def masks(floor):
    if floor == 'G':
        return _G_WALK.copy(), np.zeros(shape(), bool)
    f = FLOORS[floor]
    return rects_mask([r for _, r in f['walk']], shape()), rects_mask([r for _, r in f['obst']], shape())


def _kind_at(x, y):
    # metre -> display coords
    dx = ((x - _MARG) * _PXM + _X0) / _S; dy = (_Y1 - (y - _MARG) * _PXM) / _S
    for a, b, c, d, k in KIND_REGIONS:
        if a <= dx <= c and b <= dy <= d: return k
    return 'opd'


def _doors_G():
    walk, foot = _G_WALK, _G_FOOT
    H, Wd = walk.shape
    rng = np.random.default_rng(7)
    out = []
    lx0, ly0, lx1, ly1 = LOBBY
    def lobby(x, y): return lx0 - 1 <= x <= lx1 + 1 and ly0 - 1 <= y <= ly1 + 1
    def near_exit(x, y): return any(np.hypot(x - e[1], y - e[2]) < 4.0 for e in ENTRANCES['G'])
    off = int(1.2 / RES)
    # edges: ('S', normal -y): walk[j,i] & ~walk[j-1,i]; 'N': walk[j,i] & ~walk[j+1,i]; 'W','E' similarly
    specs = [('S', 0, -1), ('N', 0, 1), ('W', -1, 0), ('E', 1, 0)]
    cnt = 0
    for sd, nx, ny in specs:
        if sd in 'SN':
            sh = np.roll(walk, -ny, axis=0)      # neighbour in normal direction
            edge = walk & ~sh
            for j in range(1, H - 1):
                row = edge[j]
                if not row.any(): continue
                dd = np.diff(np.concatenate([[0], row.astype(int), [0]]))
                for a, b in zip(np.flatnonzero(dd == 1), np.flatnonzero(dd == -1)):
                    cc = (j + (1 if sd == 'N' else 0)) * RES
                    _place(out, sd, cc, a * RES, b * RES, (nx, ny), foot, rng, lobby, near_exit, off)
        else:
            sh = np.roll(walk, -nx, axis=1)
            edge = walk & ~sh
            for i in range(1, Wd - 1):
                col = edge[:, i]
                if not col.any(): continue
                dd = np.diff(np.concatenate([[0], col.astype(int), [0]]))
                for a, b in zip(np.flatnonzero(dd == 1), np.flatnonzero(dd == -1)):
                    cc = (i + (1 if sd == 'E' else 0)) * RES
                    _place(out, sd, cc, a * RES, b * RES, (nx, ny), foot, rng, lobby, near_exit, off)
    return out


def _place(out, sd, c, a, b, nrm, foot, rng, lobby, near_exit, off):
    L_ = b - a
    if L_ < 4.0: return
    n = max(1, int(round((L_ - 2.0) / SPACING)))
    for k in range(n):
        t = a + 1.0 + (L_ - 2.0) * (k + 0.5) / n
        x, y = ((t, c) if sd in 'SN' else (c, t))
        # outward probe must lie in the building footprint
        px, py = x + nrm[0] * 1.2, y + nrm[1] * 1.2
        i, j = int(px / RES), int(py / RES)
        if not (0 <= j < foot.shape[0] and 0 <= i < foot.shape[1] and foot[j, i]): continue
        if lobby(x, y) or near_exit(x, y): continue
        kind = _kind_at(px, py)
        if np.hypot(x - ROUTE_ENDS['G'][1][0], y - ROUTE_ENDS['G'][1][1]) < 9.0 and 95 < y < 112: kind = 'lab'
        wd = min(DOOR_W.get(kind, 1.2), 2.0)
        t = round(t, 1)
        out.append(dict(room=f'{kind} {len(out) + 1}', kind=kind, side=sd, c=round(c, 1), t=t, w=wd, nrm=nrm))


_doors_cache = {}


def doors(floor):
    if floor in _doors_cache: return _doors_cache[floor]
    if floor == 'G':
        r = _doors_G()
    else:
        r = _doors_rect(floor)
    _doors_cache[floor] = r
    return r


def _doors_rect(floor):
    f = FLOORS[floor]; walk, _ = masks(floor)
    H, Wd = walk.shape
    def isw(x, y):
        i, j = int(x / RES), int(y / RES)
        return 0 <= i < Wd and 0 <= j < H and walk[j, i]
    out = []
    for name, kind, x0, y0, x1, y1 in f['rooms']:
        if kind == 'void': continue
        sides = [('S', y0, x0, x1, (0, -1)), ('N', y1, x0, x1, (0, 1)), ('W', x0, y0, y1, (-1, 0)), ('E', x1, y0, y1, (1, 0))]
        for sd, c, a, b, nrm in sides:
            ts = np.arange(a + 0.05, b, 0.1)
            ok = np.array([isw(*((t, c + nrm[1] * 0.15) if sd in 'SN' else (c + nrm[0] * 0.15, t))) for t in ts])
            runs = []; st = None
            for k, v in enumerate(ok):
                if v and st is None: st = k
                if (not v or k == len(ok) - 1) and st is not None:
                    en = k if not v else k + 1
                    runs.append((ts[st] - 0.05, ts[en - 1] + 0.05)); st = None
            for ra, rb in runs:
                Lr = rb - ra
                if Lr < 1.4: continue
                n = max(1, int(round(Lr / 14.0)))
                w = min(DOOR_W.get(kind, 1.2), Lr - 0.4)
                for k in range(n):
                    cen = ra + Lr * (k + 0.5) / n
                    out.append(dict(room=name, kind=kind, side=sd, c=round(c, 1), t=round(cen, 1), w=round(w, 1), nrm=nrm))
    return out


def door_gap(d):
    if d['side'] in 'SN':
        return ('h', d['c'], d['t'] - d['w'] / 2, d['t'] + d['w'] / 2)
    return ('v', d['c'], d['t'] - d['w'] / 2, d['t'] + d['w'] / 2)
