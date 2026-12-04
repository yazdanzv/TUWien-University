"""Build the G2 proposal from a preserved copy of the G1 DOCX package.

Run with the bundled Codex Python. Only approved OOXML parts are replaced;
source data and previous reports remain read-only.
"""
from __future__ import annotations

import csv
import hashlib
import json
import shutil
from copy import deepcopy
from datetime import datetime, timezone
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED

from docx import Document
from docx.enum.section import WD_SECTION_START, WD_ORIENT
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor
from lxml import etree
from report_typography import italicize_special_names, link_numbered_references

ROOT = Path(__file__).resolve().parents[2]
G1 = ROOT.parent / 'group-assignment-01'
QA = ROOT / 'working/report-qa'
OUT = ROOT / 'output/report'
SOURCE = G1 / 'output/report/group-assignment-01-report.docx'
DATA = G1 / 'working/data/merged/co2_wdi_merged.csv'
EXPECTED_SOURCE = '4df4d6323944f80bd80cfb620e20e66bb1149f814b3f2a9c7abf5a9548e17d58'
EXPECTED_DATA = 'edd26830b1d73001a9c3403feafcf4662aae51fe2c827e86083ff27dee303af8'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


assert sha(SOURCE) == EXPECTED_SOURCE
assert sha(DATA) == EXPECTED_DATA
assert (ROOT / 'working/artifact.md').exists()
OUT.mkdir(parents=True, exist_ok=True)
QA.mkdir(parents=True, exist_ok=True)
shutil.copy2(SOURCE, QA / 'reference-copy.docx')
doc = Document(QA / 'reference-copy.docx')
source_body = deepcopy(doc.element.body)
source_table = deepcopy(doc.tables[0]._tbl)
sect = deepcopy(doc.sections[0]._sectPr)
for child in list(doc.element.body):
    doc.element.body.remove(child)
doc.element.body.append(sect)

# Retain the source style system. Match the saved G1 PDF's black palette.
for name in ['Title', 'Subtitle', 'Heading 1', 'Heading 2', 'Heading 3',
             'Title Char', 'Subtitle Char', 'Heading 1 Char',
             'Heading 2 Char', 'Heading 3 Char', 'Caption']:
    if name in doc.styles:
        style = doc.styles[name]
        style.font.color.rgb = RGBColor(0, 0, 0)
        for color in style.element.xpath('./w:rPr/w:color'):
            for attr in ['themeColor', 'themeTint', 'themeShade']:
                color.attrib.pop(qn('w:' + attr), None)


def para(text='', style=None, *, before=None, after=None, keep=False, size=None):
    p = doc.add_paragraph(text, style)
    p.paragraph_format.widow_control = True
    if text and style is None:
        # Word's Justify Low is lowKashida in OOXML. Leave tables, headings,
        # captions, figure paragraphs, and URLs in their existing alignment.
        p.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY_LOW
        p.paragraph_format.line_spacing = 259 / 240
        p.paragraph_format.space_before = Pt(0)
        p.paragraph_format.space_after = Pt(6)
        p.paragraph_format.first_line_indent = Pt(0)
    if before is not None:
        p.paragraph_format.space_before = Pt(before)
    if after is not None:
        p.paragraph_format.space_after = Pt(after)
    if keep:
        p.paragraph_format.keep_with_next = True
    if size:
        for run in p.runs:
            run.font.size = Pt(size)
        if not text:
            p.paragraph_format.line_spacing = Pt(size)
    return p


def h(text, level=1, newpage=False):
    p = para(text, f'Heading {level}')
    if newpage:
        p.paragraph_format.page_break_before = True
    return p


