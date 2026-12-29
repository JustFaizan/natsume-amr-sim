"""Summary numbers quoted in the manuscript text, computed from results/crowd/results_raw.csv."""
import json, numpy as np, pandas as pd
from scipy import stats
from analyze import load, cell, TMAX
df = load(); e1 = df[df.exp == 'E1']; e3 = df[df.exp == 'E3']; ref = df[df.exp == 'REF']
dens = sorted(e1.density.unique()); out = {}
rob = pd.concat([e1, e3])
out['n_runs'] = int(len(df)); out['n_robot'] = int(len(rob)); out['n_done'] = int(rob.success.sum()); out['n_ref'] = int(len(ref))
out['fail_cells'] = {f'{fl}|{d}|{v}': int((g.success == 0).sum()) for (fl, d, v), g in rob.groupby(['floor', 'density', 'vmax']) if (g.success == 0).any()}
out['free'] = {fl: float(e1[e1.floor == fl].free_time.iloc[0]) for fl in ('G', 'F1')}
out['route_len'] = {fl: float(e1[e1.floor == fl].route_len.iloc[0]) for fl in ('G', 'F1')}
out['area'] = {fl: float(e1[e1.floor == fl].area.iloc[0]) for fl in ('G', 'F1')}
cells = {}
for fl in ('G', 'F1'):
    for d in dens:
        c = cell(e1[(e1.floor == fl) & (e1.density == d)]); cells[f'{fl}|{d}'] = {k: float(v) for k, v in c.items()}
out['cells'] = cells
for fl in ('G', 'F1'):
    cs = [cells[f'{fl}|{d}'] for d in dens]
    out[fl] = dict(ratio=[c['ratio'] for c in cs], t_med=[c['t_med'] for c in cs], stop=[c['stop'] for c in cs], gap05=[c['gap05'] for c in cs],
                   mov=[c['mov'] for c in cs], allc=[c['allc'] for c in cs], rho=[c['rho_local'] for c in cs], N=[c['N'] for c in cs], succ=[c['succ'] for c in cs])
rm = rob; out['max_overlap_cm'] = float(100 * rm.max_overlap.max()); out['deep_runs'] = int((rm.contact_deep > 0).sum()); out['wall_runs'] = int((rm.wall_time > 0).sum())
ct = e1.groupby(['floor', 'density']).apply(lambda g: 100 * (g.ctime.mean())); out['ctime_range'] = [float(ct.min()), float(ct.max())]
# reference
r = {}
for fl in ('G', 'F1'):
    r[fl] = dict(speed=[float(ref[(ref.floor == fl) & (ref.density == d)].walker_speed.mean()) for d in dens])
out['ref'] = r
out['ref_pp_frac'] = [float(100 * ref.pp_frac_persons_overlapping.min()), float(100 * ref.pp_frac_persons_overlapping.max())] if ref.pp_frac_persons_overlapping.max() <= 1.5 else [float(ref.pp_frac_persons_overlapping.min()), float(ref.pp_frac_persons_overlapping.max())]
med = ref.groupby(['floor', 'density']).pp_depth_med_cm.median(); out['ref_pp_med_cm'] = [float(med.min()), float(med.max())]
out['ref_pp_max_cm'] = float(ref.pp_depth_max_cm.max()); out['ref_gt10_runs'] = int((ref.pp_depth_max_cm > 10).sum())
# speed cap
sc = {}
for fl in ('G', 'F1'):
    for d in (0.05, 0.15, 0.25):
        a = e1[(e1.floor == fl) & (e1.density == d)].sort_values('seed'); b = e3[(e3.floor == fl) & (e3.density == d)].sort_values('seed')
        dt = a.t_eff.values - b.t_eff.values
        try: p = float(stats.wilcoxon(a.t_eff.values, b.t_eff.values).pvalue)
        except Exception: p = float('nan')
        try: po = float(stats.wilcoxon(a.contact_events.values, b.contact_events.values).pvalue)
        except Exception: po = float('nan')
        sc[f'{fl}|{d}'] = dict(med06=float(a.t_eff.median()), med10=float(b.t_eff.median()), dmed=float(a.t_eff.median() - b.t_eff.median()), p=p, p_overlap=po)
out['speedcap'] = sc
json.dump(out, open('../results/crowd/paper_numbers.json', 'w'), indent=1)
print(json.dumps({k: v for k, v in out.items() if k not in ('cells',)}, indent=0)[:3500])
