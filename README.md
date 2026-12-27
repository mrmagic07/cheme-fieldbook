# ChemE Fieldbook

[**Open the calculators**](https://cheme-fieldbook.ruddycourt32.chatgpt.site/) · [Download the ZIP](https://github.com/mrmagic07/cheme-fieldbook/archive/refs/heads/main.zip) · [Fillable PDF](docs/ChemE-Fieldbook-Storage-Challenge.pdf) · [Instructor key](docs/classroom.md) · [Changes in v0.3.0](docs/v0.3.0.md) · [Give feedback](https://github.com/mrmagic07/cheme-fieldbook/issues/new?template=feedback.md)

Four chemical engineering calculators, four prediction questions and eight numerical problems for students and instructors. Check your answer against a worked solution, change the inputs and export a CSV. Use the same equations in a Node.js script for a reproducible study.

## [Try the three-minute challenge](https://cheme-fieldbook.ruddycourt32.chatgpt.site/#challenge)

Double the inside diameter of a pipe at fixed volume flow. Both flows are laminar. Does the pressure drop halve, fall to a quarter or change by a different factor?

Choose an answer to see the calculation. The next three questions cover thermal storage, heat transfer and separation. Each example links to a calculator through its worked problem. Share the challenge link with a study partner to compare reasoning. Your score stays in your tab.

**Have a suggestion?** Use **Write a note** to copy a comment back to the person who shared the link, even without a GitHub account. Nothing is sent by the workbook. To reach the project directly, [open a public issue](https://github.com/mrmagic07/cheme-fieldbook/issues/new?template=feedback.md).

## Try a numerical problem

1. [Try the 72-hour storage problem](https://cheme-fieldbook.ruddycourt32.chatgpt.site/#practice/charge-time). A store delivers heat for 72 hours at 90% discharge efficiency. Can it recharge in 72 hours at the same power?
2. Enter your answer in hours and choose **Check answer**. Use the hint if you get stuck.
3. Select **Load in calculator**. Change the discharge efficiency to 100%. How much less storage mass do you need?

Each topic has two original problems. **Copy problem link** on the website shares just the exercise. Your inputs, answers and progress stay in the tab and clear on reload. No account is required to use the calculators. The optional GitHub feedback forms are public.

**Working offline?** Choose **Offline workbook** on the website or extract the ZIP and open **ChemE-Fieldbook.html** in a modern browser with JavaScript enabled. To find the same exercise, choose **Thermal storage** and then **Practice problems**.

## Explore a limiting case

On **Heat exchanger**, change the cold mass flow from 4 to 3 kg/s. Both end temperature differences are now 60 K. The log-mean formula appears to divide zero by zero, but its limit gives 60 K. The required area changes from 17.85 to 20.00 m². Try 1.5 kg/s to see why a zero terminal approach is a problem.

Use **Reset example** to restore the current calculator. Inputs persist when switching tabs and clear when you reload. **Export CSV** includes the current inputs, outputs and units. No calculation data is sent over the network.

## Models

| Calculator | Example result | Scope |
| --- | --- | --- |
| [Counterflow heat exchanger](https://cheme-fieldbook.ruddycourt32.chatgpt.site/#exchanger) | 720 kW duty and 17.85 m² area | Constant properties and two single-phase streams |
| [Sensible heat storage](https://cheme-fieldbook.ruddycourt32.chatgpt.site/#storage) | 921.6 t of active inventory for 72 h | Discharge efficiency included, tank geometry excluded |
| [Pipe flow](https://cheme-fieldbook.ruddycourt32.chatgpt.site/#pipe) | 36.84 kPa drop over 100 m | Straight round pipe with a Darcy friction factor |
| [Binary distillation](https://cheme-fieldbook.ruddycourt32.chatgpt.site/#distillation) | 38.89 kmol/h overhead and 92.36% light recovery | Overall and component balances |

These are independent teaching examples. The [heat recovery study](docs/heat-recovery.md) shows how to connect two models using matching temperatures. Read the [model reference](docs/models.md) before using your own data. The examples use illustrative properties and do not constitute equipment specifications.

[Explore the molten-salt storage study](studies/molten-salt/README.md) to compare constant power, a linear taper and feedback over two cycles. The study includes simulation results, a C++17 solver and Python checks.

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