def table(headers, rows, widths, centered=()):
    """Clone G1 cell treatment, with widths constrained to the content area."""
    t = doc.add_table(rows=1, cols=len(headers))
    t.alignment = WD_TABLE_ALIGNMENT.LEFT
    t.autofit = False
    for c, width in zip(t.columns, widths):
        c.width = Inches(width)
    for values in rows:
        t.add_row()
    source_cells = source_table.xpath('./w:tr[1]/w:tc')
    for i, (row, values) in enumerate(zip(t.rows, [headers] + rows)):
        trpr = row._tr.get_or_add_trPr()
        trpr.append(OxmlElement('w:cantSplit'))
        if i == 0:
            trpr.append(OxmlElement('w:tblHeader'))
        for j, (cell, text, width) in enumerate(zip(row.cells, values, widths)):
            pr = cell._tc.get_or_add_tcPr()
            # Source table's cell formatting is reused, changing just size/palette.
            for old in list(pr):
                pr.remove(old)
            for child in source_cells[min(j, 1)].get_or_add_tcPr():
                pr.append(deepcopy(child))
            pr.find(qn('w:tcW')).set(qn('w:w'), str(round(width * 1440)))
            pr.find(qn('w:shd')).set(qn('w:fill'),
                'E7E6E6' if i == 0 else ('F5F5F5' if i % 2 == 0 else 'FFFFFF'))
            cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            p = cell.paragraphs[0]
            p.text = text
            p.paragraph_format.space_after = Pt(0)
            p.paragraph_format.line_spacing = 1.05
            p.paragraph_format.keep_with_next = i == 0
            p.alignment = WD_ALIGN_PARAGRAPH.CENTER if j in centered else WD_ALIGN_PARAGRAPH.LEFT
            for run in p.runs:
                run.font.name = 'Arial'
                run.font.size = Pt(9.5)
                run.font.bold = i == 0
                run.font.color.rgb = RGBColor(0, 0, 0)
    # Explicit table width prevents renderer-specific expansion.
    tw = t._tbl.tblPr.find(qn('w:tblW'))
    tw.set(qn('w:type'), 'dxa')
    tw.set(qn('w:w'), str(round(sum(widths) * 1440)))
    para('', after=5, size=1)
    return t


def hyperlink(p, url):
    rid = p.part.relate_to(url,
        'http://schemas.openxmlformats.org/officeDocument/2006/relationships/hyperlink',
        is_external=True)
    link = OxmlElement('w:hyperlink')
    link.set(qn('r:id'), rid)
    run = OxmlElement('w:r')
    rp = OxmlElement('w:rPr')
    color = OxmlElement('w:color'); color.set(qn('w:val'), '000000'); rp.append(color)
    font = OxmlElement('w:sz'); font.set(qn('w:val'), '20'); rp.append(font)
    run.append(rp)
    txt = OxmlElement('w:t'); txt.text = url; run.append(txt)
    link.append(run); p._p.append(link)


def new_section(landscape):
    s = doc.add_section(WD_SECTION_START.NEW_PAGE)
    s.orientation = WD_ORIENT.LANDSCAPE if landscape else WD_ORIENT.PORTRAIT
    s.page_width = Inches(11 if landscape else 8.5)
    s.page_height = Inches(8.5 if landscape else 11)
    s.top_margin = s.bottom_margin = Inches(.75)
    s.left_margin = s.right_margin = Inches(.85)
    s.header_distance = Inches(.5)
    s.footer_distance = Inches(.3)
    return s


# Recalculate all narrative examples and core sample sizes from the frozen data.
with DATA.open(newline='') as f:
    reader = csv.DictReader(f)
    fields = reader.fieldnames
    records = list(reader)
by_key = {(r['iso3'], int(r['year'])): r for r in records}
assert len(by_key) == len(records) == 10874 and len(fields) == 26
assert len({r['iso3'] for r in records}) == 202
assert len({r['region_wdi'].strip() for r in records}) == 7


def num(code, year, field):
    value = by_key.get((code, year), {}).get(field, '')
    return float(value) if value != '' else None


def change(code, field):
    start, end = num(code, 2000, field), num(code, 2021, field)
    assert start is not None and end is not None and start > 0
    return 100 * (end / start - 1)


def eligible(measures, annual=False):
    years = range(2000, 2022) if annual else [2000, 2021]
    return {code for code in {r['iso3'] for r in records}
            if all(num(code, y, field) is not None for y in years for field in measures)}


