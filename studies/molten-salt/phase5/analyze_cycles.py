"""Independently integrate every bin and reconcile the two energy records."""
import argparse
import csv
import math
from pathlib import Path

from simulate import CASES, CYCLES, HERE, PLAN
from optimize import BINS, C, QUALIFY, SEC, TARGET, write_csv

CAP = 1.368*(2240.-.827*295.)*(1542.-.322*295.)  # J/(m K)
CUTS = (277., 278., 278.20, 278.25, 278.29, 278.30, 278.35, 278.5, 279.)
DURATION = BINS*SEC


def check(condition, label):
    if not condition:
        raise ValueError(label)


def read(path):
    with path.open(newline='') as fp:
        for n,r in enumerate(csv.DictReader(fp),2):
            check(None not in r and None not in r.values(),f'{path.name} malformed row {n}')
            values = {k:v if k in ('leg','policy') else float(v) for k,v in r.items()}
            for k,v in values.items():
                if k not in ('leg','policy'):
                    if k in ('salt_in_C','salt_out_C') and math.isnan(v) and values['flow_kg_s_m']<=1e-8:
                        continue
                    check(math.isfinite(v),f'{path.name} nonfinite {k} row {n}')
            yield values


def credit(discharge, cutoff):
    # Count full enthalpy rise of accepted intervals, never the excess alone.
    accepted = [r['actual_W_m'] for r in discharge if r['oil_C']>=cutoff-1e-9]
    return len(accepted)*SEC,math.fsum(accepted)*SEC/1e6


def check_leg(name, case, rows, charge, start, end, total, loss, boost):
    label = name+(' C' if charge else ' D')
    policy = 'taper' if charge else case.policy
    stress = not charge and case.stress
    supply = 320. if charge else (269.8 if stress else 270.)
    capacity = C*(1.03 if stress else 1.)
    sign = 1 if charge else -1
    plan = PLAN.powers()
    heat = 0.
    lost = 0.
    limited = 0.
    for i,r in enumerate(rows):
        msg = f'{label} bin {i+1}'
        check((r['leg'],r['policy'],r['t_s'])==('C' if charge else 'D',policy,(i+1)*SEC),msg+' order')
        taper = 30400.-24.32*SEC*(i+.5)
        request = min(30400.,taper+boost) if charge else (taper if policy=='taper' else plan[i])
        actual = r['actual_W_m']
        check(abs(request-r['request_W_m'])<1e-5 and 0.<=actual<=request+1e-5,msg+' duty')
        check(abs(sign*(supply-r['oil_C'])*capacity-actual)<1e-5,msg+' oil enthalpy')
        heat += actual*SEC
        check(abs(heat-r['heat_MJ_m']*1e6)<.001,msg+' integral')
        dt_limited = r['limited_s']-limited
        check(-1e-6<=dt_limited<=SEC+1e-6 and (actual>=request-1e-5 or dt_limited>0.),msg+' limitation')
        limited = r['limited_s']
        check(0<=r['peak_cfl']<.85 and 0<=r['max_div_s_inv']<1e-7 and
              0<=r['flow_error_kg_s_m']<1e-7 and abs(r['error_J_m'])<.01,msg+' numerical checks')
        check(r['min_C']<=r['mean_C']<=r['max_C'],msg+' temperature order')
        inferred = sign*heat-CAP*(r['mean_C']-start)
        check(inferred>lost if case.wall else abs(inferred)<.01,msg+' loss')
        lost = inferred
    check(abs(rows[-1]['mean_C']-end)<1e-8 and abs(heat-total)<.001 and abs(lost-loss)<.01,
          label+' independent ledger')
    return heat


