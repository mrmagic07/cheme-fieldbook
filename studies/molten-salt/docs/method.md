# Model, diagnostics and interpretation

[Study overview](../README.md) · [Run matrix](../cases.csv) · [Results](../results/legs.csv)

## 1. Reconstruction boundary

Barreto et al. [1] motivate the rectangular tank, baffle and exchanger dimensions, salt correlations, momentum sink and declining heat source. Their source term is prescribed. This independent implementation adds an idealized heat-transfer-oil bank with finite conductance, bypass control, discharge service criteria and repeated cycles. All output is simulated per metre of out-of-plane depth. No author mesh, solution or controller settings are used.

The salt domain is 0.80 m wide and 1.71 m high. Coordinates start at the lower left. Internal walls have zero thickness. Salt fills the exchanger blocks and channels.

| Element | Charge | Discharge |
| --- | --- | --- |
| Active block x, z in m | 0.39–0.77, 0.13–0.21 | 0.03–0.41, 1.50–1.58 |
| Channel center x | 0.58 m | 0.22 m |
| Throat, length | 0.06 m, 1.17 m upward | 0.10 m, 1.17 m downward |
| Supply oil | 320 °C | 270 °C |
| Uniform starting salt if first leg | 290 °C | 300 °C |

Two steps widen each side by 0.015 m with 0.135 and 0.045 m left before the mouth. Straight cases omit both steps. The exact step locations are reconstruction choices. The inactive intake closes. Its channel retains salt and has an open mouth. Only the active block experiences drag. External and baffle walls are adiabatic and impermeable. Every change of mode starts at rest with the entire preceding temperature field intact, without a physical coast-down period. No wall heat capacity, ambient loss or phase change is modeled.

## 2. Flow and energy transport

Reference properties of the low-melting ternary nitrate mixture are evaluated at 295 °C with temperature in °C in the empirical correlations [1].

| Input | Definition |
| --- | --- |
| Density | 2240 − 0.827 T = 1996.035 kg/m³ |
| Specific heat | 1542 − 0.322 T = 1447.01 J/(kg K) |
| Dynamic viscosity | 509.611 T^(−2.072) Pa s |
| Thermal conductivity | 0.519 W/(m K) |
| Thermal expansion coefficient | 0.827 / 1996.035 per K |
| Active linear resistance | C₁ = 10⁷ m⁻² |

A 2D staggered finite-volume scheme solves incompressible momentum with buoyancy and the temperature equation. Pressure excludes the reference hydrostatic term. The indicator I selects the active exchanger. The source density s is positive for heating.

```text
div(u) = 0
D u / Dt = −grad(p)/ρ + ν ∇²u + g β (T−295) e_z − I ν C₁ u
D T / Dt = α ∇²T + s/(ρ cp)
ν = μ/ρ     α = k/(ρ cp)
```

A donor-cell derivative advances momentum, centered differences diffuse, and drag is implicit. The projection uses a fixed factored pressure matrix per leg and a pressure gauge. Normal wall flux is zero and reflected tangential velocities approximate no slip. Temperature uses shared face fluxes with minmod slopes. The salt inlet and throat meters integrate the same signed advective enthalpy flux divided by signed mass flux. Reverse contributions are recorded. A zero-flow meter is undefined. The full study requires finite readings. The dedicated zero-UA rest test examines only inventory and flow.

Base grid level 40 gives 45 × 87 cells at 0.05 s. Level 60 gives 60 × 129 at 0.025 s. Geometry landmarks remain faces. Refinement changes two factors together and cannot establish an order of convergence. The solver omits turbulence closure, 3D plumes and oil momentum dynamics.

## 3. Finite oil bank

All powers and inventories below refer to one metre of depth. Use σ = +1 in charge and −1 in discharge. Assume oil at 1.2 kg/s and 2200 J/(kg K), so Cₒ = 2640 W/K. An engaged parallel oil branch contacts one salt control volume at approximately fixed temperature over a single step. The zero capacity-ratio effectiveness relation [2] applies locally. Salt evolves between steps.

```text
ε = 1 − exp(−UA/Cₒ)                K = ε Cₒ
available = max(0, σ K (T_supply − average_block_temperature))
gate = min(1, request / available) if available > 0, else 0
P = gate × available              T_mixed = T_supply − σ P / Cₒ
Q_i = gate × K × (V_i / V_block) × (T_supply − T_i)
```

V_block = 0.0304 m³. T_i follows transport and precedes source addition. Each cell receives Q_i Δt. The engaged shares of capacity rate and UA scale together, preserving branch NTU. Unused flow bypasses at supply temperature and mixes at the outlet. UA is 2500 W/K by default and 900 W/K for limited cases, yielding K of 1615.91 and 762.63 W/K. The assigned UA values, oil properties, tube dimensions, inlet temperatures and bypass behavior are illustrative. The calculation does not derive UA from the selected tube bank.

## 4. Three controllers with one target

Each 960 s leg has 192 five-second requests. A linear volumetric schedule (1,000,000 − 800 t) W/m³ [1] gives P(t) = 30,400 − 24.32 t W. Its exact integral is 17,977,344 J. The same amount changes a perfectly mixed inventory by 4.550 K. Midpoint sampling integrates the linear law exactly in the absence of clipping.

- **Constant** asks for 18,726.4 W.
- **Taper** asks for P(t + 2.5), with t the start of each bin.
- **Feedback** targets a signed exchanger lift L = σ (T_out − T_in) of 7 K. The previous bin supplies the reading. There is no direct control of absolute salt or oil outlet temperature.

