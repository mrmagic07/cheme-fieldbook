"""Build a static SVG comparison from the two-cycle summary using only Python."""
import csv
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SERIES = [('constant', 'Constant', '#597386'), ('taper', 'Taper', '#087775'),
          ('feedback', 'Feedback', '#B8411E')]


def graphic(source):
    with source.open(newline='') as handle:
        rows = {(r['case'], int(r['leg'])): r for r in csv.DictReader(handle)}
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1000 410" role="img">',
           '<title>Outlet temperature spans during minutes 4 to 12 in the base cases</title>',
           '<desc>First charge feedback reduces salt variation and increases oil variation. '
           'On the second discharge the taper has the smallest salt span. '
           'The oil outlet is constant at fixed duty.</desc>',
           '<rect width="1000" height="410" fill="white"/>',
           '<g font-family="DejaVu Sans,Arial,sans-serif" fill="#17384B">']

    def label(x, y, value, size=15, weight=400, anchor='start'):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" font-weight="{weight}" '
                   f'text-anchor="{anchor}">{value}</text>')

    for i, (_, name, color) in enumerate(SERIES):
        x = 314 + i * 144
        svg.append(f'<rect x="{x}" y="18" width="16" height="16" fill="{color}"/>')
        label(x+24, 32, name, 16, 600)
    for i, (key, title, ymax) in enumerate([
            ('salt_span_K', 'Salt outlet span (K)', 3), ('oil_span_K', 'Oil outlet span (K)', 6)]):
        x0 = 50 + 495*i
        label(x0, 73, title, 21, 700)
        for j in range(4):
            y = 327 - 75*j
            label(x0-10, y+5, j*ymax//3, anchor='end')
            svg.append(f'<path d="M{x0} {y}h430" stroke="#CCD9DF"/>')
        for leg, tag in enumerate(['Charge 1', 'Disch. 1', 'Charge 2', 'Disch. 2'], 1):
            x = x0 + (leg-1)*108 + 53
            label(x, 352, tag, 15, 600, 'middle')
            for k, (name, _, color) in enumerate(SERIES):
                value = float(rows[name, leg][key])
                h = 225*value/ymax
                bx = x + (k-1)*25 - 10
                if h == 0:
                    label(bx+10, 321, '0', 14, 600, 'middle')
                else:
                    svg.append(f'<rect x="{bx}" y="{327-h:.2f}" width="20" '
                               f'height="{h:.2f}" fill="{color}"/>')
    label(500, 391, 'Simulated base cases  •  Maximum minus minimum of 5 s values, minutes 4–12 of each 16 min leg',
          15, 400, 'middle')
    return '\n'.join(svg + ['</g>', '</svg>', ''])


if __name__ == '__main__':
    (ROOT/'docs/outlets.svg').write_text(graphic(ROOT/'results/legs.csv'), encoding='utf-8')
