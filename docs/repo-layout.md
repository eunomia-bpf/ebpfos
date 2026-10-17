# Repository layout

This one-time organization follows the [2026-10-17 prototype review](poc-review-2026-10-17.md).
Its A/S/N classifications describe adoption of a mechanism, not whether its
experiment succeeded. The [path catalog](repo-layout-prototypes.csv) retains
all 717 reviewed prototypes and their original and current locations.
The repository's existing workflow, safety and evidence rules remain in
[AGENTS.md](../AGENTS.md); this page owns placement and size guidance.

## Target layout

| Location | Contents |
|---|---|
| `tools/`, `runtime/`, `cmd/`, `components/`, `contracts/` | Product compiler, compiled runtime, commands and component interfaces; small test inputs accompany their implementation. |
| `kernel/` | The pinned Linux submodule, managed independently. |
| `tests/`, `configs/`, `scripts/` | Focused controls, build configurations and shared host orchestration. |
| `experiments/proto/<name>/` | Adopted-mechanism controls and new work not yet classified by a review. |
| `experiments/proto/archive/<theme>/<name>/` | Reviewed superseded (S) and not-adopted (N) prototypes, with source, analysis and small extracts together. Archive status does not authorize restoring abandoned architecture. |
| `experiments/proto/INDEX.md` | Theme-grouped navigation and reviewed status, including new work separately labelled unreviewed. |
| `experiments/<lane-or-study>/` | Active integration/evaluation studies and their adjacent analyses and CSV extracts. |
| `docs/` | Current architecture, plan, idioms, navigation and operator instructions. |
| `docs/lessons.md`, `docs/lessons/` | The lessons entry point and one record per trap; repeated instances share a lesson with dated evidence sections. |
| `docs/history/` | Dated decisions, retired routes, historical analyses and retained evidence extracts. Existing cited extracts remain addressable. |
| `results/<run>/` | Untracked raw output and generated bulk data. Committed analyses describe retained or retired raw and link adjacent CSV key data. |
| `.build/` | Untracked build products, temporary compiler inputs and caches. |

Archive themes follow the review: `loops`, `typed-memory`, `native-abi`,
`dispatch`, `runtime`, `process-versions` and `performance`. Moving a prototype
also moves its internal documentation links, relative includes, neighboring
fixture references and repository-root discovery. Update incoming citations
in the same commit. Immutable commit URLs and captured source-coordinate
strings in historical evidence describe the old snapshot; the path catalog
provides their present location without rewriting those observations.

## Size and maintenance

CSV key extracts use the existing 1,000,000-byte maximum in AGENTS.md. Keep
analyses and source fixtures next to those extracts; paginate only genuinely
needed key rows, rather than retaining an entire generated dump in many pages.
Use 1 MB as the review threshold for other committed generated files and
100 KiB as the review threshold for an individual narrative: split navigation
or move dated detail into history when that improves reading. These are
organization guidelines, not new build/admission gates. Existing cited
historical evidence is reviewed before relocation or compaction.

Generated IR, images, object files, native executables, build logs, caches and
full machine inventories belong in `.build/` or raw `results/`, not in docs.
Handwritten `.ll` regression fixtures remain source. Raw retention and deletion
follow AGENTS.md; moving raw out of the tracked tree does not justify deleting
its only copy. Preserve every lesson's evidence and scope when merging it,
and change its individual index entries and incoming links together. Keep the
Must read list and the grouped catalog in `docs/lessons.md` as the entry point.

## Measurement and work record

Host filesystem inspection only: no compiler, verifier or KVM experiment is
claimed. Raw measurements and work records live in
`results/repo-layout-20261017/`. The adjacent [sizes](repo-layout-sizes.csv),
[largest paths](repo-layout-largest.csv) and [prototype catalog](repo-layout-prototypes.csv)
are the small committed extracts. The initial snapshot is
`88b9379c799c7eaf01b603c3ec15bc1072e42795`; other lanes continue committing,
so final totals also reflect their independently published work.

Initial tracked regular-file content totals **11,403,285,569 bytes / 60,605
files** (submodule, directory symlinks and ignored files excluded). `docs/`
accounts for **10,638,543,198 bytes / 32,330 files**, of which
`docs/history/data/` is **10,455,990,424 bytes**. `experiments/` accounts for
**750,509,734 bytes / 26,375 files**; prototypes occupy **211,560,445 bytes**.
There are **717 committed reviewed prototype directories**, plus two untracked
README-bearing additions at inspection, and **1,350 lesson-directory files**.
The complete top-level table and largest files/directories are in the linked
extracts. Allocated working-tree sizes are different: approximately 10 GiB
`docs/`, 808 MiB `experiments/`, 1.9 GiB `kernel/`, 5.3 GiB `.build/`,
21 GiB `results/` and 2.3 GiB `.git/`; these include concurrent ignored work.

An exact-content scan of lesson and historical-data files found **77 duplicate
groups / 56,287,240 repeated bytes**, all in retained historical data. Many
large files are generated evidence pages, mostly about 950 KB each; page size
alone does not make their combined volume small. Existing analyses cite these
pages, so the cleanup distinguishes navigation/data duplicates from uncited
bulk rather than inferring that all old data is disposable.

Batches and final before/after counts will be recorded below after validation.

## Lesson consolidation

Eight overlapping pairs now share their existing lesson: effectful step/group
outlining, effectful group/remainder timing, local counter width, emitted byte
counter width, optional-loop elimination, ordinal strength reduction, static
dispatch work exhaustion, and scalar/volatile grouping. Each original record
retains its complete prose, evidence, limitations and related links; distinct
scalar/pointer and load/timing controls are not combined into one result.
The [lesson map](repo-layout-lessons.csv) records the eight moved records and
their stable anchors. Incoming links and the individual catalog entries were
updated in the same commit. `docs/lessons.md` remains the entry point, its
28-entry Must read list is unchanged, and its unrelated entries are preserved.

## Generated data and build-artifact audit

The [data cleanup extract](repo-layout-data.csv) records every affected file,
its retained identical table, row count and bytes. The historical-data scan
found 77 exact-content groups; duplicate CSV copies are consolidated onto the
most-cited retained copy, with incoming document citations updated together.
No distinct measurement row is discarded. Historical captured strings inside
other CSV evidence remain original source observations. Inventory/retirement
CSV navigation columns are updated too, so index regeneration retains the
current targets without changing measurements or raw-retirement records.

Uncited generated evaluation-table copies under the WK historical progress
directory were moved intact to
`results/repo-layout-20261017/generated/docs/history/wk-runs/wk-runtime-progress-20261015/`.
Each has an identical primary table under `experiments/eval/`; the small cleanup
extract records that retained location. Original readback analyses still
describe their actual saved-data replays, not new executions. Numbered source
manifest and blocking-callee parts mentioned collectively by their analyses
remain in git even where an exact-basename search did not find a citation.

All tracked regular files were checked for ELF and archive magic, and tracked
filenames for object files, libraries, bytecode, cache files and build logs.
No stray tracked compiled build output was found. The `.ll` files are explicit
source/regression fixtures and remain. Ignored `.build/`, active raw results
and the kernel submodule are untouched. The stale October11 rebase metadata
contained only an `autostash` reference, with no active rebase steps; it was
preserved at `.git/rebase-residue-20261017/` so required pulls can proceed.
