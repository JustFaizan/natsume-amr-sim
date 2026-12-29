# Project N.A.T.S.U.M.E. — simulation code and results

[![DOI](https://zenodo.org/badge/DOI/10.5281/zenodo.25631660.svg)](https://doi.org/10.5281/zenodo.25631660)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)

Code, raw results and figure scripts for **N.A.T.S.U.M.E.**, an edge-native hospital autonomous mobile robot (AMR) specified at technology readiness level 3 (TRL-3).

> **No physical robot exists. Everything in this repository is simulation or analytical modeling.** Nothing here is clinical or field validation.

- **Archived release (cite this):** https://doi.org/10.5281/zenodo.25631660
- **Manuscript:** link will be added here when the preprint is available.

## Contents

| Folder | What it does |
|---|---|
| `des/` | Discrete-event simulation (DES) of a four-ward floor: manual batching vs pneumatic tube vs periodic robot dispatch; sensitivity runs; analytical models; crowd-slowdown multiplier |
| `crowd/` | Kinematic corridor-crowd simulation: social-force pedestrians, disc robot, LiDAR, reactive planner, on a two-floor hospital block |
| `results/` | Raw outputs shipped with the repo: 636 crowd runs (`results_raw.csv`) and the DES JSON files |
| `figures/` | Figures produced by the scripts |
| `reproduce.py` | One-command driver for everything above |

## How the pieces fit together

```mermaid
flowchart TD
    A["Ground-floor plan<br/>(traced mask G_raster.npz)"] --> L["layout.py<br/>two-floor geometry"]
    B["First floor<br/>(assumed rectangles)"] --> L
    L --> W["world.py<br/>raster, clearance field,<br/>route graph, LiDAR"]
    W --> C["crowd.py<br/>social-force crowd<br/>+ robot + metrics"]
    C --> E["run_experiments.py<br/>636 runs"]
    E --> R["results_raw.csv"]
    R --> N["analyze.py, paper_numbers.py,<br/>simfigs.py"]
    N --> F["tables and figures"]
    N --> K["transit-time multiplier k"]
    K --> D["des_scale.py<br/>DES with slower robot"]
    D --> G["des_scale.json, des_scale figure"]
```

The crowd simulation produces a slowdown factor *k* (median transit time divided by free-flow time). The DES then multiplies the robot's transit time by *k* to show how crowding degrades specimen delivery.

```mermaid
flowchart TD
    S["Specimen ready at ward"] --> Q{"Dispatch rule"}
    Q -->|"manual batching"| M["wait for N samples,<br/>then walk"]
    Q -->|"pneumatic tube"| T["tube transit"]
    Q -->|"periodic robot, every T_d min"| X["robot tour, transit x k"]
    M --> LAB["Laboratory, analyzer queue"]
    T --> LAB
    X --> LAB
```

## Read this before citing any number

- The workflow audit behind the paper is **N = 1** (673.8 min). The 71.3 % reduction (160 → 46 min) is a scenario-level **target**, not a result.
- **Ground floor:** corridors were traced from a floor-plan image by colour segmentation. The plan's scale was not legible, so **8.5 px/m is an assumption** (chosen so the long corridor labelled 3.2 m measures 3.2 m). Traced corridor widths are 2.6 / 3.6 / 5.6 m (10th / 50th / 90th percentile). Door types are our interpretation of partly illegible labels. The plan image itself is **not** included; only the derived mask `crowd/data/G_raster.npz` is.
- **First floor:** an assumed design (wards, ICU, theatres, a few outpatient rooms). It is not a real plan.
- Pedestrian parameters are mostly assumed and uncalibrated, and the model has **not** been validated against any real hospital crowd.
- "Overlaps" are soft-disc proxies, not physical collisions. The pedestrian model itself allows some pedestrian–pedestrian overlap (see the robot-free reference runs).
- The crowd results test stated rules under stated assumptions. They do not validate navigation.

## Model equations

**Robot kinematics** (unicycle, disc of radius 0.275 m, speed cap 0.6 m/s):

$$
\dot x = v\cos\theta,\qquad \dot y = v\sin\theta,\qquad \dot\theta = \omega
$$

**Robot stopping distance** (planning latency 0.3 s, deceleration 0.6 m/s²):

$$
d_{\mathrm{stop}} = v\,t_{\mathrm{lat}} + \frac{v^{2}}{2a_{\mathrm{dec}}},\qquad t_{\mathrm{lat}} = 0.3\ \mathrm{s},\quad a_{\mathrm{dec}} = 0.6\ \mathrm{m/s^2}
$$

**Static tipping limit** (lateral support distance $b$ = 0.20 m, centre-of-gravity height $h_{CG}$ = 0.45 m):

$$
a_{\mathrm{tip}} = g\,\frac{b}{h_{CG}} = 9.81\cdot\frac{0.20}{0.45}\approx 4.36\ \mathrm{m/s^2}
$$

**Pedestrians** (Helbing–Molnár social force with an anisotropic weight). For pedestrian $i$:

$$
\dot{\mathbf v}_i = \frac{v_i^{0}\,\mathbf e_i - \mathbf v_i}{\tau} + \sum_{j}\mathbf f_{ij} + \mathbf f_i^{\mathrm{wall}} + \boldsymbol\xi_i
$$

$$
\mathbf f_{ij} = \Big(A_p\,e^{g_{ij}/B_p} + k_c\max(g_{ij},0)\Big)\,w_{ij}\,\big(\mathbf n_{ij} + k_{\tan}\,\mathbf t_{ij}\big),\qquad g_{ij} = r_i + r_j - d_{ij}
$$

$$
w_{ij} = \lambda + (1-\lambda)\,\frac{1+\cos\varphi_{ij}}{2},\qquad
\mathbf f_i^{\mathrm{wall}} = \Big(A_w\,e^{g_i/B_w} + k_c\max(g_i,0)\Big)\,\mathbf n_{\mathrm{wall}}
$$

Here $\mathbf n_{ij}$ points from $j$ to $i$, $\mathbf t_{ij}$ is its perpendicular (side-stepping), $\varphi_{ij}$ is the angle between $i$'s heading and the direction to $j$, and $\boldsymbol\xi_i$ is Gaussian noise. The robot is treated like a pedestrian disc when pedestrians react to it.

| Symbol | Value | Status |
|---|---|---|
| $\tau$ | 0.5 s | from literature |
| $A_p$, $B_p$ | 3.0 m/s², 0.25 m | assumed |
| $A_w$, $B_w$ | 5.0 m/s², 0.20 m | assumed |
| $\lambda$ | 0.75 | assumed |
| $k_c$ | 300 s⁻² | assumed |
| $k_{\tan}$ | 0.5 | assumed |
| noise (std) | 0.15 m/s² | assumed |
| desired speed | 1.3 ± 0.2 m/s (normal), 0.8 m/s (slow, 20 %, and wheeled, 10 %) | partly assumed |
| time step | 0.05 s, warm-up 40 s | |

**DES waiting times** (sample arrival rate $\lambda$, batch size $N$, analyzer service rate $\mu$, dispatch interval $T_d$):

$$
W_{\mathrm{batch}} = \frac{N-1}{2\lambda} + W_{\mathrm{cont}},\qquad W_{\mathrm{cont}} = \frac{\lambda}{\mu(\mu-\lambda)},\qquad
\overline{W}_{\mathrm{sched}} = \frac{T_d}{2} + t_{\mathrm{transit}}
$$

**Caddy saturation** (total sample rate $\lambda_{\mathrm{tot}}$, 12 slots, utilisation margin $\eta<1$):

$$
\lambda_{\mathrm{tot}}\,\overline{T}_{\mathrm{cycle}} \le \eta\,C_{\mathrm{slots}},\qquad \overline{T}_{\mathrm{cycle}} = \max\big(T_d,\ t_{\mathrm{tour}}\big)
$$

## Results

### Crowd simulation (robot at 0.6 m/s, 30 seeds per row)

*N* is the number of pedestrians on the floor and ρ₅ the mean density within 5 m of the robot (persons/m²). "Done" counts transits that reached the goal. "Stopped" is the share of transit time with speed below 0.05 m/s. "<0.5 m" is the share of time with the nearest body gap below 0.5 m. Overlaps are robot–pedestrian disc-overlap events per run (moving: robot moving; all: including robot stationary).

| Density | Floor | N | ρ₅ | Done | Transit, s (median, IQR) | × free flow | Stopped (%) | <0.5 m (%) | Overlaps, moving | Overlaps, all | Max depth (cm) |
|---:|:---|---:|---:|:---:|:---|---:|---:|---:|---:|---:|---:|
| 0.02 | Ground | 50 | 0.02 | 30/30 | 192 (188–230) | 1.06 | 8 | 27 | 4 | 8 | 7.4 |
| 0.02 | First | 55 | 0.02 | 30/30 | 247 (208–320) | 1.28 | 21 | 48 | 6 | 20 | 7.6 |
| 0.05 | Ground | 126 | 0.04 | 30/30 | 221 (201–245) | 1.22 | 12 | 40 | 10 | 16 | 7.7 |
| 0.05 | First | 138 | 0.04 | 30/30 | 266 (249–299) | 1.38 | 21 | 57 | 10 | 33 | 7.0 |
| 0.10 | Ground | 252 | 0.07 | 30/30 | 252 (241–276) | 1.39 | 19 | 61 | 17 | 30 | 7.4 |
| 0.10 | First | 276 | 0.06 | 30/30 | 304 (267–327) | 1.58 | 25 | 72 | 20 | 54 | 7.1 |
| 0.15 | Ground | 377 | 0.11 | 30/30 | 302 (281–315) | 1.67 | 24 | 72 | 23 | 50 | 8.1 |
| 0.15 | First | 415 | 0.10 | 30/30 | 337 (313–365) | 1.75 | 30 | 77 | 25 | 70 | 7.8 |
| 0.25 | Ground | 629 | 0.18 | 30/30 | 406 (363–429) | 2.25 | 34 | 85 | 34 | 102 | 8.4 |
| 0.25 | First | 691 | 0.17 | 30/30 | 450 (412–481) | 2.33 | 39 | 89 | 39 | 139 | 8.2 |
| 0.35 | Ground | 881 | 0.24 | 30/30 | 480 (451–514) | 2.65 | 41 | 90 | 43 | 161 | 7.8 |
| 0.35 | First | 968 | 0.27 | 30/30 | 620 (539–689) | 3.22 | 51 | 94 | 54 | 301 | 8.6 |

All 540 robot runs reached the goal and none timed out. The largest robot–pedestrian overlap depth is 8.6 cm, and there were no wall overlaps. Free flow takes 181 s (109 m, ground floor) and 193 s (116 m, first floor).

![Median transit time versus density](figures/sim_transit.png)

![Stopped share and close-gap share versus density](figures/sim_stops.png)

![Overlap events versus density](figures/sim_contacts.png)

![Effect of a 1.0 m/s speed cap](figures/sim_speedcap.png)

### Floor models

| Ground floor (traced) | First floor (assumed) |
|---|---|
| ![Ground floor plan](figures/plan_G.png) | ![First floor plan](figures/plan_F1.png) |
| ![Ground floor 3D view](figures/view3d_G.png) | ![First floor 3D view](figures/view3d_F1.png) |

The 3D views are schematic renders of the layout, not photographs.

### Discrete-event simulation: delay versus crowd slowdown

Columns are the slowdown multiplier *k* applied to robot transit time. Baselines without a robot: manual batching 45.9 min (batches of 10) and 80.7 min (batches of 20); pneumatic tube 2.0 min. The caddy saturates above *k* ≈ 2.4.

| Dispatch interval *T*<sub>d</sub> | ×1.0 | ×1.2 | ×1.5 | ×2.0 | ×2.5 | ×3.2 |
|---|---:|---:|---:|---:|---:|---:|
| 10 min, mean delay (min) | 10.5 | 12.3 | 15.5 | 22.7 | 45.0 | 108.1 |
| 10 min, delivered within 12 min (%) | 65 | 48 | 28 | 10 | 2 | 0 |
| 15 min, mean delay (min) | 13.7 | 14.7 | 16.4 | 22.8 | 44.9 | 107.2 |
| 15 min, delivered within 12 min (%) | 42 | 35 | 26 | 9 | 2 | 0 |
| 20 min, mean delay (min) | 21.3 | 22.3 | 24.1 | 26.6 | 45.4 | 107.4 |
| 20 min, delivered within 12 min (%) | 26 | 21 | 15 | 8 | 2 | 0 |

![DES delay versus slowdown](figures/des_scale.png)

## Install

Python 3.9 or newer (tested on 3.11).

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

## Reproduce

Run all commands from the repository root.

| Command | What it does | Time (2 cores) |
|---|---|---|
| `python reproduce.py des` | DES, sensitivity, analytical models, DES figures | ~1 min |
| `python reproduce.py crowd-smoke` | one robot transit per floor; checks the install | ~20 s |
| `python reproduce.py crowd-tables` | recomputes every crowd number, table row and figure from the shipped `results/crowd/results_raw.csv` | ~1 min |
| `python reproduce.py des-scale` | crowd multiplier → DES delay (writes `results/des/des_scale.json`) | ~2 min |
| `python reproduce.py crowd-full` | re-runs all 636 crowd simulations (resumable; delete the CSV to start over) | 1–2 h |
| `python reproduce.py all` | des + crowd-tables + des-scale | a few minutes |

Optional 3D renders need Node.js: `cd crowd && python export3d.py`, then `cd web && npm install three@0.160.0 playwright` and run `node render3.js <jobs.json>` (see the script header).

### Checks done by the authors

- The DES scripts, re-run from a clean directory, reproduced the shipped `des.json`, `sens.json` and `models.json` exactly.
- Crowd analysis: in a clean copy, `paper_numbers.json` regenerated byte-identical from the CSV, and three re-run robot transits matched the CSV (times equal to about 1e-12 s, event counts equal).
- The full 636-run sweep was **not** repeated in a clean environment.

## Experiment design (636 runs)

| Set | Densities (persons/m²) | Floors | Seeds | Robot speed | Runs |
|---|---|---|---|---|---:|
| E1 | 0.02, 0.05, 0.10, 0.15, 0.25, 0.35 | 2 | 0–29 | 0.6 m/s | 360 |
| E3 | 0.05, 0.15, 0.25 | 2 | 0–29 | 1.0 m/s | 180 |
| REF (no robot) | 6 densities | 2 | 100–107 | n/a | 96 |

The columns of `results_raw.csv` are documented in `crowd/crowd.py` (the dictionary returned by `run()`); the `exp` column is E1, E3 or REF.

## Repository layout

```
reproduce.py              one-command driver
des/                      sim.py  sens.py  models.py  figs.py  des_scale.py
crowd/layout.py           floor geometry (ground from data/G_raster.npz, first floor rectangles)
crowd/world.py            rasterised world, clearance field, route graph, LiDAR ray-march
crowd/crowd.py            social-force crowd, robot, metrics (python crowd.py G 0.10 for one run)
crowd/run_experiments.py  the 636-run sweep (resumable)
crowd/analyze.py, paper_numbers.py, simfigs.py   statistics, reported numbers, figures
crowd/plan2d.py           2D plans -> figures/plan_*.pdf
crowd/export3d.py, web/   3D scene export and three.js renderer
crowd/gen_ground_raster.py   how the mask was traced (needs the original plan image, not shipped)
results/                  raw CSV and JSON outputs
figures/                  PDF and PNG figures
```

## License and citation

Released under the MIT license (see `LICENSE`). Please cite the archived release:

```bibtex
@software{khan_natsume_sim_2026,
  author    = {Khan, Faizan Ahmed and Vashistha, Aditya and Agrawal, Hanisha and Atre, Namrata and Tiwari, Kalyani},
  title     = {N.A.T.S.U.M.E. hospital AMR simulation package},
  year      = {2026},
  version   = {1.0.0},
  publisher = {Zenodo},
  doi       = {10.5281/zenodo.25631660},
  url       = {https://doi.org/10.5281/zenodo.25631660}
}
```

GitHub's "Cite this repository" button reads `CITATION.cff`.

## Authors

Faizan Ahmed Khan (corresponding author), Aditya Vashistha, Hanisha Agrawal, Namrata Atre, Kalyani Tiwari. Department of Computer Science & Engineering (Data Science), IPS Academy, Institute of Engineering & Science, Indore, India.
