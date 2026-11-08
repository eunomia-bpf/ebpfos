# Workspace and repository reorganization, 2026-11-03

## Question

Can finished inputs, experiment reports and one-off documents be organized
without disturbing active builds, current configurations or other lanes' work?

## Setup

REORG uses `main` in the shared `/workspaces/repository` checkout through the
existing non-Pi Coder SSH route. The rung3 Source compiler and performance
KVM work remain active. No measure command, compiler build or KVM is run here.

Experiment candidates have a finished analysis and CSV. Candidates with dirty
files, live processes, executable readers, configuration readers outside the
candidate set, or protected design/paper references stay at the top level.
The reader check is repeated to retain dependencies of retained directories.
Tracked Markdown links are rebased to their new locations; repository-relative
references are updated. Foreign document hunks remain uncommitted.

Input references were checked in the requested source/test/rung roots and
full-test function table, then refreshed against live use-case, performance,
verifier, pointer, test-cleanup, units and refusal configurations/code. Process
command lines, cwd, open files, mappings and environment path references were
checked without recording environment values. Links were traversed in the
repository, agent state, active results and in-use input trees, including
outgoing links of newly protected targets. Existing `IMAGE-inputs` and
`autobind-inputs` aliases retain their paths. UC1/UC2 and current verifier inputs
are preserved. [Input decisions](inputs.csv), [link edges](input-symlinks.csv)
and [per-tree completion times](input-scans.csv) retain the evidence.

## Results

| Operation | Result |
|---|---|
| Finished experiment directories archived | 211 |
| Input paths inspected / removed / retained | 50 / 19 / 31 |
| Code-directory moves | None; [proposals only](code-moves.md). |
| Code map | 9,186 bytes; old per-file map preserved in `archive/history/code-map-2026-11-03.md`. |
| Lessons | 5,911-byte entry index; original entries preserved in seven topic catalogs under `archive/lessons/`. |
| Finished one-off document | Cleanup proposal moved to `archive/history/`. |

[Move and retention table](archive.csv) lists each decision. The
[experiment index](../../../experiments/README.md) has one row per top-level directory.

The current `docs/acceptance-pocs.md` stays in place: protected
`docs/design/scale.md` still links to it as the current claim boundary. Moving
it would break that design link; no design edit or compatibility stub is added.
The main README now explains the layout. The paper and design files are untouched.

### Shared-index recovery

The long bulk publication restored an older cached index after other lanes
had advanced HEAD. Git status exposed 39 stale staged differences against the
new commits. The first comparison refused to touch 15 genuine new staged
PAPER files. At repair time 31 stale entries remained; each still exactly
matched the archive commit's older tree. A batched index-only update restored
those entries to the current HEAD, preserved every other index entry exactly,
and verified that HEAD did not move during replacement. Working files and
commit history were not rewritten. [Repair paths](index-repair.csv) record the
31 corrections; the 15 genuine staged files stayed with their owner. This was
a REORG publication race, not a project-code or experiment failure.

### Workspace OOM interruption

The container was OOMKilled at 05:10:37 UTC and automatically restarted at
05:10:39. REORG issued no restart. NUMS owns the catalog-reader incident in
`spark-manage/incident-logs/2026-11-03-ebpfos-catalog-memory-pressure.md`.
The PVC and reorganization drafts survived; `/var/tmp` audit intermediates did
not. No inputs had been deleted. Source and contributor work resumed through their
existing owners. Input evidence is rebuilt before any removal; pre-OOM
collection receipts remain distinct from post-recovery checks.

### Historical configuration follow-up

The first batch archived 151 directories. A further 60 finished
reports were referenced only by completed report configurations. Those
configurations have an analysis and CSV, clean owning reports, and no code or
test reader. Current readers are propagated through retained directories;
active rungs, testing inputs and protected documents keep their paths.
Historical references are rebound rather than treated as active runtime
configuration. The top-level index now has 92 directories.

### Removed input directories

