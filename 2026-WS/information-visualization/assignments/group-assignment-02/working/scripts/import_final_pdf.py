"""Reconstruct the supplied final PDF as an editable copy of the earlier DOCX.

This import is specific to the reviewed PDF revision. The source PDF, diagrams,
and previous report are preserved. Review suggestions are not applied here.
"""
import argparse
from copy import deepcopy
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import shutil
from zipfile import ZipFile, ZIP_DEFLATED

from lxml import etree
from pypdf import PdfReader

ROOT = Path(__file__).resolve().parents[2]
QA = ROOT / 'working/report-qa/incoming-final'
OUT = ROOT / 'output/report/final'
REFERENCE = ROOT / 'output/report/group-assignment-02-proposal.docx'
PREVIOUS_PDF = ROOT / 'output/report/group-assignment-02-proposal.pdf'
W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
NS = {'w': W, 'r': 'http://schemas.openxmlformats.org/officeDocument/2006/relationships',
      'wp': 'http://schemas.openxmlformats.org/drawingml/2006/wordprocessingDrawing',
      'a': 'http://schemas.openxmlformats.org/drawingml/2006/main',
      'pic': 'http://schemas.openxmlformats.org/drawingml/2006/picture'}
EXPECTED_REFERENCE = '67eb4487cf98a6887c500f41cd3f3d05cc9dc5955158d479595faca9d9fbbf7d'
EXPECTED_PDF = 'fc87fbd3f2106ae195808f0da21dcff9e92344979164c2865a95e099450d3fae'

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument('--pdf', type=Path, required=True)
args = parser.parse_args()
source = args.pdf.resolve()
assert sha256(REFERENCE.read_bytes()).hexdigest() == EXPECTED_REFERENCE
previous_pdf_hash = sha256(PREVIOUS_PDF.read_bytes()).hexdigest()
source_hash = sha256(source.read_bytes()).hexdigest()
assert source_hash == EXPECTED_PDF, 'This importer is specific to the reviewed PDF revision.'
assert (ROOT / 'working/final-artifact.md').exists()
QA.mkdir(parents=True, exist_ok=True)
OUT.mkdir(parents=True, exist_ok=True)
target_pdf = OUT / 'group-assignment-02-proposal.pdf'
if target_pdf.exists():
    assert sha256(target_pdf.read_bytes()).hexdigest() == source_hash
else:
    shutil.copy2(source, target_pdf)

reader = PdfReader(source)
assert len(reader.pages) == 11
with ZipFile(REFERENCE) as z:
    entries = {item.filename: (item, z.read(item.filename)) for item in z.infolist()}
root = etree.fromstring(entries['word/document.xml'][1])


def replace_span(old, new):
    nodes = root.xpath('.//w:t[contains(., $text)]', namespaces=NS, text=old)
    assert len(nodes) == 1, old
    nodes[0].text = nodes[0].text.replace(old, new, 1)


replace_span('Our visualization will help users distinguish these patterns, compare development paths, '
             'and qualify an apparent improvement before using it in a country briefing.',
             'Users can distinguish these patterns, compare development paths, and qualify an apparent '
             'improvement before using it in a country briefing from our visualizations.')
replace_span('A1 = {identify, joint change patterns,', 'A1 = {identify, features,')
replace_span('We propose three task tabs:', 'The interface is built with three task tabs:')
replace_span('The digital sketch-style wireframes show', 'The hand-drawn digital sketches show')

coverage = ('The PPP income per person and consumption-based CO2 estimates start from 1990, while '
            'the other measures are within range of 1960-2024. In addition, consumption-based CO2 '
            'is only estimated for economies included in the underlying trade model, and smaller '
            'and lower-income economies are more often excluded. Hence, the accounting comparison(D3) '
            'is available for a subset of about 118 economies that is narrowed towards larger, '
            'higher-income economies, and the interface shows this coverage. The reason behind '
            'choosing 2000-2021 as the default period is that it avoids the pre-1990 gaps and gives '
            'the broader coverage for all three tasks.')
following = root.xpath('.//w:body/w:p[w:r/w:t[starts-with(., "We use available cases separately")]]', namespaces=NS)
assert len(following) == 1
paragraph = deepcopy(following[0])
properties = paragraph.find(f'{{{W}}}pPr')
run_properties = deepcopy(paragraph.find(f'{{{W}}}r').find(f'{{{W}}}rPr'))
for child in list(paragraph):
    if child is not properties:
        paragraph.remove(child)
