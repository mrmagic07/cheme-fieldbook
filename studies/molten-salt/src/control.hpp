#pragma once
#include <algorithm>
#include <cmath>
#include <stdexcept>
#include <string>

// One metre normal to the simulated section. Thermal powers below are W/m.
// The reference schedules have equal integrals on [0,960] seconds.
namespace study {
constexpr double duration = 960., interval = 5., peak = 30400.;
constexpr double slope = .0304 * 800.;
constexpr double budget = duration * (peak - .5 * slope * duration);
constexpr double dead_K = 298.15;
constexpr double oil_flow = 1.2, oil_cp = 2200., oil_capacity = oil_flow * oil_cp;
constexpr double target_lift = 7.;
constexpr double drag = 1.e7;
constexpr double salt_density = 2240. - .827 * 295.;
constexpr double salt_cp = 1542. - .322 * 295.;
constexpr double salt_mu = 509.611;  // multiply by T_C^(-2.072) at reference

inline double conductance(double ua) {
    // A parallel oil bank in contact with small salt control volumes.
    return -oil_capacity * std::expm1(-ua / oil_capacity);
}

inline double thermal_exergy(double temperature_C) {
    const double k = temperature_C + 273.15;
    return k - dead_K - dead_K * std::log(k / dead_K);
}

// Header friction cost for an illustrative set of parallel oil tubes.
// The parallel bypass has the same resistance. No fitting or header losses.
inline double pressure_drop_pa() {
    constexpr double viscosity = .0018, density = 800., length = 8.;
    constexpr double diameter = .014, tubes = 12., pi = 3.141592653589793;
    double velocity = oil_flow / (density * tubes * pi * diameter * diameter / 4.);
    double re = density * velocity * diameter / viscosity;
    if (re < 4000 || re > 100000) throw std::runtime_error("Outside friction model");
    double f = .3164 / std::pow(re, .25);
    return f * length / diameter * density * velocity * velocity / 2.;
}

inline double request(const std::string &policy, double seconds, double used_J,
                      double measured_lift, double gain) {
    if (policy == "constant") return budget / duration;
    double predicted = peak - slope * (seconds + interval / 2.);
    if (policy == "taper") return predicted;
    if (policy != "feedback") throw std::invalid_argument("unknown control law");

    // Measured lift is from the preceding 5 s bin. Give the loop time to start.
    // Fade the feedback before closing the energy budget at the end of the leg.
    double left_s = duration - seconds;
    double left_J = std::max(0., budget - used_J);
    double nominal_left = left_s * (peak - .5 * slope * (seconds + duration));
    double command = predicted * left_J / nominal_left;
    double weight = std::clamp((seconds - 90.) / 60., 0., 1.)
                  * std::clamp((left_s - 120.) / 120., 0., 1.);
    if (std::isfinite(measured_lift))
        command += weight * gain * (target_lift - measured_lift);
    double hi = std::min(peak, left_J / interval);
    double lo = std::clamp((left_J - peak * (left_s - interval)) / interval, 0., hi);
    return std::clamp(command, lo, hi);
}
}
