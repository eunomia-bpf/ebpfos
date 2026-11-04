# Shared-page residency policies run correctly but fail the usefulness criterion

**Negative result; this policy experiment is closed without usefulness credit.**
Two process groups run eager and deferred residency versions of the already
linked `__x64_sys_mlock2` entry through the shared named task interface. A dense
scanner and a sparse index worker operate on the same16MiB memfd. They observe
the same nonzero physical page while both mappings are locked. All six workload
KVM boots pass9,856 jobs,30,912 checks and48 exact native-policy output
comparisons; the observed compiled guest witnesses308 actual entry calls.
New linked names0; independent mutable-kernel-algorithm PoC6 remains unaccepted.

The declared mixed assignment does **not** beat the uniform alternatives.
Its four observer-free joint windows take73.632–86.972ms. The best retained
uniform window is67.706ms, and even the best compiled native-restored uniform
is73.285ms. Worst mixed / best uniform is1.28455. Both runs, every chronological
control, the reverse assignment, native-restored shams and all tails remain.
The dense worker does not establish a stable eager-policy preference. No
request volume, input size or policy was changed after those costs.
[Outcome](../../archive/experiments/rt-live/residency-policy-20261019-01-data/application/benefit.csv),
[every window](../../archive/experiments/rt-live/residency-policy-20261019-01-data/application/windows.csv),
[all equal-volume comparisons](../../archive/experiments/rt-live/residency-policy-20261019-01-data/application/uniform-comparisons.csv).

Raw: `results/rt-residency-policy-20261019-01/`. There are two additional scoped
KVM source-admission guests, making eight total boots. All compilation,
verification, entry preparation, named switching, native-output capture and
execution use `tools/rt.py source/run/report-task`. `residency-policy/plan.py`
is command data only. The equal-volume comparison reader is now shared in
`runtime/process/policy_comparison.py`; the earlier group-service reader keeps a thin
column-name compatibility wrapper. Its six actual-data controls and36 existing
runtime/process controls pass,42 total host tests. No whole-image batch,
kernel change, new registration/KOperation, verifier budget/semantic change,
private interpreter/JIT or new ordinary-call operation is introduced.

## What the versions actually do

The demand baseline is the original configured `mm/mlock.c`
`__x64_sys_mlock2`, automatically selected and extracted from its unmodified C
translation unit. The authored eager variant retains that TU and original
flag validation, but chooses VM_LOCKED without VM_LOCKONFAULT. Its actual
compiled full C source is committed as [eager.c](residency-policy/eager.c).
Both use the existing checked, sleepable destructive native `do_mlock` boundary.
Native VMA/folio locking, pin accounting and population logic remain native.
These are helper-mediated policy variants, not independent compiled allocator
implementations or a complete memory subsystem.

The eager variant deliberately changes deferred-hint resource behavior. It is
not credited as equivalent to native mlock2 for every flag/input. The compiled
application always requests deferred flag1; the selected eager version
populates anyway. For the policy oracle, separate native Linux uses its
existing flags0/1 to implement the corresponding eager/deferred choice.
Application bytes, addresses, lengths and access schedules are otherwise
unchanged. Thus the48 matching outputs establish the declared policy workload,
not an unchanged-arguments function equivalence proof. Linux already exposes
these residency choices through its API; this experiment makes no novelty
claim for inventing them.

Both source graphs admit and prepare on the retained task-capable image.
Demand/eager drivers have20/21 instructions and two global functions each;
they process24/19 instructions under the unchanged1,000,000 limit. Their
actual source/selected-LLVM/object/authority identities remain separate.
[Real admission receipts](../../archive/experiments/rt-live/residency-policy-20261019-01-data/source-loads.csv),
[input identities](../../archive/experiments/rt-live/residency-policy-20261019-01-data/identities.csv).

## Workload and checked compatibility scope

A native launch prefix initializes an immutable16MiB file with deterministic
word values and a separate shared receipt memfd. Every worker maps the same
file at offset0, locks its mapping, scans all cache lines (group0) or reads an
eight-page index (group1), validates its digest and unmaps. Warmup holds both
mappings through a barrier: pagemap confirms a shared nonzero PFN, kpageflags
confirms UNEVICTABLE, VmLck equals16MiB for each process, and both mappings stay
alive until both checks finish. After unmap, each process's VmLck returns0.
Invalid flag8 retains EINVAL. Shared completion counts and every result digest
are checked against the known initialized contents.

Eager warmups have all4,096 PTEs present before access; deferred warmups have0.
A dense deferred access fills4,096; a sparse deferred warmup observes128 after
its eight separated reads. Those are real state differences, with byte results
preserved. Both groups retain the same inode and nonzero shared PFN within
each phase; PFNs are not compared across guests. Process IDs equal process-group
IDs. All measured request loops overlap. [Object/PTE/process observations](../../archive/experiments/rt-live/residency-policy-20261019-01-data/application/processes.csv),
[all9,856 job records](../../archive/experiments/rt-live/residency-policy-20261019-01-data/application/jobs.csv),
[overlap](../../archive/experiments/rt-live/residency-policy-20261019-01-data/application/windows.csv).