growth = ['gdp_real_usd2015', 'co2_mt']
peers = ['gdp_pc_ppp_int2021', 'urban_population_pct', 'co2_pc_wdi_t']
accounting = ['co2_mt', 'consumption_co2_mt']
assert [len(eligible(m)) for m in [growth, peers, accounting]] == [193, 190, 118]
assert [len(eligible(m, True)) for m in [growth, peers, accounting]] == [193, 190, 117]
assert len(eligible(list(set(growth + peers + accounting)))) == 117
checks = {'source_sha256': sha(DATA), 'master_rows': len(records), 'columns': len(fields),
          'coverage': {name: {'endpoints': len(eligible(m)), 'annual': len(eligible(m, True))}
                       for name, m in [('growth', growth), ('peers', peers), ('accounting', accounting)]},
          'scenario': {code: {f: change(code, f) for f in growth + ['co2_pc_wdi_t', 'consumption_co2_mt']}
                       for code in ['EST', 'POL']}}
missing_fields = ['co2_mt', 'population_wdi', 'gdp_real_usd2015',
                  'gdp_pc_ppp_int2021', 'urban_population_pct', 'co2_pc_wdi_t',
                  'consumption_co2_mt', 'net_imported_co2_mt']
checks['missing_values'] = {
    field: {'rows': sum(r[field] == '' for r in records),
            'percent': 100 * sum(r[field] == '' for r in records) / len(records)}
    for field in missing_fields
}
assert [checks['missing_values'][f]['rows'] for f in missing_fields] == [0, 0, 0, 4210, 0, 0, 6845, 6845]
for code in ['EST', 'POL']:
    assert all(num(code, y, f) is not None for y in range(2000, 2022)
               for f in set(growth + peers + accounting))
assert abs(num('POL', 2000, 'gdp_pc_ppp_int2021') / num('EST', 2000, 'gdp_pc_ppp_int2021') - 1) <= .2
assert abs(num('POL', 2000, 'urban_population_pct') - num('EST', 2000, 'urban_population_pct')) <= 10
(QA / 'report-data-checks.json').write_text(json.dumps(checks, indent=2))


para('Comparing Economic Growth and Carbon Emissions', 'Title')
para('Group Assignment 2 Project Proposal', 'Subtitle')
para('Information Visualization VU | TU Wien | Winter Semester 2026/27', size=11)
h('0 Basic information')
para('Group 16', keep=True)
table(['Team member', 'Student number', 'Email address'], [
    ['Yazdan ZandiyeVakili', '12642780', 'e12642780@student.tuwien.ac.at'],
    ['Aniruddho Saha', '12551185', 'e12551185@student.tuwien.ac.at'],
    ['Amit Bose', '12547293', 'e12547293@student.tuwien.ac.at'],
    ['Hani Esreb', '12642251', 'e12642251@student.tuwien.ac.at'],
], [2.4, 1.25, 3.15], centered=(1,))
h('1 Project overview')
para('We want to explore how economies can grow while reducing CO2 emissions. '
     'Falling emissions per unit of GDP do not necessarily mean that total emissions fell. '
     'A territorial decline can also give a different picture from emissions linked to domestic consumption. '
     'Our visualization will help users distinguish these patterns, compare development paths, '
     'and qualify an apparent improvement before using it in a country briefing.')
para('Our target users are junior climate-policy analysts at European environmental NGOs preparing '
     'country comparisons. We assume that they understand GDP and CO2 but need clear explanations '
     'of territorial and consumption accounting. They should be able to identify economies with '
     'rising real GDP and falling territorial CO2, compare annual paths among economies with similar '
     'starting income and urbanization, and check whether consumption-based emissions support the '
     'same interpretation.')
para('We build on the merged dataset and exploratory work from Group Assignment 1. '
     'Three linked task tabs will support this workflow using country, period, and '
     'region controls. The data covers economies worldwide, including territories. '
     'We focus on CO2 from fossil fuels and industrial processes, excluding land-use change '
     'and other greenhouse gases [1].')

