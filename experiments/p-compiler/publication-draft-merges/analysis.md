# Preserve both draft layers during upstream integration

## Question

Can the existing publication helper integrate non-conflicting incoming edits
with staged and unstaged changes in the same file, without publishing drafts
or weakening its refusal of real conflicts?

## Setup

The tested compiler change `2979174d95` could not be pushed: the required
`integrate_remote` helper refused an incoming document edit because the same
file had a foreign draft. A focused fixture reproduces the broader problem
with disjoint incoming, staged and unstaged edits to one document. The recorded
old helper rejects that fixture before integration.

The existing `tools/eval/whole_image/publication.py` now snapshots the staged
tree and tracked working changes in its existing private index. Unreferenced
Git commit objects provide exact merge bases: Git merges incoming history
with the staged tree, then merges the unstaged layer against that result.
Both merges finish before any working file changes. The existing worktree-aware
`read-tree` operation updates working files, and the merged staged tree becomes
the shared index. Only the actual incoming history enters HEAD; synthetic
merge inputs and draft trees do not enter published history. No branch,
worktree, clone, stash, reset or second publication pipeline is introduced.

The existing integration test methods are extended rather than adding a new
test method. They check clean-file refresh, independent edits in both layers
of one file, divergent history, and actual staged/unstaged conflicts. Conflicts
must leave HEAD, index entries and working content untouched.

The same test class executes with real Git inside KVM using the existing
`tools.kvm_guest.guest` launcher. It reuses the prepared Python 3.12 runtime,
host Git/libraries and Linux 7.1.8+ #10, October 30 14:56:54 UTC 2026. The guest
uses host CPU, four vCPUs and 2048 MiB. Its fresh fixture repositories and bare
remote stay inside the guest filesystem; this repository is not cloned.
Source files come from the shared working checkout, not a clean source cohort.
[config.json](config.json) retains exact inputs, launch text and host commands.

## Results

| Control | Result | Raw evidence under `results/asm/` |
|---|---|---|
| Recorded old helper with disjoint same-file edits | Expected failure | `publication-draft-merge-before-retry.log` |
| Current incoming/staged/unstaged merge and clean-file refresh | Pass; drafts retain their respective layers | `publication-draft-merge-unit.log` |
| Divergent history and true staged/unstaged conflicts | Pass; history retained, conflicts leave state unchanged | Same host log |
| Same controls with real Git in KVM | Pass | `publication-draft-merge-kvm-retry/integration/tests.log.gz` |
| Actual shared role-table conflict | Refused before any automatic working-file update | `module-extraction-isolation-integrate-draft-merge.log` |
| Explicit role-table resolution and subsequent integration | Pass; pending drafts remain uncommitted | `module-extraction-isolation-role-resolution.log` |
| Reconciled existing dirty-divergence publication test and related controls | Pass; histories and draft layers retained, drafts excluded from pushed content | `publication-dirty-divergence-reconciliation-unit.log` |
| Reconciled divergence case plus genuine-conflict controls with real Git in KVM | Pass | `publication-dirty-divergence-reconciliation-kvm/integration/tests.log.gz` |

[results.csv](results.csv) preserves the verdicts. The first baseline command
used a Python without pytest; its corrected virtual-environment invocation
reproduces the old-helper failure. The first guest launch named Python 3.11,
but the retained runtime contains Python 3.12. That guest booted without
executing the Git controls. The corrected guest runs them successfully. Both
setup failures remain in raw logs and receive no test completion credit.

The actual role table had incoming TEST/AOTDEMO additions adjacent to a
pending removal of UNITS/AUDIT rows. Git correctly reported a content conflict.
The explicit resolution adds only the exact incoming role rows while keeping
the draft's removals and other edits. Staging only the incoming committed
document delta supplies the resolved base; the helper then completes the
integration. The temporary incoming-resolution staging is removed afterward,
leaving the original foreign drafts uncommitted. Incoming clean files are
refreshed as part of the existing helper, not by moving only HEAD and index.

TEST's later focused run found a stale negative expectation in the existing
`PublicationGitTests` divergence case. TEST supplied baseline attribution:
the case also failed with `publication.py` from `258f63913f^`, and passed with
the version preceding AUDIT's `ea3520f674` worktree-aware integration change.
That change permits non-conflicting dirty divergence; no unsafe merge was
reproduced. These are TEST's supplied baseline results, not new baseline runs
by COMPILER. Its raw focused log is
`/workspaces/.agent-state/full-test/20261031T182613Z.log`; attribution timestamps
are retained in the configuration.

The existing case now checks successful publication, ancestry of both the
local verified step and the incoming commit, retention of staged and unstaged
drafts, exclusion of those drafts from the remote commit, and completion of
the pending receipt. This replaces the stale case without adding a unit item
or changing production code. The requested related host suite passes. The
reconciled case and existing true staged/unstaged conflict controls also pass
with real Git in the same prepared KVM setup.

## Limits

This validates a Git publication procedure, not new compiler, verifier, JIT
or kernel functionality. The compiler change retains its separate focused
unit and actual BPF execution evidence in the
[extraction-isolation PoC](../module-extraction-isolation/analysis.md).
No full suite, population replay or coverage measurement was run.

The helper does not infer whether a pre-existing draft is intentional or
stale, choose a side of a content conflict, or protect against writers that
ignore the shared index lock. The checks do not establish crash atomicity
across filesystem failures. Explicit resolution remains necessary where Git
cannot combine actual content, as the role-table example demonstrates.

## Conclusion

Non-conflicting same-file edits can now integrate through the shared helper
while preserving staged and unstaged drafts separately. Real conflicts still
stop without changing the checkout. Focused host controls and the same real
Git operations in KVM pass, and explicit resolution of the actual role-table
conflict allows the pending compiler change to proceed toward publication.

After the initial publication, its generated KVM work/staging directories were
retired. Recorded commands recreate them; producers, configuration, canonical
inputs and all raw results remain. The receipt is
`results/asm/compiler-publication-workspace-retirement.json`. This changes no
code or execution verdict and needs no additional guest run.

After the reconciliation report and verdicts were pushed in `50732f6b29`, its
completed generated guest staging was also retired. The setup JSON and all raw
results remain; the existing guest recipe regenerates staging. The receipt is
`results/asm/publication-reconciliation-workspace-retirement.json`. No code or
execution verdict changed.
