# Group Assignment 02 Project Proposal

**Comparing Economic Growth and Carbon Emissions** — Information Visualization,
TU Wien, Winter Semester 2026/27.

## Report

- [Supplied final PDF](output/report/final/group-assignment-02-proposal.pdf)
- [Matching editable Word document](output/report/final/group-assignment-02-proposal.docx)

The final PDF is retained exactly as supplied on 4 December 2026. Its text, tables,
and new hand-drawn figures have been reconstructed in the editable DOCX. Review
suggestions have not been silently applied to either file.

At the user's request, the previous [PDF](output/report/group-assignment-02-proposal.pdf)
and [DOCX](output/report/group-assignment-02-proposal.docx) are also preserved.

## Sketches

| View | Supplied final sketch | Earlier digital source |
| --- | --- | --- |
| Growth overview | [JPEG](output/sketches/final/01-growth-overview.jpg) | [SVG](working/sketches/01-growth-overview.svg) |
| Compare peers | [JPEG](output/sketches/final/02-compare-peers.jpg) | [SVG](working/sketches/02-compare-peers.svg) |
| Emissions accounting | [JPEG](output/sketches/final/03-emissions-accounting.jpg) | [SVG](working/sketches/03-emissions-accounting.svg) |

The final hand-drawn sketches were extracted from the supplied PDF without
changing their image payloads. They use Country A and Country B as anonymized
labels. Earlier digital PNGs and SVGs remain available; their generators do not
recreate the newly supplied hand-drawn images.

## Data and scope

The proposal builds on Group Assignment 1 and reuses its
[merged OWID/WDI dataset](../group-assignment-01/working/data/merged/co2_wdi_merged.csv).
The master panel has 10,874 rows, 26 columns, and 202 economies spanning 1960–2024.
All three analyses open with 2000–2021 selected and use task-specific availability
rules. Missing observations remain distinct from zeros.

The three tabs support identifying growth with falling emissions, comparing peers
by starting income and urbanization, and checking territorial versus consumption
accounting. The four-category growth/emissions attribute is a proposed display
calculation; no category column has been added to the source dataset.

## Rebuild

Use the bundled Python runtime with `python-docx`, `lxml`, `pypdf`, and Pillow.
To reconstruct the supplied final DOCX, run from this assignment directory:

```sh
"$PYTHON_BIN" working/scripts/import_final_pdf.py --pdf output/report/final/group-assignment-02-proposal.pdf
```

This import is specific to the reviewed PDF revision and verifies its checksum.
It copies the earlier editable report's native structure, patches the supplied
text changes, and embeds the three original JPEG payloads. Its contract is
[working/final-artifact.md](working/final-artifact.md). Render and inspect the
result before exporting a revised PDF. The supplied final PDF is not regenerated
or overwritten by the import.

To rebuild the earlier digital proposal, use bundled Node.js
with `sharp`. Resolve runtime paths through Codex workspace dependencies and set
`PYTHON_BIN`, `NODE_BIN`, `NODE_PATH`, and `DOCUMENTS_SKILL` accordingly. The supplied
font configuration uses macOS handwriting fonts; other systems need equivalent
fonts to reproduce their appearance.

Run from this assignment directory:

```sh
"$PYTHON_BIN" working/scripts/build_wireframes.py
FONTCONFIG_FILE="$PWD/working/scripts/sketch-fonts.conf" "$NODE_BIN" working/scripts/render_wireframes.cjs
"$PYTHON_BIN" working/scripts/build_proposal.py
"$PYTHON_BIN" "$DOCUMENTS_SKILL/render_docx.py" output/report/group-assignment-02-proposal.docx --output_dir working/report-qa/render-current --emit_pdf
cp working/report-qa/render-current/group-assignment-02-proposal.pdf output/report/group-assignment-02-proposal.pdf
```

The report builder also requires the retained G1 DOCX at
`../group-assignment-01/output/report/group-assignment-01-report.docx`. That template
is a local prerequisite and is not included in this public copy. Its formatting
contract is recorded in [working/artifact.md](working/artifact.md). Review every
rendered page before replacing a published PDF.

The original assignment brief, supplied reference images, local planning notes,
downloaded paper, and rendering evidence remain local and are ignored by Git.
