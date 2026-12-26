# Contributing to ChemE Fieldbook

Small corrections to units, model limits and teaching examples are welcome. For a calculation issue, include the model name, exact inputs with units, expected value, actual value and the independent check you used. Use synthetic cases without private process data.

## Local changes

1. Use Node.js 22 or 24. There are no packages to install.
2. Edit the calculation in `lib/models.js`. The CLI and browser share this implementation.
3. For new or revised models, include a hand calculation, a limiting case and validation tests in `test/`. Explain tolerances and update `docs/models.md`.
4. Edit the browser controls in `workbook/` and example inputs in `examples/cases.json`. Rebuild the generated HTML from source whenever it changes.
5. Run the commands below from the repository root. Include the rebuilt HTML in the same change as its source.

```sh
node tools/build.js
node --test
node --check workbook/client.js
node cli.js examples/cases.json
node examples/heat-recovery.js
```

## Build the website

Run `node site/build.mjs` after building the workbook. It creates a static site in `dist/` from the workbook, PDF and the files in `site/`. Do not commit the generated directory. A GitHub push runs the checks. Publishing the site is a separate step.

Preview `dist/` with a local static server. Open `/#practice/charge-time`, enter an answer, and use **Copy problem link**. The copied link should open the same problem without any answers or inputs. Check the workbook and PDF downloads. The automated tests compare both files with their originals.

## Manual workbook checks

- Open the generated HTML offline. Confirm all four example results against the README.
- Enter 3 kg/s as cold flow and check for 20 m². Enter 1.5 kg/s and check for a warning with export disabled. Reset the example.
- Change just the pipe flow to 0.55 m³/h. Check for transition with unavailable pressure drop and power.
- Switch tabs and return. Confirm the edited input remains. Check units in a CSV export.
- Confirm that invalid distillation fractions do not leave a stale result visible.

## Pull requests

Describe the specific problem, affected units and validation performed. Link an issue if one exists. Please separate changes to the physical model from unrelated layout changes.

## Add a practice problem

Each item in [examples/practice.json](examples/practice.json) defines one problem. Choose a unique lowercase ID with hyphens. Include the question, units, all solver inputs, a hint and a worked solution in your own words. Enter the independently calculated answer to two decimal places or better. State the assumptions behind any input that changes the result.

Use the model output name for `key`. A derived answer needs a separate check in [test/practice.test.js](test/practice.test.js). Run the tests and rebuild the workbook. In the browser, check one wrong answer, the worked solution and the calculator values after loading the problem. Use only examples you can share openly.

## Triage a calculation report

1. Reproduce it with public or synthetic data and record the affected version, units and modelling assumptions.
2. Compare it with an independent calculation. Check unit conversion, physical limits and expected rounding.
3. For a confirmed defect, add a test that fails before the change and passes afterwards. Preserve a nearby valid case.
4. Rebuild the workbook, check the browser and run the automated checks. Link the fix, the test and the affected version in the original report when responding.

For a change in teaching material, explain which step caused confusion and show the corrected example. Credit contributors only with their permission.
