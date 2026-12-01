# AUDIT-011: refresh working files during upstream integration

## Question

Which later workstream integration step left shared files stale, and can the existing publication path integrate fetched commits while preserving pending edits?

## Setup and identified cause

The maintainer's private-index commits do not modify the shared checkout. The concrete later step is recorded in the MEASURE workstream session `01a18b4e-9cff-74c1-88fc-616a0d6e89df` at **2026-10-31T04:24:53.178Z**. Its inline integration command builds a merge tree, changes entries in a copied index, creates a merge commit, runs `update-ref HEAD`, and installs that index. It never refreshes the working files and explicitly records `working_files_changed: False`. Raw command evidence is retained in `results/audit-011/offending-command.txt`. A prior related inline integration also wrote only its selected user-instruction appendix, leaving other upstream paths untouched. These are workstream integration actions, not maintainer commit construction.

The repair extends the existing `tools/eval/whole_image/publication.py`, reusing the existing Git command helper. Its dirty-pull fallback now invokes `integrate_remote` after fetching. That function copies the cached shared index, uses Git's `read-tree -m -u` to update clean working files and preserve unrelated pending entries/drafts, then moves HEAD and installs the prepared index. Fast-forward updates retain the upstream commit; divergent histories retain both parents in an ordinary merge commit. Git reports real tree conflicts or overlapping dirty paths instead of silently leaving old files behind. No stash, reset, branch or worktree is used.

The existing Git workflow paragraph in CONTRIBUTING.md now names this shared procedure rather than permitting improvised ref/index-only integration. There is no second publication tool or new scheduling policy.

The regression fixture constructs maintainer-style commits through a private index and `commit-tree`, pushes their SHA to the local bare test remote, and leaves the fixture checkout untouched. Controls exercise fast-forward clean-file refresh, divergent-history refresh and an overlapping dirty file. Staged and unstaged versions of the same unrelated draft must both survive. The same test class executes with real Git in a four-CPU, 2048-MiB KVM guest booted from the retained Linux 7.1.8 IMAGE kernel. The existing Python runtime is reused. Raw output is under `results/audit-011/`.

## Results

| Control | Result |
|---|---|
| Recorded workstream command | Identified the missing working-tree update |
| Existing publication tests plus new controls | 7 passed |
| Focused maintainer-style integration controls | 3 passed |
| Same controls with actual Git in real KVM | 3 passed |

Both successful integration modes refresh the clean upstream file and preserve staged and unstaged drafts. The overlapping dirty-file case receives Git's conflict/refusal and leaves HEAD and the shared index unchanged.

## Limits

The fixture uses fresh local test repositories, not clones or extra checkouts of this repository. Its remote never leaves the guest/host filesystem. No credentials or kernel sources are changed. The KVM result establishes execution of the Git procedure, not a kernel compilation or eBPF proof. No full make test or coverage command was run.

This prevents the identified ref/index-only integration pattern. It does not restore already-dirty files by guessing whether they are stale or intentional edits, nor does it bypass real Git conflicts. The shared index lock coordinates normal Git writers; code that independently ignores that lock is not made safe by this change.

## Conclusion

AUDIT-011 is fixed in the shared commit/push procedure: clean files move with the integrated tree, pending staged/unstaged work remains, and the old workstream workaround is replaced by the existing publication module's worktree-aware update. Focused host and real KVM checks pass.
