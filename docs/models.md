# Models and API

Each function accepts one object of finite numbers. Use the exact field names in [cases.json](../examples/cases.json). Inputs must be positive unless stated otherwise. Temperatures are in °C above absolute zero. Temperature differences are in K. Model outputs use JavaScript double precision. The workbook rounds only for display.

## exchanger

- `hotInC`, `hotOutC`, `coldInC` are temperatures. The hot inlet must exceed the hot outlet.
- `hotKgS` and `coldKgS` are mass rates in kg/s. `hotCp` and `coldCp` are specific heats in kJ/(kg·K).
- `uWm2K` is the overall heat-transfer coefficient in W/(m²·K).

For ideal steady counterflow, the hot-side enthalpy loss gives `dutyKW`. Dividing duty by the cold capacity rate gives the rise to `coldOutC`. Both terminal differences must be positive. Here a = hot inlet − cold outlet and b = hot outlet − cold inlet.

```text
approach1K = a
approach2K = b
lmtdK = (a − b) / ln(a/b)
areaM2 = 1000 × dutyKW / (uWm2K × lmtdK)
```

The code rejects a hot inlet approach within eight machine epsilons of zero, scaled by the inlet temperatures and cold rise. This prevents a numerical residue from producing a finite area at a pinch. The implementation uses log1p near equality and the exact limit for a = b. The correction factor is one. No heat leak, phase change or property variation is included.

Reference — [MIT Unified Engineering, Heat Exchangers](https://web.mit.edu/16.unified/www/SPRING/thermodynamics/notes/node131.html).

## storage

- `loadKW` is useful thermal power in kW and `hours` is the duration at that load.
- `efficiencyPct` is useful energy divided by initial stored energy in percent, with 0 < efficiency ≤ 100.
- `hotC` must exceed `coldC`. Use constant `cp` in kJ/(kg·K) and `densityKgM3` in kg/m³.

```text
deliveredMWh = loadKW × hours / 1000
requiredMWh  = deliveredMWh × 100 / efficiencyPct
spanK        = hotC − coldC
massT        = 3600 × requiredMWh / (cp × spanK)
volumeM3     = 1000 × massT / densityKgM3
```

One MWh equals 3.6 million kJ. The active mass is in metric tonnes. No phase change, hold loss, charging loss, heel or freeboard is included. Verify fluid stability, operating limits and available heat-source temperature independently.

Reference — [MIT OpenCourseWare, Thermodynamics and Climate Change, thermal storage](https://ocw.mit.edu/courses/res-2-008-thermodynamics-and-climate-change-summer-2020/mitres-2-008su22_book.pdf#page=216).

## pipe

Convert `flowM3H` from m³/h to m³/s, `diameterMm` and `roughnessMm` from mm to m, and `viscosityMPas` from mPa·s to Pa·s. Use `lengthM` in m and `densityKgM3` in kg/m³. Relative roughness must lie between 0 and 0.05 inclusive.

```text
velocityMS = 4q / (π D²)
reynolds   = ρ v D / μ
lossKPa    = f (L/D) ρ v² / 2000
hydraulicW = 1000 × lossKPa × q
```

The program returns `regime` and `darcy` using the following modelling convention. The Darcy factor is four times the Fanning factor.

| Re | Regime | Treatment |
| --- | --- | --- |
| Below 2300 | Laminar | f = 64/Re |
| 2300 to below 4000 | Transition | Factor, loss and power are null |
| 4000 through 10⁸ | Turbulent | Colebrook equation solved by bisection |
| Above 10⁸ | Outside model | Range error |

With x = 1/√f, solve x + 2 log₁₀[ε/(3.7D) + 2.51x/Re] = 0. Transition depends on inlet conditions. The thresholds are model choices. A computed Reynolds number within eight machine epsilons times a threshold is treated as that exact threshold. No other rounding occurs before classification. The steady, fully developed flow is Newtonian and incompressible in a straight circular pipe. Fittings, elevation change and pump efficiency are excluded.

Reference — [Purdue University, ME 309, Pipe Systems](https://engineering.purdue.edu/~wassgren/teaching/ME30900/NotesAndReading/PipeFlows_PipeSystems_LectureNotes.pdf).

## distillation

`feedKmolH` is feed rate F in kmol/h. `zF`, `xD` and `xB` are light-component mole fractions in the feed, overhead and bottoms. Require 0 ≤ xB < zF < xD ≤ 1. Each product rate must be nonzero.

```text
distillateKmolH  = D = F (zF − xB) / (xD − xB)
bottomsKmolH     = B = F (xD − zF) / (xD − xB)
recoveryPct      = 100 D xD / (F zF)
heavyRecoveryPct = 100 B (1 − xB) / [F (1 − zF)]
```

For recoveries of 50% or more, the implementation subtracts the fraction lost in the other product from one. This gives exactly 100% light recovery when xB = 0 and exactly 100% heavy recovery when xD = 1. Below 50%, it computes the recovered amount directly to preserve small values.

The two balances assume steady state with one feed, no reaction, no side draws and no accumulation. The two recoveries refer to different species and need not add to 100%. Equilibrium feasibility, stages, energy use and reflux are outside the calculation.

Reference — [University of Utah, distillation design notes, material balances](https://my.che.utah.edu/~ring/Design%20I/Articles/distillation%20design.pdf#page=7).
