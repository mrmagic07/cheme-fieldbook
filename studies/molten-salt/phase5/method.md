# Eight-cycle test of heat delivery and salt inventory

[Study overview](README.md) · [Phase 4 equations and solver checks](../phase4/method.md)

## 1. What carries over?

Each case starts from stationary salt at 290 °C. A single 0.80 × 1.71 × 0.24 m tank runs for eight consecutive pairs of 960 s of charging and 960 s of discharging, or 4 h 16 min. A case is a deterministic scenario. Its cycles are dependent observations. They cannot be used as eight independent replicates.

The model passes all salt cell temperatures through every reversal with no homogenization, hold period or temperature reset. The solver rebuilds its projection at each reversal, setting velocity and pressure to zero. Thus the model retains thermal history while omitting mechanical carryover. The walls continue to exchange heat throughout both legs. The time step is 0.10 s and the base grid is 25 × 48 × 4 in width, height and depth. Two paired runs use eight cells through depth only. The shared pressure solver and tank geometry remain as in Phase 4.

All heat, heat rates and conductances below are per metre of tank depth. The salt heat capacity is

```text
H = 1.368 m² × 1996.035 kg/m³ × 1447.01 J/(kg K)
  = 3,951,170.604 J/(m K)
H (T_end − T_start) = Q_in − Q_out − L
```

Q_in is heat absorbed from the charge oil. Q_out is heat transferred to discharge oil, including intervals below the process cutoff. L is the positive heat loss through the six exterior faces. The solver sums face losses at every time step. The audit separately infers loss from changes in the mean salt temperature and the five-second oil powers.

## 2. Paired comparisons

| File key | Difference from the reference case |
|---|---|
| reference | Fixed charge, guarded discharge, disturbed return, wall factor 1 and UA 2500 W/(K m) |
| recharge | Same case with charge adjustment |
| insulated | Wall factor 0 |
| taper | Linear discharge instead of the guarded plan |
| nominal_oil | Discharge return 270 °C and capacity rate 2640 W/(K m) |
| higher_loss, higher_loss_recharge | Wall factor 1.5 with fixed and adjusted charge respectively |
| weak_bank, weak_bank_recharge | UA 900 W/(K m) on both legs, fixed and adjusted charge |
| depth, depth_recharge | Eight depth cells, fixed and adjusted charge |

The effective coefficient for the reference walls is 0.18825 W/(m² K), uniform over the surfaces. The scale is derived from the magnitude of an industrial standby fit at 240 °C, 0.6055 K/h [2]. The model maps this rate to 16.42 m² of exterior per metre at 25 °C ambient. It then uses each wall cell temperature, extrapolating the fit to the modeled system. The factor 1.5 is a sensitivity assumption. Neither the reference nor the larger value is a measured coefficient for this geometry.

## 3. Charging rule

The original taper requests 30,400 − 24.32 t W/m with t in seconds at each bin midpoint. Its 960 s integral is B = 17,977,344 J/m. The adjusted rule adds a constant offset per cycle and clips the requested power at 30,400 W/m. This is a new control hypothesis. It permits additional charge heat. The discharge command remains unchanged in the paired comparisons.

```text
deficit_n = H (290 °C − T_start,n)
boost_n   = clip((deficit_n + L_previous + gap_previous) / 960 s, 0, 3500 W/m)
request_n = min(30400 W/m, taper + boost_n)
gap_n     = max(0, B + boost_n × 960 s − Q_in,n)
```

On cycle 1 both previous terms are zero. The deficit corrects accumulated inventory error. The previous loss and charge gap estimate how much of the next requested charge may be lost or unavailable. The gap includes peak clipping and exchanger limitations. The cap is an illustrative bound. The rule has exact simulated state feedback, no sensor error and no future knowledge. It assumes the full discharge budget when estimating replacement heat. It can overcharge if the bank cannot remove that budget. The weak-bank pair tests this failure mode.

## 4. Heat at the load

The guarded discharge requests 23,100 W/m for 102 five-second bins, then a 20-bin ramp to a lower plateau of 12,603.36 W/m. This is the Phase 4 discrete search result. The disturbed return is 269.8 °C with C = 2719.2 W/(K m). Charge oil remains at 320 °C with C = 2640 W/(K m). The modeled bypass gives