h('2 Data description', newpage=True)
h('2.1 Sources and structure', 2)
para('We reuse the frozen OWID and WDI snapshot prepared for G1. Our World in Data supplies '
     'territorial and consumption-based CO2 and net imported emissions [1]. The World Bank’s '
     'World Development Indicators supplies GDP, population, urbanization, economy names, and regions '
     '[2, 3]. Territorial emissions concern production '
     'within an economy; consumption emissions adjust for CO2 embodied in trade. These are compiled '
     'estimates, and consumption accounting depends on trade modelling.')
para('In abstract terms, the master dataset is a multivariate table of 10,874 items and 26 '
     'attributes, organized as an economy-year panel. Its 202 economies and 65 distinct years span '
     '1960-2024, with unequal coverage. Each item is uniquely identified by economy code and year. '
     'Four attributes identify or group records, while 22 contain numerical measures. The proposed '
     'views use the following 12 attributes; the remaining energy and industry fields are outside '
     'the core interface. Ranges below describe observed values across the entire master panel.')
h('2.2 Attributes used in the visualization', 2)
table(['Attribute', 'Domain meaning and unit', 'Abstract type and observed values'], [
    ['Economy code', 'ISO3 code used with year as the key', 'Nominal; 202 distinct codes'],
    ['Economy name', 'Country or territory display name', 'Nominal; 202 names'],
    ['Year', 'Calendar year of observation', 'Ordered temporal; 65 years, 1960-2024'],
    ['Region', 'WDI region in the saved classification', 'Nominal; 7 categories'],
    ['Territorial CO2', 'Annual production-based emissions, Mt CO2', 'Quantitative continuous; 0-12,289.04'],
    ['Population', 'WDI population, people', 'Quantitative discrete count; 6,710-1.451 billion'],
    ['Real GDP', 'Total output, constant 2015 US$', 'Quantitative continuous; 21.52 million-22.73 trillion'],
    ['PPP income per person', 'GDP per person, constant 2021 international dollars', 'Quantitative continuous; 510.82-174,569.52'],
    ['Urban share', 'Urban population as % of population', 'Quantitative continuous; 1.84-100%'],
    ['CO2 per person', 'Territorial CO2 / WDI population, t/person; derived in G1', 'Quantitative continuous; 0-364.79'],
    ['Consumption CO2', 'Annual emissions linked to domestic consumption, Mt CO2', 'Quantitative continuous; 0.17-10,857.03'],
    ['Net imported CO2', 'Net emissions embodied in imports, Mt CO2; supplied by OWID', 'Quantitative continuous, signed; -1,604.43 to +573.60'],
], [1.32, 2.7, 2.78])
para('Mt means million tonnes and t means tonnes. PPP adjusts income comparisons for purchasing '
     'power. We use real total GDP to measure growth within an economy and PPP income per person '
     'to compare starting income across economies [2, 4].', size=10)

h('2.3 Existing preparation and new transformations', 2, newpage=True)
para('G1 restricted both sources to 1960-2024, removed aggregates, and retained OWID rows '
     'with recognized WDI economy codes and observed territorial CO2. This left 12,896 OWID records. '
     'Requiring observed positive population and real GDP left 11,347 WDI economy-years. A one-to-one '
     'inner join on economy code and year produced 10,874 rows. Codes avoid ambiguous name matching; '
     'positive denominators support ratios. The join excluded 2,022 OWID and 473 WDI records, '
     'leaving a selected panel rather than complete world coverage.')
para('G1 derived CO2 per '
     'person as territorial CO2 in Mt × 1,000,000 / WDI population. We use this consistently '
     'instead of OWID’s population-based ratio. New endpoint percentage changes use '
     '100 × (end / start - 1); urban-share changes use subtraction in percentage points. '
     'Percentage changes require an observed positive baseline; missing or zero baselines '
     'produce unavailable values. These are continuous quantitative attributes. For 2000-2021, '
     'GDP changes range from -60.73% to +478.79%, territorial CO2 from -63.79% to +2,174.69%, '
     'CO2/person from -69.55% to +1,557.59%, consumption CO2 from -42.99% to +1,446.32%, '
     'and urban-share changes from -7.66 to +35.04 percentage points.')
