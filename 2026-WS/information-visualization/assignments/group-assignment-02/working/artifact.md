# Proposal formatting contract

## Retained reference

Use `../../group-assignment-01/output/report/group-assignment-01-report.docx`
relative to this file. SHA-256:
`4df4d6323944f80bd80cfb620e20e66bb1149f814b3f2a9c7abf5a9548e17d58`.
The saved G1 PDF controls the black heading palette. Keep the original unchanged.

## Page and type system

- Letter portrait text pages; margins .75 inches top/bottom and .85 left/right.
- Letter landscape pages for the three sketches, with the same margins.
- Arial 11 pt body, Word Justify Low, line spacing 259/240, 6 pt after paragraphs.
- Source Title style, Calibri 23 pt, normal, black, 10 pt after.
- Source Subtitle style, Calibri italic, black.
- Heading 1: Calibri bold 15 pt, 10 pt before, 7 pt after.
- Heading 2: Calibri bold 11.5 pt, 9 pt before, 5 pt after.
- Headings keep with the following content. Retain the source PAGE footer field.
- Table text Arial 9.5 pt; gray bold header, D9D9D9 borders, expanding rows,
  centered vertically and repeated header. Fit grids within 6.8 inches.
- Cell padding: 70 dxa top/bottom and 90 dxa left/right. After-table spacer:
  exact 1 pt line plus 5 pt after. Source Caption style at 9.5 pt.

## Content slots

Replace G1's body with sections 0-5 in assignment order, followed by References.
Use the supplied team names, student numbers and student-email pattern. The
current usage scenario is 182 words using Country A/B. The three 9.3-inch-wide
wireframes retain their handwritten style, controls, chart types and data geometry
with fewer annotations. Country labels are anonymized, not random observations.

Retain current data definitions, missingness and endpoint-coverage tables,
2000-2021 default, planned four-category display calculation, and D1/A1-D3/A3
mappings. First introduce domain-task labels in Task Analysis. Dataset/publication
names and named interface elements use inline italics. Twelve native citation
links target five reference-entry bookmarks; five external source URLs remain live.

## Package preservation and verification

The builder copies the retained G1 DOCX and grafts only the intentionally changed
parts: body XML, black style overrides, updateFields setting, image/URL
relationships, image content types and core properties. Retain other parts,
including the theme, numbering, footer and custom XML, byte-for-byte.

Render and inspect every page after document edits. Check body/table text parity,
images, page numbers, references and citation destinations. Current report has
11 pages; sketches occupy pages 7-9 and references page 11. QA evidence is local
under `working/report-qa/` and excluded from the public repository.

## Earlier generated report and current final revision

The generated report pair at `output/report/group-assignment-02-proposal.docx`
and matching PDF is now the preserved previous version. The supplied final PDF
and its editable reconstruction are in `output/report/final/`, under the same
proposal basename. The user explicitly requested preserving the previous pair.
Do not overwrite it when importing the final PDF. Use `import_final_pdf.py` and
the separate `working/final-artifact.md` contract for that revision.

Older generated versions were removed during the earlier cleanup. The present
instruction to preserve both report pairs takes precedence. Do not add a version
suffix or rename files to final-report. Earlier editable sketches remain in
`working/sketches/`; their PNGs are in `output/sketches/`. Final hand-drawn JPEGs
extracted from the supplied PDF are in `output/sketches/final/`.
