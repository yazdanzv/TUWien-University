# Group Assignment 02 Project Proposal

**Comparing Economic Growth and Carbon Emissions** — Information Visualization,
TU Wien, Winter Semester 2026/27.

## Report

- [PDF proposal](output/report/group-assignment-02-proposal.pdf)
- [Editable Word proposal](output/report/group-assignment-02-proposal.docx)

Only the current report is retained. The version suffix has been removed from
the filenames; superseded reports, archived layouts, and old previews were deleted.
Git provides history for subsequent published changes.

## Sketches

| View | Preview | Editable source |
| --- | --- | --- |
| Growth overview | [PNG](output/sketches/01-growth-overview.png) | [SVG](working/sketches/01-growth-overview.svg) |
| Compare peers | [PNG](output/sketches/02-compare-peers.png) | [SVG](working/sketches/02-compare-peers.svg) |
| Emissions accounting | [PNG](output/sketches/03-emissions-accounting.png) | [SVG](working/sketches/03-emissions-accounting.svg) |

The wireframes use Country A and Country B as anonymized labels. Their curves
reuse the preserved dataset; the examples are not random or synthetic data.
Exact country readouts and long annotations are omitted to emphasize the design.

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

Use the bundled Python runtime with `python-docx` and `lxml`, plus bundled Node.js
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