| Directory | Reason |
|---|---|
| `/workspaces/CLEANUP-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/IMG-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/STORAGE-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/TESTCLEAN-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/allbpf-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/aotbisect-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/cleanup-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/compile2-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/conform-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/context-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/cover-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/ebpfos-callx-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/ebpfos-orgc-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/fm-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/layout-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/lnk-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/onecode-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/screen-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |
| `/workspaces/verify2-inputs` | No checked current code/config reference, live reader or link from an in-use tree. |

### Historical input-reference review

A strict post-removal text scan also found older `aot/a3b` and
`p-compiler/c5-varargs` records naming `aotbisect-inputs` and `compile2-inputs`.
The actual current test reference is the `p-compiler/c6/aot-results.csv` output;
there are no code/test callers to `a3b` or `c5-varargs`. The a3b record also
names aotall, v and wk inputs already retired before this run. These references
are historical replay metadata. Their paths do not assert current artifact
availability. The initial text-match warning and its caller review are
recorded separately from the passing collection result.

## Validation

- Baseline pytest collection: 2,483/2,772 collected, 289 deselected, exit 0.
- Archive step: collection passed; 2,483/2,773 collected, 290 deselected, exit 0.
  Moved-path git status was checked; relative Markdown destinations were checked against their original locations.

- Documentation step: collection passed; 2,483/2,773 collected, 290 deselected, exit 0.
  The original lesson text was split without dropping content; code-map history preserves its old contents with relative links rebased. Moved-document git status was checked.

- Proposal collection passed before OOM; the recovery retry also passed: 2,483/2,773 collected, 290 deselected.
- Initial post-recovery collection exited 3 on a missing Clang AST header. Restoring the matching `libclang-18-dev` 1:18.1.3-1ubuntu1 dependency repaired collection. Failed and passing receipts are separate in [validation.csv](validation.csv).

- Follow-up archive collection passed: 2483/2773 collected, 290 deselected. Moved-path Git status was checked.

- Input-removal collection passed: 2,483/2,773 collected, 290 deselected, exit 0. Moved/input-decision Git status was checked.

## Limits

A historical report can contain an incomplete scientific result even when its
recorded experiment is finished. Archival does not promote any claim to an
acceptance pass. Retention checks are conservative and describe this window;
future owners may still need a historical path; retired external artifacts may require rebuilding for a historical replay. Disk free-space samples include concurrent writers and are not attributed solely to this cleanup. Protected design documents,
`docs/paper/`, active inputs and unrelated drafts are preserved.

## Conclusion

Finished reports are grouped by family; current readers keep their paths.
Input cleanup and documentation are complete. Code moves remain proposals pending final numbers. Code under
`tools/` and `runtime/` stays in place while final numbers are pending.

## Project organization continuation

The follow-up question is whether project entry points, the implementation
schedule and loose compiler files can be organized without changing execution
behavior. Results were checked against `docs/results-index.md` and the live
A/B table, including rung3 composition completion at 2026-11-03 07:33 UTC.

| Step | Result | Limits |
|---|---|---|
| Project README | Current AOT pipeline, separate A/B results, layout and the existing Make/pytest recipe path | Rungs 1/2 pass; rung3 composition passes but A/B remain pending; full-image live replacement remains open |

Collection passes (236 selected, 525 total, 289 deselected) after the README
change. This is a collection check on the current shared tree, not execution
acceptance or a comparison of the other lanes' ongoing test consolidation.
The README was clean before this change; only REORG paths are committed.

The implementation schedule is now 8,928 bytes, reduced from the 79,496-byte
working document. Its completed mechanisms, live acceptance and unassigned
backlog are separate. The complete committed predecessor is archived at
`docs/history/implementation-2026-11-03.md`, with relative links rebased.
The pre-existing lane draft (9 inserted/10 removed lines at the first check)
is preserved as an unstaged difference in that archive, rather than included
in the REORG commit. The 07:50 UTC handoff assigns AOT live replacement to LIVE;
temporary LINK/NUMS keeps runtime repair/measurement. No full runtime/live pass
is inferred. Collection passes again (197 selected, 486 total, 289 deselected)
while the other lanes continue their test consolidation.

AGENTS.md audit: one retired route-order sentence and one superseded resource
threshold are listed in `agents-stale.md` for the coordinator. Referenced
document paths and the publication helper still exist; the lessons index keeps
its Must read entry. AGENTS.md and protected designs are unchanged. Collection
passes (237 selected, 526 total, 289 deselected).

Loose-file verification passes: three shell syntax checks, BTF registry/help,
LLVM18 syntax checks for relocated owner analysis and variadic ABI, and a real
source-return-types plugin build through the moved driver recipe. `free -g`
showed 26 GiB available before these small serial checks. No kernel link,
full compiler run, KVM execution or measurement was started. Collection passes
(243 selected, 532 total, 289 deselected), and git status was inspected on every
moved old/new path. Existing shared host tests continue under their own owner.

The continuation concludes with current entry points and a short implementation
schedule, an untouched coordinator-owned AGENTS.md, and the six safe loose-file
moves. Deferred source/header paths remain recorded in `componentizer-files.csv`
and `code-moves.md`; their live consumers and foreign drafts are the boundary
for further moves in this turn.

Follow-up review of the repeated organization request found no README/status
regression (the implementation index remains 8,928 bytes). Source identity's
header is now committed, but both migration consumers adopt it only in foreign
working drafts, with no corresponding include in HEAD. Its existing defer
reason is corrected in the inventory; no additional file move or source edit
was made. Current rung3 preparation and reproducibility image/tool builds
remain active. The original four organization commits and their validation
remain the delivered changes; caller integration is the remaining dependency.

The follow-up collection passes (244 selected, 533 total, 289 deselected).
The BTF pass draft has also landed; its retained root path is now classified
as a compiler/image dependency rather than foreign work. No large build or
KVM job was started, and all REORG checks have ended.


### Current organization after the disk priority

The remaining question was which documentation and loose interfaces could
be updated while current Source/export jobs and foreign drafts continued.
README now uses REPRO's single default source-to-A/B command and the shared
Make/pytest test path. The implementation index remains under 10 KB, uses the
current rung3 export state and results-index scope, and keeps the original
implementation history and its foreign working draft untouched. Both AGENTS
findings were fixed by the coordinator and are marked resolved in the audit;
REORG has made no AGENTS or protected-design edit.

| Result | Current outcome |
|---|---|
| Default entry point | README aligned with `tools/aot/README.md`; no measurement command executed |
| Implementation | Rung1/2 complete; rung3 export active with A/B pending; fresh REPRO Source and runtime/live work remain unaccepted |
| AGENTS audit | Both earlier findings resolved; no remaining retired-path/tool instruction found |
| Loose interfaces | 19 of the original 33 moved, 2 intentional root entry points, 12 deferred by foreign callers/current inventory |
| Validation | Three LLVM18 header syntax checks, actual source-return plugin build and existing linker-alias adapter pass; collection 230/519, 289 deselected |

No compiler body or runtime behavior changed. Current profiles, configured
inputs, active jobs and historical diagnostic coordinates remain in place.
The [file inventory](componentizer-files.csv) and [move record](code-moves.md)
record the remaining integration boundary, rather than assuming that an old
PID still owns every deferred path.

The subsequent recheck found the binding-domain translation unit clean, so
its unchanged interface moved into discovery with four clean caller/config
references. The real existing reader rebuild and collection pass. Remaining
runtime callers and refusal coordinates still have foreign edits, so the
translation unit keeps its path. README and the short schedule have not
regressed; AGENTS is unchanged since the resolved audit.

### Rung3 acceptance update

The live rung table at 14:12 UTC and canonical `A-status.json` now record
successful complete KVM export and canonical A (exit 0, 3731.260162 seconds).
The final manifest is published. The subsequent 14:45 UTC table and
`B-status.json` record B exit 1 after 415.139903 seconds: the repaired AOT47
links successfully, then faults in `virtqueue_add` during device initialization;
Native36 completes. README and the short schedule now distinguish completed A
from the failed B and remaining repair/boot comparison. The subsequent
15:40 UTC table identifies an old-JIT singleton recursive-call relocation as
the B47 cause. Original acceptance receipts are retained under
`full-source/native36-original-acceptance/`; current-JIT full export now runs
against the same source/programs/native oracle. Its new full manifest and B
remain pending, so the current pages distinguish that refresh from original A. The results index's
rung3 entry still describes the earlier native input control; that report
is not promoted to AOT boot evidence. No build or measurement was repeated.
The original 33-file grouping remains 10 moved, 2 root entry points and
21 deferred by current foreign source/caller/inventory edits.

### Completed LIVE attempt remains short of publication

The current LIVE report in commit `15f7f95642` closes the full repaired
Native2/AOT4 attempt: matching boot parity passed, but target binding for
`entry_prepare` failed with ENOENT before publication. The short implementation
index now links that report and records the completed failure rather than an
unresolved retry. It makes no replacement or rollback acceptance claim.
README's open full-image live status remains accurate. No new job was started;
all 21 deferred organization items still depend on foreign drafts.

### Clean BTF storage interfaces grouped

Two more interfaces moved unchanged into `tools/componentizer/btf/` after
their caller drafts landed. Eleven clean include callers and the C5 production
config were updated after native command/fd/map checks found no reader. The
existing array-layout executable rebuilt and passed 13 controls; the tail
reader rebuilt but its fixture-less invocation returned usage status 2, so no
tail execution pass is claimed. Collection passes (230/519, 289 deselected).
Historical source-dependency snapshots retain original coordinates. The
[move record](code-moves.md) and CSV now separate 12 moved files, 2 root entry
points and 19 deferred integrations; the clean image-types header still has a
dirty pass caller. No running build, configured input or C++ body was changed.

### Native storage and compiler-function interfaces grouped

The next four clean interfaces moved into the existing component-link and
native-source modules, with thirteen clean include callers. Their generic
C++ definitions are unchanged apart from relative includes. Current process
commands, mapped files and open-file inodes showed no reader. All 12 existing
compiler-local identity cases and 95 scalar storage checks pass, and the real
typed-storage binder builds as ELF; collection passes (230/519, 289 deselected).
Peak child RSS is 761,132 KiB, with 21 GiB available before these serial checks.
The original inventory now has 16 moved, 2 root entry points and 15 deferred;
remaining source/caller drafts stay with their owners. Full KVM execution and
measurement were not repeated. The current README, short schedule and AGENTS
audit retain their already-published acceptance boundaries.

### Shared section interface grouped

The unchanged native-section interface moved to its existing `sections/`
module after all seven include callers became clean. Fresh command/fd/map
checks found no reader, and the current refusal inventory has no coordinate
for this header. The actual section reader and whole-kernel batch-unit tool
rebuilt as ELF; collection passes (230/519, 289 deselected). Peak child RSS
was 854,288 KiB with 19 GiB available. These host builds make no KVM or
behavioral claim. The inventory now has 17 moved files, 2 root entry points
and 14 deferred. Newly clean BTF files still have other dirty consumers;
the CSV now records their actual caller dependencies. No running input path,
C++ body, protected document or other lane draft changed.

### BTF debug and object-layout integration grouped

Two more BTF interfaces moved into `btf/` after all 37 code/fixture callers
became clean. An initial scan found actual compiler readers; both finished
before a fresh scan cleared the move. C++ bodies remain unchanged apart from
includes. Existing array-layout (28 controls) and native-storage-member
controls pass after rebuilding, and collection passes (230/519, 289 deselected).
Peak child RSS was 333,532 KiB, with 18 GiB available before the serial checks.
The original inventory now has 19 moved, 2 root entry points and 12 deferred.
Current native-readonly caller drafts still prevent moving the image-types
interface. Historical source snapshots and all running inputs stay unchanged;
no KVM or whole-image acceptance is inferred from these host controls.

### Fresh Source terminal result reflected in the short index

REPRO's committed `0600a5a78c` report records the latest full Source attempt
ending on a missing queued scratch input, without a complete Source manifest
or A/B result. README and the short schedule now link that report and identify
the queued-input durability repair, rather than describing Source as still
compiling. Retained rung passes stay separate. No compiler/verifier/JIT verdict
is inferred from missing scratch, and no build or measurement was repeated.
The remaining twelve loose files still depend on other lanes' drafts.

## Disk-pressure priority

The separate disk-recovery question, bounded size scans, process/reference
checks, per-file removal reasons and final target status are in
[disk-20261103.md](disk-20261103.md), with the small
[removal ledger](disk-20261103.csv). That record owns the disk outcome;
organization work does not override its retained-input and owner boundaries.

### Direct cleanup for limited owners

The question was whether unused children in seven owner input roots could
restore 100 GB free. The [disk ledger](disk-20261103.md) records process/config/link checks, reproduction basis, byte tables
and limits. All 548 immediate children were checked with bounded `du`;
56,070 unused compiler/build products totaling 26,716,880,896 allocated bytes
were removed. The current ladder uses `compiled-lazy`; obsolete partial
compiler binary products were retired while native inputs and all receipts
remain. AOTDEMO compiler originals were retired while lowered IR remains.
Collection passed: 230/519 collected, 289 deselected. The 100 GB target
remains unmet at this checkpoint; currently referenced inputs are retained.

### Rung4 preparation distinguished from acceptance

The organization recheck asked whether the short current-work index still
matched the committed rung recipes and live commands. IMAGE commit
`213b544594` updates rung4 to retained Native37 Source compilation and a
matching export engine; its Source process is active. The live rung table's
18:14 UTC rung3 entry predates that 18:39 UTC preparation commit. README and
the short implementation index now record both, with no completed rung4 A/B
claim. The old rung4 analysis remains a native-input control, not a new result.

| Check | Outcome |
|---|---|
| Rung4 current work | Source compilation/export-engine preparation active; A/B pending |
| Rung3 acceptance | Original A retained; current-JIT refresh and repaired B remain open |
| Remaining file grouping | 19 moved, 2 root entry points, 12 deferred by foreign source/caller/inventory edits |

This change records current work without starting a build or modifying another
lane's recipe, result report or rung table. No running path was moved and no
execution acceptance is inferred from a command or configuration. Collection
validation is recorded in validation.csv.
