# Can a molten-salt tank keep delivering useful heat?

An eight-cycle extension of the [3D tank study](../phase4/README.md) compares a fixed charging schedule with one that compensates for previous losses. The same guarded discharge schedule is used for both. The load credits heat only while the five-second oil outlet temperature reaches **278.25 °C**. This illustrative cutoff never shuts off the discharge.

**Main result.** With the same disturbed oil supply and wall loss coefficient, adjusted charging uses an extra **12.707 MJ/m** over eight cycles. The load receives **0.347 MJ/m** more qualifying heat. Most of the additional charge restores the tank inventory. There is no demonstrated energy saving.

![Mean salt temperature at each cycle end and qualifying heat per discharge](results/summary.svg)

The qualifying heat curves overlap for the first five cycles. The higher-loss case starts losing service on cycle six, followed by the fixed reference on cycle eight.

| Disturbed oil, reference wall loss | Fixed charge | Adjusted charge |
|---|---:|---:|
| Mean salt temperature after cycle 8 | 286.805 °C | 290.000 °C |
| Total charge absorbed (MJ/m) | 143.809 | 156.515 |
| Total heat delivered to oil (MJ/m) | 143.816 | 143.819 |
| Heat lost to walls (MJ/m) | 12.618 | 12.696 |
| Change in stored heat (MJ/m) | −12.625 | +0.0002 |
| Total qualifying heat (MJ/m) | 93.901 | 94.248 |
| Qualifying time on discharge 8 | 495 s | 510 s |

All extensive values are per metre of depth. Multiply by 0.24 for this slab. Independent rounding can leave a small difference in the displayed balance. The full temperature field carries over between legs. Flow restarts from rest at each reversal. There are no idle periods. A nearly constant mean temperature alone cannot demonstrate periodic operation.

## When does the conclusion change?

- **Finer depth grid.** Doubling the number of cells through depth from four to eight reduces the eight-cycle increase in qualifying heat from 0.347 to 0.116 MJ/m. The adjusted tank mean finishes within 0.001 K of 290 °C on both grids. The estimated service gain is sensitive to the mesh.
- **More wall loss.** At 1.5 times the reference coefficient, adjusted charging supplies 94.248 MJ/m of qualifying heat versus 83.273 MJ/m for fixed charging. It absorbs an extra 19.046 MJ/m over the eight cycles.
- **Lower exchanger conductance.** Reducing UA to 900 W/(K m) prevents both charging strategies from delivering any qualifying heat at 278.25 °C. The adjusted tank finishes at 290.857 °C. The charge rule assumes the entire discharge budget will be used, which can leave excess inventory.
- **Stricter cutoff.** At 278.30 °C the disturbed guarded plan gets zero credit. The linear discharge still qualifies for 7.768 MJ/m in cycle eight. A 0.05 K change in the assumed threshold reverses this comparison.

## How to reproduce it

Run the following from this directory with Python 3.10+ and a C++17 compiler. Set `CXX` to a compatible compiler path if needed. On Windows use `python` instead of `python3`. All scripts use standard libraries.

**Short preview and tests**

```sh
python3 simulate.py
python3 -m unittest discover -s ../tests -p test_phase5.py -v
```

The preview uses two 30-second charge/discharge pairs under `output/preview`. The tests check that temperatures carry over, reconcile energy totals, compare with Phase 4 and verify the chart. The preview cannot be used to estimate long-term capacity.

**Full reconstruction**

```sh
python3 simulate.py all --jobs 2
python3 analyze_cycles.py
python3 draw.py
python3 explorer.py
```

The full run is CPU intensive. Use one job for a smaller machine. The first command writes separate five-second histories and inventory ledgers to `output`. The next two commands rebuild the tracked tables and chart. The last command makes an offline `output/explorer.html` with two selectable cases, cycle and temperature cutoff. Changing the cutoff only rescores the stored oil histories.

**Check two cases without overwriting the published tables**

```sh
python3 simulate.py reference recharge --output output/pair --jobs 2
python3 analyze_cycles.py reference recharge --input output/pair --output output/pair/check
```

For a shorter run add the same `--cycles` value to both commands. Each simulation replaces previous output with the same name. Keep the full matrix in its own directory.

## Inspect the evidence

- [Method, data definitions, limits and literature](method.md)
- [Eight-cycle totals by case](results/totals.csv)
- [Cycle heat balances, temperature fields and numerical checks](results/cycles.csv)
- [Nine cutoff choices for every discharge](results/thresholds.csv)
- [Case settings](simulate.py), [driver](cycles.cpp), [shared tank solver](../phase4/src/tank.hpp), [independent audit](analyze_cycles.py) and [regression tests](../tests/test_phase5.py)

These are independent simulations using an illustrative loss estimate and a coarse mesh. No experimental measurements from a matched salt tank establish their accuracy. The study is for research and teaching. The repository MIT license covers the original code and outputs.
