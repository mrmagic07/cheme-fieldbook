"""Build an offline HTML reader from audited histories, without web dependencies."""
import argparse
import json
from analyze_cycles import audit, read
from simulate import CASES, CYCLES, HERE
from optimize import BINS
from pathlib import Path

LABEL = {
    'insulated':'Insulated tank', 'reference':'Fixed charge', 'recharge':'Adjusted charge',
    'taper':'Linear discharge', 'nominal_oil':'Baseline oil', 'higher_loss':'Higher loss',
    'higher_loss_recharge':'Higher loss + adjustment', 'weak_bank':'Low conductance',
    'weak_bank_recharge':'Low conductance + adjustment', 'depth':'8 depth cells',
    'depth_recharge':'8 depth cells + adjustment',
}


def build(folder, names, cycles, target):
    data = {}
    for name in names:
        results,_ = audit(folder,name,cycles)
        raw = list(read(folder/(name+'.csv')))
        series = []
        for i,r in enumerate(results):
            bins = raw[2*BINS*i:2*BINS*(i+1)]
            series.append(dict(begin=r['start_C'],end=r['end_C'],qin=r['in_MJ_m'],
                               qout=r['out_MJ_m'],wall=r['wall_MJ_m'],change=r['delta_MJ_m'],
                               rms=r['field_rms_K'],boost=r['boost_W_m'],
                               temp=[round(v['mean_C'],6) for v in bins],
                               oil=[v['oil_C'] for v in bins[BINS:]],
                               power=[v['actual_W_m'] for v in bins[BINS:]]))
        data[name]=dict(label=LABEL[name],case=CASES[name]._asdict(),series=series)
    html = (HERE/'explorer.template').read_text(encoding='utf-8')
    target.write_text(html.replace('__DATA__',json.dumps(data,allow_nan=False,separators=(',',':'))),
                      encoding='utf-8')


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--input',type=Path,default=HERE/'output')
    p.add_argument('--output',type=Path,default=HERE/'output'/'explorer.html')
    args=p.parse_args()
    build(args.input,CASES,CYCLES,args.output)
