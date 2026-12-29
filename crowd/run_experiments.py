import numpy as np, pandas as pd, crowd as C, os, time
from multiprocessing import Pool
OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'results', 'crowd', 'results_raw.csv')
def job(a):
    fl, d, vmax, seed, tag = a
    if tag == 'REF':
        r = C.run(fl, d, seed=seed, robot_on=False)
    else:
        r = C.run(fl, d, seed=seed, vmax=vmax)
    r['exp'] = tag; r.pop('frames', None); return r
def key(exp, fl, d, v, s): return (exp, fl, round(float(d), 3), round(float(v), 2), int(s))
if __name__ == '__main__':
    dens = [0.02, 0.05, 0.10, 0.15, 0.25, 0.35]
    jobs = []
    for fl in ('G', 'F1'):
        for d in dens:
            for s in range(30): jobs.append((fl, d, 0.6, s, 'E1'))
    for fl in ('G', 'F1'):
        for d in (0.05, 0.15, 0.25):
            for s in range(30): jobs.append((fl, d, 1.0, s, 'E3'))
    for fl in ('G', 'F1'):
        for d in dens:
            for s in range(8): jobs.append((fl, d, 0.6, 100 + s, 'REF'))
    rows = pd.read_csv(OUT).to_dict('records') if os.path.exists(OUT) else []
    done = {key(r['exp'], r['floor'], r['density'], r['vmax'], r['seed']) for r in rows}
    todo = [j for j in jobs if key(j[4], j[0], j[1], j[2], j[3]) not in done]
    rng = np.random.default_rng(0); todo = [todo[i] for i in rng.permutation(len(todo))]
    print('todo', len(todo), 'done', len(done), flush=True)
    t0 = time.time()
    with Pool(2) as P:
        for i, r in enumerate(P.imap_unordered(job, todo, chunksize=1)):
            rows.append(r)
            if i % 10 == 0:
                pd.DataFrame(rows).to_csv(OUT, index=False); print(i, len(todo), round(time.time() - t0), flush=True)
    pd.DataFrame(rows).to_csv(OUT, index=False); print('done', round(time.time() - t0), flush=True)