para('We will derive a nominal attribute with four categories from each economy’s '
     'percentage changes in real GDP and territorial CO2 over the selected period: absolute decoupling '
     '(GDP change > 0 and CO2 change < 0), relative decoupling (GDP change > 0 and '
     '0 ≤ CO2 change < GDP change), emissions growing at least as fast as GDP '
     '(GDP change > 0 and CO2 change ≥ GDP change), and non-growing GDP (GDP change ≤ 0). '
     'Emissions declines during economic contraction are therefore kept separate from '
     'growth with falling emissions.')
para('This planned display attribute will be calculated for the selected economy and period '
     'and recalculated when the endpoints change. No category column has yet been added '
     'to the preserved annual dataset. Missing or undefined changes will be displayed as unavailable.')
h('2.4 Analysis period and coverage', 2)
para('Our dataset covers 1960-2024, but income and consumption-based emissions data are '
     'missing for parts of this period. We therefore use 2000-2021 as the default for all '
     'three analyses. This gives us more than two decades of comparison with broad data '
     'coverage and builds on our earlier work.')
table(['Core analysis for 2000-2021', 'Both endpoints', 'Every year'], [
    ['Real GDP and territorial CO2', '193', '193'],
    ['PPP income, urban share, and CO2/person', '190', '190'],
    ['Territorial and consumption CO2', '118', '117'],
], [4.1, 1.35, 1.35], centered=(1, 2))
h('2.5 Missing values and limitations', 2, newpage=True)
para('Missing-value counts use the 10,874 retained economy-year rows. '
     'Missing economy-year records are not included in these counts. Zero missing '
     'cells therefore does not imply complete historical coverage for every economy.')
table(['Core measure', 'Missing rows', 'Missing percent', 'Use in the interface'], [
    [label, f'{checks["missing_values"][field]["rows"]:,}',
     f'{checks["missing_values"][field]["percent"]:.2f}%', use]
    for field, label, use in [
        ('co2_mt', 'Territorial CO2', 'Growth and accounting'),
        ('population_wdi', 'Population', 'CO2/person denominator'),
        ('gdp_real_usd2015', 'Real GDP', 'Growth overview'),
        ('gdp_pc_ppp_int2021', 'PPP income per person', 'Peer selection and trends'),
        ('urban_population_pct', 'Urban share', 'Peer selection and trends'),
        ('co2_pc_wdi_t', 'CO2 per person', 'Peer comparison'),
        ('consumption_co2_mt', 'Consumption CO2', 'Accounting comparison'),
        ('net_imported_co2_mt', 'Net imported CO2', 'Accounting tooltip'),
    ]
], [1.9, 1.05, 1.2, 2.65], centered=(1, 2))
para('Territorial CO2, population, and real GDP are complete within the retained panel because '
     'G1 required them during filtering. Urban share and the derived CO2/person ratio are '
     'also complete in this panel. These full-panel missing percentages use a different denominator from the '
     '2000-2021 economy counts in Section 2.4.')
para('We use available cases separately for each task. Requiring all core measures at both '
     'endpoints would leave only 117 economies and unnecessarily remove cases from the growth '
     'overview. Every view shows its coverage and labels unavailable values. Endpoint comparisons '
     'require both years; annual charts show gaps without interpolation or zero filling. Selections '
     'persist when a later view lacks data.')
para('A country without consumption data can still appear in the territorial '
     'growth overview; the accounting tab will explain why its comparison is unavailable.')
para('GDP and population filtering can favour economies with better records. We retain '
     'small economies and genuine outliers by default. National urban definitions, historical '
     'boundaries, source revisions, and modelled accounting limit comparability [1, 3, 4]. '
     'Region labels reflect the downloaded classification, not historical membership. Neither '
     'similar starting conditions nor an accounting gap establishes a causal explanation.')

