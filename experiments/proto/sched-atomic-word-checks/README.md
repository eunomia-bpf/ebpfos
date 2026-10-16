# Checks on lowered bit and atomic addresses

## Question

Can an explicit word bound admit the scheduler's lowered bit updates and
atomic accesses without changing the instruction? After the native-frame
compiler repairs, how many of all827 scheduler originals admit when this
rule is combined with the three earlier explicit-check prototypes?

## Setup

Use WK062409Z's completed cut:827 originals,778 compiled, frozen `fab7fa73a`,
LLVM18.1.3/BPFv4 and image `4523b5a21be1`. Read original source units, canonical
IR/BTF and images in place. Existing compiler NULL/backedge checks remain.
The [new C++ rule](check.cpp) checks a dynamic64-bit word index at the actual
consumer of a real eight-byte `.ksyms` global, then uses constant address0.
It accepts original64-bit LLVM atomics and existing lowered instructions with
an eight-byte write footprint. Operation, bit selection, ordering, width,
source writer rows and original Linux storage stay intact. No state is saved.

The combined form also uses the unchanged [array selection](../sched-explicit-checks/shape.cpp),
[ordinary word bound](../sched-global-word-checks/word.cpp) and
[per-CPU operand NULL check](../sched-percpu-operand-checks/check.cpp).
Integer failure returns -ERANGE bits where the prototype permits it; other
interfaces use the image's existing terminal operation. These policies do
not establish source cleanup, caller error propagation or failure non-occurrence.

## Result

**282/827 named bodies admit, versus271 on the same WK checkpoint:11 gains,
0 losses.** All11 are scheduler logic or initialization, now193/604. Other
admissions:42 tracing forwarders,44 instrumentation bodies,3 init wrappers.
The remaining split is338 independently rejected/158 not reached/49 not
compiled. [All827](all-checks-functions.csv), [counts](all-checks-counts.csv),
[11 names](all-checks-gains.csv), [remaining failures](all-checks-failure-classes.csv).

All778 compiled units are inspected;68 change at164 sites:61 array accesses,
68 ordinary word accesses,30 per-CPU operands and5 bit/atomic accesses.
Array selection creates888 constant cases. Their282 linked roots include15
that retain the control's identical `__sched_setscheduler` ABI refusal.
The267 prepared programs get fresh ordinary verifier loads in five KVM groups;
only whole unchanged program witnesses from the496 unaffected compiled roots
are reused. No original scheduler body is executed or switched by this census.
[Fresh loads](all-checks-new-loads.csv), [source sites](all-checks-sites.csv).

The new bit/atomic rule alone adds `dirty_sched_domain_sysctl`:271→272,0 losses,
with ten fresh KVM loads. Its source uses **unlocked BTS**, which remains
unlocked. LLVM atomic updates elsewhere keep their original ordering/scope.
Nine [structural controls](host-controls.csv) pass, including nonmatches,
repeat stability and preservation of an LLVM atomic's order and alignment.

The older same-compiler proof comparison remains separate:

| Compiler checkpoint | Control | With prototype checks | Compiled originals |
|---|---:|---:|---:|
| 1b25d387c |118 without inserted NULL/backedge checks|217|562|
| fab7fa73a |271 with WK's existing NULL/backedge checks|282|778|

The newer WK control already contains checks; it is not a pure no-check arm.
The216 additional compiled originals are compiler repairs, not guard gains.
[Per-function checkpoint comparison](all-checks-checkpoint-comparison.csv).

The new same-image cost diagnostic uses atomic fetch-OR on actual
`sd_sysctl_cpus`, comparing the inserted bound against a checked maximum63
caller contract. All1134 windows/145152 timed calls match both the sum of
returned old words and the complete final word. Six out-of-range calls return
-ERANGE without changing storage; three invalid bounded callers refuse.
There are24 successful two-function loads. For bits0/31/63, paired added
medians are0/0.078/0.078ns, per-copy medians0–0.156ns; the worker grows11→12
BPF slots and81→87 JIT bytes. The net price includes removed address work and
is near the window resolution. [Cost](cost-summary.csv), [samples](cost-samples.csv),
[loaded code](cost-code.csv). These are128-call batch estimates, not individual
call tails, source BTS timings or native scheduler body costs.

Earlier isolated same-image fixtures give NULL+0.3125ns, ordinary word
+0.625ns and valid array selection+0.625–1.875ns. An older iteration-budget
fixture gives13.4–24.5ns for16–128 iterations on another image. Their
[separate scopes](../sched-explicit-checks/handoff.md) remain; no whole-set
scheduler body timing or BusyBox budget non-exhaustion is claimed.

## What it teaches

An access-check pass must include lowered instruction operands. A numeric
check cannot create a native type, trusted lifetime, heap extent or write
permission. These remain refusals. Nor does a late error return restore a
caller's earlier constant-folded result: an executed negative caught that
fixture error. Checks introducing returns need an earlier insertion point or
a failure mechanism already represented by callers.

[Short analysis and compiler handoff](analysis.md). No product, verifier,
JIT or limit change. The retained image has a historical2048 subprogram cap
versus upstream256; every new object has at most58 functions and reaches neither cap.
This is not pristine-upstream kernel coverage. Raw:
`results/proto-sched-atomic-word-checks-20261016-01/`.

Run `run.py --out results/<fresh> --stage` with `build`, `shape`, `prepare`,
`load`; add `--arm all-checks` for the combined form after the initial build.
Run `host-controls.py --raw`, `cost.py --out`, then `report.py --raw` for the
atomic form and again with `--arm all-checks` for the complete table.

Raw retirement (October16): the complete run, including combined-mode and
excluded-attempt raw, was removed after all analyses and extracts were pushed.
Source and small data remain. See the [retirement record](retirement.md);
earlier raw-retention statements describe the result-publication state.
