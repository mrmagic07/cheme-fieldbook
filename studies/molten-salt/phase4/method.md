# Methods and limitations

[Results and commands](README.md) · [Tank equations](src/tank.hpp) · [Single-cycle driver](src/tank3.cpp) · [Flow equations](src/flow.hpp) · [Projection](src/projection.hpp)

## 1. Decisions and units

The example user accepts the complete oil stream whenever the five-second mixed outlet is at least 278.25 °C. This criterion and the 4 K full-leg oil range cap are illustrative. The 4 K cap only applies to selection from the schedule family. The pre-existing control policies remain unconstrained comparators. The whole 960 s discharge continues through rejected bins. The qualification calculation credits the oil enthalpy rise above return for accepted bins. It never credits just the excess above the cutoff.

All heat, heat-capacity rates, mass flow, power and UA values are per metre normal to the original cross section. Multiply extensive quantities by 0.24 to obtain totals for this slab. An oil temperature range is the maximum minus minimum of all 192 five-second means. Salt outlet variation covers 96 bins ending after 240 s through 720 s, matching the previous study. Outlet salt temperatures use signed advective enthalpy and mass flux through the active throat.

## 2. Search before CFD

For each discharge keep the prescribed heat budget at 17,977,344 J/m (18,726.4 W/m on average). Search a high plateau, a linear ramp, and a low plateau. There are 192 bins. The high dwell H ranges from 1 to 191. The ramp length R ranges from 0 to 191 − H. Both plateaus contain at least one bin. There are eight candidate high temperature rises, in K, of 8.30, 8.50, 8.75, 9.00, 9.50, 10.00, 10.50 and 11.00 above 270 °C. Include constant power as one extra candidate.

```text
P_high = 2640 × selected rise
f = (H + R/2) / 192
P_low = (18726.4 − f × P_high) / (1 − f)
P_j = P_high − j (P_high − P_low) / (R + 1)    for j = 1,…,R
```

Reject a low plateau below 6000 W/m or successive duty changes above 500 W/m per five seconds. All high values are below 30,400 W/m. The change limit is internal to the discharge and does not constrain switching from charge. There are 146,689 candidate settings before filtering, including the constant case. Of these, 95,501 are feasible by the request constraints. This is an exhaustive discrete search over this family only.

The two objectives are maximizing qualifying heat and minimizing full-leg nominal oil span. A point is dominated if another is at least as good on both and strictly better on one. Break ties with smaller maximum power change. The two searches differ in the duty required to qualify.

| Case | Oil return | Capacity rate | Duty needed for 278.25 °C |
| --- | ---: | ---: | ---: |
| Nominal | 270.0 °C | 2640 W/(K m) | 21,780 W/m |
| Disturbance | 269.8 °C | 2719.2 W/(K m) | 22,977.24 W/m |

The guarded search maximizes the smaller of the two credited heats. For any given nonnegative power the disturbed oil outlet is colder, so its qualifying set is always a subset. Its oil range is also smaller. The nominal span is therefore the worst of the two. This argument assumes no capacity clipping. Only the selected schedules and comparators undergo CFD tests with physical clipping. The full 95,501 candidates were scored algebraically. No population algorithms or fitted surrogates are involved.

| Selected policy | High duty W/m | High time | Ramp bins | Final duty W/m | Nominal span |
| --- | ---: | ---: | ---: | ---: | ---: |
| Nominal (chosen) | 21,912 | 615 s | 20 | 11,545.30 | 3.927 K |
| Guarded (guarded) | 23,100 | 510 s | 20 | 12,603.36 | 3.976 K |

The guarded schedule counts two additional ramp bins at baseline. Its minimum performance across these two conditions is not a statistical guarantee. For example the guarded plateau is 278.295 °C in the disturbed case. Raising the cut to 278.35 °C yields zero credit in that case.

## 3. Three-dimensional tank

The salt cross section and material laws follow the [earlier independent reconstruction](../docs/method.md) of Barreto et al. [1]. Both exchangers and the straight channels span the full depth. The 0.24 m depth is an assumed finite test geometry. No-slip end walls permit depth gradients. This differs from the stepped, two-dimensional base case. Wall effects, channel shape, discretization and resetting conditions all influence the comparison.

