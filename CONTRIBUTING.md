# Contributing to ChemE Fieldbook

Small corrections to units, model limits and teaching examples are welcome. For a calculation issue, include the model name, exact inputs with units, expected value, actual value and the independent check you used. Use synthetic cases without private process data.

## Local changes

1. Use Node.js 22 or 24. There are no packages to install.
2. Edit the calculation in `lib/models.js`. The CLI and browser share this implementation.
3. For new or revised models, include a hand calculation, a limiting case and validation tests in `test/`. Explain tolerances and update `docs/models.md`.
4. Edit the browser controls in `workbook/` and example inputs in `examples/cases.json`. Rebuild the generated HTML from source whenever it changes.
5. Run the commands below from the repository root. Include the rebuilt HTML in the same change as its source.

```sh
node --test
node --check workbook/client.js
node cli.js examples/cases.json
node examples/heat-recovery.js
node tools/build.js
```

## Manual workbook checks

- Open the generated HTML offline. Confirm all four example results against the README.
- Enter 3 kg/s as cold flow and check for 20 m². Enter 1.5 kg/s and check for a warning with export disabled. Reset the example.
- Change just the pipe flow to 0.55 m³/h. Check for transition with unavailable pressure drop and power.
- Switch tabs and return. Confirm the edited input remains. Check units in a CSV export.
- Confirm that invalid distillation fractions do not leave a stale result visible.

## Pull requests

Describe the specific problem, affected units and validation performed. Link an issue if one exists. Please separate changes to the physical model from unrelated layout changes.
