# Keep optional source accesses optional at the native entry

**`mutex_spin_on_owner` is linked in place again in a scoped KVM run.**
The repaired body has8,966 aggregate compiled-entry observations, no kernel
fault and successful normal/forced binding restoration. The separate original
Linux run records7,088 entries. The before compiler reproduces the original
NULL `ww_ctx` fault and exercises automatic fault attribution end-to-end.
This recovers one real entry; it does not add it to the separately measured
whole-image simultaneous cohort or establish a new per-process algorithm.
[Summary](../../archive/experiments/rt-live/null-placement-data/summary.csv), [calls](../../archive/experiments/rt-live/null-placement-data/calls.csv).

## Generic compiler repair

LLVM can speculate a pure field-address GEP before a source conditional,
while its actual load remains conditional. Placing a terminal NULL guard at
that GEP changes a defined skipped access into a fault. The compiler now
sinks a single-use, nonzero GEP to its consuming instruction before inserting
checks, processing nested address chains from their consumers backward.
PHI edge uses, multiple-use addresses and same-block arithmetic stay unchanged.
No instruction with memory effects is moved. All required memory/call/store
checks and the existing source non-NULL proof rules remain in force.
The standard verifier still checks the final control flow, types, offsets,
resources and budgets; no bytecode repair, verifier relaxation or new KOperation.

Five address computations move in this original body. Its inserted root
checks fall4→2 because original source branches justify the delayed accesses;
the three generated read helpers keep their checks. All22 host controls pass,
including unconditional required accesses and unchanged PHI/shared/returned
addresses. Repeating the pass adds no checks or moves and produces identical IR.
[Guard counters](../../archive/experiments/rt-live/null-placement-data/guards.csv),
[controls](../../archive/experiments/rt-live/null-placement-data/controls.csv).

One original is extracted from WK's retained prepared unmodified-source module
and replayed through its recorded LLVM stages. Both arms share those frozen
outer plugins, native declarations, BTF, call-type input and source prefix;
only the checked-NULL plugin differs. The recreated before object is
**byte-for-byte identical** to the actual object faulted in arrival Batch15
(SHA256 `d83928db58e67e4ebc8de36fb597539293a04577c2e6da9db41188ff091544b8`).
The after object has a different hash; both owning field-write tables are
identical and empty. [Identities](../../archive/experiments/rt-live/null-placement-data/identities.csv).
No hand-written function body, per-function lowering or native fallback is used.

## Real execution and rollback evidence

The final native, compiled and forced guests run the usual BusyBox file,
scheduler-worker, signal, hotplug and fork workload plus bounded SMP pipe
traffic between CPU1 and CPU2. Two native and four normal complete workload
blocks match; the forced arm has one complete matching block. All ten final
entry-byte checks match and both switched arms restore the native entry.
[Arms](../../archive/experiments/rt-live/null-placement-data/arms.csv), [workload](../../archive/experiments/rt-live/null-placement-data/workload.csv),
[entry checks](../../archive/experiments/rt-live/null-placement-data/entry-bytes.csv).
The traffic marker describes the configured8MiB input, rather than an
independent byte-count/delivery audit; no new exact-I/O proof is claimed.

The optional observer now supports **counts only**, without clocks, argument
copies, fexit records or elapsed samples. It is a separate removable fentry
probe; it changes neither production entry binding nor the component object.
All final attachments succeed and report zero recursion misses. Normal compiled
counts are generation1=0, generation2=8,966. The forced arm has zero compiled
entries: it proves binding/rollback, not body execution. Counts aggregate the
guest's ordinary kernel callers, including controller/background activity;
they are not per-task workload attribution or isolated call costs.
[Attachments](../../archive/experiments/rt-live/null-placement-data/attachments.csv),
[misses](../../archive/experiments/rt-live/null-placement-data/probe-misses.csv).
All final `new_timing_samples` values are zero.

The before control records three compiled entries, then the same NULL fault.
Its controller reports one physical entry restoration but errors1/workload
failure; the kernel log invalidates the guest. Restoring an entry does not
undo effects or resources abandoned by a faulting kernel task, so this is no
accepted semantic rollback. The new cold feedback handler records the unique
actual object automatically and re-raises the guest error. Its separate local
failure index contains the known old hash; the repaired hash remains eligible.

Two preceding diagnostic boots returned controller2 before source execution:
a requested batch128 exceeded this generated single-function transport's
capacity1. The cold runner now bounds requested batches by its actual generated
name capacity and reports a failed controller's return code before trying to
read its absent summary. Protocol capacity and verifier budgets do not rise.
Three host setup failures—missing libbpf include, plugin not yet built and an
absent local failure index—are retained separately. [All attempts](../../archive/experiments/rt-live/null-placement-data/attempts.csv).

## Remaining cost and compatibility obligations

Both loaded JIT copies shrink335→310 bytes and99→90 root instructions; the
two20-instruction read helpers are unchanged. The original native root has34
instructions/109 bytes. Full instruction rows for both JIT generations, those
helpers, original root and native `__mutex_lock` caller are retained.
[Counts](../../archive/experiments/rt-live/null-placement-data/code-counts.csv),
[instructions](../../archive/experiments/rt-live/null-placement-data/instructions.csv).
The remaining compiler glue, spills, read-helper boundaries and branch forms
are not removed here; static counts do not measure cycles or prove a few-ns
native gap. Indirect/transitive caller closure is not a complete execution trace.

[Compatibility obligations](../../archive/experiments/rt-live/null-placement-data/compatibility.csv) retain
original layouts, fields, caller preemption/lifetime discipline and memory
ordering. Layout does not change. This is bounded same-source repair under real
pipe contention, not a proof of every interleaving, worker/IRQ/NMI propagation,
two scheduler algorithms, complete runtime migration or PoC5 joint state/effect
rollback. Scheduler policy entry candidates still have native-boundary/admission
refusals; no priority-query result is substituted for a scheduler algorithm.

Raw: `results/rt-null-placement-20261017-01/`. Six KVM boots are retained:
two transport diagnostics, one actual before fault and three final arms.
[The actual images and versions](../../archive/experiments/rt-live/null-placement-data/images.csv) retain the runtime358 native/execution image unchanged (four CPUs/2GiB,
TSC selected and read back), LLVM18.1.3, existing L1 extensions and inherited
2,048-subprogram ceiling, processed-instruction limit1,000,000. No kernel change
or new timing study. The [CRC-checked exact replay](../../archive/experiments/rt-live/null-placement-data/archive.csv)
retains source snapshots, used plugins, stage outputs, objects, control recipes,
controllers, probes and actual observations. Canonical corrected triples and
`results/rt-null-placement-20261017-01/ready-functions.json.gz` remain available
for the next ordinary arrival switch, without waiting for a module. Completed
scratch/raw copies retire only after analysis and CSVs are pushed.

After `d2831c0c4` was pushed, [retirement](../../archive/experiments/rt-live/null-placement-data/retirement.csv) removed 3,831 completed files / 106,708,992 allocated bytes across 8 owned source/build/stage/raw paths. Directory raw citations are now historical;the full exact replay,corrected ready manifest and all6,855 canonical references for the independent2,284 cohort plus scoped repair remain hash-identical. The archive reproduces all 10 functional/code CSVs byte-for-byte after extraction and rebasing only temporary manifest paths. [Readback](../../archive/experiments/rt-live/null-placement-data/retirement-checks.csv). No live reader or foreign path was removed;two reusable RT roots remain below3GiB.
