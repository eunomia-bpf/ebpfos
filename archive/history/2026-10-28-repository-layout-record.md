> Historical snapshot before the October 28 documentation organization.
> Current guidance: [documentation index](../../docs/README.md). Original claims and evidence retain their dated scope.

# Repository layout

This one-time organization follows the [2026-10-17 prototype review](2026-10-17-prototype-review.md).
Its A/S/N classifications describe adoption of a mechanism, not whether its
experiment succeeded. The [path catalog](repo-layout-prototypes.csv) retains
all 717 reviewed prototypes and their original and current locations.
The repository's existing workflow, safety and evidence rules remain in
[CONTRIBUTING.md](../../CONTRIBUTING.md); this page owns placement and size guidance.

## Target layout

| Location | Contents |
|---|---|
| `tools/`, `runtime/`, `cmd/`, `components/`, `contracts/` | Product compiler, compiled runtime, commands and component interfaces; small test inputs accompany their implementation. |
| `kernel/` | The pinned Linux submodule, managed independently. |
| `tests/`, `configs/`, `scripts/` | Focused controls, build configurations and shared host orchestration. |
| `archive/experiments/proto/<name>/` | Adopted-mechanism controls and new work not yet classified by a review. |
| `archive/experiments/proto/archive/<theme>/<name>/` | Reviewed superseded (S) and not-adopted (N) prototypes, with source, analysis and small extracts together. Archive status does not authorize restoring abandoned architecture. |
| `experiments/proto/INDEX.md` | Theme-grouped navigation and reviewed status, including new work separately labelled unreviewed. |
| `experiments/<workstream-or-study>/` | Active integration/evaluation studies and their adjacent analyses and CSV extracts. |
| `docs/` | Current architecture, plan, idioms, navigation and maintainer instructions. |
| `docs/lessons.md`, `archive/lessons/` | The lessons entry point and one record per trap; repeated instances share a lesson with dated evidence sections. |
| `archive/history/` | Dated decisions, retired routes, historical analyses and retained evidence extracts. Existing cited extracts remain addressable. |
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

CSV key extracts use the existing 1,000,000-byte maximum in CONTRIBUTING.md. Keep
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
follow CONTRIBUTING.md; moving raw out of the tracked tree does not justify deleting
its only copy. Preserve every lesson's evidence and scope when merging it,
and change its individual index entries and incoming links together. Keep the
Must read list and the grouped catalog in `docs/lessons.md` as the entry point.

## Measurement and work record

Host filesystem and source diagnostics only: no verifier, prototype execution
or KVM experiment was run. Raw measurements and work records live in
`results/repo-layout-20261017/`. The adjacent [sizes](repo-layout-sizes.csv),
[largest paths](repo-layout-largest.csv) and [prototype catalog](repo-layout-prototypes.csv)
are the small committed extracts. The initial snapshot is
`88b9379c799c7eaf01b603c3ec15bc1072e42795`; other workstreams continue committing,
so final totals also reflect their independently published work.

Initial tracked regular-file content totals **11,403,285,569 bytes / 60,605
files** (submodule, directory symlinks and ignored files excluded). `docs/`
accounts for **10,638,543,198 bytes / 32,330 files**, of which
`archive/history/data/` is **10,455,990,424 bytes**. `experiments/` accounts for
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

The completed batches and final before/after measurements follow below.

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
Each has an identical primary table under `archive/experiments/eval/`; the small cleanup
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

## Completed batches and validation

The seven themed archive commits retain **711 S/N prototypes** (270 loops,
23 typed-memory, 158 native-ABI, 14 dispatch, 116 runtime, 75 process-version
and 55 performance). Six A controls remain at the top level. The
[prototype index](../../experiments/proto/INDEX.md) covers all 717 reviewed
controls; two untracked README-bearing additions were left in place without
assigning them an adoption status or committing their owners' work.

The [validation extract](repo-layout-checks.csv) retains host check counts:
1,411 Python files parse; 750 repository roots, 228 relative includes and
87 enumerated plugin paths resolve; three mirrored-source C++ syntax checks
and three existing guest-consumer host tests pass. All **5,388 prototype CSV
blobs** match their original Git objects. All 112 consolidated/moved tables
match their retained copies; the 28 untracked raw copies remain intact.
The Markdown pass examines **105,050 links**, with no new missing local target,
no missing relocated baseline target and no missing prototype-index target.
It corrects twelve copied historical report links whose relative bases were
wrong; the initial failure list remains in raw diagnostics. Existing missing
historical raw output remains missing and is not claimed as rechecked.

`CONTRIBUTING.md`, `docs/design.md` and `docs/native-set.md` are **byte-for-byte
unchanged**. The Must read list is unchanged, and all 1,337 surviving lesson
Markdown records are indexed. The one-time task is complete; no new product
behavior, verifier admission or KVM execution is claimed.

## Before / after sizes and counts

