# Can feedback steady a molten-salt tank?

This study simulates natural circulation through a storage tank with an immersed oil exchanger. The controller adjusts heat input every five seconds. A finite heat-transfer limit can leave it short of its target. All values below are simulated, per metre of depth.

**The answer depends on which outlet matters.** At the base conductance, feedback reduces the first charging salt span from 0.894 to 0.733 K relative to a linear taper. The oil span grows from 4.376 to 5.060 K. During the second discharge the taper gives the smaller salt span. There is no consistent winner across both fluids and both cycles.

![Simulated outlet temperature ranges for all four operating periods](docs/outlets.svg)

## Repeated cycling and heat losses

[Track the salt inventory over eight consecutive cycles](phase5/README.md). Charging harder can replace heat lost to the walls. The extra charging heat and the change in useful delivery are reported separately.

## Three-dimensional extension

[Compare the 3D solver with experiments and explore discharge schedules](phase4/README.md). The extension tests a process temperature cutoff, finite tank depth, heat loss and changed oil conditions.

## Choose a comparison

| Control | Salt span C1 | D1 | C2 | D2 | Heat at oil ≥277 °C, D1 | Heat at oil ≥278 °C, D1 |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| Constant power | 1.961 K | 2.716 K | 2.325 K | 2.827 K | 17.977 MJ/m | 0.000 MJ/m |
| Linear taper | 0.894 K | 1.894 K | 1.277 K | 1.623 K | 11.976 MJ/m | 9.796 MJ/m |
| Feedback | 0.733 K | 1.885 K | 1.278 K | 1.755 K | 12.070 MJ/m | 10.091 MJ/m |

C means charge and D means discharge. Each lasts 16 minutes. Spans use minutes 4–12. Qualifying heat counts the entire duty of qualifying five-second intervals across the full discharge. The thresholds illustrate two possible load requirements. Constant power holds the mixed oil at 277.093 °C during discharge under the assumed supply and heat capacity rate, so even a small change in the requirement matters.

**Numerical sensitivity.** Refining both grid and time step changes the feedback-minus-taper salt span difference on the first discharge from −0.008 K to +0.004 K. Treat that comparison as unresolved. The first-charge difference remains near −0.16 K. Calibration of circulation and independent validation are still outstanding.

## Run the study

Use Python 3.10+ and a C++17 compiler named `g++` on your path, or set `CXX` to the path of another compatible compiler such as `clang++`. No Python packages, network calls or proprietary solvers are required. The commands below run from this directory. On Windows, use `python` where appropriate.

```sh
python3 -m unittest discover -s tests -v
python3 run.py
python3 run.py taper feedback --jobs 2
```

The preview writes two 30-second intervals to `runs/preview.csv`. It checks reversal, and uses only the start of each 960-second schedule. A full case takes much longer. To regenerate the four result tables and the chart, run the complete matrix.

```sh
python3 run.py all --jobs 2
python3 analyze.py
python3 chart.py
```

Use `--jobs 1` on a small machine. To preserve the original tables, run `python3 analyze.py --input runs --output runs/recheck`. Compare at engineering precision since floating-point details can differ across compilers. The reference run used Python 3.12 and GCC 14.2 on Linux. The repository test command `node --test` also runs the short checks when the toolchain is available. A full matrix replay is separate.

## Follow the evidence

- [Case matrix](cases.csv) lists the 12 experiments. Compare the three schedules, three gains, two channel shapes, two UA values, a fresh hot start and joint spatial and temporal refinement.
- [Method and assumptions](docs/method.md) gives equations, geometry, sources, limitations and a proposed validation sequence.
- [Leg results](results/legs.csv) contain 33 operating periods. [Cycle balances](results/cycles.csv) pair the 16 full charge and discharge cycles. One fresh discharge stands alone.
- [Service thresholds](results/service.csv) compare delivered heat for 17 discharges. [Sampled histories](results/samples.csv) retain the last five-second bin every 30 seconds for the three base cases.
- [Solver](src/tank.cpp) and [control law](src/control.hpp) implement the physics. [Analysis](analyze.py) checks energy, flow and time histories before calculating metrics. Full histories and vertical profiles regenerate locally under `runs/`.

This is an independent computational extension of [Barreto et al. (2025)](https://doi.org/10.1016/j.est.2025.117782). The oil bank, controller and cycling experiments are additional assumptions. No publisher figures, raw author data or hardware performance claims are included. Use this study for research and teaching. The model has no plant operating limits or protection systems.
