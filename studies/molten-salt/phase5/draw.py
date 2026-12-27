"""Draw the two primary comparisons from cycles.csv using only Python."""
import csv
from pathlib import Path
from xml.sax.saxutils import escape
from argparse import ArgumentParser

HERE = Path(__file__).resolve().parent
COLORS = ['#007369','#b44822','#674e92']
LABELS = ['Adjusted charge','Fixed charge','Fixed charge, 1.5× wall loss']
CASES = ['recharge','reference','higher_loss']


def draw(folder):
    with (folder/'cycles.csv').open(newline='') as f:
        rows = list(csv.DictReader(f))
    data = [[r for r in rows if r['case']==name] for name in CASES]
    n = len(data[0])
    if n<2 or any([int(r['cycle']) for r in seq]!=list(range(1,n+1)) for seq in data):
        raise ValueError('Expected matching, ordered cycle histories')
    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="380" viewBox="0 0 960 380" role="img">',
           '<title>Effect of adjusting charge on the salt inventory and process heat</title>',
           '<desc>End-of-cycle salt temperature and heat qualifying at 278.25 °C under disturbed oil conditions.</desc>',
           '<rect width="960" height="380" rx="12" fill="#f5f8f7"/>',
           '<g font-family="system-ui,Arial,sans-serif" fill="#173345">']
    def label(x,y,text,size=14,weight=400,anchor='start'):
        out.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}">{escape(str(text))}</text>')
    for col,(key,title,bottom,top,step) in enumerate([
            ('end_C','Mean salt at cycle end (°C)',285,291,1),
            ('qualified_MJ_m','Qualifying heat (MJ/m)',4,12,2)]):
        left=62+col*468
        def x(i):
            return left+i*375/(n-1)
        def y(v):
            return 264-194*(v-bottom)/(top-bottom)
        label(left-30,36,title,19,700)
        for v in range(bottom,top+1,step):
            out.append(f'<path d="M{left} {y(v):.2f}h375" stroke="#d2dddb"/>')
            label(left-10,y(v)+5,v,anchor='end')
        for i in range(n):
            label(x(i),286,i+1,anchor='middle')
        label(left+187,308,'Cycle',14,600,'middle')
        for j,seq in enumerate(data):
            values=[float(r[key]) for r in seq]
            if min(values)<bottom or max(values)>top:
                raise ValueError('Adjust the chart range for these cases')
            points=' '.join(f'{x(i):.2f},{y(v):.2f}' for i,v in enumerate(values))
            pattern=['none','10 6','2 5'][j]
            out.append(f'<polyline points="{points}" fill="none" stroke="{COLORS[j]}" stroke-width="3.5" stroke-dasharray="{pattern}"/>')
            for i,v in enumerate(values):
                out.append(f'<circle cx="{x(i):.2f}" cy="{y(v):.2f}" r="{5-j}" fill="{COLORS[j]}"/>')
    for i,lx in enumerate([65,344,588]):
        out.append(f'<path d="M{lx} 346h27" stroke="{COLORS[i]}" stroke-width="4"/>')
        label(lx+35,351,LABELS[i],15,600)
    return '\n'.join(out+['</g></svg>',''])


if __name__=='__main__':
    parser=ArgumentParser(description=__doc__)
    parser.add_argument('--folder',type=Path,default=HERE/'results')
    folder=parser.parse_args().folder
    (folder/'summary.svg').write_text(draw(folder),encoding='utf8')
