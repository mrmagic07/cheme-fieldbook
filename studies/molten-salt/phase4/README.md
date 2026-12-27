# Phase 4 · Natural circulation and discharge schedules

This release step reruns the three-dimensional air benchmark and salt tank calculations before adding the summary tables. All code uses C++17 and the Python standard library. The solver uses the shared constants in the [parent study](../README.md). The existing Node 22 and 24 jobs divide the calculation. The final release replaces the long check with short regression tests.

This is an independent computational extension of [Barreto et al. (2025)](https://doi.org/10.1016/j.est.2025.117782). The air cube uses [Leong et al. (1999)](https://doi.org/10.1016/S0017-9310%2898%2900299-3), and the wall-loss scenario uses a cooling rate from [Trevisan et al. (2025)](https://doi.org/10.1016/j.enconman.2025.120131). The salt tank has no direct experimental validation.