```text
R = 960 − t                          E = max(0, target − delivered)
N = R [30400 − 12.16 (t + 960)]      h = 5 s
w = clip((t−90)/60,0,1) × clip((R−120)/120,0,1)
raw = P(t + h/2) E/N + w G (7 − L)
hi = min(30400, E/h)                 lo = clip((E − 30400 (R−h))/h, 0, hi)
request = clip(raw, lo, hi)
```

A missing meter omits only the lift term. G is 600, 1200 or 2400 W/K, with 1200 the base case. The remaining budget uses actual heat transfer. The bounds enforce the command and energy ceilings. A physical shortage can still prevent delivery. The controller estimates no future exchanger capacity. No sensor noise, actuator lag, transport delay beyond the sampled loop, or minimum valve opening is included.

## 5. What each result measures

- Each row of a full history represents the previous five seconds. Time and cumulative counters restart per leg. Requested and actual duty are nonnegative. Gate is a mean engaged fraction. Limited time accumulates actual computational time steps with demand above available power. The signed inventory uses σ. Temperature extrema and mean are end states. Flow and signed salt temperatures are integrated meter readings.
- Salt and oil spans are max minus min over 96 bins with 240 &lt; t ≤ 720 s. Lift RMSE uses these same bins relative to 7 K. Peak flow uses the full leg. A sampled history keeps every sixth bin, so recompute extrema from the full history.
- Service tables count every discharge bin with mean mixed oil temperature at least the named minimum. The credit is the whole oil enthalpy rise above the 270 °C return in that bin. These are illustrative screens for a load that can accept the whole stream in qualifying bins. No cutoff stops the run. No credit is assigned to rejected bins. This differs from integrating only excess temperature above the threshold.
- Profiles at minutes 4, 8, 12 and 16 average each row across bulk width outside channels and blocks. The full field persists internally. The profiles are diagnostics and cannot restart the calculation.
- Oil-side friction uses 12 parallel smooth tubes of 14 mm ID and 8 m length, density 800 kg/m³, viscosity 0.0018 Pa s and pump efficiency 0.70 [3,4]. Assume equivalent bypass resistance. With v = 0.812 m/s and Re ≈ 5053, f_D = 0.3164 Re^(−1/4), Δp = f_D (L/D) ρ v²/2 ≈ 5.656 kPa. Electrical energy is Δp × volume flow × time / efficiency. Transition, fittings and headers could change the estimate. Salt drag is integrated μ C₁ |u|² over the block and time divided by through-volume. This equivalent dissipation pressure excludes other salt losses.
- Thermal exergy uses b/cp = (T − Tₐ) − Tₐ ln(T/Tₐ) in kelvin with Tₐ = 298.15 K [5]. Sum over salt cells or integrate the oil outlet minus inlet flow. Thermal destruction is −(ΔB_salt + ΔB_oil), including numerical mixing. The reported ratio is oil exergy gained on discharge divided by oil exergy given up on charge. Check retained tank exergy alongside it. Pump work, pressure exergy, tank losses and external plant utilities are outside this thermal accounting.

## 6. Replication limits and next measurements

The base geometry previously overpredicted mid-run circulation against the article curves by roughly one third under prescribed heat input. The oil extension has no independent experimental calibration. Numerical balances test internal consistency. A small residual says little about flow accuracy. Two cycles cannot establish a periodic state.

1. Measure oil flow, supply and mixed return temperatures, bypass position and differential pressure at common times. Characterize UA separately from salt resistance. Compare the measured oil balance with the volume-integrated salt inventory, accounting for metal and heat loss.
2. Use independent salt velocity or flow measurements plus a vertical thermocouple array. Compare time to peak, eight-minute circulation, temperature fronts and uncertainty. Fit drag to one run and test a separate run without parameter changes.
3. Refine space and time one at a time, repeat both cycles, then cycle until successive end profiles agree within an agreed measurement tolerance. Freeze the load threshold before comparing controllers. Experimental cycling in a different structured storage design [6] motivates taking the criterion seriously.
4. Reassess the preferred controller with sensor error, measured delays and oil-loop dynamics. A 0.093 K nominal margin at 277 °C is too small to assume practical compliance without an uncertainty budget.

## Sources

1. [Barreto et al., Journal of Energy Storage 132, 117782 (2025)](https://doi.org/10.1016/j.est.2025.117782), tank geometry, properties, source schedules and natural circulation.
2. [ASHRAE Handbook—Fundamentals, 2025, ch. 4, Table 10](https://handbook.ashrae.org/handbooks/F25/SI/F25_Ch04/F25_Ch04_si.aspx), local effectiveness relation.
3. [NPTEL, Module 1, Lecture 6](https://archive.nptel.ac.in/content/storage2/courses/112106175/Module%201/Lecture%206.pdf#page=4), Darcy–Weisbach pressure loss.
4. [Turbulent Flow, ScienceDirect Topics](https://www.sciencedirect.com/topics/engineering/turbulent-flow), smooth-pipe Blasius correlation.
5. [Applied Sciences 15, 2543 (2025)](https://doi.org/10.3390/app15052543), sensible storage exergy analysis.
6. [Vera et al., Journal of Energy Storage 141, 119463 (2026)](https://doi.org/10.1016/j.est.2025.119463), pilot thermocline cycling and temperature criteria in a distinct packed geometry.