The lower block heats salt during a common tapered charge. A closed inlet disables the upper circuit. At reversal the upper block extracts heat, the lower intake closes, velocity and pressure reset, and the full nonuniform salt field persists. Each alternative discharge restarts from the same charge state within its case. Charge repeats between cases so its energy must not be summed as independent evidence.

The code uses a staggered finite-volume mesh. For velocity u, temperature T, reduced pressure p and active-block indicator I, the constant-reference Boussinesq equations are

```text
div(u) = 0
Du/Dt = −grad(p)/ρ + ν ∇²u + g β (T − Tref) e_z − I ν C₁ u
DT/Dt = α ∇²T + q/(ρ cp)
```

Coordinates in the code are x across, z up, and y through the depth. Tank input values are ρ = 1996.035 kg/m³, cp = 1447.01 J/(kg K), μ = 509.611 × 295^(−2.072) Pa s, k = 0.519 W/(m K), β = 0.827/ρ per K, Tref = 295 °C, C₁ = 10⁷ m⁻². ν = μ/ρ and α = k/(ρ cp). The solver uses first-order explicit time stepping, upwind momentum advection, centered diffusion, implicit drag and limited shared-face heat fluxes with minmod slopes. No turbulence, fluid-property variation beyond buoyancy, metal mass, freezing or resolved oil passage is included.

Pressure is stored as a time-scaled kinematic pressure. At each step the momentum predictor includes the previous pressure gradient. A pressure increment corrects the face velocities with the same implicit drag mobility. The depth-invariant operator admits an orthonormal discrete cosine transform along the uniformly spaced depth. Each depth mode solves a separate sparse two-dimensional system, including the depth eigenvalue 2[1 − cos(πm/N)]/Δy². A gauge fixes the null space in mode zero only. The inverse transform returns the physical pressure correction. All three velocities and the temperature field evolve. The solver does not impose a symmetry plane.

The oil model treats each active salt cell as locally isothermal over one substep. With C the oil heat-capacity rate, K = C[1 − exp(−UA/C)]. Available duty is K times the signed supply-to-mean-block temperature difference clipped at zero. The engaged fraction is the smaller of one and requested divided by available power, or zero at zero availability. Cell power is proportional to local volume and oil-to-cell temperature difference. Unused flow bypasses the bank. Oil supply is 320 °C for charge, with return and capacity during discharge as in section 2. At fixed UA, the disturbed case recalculates K. This bank approximation omits oil delay, sensor error and valve dynamics.

## 4. Numerical comparisons and additional physics

| Case | Grid (x × z × y) | Step | Purpose |
|---|---|---:|---|
| base | 25 × 48 × 4 | 0.10 s | Taper, feedback, constant, nominal plan |
| guard | 25 × 48 × 4 | 0.10 s | Guarded plan at base conditions |
| stress | 25 × 48 × 4 | 0.10 s | Two plans and taper with changed oil |
| limited | 25 × 48 × 4 | 0.10 s | UA reduced from 2500 to 900 W/(K m) |
| depth | 25 × 48 × 8 | 0.10 s | Only depth resolution changes |
| timestep | 25 × 48 × 4 | 0.05 s | Only time step changes |
| plane | 30 × 68 × 4 | 0.05 s | Compare to timestep to isolate the in-plane change |
| loss | 25 × 48 × 4 | 0.10 s | Six walls exchange heat with a 25 °C environment |

A cooling scenario uses the empirical standby fit in Trevisan et al. [4], Table 7, at 240 °C. Its magnitude is 0.0103 × 240 − 1.8665 = 0.6055 K/h. That industrial installation differs in geometry, salt and insulation. The rate supplies a scale for a sensitivity case. The model uses its own area and heat capacity to infer a uniform effective U, then evaluates wall flux from local cell temperature. This extrapolates the scenario to operating temperatures outside the cold reference band.

```text
A per depth = 2(0.80 + 1.71) + 2(1.368)/0.24 = 16.42 m²/m
U = (ρ cp × 1.368) × 0.6055 / [3600 × A × (240 − 25)] ≈ 0.188 W/(m² K)
dQ_wall = U A_face (T_cell − 25) dt
```

All other tank runs are adiabatic. The energy check compares salt inventory change with signed oil duty minus wall loss. The heat-loss table infers loss independently from inventory and duty. The difference between charged and discharged heat measures inventory drift only after accounting for losses. Do not treat energy withdrawn from initial inventory as renewable cycle output.