h('3 Task analysis', newpage=True)
para('The three tasks follow the analyst’s briefing workflow. We label the domain tasks '
     'D1-D3 and their abstract counterparts A1-A3. Each abstract task expresses the user’s '
     'goal as an {action, target, data} triplet, following Brehmer and Munzner [5]. '
     'The mappings are D1 → A1, D2 → A2, and D3 → A3.')
h('3.1 Identify growth with falling emissions', 2)
para('D1. An analyst preparing a briefing wants to identify economies whose real GDP increased '
     'while territorial CO2 fell over the selected period. They also need to distinguish these '
     'cases from slower emissions growth and from emissions declines during economic contraction. '
     'The takeaway is a set of candidate economies for closer comparison, with a precise description '
     'of their joint GDP and emissions changes.')
para('A1 = {identify, joint change patterns, economy + year + real GDP change + territorial '
     'CO2 change}. Region is an additional filtering attribute. The Growth overview supports this '
     'task by placing each economy at its two measured percentage changes and marking zero '
     'change and equal growth. The planned category from Section 2.3 summarizes the joint '
     'change pattern; the point positions retain both numerical values.')
h('3.2 Compare development paths among peers', 2)
para('D2. After finding a candidate, the analyst wants to select economies with similar baseline '
     'PPP income per person and urban share, then compare their annual CO2 per person, income, '
     'and urbanization. They need to see when paths diverged rather than relying only on two '
     'endpoint values. The takeaway is an explicit comparison of development paths among '
     'approximately similar starting cases, without treating them as causally matched controls.')
para('A2 = {compare, trends among similar items, economy + year + PPP income per person + '
     'urban share + CO2 per person}. Compare peers uses the baseline attributes to suggest '
     'candidates and aligned time-series charts to compare trajectories. Later emissions '
     'outcomes do not enter the peer-selection rule.')
h('3.3 Check the emissions accounting perspective', 2)
para('D3. Before describing a territorial decline as progress, the analyst wants to check whether '
     'consumption-based emissions also fell and how the gap changed. The takeaway is a qualified '
     'statement about whether the observed decline holds under both accounting definitions. '
     'A difference can prompt further investigation but does not prove that production was '
     'deliberately moved abroad.')
para('A3 = {compare, trends and divergence, economy + year + territorial CO2 + consumption '
     'CO2 + net imported CO2}. Emissions accounting shows both totals on one scale for the '
     'focus economy, with exact values and the net imported gap available at the same year.')

h('4 Design sketches', newpage=True)
h('4.1 Interface and shared interaction', 2)
para('We propose three task tabs: Growth overview, Compare peers, and Emissions accounting. '
     'Shared controls select the period, region, focus economy, and up to four compared economies, '
     'with a reset action. Tabs give detailed charts more space, with less simultaneous comparison '
     'than a single dashboard. Selected economies and the period persist across tabs. All regions and economy '
     'sizes are included initially; user restrictions will be visible.')
para('The digital sketch-style wireframes show an illustrative comparison between two '
     'anonymized countries, Country A and Country B. Blue and orange '
     'distinguish the examples, reinforced by names and direct labels. We will check palette '
     'distinguishability for four countries and provide keyboard selection and textual values '
     'alongside pointer tooltips.')
h('4.2 Growth overview for D1', 2)
para('A scatterplot places equally sized economy marks by real GDP change on the horizontal '
     'axis and territorial CO2 change on the vertical axis. Position on common axes supports '
     'joint comparison more directly than a single-variable ranking. Zero lines separate '
     'growth and decline; the y = x line distinguishes equal growth from falling emissions '
     'intensity. Labels and tooltips state both percentages. A map would emphasize geography '
     'rather than this relationship, so region is a filter instead.')
para('The initial plot will show the full value range. Figure 1 illustrates a zoomed state. A full-range '
     'navigator and Full extent action retain access to every outlier. Values are never '
     'clamped to plot boundaries. Selecting a point sets the focus for Compare peers.')
