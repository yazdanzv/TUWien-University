# Incoming final PDF conversion contract

Authoritative source PDF: `output/report/final/group-assignment-02-proposal.pdf`
SHA-256: `fc87fbd3f2106ae195808f0da21dcff9e92344979164c2865a95e099450d3fae`; 11 pages, 8 portrait and 3 landscape.
Retained editable reference: `output/report/group-assignment-02-proposal.docx`
SHA-256: `67eb4487cf98a6887c500f41cd3f3d05cc9dc5955158d479595faca9d9fbbf7d`. Its pages and formatting were inspected during prior authoring; the new PDF has now been read completely and visually reviewed. New PDF controls text and figures; the earlier DOCX provides editable native structure.

## Geometry and native roles
Letter portrait 8.5 by 11, landscape 11 by 8.5 on pages 7-9. Margins .75 in top/bottom and .85 in sides. Arial 11 pt body, Justify Low, 259/240 line spacing and 6 pt after; source black Calibri title/headings, table 9.5 pt and captions 9.5 pt. Preserve pPr and rPr. Footer PAGE field, sections, all tables and citations remain native/editable. Footer cache refresh on open is already set. Preserve other typography and body/table content from existing reference.

## Authorized slots
Patch four existing paragraph spans in document.xml: overview ending; A1 target to features; interface introductory phrase; hand-drawn digital sketch wording. Insert the supplied new coverage paragraph after the existing completeness/denominator paragraph in Section 2.5. Preserve this supplied text as written, including review issues; do not silently correct it. Replace the three figure slots with their actual JPEG image payloads extracted from the source PDF, not older diagram assets. Geometry (width by height in points): 701.13 by 404.9, 590.19 by 452.6, 669.55 by 414.7. First figure heading has 2 pt before; other figure heading roles retained. Preserve table/caption text, shape IDs and hyperlink anchors. Output can have minor renderer-dependent text reflow; all source text must match after normalizing PDF extraction whitespace.

## Package preservation
Copy the existing DOCX. Allowed edits: document.xml, three image relationship targets, image content type, core modified date and three image replacements. All other package parts byte-preserved. Five external URLs and 12 internal citation links preserved. Source figure JPEGs embedded unmodified. Keep both earlier report files and the supplied PDF unchanged. Write the new pair under output/report/final/ with the established proposal basename. No user source content is corrected during conversion; submission recommendations are separate.

## Delivery gates
All pages rendered/inspected; source and generated text verified, including all added text and all table cells. Check figure aspect/sizing, pagination, clipping, references and link destinations. Previous report/PDF hashes unchanged. The source PDF is retained byte-for-byte as the final PDF; the generated DOCX is editable. Record discrepancies and submission readiness separately.
