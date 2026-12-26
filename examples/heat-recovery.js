// An educational heat-recovery study with constant, illustrative properties.
'use strict';
const {exchanger,storage} = require('..');
function study(hours) {
  const source = exchanger({
    hotInC:475, hotOutC:325, hotKgS:3, hotCp:1.6,
    coldInC:275, coldKgS:3.2, coldCp:1.5, uWm2K:600
  });
  // The cold stream is the medium moving from the cold tank to the hot tank.
  const stock = storage({
    loadKW:720, hours, efficiencyPct:90, cp:1.5, densityKgM3:1800,
    hotC:source.coldOutC, coldC:275
  });
  // An ideal charger stores 100% of exchanger duty with no standby losses.
  const chargeHours = stock.requiredMWh * 1000 / source.dutyKW;
  return {hours, chargeHours, ...source, ...stock};
}
if (require.main === module) {
  console.table([12,24,48,72].map(hours => {
    const {massT,volumeM3,requiredMWh,chargeHours} = study(hours);
    return {hours, massT, volumeM3: +volumeM3.toFixed(3), requiredMWh, chargeHours: +chargeHours.toFixed(3)};
  }));
}
module.exports = study;
