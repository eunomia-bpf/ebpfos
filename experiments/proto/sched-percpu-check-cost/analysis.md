# Range rejection changes the decision tree

Raw `results/proto-sched-percpu-check-cost-20261016-01/` contains the two-form
comparison; `results/proto-sched-percpu-check-cost-20261016-02/` contains the
three-form comparison. Each `kvm/cost/` holds compressed controller status,
timings, source-bound refusals, error returns, loaded BPF/JIT code and clock
readbacks. Both controllers return0. Initial source snapshots remain with the
first run; source and small extracts in this directory describe the final
three-form compiler setup. [Timings](summary.csv), [load evidence](loads.csv).

## Exact compiler shape

Extract the existing per-CPU64-bit ADD from source unit4110. Keep descriptor
38238, original `.ksyms` template `__percpu_area`, width, flag mode, amount,
register constraints and memory clobber. The existing checked-array pass
recovers the10-element bound from actual BTF storage and selects payloads
149408+8×index, as in the admitted source prototype. The fixture omits that
source function's task update and returns index+amount, so its timing cannot
stand for the original function's full body or failure policy.

In the reference worker, retain the verifier-checked `arg:max:9` contract and
make element9 the default of the0–8 switch. In the checked worker, keep ten
cases and a default -ERANGE return. In the alternative, split immediately
before that switch: unsigned index≥10 goes to the same failure return;
otherwise the0–8 switch defaults to9. The index is extended from32 bits, so
scaling cannot wrap at64 bits. Both checked forms preserve all valid source
updates. No pointer is promoted, no memory is copied and no state is saved.

Run the frozen source-write compiler on this form before loading. It emits
ten eight-byte rows per worker for type31811; no task-field or whole-section
write is granted. [Derived rows](authority.csv). C++ controls check all ten
offsets, unchanged template/operation/amount/flags/register constraints,
case counts, range branch, error return and absence of ordinary stores.
Invalid reference callers actually reject with `scalar exceeds declared
global maximum 9`; checked calls at10/UINT_MAX return-34. These are fixture
contracts and error propagation, not a recovered Linux all-caller contract.

## Measured cost and attribution

The first run executes193,536 timed calls; the comparison executes290,304.
All3,780 returned sums match. Another53,760 calls warm the loaded workers.
There are78 successful two-function loads,18 executed error controls and6
contract-violating caller refusals. Each sample times128 direct BPF calls
inside one ordinary test-run invocation. Both guests use four CPUs with the
controller pinned to CPU0, TSC clocksource and BPF runtime statistics disabled.
Linux counter updates use zero amounts; no snapshot test against concurrent
native accounting is claimed.

The checked selector adds0.234–1.172ns paired medians in run1 and
0.313–0.938ns in run2. Copy medians span0–1.25ns. Paired p95 values concern
window averages, not single calls. Absolute medians and copy rankings differ
between guests; only within-guest pairs support the reported deltas.

Loaded native code retains one GS ADD per selected path. Each worker has
ten such instructions statically, with only one selected on a call. Caller
code stays18 BPF slots/95 JIT bytes. Reference and checked workers have no
BPF stack spill stores; their register-save glue and amount/result copies
are common. There is no native callee in the worker and no loop state.
The measured difference accompanies9→11 static comparisons/tests, four more
BPF slots, six more native instructions and32 more JIT bytes. The error case
changes the tree pivot and block placement too: it is not an isolated price
for one branch. [Full machine-code rows](native-instructions.csv).

The separate guard cuts14 JIT bytes relative to the checked selector but
does not improve any pooled index median: indices1/4 tie;0/9 cost another
0.305/0.547ns. One copy at index1 favors the guard by0.625ns. This does not
establish a stable performance preference; retain the alternative rather than
promote it as an optimization. Recovering a constant source index could
remove the selector altogether, but its full-caller proof and cost are open.

## Admission and limits

The retained complete source table remains283/827 checked admissions, versus
271 with WK's existing checks on the matching frozen `fab7fa73a` cut. No827
body remeasurement or new original admission occurs here. The older pure
proof/check118→217 comparison is a different compiler with562 compiled
originals. No current check-free283-body comparison or complete scheduler
native/body cost is established.

LLVM18.1.3/BPFv4; actual image SHA256
`4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a`.
The frozen source-write tool and source input come from WK062409Z's retained
archive/cache. Every program uses the ordinary loader and unchanged verifier
checks/budgets;2 functions need neither the historical2048 cap nor upstream's
256 cap. There is no product/framework/kernel edit or whole-image batch.


After the source, analysis and CSV push `17d2c60b2`, both completed raw trees
were retired under the disk policy. All small extracts remain committed.
[Removed paths, sizes and reader checks](retirement.md).