The first column is the initial tracked-file filesystem observation; the last
column is the final observation, including this report and its intended
extracts. Sizes are logical file bytes, not Git pack size or allocated disk
space. The submodule, ignored output and directory symlinks are excluded.
Other workstreams committed during organization, so the overall delta includes their
new files and edits. Renaming prototypes preserves their data; source path and
navigation repairs add a small amount of text. Git history is retained.

| Scope | Before bytes | After bytes | Before files | After files |
|---|---:|---:|---:|---:|
| All tracked regular-file content | 11,403,285,569 | 11,385,212,411 | 60,605 | 60,627 |
| `docs/` | 10,638,543,198 | 10,581,399,393 | 32,330 | 32,217 |
| `experiments/` | 750,509,734 | 789,565,283 | 26,375 | 26,508 |
| `archive/history/data/` | 10,455,990,424 | 10,399,797,770 | — | — |
| `archive/lessons/` | 8,711,147 | 8,757,804 | — | — |
| `archive/experiments/proto/` | 211,560,445 | 211,736,696 | — | — |

| Directory / content count | Before | After |
|---|---:|---:|
| Reviewed prototypes at the top level | 717 | 6 |
| Reviewed prototypes in themed archive | 0 | 711 |
| All reviewed prototype records retained | 717 | 717 |
| Top-level README-bearing prototype directories, including untracked work | 719 | 8 |
| Files in `archive/lessons/` | 1,350 | 1,342 |
| Lesson Markdown records | 1,345 | 1,337 |

The task removes **57,482,030 bytes of redundant tracked table copies**:
56,287,240 bytes in 84 duplicate historical CSV files, plus 1,194,790 bytes in
28 uncited generated copies moved out of git. Each still has an identical
tracked table; the moved copies also remain under the cited untracked results
path. About **10.4 GB of cited historical data remains**, deliberately retained
under the evidence rule. No raw result is deleted. Complete top-level counts
and independently ranked docs/experiment file leaders are in the adjacent
size and largest-path extracts. Final observation: `2026-10-17T08:09:40.702378+00:00`, after source
commit `771df893c42b` and before the final documentation publication.

## Current organization (2026-10-25)

The staged code map in [design.md](../../docs/design.md#current-staged-plan-supplement-2026-10-25) is the source for this pass. Evaluation code now lives in [tools/eval](../../tools/eval/README.md); experiment reports stay at their existing paths. [Evaluation move and checks](../archive/experiments/org-20261025/eval/analysis.md) records the original test failures and both frozen-list comparisons.

The single guest module is [tools/kvm_guest.py](../../tools/kvm_guest.py): owned launch, transport/export, independent arms and configured commands. The runtime pipeline imports it. [Guest consolidation and checks](../archive/experiments/org-20261025/guest/analysis.md) records four KVM transport/lifecycle controls and the frozen-list replay.

Runtime code is grouped under `runtime/link`, `runtime/process`, `runtime/native`, `runtime/measure` and `runtime/tests`. Shared host controllers, headers and compiled support are under `runtime/link`. [Runtime navigation](../../runtime/README.md) and the [move/check report](../archive/experiments/org-20261025/runtime/analysis.md) cover imports, build paths, retained data and both frozen lists.

[implementation.md](../../docs/implementation.md) now contains the current ordered phase and active handoffs. The [prior plan](2026-10-25-implementation-before-organization.md) preserves the full earlier text; historical section references follow it. [Plan move/check report](../archive/experiments/org-20261025/implementation/analysis.md). Componentizer tests remain in their existing locations until `P/STOP` exists.

The kernel view implementations now share `kernel/kernel/ebpfos/views.c`; unused `step_scope` is removed, while tracked consumers retain the other handle files and `admission.c` stays unchanged. Matching full builds and current task/file/handle KVM controls pass. Both frozen cohorts have identical before/after admission and publication verdicts, with two shared failing batches explicitly retained. [Kernel move/check report](../archive/experiments/org-20261025/kernel-views/analysis.md).

The design supplement's code map, tools layout and adjacent references now name those organized paths; its original design text is unchanged. [Design path/check report](../archive/experiments/org-20261025/design-paths/analysis.md). The remaining componentizer test move requires the actual `P/STOP` file, which is absent at this handoff.


The ABI description pass is under [tools/componentizer/abi](../../tools/componentizer/abi/abi_debug_pass.cpp). Its public pass name and artifact name are unchanged; current builders and archive replay paths follow the move. [Compiler ABI organization/checks](../archive/experiments/org-20261025/compiler-abi/analysis.md) records the whole-source comparison, both frozen lists and the existing nonintegral-pointer control failure.

After `P/STOP`, 55 compiler-root test/helper files moved into `tools/componentizer/tests`; active paths and 48 stage-local helper consumers were updated together. The 40 paired script runs have unchanged results (15 pass, 25 fail with the supplied current tools), all 468 assertions remain, and both frozen plan cohorts lose zero names. [Test move/check report](../archive/experiments/org-20261025/componentizer-tests/analysis.md). This organization pass is complete; `ORG/STOP` records the handoff to dyn link completion.