| Obligation | Check and limit |
|---|---|
| Representation | Same-image native prototypes and unchanged task/VMA/folio layouts; no migration |
| Shared fields/invariants | Common inode/PFN, correct data, VmLck and PTE/residency checks; kernel folio lock counts are not directly proved |
| Synchronization/lock order | Both variants use the unchanged native helper's VMA/folio locking; no new nesting or direct field writer |
| Ownership/lifetime | Both mappings remain alive and locked during shared-page checks; unmap restores each task's lock accounting |
| Callbacks/in-flight calls | Synchronous workers drain before parent selection at the existing native-bpf boundary; no remote child replacement |
| Rollback | Ordinary named journal unwinds both task histories to native; it does not undo population/cache effects |

Fourteen selected worker PIDs in the observed compiled guest execute the two
versions at their actual inherited bindings; two later workers run native.
The44-command combined sequence ends both sessions with native selection and history0. The308 calls
include warmup and invalid-flag controls, so they are not the cost-job count.
[Selected entry and birth-version readback](../../archive/experiments/rt-live/residency-policy-20261019-01-data/application/live/readback.csv),
[actual function calls](../../archive/experiments/rt-live/residency-policy-20261019-01-data/application/live/functions.csv),
[all named commands](../../archive/experiments/rt-live/residency-policy-20261019-01-data/application/commands.csv).
No arbitrary concurrent native-writer proof, changed-layout migration, joint
state/effect inverse or exact physical code retirement is established.

## Costs and the failed hypothesis

Before costs, the declared workload fixes32 dense scans and256 sparse-index
jobs per phase,16MiB per mapping, CPUs1/2, two repetitions, and both uniform
choices. The observed pair uses8/32 jobs solely for execution/state witnessing.
Cost runs have no entry observer. Native-dependent exact output checks use the
same shared pipeline, after worker drain. Timings cover complete job loops,
including mmap, mlock, actual reads/digest validation, munmap and receipt work;
physical-sharing warmup precedes the timed loop. These are not per-call binding
prices. Per-call median/tail and individual-function differentials remain
unmeasured, not zero.

| Run/mixed phase | Separate native same-policy ms | Compiled mixed ms |
|---|---:|---:|
| cost/02-mixed |76.167|86.972|
| cost/05-mixed |74.172|81.295|
| repeat/02-mixed |75.753|76.980|
| repeat/05-mixed |72.304|73.632|

All20 equal-volume uniform windows across both arms and repetitions remain,
including the compiled demand357.699ms outlier. That slow control is not used
to hide faster uniform controls or assert a policy win. Dense job medians vary
roughly2.0–2.9ms across policies; sparse demand is around0.04ms versus roughly
1.0ms eager. The intended conflict therefore does not hold reliably for the
dense worker. [Every latency distribution and minor-fault count](../../archive/experiments/rt-live/residency-policy-20261019-01-data/application/distributions.csv).

Code inspection also invalidates the naive one-fault-per-dense-page assumption:
shmem_vm_ops uses filemap_map_pages, and memory.c defaults fault-around to64KiB.
The sparse demand warmup's128 PTEs after eight reads witnesses that batching.
The dense32-job cost windows record roughly8,225 minor faults, rather than
32*4,096. Inference: this warm shared-file workload already benefits from Linux's
fault-around path and does not supply the expected eager advantage. Timing
variance is not attributed to a particular compiler instruction. The negative
criterion is recorded now; no further tuning/repetition of this policy case
is credited as progress toward conflicting-policy usefulness.

Execution uses retained L1 Linux7.1.8#6, Clang/LLD18.1.3, TSC before/after,
bzImage SHA256 `c5ec1ded983fae6dc74b500b824256fdce331130281470aa0bf5378afa99acaf`,
vmlinux SHA256 `5320f468cbedeea50395264ebe1c18f9070db6eaa93a3d8db844a0238ed83af3`.
This is the task-catalog image, not the current checkout gitlink. Native runs
separately without selected replacement programs. Actual version/clocks,
plans, source/load logs and before-launch hashes remain raw and in the CSVs.
[Clocks](../../archive/experiments/rt-live/residency-policy-20261019-01-data/application/clocks.csv).
The common interface is documented in the
[framework README](../rt-component-runtime/README.md), with exact fixture
commands in [the component README](../../archive/experiments/rt-live/residency-policy/README.md).


After evidence `d5cd89c80` was pushed, checked archives retain the exact
source/build/plan inputs and all eight boots' outputs. [Archive receipts](../../archive/experiments/rt-live/residency-policy-20261019-01-data/archives.csv).
Retirement removes **809 inactive owned files/6 symlinks/2,471,775
logical bytes across6 paths**, largest first: the closed policy build
subtree, expanded source-admission outputs and all three workload output trees.
Matching canonical image, two active RT SDK roots, common controller and
compressed input/output archives remain;both RT roots are below3GiB. Raw
expanded paths above are historical and can be restored from the ZIPs.
Post-retirement42 host controls,30 memory policy contrasts and the308-call
compact named execution readback still pass;negative usefulness is unchanged.
[Retirement inventory](../../archive/experiments/rt-live/residency-policy-20261019-01-data/retirement.csv).
