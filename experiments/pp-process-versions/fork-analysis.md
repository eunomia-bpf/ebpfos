# Forked processes evolve their memory policy independently, 2026-10-16

Two BusyBox-launched, capability-free UID1000 process groups now exercise
fork inheritance of the typed memory-policy view. In each separate native
and compiled KVM guest,24 children inherit the existing VMA operations,
then parent and child publish different replacements in their own address
spaces. All216 fresh split-decision requests,48 independent mm updates,
24 shared-alias checks and24 private-COW checks pass per guest.
[Outcomes](../../archive/experiments/pp-process-versions/fork-data/fork-outcomes.csv), [decisions](../../archive/experiments/pp-process-versions/fork-data/fork-checks.csv),
[updates](../../archive/experiments/pp-process-versions/fork-data/fork-updates.csv), [data](../../archive/experiments/pp-process-versions/fork-data/fork-data.csv).
Raw: `results/pp-fork-20261016-02/`.

For every policy version, shared/private mapping and aligned/unaligned
address, the test creates a real regular-file mapping and forks. The child
first observes the inherited version, then selects a different view descriptor.
The existing VMA still uses its original operations until the explicit mm
update. After that update, the parent retains its original policy. The parent
then changes to the third version while the child keeps its own. Fresh
mappings in each process capture that process's selected view. Both address
spaces retain the same inherited mapping address; no state copy accompanies
a policy call. Shared writes reach the other process and the unbound file
alias; private writes remain in that process's COW page.

All functional requests use ordinary `mprotect`, reaching Linux's unchanged
`__split_vma` and its existing `may_split` call. Each observation uses disjoint
interior boundaries.32 of48 updates have different old/new return values
for the tested mapping and address. The other16 intentionally produce the
same result and are retained as such; those return values alone cannot
distinguish the selected versions. Prepared operation bindings establish the
selection; these are not individual entry-trace counts.

The three versions remain original-source refusal, intentional unconditional
allowance, and the typed VMA-field policy allowing only aligned splits of
shared mappings. Their independently verified global graphs process6,8 and18
instructions respectively. The existing verified runtime manager publishes
their immutable views through RT's cold binding service. No policy body,
verifier, JIT, budget or native image changes in this step.

All272 retained shared RT bindings, including230 scheduler functions, remain
active through the compiled process workload and restore successfully.
There are2,062 passing entry-byte checks and37 complete compiled BusyBox
blocks equal the separate native output. The preceding96-update/776-request
concurrent workload,64MiB alias comparison and24 typed-field cases also pass.
The selected272 shared objects, source bitcode, write tables and native sites
are byte-identical to the preceding PP run; both guest image hashes match.
This is the retained272 cohort, not the later RT arrivals or272 observed
per-function executions. [Shared runtime](../../archive/experiments/pp-process-versions/fork-data/shared-runtime.csv),
[reuse](../../archive/experiments/pp-process-versions/fork-data/reuse.csv), [concurrency](../../archive/experiments/pp-process-versions/fork-data/three-outcomes.csv).

The fork workloads time1,572,864 callback calls per guest. The field policy's
callback-plus-loop medians are:

| Mapping / address | Native ns/call | Compiled ns/call |
|---|---:|---:|
| Private / unaligned | 3.340 | 2.744 |
| Private / aligned | 3.340 | 2.744 |
| Shared / unaligned | 3.037 | 2.734 |
| Shared / aligned | 3.037 | 3.037 |

Each cell contains128 windows of1,024 calls, combining both process roles
and groups using one loaded copy per version. All versions' compiled median
window averages range2.139–3.037ns/call. Publication, descriptor selection
and mm locking precede the loop. These include loop cost and are not syscall
latencies, individual-call tails or causal speedups. Other lanes share the
host. The largest native/compiled window averages are103.567/49.415ns/call;
all windows remain in [samples](../../archive/experiments/pp-process-versions/fork-data/fork-samples.csv) and
[costs](../../archive/experiments/pp-process-versions/fork-data/fork-costs.csv). The reused image preserves the60-byte
ordinary caller prefix through its callback, with zero added version-selection
instructions. No shared scheduler-function timing study is claimed.

The first KVM attempt reuses a split boundary. Restoring permissions leaves
the close-hook VMAs split, so a later `mprotect` can succeed without calling
the newly installed denial policy. Its direct callback measurement is already
correct; the syscall expectation is wrong. The native run stops after four
complete cases, and the compiled arm does not run. The corrected test uses
fresh boundaries and passes both guests. Both attempts and their sources
remain: `results/pp-fork-20261016-01/` and `-02/`.
[Attempts](../../archive/experiments/pp-process-versions/fork-data/attempts.csv). The existing
[mapping-split lesson](../../archive/lessons/px1-mapping-split-owners.md) records
the recurrence rather than introducing a new rule.

Actual tools remain GCC13.3 and Clang/LLVM18.1.3, with the existing
Linux7.1.8 #6 verifier/JIT and inherited2,048-subprogram/million-instruction
limits. The image is retained at `results/pp-argument-image-20261016-03/`;
prepared shared inputs are `results/pp-argument-integration-20261016-02/`.
No whole-image compiler batch runs. Reproduce the25 generated CSVs with
`fork_report.py --run results/pp-fork-20261016-02 --out OUTPUT` from the
repository root; the attempts table is a separate two-row extract.

This extends inheritance and independent evolution evidence for the existing
memory-policy component. Its native VMA attachment/rebinding owner remains
experimental. Automatic attachment for ordinary mappings, general task-entry
and direct-call routing, larger private component graphs, layout migration
and general suspended-stack retirement remain open.

After evidence commit `df650a550` was pushed, the two owned build trees
were removed: 469,274,624 allocated bytes (447.5MiB), with no
live process references. [Retirement](../../archive/experiments/pp-process-versions/fork-data/build-retirement.csv) records
the deletion. Raw images, both attempts and source inputs remain; borrowed
builds and concurrent source edits were untouched.