### What changes numerically?

For the nominal schedule each comparison still credits 13.476 MJ/m. The underlying circulation is more sensitive. The oil result follows the command whenever the exchanger has enough capacity.

| Comparison | Peak charging flow kg/(s m) | Discharge salt span K | Pair inventory drift MJ/m |
|---|---:|---:|---:|
| Base | 3.186 | 2.271 | −0.01258 |
| Half time step | 3.185 | 2.271 | −0.01278 |
| Eight depth cells | 4.082 | 2.473 | −0.01476 |
| Finer plane and half time step | 3.347 | 2.361 | −0.00019 |

Doubling the depth cells changes peak charge flow by 28.1%. The salt-flow prediction is not grid-independent. A sequence of several finer meshes, including near-wall resolution, is needed before using it for design. Only the nominal schedule received the extra mesh and time tests.

## 5. Experiment and reproducibility

The [full run used for the tables](https://github.com/mrmagic07/cheme-fieldbook/actions/runs/52097418405) compiled both solvers with GCC 15.2 and `-ffp-contract=off`. For the nominal plan on the base grid, the salt outlet range over minutes 4–12 was 2.271 K. An [earlier build using the compiler defaults for contraction](https://github.com/mrmagic07/cheme-fieldbook/actions/runs/52097051261) gave 2.367 K. Both runs delivered 13.476 MJ/m of qualifying heat at 278.25 °C. Retain the compiler flag for comparisons and record the compiler version when reporting results. Agreement in heat delivery alone cannot establish the accuracy of the circulation model.

The cold-face Nusselt number comparison uses Leong, Hollands and Brunger [2]. The air cube has no-slip walls, opposite vertical faces at dimensionless temperatures +0.5 and −0.5, and linear side-wall temperatures 0.5 − x. Initial air is at rest with the conduction profile. Time scales with L²/α, Pr = 0.71, ν* = Pr, α* = 1 and buoyancy coefficient Ra Pr. Air uses centered advection while high-Péclet salt uses upwind momentum and limited heat transport. The fluid properties are constant in this approximation. The authors recommend variable properties for closer agreement.

Cold-face Nu is the area mean of the wall-normal conductive temperature gradient inferred from the cell center half a mesh spacing away. All runs end near dimensionless time 0.30. The audit checks a late change over about 0.02–0.04 time units below 0.0001 and hot/cold agreement to 0.000001. These are numerical screens. Compare the result directly with the authors' reported 95% limits. The 32³ run uses Δt/h² = 0.09. The 12³, 18³ and 24³ series use 0.065. A half-step check at 18³ separates time sensitivity at Ra = 100,000.

The ENEA thermocline analyzed by Cagnoli et al. [3] uses an axisymmetric model with helical coils and a fitted bypass gap. ENEA measurements cannot directly validate this rectangular model. A matched salt experiment would require common geometry, synchronized oil flow, inlet and return temperatures, independent salt flow, mapped vertical probes and measured wall loss. Fit drag and UA separately, reserve an untouched cycle for testing, and carry inventory across repeated reversals. The current study has no matched hardware data.

Raw CSV files contain one row per five-second bin. Energy counters and peak diagnostics restart each leg. The companion fields files contain cell centers, zone IDs, temperature and three cell-centered velocity components at 480 s and 960 s. Positive zone codes 1 and 2 denote the lower exchanger and its channel, negative codes the upper circuit, and zero the remaining salt. The compact traces keep each sixth bin, so only the full histories reproduce service counts.

## References

1. [Barreto et al., Journal of Energy Storage 132, 117782 (2025)](https://doi.org/10.1016/j.est.2025.117782). Base geometry, salt laws and prescribed heat schedules.
2. [Leong, Hollands and Brunger, International Journal of Heat and Mass Transfer 42 (1999)](https://doi.org/10.1016/S0017-9310%2898%2900299-3). [Authors' benchmark table](https://people.ryerson.ca/weyleong/benchmark/benchmark1.html), 90° column with 95% limits.
3. [Cagnoli et al., Solar Energy 259 (2023)](https://doi.org/10.1016/j.solener.2023.05.019). Prototype comparison and bypass calibration.
4. [Trevisan et al., Energy Conversion and Management 342, 120131 (2025)](https://doi.org/10.1016/j.enconman.2025.120131). Industrial standstill data and temperature-drop fit.
