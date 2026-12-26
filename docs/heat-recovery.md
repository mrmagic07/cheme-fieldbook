# How long does it take to charge a 72-hour thermal store?

A process needs 720 kW of useful heat for 72 hours. A separate hot stream is available for charging. Treat the storage medium as a single-phase fluid moving between two tanks. Its illustrative heat capacity is 1.5 kJ/(kg·K) and density is 1800 kg/m³. The example assumes adequate temperature at the point of use.

## 1. Check that the source can heat the medium

Enter these values on **Heat exchanger**. They replace the workbook’s independent default example.

| Input | Hot stream | Storage medium |
| --- | ---: | ---: |
| Inlet temperature | 475 °C | 275 °C |
| Mass flow | 3 kg/s | 3.2 kg/s |
| Specific heat | 1.6 kJ/(kg·K) | 1.5 kJ/(kg·K) |
| Outlet temperature | 325 °C | Calculated |

Set the overall heat-transfer coefficient to 600 W/(m²·K). The hot stream releases 3 × 1.6 × (475 − 325) = **720 kW**. The storage medium warms by 720 / (3.2 × 1.5) = 150 K, reaching **425 °C**. Both approaches are 50 K, giving 720,000 / (600 × 50) = **24 m²** of ideal counterflow area.

## 2. Convert demand to inventory

Use **Thermal storage** with temperatures of 425 and 275 °C and a discharge efficiency of 90%. Assume no standby losses.

- Useful demand is 720 × 72 / 1000 = **51.84 MWh**.
- Initial stored heat is 51.84 / 0.90 = **57.60 MWh**.
- Active mass is 57.60 × 3,600,000 / (1.5 × 150) = **921,600 kg**.
- Active volume is 921,600 / 1800 = **512 m³**. Each tank needs room for the movable inventory plus its own allowances.

## 3. Close the charging balance

At full heat recovery and zero charging losses, the charging time is 57,600 / 720 = **80 h**. Independently, the charging line transfers 3.2 × 80 × 3600 = 921,600 kg. The two calculations agree.

If charging is limited to 72 hours, a 720 kW source provides only 64.8 hours of useful heat at that same load. Delivering the full 72 hours from a 72-hour charge window would require an average 800 kW charging duty. Recheck the exchanger and flow rates before changing duty.

Run `node examples/heat-recovery.js` to compare several durations.

| Useful duration | Stored heat | Active mass | Ideal charge time |
| ---: | ---: | ---: | ---: |
| 12 h | 9.6 MWh | 153.6 t | 13.33 h |
| 24 h | 19.2 MWh | 307.2 t | 26.67 h |
| 48 h | 38.4 MWh | 614.4 t | 53.33 h |
| 72 h | 57.6 MWh | 921.6 t | 80.00 h |

This synthetic case omits phase changes, property variation, discharge exchanger sizing, tank design, degradation and heat leaks. A real steam source requires a pressure-dependent enthalpy balance and a separate phase check.
