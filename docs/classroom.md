# Can a 72-hour thermal store charge in 72 hours?

[Download the fillable student worksheet](ChemE-Fieldbook-Storage-Challenge.pdf) and save a copy before filling it in. You can also print it and use the QR code to find the workbook.

A 15-minute activity for a chemical engineering class or study group. Use a calculator and [ChemE Fieldbook](https://cheme-fieldbook.ruddycourt32.chatgpt.site/). This is a simplified energy balance with illustrative fluid properties.

**Learning goal** — Distinguish useful heat, stored heat and charging power. Check a calculation using a second balance.

For a shorter warm-up, share [Four predictions](https://cheme-fieldbook.ruddycourt32.chatgpt.site/#challenge). Let students vote individually, then ask pairs to explain which quantity stayed fixed in the pipe problem. The second question uses the same thermal store as this worksheet. The workbook keeps the score in the current tab.

## Predict first · 3 minutes

A process needs 720 kW of useful heat for 72 hours. A thermal store has 90% discharge efficiency. Charging adds 720 kW to the store with no charging or standby losses.

1. How many MWh must reach the process?
2. How much energy must the charged store contain?
3. Can the store be fully charged in 72 hours? Explain your reasoning before opening the solution.

## Check in pairs · 7 minutes

One partner solves by hand. The other opens [Charging a 72-hour store](https://cheme-fieldbook.ruddycourt32.chatgpt.site/#practice/charge-time). In the offline workbook, select **Thermal storage** and then **Practice problems**. Enter a numerical answer in hours, then choose **Load in calculator**.

Keep the load at 720 kW, set the hot and cold temperatures to 425 and 275 °C and use a specific heat of 1.5 kJ/(kg·K). Use a density of 1800 kg/m³. Export the first case as CSV if you want to compare results later.

| Case | Duration | Discharge efficiency | Stored heat, MWh | Active mass, t | Charge time, h |
| --- | ---: | ---: | ---: | ---: | ---: |
| A | 72 h | 90% | | | |
| B | 72 h | 100% | | | |
| C | 36 h | 90% | | | |

Divide the stored heat in MWh by 0.720 MW to calculate the charge time. Swap roles and compare your solutions.

## Discuss · 5 minutes

- Which change halves the storage inventory? What stays the same?
- If the charger can run only 72 hours, what charging power would meet case A?
- Starting with the active mass, work backwards through the temperature rise and efficiency. Does the useful heat match the demand?

<details>
<summary>Instructor key and independent checks</summary>

| Case | Useful heat, MWh | Stored heat, MWh | Active mass, t | Charge time, h |
| --- | ---: | ---: | ---: | ---: |
| A | 51.84 | 57.60 | 921.60 | 80 |
| B | 51.84 | 51.84 | 829.44 | 72 |
| C | 25.92 | 28.80 | 460.80 | 40 |

Case C halves the duration while keeping the instantaneous delivery rate, temperature span and efficiency unchanged. Case A needs 57.6 MWh / 72 h = 0.8 MW of stored charging power for a 72-hour window.

For a reverse check in case A, multiply 921,600 kg × 1.5 kJ/(kg·K) × 150 K × 0.90. Divide by 3,600,000 kJ/MWh to recover 51.84 MWh. The 512 m³ of working fluid excludes tank allowances.

</details>

If a result disagrees with your hand calculation, [report the example](https://github.com/mrmagic07/cheme-fieldbook/issues/new?template=calculation.md). If you tried the activity, [tell us which step you would change](https://github.com/mrmagic07/cheme-fieldbook/issues/new?template=feedback.md). Reports are public. Please omit personal and confidential information.
