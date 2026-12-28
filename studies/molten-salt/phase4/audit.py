"""Check raw balances, snapshots and five-second records before reporting results."""
from pathlib import Path
import argparse
import csv
from math import isfinite
from optimize import ROOT, BINS, SEC, C, RETURN, QUALIFY, TARGET, write_csv
from run3d import SETUPS

CAPACITY = 1.368 * (2240.-.827*295) * (1542.-.322*295)


def require(ok,label):
    if not ok:
        raise ValueError(label)


def records(path):
    with path.open(newline='') as f:
        for row in csv.DictReader(f):
            yield {k:v if k in ('policy','leg') else float(v) for k,v in row.items()}


def span(a,key):
    return max(r[key] for r in a) - min(r[key] for r in a)


def check_history(preset, data):
    policies = ['taper'] + SETUPS[preset][-1].split(',')
    require(len(data)==BINS*len(policies),preset+' history length')
    reports=[]
    for k,name in enumerate(policies):
        a=data[k*BINS:(k+1)*BINS]
        mode = 'D' if k else 'C'
        start = data[BINS-1]['mean_C'] if k else 290.
        stress = preset=='stress' and k>0
        supply = (269.8 if stress else RETURN) if k else 320.
        capacity = C * (1.03 if stress else 1.)
        sign = -1 if k else 1
        heat = 0.
        loss = 0.
        for i,r in enumerate(a,1):
            label = f'{preset} {name} {mode} row {i}'
            require(all(isfinite(v) for key,v in r.items() if key not in ('policy','leg')),label+' finite')
            require((r['policy'],r['leg'],r['t_s'])==(name,mode,i*SEC),label+' index')
            require(0<=r['actual_W_m']<=r['request_W_m']+1e-5<=30400.001,label+' bounds')
            require(abs((supply-r['oil_C'])*capacity-sign*r['actual_W_m'])<1e-4,label+' oil')
            heat+=r['actual_W_m']*SEC
            require(abs(heat-r['heat_MJ_m']*1e6)<.01,label+' heat integral')
            require(abs(r['error_J_m'])<.01 and r['peak_cfl']<.85 and r['max_div_s_inv']<1e-7
                    and r['flow_error_kg_s_m']<1e-7,label+' balances')
            inferred=sign*heat-CAPACITY*(r['mean_C']-start)
            if preset=='loss':
                require(inferred>loss,label+' cumulative loss')
                loss=inferred
            else:
                require(abs(inferred)<.01,label+' inventory')
        require(heat<=TARGET+.01 and (heat>=TARGET-.01 or a[-1]['limited_s']>0),name+' budget')
        window=a[48:144]
        reports.append(dict(case=preset,leg=mode,policy=name,heat_MJ_m=heat/1e6,
                            loss_MJ_m=loss/1e6,inventory_MJ_m=(sign*heat-loss)/1e6,
                            mean_end_C=a[-1]['mean_C'],limited_s=a[-1]['limited_s'],
                            salt_middle_span_K=span(window,'salt_out_C'),
                            oil_span_K=span(a,'oil_C'),max_oil_C=max(r['oil_C'] for r in a),
                            peak_flow_kg_s_m=max(r['flow_kg_s_m'] for r in a),
                            peak_depth_m_s=a[-1]['peak_depth_m_s'],
                            largest_depth_span_K=max(r['depth_span_K'] for r in a),
                            peak_cfl=a[-1]['peak_cfl'],max_div_s_inv=a[-1]['max_div_s_inv'],
                            max_abs_error_J_m=max(abs(r['error_J_m']) for r in a)))
    return reports


def credit(rows, threshold):
    eligible=[r for r in rows if r['leg']=='D' and r['oil_C']+1.e-9>=threshold]
    return SEC*len(eligible),SEC*sum(r['actual_W_m'] for r in eligible)/1e6


def check_fields(preset,points,reports):
    # Verify the two snapshots per leg have the expected closed, symmetric
    # extruded grid. Do not assume that adjacent depth planes are identical.
    shapes={}
    for row in points:
        tag=(row['leg'],row['policy'],int(row['t_s']))
        if tag not in shapes:
            shapes[tag]=[set(),set(),set(),0]
        shape=shapes[tag]
        for i,col in enumerate(('x_m','z_m','y_m')):
            shape[i].add(row[col])
        shape[3]+=1
        require(all(isfinite(row[key]) for key in ('u_m_s','v_m_s','w_m_s','salt_C')),preset+' field')
    require(set(shapes)=={(r['leg'],r['policy'],t) for r in reports for t in (480,960)},preset+' snapshot times')
    for x,z,y,n in shapes.values():
        require(len(x)*len(z)*len(y)==n and len(y)==SETUPS[preset][1],preset+' grid')
    return len(x),len(z),len(y)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input',type=Path,default=ROOT/'output')
    parser.add_argument('--output',type=Path,default=ROOT/'results')
    args=parser.parse_args()
    summary,loads,samples=[],[],[]
    for preset in SETUPS:
        if preset=='preview':
            continue
        data=list(records(args.input/(preset+'.csv')))
        reports=check_history(preset,data)
        shape=check_fields(preset,records(args.input/(preset+'_fields.csv')),reports)
        for r in reports:
            r.update(nx=shape[0],nz=shape[1],ny=shape[2],dt_s=SETUPS[preset][2],UA_W_K_m=SETUPS[preset][3])
        summary.extend(reports)
        for i,r in enumerate(reports[1:],1):
            a=data[i*BINS:(i+1)*BINS]
            for threshold in [277.,278.,QUALIFY,278.30,278.35,278.50,279.]:
                seconds,energy=credit(a,threshold)
                loads.append(dict(case=preset,policy=r['policy'],threshold_C=threshold,
                                  qualifying_s=seconds,qualifying_MJ_m=energy,
                                  inventory_drift_MJ_m=reports[0]['inventory_MJ_m']+r['inventory_MJ_m']))
            if preset in ('base','guard','stress'):
                for v in a[5::6]:
                    samples.append(dict(case=preset,policy=r['policy'],t_s=v['t_s'],oil_C=v['oil_C'],
                                        salt_out_C=v['salt_out_C'],actual_W_m=v['actual_W_m']))
    args.output.mkdir(parents=True,exist_ok=True)
    for name,table in [('tank',summary),('service',loads),('traces',samples)]:
        write_csv(args.output/(name+'.csv'),table)
    print(len(summary),'legs,',len(summary)*BINS,'bins,',len(loads),'service checks')


if __name__=='__main__':
    main()
