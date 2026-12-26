# ChemE Fieldbook

[**Download the ZIP**](https://github.com/mrmagic07/cheme-fieldbook/archive/refs/heads/main.zip) · [Fillable PDF](docs/ChemE-Fieldbook-Storage-Challenge.pdf) · [Instructor key](docs/classroom.md) · [Changes in v0.2.0](docs/v0.2.0.md) · [Give feedback](https://github.com/mrmagic07/cheme-fieldbook/issues/new?template=feedback.md)

Four chemical engineering calculators and eight numerical problems for students and instructors. Check your answer against a worked solution, change the inputs and export a CSV. Use the same equations in a Node.js script for a reproducible study.

## Try it in two minutes

1. Extract the ZIP and open **ChemE-Fieldbook.html** in a modern browser with JavaScript enabled. The workbook runs offline. You can also use **Download raw file** on [the HTML file](ChemE-Fieldbook.html).
2. Choose **Thermal storage**, then **Practice problems**. Can a store delivering heat for 72 hours recharge in 72 hours at the same power if discharge efficiency is 90%?
3. Enter your answer in hours. Try the hint or expand the solution. **Load in calculator** lets you change the efficiency and find out how the inventory responds.

Each topic has two original problems. The workbook keeps solved questions in memory until you reload. There is no account requirement, tracking code or automatic submission of answers. The optional GitHub feedback links open public forms.

## Explore a limiting case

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

[Report a calculation discrepancy](https://github.com/mrmagic07/cheme-fieldbook/issues/new?template=calculation.md) with a reproducible case and an independent expected result. See [CONTRIBUTING.md](CONTRIBUTING.md) for test and build commands. The [MIT license](LICENSE) applies to the code and bundled workbook.


If you have a new problem, start with [the exercise guide](CONTRIBUTING.md#add-a-practice-problem). A short independent calculation and a reference for any unfamiliar property are especially useful.
