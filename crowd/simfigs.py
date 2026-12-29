import numpy as np, pandas as pd
import matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from analyze import *
import os
OUT = '../figures'; os.makedirs(OUT, exist_ok=True)
plt.rcParams.update({'font.family': 'DejaVu Sans', 'font.size': 9.5, 'axes.labelsize': 10, 'xtick.labelsize': 9, 'ytick.labelsize': 9,
                     'legend.fontsize': 8.5, 'axes.spines.top': False, 'axes.spines.right': False, 'pdf.fonttype': 42, 'svg.fonttype': 'none'})
C = ['#1f5f8b', '#d1495b', '#2a9d8f', '#e9a03b']
df = load(); e1 = df[df.exp == 'E1']; e3 = df[df.exp == 'E3']
dens = sorted(e1.density.unique())
LAB = {'G': 'Ground floor', 'F1': 'First floor'}
def save(f, n):
    f.tight_layout(pad=.5); f.savefig(f'{OUT}/{n}.pdf'); f.savefig(f'{OUT}/{n}.png', dpi=200); plt.close(f)
f, a = plt.subplots(figsize=(3.5, 2.9))
for fl, c, m in (('G', C[0], 'o'), ('F1', C[1], 's')):
    md, lo, hi = [], [], []
    for d in dens:
        q = e1[(e1.floor == fl) & (e1.density == d)].t_eff.quantile([.25, .5, .75]).values; md.append(q[1]); lo.append(q[1] - q[0]); hi.append(q[2] - q[1])
    a.errorbar(dens, md, yerr=[lo, hi], color=c, marker=m, capsize=3, lw=1.6, ms=5, label=LAB[fl])
    a.axhline(e1[e1.floor == fl].free_time.iloc[0], color=c, ls=':', lw=1)
a.axhline(1200, color='#888', ls='-', lw=.8); a.text(0.02, 1215, 'timeout 1200 s', fontsize=7.5, color='#555')
a.set_xlabel('Mean density (persons/m$^2$)'); a.set_ylabel('Transit time (s)'); a.legend(frameon=False, loc='upper left', bbox_to_anchor=(0, 0.93)); a.grid(alpha=.3)
a.text(0.97, 0.05, 'dotted: free-flow time at 0.6 m/s', transform=a.transAxes, fontsize=7.5, ha='right', color='#444'); a.set_ylim(0, 1300)
save(f, 'sim_transit')
f, a = plt.subplots(figsize=(3.5, 2.9))
for fl, c, m in (('G', C[0], 'o'), ('F1', C[1], 's')):
    a.plot(dens, [100 * e1[(e1.floor == fl) & (e1.density == d)].stop_frac.mean() for d in dens], color=c, marker=m, lw=1.6, ms=5, label=f'{fl}: stopped')
    a.plot(dens, [100 * e1[(e1.floor == fl) & (e1.density == d)].gap05.mean() for d in dens], color=c, marker=m, lw=1.2, ms=4, ls='--', mfc='none', label=f'{fl}: body gap < 0.5 m')
a.set_xlabel('Mean density (persons/m$^2$)'); a.set_ylabel('Share of transit time (%)'); a.set_ylim(0, 105); a.legend(frameon=False, fontsize=6.8, loc='lower center', bbox_to_anchor=(0.5, 1.0), ncol=2, columnspacing=1.0, handlelength=1.8); a.grid(alpha=.3)
save(f, 'sim_stops')
f, a = plt.subplots(figsize=(3.5, 2.9))
for fl, c, m in (('G', C[0], 'o'), ('F1', C[1], 's')):
    a.plot(dens, [e1[(e1.floor == fl) & (e1.density == d)].contact_moving.mean() for d in dens], color=c, marker=m, lw=1.6, ms=5, label=f'{fl}: robot moving')
    a.plot(dens, [e1[(e1.floor == fl) & (e1.density == d)].contact_events.mean() for d in dens], color=c, marker=m, lw=1.2, ms=4, ls='--', mfc='none', label=f'{fl}: all events')
a.set_yscale('log'); a.set_xlabel('Mean density (persons/m$^2$)'); a.set_ylabel('Overlap events per run'); a.legend(frameon=False, fontsize=7.5, loc='lower right'); a.grid(alpha=.3, which='both')
save(f, 'sim_contacts')
f, a = plt.subplots(figsize=(3.5, 2.9))
cells = [(fl, d) for fl in ('G', 'F1') for d in (0.05, 0.15, 0.25)]; x = np.arange(len(cells))
for k, (v, c) in enumerate(((0.6, C[0]), (1.0, C[3]))):
    md = []; er = [[], []]
    for fl, d in cells:
        g = (e1 if v == 0.6 else e3); g = g[(g.floor == fl) & (g.density == d)]
        q = g.t_eff.quantile([.25, .5, .75]).values; md.append(q[1]); er[0].append(q[1] - q[0]); er[1].append(q[2] - q[1])
    a.bar(x + (k - .5) * .38, md, .36, yerr=er, color=c, capsize=2, label=f'cap {v:.1f} m/s')
a.set_xticks(x); a.set_xticklabels([f'{fl}\n{d:.2f}' for fl, d in cells], fontsize=8); a.set_xlabel('Floor / mean density (persons/m$^2$)'); a.set_ylabel('Transit time (s)'); a.legend(frameon=False); a.grid(axis='y', alpha=.3)
save(f, 'sim_speedcap')
# table rows
rows = []
for fl in ('G', 'F1'):
    for d in dens:
        c = cell(e1[(e1.floor == fl) & (e1.density == d)])
        tt = f"{c['t_med']:.0f} ({c['t_q1']:.0f}--{c['t_q3']:.0f})" if c['succ'] == c['n'] else (f">1200" if c['succ'] == 0 else f"{c['t_med']:.0f}$^\\dagger$")
        rows.append((d, fl, c))
tex = []
for d, fl, c in sorted(rows, key=lambda r: (r[0], r[1] != 'G')):
    tt = f"{c['t_med']:.0f} ({c['t_q1']:.0f}--{c['t_q3']:.0f})"
    if c['succ'] < c['n']: tt = f"$\\geq${c['t_med']:.0f}$^\\dagger$" if c['t_med'] >= 1200 else tt
    tex.append(f"{d:.2f} & {'Ground' if fl=='G' else 'First'} & {c['N']:.0f} & {c['rho_local']:.2f} & {c['succ']}/{c['n']} & {tt} & {c['ratio']:.2f} & {c['stop']:.0f} & {c['gap05']:.0f} & {c['mov']:.0f} & {c['allc']:.0f} & {c['maxd']/1:.1f} \\\\")
open('../results/crowd/table_crowd_rows.tex', 'w').write('\n'.join(tex)); print('\n'.join(tex))