run = etree.SubElement(paragraph, f'{{{W}}}r')
if run_properties is not None:
    run.append(run_properties)
etree.SubElement(run, f'{{{W}}}t').text = coverage
following[0].addprevious(paragraph)

# The PDF contains new hand-drawn figures. Preserve their original JPEG streams.
rels = etree.fromstring(entries['word/_rels/document.xml.rels'][1])
relationships = {item.get('Id'): item for item in rels}
types = etree.fromstring(entries['[Content_Types].xml'][1])
CT = 'http://schemas.openxmlformats.org/package/2006/content-types'
if not any(item.get('Extension') == 'jpg' for item in types):
    etree.SubElement(types, f'{{{CT}}}Default', Extension='jpg', ContentType='image/jpeg')
inlines = root.xpath('.//wp:inline', namespaces=NS)
assert len(inlines) == 3
figures = []
new_images, removed_images = {}, set()
for index, (inline, page, dimensions) in enumerate(zip(
        inlines, [7, 8, 9], [(701.13, 404.9), (590.19, 452.6), (669.55, 414.7)]), 1):
    images = list(reader.pages[page - 1].images)
    assert len(images) == 1
    data = images[0].data
    assert data.startswith(b'\xff\xd8')
    rid = inline.xpath('.//a:blip/@r:embed', namespaces=NS)[0]
    relation = relationships[rid]
    removed_images.add('word/' + relation.get('Target'))
    name = f'media/submission-sketch-{index:02}.jpg'
    relation.set('Target', name)
    new_images['word/' + name] = data
    cx, cy = [str(round(points * 12700)) for points in dimensions]
    extent = inline.find('wp:extent', NS)
    extent.set('cx', cx); extent.set('cy', cy)
    for extent in inline.xpath('.//pic:spPr/a:xfrm/a:ext', namespaces=NS):
        extent.set('cx', cx); extent.set('cy', cy)
    figures.append({'source_page': page, 'part': 'word/' + name,
                    'width_height_pt': dimensions, 'sha256': sha256(data).hexdigest()})

# Match the shorter top gap before the first figure in the incoming PDF.
first_figure = next(p for p in root.xpath('.//w:body/w:p', namespaces=NS)
                    if ''.join(p.xpath('.//w:t/text()', namespaces=NS)) == '4.5 Growth overview sketch')
ppr = first_figure.find(f'{{{W}}}pPr')
spacing = ppr.find(f'{{{W}}}spacing')
if spacing is None:
    spacing = etree.SubElement(ppr, f'{{{W}}}spacing')
spacing.set(f'{{{W}}}before', '40')

core = etree.fromstring(entries['docProps/core.xml'][1])
core.find('{http://purl.org/dc/terms/}modified').text = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
serialize = lambda element: etree.tostring(element, encoding='UTF-8', xml_declaration=True, standalone=True)
changed = {'word/document.xml': serialize(root),
           'word/_rels/document.xml.rels': serialize(rels),
           '[Content_Types].xml': serialize(types), 'docProps/core.xml': serialize(core)}
target = OUT / 'group-assignment-02-proposal.docx'
with ZipFile(target, 'w', ZIP_DEFLATED) as z:
    for name, (info, data) in entries.items():
        if name not in removed_images:
            z.writestr(info, changed.get(name, data))
    for name, data in new_images.items():
        z.writestr(name, data)

preserved = []
with ZipFile(target) as z:
    for name, (_, data) in entries.items():
        if name not in changed and name not in removed_images:
            assert z.read(name) == data
            preserved.append(name)
assert sha256(REFERENCE.read_bytes()).hexdigest() == EXPECTED_REFERENCE
assert sha256(PREVIOUS_PDF.read_bytes()).hexdigest() == previous_pdf_hash
assert sha256(source.read_bytes()).hexdigest() == sha256(target_pdf.read_bytes()).hexdigest()
(QA / 'conversion.json').write_text(json.dumps({
    'authoritative_pdf_sha256': source_hash, 'previous_report_preserved': True,
    'preserved_package_parts': preserved, 'figure_payloads': figures,
    'word_file': str(target), 'pdf_file': str(target_pdf),
    'content_policy': 'Faithful source reconstruction; review corrections not applied.'}, indent=2))
print(target)
