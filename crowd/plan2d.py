import numpy as np, matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
import layout as L, world as WD
KC = {'lab': '#f6c28b', 'rad': '#cdb8e6', 'pharm': '#bfe3c0', 'er': '#f2a7a7', 'support': '#dfe1e4', 'opd': '#bcd6ee',
      'stairs': '#cfd3d8', 'icu': '#f4b6cf', 'ward': '#b8e0dc', 'wait': '#fde8c8', 'ot': '#d8c3a5', 'void': '#e3f0f7'}
WALL = '#2b2f36'
G_LABELS = [((540, 270), 'Emergency /\ntrauma'), ((800, 270), 'OPD / consultation'), ((1260, 270), 'Laboratories,\npharmacy'),
            ((900, 450), 'OPD / consultation'), ((980, 880), 'OPD, wards,\nX-ray (south wing)'), ((1500, 380), 'Wards, nursing\nstations (NE wing)'),
            ((1500, 900), 'Doctors, X-ray,\npharmacy'), ((2100, 470), 'OT complex'), ((2100, 700), 'ICU / wards'), ((1237, 625), 'Lift lobby')]


def draw(ax, floor, fs=5.2, route=True, people=None, robot=None, xlim=None, ylim=None, labels=True, title=None, legend=True):
    w = WD.get(floor); f = L.FLOORS[floor]
    ax.add_patch(Rectangle((0, 0), L.W, L.D, fc='white', ec='none'))
    if floor == 'G':
        ax.imshow(np.where(L._G_FOOT, 1.0, np.nan), extent=(0, L.W, 0, L.D), origin='lower', cmap='Greys', vmin=0, vmax=6, zorder=1, interpolation='nearest')
    for n, k, x0, y0, x1, y1 in f['rooms']:
        ax.add_patch(Rectangle((x0, y0), x1 - x0, y1 - y0, fc=KC[k], ec='none', zorder=1))
    ax.imshow(np.where(w.walk, 1.0, np.nan), extent=(0, L.W, 0, L.D), origin='lower', cmap='Greys', vmin=0, vmax=8, zorder=2, interpolation='nearest')
    segs, _ = w.walls()
    for ax_, c, a, b, rail in segs:
        if ax_ == 'h': ax.plot([a, b], [c, c], color=WALL, lw=0.8, zorder=6, solid_capstyle='butt')
        else: ax.plot([c, c], [a, b], color=WALL, lw=0.8, zorder=6, solid_capstyle='butt')
    if floor == 'G':
        for d in w.doors:
            (ax.plot([d['t'] - d['w'] / 2, d['t'] + d['w'] / 2], [d['c']] * 2, color=KC[d['kind']], lw=2.2, zorder=7, solid_capstyle='butt') if d['side'] in 'SN'
             else ax.plot([d['c']] * 2, [d['t'] - d['w'] / 2, d['t'] + d['w'] / 2], color=KC[d['kind']], lw=2.2, zorder=7, solid_capstyle='butt'))
        for n, x, y, ww in L.ENTRANCES['G']:
            ax.plot([x], [y], marker='s', ms=3.2, color='#2e7d32', zorder=9)
    if labels and xlim is None:
        if floor == 'G':
            for (dx, dy), t in G_LABELS:
                x, y = L.to_m(dx, dy); ax.text(x, y, t, ha='center', va='center', fontsize=fs - 0.4, zorder=8, color='#111', bbox=dict(fc='white', ec='none', alpha=0.7, pad=0.6))
        else:
            for n, k, x0, y0, x1, y1 in f['rooms']:
                wd, ht = x1 - x0, y1 - y0
                if wd * ht < 40: continue
                t = n.replace('Ward ', 'W').replace('ICU ', 'ICU\n').replace('OT ', 'OT\n').replace('OPD ', 'OPD\n')
                if k == 'support' and 'station' not in n.lower() and 'Scrub' not in n: t = n.split(' ')[0]
                ax.text((x0 + x1) / 2, (y0 + y1) / 2, t, ha='center', va='center', fontsize=fs - 1.2, zorder=7, color='#111')
            ax.text(106.3, 73.5, 'Lift lobby', ha='center', va='center', fontsize=fs - 0.8, zorder=8, bbox=dict(fc='#b9bec6', ec=WALL, lw=0.4, pad=0.8))
    if route:
        p = np.array(w.route)
        ax.plot(p[:, 0], p[:, 1], color='#d62728', lw=1.4, ls=(0, (4, 2)), zorder=8)
        ax.add_patch(Circle(p[0], 1.6, fc='#2ca02c', ec='k', lw=0.5, zorder=9)); ax.add_patch(Circle(p[-1], 1.6, fc='#1f77b4', ec='k', lw=0.5, zorder=9))
    if people is not None:
        for (x, y, r, kind) in people:
            ax.add_patch(Circle((x, y), r, fc={'walk': '#444', 'wait': '#999', 'wheel': '#c0392b'}[kind], ec='none', zorder=7))
    if robot is not None:
        ax.add_patch(Circle(robot[:2], 0.275, fc='#00bcd4', ec='k', lw=0.4, zorder=10))
        ax.plot([robot[0], robot[0] + 0.5 * np.cos(robot[2])], [robot[1], robot[1] + 0.5 * np.sin(robot[2])], 'k', lw=0.8, zorder=11)
    if xlim is None:
        ax.plot([6, 26], [3] * 2, 'k', lw=2); ax.text(16, 2.2, '20 m', ha='center', va='top', fontsize=fs)
        ax.annotate('N', xy=(232, 134), xytext=(232, 126), ha='center', fontsize=fs, arrowprops=dict(arrowstyle='-|>', color='k', lw=0.6))
        ax.set_xlim(0, L.W); ax.set_ylim(-2, L.D)
    else:
        ax.set_xlim(*xlim); ax.set_ylim(*ylim)
    ax.set_aspect('equal'); ax.axis('off')
    if title: ax.set_title(title, fontsize=fs + 2)


def legend(ax, fs=5.5):
    from matplotlib.lines import Line2D
    h = [Line2D([0], [0], color='#d62728', lw=1.4, ls=(0, (4, 2)), label='Robot route'),
         Line2D([0], [0], marker='o', color='w', mfc='#2ca02c', mec='k', ms=5, label='Start'),
         Line2D([0], [0], marker='o', color='w', mfc='#1f77b4', mec='k', ms=5, label='Goal'),
         Line2D([0], [0], marker='s', color='w', mfc='#2e7d32', ms=4, label='Exit / arrival point')]
    ax.legend(handles=h, loc='lower right', fontsize=fs, frameon=True, ncol=4, bbox_to_anchor=(1.0, -0.07))


if __name__ == '__main__':
    import os; os.makedirs('out', exist_ok=True)
    for fl in ('G', 'F1'):
        fig, ax = plt.subplots(figsize=(7.2, 4.3)); draw(ax, fl); legend(ax)
        fig.savefig(f'../figures/plan_{fl}.pdf', bbox_inches='tight'); fig.savefig(f'../figures/plan_{fl}.png', dpi=200, bbox_inches='tight'); plt.close(fig)
    print('ok')