h('4.3 Compare peers for D2', 2)
para('The left panel shows baseline income and urbanization and adjustable bands around '
     'the focus economy. We propose initial bands of income within ±20% and urban share within '
     '±10 percentage points, inclusive. These provisional widths are transparent design '
     'heuristics, not validated statistical matching. Both conditions must hold at the '
     'selected start year, and candidates need the task’s endpoint measures. Changing '
     'the period recalculates the bands. Manual selections outside them remain possible '
     'and will carry an out-of-band label.')
para('Three vertically aligned line charts show actual CO2 per person, PPP income per person, '
     'and urban share with shared years, separate units, and consistent country colors. '
     'Proximity and alignment make each country’s paths easy to follow without a misleading '
     'dual axis. A connected income-emissions scatterplot could show a joint trajectory, '
     'but makes annual timing and direction harder to read. Up to four countries keeps '
     'line overlap manageable.')
h('4.4 Emissions accounting for D3', 2)
para('One time-series plot shows territorial and consumption CO2 in Mt per year for the focus '
     'economy. A shared scale makes the gap visible; solid and dashed lines with a labelled legend '
     'distinguish the measures. A synchronized tooltip reports both totals and net imported '
     'CO2, positive when consumption exceeds territorial emissions. A toggle or single-year '
     'trade bar would hide one path or its development, so both series remain visible. '
     'Users can switch focus among compared economies. Missing consumption data produces '
     'an explicit unavailable state or line gaps while preserving the selection.')

new_section(True)
for i, (name, title, caption) in enumerate([
    ('01-growth-overview.png', '4.5 Growth overview sketch', 'Figure 1. Growth overview supporting D1 in a zoomed state.'),
    ('02-compare-peers.png', '4.6 Peer comparison sketch', 'Figure 2. Two-country comparison supporting D2.'),
    ('03-emissions-accounting.png', '4.7 Emissions accounting sketch', 'Figure 3. Territorial and consumption emissions supporting D3.'),
]):
    h(title, 2, newpage=i > 0)
    p = para('', after=4, keep=True)
    p.paragraph_format.line_spacing = 1
    p.add_run().add_picture(str(ROOT / 'output/sketches' / name), width=Inches(9.3))
    para(caption, 'Caption', after=0)

new_section(False)
h('5 Usage scenario')
para('In this hypothetical walkthrough, a junior climate-policy analyst at a European '
     'environmental NGO is preparing a country-comparison briefing. The analyst wants to '
     'find a country whose economy grew while emissions fell and compare it with a similar country.')
para('In Growth overview, the analyst selects 2000-2021 and focuses on Country A, where GDP '
     'grew and territorial CO2 fell [1, 2]. The selection carries into Compare peers. Using '
     'starting income and urbanization, the analyst selects Country B. The aligned charts '
     'show CO2 per person falling in Country A but rising slightly in Country B, alongside '
     'their income and urbanization trends.')
para('Next, the analyst opens Emissions accounting for Country A. Both territorial and '
     'consumption CO2 decline over the period, although consumption emissions remain higher '
     'at the end. Hovering the chart reveals the values and the gap between the two measures.')
para('The analyst can now compare the countries and describe Country A’s decline under both '
     'accounting methods. Before using the comparison in the briefing, the analyst checks '
     'different dates or peer bands and notes any missing data. The charts describe '
     'differences without showing what caused them.')

h('References', newpage=True)
refs = [
    ('[1] Our World in Data. CO2 and Greenhouse Gas Emissions dataset and codebook. '
     'Saved snapshot downloaded 7 November 2026. The codebook identifies Global Carbon Budget 2025 '
     'as the source of the emissions measures used here.', 'https://github.com/owid/co2-data'),
    ('[2] World Bank. World Development Indicators. Saved API extract for 1960-2024; '
     'source update 8 October 2026.', 'https://databank.worldbank.org/source/world-development-indicators'),
    ('[3] World Bank. World Development Indicators Sources and Methods.',
     'https://datatopics.worldbank.org/world-development-indicators/sources-and-methods.html'),
    ('[4] World Bank. World Development Indicators Metadata Glossary. Definitions and units '
     'for GDP, population, and urban population indicators.',
     'https://databank.worldbank.org/metadataglossary/world-development-indicators'),
    ('[5] Matthew Brehmer and Tamara Munzner. A Multi-Level Typology of Abstract Visualization '
     'Tasks. 2013. Corrected author manuscript.',
     'https://www.cs.ubc.ca/labs/imager/tr/2013/MultiLevelTaskTypology/brehmer_infovis13-corrections.pdf'),
]
for text, url in refs:
    para(text, after=2, keep=True)
    hyperlink(para('', after=10), url)