```text
K = C [1 − exp(−UA / C)]
P_available = max(0, K (T_block − T_return))   during discharge
P_actual = min(P_request, P_available)
T_oil = T_return + mean(P_actual over 5 s) / C
Q_qualified = sum of 5 s × mean(P_actual) over bins with T_oil ≥ cutoff
```

The schedules continue to run through rejected bins. The cutoff uses a 10⁻⁹ K numerical tolerance. At 278.25 °C the disturbed stream requires 22,977.24 W/m. Even at full command the guarded plateau is only 278.29515 °C. A 278.30 °C cutoff therefore rejects every bin of the disturbed guarded plan. At reference UA the instantaneous mean exchanger-block salt temperature must reach about 283.85 °C for threshold power. At UA 900 it must reach 299.79 °C. These are local model requirements, distinct from a whole-tank temperature criterion.

## 5. Reading the files

Each raw history contains 192 five-second bins per leg. Time restarts at each reversal. Each successive group of 384 rows is a cycle, charge first. The matching inventory ledger records before and after means, integrated energy and changes in cell temperatures. The abbreviated tables are the public outputs. Regenerate full histories with the commands in the [overview](README.md).

- `cycles.csv` reports temperatures in °C, durations in seconds, heat in MJ/m and numerical residuals in J/m. The RMS is the volume-weighted root mean square of the change in each cell between successive discharge endpoints. The first comparison starts at the uniform initial condition. The maximum is the largest absolute cell change. Top and bottom means use z above 1.38 m and below 0.33 m. Minimum salt temperature samples bin endpoints. Limits on charging and discharging accumulate over individual time steps.
- `thresholds.csv` reports qualifying seconds and heat for nine possible process requirements, evaluated against the same discharge records.
- `totals.csv` sums the eight cycles. Stored heat change uses the starting inventory as its reference. A larger ratio of heat out to heat in can reflect a falling inventory. Check the ending state before interpreting efficiency.

The audit checks continuity, bin sequence, oil enthalpy, integrals, wall losses, control offsets and temperature field norms. Acceptance limits are 0.01 J/m per leg, 0.02 J/m per cycle, peak CFL below 0.85, peak velocity divergence below 10⁻⁷ s⁻¹ and mass imbalance below 10⁻⁷ kg/(s m). A closed energy balance does not test the accuracy of the circulation field. Reference builds used GCC 14.2 on Linux with C++17, -O3 and -ffp-contract=off. Small differences in floating point or mesh can change which bins qualify.

## 6. Physical evidence still needed

The original natural-circulation model [1] motivates the geometry. The oil bank, finite slab and repeated charge adjustment are independent additions. A structured tank with solid fillers [3] provides evidence that cycling and temperature cutoffs matter, with different hardware and a different cutoff rule. The indirect prototype in [4] highlights the importance of resolving bypass flow.

For a matched validation, measure independent salt flow, vertical and through-depth temperatures, wall loss and both oil enthalpy streams on a common clock. Fit wall loss on standstill data and UA and flow resistance on separate excitation tests. Freeze these parameters before comparing held-out cycles. Compare field profiles, whole-cycle energy and the number of five-second bins that change classification within measurement uncertainty. The 0.045 K disturbed plateau margin makes sensor uncertainty especially important. Eight cycles and one depth change cannot establish a periodic state or mesh convergence.

1. [Barreto et al. (2025), Journal of Energy Storage 132, 117782](https://doi.org/10.1016/j.est.2025.117782). Natural-convection storage model.
2. [Trevisan et al. (2025), Energy Conversion and Management 342, 120131](https://doi.org/10.1016/j.enconman.2025.120131). Table 7, standby cooling.
3. [Vera et al. (2026), Journal of Energy Storage 141, 119463](https://doi.org/10.1016/j.est.2025.119463). Repeated pilot-scale tests in a structured thermocline.
4. [Cagnoli et al. (2023), Solar Energy 259, 86–98](https://doi.org/10.1016/j.solener.2023.05.019). Indirect thermocline prototype.