def audit(folder, name, cycles):
    case = CASES[name]
    trace = list(read(folder/(name+'.csv')))
    book = list(read(folder/(name+'_inventory.csv')))
    check(len(trace)==cycles*BINS*2 and len(book)==cycles and cycles>0,name+' incomplete history')
    start,wall,short = 290.,0.,0.
    results,scores = [],[]
    for i,b in enumerate(book):
        tag = f'{name} cycle {i+1}'
        check(b['cycle']==i+1 and abs(start-b['start_C'])<1e-8,tag+' continuity')
        boost = min(3500.,max(0.,((290.-start)*CAP+wall+short)/DURATION)) if case.control else 0.
        check(abs(boost-b['boost_W_m'])<1e-5,tag+' past-only control')
        charge = trace[2*i*BINS:(2*i+1)*BINS]
        discharge = trace[(2*i+1)*BINS:(2*i+2)*BINS]
        end = b['end_C']
        qin = check_leg(tag,case,charge,True,start,b['charged_C'],b['absorbed_J_m'],b['wall_C_J_m'],boost)
        qout = check_leg(tag,case,discharge,False,b['charged_C'],end,b['delivered_J_m'],b['wall_D_J_m'],0.)
        wall = b['wall_C_J_m']+b['wall_D_J_m']
        short = max(0.,TARGET+boost*DURATION-qin)
        residual = qin-qout-wall-CAP*(end-start)
        check(abs(residual)<.02,tag+' full cycle closure')
        check(abs(end-start)<=b['field_rms_change_K']+1e-8<=b['field_max_change_K']+2e-8,tag+' field norms')
        sec,mj = credit(discharge,QUALIFY)
        for cutoff in CUTS:
            duration,service = credit(discharge,cutoff)
            scores.append(dict(case=name,cycle=i+1,threshold_C=cutoff,qualified_s=duration,
                               qualified_MJ_m=service))
        temps = [r['oil_C'] for r in discharge]
        results.append(dict(case=name,cycle=i+1,start_C=start,hot_C=b['charged_C'],end_C=end,
                            boost_W_m=boost,in_MJ_m=qin/1e6,out_MJ_m=qout/1e6,wall_MJ_m=wall/1e6,
                            delta_MJ_m=CAP*(end-start)/1e6,closure_J_m=residual,
                            qualified_s=sec,qualified_MJ_m=mj,peak_oil_C=max(temps),
                            oil_range_K=max(temps)-min(temps),charge_limited_s=charge[-1]['limited_s'],
                            discharge_limited_s=discharge[-1]['limited_s'],
                            field_rms_K=b['field_rms_change_K'],field_max_K=b['field_max_change_K'],
                            top_minus_bottom_K=b['mean_top_C']-b['mean_bottom_C'],
                            min_salt_C=min(r['min_C'] for r in charge+discharge),
                            peak_cfl=max(r['peak_cfl'] for r in charge+discharge),
                            max_div_s_inv=max(r['max_div_s_inv'] for r in charge+discharge),
                            peak_abs_leg_residual_J_m=max(abs(r['error_J_m']) for r in charge+discharge)))
        start = end
    return results,scores


def summarize(rows):
    last = rows[-1]
    def total(key):
        return math.fsum(r[key] for r in rows)
    return dict(case=last['case'],cycles=len(rows),end_C=last['end_C'],
                net_K=last['end_C']-290.,qin_MJ_m=total('in_MJ_m'),qout_MJ_m=total('out_MJ_m'),
                loss_MJ_m=total('wall_MJ_m'),storage_MJ_m=total('delta_MJ_m'),
                qualified_MJ_m=total('qualified_MJ_m'),last_qualified_MJ_m=last['qualified_MJ_m'],
                last_rms_K=last['field_rms_K'],last_end_change_K=last['end_C']-last['start_C'],
                max_abs_closure_J_m=max(abs(r['closure_J_m']) for r in rows))


def analyze(folder, output, names, count):
    all_rows,all_scores,totals = [],[],[]
    for name in names:
        rows,scores = audit(folder,name,count)
        totals.append(summarize(rows))
        all_rows.extend(rows)
        all_scores.extend(scores)
    output.mkdir(parents=True,exist_ok=True)
    for stem,table in [('cycles',all_rows),('thresholds',all_scores),('totals',totals)]:
        write_csv(output/(stem+'.csv'),table)
    print(len(all_rows),'cycles,',len(all_rows)*2*BINS,'bins,',len(all_scores),'cutoff checks')
    return totals


if __name__=='__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('cases',nargs='*')
    parser.add_argument('--input',type=Path,default=HERE/'output')
    parser.add_argument('--output',type=Path,default=HERE/'results')
    parser.add_argument('--cycles',type=int,default=CYCLES)
    args = parser.parse_args()
    if set(args.cases)-CASES.keys() or len(set(args.cases))!=len(args.cases):
        parser.error('Choose distinct cases from '+', '.join(CASES))
    analyze(args.input,args.output,args.cases or list(CASES),args.cycles)
