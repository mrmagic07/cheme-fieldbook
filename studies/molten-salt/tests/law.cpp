#include "../src/control.hpp"
#include <cassert>
#include <limits>
using namespace study;

int main() {
    assert(conductance(0) == 0);
    assert(conductance(2500) < oil_capacity);
    assert(conductance(2500) > conductance(900));
    assert(std::abs(thermal_exergy(25)) < 1.e-8);
    assert(pressure_drop_pa() > 5600 && pressure_drop_pa() < 5700);
    for (const char *policy : {"constant","taper","feedback"}) {
        for (double lift : {-10., 4., 7., 11., 35.}) {
            double used = 0;
            for (int t = 0; t < duration; t += 5) {
                const double p = request(policy, t, used, lift, 1200);
                assert(p >= 0 && p <= peak);
                used += p*interval;
            }
            assert(std::abs(used-budget) < .001);
        }
    }
    // A physically limited bank may never be able to recover its shortfall.
    assert(request("feedback",955,0,7,1200) == peak);
    assert(request("feedback",955,budget,7,1200) == 0);
    assert(request("feedback",480,1.e7,4.,1200) > request("feedback",480,1.e7,9.,1200));
    assert(std::isfinite(request("feedback",200,2.e6,NAN,1200)));
}