# Match G1's inline title convention and named interface concepts.
italicize_special_names(doc.element)
reference_navigation = link_numbered_references(doc.element)
(QA / 'reference-navigation.json').write_text(
    json.dumps(reference_navigation, indent=2))

# Mark cached fields for refresh without rewriting the retained footer part.
settings = doc.settings.element
update = settings.find(qn('w:updateFields'))
if update is None:
    update = OxmlElement('w:updateFields'); settings.append(update)
update.set(qn('w:val'), 'true')
doc.core_properties.title = 'Comparing Economic Growth and Carbon Emissions'
doc.core_properties.subject = 'Group Assignment 2 Project Proposal'
doc.core_properties.author = 'Group 16'
doc.core_properties.modified = datetime.now(timezone.utc)
generated = QA / 'proposal-object-model.docx'
doc.save(generated)

# Restore every unaffected source package part byte-for-byte.
allowed = {'word/document.xml', 'word/styles.xml', 'word/settings.xml',
           'word/_rels/document.xml.rels', '[Content_Types].xml', 'docProps/core.xml'}
final = OUT / 'group-assignment-02-proposal.docx'
with ZipFile(SOURCE) as src, ZipFile(generated) as new, ZipFile(final, 'w', ZIP_DEFLATED) as out:
    for name in src.namelist():
        out.writestr(name, new.read(name) if name in allowed else src.read(name))
    for name in new.namelist():
        if name not in src.namelist():
            assert name.startswith('word/media/'), name
            out.writestr(name, new.read(name))

with ZipFile(SOURCE) as src, ZipFile(final) as out:
    preserved = []
    for name in src.namelist():
        if name not in allowed:
            assert src.read(name) == out.read(name), name
            preserved.append(name)
    oldrels = etree.fromstring(src.read('word/_rels/document.xml.rels'))
    newrels = etree.fromstring(out.read('word/_rels/document.xml.rels'))
    newmap = {e.get('Id'): dict(e.attrib) for e in newrels}
    for e in oldrels:
        assert dict(e.attrib) == newmap[e.get('Id')]
    assert len([n for n in out.namelist() if n.startswith('word/media/')]) == 3
    parsed = Document(final)
    assert len(parsed.inline_shapes) == 3
    assert len(parsed.sections) == 3
    assert [(round(s.page_width / 914400, 1), round(s.page_height / 914400, 1))
            for s in parsed.sections] == [(8.5, 11), (11, 8.5), (8.5, 11)]
    alltext = '\n'.join(p.text for p in parsed.paragraphs)
    titles = ['0 Basic information', '1 Project overview', '2 Data description',
              '3 Task analysis', '4 Design sketches', '5 Usage scenario', 'References']
    paragraphs = [p.text for p in parsed.paragraphs]
    positions = [paragraphs.index(t) for t in titles]
    assert positions == sorted(positions)
assert sha(SOURCE) == EXPECTED_SOURCE and sha(DATA) == EXPECTED_DATA
(QA / 'package-verification.json').write_text(json.dumps({
    'reference_sha256': sha(SOURCE), 'output_sha256': sha(final),
    'preserve_only_parts_verified': preserved,
    'source_relationships_preserved': True, 'embedded_figures': 3,
    'section_geometry_inches': [[8.5, 11], [11, 8.5], [8.5, 11]],
    'intentionally_blank': [],
    'member_emails': 'User-specified e[STUDENT_NO]@student.tuwien.ac.at pattern',
    'page_fields': 'updateFields true; PDF renderer refresh; DOCX cache refreshed on open',
}, indent=2))
print(final)
