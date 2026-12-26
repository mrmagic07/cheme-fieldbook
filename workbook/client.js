'use strict';
const el = id => document.getElementById(id);
const hot = '#c94d29', cold = '#116dc0', teal = '#00776e', muted = '#506569';
const screens = {
  exchanger: {
    name: 'Heat exchanger', icon: 'M2 6h20L2 18h20M6 3v6m12 6v6',
    title: 'Counterflow heat exchanger',
    intro: 'Estimate heat duty, cold outlet temperature and the required surface area.',
    fields: [
      ['Hot stream', ['hotInC','Inlet temperature','°C'],['hotOutC','Outlet temperature','°C'],['hotKgS','Mass flow','kg/s'],['hotCp','Specific heat','kJ/kg·K']],
      ['Cold stream', ['coldInC','Inlet temperature','°C'],['coldKgS','Mass flow','kg/s'],['coldCp','Specific heat','kJ/kg·K'],['uWm2K','Overall U','W/m²·K']]
    ],
    results: {areaM2:['Required area','m²'],dutyKW:['Heat duty','kW'],coldOutC:['Cold outlet','°C'],lmtdK:['LMTD','K'],approach1K:['Hot inlet approach','K'],approach2K:['Hot outlet approach','K']},
    note: 'Both terminal temperature differences must stay positive. Try a cold flow of 3 kg/s to see the equal-difference limit.',
    formula: 'Q = ṁₕ cₚ,ₕ (Tₕ,in − Tₕ,out)<br>T꜀,out = T꜀,in + Q / (ṁ꜀ cₚ,꜀)<br>a = Tₕ,in − T꜀,out · b = Tₕ,out − T꜀,in<br>LMTD = (a − b) / ln(a / b), or a when a = b<br>A = 1000 Q / (U × LMTD) for Q in kW',
    limits: 'Ideal counterflow, steady single-phase streams, constant specific heats and U, no heat loss. The surface area assumes a correction factor of 1. Use a separate model for boiling, condensation or multipass exchangers.'
  },
  storage: {
    name: 'Thermal storage', icon:'M4 6a8 3 0 1 0 16 0 8 3 0 1 0-16 0v12a8 3 0 0 0 16 0V6M4 12a8 3 0 0 0 16 0',
    title: 'Sensible heat storage',
    intro: 'Size the active inventory needed to supply a constant thermal load.',
    fields: [
      ['Heat demand',['loadKW','Delivered load','kW'],['hours','Duration','h'],['efficiencyPct','Discharge efficiency','%']],
      ['Storage medium',['hotC','Hot temperature','°C'],['coldC','Cold temperature','°C'],['cp','Specific heat','kJ/kg·K'],['densityKgM3','Density','kg/m³']]
    ],
    results: {massT:['Active inventory','t'],volumeM3:['Active volume','m³'],requiredMWh:['Stored energy','MWh'],deliveredMWh:['Useful heat','MWh'],spanK:['Temperature span','K']},
    note: 'The example uses illustrative fluid properties. Enter your own values for the operating range. This case is independent of the heat exchanger example.',
    formula: 'Eᵤ = Load × hours / 1000 in MWh<br>Eₛ = Eᵤ / (efficiency % / 100)<br>m = 3600 Eₛ / [cₚ (Tₕ − T꜀)] in tonnes<br>V = 1000 m / ρ in m³',
    limits: 'Constant density and heat capacity. Discharge efficiency relates stored heat to delivered heat. The estimate excludes standby losses, charging performance, phase changes, tank heels, thermal expansion and freeboard. Check fluid limits separately.'
  },
  pipe: {
    name:'Pipe flow', icon:'M2 5h11a6 6 0 0 1 6 6v10m-6 0V12a1 1 0 0 0-1-1H2M5 3v10m6 5h10',
    title:'Straight-pipe pressure drop',
    intro:'Calculate flow regime, Darcy friction factor and hydraulic power.',
    fields: [
      ['Flow and geometry',['flowM3H','Volume flow','m³/h'],['diameterMm','Inside diameter','mm'],['lengthM','Pipe length','m'],['roughnessMm','Roughness','mm']],
      ['Fluid properties',['densityKgM3','Density','kg/m³'],['viscosityMPas','Dynamic viscosity','mPa·s']]
    ],
    results: {lossKPa:['Pressure drop','kPa'],reynolds:['Reynolds number',''],velocityMS:['Velocity','m/s'],regime:['Regime',''],darcy:['Darcy factor',''],hydraulicW:['Hydraulic power','W']},
    note:'Use absolute roughness in mm. Enter zero for an ideal smooth pipe. The Darcy factor is four times the Fanning factor.',
    formula:'v = 4q / (πD²) · Re = ρvD / μ<br>Laminar flow uses f = 64 / Re<br>Turbulent flow solves x = −2 log₁₀[ε/(3.7D) + 2.51x/Re], x = 1/√f<br>ΔP = f (L/D) ρv² / 2 in Pa · P = ΔP q in W',
    limits:'The model uses SI units internally. Steady, fully developed flow of an incompressible Newtonian fluid in a round pipe. Excludes fittings, elevation and pump efficiency. The workbook withholds predictions for 2300 ≤ Re < 4000. Model limits are Re ≤ 10⁸ and ε/D ≤ 0.05.'
  },
  distillation: {
    name:'Distillation', icon:'M8 6a4 4 0 0 1 8 0v12a4 4 0 0 1-8 0ZM8 8h8M8 12h8M8 16h8M2 11h6m8-6h6m-6 14h6',
    title:'Binary distillation balance',
    intro:'Find the product flow rates and recovery of each component.',
    fields: [
      ['Feed',['feedKmolH','Molar flow','kmol/h'],['zF','Light fraction, zF','']],
      ['Products · light mole fractions',['xD','Distillate, xD',''],['xB','Bottoms, xB','']]
    ],
    results:{distillateKmolH:['Distillate rate','kmol/h'],bottomsKmolH:['Bottoms','kmol/h'],recoveryPct:['Light recovery','%'],heavyRecoveryPct:['Heavy recovery','%']},
    note:'Use fractions from 0 to 1. For example, enter 0.40 for a feed containing 40 mol% of the lighter component.',
    formula:'Overall balance · F = D + B<br>Light balance · F zF = D xD + B xB<br>D = F (zF − xB) / (xD − xB)<br>Light recovery = 100 D xD / (F zF)<br>Heavy recovery = 100 B (1 − xB) / [F (1 − zF)]',
    limits:'Steady state with one feed, two nonzero products and no reaction or side draw. The light component is enriched overhead. These balances do not establish equilibrium feasibility, reflux, energy demand or the required number of stages.'
  }
};
const defaults = Object.fromEntries(examples.map(e => [e.model, e.input]));
const drafts = Object.fromEntries(examples.map(e => [e.model, {...e.input}]));
let active, report;
function fmt(x) {
  if (x === null) return '—';
  if (typeof x !== 'number') return x;
  if (Math.abs(x) >= 1e7 || (x && Math.abs(x) < 0.001)) return x.toExponential(3);
  return x.toLocaleString('en-US',{maximumSignificantDigits:6});
}
const tick = x => Math.abs(x) > 1e5 || (x !== 0 && Math.abs(x) < 0.01) ? x.toExponential(1) : +x.toPrecision(4);
function line(x1,y1,x2,y2,color,width=1) {
  return '<line x1="'+x1+'" y1="'+y1+'" x2="'+x2+'" y2="'+y2+'" stroke="'+color+'" stroke-width="'+width+'" stroke-linecap="round"/>';
}
function label(x,y,value,color=muted,anchor='middle') {
  return '<text x="'+x+'" y="'+y+'" fill="'+color+'" text-anchor="'+anchor+'">'+value+'</text>';
}
function endpoint(x,y,color) {
  return '<circle cx="'+x+'" cy="'+y+'" r="5" fill="'+color+'" stroke="white" stroke-width="2"/>';
}
function graph(tag, description, series, bottom, top, leftText, rightText) {
  let svg = '';
  for (let step=0;step<=4;step++) {
    const y = 174 - step * 38;
    svg += line(88,y,504,y,'#dae4e3') + label(76,y+5,tick(bottom+(top-bottom)*(step/4)),muted,'end');
  }
  for (const [,color,a,b] of series) {
    const y = v => 174 - (v-bottom)/(top-bottom) * 152;
    svg += line(88,y(a),504,y(b),color,3.5) + endpoint(88,y(a),color) + endpoint(504,y(b),color);
  }
  return plot(tag,description,series,svg+label(88,204,leftText,muted,'start')+label(504,204,rightText,muted,'end'));
}
function plot(tag,description,series,body) {
  return '<div class="plot-title"><h2>'+tag+'</h2><div class="legend">'+series.map(([name,color])=>'<span style="--color:'+color+'">'+name+'</span>').join('')+'</div></div>'+
    '<svg viewBox="0 0 530 220" role="img" aria-label="'+tag+'. '+description+'">'+body+'</svg><p class="caption">'+description+'</p>';
}
function visualize(i,r) {
  switch (active) {
    case 'exchanger':
      return graph('Temperature vs. heat transferred','The cold stream flows right to left. The minimum approach is '+fmt(Math.min(r.approach1K,r.approach2K))+' K.',
        [['Hot · °C',hot,i.hotInC,i.hotOutC],['Cold · °C',cold,r.coldOutC,i.coldInC]],
        i.coldInC,i.hotInC,'0 kW · hot inlet',tick(r.dutyKW)+' kW · hot outlet');
    case 'storage':
      return graph('Stored heat during discharge','After '+fmt(i.hours)+' h the active inventory has supplied '+fmt(r.deliveredMWh)+' MWh of useful heat.',
        [['Energy · MWh',teal,r.requiredMWh,0]],0,r.requiredMWh,'0 h',tick(i.hours)+' h');
    case 'pipe':
      return graph('Cumulative pressure loss','At fixed flow and diameter, doubling the length doubles the frictional pressure loss.',
        [['Loss · kPa',teal,0,r.lossKPa]],0,r.lossKPa,'0 m',tick(i.lengthM)+' m');
    case 'distillation': {
      let body='';
      [['Feed',i.feedKmolH,i.zF],['Distillate',r.distillateKmolH,i.xD],['Bottoms',r.bottomsKmolH,i.xB]].forEach(([name,rate,frac],idx)=>{
        const y = 10 + idx * 72;
        body += label(12,y+10,name,muted,'start') + label(517,y+10,tick(rate)+' kmol/h',muted,'end');
        const w = 505 * rate / i.feedKmolH;
        body += '<rect x="12" y="'+(y+22)+'" width="'+w+'" height="22" fill="'+cold+'"/><rect x="12" y="'+(y+22)+'" width="'+(w*frac)+'" height="22" fill="'+hot+'"/>';
      });
      return plot('Component flows','Bar length shows molar flow. The two product streams add up to the feed.',[['Light',hot],['Heavy',cold]],body);
    }
  }
}
function display(model) {
  active = model;
  const screen = screens[active];
  for (const b of el('tabs').children) b.setAttribute('aria-pressed',String(b.dataset.model === active));
  el('title').textContent = screen.title;
  el('intro').textContent = screen.intro;
  el('inputs').innerHTML = screen.fields.map(([group,...fields])=>
    '<fieldset><legend>'+group+'</legend><div class="fields">'+fields.map(([key,title,unit])=>
      '<label>'+title+'<span class="field"><input type="number" step="any" name="'+key+'" required aria-label="'+group+' · '+title+' '+unit+'">'+unit+'</span></label>'
    ).join('')+'</div></fieldset>'
  ).join('');
  for (const field of el('inputs').elements) if (field.name) field.value = drafts[active][field.name];
  el('inputnote').textContent=screen.note;
  el('method').innerHTML='<div>'+screen.formula+'</div><p>'+screen.limits+'</p>';
  calculate();
}
function calculate() {
  const screen = screens[active], input = {};
  let missing;
  for (const field of el('inputs').elements) if (field.name) {
    drafts[active][field.name] = field.value;
    if (!Number.isFinite(field.valueAsNumber)) missing ??= field;
    input[field.name] = field.valueAsNumber;
  }
  report=null;
  el('live').replaceChildren();
  el('plot').hidden=true;
  el('alert').hidden=true;
  el('export').disabled=true;
  try {
    if (missing) throw new Error('Enter a value for '+missing.getAttribute('aria-label')+'.');
    const output = ChemE[active](input);
    const transition = output.regime === 'Transition';
    const metrics = Object.entries(screen.results).map(([key,[title,unit]])=>{
      const value = output[key];
      return '<div class="metric"><span>'+title+'</span><b>'+fmt(value)+'</b><small>'+(value===null?'':unit)+'</small></div>';
    });
    el('live').innerHTML=metrics.join('');
    if (transition) {
      el('alert').textContent = 'Transitional flow. Friction factor, pressure drop and hydraulic power are uncertain for 2300 ≤ Re < 4000.';
      el('alert').hidden = false;
    } else {
      el('plot').innerHTML = visualize(input,output);
      el('plot').hidden = false;
    }
    report = {input,output};
    el('export').disabled=false;
  } catch (error) {
    let message=error.message;
    for (const [group,...fields] of screen.fields) for (const [key,label] of fields) {
      if (message.startsWith(key+' ')) message=group+' · '+label+message.slice(key.length);
    }
    el('alert').textContent=message;
    el('alert').hidden=false;
  }
}
function exportCsv() {
  if (!report) return;
  const screen=screens[active];
  const rows=[['model','section','key','quantity','value','unit']];
  for (const [group,...fields] of screen.fields) {
    for (const [key,name,unit] of fields) rows.push([active,'input',key,group+' / '+name,report.input[key],unit]);
  }
  for (const [key,[name,unit]] of Object.entries(screen.results)) {
    rows.push([active,'output',key,name,report.output[key] ?? 'Unavailable in transition',unit]);
  }
  const csv=rows.map(row=>row.map(cell=>'"'+String(cell).replaceAll('"','""')+'"').join(',')).join('\r\n');
  const url=URL.createObjectURL(new Blob(['\uFEFF'+csv+'\r\n'],{type:'text/csv;charset=utf-8'}));
  const a=document.createElement('a');
  a.href=url;
  a.download='cheme-'+active+'.csv';
  a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1500);
}
for (const [id,screen] of Object.entries(screens)) {
  const button = document.createElement('button');
  button.dataset.model = id;
  button.innerHTML='<svg viewBox="0 0 24 24" aria-hidden="true"><path d="'+screen.icon+'"/></svg>'+screen.name;
  button.addEventListener('click',()=>display(id));
  el('tabs').append(button);
}
el('inputs').addEventListener('input',calculate);
el('inputs').addEventListener('submit',event=>event.preventDefault());
el('reset').addEventListener('click',()=>{drafts[active]={...defaults[active]}; display(active);});
el('export').addEventListener('click',exportCsv);
display('exchanger');
