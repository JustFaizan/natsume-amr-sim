#!/usr/bin/env python3
"""One-command driver (works on Windows, macOS and Linux).

    python reproduce.py des            # discrete-event simulation, sensitivity, analytical models (about 1 minute)
    python reproduce.py crowd-smoke    # 1 robot transit per floor (about 30 s) to check the install
    python reproduce.py crowd-tables   # re-compute every crowd number/table/figure from the shipped raw results (about 1 minute)
    python reproduce.py crowd-full     # re-run all 636 crowd simulations (about 1-2 hours on 2 cores; resumable)
    python reproduce.py des-scale      # crowd slowdown multiplier -> DES delay
    python reproduce.py all            # des + crowd-tables + des-scale
"""
import os, subprocess, sys

ROOT = os.path.dirname(os.path.abspath(__file__))


def run(cmd, cwd):
    print(f'\n$ (cd {os.path.relpath(cwd, ROOT)}) {" ".join(cmd)}', flush=True)
    subprocess.run([sys.executable] + cmd, cwd=cwd, check=True)


def des():
    d = os.path.join(ROOT, 'des'); os.makedirs(os.path.join(ROOT, 'figures'), exist_ok=True)
    for c in (['sim.py', '10000'], ['sens.py'], ['models.py'], ['figs.py']):
        run(c, d)


def des_scale():
    run(['des_scale.py'], os.path.join(ROOT, 'des'))


def crowd_smoke():
    c = os.path.join(ROOT, 'crowd')
    run(['crowd.py', 'G', '0.10'], c); run(['crowd.py', 'F1', '0.10'], c)


def crowd_tables():
    c = os.path.join(ROOT, 'crowd')
    run(['paper_numbers.py'], c); run(['simfigs.py'], c)


def crowd_full():
    run(['run_experiments.py'], os.path.join(ROOT, 'crowd'))


def main():
    t = sys.argv[1] if len(sys.argv) > 1 else ''
    tasks = {'des': des, 'des-scale': des_scale, 'crowd-smoke': crowd_smoke, 'crowd-tables': crowd_tables, 'crowd-full': crowd_full,
             'all': lambda: (des(), crowd_tables(), des_scale())}
    if t not in tasks:
        print(__doc__); sys.exit(1)
    tasks[t]()


if __name__ == '__main__':
    main()
