"""Apply consistent inline emphasis without discarding existing run formatting."""
from collections import Counter
from copy import deepcopy
import re

from lxml import etree

W = 'http://schemas.openxmlformats.org/wordprocessingml/2006/main'
XML = 'http://www.w3.org/XML/1998/namespace'
SPECIAL_NAMES = (
    'CO2 and Greenhouse Gas Emissions dataset and codebook',
    'CO2 and Greenhouse Gas Emissions',
    'World Development Indicators Sources and Methods',
    'World Development Indicators Metadata Glossary',
    'World Development Indicators',
    'Global Carbon Budget 2025',
    'A Multi-Level Typology of Abstract Visualization Tasks',
    'Growth overview',
    'Compare peers',
    'Emissions accounting',
    'Full extent',
    'absolute decoupling',
    'relative decoupling',
)
PATTERN = re.compile(r'(?<!\w)(' + '|'.join(
    re.escape(name) for name in sorted(SPECIAL_NAMES, key=len, reverse=True)
) + r')(?!\w)')


def italicize_special_names(root):
    """Split plain text runs, retaining original rPr and all document text."""
    counts = Counter()
    runs = etree.XPath('.//w:body//w:r', namespaces={'w': W})(root)
    for run in runs:
        # Structured runs with fields, drawings or other content stay untouched.
        if any(c.tag not in {f'{{{W}}}rPr', f'{{{W}}}t'} for c in run):
            continue
        nodes = run.findall(f'{{{W}}}t')
        if len(nodes) != 1 or not nodes[0].text:
            continue
        text = nodes[0].text
        matches = list(PATTERN.finditer(text))
        if not matches:
            continue
        fragments, end = [], 0
        for match in matches:
            if match.start() > end:
                fragments.append((text[end:match.start()], False))
            fragments.append((match.group(), True))
            counts[match.group()] += 1
            end = match.end()
        if end < len(text):
            fragments.append((text[end:], False))
        parent = run.getparent()
        position = parent.index(run)
        for offset, (fragment, emphasize) in enumerate(fragments):
            clone = deepcopy(run)
            node = clone.find(f'{{{W}}}t')
            node.text = fragment
            node.set(f'{{{XML}}}space', 'preserve')
            if emphasize:
                properties = clone.find(f'{{{W}}}rPr')
                if properties is None:
                    properties = etree.Element(f'{{{W}}}rPr')
                    clone.insert(0, properties)
                for tag in ['i', 'iCs']:
                    flag = properties.find(f'{{{W}}}{tag}')
                    if flag is None:
                        flag = etree.SubElement(properties, f'{{{W}}}{tag}')
                    flag.set(f'{{{W}}}val', '1')
            parent.insert(position + offset, clone)
        parent.remove(run)
    return dict(counts)


def link_numbered_references(root):
    """Link each cited number to a native Word bookmark on its reference entry."""
    body = root.find(f'{{{W}}}body')
    text_of = etree.XPath('.//w:t/text()', namespaces={'w': W})
    children = list(body)
    reference_heading = next(i for i, e in enumerate(children)
                             if ''.join(text_of(e)) == 'References')
    ids = [int(e.get(f'{{{W}}}id')) for e in
           etree.XPath('.//w:bookmarkStart', namespaces={'w': W})(root)]
    next_id = max(ids, default=0) + 1
    targets = {}
    for paragraph in children[reference_heading + 1:]:
        match = re.match(r'^\[(\d+)\]\s', ''.join(text_of(paragraph)))
        if not match:
            continue
        number = match.group(1)
        name = f'Reference_{number}'
        start = etree.Element(f'{{{W}}}bookmarkStart', {
            f'{{{W}}}id': str(next_id), f'{{{W}}}name': name})
        end = etree.Element(f'{{{W}}}bookmarkEnd', {f'{{{W}}}id': str(next_id)})
        paragraph.insert(1 if paragraph.find(f'{{{W}}}pPr') is not None else 0, start)
        paragraph.append(end)
        targets[number] = name
        next_id += 1

    pattern = re.compile(r'\[(\d+(?:\s*,\s*\d+)*)\]')
    counts = Counter()
    for paragraph in children[:reference_heading]:
        if paragraph.tag != f'{{{W}}}p':
            continue
        # Process direct runs only, preserving existing relationship-backed links.
        for run in list(paragraph.findall(f'{{{W}}}r')):
            nodes = run.findall(f'{{{W}}}t')
            if len(nodes) != 1 or not nodes[0].text:
                continue
            text = nodes[0].text
            matches = list(pattern.finditer(text))
            if not matches:
                continue
            fragments, end = [], 0
            for match in matches:
                if match.start() > end:
                    fragments.append((text[end:match.start()], None))
                numbers = re.findall(r'\d+', match.group())
                if any(number not in targets for number in numbers):
                    raise ValueError(f'Citation has no reference entry: {match.group()}')
                if len(numbers) == 1:
                    fragments.append((match.group(), numbers[0]))
                else:
                    # Keep a multi-source citation together at a line break.
                    fragments.extend((token.replace(' ', '\u00a0'), token if token.isdigit() else None)
                                     for token in re.split(r'(\d+)', match.group()) if token)
                end = match.end()
            if end < len(text):
                fragments.append((text[end:], None))
            position = paragraph.index(run)
            for offset, (fragment, number) in enumerate(fragments):
                clone = deepcopy(run)
                node = clone.find(f'{{{W}}}t')
                node.text = fragment
                node.set(f'{{{XML}}}space', 'preserve')
                result = clone
                if number:
                    properties = clone.find(f'{{{W}}}rPr')
                    if properties is None:
                        properties = etree.Element(f'{{{W}}}rPr')
                        clone.insert(0, properties)
                    for tag, value in [('color', '0563C1'), ('u', 'single')]:
                        flag = properties.find(f'{{{W}}}{tag}')
                        if flag is None:
                            flag = etree.SubElement(properties, f'{{{W}}}{tag}')
                        flag.set(f'{{{W}}}val', value)
                    result = etree.Element(f'{{{W}}}hyperlink', {
                        f'{{{W}}}anchor': targets[number], f'{{{W}}}history': '1'})
                    result.append(clone)
                    counts[number] += 1
                paragraph.insert(position + offset, result)
            paragraph.remove(run)
    return {'references': targets, 'links_per_reference': dict(counts),
            'internal_links': sum(counts.values())}
