# Analysis and handoff to U, V, P and WK

The matched scheduler hedge remains **285 admitted / 827 originals**, versus
150 without inserted NULL/backedge passes: +135 bodies, no counted new real
entries. There are 778 compiled, 338 refused, 155 unexamined and 49 uncompiled
originals. [Counts](counts.csv) retain the preceding complete census; this run
does not redo an 827-function batch or establish closure/replacement for it.
Only this one member's whole-body cost is newly measured.

Raw: `results/proto-sched-checked-pelt-cost-20261016-01/`.
`identity.json.gz`, `before.bc.gz`, the four prepared bitcode/object pairs,
`native-input.bc.gz` and command logs retain the frozen preparation.
`kvm/native/` is the separate native-only execution; `kvm/compiled/` contains
the final loads, timings, results, actual JIT/translated code and clocks.
`report.gz` records extraction. All CSVs are at most 1MB.

The original form refuses a variable offset into typed global storage, even
after the source bounds restrict the index to 0..31. The checked form uses
two 32-case selectors and an integer failure result. Its independent global
is safe for any arguments matching its prototype. The local form retains
two selectors and the −34 failure value, but moves each selected address
into a pointer PHI followed by one load. No variable-offset replacement,
private kernel map, verifier fact, field grant or verifier/JIT change is used.
The original source bounds already exclude selector defaults in this function;
this observation does not supply error propagation/cleanup for other bodies.

The loaded worker changes from 341 slots / 4,162 bytes / 922 x86 instructions
to 337 / 1,753 / 363. Static typed-global reads drop 64→2. Each original read
has the ordinary kernel-address guard sequence visible in the dump:
address setup, address-range subtraction/comparison, conditional zero/load,
then its case join. Local simplification shares the reads and these guards;
it does not remove their safety checks. Conditional branches drop128→67.
Neither worker has helper/native calls or BPF spill stores; no loop state is
saved. A direct compiled call remains in every timed loop iteration. Root
entry/timer/check code lies outside the interval except loop bookkeeping and
the repeated call. [All instructions](jit-instructions.csv), [counts](code.csv).

Checked call-window medians are2.44–8.51ns and native1.85–2.77ns.
Copy-level paired additions range0.29–5.76ns; the source's no-table cutoff
case adds about0.30ns. Local versus checked ranges−0.61 to+1.21ns.
CVP alone emits byte-identical worker JIT code, yet its paired difference
ranges−0.92 to+0.91ns. Placement, prediction and shared-host effects are
plausible contributors, not separately identified costs. Static code size
falls58%, with no uniform timing improvement. Selector arms are alternatives:
922 static instructions do not all execute on a call.

All eight inputs match exactly across72 comparisons and6,709,248 recorded
calls (6,552 windows), including the separate native-only guest. The compiled
guest also runs the native oracle as a rotating timing control. Original
source/table arithmetic is preserved; native is a guest user-process body,
not the actual kernel-entry machine code. Time brackets differ between native
and BPF. CLOCK_MONOTONIC and the BPF helper use the same guest TSC clock
source, without clock/empty-loop subtraction. p95/p99 in the CSV are tails
of window averages; interruption outliers remain. These are not BusyBox/live
activation timings or a cost for all285 bodies.

Three failed original-form objects and144 successful two-function programs
use the ordinary verifier. Per-program info reaches9,984 processed; final
object logs retain twelve stats records, limit1,000,000, no truncation.
The retained image has historical approved generic type rules and an unused
2048-function cap; emitted programs have two functions, below upstream256.
No check or limit changes in this experiment.

Excluded attempts are retained: two host preparation failures (wchar module
flags and a controller typedef collision); the first KVM pair had native
`__fentry__` linked to glibc profiling and12 pre-instruction EBUSY map-owner
refusals. A second pair still had four EBUSY refusals with per-entry map
sections. Final roots return elapsed time only after validating the sum, with
no output map. Both failed KVM trees and preparation snapshots remain under
`attempts/`; none supplies a timing or admission result above.

U/V/P: place local simplification after finite-case checking, then recheck the
actual emitted paths. This is a measured size improvement for one real body,
not a license to drop selectors, guarded reads or failure effects. WK: retain
285/827 as an independent frozen hedge, not a current-product/live count.
Unknown pointer origin/trust/lifetime, physical call interfaces and source
write storage still dominate the remaining refusals. Numeric checks cannot
manufacture these facts. Isolated NULL/word/array/per-CPU prices and the older,
different-image loop-budget price stay separately scoped in the preceding
prototype's [cost table](../archive/typed-memory/sched-composed-checks/prior-check-costs.csv).


After analysis and CSV push `a9578bc99`, the completed raw tree was retired
(1,500 files; 112,484,352 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
