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

## Results

| Operation | Result |
|---|---|
| Finished experiment directories archived | 211 |
| Input cleanup | Symlink/input checks still running; nothing deleted yet. |
| Code-directory moves | None; [proposals only](code-moves.md). |
| Code map | 9,186 bytes; old per-file map preserved in `docs/history/code-map-2026-11-03.md`. |
| Lessons | 5,911-byte entry index; original entries preserved in seven topic catalogs under `docs/lessons/`. |
| Finished one-off document | Cleanup proposal moved to `docs/history/`. |

[Move and retention table](archive.csv) lists each decision. The
[experiment index](../README.md) has one row per top-level directory.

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

## Validation

- Baseline pytest collection: 2,483/2,772 collected, 289 deselected, exit 0.
- Archive step: collection passed; 2,483/2,773 collected, 290 deselected, exit 0.
  Moved-path git status was checked; relative Markdown destinations were checked against their original locations.

- Documentation step: collection passed; 2,483/2,773 collected, 290 deselected, exit 0.
  The original lesson text was split without dropping content; code-map history preserves its old contents with relative links rebased. Moved-document git status was checked.

- Proposal collection passed before OOM; the recovery retry also passed: 2,483/2,773 collected, 290 deselected.
- Initial post-recovery collection exited 3 on a missing Clang AST header. Restoring the matching `libclang-18-dev` 1:18.1.3-1ubuntu1 dependency repaired collection. Failed and passing receipts are separate in [validation.csv](validation.csv).

- Follow-up archive collection passed: 2483/2773 collected, 290 deselected. Moved-path Git status was checked.

## Limits

A historical report can contain an incomplete scientific result even when its
recorded experiment is finished. Archival does not promote any claim to an
acceptance pass. Retention checks are conservative and describe this window;
future owners may still need a historical path. Protected design documents,
`docs/paper/`, active inputs and unrelated drafts are preserved.

## Conclusion

Finished reports are grouped by family; current readers keep their paths.
Input cleanup and the documentation steps continue separately. Code under
`tools/` and `runtime/` stays in place while final numbers are pending.
