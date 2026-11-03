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
| Finished experiment directories archived | 151 |
| Input cleanup | Symlink/input checks still running; nothing deleted yet. |
| Code-directory moves | None. |

[Move and retention table](archive.csv) lists each decision. The
[experiment index](../README.md) has one row per top-level directory.

## Validation

- Baseline pytest collection: 2,483/2,772 collected, 289 deselected, exit 0.
- Archive step: collection passed; 2,483/2,773 collected, 290 deselected, exit 0.
  Moved-path git status was checked; relative Markdown destinations were checked against their original locations.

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
