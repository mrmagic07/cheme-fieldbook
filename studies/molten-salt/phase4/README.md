# 3D natural circulation and oil delivery

**How much heat can a process actually use?** This extension of the [two-dimensional study](../README.md) compares discharge schedules in a finite-depth salt tank. The example load accepts oil at or above 278.25 °C. This is an illustrative threshold, not a plant specification.

![Baseline and stressed qualifying heat by schedule](results/comparison.svg)

The **nominal schedule** holds the oil near 278.30 °C at first. A 0.2 °C cooler inlet and 3% higher heat-capacity rate move that plateau down to 277.86 °C. Its useful output at the stated cutoff falls to zero even though the full 17.977 MJ/m still leaves the tank. The **guarded schedule** gives up 1.471 MJ/m of qualifying heat at baseline to retain 11.781 MJ/m under that particular disturbance. That is 44.7% more than the stressed taper. The guarded plateau under stress has only 0.045 K to spare. At a 278.35 °C requirement it also fails under stress.

| Discharge schedule | Baseline qualified heat (MJ/m) | Under disturbance (MJ/m) | Baseline oil range (K) | Baseline salt range (K) |
|---|---:|---:|---:|---:|
| Linear taper | 9.260 | 8.141 | 8.798 | 1.441 |
| Nominal search result | 13.476 | 0.000 | 3.927 | 2.271 |
| Guarded search result | 12.005 | 11.781 | 3.976 | 1.822 |

Oil range covers the entire discharge. The salt outlet range covers minutes 4–12 for comparison with the earlier study. The taper keeps the salt outlet steadier. The search minimizes the full oil range and maximizes qualifying heat. It does not optimize salt stability or pump cost. Values are per metre of tank depth. Multiply by 0.24 for the modeled slab.

## What is supported

- **Numerical checks.** The same 3D pressure projection and momentum solver was tested against a published side-heated air cube. The finest tested grids give heat-transfer errors of +0.04%, +1.85% and +3.14% at three Rayleigh numbers. Only the lowest falls inside the reported 95% experimental interval.
- **Tank limitations.** No equivalent experimental data for this rectangular salt tank were available. The tank runs are preliminary, with coarse resolution, constant reference properties and no turbulence model. The original prescribed-heat reconstruction overpredicted circulation. A correctly balanced simulation can still get the flow wrong.
- **Capacity and losses.** Both tested schedules miss the oil cutoff throughout discharge at reduced exchanger conductance. An illustrative six-wall heat-loss case ends about 0.404 K below the initial mean. A single successful discharge cannot establish repeatable cyclic performance.

## Run locally

From this directory use Python 3.10+ and a C++17 compiler. Python scripts use only the standard library. Set `CXX` to a compatible compiler path if `g++` is unavailable. Use `python` instead of `python3` where appropriate. Both solvers use `-ffp-contract=off` to limit differences in the salt outlet temperature between builds. See the [reproducibility notes](method.md#5-experiment-and-reproducibility).

```sh
python3 optimize.py
python3 run3d.py
python3 -m unittest discover -s ../tests -p test_phase4.py -v
```

The default preview uses only the first 30 seconds of each 960-second leg. The full study is CPU intensive. Run these commands to rebuild all results.

```sh
python3 check_air.py
python3 run3d.py all
python3 audit.py
python3 compare.py
```

To run a subset, use `python3 run3d.py base stress guard`. The audit expects all eight complete cases. Use `python3 audit.py --input output --output output/recheck` for an independent summary without overwriting the tracked CSV files. Raw snapshots are excluded from Git. All full-run files are generated locally. Each run writes to the named output folder, replacing its previous files.

## Inspect the evidence

| Question | Where to look |
|---|---|
| How does the numerical method work? | [Equations, geometry, experimental references and limits](method.md) |
| How well does the solver reproduce the measured air-cavity heat transfer? | [11 benchmark runs](results/air.csv) |
| What does the search cover? | [Nominal frontier](results/frontier.csv) and [guarded frontier](results/guarded_frontier.csv) |
| Did the exchanger meet its command? | [Heat and mass diagnostics](results/tank.csv) |
| What changes at other cutoffs? | [Threshold sweep](results/service.csv) and [sampled traces](results/traces.csv) |
| How can I reproduce the checks? | [Numerical tests](../tests/test_phase4.py) and [audit script](audit.py) |

The public study contains original code, cited benchmark values and simulated results under the repository's MIT license. The experimental papers and their figures are not bundled.
