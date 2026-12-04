"""Draw reproducible SVG wireframes using only the preserved group CSV.

Run with the Codex bundled Python. Geometry is hand styled; data are not jittered.
Render the resulting SVGs with render_wireframes.cjs and sketch-fonts.conf.
"""
from pathlib import Path
import csv
import hashlib
import html
import json
import random

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT.parent / 'group-assignment-01/working/data/merged/co2_wdi_merged.csv'
OUT = ROOT / 'working/sketches'
OUT.mkdir(parents=True, exist_ok=True)
with SOURCE.open() as stream:
    ROWS = list(csv.DictReader(stream))
DATA = {(r['iso3'], int(r['year'])): r for r in ROWS}
START, END = 2000, 2021
YEARS = range(START, END + 1)
INK, MUTED, GRID = '#343b3e', '#687176', '#dce0dd'
BLUE, ORANGE = '#286ba3', '#bd6b28'
PAPER, TINT = '#fffdf8', '#edf3f7'
COLORS = {'EST': BLUE, 'POL': ORANGE}
NAMES = {'EST': 'Country A', 'POL': 'Country B'}
RNG = random.Random(1602)


def val(code, year, key):
    return float(DATA[code, year][key])


def change(code, key):
    a = val(code, START, key)
    if a <= 0:
        raise ValueError(f'Nonpositive baseline: {code} {key}')
    return 100 * (val(code, END, key) / a - 1)


def eligible(keys):
    return [c for c in sorted({r['iso3'] for r in ROWS})
            if all((c, y) in DATA and all(DATA[c, y][k] != '' for k in keys)
                   for y in (START, END))]


GROWTH = eligible(['gdp_real_usd2015', 'co2_mt'])
PEER = eligible(['gdp_pc_ppp_int2021', 'urban_population_pct', 'co2_pc_wdi_t'])
ACCOUNTING = eligible(['co2_mt', 'consumption_co2_mt'])
POINTS = [(c, change(c, 'gdp_real_usd2015'), change(c, 'co2_mt')) for c in GROWTH]
VISIBLE = [(c, x, y) for c, x, y in POINTS if -100 <= x <= 500 and -100 <= y <= 300]
PEERS = [c for c in PEER if c != 'EST'
         and abs(val(c, START, 'gdp_pc_ppp_int2021') / val('EST', START, 'gdp_pc_ppp_int2021') - 1) <= .2
         and abs(val(c, START, 'urban_population_pct') - val('EST', START, 'urban_population_pct')) <= 10]
assert len(ROWS) == 10874 and len(GROWTH) == 193
assert len(PEER) == 190 and len(ACCOUNTING) == 118
assert len(VISIBLE) == 173 and 'POL' in PEERS and len(PEERS) == 6
for c in ('EST', 'POL'):
    for y in YEARS:
        assert all(DATA[c, y][k] != '' for k in [
            'co2_mt', 'consumption_co2_mt', 'co2_pc_wdi_t',
            'gdp_pc_ppp_int2021', 'urban_population_pct'])


