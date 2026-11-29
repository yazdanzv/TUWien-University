# Repository audit — 21 November 2026

Baseline: `origin/main` and local `main` at `7663954`. The working tree was clean
and matched the freshly fetched remote. The scan covered all 148 tracked files
(113.48 MiB), exact content hashes, Python imports and entry points, README
commands, notebook generation, and ignore rules. Ignored environments, downloads,
course materials, and private group work were distinguished from tracked content.
This is a static dependency review, not proof that every possible external use
of a file has been identified.

## Cleanup applied

| Finding | Action | Reason |
| --- | --- | --- |
| 13 files in Assignment 2's `output/tools/report-qa*/` folders | Stop tracking; preserve local files and ignore these folders | Rendered page previews and intermediate PDFs; the final PDF is in `output/report/` |
| 2 files in Assignment 2's `output/tools/design-backup/` | Stop tracking; preserve local files and ignore the folder | Superseded Word/PDF layouts |
| 5 `.gitkeep` files in populated directories | Remove | Git already tracks other files beneath these directories |
| 2 Python build/export scripts beneath Assignment 2's `output/tools/scripts/` | Move to `working/scripts/`; update paths and README commands | Source code belongs with working files rather than generated output |
| Assignment 2 notebook located its root using an ignored course brief | Use the tracked build script as the marker; refresh the generated notebook | Makes root discovery work in the public copy without the local brief |
| Workspace ignore rules lacked notebook checkpoints and Office lock files | Add `.ipynb_checkpoints/` and `~$*` | Prevent temporary editor files from being added |

The 15 preview/backup files total **8,685,272 bytes (8.28 MiB)**. Two duplicate PDF
pairs were confirmed by SHA-256: the final PDF equals the design-rationale QA
copy, and the previous-layout PDF equals the initial QA copy. Other QA files
represent intermediate versions; they are not claimed to be identical.

All preview and backup files remain at their original local paths. The old
versions also remain recoverable from Git history after committing this cleanup.
This reduces the current tracked snapshot; it does not shrink Git history or
remove previously published content. The resulting tracked snapshot contains
129 files, including this audit.

Removed directory markers, relative to the workspace root:

- `2026-WS/information-visualization/assignments/group-assignment-01/working/.gitkeep`
- `2026-WS/introduction-to-semantic-system/assignments/.gitkeep`
- `2026-WS/introduction-to-semantic-system/assignments/assignment-01/submission/.gitkeep`
- `2026-WS/machine-learning/assignments/.gitkeep`
- `2026-WS/visual-data-science/projects/.gitkeep`

## Python review

No exact duplicate Python files were found. All **18 Python files are retained**;
none was established as redundant by the scan.

| Location | Files | Retained purpose |
| --- | ---: | --- |
| Information Visualization / Individual Assignment 1 / `working/scripts/` | 5 | `build_benchmark_figures.py` builds final figures; `svg_helpers.py` is imported by it; `build_report.py` authors the report; `inspect_dataset.py` checks source coverage; `explore_round_02.py` reproduces the documented candidate analysis |
| Information Visualization / Individual Assignment 2 / `working/scripts/` | 2 | `build_assignment.py` builds figures, derived tables, and the Word report; `export_notebook_and_markdown.py` generates the notebook and Markdown copy |
| Introduction to Semantic System / Assignment 1 / `report/` | 1 | `build_report.py` builds the report and ontology-derived diagrams |
| Green Decoupling / `src/` | 7 | Data preparation, analytical measures, dashboard, chart functions, desktop launcher, and two package initializers |
| Green Decoupling / `tests/` | 2 | Existing data and dashboard regression checks |
| Green Decoupling / `config/` | 1 | `build_prototype.py` is the documented macOS/Windows packaging entry point despite its historical name |

The Assignment 2 notebook repeats figure code intentionally: its exporter derives
those cells from the canonical build script. Removing either without changing
the documented workflow would remove a supported way to reproduce the figures.
Assignment 1's optional exploration and inspection scripts are also documented;
they have distinct roles and are small, so their lack of application imports
does not establish that they are obsolete.

## Material retained

- Final Word/PDF reports, ontology sources and baseline, figures, notebooks,
  analysis notes, plans, application code, tests, configuration, and provenance.
- Raw data snapshots. The group assignment's raw-data directory accounts for
  94.11 MiB, including a 27.24 MiB consolidated WDI convenience CSV alongside the
  original JSON responses. Its README explicitly documents both representations.
  Removing or excluding it would require a deliberate change to the published
  data workflow; original snapshots were preserved.
- The merged group CSV, which Assignment 2 reads directly, and the supporting
  filtered/derived tables. Generated does not automatically mean unnecessary.
- Empty-directory placeholders that still preserve the intended folder structure.
  The marker in Green Decoupling's read-only raw-source directory was also left
  untouched.
- Ignored local course handouts, lecture files, group submissions, environments,
  and build outputs. They do not contribute files to the origin snapshot.

## Validation

- Both relocated scripts were compared against their baseline text: only root
  and source-path lookups changed; analytical/report content remained unchanged.
- All 18 retained Python files parsed successfully.
- The relocated exporter ran successfully. Its Markdown output was unchanged;
  the notebook changed only its root-discovery marker.
- All six notebook code cells executed in an isolated assignment copy containing
  tracked source/data and no course handout. The paired samples remained 190 and
  182 economies; all four generated PNGs matched the existing figures byte-for-byte.
- Final reports and raw datasets were checked against baseline SHA-256 hashes.
  Untracked previews/backups were also checked for preservation; ignore rules
  were verified, and the staged diff passed whitespace checks.

The dashboard code was not changed or executed as part of this cleanup. No
history rewrite, commit, or push is part of this audit.
