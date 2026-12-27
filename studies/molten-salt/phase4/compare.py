"""Draw the public comparison directly from the audited service table."""
import csv
from optimize import ROOT


def draw():
    with (ROOT/'results/service.csv').open(newline='') as f:
        data={(r['case'],r['policy']):float(r['qualifying_MJ_m'])
              for r in csv.DictReader(f) if float(r['threshold_C'])==278.25}
    parts=['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 930 395" role="img">',
           '<title>Heat delivered at or above 278.25 degrees Celsius per metre of tank depth</title>',
           '<desc>The nominal schedule delivers the most at baseline but none under stress. '
           'The guarded schedule delivers 11.781 MJ per metre in the stress case.</desc>',
           '<rect width="930" height="395" fill="#ffffff"/>',
           '<g font-family="DejaVu Sans,Arial,sans-serif" fill="#17384B">']
    def label(x,y,text,size=16,bold=400,align='start'):
        parts.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{bold}" '
                     f'text-anchor="{align}">{text}</text>')
    label(24,35,'Heat delivered at or above 278.25 °C',24,700)
    label(24,62,'Simulated 16-minute discharge   /   MJ per metre of tank depth',16)
    for i,(title,color) in enumerate([('Base oil conditions','#067975'),('Cooler inlet, higher capacity rate','#B54522')]):
        x=180+i*260
        parts.append(f'<rect x="{x}" y="84" width="21" height="14" fill="{color}"/>')
        label(x+31,97,title,15,650)
    for k in range(0,16,3):
        x=180+44*k
        parts.append(f'<path d="M{x} 118v222" fill="none" stroke="#CFDCE0"/>')
        label(x,364,k,15,400,'middle')
    for i,(name,key,base) in enumerate([('Taper','taper','base'),('Nominal','chosen','base'),
                                         ('Guarded','guarded','guard')]):
        y=128+75*i
        label(25,y+28,name,18,650)
        for j,(case,color) in enumerate([(base,'#067975'),('stress','#B54522')]):
            value=data[case,key]
            length=value*44
            top=y+j*24
            parts.append(f'<rect x="180" y="{top}" width="{length:.3f}" height="19" fill="{color}"/>')
            label(190+length,top+16,f'{value:.3f}',16,650)
    return '\n'.join(parts+['</g>','</svg>',''])


if __name__=='__main__':
    (ROOT/'results/comparison.svg').write_text(draw(),encoding='utf-8')