class Sheet:
    def __init__(self):
        self.parts = [f'<svg xmlns="http://www.w3.org/2000/svg" width="1600" height="1048" viewBox="0 0 1600 1048">',
                      '<title>Information visualization proposal wireframe</title>',
                      '<defs><marker id="arrow" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M1 1 L9 5 L1 9" fill="none" stroke="#687176" stroke-width="1.5"/></marker></defs>',
                      f'<rect width="1600" height="1048" fill="{PAPER}"/>']

    def add(self, s): self.parts.append(s)

    def text(self, x, y, text, size=20, color=INK, family='Chalkboard SE', anchor='start', **attrs):
        extra = ' '.join(f'{k.replace("_", "-")}="{html.escape(str(v), quote=True)}"' for k, v in attrs.items())
        self.add(f'<text x="{x}" y="{y}" font-family="{family}" font-size="{size}" fill="{color}" text-anchor="{anchor}" {extra}>{html.escape(str(text))}</text>')

    def lines(self, x, y, text_lines, size=20, color=INK, leading=29, **attrs):
        for i, t in enumerate(text_lines): self.text(x, y+i*leading, t, size, color, **attrs)

    def line(self, x1, y1, x2, y2, color=INK, width=1.5, dash=None, **attrs):
        extra = '' if dash is None else f' stroke-dasharray="{dash}"'
        extra += ''.join(f' {k.replace("_", "-")}="{v}"' for k, v in attrs.items())
        self.add(f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{color}" stroke-width="{width}" {extra}/>')

    def rect(self, x, y, w, h, fill='none', stroke=INK, width=1.4, rough=False):
        if not rough:
            self.add(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="3" fill="{fill}" stroke="{stroke}" stroke-width="{width}"/>')
            return
        j = lambda: RNG.uniform(-1.3, 1.3)
        path = f'M{x+j()} {y+j()} Q{x+w/2} {y-1.6} {x+w+j()} {y+j()} L{x+w+j()} {y+h+j()} Q{x+w/2} {y+h+1.5} {x+j()} {y+h+j()} Z'
        self.add(f'<path d="{path}" fill="{fill}" stroke="{stroke}" stroke-width="{width}" stroke-linejoin="round"/>')

    def circle(self, x, y, r, color, fill=None, width=1.5):
        self.add(f'<circle cx="{x:.3f}" cy="{y:.3f}" r="{r}" fill="{color if fill is None else fill}" stroke="{color}" stroke-width="{width}"/>')

    def path(self, points, color, width=2.5, dash=None):
        d = ' '.join(('M' if i == 0 else 'L') + f'{x:.3f},{y:.3f}' for i, (x, y) in enumerate(points))
        extra = '' if dash is None else f' stroke-dasharray="{dash}"'
        self.add(f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linejoin="round" stroke-linecap="round"{extra}/>')

    def button(self, x, y, w, label, active=False, h=42, color=INK, size=20):
        self.rect(x, y, w, h, TINT if active else PAPER, BLUE if active else MUTED, rough=True)
        self.text(x+w/2, y+h/2+7, label, size, color, anchor='middle')

    def save(self, name):
        (OUT / f'{name}.svg').write_text('\n'.join(self.parts) + '\n</svg>')


def header(s, active, number):
    s.rect(25, 22, 1550, 1000, PAPER, rough=True, width=2)
    s.text(58, 76, 'Comparing Economic Growth and Carbon Emissions', 35, family='Bradley Hand')
    for i, (label, x, w) in enumerate([('Growth overview', 58, 320), ('Compare peers', 392, 320), ('Emissions accounting', 726, 365)]):
        s.button(x, 136, w, label, active == i, h=48, size=23)
    s.line(58, 199, 1540, 199, GRID)
    for x, label, value, w in [(58,'Comparison period','2000  →  2021  ▾',250),
                              (333,'Region','All regions  ▾',245),
                              (603,'Focus economy','Country A  ▾',265)]:
        s.text(x, 226, label, 16, MUTED)
        s.rect(x, 237, w, 44, PAPER, rough=True)
        s.text(x+14, 267, value, 21)
    s.text(895, 226, 'Compare countries (up to 4)', 16, MUTED)
    s.button(895, 237, 135, 'Country A ×', color=BLUE, size=19, h=44)
    s.button(1045, 237, 135, 'Country B ×', color=ORANGE, size=19, h=44)
    s.button(1195, 237, 155, '+ Add country', size=18, h=44)
    s.button(1410, 237, 130, 'Reset', size=20, h=44)
    s.line(58, 300, 1540, 300, GRID)


def axes(s, x, y, w, h, xlim, ylim, xticks, yticks, yfmt=str, xfmt=str, labels=True):
    sx = lambda v: x + (v-xlim[0])/(xlim[1]-xlim[0])*w
    sy = lambda v: y+h - (v-ylim[0])/(ylim[1]-ylim[0])*h
    for v in yticks:
        s.line(x, sy(v), x+w, sy(v), GRID, 1)
        s.text(x-14, sy(v)+6, yfmt(v), 17, MUTED, anchor='end')
    for v in xticks:
        s.line(sx(v), y+h, sx(v), y+h+6, MUTED, 1)
        if labels: s.text(sx(v), y+h+28, xfmt(v), 17, MUTED, anchor='middle')
    s.line(x, y, x, y+h, INK, 1.6)
    s.line(x, y+h, x+w, y+h, INK, 1.6)
    return sx, sy


def overview():
    s = Sheet(); header(s, 0, 1)
    s.text(60, 344, 'Which economies grew while territorial CO₂ fell?', 29, family='Bradley Hand')
    s.text(60, 377, 'One point = one country', 20, MUTED)
    s.text(150, 423, 'Zoomed view', 17, MUTED)
    s.button(835, 394, 100, 'Zoom +', h=36, size=17)
    s.button(949, 394, 110, 'Full extent', h=36, size=17)
    x,y,w,h = 150, 470, 900, 440
    sx, sy = axes(s,x,y,w,h,(-100,500),(-100,300),[-100,0,250,500],[-100,0,150,300], lambda n:f'{n}%')
    s.add(f'<rect x="{sx(0)}" y="{sy(0)}" width="{sx(500)-sx(0)}" height="{sy(-100)-sy(0)}" fill="#e8f1eb" opacity=".8"/>')
    s.line(sx(0),y,sx(0),y+h,MUTED,1.4)
    s.line(x,sy(0),x+w,sy(0),MUTED,1.4)
    s.line(sx(-100),sy(-100),sx(300),sy(300),MUTED,1.4,'7 6')
    s.text(sx(300)+10,sy(300)+20,'Equal % change',16,MUTED)
    s.text(sx(255),sy(-79),'GDP up, total CO₂ down',19,'#516e5b')
    for c, a, b in VISIBLE:
        if c not in COLORS: s.circle(sx(a),sy(b),4,'#959e9f',width=.3)
    for c in ('EST','POL'):
        a,b = change(c,'gdp_real_usd2015'),change(c,'co2_mt')
        s.circle(sx(a),sy(b),9,COLORS[c],PAPER,2)
        s.circle(sx(a),sy(b),4,COLORS[c],width=.5)
        dx,dy = (22,30) if c=='EST' else (30,-22)
        s.line(sx(a)+7,sy(b),sx(a)+dx-5,sy(b)+dy-7,COLORS[c],1)
        s.text(sx(a)+dx,sy(b)+dy,NAMES[c],22,COLORS[c])
    s.text(x+w/2,974,'Change in real total GDP (%)',22,anchor='middle')
    s.text(58,700,'Change in territorial CO₂ (%)',22,transform='rotate(-90 58 700)',anchor='middle')
    s.line(1111,410,1111,982,GRID)
    s.text(1150,428,'Full-range overview',24,family='Bradley Hand')
    tx,ty,tw,th=1180,485,300,150
    fx=lambda v:tx+(v+100)/600*tw
    fy=lambda v:ty+th-(v+100)/2400*th
    s.line(tx,ty,tx,ty+th,MUTED,1);s.line(tx,ty+th,tx+tw,ty+th,MUTED,1)
    for c,a,b in POINTS: s.circle(fx(a),fy(b),2.1,COLORS.get(c,'#939c9e'),width=.2)
    s.rect(fx(-100),fy(300),tw,fy(-100)-fy(300),'none',BLUE,1.4)
    s.text(tx,ty+th+25,'Current zoom',16,BLUE)
    s.text(1150,730,'Selected: Country A',26,BLUE,family='Bradley Hand')
    s.text(1150,777,'Real GDP ↑',22,BLUE)
    s.text(1150,821,'Territorial CO₂ ↓',22,BLUE)
    s.button(1150,865,355,'Compare peers →',h=48,size=20)
    s.save('01-growth-overview')


def peers():
    s=Sheet();header(s,1,2)
    s.text(60,344,'How did similar economies develop?',30,family='Bradley Hand')
    s.line(430,405,430,990,GRID)
    s.text(65,427,'Find peers for Country A',26,family='Bradley Hand')
    s.text(65,468,'Starting conditions: 2000',19,MUTED)
    s.text(65,535,'Income range',22)
    s.line(70,575,390,575,MUTED,2);s.circle(200,575,7,BLUE,PAPER,2)
    s.text(65,650,'Urban share range',22)
    s.line(70,690,390,690,MUTED,2);s.circle(225,690,7,BLUE,PAPER,2)
    s.text(65,775,'Comparison country',20,MUTED)
    s.button(65,800,330,'✓ Country B  ▾',active=True,h=44,size=20,color=ORANGE)
    # Three distinct metric charts with exact annual values.
    panels=[('co2_pc_wdi_t','CO₂ per person','t / person',450,185,(0,16),[0,8,16],lambda v:str(v)),
            ('gdp_pc_ppp_int2021','Income per person','PPP · constant 2021 Intl $',710,105,(15000,50000),[20000,35000,50000],lambda v:f'{v/1000:g}k'),
            ('urban_population_pct','Urban population share','% of population',895,85,(55,75),[55,65,75],lambda v:str(v))]
    for key,title,unit,y,h,ylim,ticks,fmt in panels:
        s.text(480,y-39,title,24,family='Bradley Hand')
        s.text(1505,y-39,unit,17,MUTED,anchor='end')
        sx,sy=axes(s,540,y,850,h,(2000,2021),ylim,[2000,2010,2021],ticks,fmt,
                   labels=(key=='urban_population_pct'))
        for c in ('EST','POL'):
            pts=[(sx(t),sy(val(c,t,key))) for t in YEARS]
            s.path(pts,COLORS[c],2.7)
            s.circle(*pts[-1],3.7,COLORS[c],width=.5)
    s.line(1050,412,1090,412,BLUE,3);s.text(1100,419,'Country A',19,BLUE)
    s.line(1230,412,1270,412,ORANGE,3);s.text(1280,419,'Country B',19,ORANGE)
    s.save('02-compare-peers')


def accounting():
    s=Sheet();header(s,2,3)
    s.text(60,344,'Does the decline hold under consumption accounting?',29,family='Bradley Hand')
    s.text(60,377,'Country A',20,BLUE)
    x,y,w,h=150,465,865,440
    sx,sy=axes(s,x,y,w,h,(2000,2021),(0,25),[2000,2010,2021],[0,10,20])
    s.text(65,695,'Annual CO₂ (million tonnes)',22,transform='rotate(-90 65 695)',anchor='middle')
    s.text(x+w/2,967,'Year',22,anchor='middle')
    for key,dash in [('co2_mt',None),('consumption_co2_mt','9 7')]:
        pts=[(sx(t),sy(val('EST',t,key))) for t in YEARS]
        s.path(pts,BLUE,3,dash)
        s.circle(*pts[-1],4,BLUE,PAPER if dash else None,2)
    s.line(sx(2021),y,sx(2021),y+h,MUTED,1,'4 7')
    s.line(150,415,193,415,BLUE,3);s.text(205,422,'Territorial CO₂',20)
    s.line(620,415,663,415,BLUE,3,'9 7');s.text(675,422,'Consumption CO₂',20)
    s.line(1150,447,1150,983,GRID)
    s.text(1190,474,'Focus country',24,family='Bradley Hand')
    s.button(1190,496,310,'Country A  ▾',h=44,size=20)
    s.rect(1180,590,350,240,TINT,GRID)
    s.text(1200,630,'Hover details',24,family='Bradley Hand')
    for label, yy in [('Territorial CO₂',683),('Consumption CO₂',737),('Net imported CO₂',791)]:
        s.text(1200,yy,label,20)
        s.line(1450,yy,1505,yy,MUTED,1.3)
    s.save('03-emissions-accounting')


overview();peers();accounting()
summary={
    'source': str(Path('..') / SOURCE.relative_to(ROOT.parent)),
    'source_sha256': hashlib.sha256(SOURCE.read_bytes()).hexdigest(),
    'interval': [START,END], 'master_rows':len(ROWS),
    'growth_endpoint_economies':len(GROWTH), 'growth_zoom_visible':len(VISIBLE),
    'growth_zoom_outside':len(GROWTH)-len(VISIBLE), 'growth_zoom_bounds':[-100,500,-100,300],
    'peer_endpoint_economies':len(PEER), 'accounting_endpoint_economies':len(ACCOUNTING),
    'provisional_peer_bands':{'income_relative':.2,'urban_percentage_points':10},
    'other_eligible_peers':[DATA[c,START]['country'] for c in PEERS],
    'country_changes':{NAMES[c]:{k:change(c,k) for k in ['gdp_real_usd2015','co2_mt','co2_pc_wdi_t','consumption_co2_mt']} for c in ('EST','POL')},
    'anonymized_display_mapping':NAMES,
    'presentation':'Illustrative comparison with anonymized country labels. Exact readouts and explanatory notes removed; existing data coordinates retained. Values are not random or synthetic.',
    'rendering':'SVG geometry is deterministic. Only frame outlines are perturbed. Data coordinates are exact.',
}
(ROOT/'working/derived/wireframe-data-checks.json').write_text(json.dumps(summary,indent=2)+'\n')
print('Created 3 SVG wireframes and measured-data summary.')
