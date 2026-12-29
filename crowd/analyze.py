import os, sys, json, numpy as np, pandas as pd
from scipy import stats
TMAX = 1200.0
def wilson(k, n, z=1.96):
    p = k / n; d = 1 + z * z / n; c = (p + z * z / (2 * n)) / d; h = z * np.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / d
    return c - h, c + h
def load(src=os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results', 'crowd', 'results_raw.csv')):
    df = pd.read_csv(src)
    df['t_eff'] = np.where(df.success == 1, df.t, TMAX)
    df['ratio'] = df.t_eff / df.free_time
    df['stop_frac'] = df.stop_time / df.t_eff
    df['gap05'] = df.t_clear05 / df.t_eff
    df['ctime'] = df.contact_time / df.t_eff
    return df
def cell(g):
    q = g.t_eff.quantile([.25, .5, .75]).values
    return dict(n=len(g), succ=int(g.success.sum()), N=g.N.mean(), rho_local=g.rho_local.mean(), t_med=q[1], t_q1=q[0], t_q3=q[2], ratio=q[1] / g.free_time.iloc[0],
                stop=100 * g.stop_frac.mean(), gap05=100 * g.gap05.mean(), mov=g.contact_moving.mean(), allc=g.contact_events.mean(),
                maxd=100 * g.max_overlap.max(), deep=int((g.contact_deep > 0).sum()), ctime=100 * g.ctime.mean(), wall=int((g.wall_time > 0).sum()),
                wdepth=100 * g.wall_depth.max(), free=g.free_time.iloc[0])
if __name__ == '__main__':
    pd.set_option('display.width', 250); pd.set_option('display.max_columns', 40)
    df = load(); print(df.exp.value_counts().to_dict())
    e1 = df[df.exp == 'E1']
    rows = []
    for (fl, d), g in e1.groupby(['floor', 'density']):
        rows.append(dict(floor=fl, density=d, **cell(g)))
    print(pd.DataFrame(rows).round(2).to_string())
