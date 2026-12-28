"""Audit all coupled runs and build the per-leg and cycle tables (standard library)."""
import argparse
import csv
import math
from pathlib import Path
from statistics import fmean
from run import CASES, ROOT

BUDGET = 17_977_344.0
CAPACITY = 1.368 * (2240 - .827 * 295) * (1542 - .322 * 295)
OIL_CAPACITY = 1.2 * 2200
PUMP_EFFICIENCY = .7


def read_csv(path):
    with path.open(newline='') as handle:
        return [{k: (v if k == 'mode' else float(v)) for k, v in row.items()}
                for row in csv.DictReader(handle)]


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def spread(rows, key):
    v = [r[key] for r in rows]
    return max(v) - min(v)


def rmse(rows):
    return math.sqrt(fmean((r['lift_K'] - 7) ** 2 for r in rows))


def summarize(name, rows):
    settings = CASES[name]
    modes = settings['modes']
    initial = 290 if modes[0] == 'C' else 300
    check(len(rows) == len(modes) * 192, f'{name} incomplete history')
    legs = []
    for leg, mode in enumerate(modes, 1):
        a = rows[192*(leg-1):192*leg]
        tag = f'{name} leg {leg}'
        sign = 1 if mode == 'C' else -1
        check([r['t_s'] for r in a] == list(range(5, 961, 5)), tag + ' times')
        check(all(r['mode'] == mode and r['leg'] == leg for r in a), tag + ' mode')
        used = 0.
        for r in a:
            check(all(math.isfinite(v) for k, v in r.items() if k != 'mode'), tag+' finite')
            check(-1e-8 <= r['actual_W_m'] <= r['requested_W_m']+1e-6 <= 30400.001, tag+' duty')
            check(0 <= r['gate'] <= 1.00000001, tag+' bypass')
            check(r['CFL'] <= .55 and r['div_s_inv'] < 1e-7 and
                  r['flow_error_kg_s_m'] < 1e-7, tag+' mass or stability')
            check(max(abs(r[x]) for x in ['energy_error_J_m','oil_error_J_m','hx_error_J_m']) < .01,
                  tag+' energy residual')
            used += r['actual_W_m'] * 5.
            check(abs(used-r['energy_J_m']) < .01, tag+' cumulative heat')
            check(abs(r['mean_C']-initial-sign*used/CAPACITY)<1e-6, tag+' inventory carryover')
            q = sign*(r['oil_in_C']-r['oil_out_C'])*OIL_CAPACITY
            check(abs(q-r['actual_W_m']) < 1e-4, tag+' oil temperature')
        initial = a[-1]['mean_C']
        check(used <= BUDGET+.01, tag+' exceeds available budget')
        check(used >= BUDGET-.01 or a[-1]['limited_s'] > 0, tag+' unreported shortfall')
        # Exactly 96 bins from (240,245] through (715,720].
        window = [r for r in a if 240 < r['t_s'] <= 720]
        end = a[-1]
        destruction = -end['salt_B_change_J_m'] - end['oil_B_change_J_m']
        check(destruction > -1, tag+' exergy sign')
        legs.append(dict(case=name, leg=leg, mode=mode, energy_MJ_m=used/1e6,
            shortfall_pct=max(0., 100*(1-used/BUDGET)), limited_s=end['limited_s'],
            mean_end_C=initial, salt_span_K=spread(window,'salt_out_C'),
            oil_span_K=spread(window,'oil_out_C'), lift_rmse_K=rmse(window),
            peak_flow_kg_s_m=max(r['flow_kg_s_m'] for r in a),
            avg_drag_Pa=fmean(r['drag_Pa'] for r in window),
            backflow_kg_m=sum(r['backflow_kg_m'] for r in a),
            oil_drop_Pa=end['oil_drop_Pa'],
            pump_Wh_m=end['oil_drop_Pa']*1.2/800/PUMP_EFFICIENCY*960/3600,
            salt_exergy_MJ_m=end['salt_B_change_J_m']/1e6,
            oil_exergy_MJ_m=end['oil_B_change_J_m']/1e6,
            thermal_destruction_MJ_m=destruction/1e6,
            max_residual_J_m=max(abs(r[k]) for r in a for k in
                                 ('energy_error_J_m','oil_error_J_m','hx_error_J_m')),
            CFL=end['CFL']))
    return legs


def cycles(legs):
    rows = []
    for a, b in zip(legs, legs[1:]):
        if a['mode'] != 'C' or b['mode'] != 'D':
            continue
        # A pair need not return to its original inventory. Report that drift explicitly.
        rows.append(dict(case=a['case'], cycle=int(b['leg']/2),
            charge_MJ_m=a['energy_MJ_m'], discharge_MJ_m=b['energy_MJ_m'],
            inventory_change_MJ_m=a['energy_MJ_m']-b['energy_MJ_m'],
            oil_exergy_in_MJ_m=-a['oil_exergy_MJ_m'],oil_exergy_out_MJ_m=b['oil_exergy_MJ_m'],
            inventory_exergy_change_MJ_m=a['salt_exergy_MJ_m']+b['salt_exergy_MJ_m'],
            outlet_inlet_exergy_ratio_pct=100*b['oil_exergy_MJ_m']/(-a['oil_exergy_MJ_m']),
            thermal_destruction_MJ_m=a['thermal_destruction_MJ_m']+b['thermal_destruction_MJ_m'],
            pump_Wh_m=a['pump_Wh_m']+b['pump_Wh_m']))
    return rows


def service(name, rows, thresholds=(276, 277, 278)):
    """Count qualifying bins across an uninterrupted discharge. No load model."""
    for leg in sorted({int(r['leg']) for r in rows if r['mode'] == 'D'}):
        data = [r for r in rows if r['leg'] == leg and r['mode'] == 'D']
        for threshold in thresholds:
            accepted = [r for r in data if r['oil_out_C'] >= threshold]
            credited = sum(r['actual_W_m']*5. for r in accepted)
            yield dict(case=name, leg=leg, min_oil_C=threshold, qualifying_s=5*len(accepted),
                       qualifying_MJ_m=credited/1e6, qualifying_pct_of_target=100*credited/BUDGET)


def write_table(path, rows):
    with path.open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=list(rows[0]), lineterminator='\n')
        writer.writeheader()
        for row in rows:
            writer.writerow({k: f'{v:.9g}' if isinstance(v,float) else v for k,v in row.items()})


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input', type=Path, default=ROOT/'runs')
    p.add_argument('--output', type=Path, default=ROOT/'results')
    args = p.parse_args()
    legs, pairs, compact, delivery = [], [], [], []
    for name in CASES:
        rows = read_csv(args.input / (name+'.csv'))
        summary = summarize(name, rows)
        legs.extend(summary)
        pairs.extend(cycles(summary))
        delivery.extend(service(name, rows))
        if name in ('constant','taper','feedback'):
            for r in rows:
                if r['t_s'] % 30 == 0:
                    keys = ('leg','mode','t_s','actual_W_m','flow_kg_s_m','salt_out_C',
                            'oil_out_C','lift_K','energy_J_m')
                    compact.append(dict(case=name, **{k:r[k] for k in keys}))
    args.output.mkdir(parents=True,exist_ok=True)
    write_table(args.output/'legs.csv', legs)
    write_table(args.output/'cycles.csv', pairs)
    write_table(args.output/'samples.csv', compact)
    write_table(args.output/'service.csv', delivery)
    print(f'Passed numerical checks for {len(CASES)} cases, {len(legs)} legs and {len(pairs)} pairs.')


if __name__ == '__main__':
    main()
