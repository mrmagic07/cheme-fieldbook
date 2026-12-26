# ChemE Fieldbook

**Four chemical engineering calculators in one offline workbook.** Change a process input, inspect a chart, check the equations and export the run as CSV. The same numerical functions also work in Node.js for reproducible studies.

## Try a calculation

Download [ChemE-Fieldbook.html](ChemE-Fieldbook.html) using GitHub’s **Download raw file** option and open the saved file in a modern browser with JavaScript enabled. If you downloaded the whole project, extract the archive first and open the HTML file. No server, sign-in or package installation is needed.

On **Heat exchanger**, change the cold mass flow from 4 to 3 kg/s. Both end temperature differences are now 60 K. The log-mean formula appears to divide zero by zero, but its limit gives 60 K. The required area changes from 17.85 to 20.00 m². Try 1.5 kg/s to see why a zero terminal approach is a problem.

Use **Reset example** to restore the current calculator. Inputs persist when switching tabs and clear when you reload. **Export CSV** includes the current inputs, outputs and units. No calculation data is sent over the network.

## Models

| Calculator | Example result | Scope |
| --- | --- | --- |
| Counterflow heat exchanger | 720 kW duty and 17.85 m² area | Constant properties and two single-phase streams |
| Sensible heat storage | 921.6 t of active inventory for 72 h | Discharge efficiency included, tank geometry excluded |
| Pipe flow | 36.84 kPa drop over 100 m | Straight round pipe with a Darcy friction factor |
| Binary distillation | 38.89 kmol/h overhead and 92.36% light recovery | Overall and component balances |

These are independent teaching examples. The [heat recovery study](docs/heat-recovery.md) shows how to connect two models using matching temperatures. Read the [model reference](docs/models.md) before using your own data. The examples use illustrative properties and do not constitute equipment specifications.

## Run a study with Node.js

Use Node.js 22 or 24 from the project directory. There are no external dependencies.

```sh
node cli.js examples/cases.json
node examples/heat-recovery.js
node --test
```

The CLI accepts a JSON array like [the examples](examples/cases.json) or reads the array from standard input when given a single dash. Output is JSON in input order. Invalid input stops the batch with an indexed error and a nonzero exit status. The API uses explicit units and rejects unrecognized fields.

```js
const { distillation } = require('./lib/models');
const result = distillation({ feedKmolH: 100, zF: 0.4, xD: 0.95, xB: 0.05 });
console.log(result.distillateKmolH.toFixed(2)); // 38.89
```

## Contribute

[Report a calculation discrepancy](.github/ISSUE_TEMPLATE/calculation.md) with a reproducible case and an independent expected result. See [CONTRIBUTING.md](CONTRIBUTING.md) for test and build commands. The [MIT license](LICENSE) applies to the code and bundled workbook.
