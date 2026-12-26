// One numerical core for the offline workbook, Node.js API and command line.
(function (root, factory) {
  'use strict';
  if (typeof module === 'object' && module.exports) module.exports = factory();
  else root.ChemE = factory();
})(globalThis, function () {
  'use strict';

  function check(condition, message) {
    if (!condition) throw new RangeError(message);
  }

  function validate(input, required, exceptions = []) {
    if (!input || typeof input !== 'object' || Array.isArray(input)) {
      throw new TypeError('Provide an object with named inputs.');
    }
    for (const key of Object.keys(input)) {
      if (!required.includes(key)) throw new TypeError('Unknown field ' + key + '.');
    }
    for (const key of required) {
      if (!Object.hasOwn(input, key) || !Number.isFinite(input[key])) {
        throw new TypeError('Enter a finite number for ' + key + '.');
      }
      if (!exceptions.includes(key)) check(input[key] > 0, key + ' must be positive.');
    }
  }

  function result(values, zeroAllowed = []) {
    for (const [name, value] of Object.entries(values)) {
      if (typeof value !== 'number') continue;
      check(Number.isFinite(value) && (zeroAllowed.includes(name) || value > 0),
        'Numerical range exceeded for ' + name + '. Check the input units and magnitudes.');
    }
    return values;
  }

  // Symmetric, including the removable singularity when both approaches match.
  function logMean(a, b) {
    const hi = Math.max(a, b), lo = Math.min(a, b);
    if (lo === hi) return hi;
    const gap = hi - lo;
    const denominator = gap < lo ? Math.log1p(gap / lo) : Math.log(hi) - Math.log(lo);
    return gap / denominator;
  }

  // Several floating-point products and divisions precede each limit test.
  // This tolerance is solely for roundoff, not a process design margin.
  const roundoff = scale => 8 * Number.EPSILON * scale;

  function exchanger(input) {
    const temperatures = ['hotInC', 'hotOutC', 'coldInC'];
    validate(input, [...temperatures, 'hotKgS', 'hotCp', 'coldKgS', 'coldCp', 'uWm2K'], temperatures);
    const {hotInC, hotOutC, coldInC, hotKgS, hotCp, coldKgS, coldCp, uWm2K} = input;
    check(temperatures.every(k => input[k] > -273.15), 'Temperatures must exceed absolute zero.');
    check(hotInC > hotOutC, 'Hot inlet must be warmer than hot outlet.');
    const dutyKW = hotKgS * hotCp * (hotInC - hotOutC);
    const coldRiseK = dutyKW / (coldKgS * coldCp);
    const coldOutC = coldInC + coldRiseK;
    const approach1K = hotInC - coldOutC;
    const approach2K = hotOutC - coldInC;
    check(approach2K > 0, 'Hot outlet must be warmer than cold inlet.');
    const scale = Math.max(Math.abs(hotInC), Math.abs(coldInC), coldRiseK);
    check(approach1K > roundoff(scale),
      'Cold outlet is too close to or above the hot inlet. Increase cold flow or reduce the duty.');
    check(coldOutC > coldInC, 'Cold temperature rise is too small to resolve.');
    const lmtdK = logMean(approach1K, approach2K);
    const areaM2 = 1000 * dutyKW / (uWm2K * lmtdK);
    return result({areaM2, dutyKW, coldOutC, lmtdK, approach1K, approach2K}, ['coldOutC']);
  }

  function storage(input) {
    const temperatures = ['hotC', 'coldC'];
    validate(input, ['loadKW', 'hours', 'efficiencyPct', 'cp', 'densityKgM3', ...temperatures], temperatures);
    const {loadKW, hours, efficiencyPct, cp, densityKgM3, hotC, coldC} = input;
    check(efficiencyPct <= 100, 'Discharge efficiency cannot exceed 100%.');
    check(coldC > -273.15 && hotC > coldC, 'Hot temperature must exceed cold temperature, both above absolute zero.');
    const deliveredMWh = loadKW * hours / 1000;
    const requiredMWh = deliveredMWh * 100 / efficiencyPct;
    const spanK = hotC - coldC;
    // 1 MWh = 3.6 million kJ. Inventory excludes tank heels and freeboard.
    const massT = requiredMWh * 3600 / (cp * spanK);
    const volumeM3 = massT * 1000 / densityKgM3;
    return result({massT, volumeM3, requiredMWh, deliveredMWh, spanK});
  }

  // Solve Colebrook in x = 1/sqrt(f). The residual is strictly increasing.
  function colebrook(re, relative) {
    const residual = x => x + 2 * Math.log10(relative / 3.7 + 2.51 * x / re);
    let low = 1, high = 32;
    check(residual(low) < 0 && residual(high) > 0, 'Unable to bracket the Colebrook root.');
    for (let i = 0; i < 60; i++) {
      const mid = (low + high) / 2;
      if (residual(mid) < 0) low = mid;
      else high = mid;
    }
    return 1 / ((low + high) / 2) ** 2;
  }

  function pipe(input) {
    validate(input, ['flowM3H', 'diameterMm', 'lengthM', 'densityKgM3', 'viscosityMPas', 'roughnessMm'],
      ['roughnessMm']);
    const {flowM3H, diameterMm, lengthM, densityKgM3, viscosityMPas, roughnessMm} = input;
    const relative = roughnessMm / diameterMm;
    check(relative >= 0 && relative <= 0.05, 'Roughness must be between 0 and 5% of inside diameter.');
    const diameterM = diameterMm / 1000;
    const velocityMS = flowM3H / (3600 * Math.PI * diameterM ** 2 / 4);
    const rawRe = densityKgM3 * velocityMS * diameterM / (viscosityMPas / 1000);
    const reynolds = [2300, 4000, 1e8].find(limit =>
      Math.abs(rawRe - limit) <= roundoff(limit)) ?? rawRe;
    check(reynolds <= 1e8, 'Reynolds number exceeds the model limit of 100 million.');
    const common = result({reynolds, velocityMS});
    if (reynolds >= 2300 && reynolds < 4000) {
      return {...common, regime: 'Transition', darcy: null, lossKPa: null, hydraulicW: null};
    }
    const laminar = reynolds < 2300;
    const darcy = laminar ? 64 / reynolds : colebrook(reynolds, relative);
    const lossKPa = darcy * (lengthM / diameterM) * densityKgM3 * velocityMS ** 2 / 2000;
    const hydraulicW = lossKPa * 1000 * flowM3H / 3600;
    return result({lossKPa, ...common, darcy, hydraulicW, regime: laminar ? 'Laminar' : 'Turbulent'});
  }

  function distillation(input) {
    validate(input, ['feedKmolH', 'zF', 'xD', 'xB'], ['xB']);
    const {feedKmolH, zF, xD, xB} = input;
    check(0 <= xB && xB < zF && zF < xD && xD <= 1,
      'Use mole fractions satisfying 0 ≤ xB < zF < xD ≤ 1.');
    const d = (zF - xB) / (xD - xB);
    const b = (xD - zF) / (xD - xB);
    const distillateKmolH = feedKmolH * d;
    const bottomsKmolH = feedKmolH * b;
    // Near complete recovery, subtract the smaller lost fraction. Near zero,
    // evaluate the recovered fraction directly to retain trace components.
    const lightLoss = b * (xB / zF);
    const heavyLoss = d * ((1 - xD) / (1 - zF));
    const recoveryPct = 100 * (lightLoss <= 0.5 ? 1 - lightLoss : (d * xD) / zF);
    const heavyRecoveryPct = 100 * (heavyLoss <= 0.5 ? 1 - heavyLoss : (b * (1 - xB)) / (1 - zF));
    return result({distillateKmolH, bottomsKmolH, recoveryPct, heavyRecoveryPct});
  }
  return Object.freeze({exchanger, storage, pipe, distillation});
});
