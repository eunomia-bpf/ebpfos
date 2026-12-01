# A corrupted entry-kind spill hid which invocation failed

A test that classifies errors through state vulnerable to the tested bug
can assign a failure to the wrong invocation. A passing counter for the
outer entry then fails to establish that its live values were preserved.

## What happened

On 2026-10-10
[c5596337](https://github.com/eunomia-bpf/ebpfos/commit/c5596337)
retained run `results/px3-private-stack-entry-20261010-03/`, whose initial
accounting assumed a deliberately invalid private-stack caller would
preserve its entry-kind label. In corrected run `-04`, native counters
outside BPF storage recorded 100,000 actual task attempts and 2,119 actual
timer attempts. The program instead reported 97,885 task calls and 4,234
timer calls, with 2,115 value errors in the timer bucket and none in the
task bucket. Exact JIT disassembly locates the saved entry kind at `r9-80`;
2,109 measured timer interruptions hit the task's live-value loop.

The [private-stack report](../../experiments/proto/archive/native-abi/private-stack-entry/analysis.md)
records Clang 18.1.3/BPF v3 and the dirty Linux #63 stock verifier/JIT in
four-vCPU KVM. Compressed serial, native/BPF/JIT disassembly, independent
counts, IP records and summary remain in `results/px3-private-stack-entry-20261010-04/`.
The bypass was confined to scalar scratch in this diagnostic guest and
was an intentionally incorrect native entry, not an accepted OS contract.

## Root cause

Inference supported by the spilled kind and matching count differences:
nested private-frame aliasing changed the outer invocation's saved kind,
so 2,115 outer calls were attributed to the timer bucket. These are not
2,115 measured timer-call failures. The test's classification depended on
the same vulnerable storage as its values; the counts and disassembly
support attribution but do not directly trace every mislabelled invocation.

## Options and trade-offs

Keeping independent carrier counts catches this observed accounting bug
with modest diagnostic cost, without changing stock verification or source
operations. Relying only on in-program task/timer counters is cheaper but
made a zero task-error count misleading. A further per-invocation trace
could refine attribution at logging and timing cost; it was not run.
Correct call-local storage or a valid guarded entry avoids the underlying
aliasing but requires separate delivery/context analysis. [Design P4/P7
and Measurement](../design.md) requires evidence about the actual source
work and context; this negative fixture supplies neither OS performance
nor a verifier defect.

## Decision and rule location

The prototype's independent attempt accounting corrected the report while
preserving run `-03`. [CONTRIBUTING.md](../../CONTRIBUTING.md) owns honest raw failures;
[Design Measurement](../../docs/design.md) owns performance scope. This is a fix
for a demonstrated diagnostic error, not a new generic provenance gate.

## Notice it early

Compare all bucket totals with counts outside the storage being tested.
Inspect where LLVM spills labels, pointers and counters during nested entry.
When counts migrate between categories, diagnose the classifier before
claiming which entry corrupted values or reporting a passing subset.

## Related lessons

[Private-stack entry contract](private-stack-entry-guard.md),
[skipped nested work](recursion-guard-skipped-work.md),
[guest-output attribution](interleaved-serial-records.md),
[requested versus reported denominator](historical-test-patches-and-trajectories.md).
