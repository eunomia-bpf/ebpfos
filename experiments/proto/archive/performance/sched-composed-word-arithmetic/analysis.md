# Placement changes the cost of word extraction

The previous MOV32 prototype left composition unmeasured. This experiment uses
RT's retained, independently prepared `cputime_adjust` and `vruntime_eligible`
objects from the same running image. Both remain own-admitted and closure
incomplete in WK's completed 032528Z scheduler table: 562 compiled, 209
own-admitted and 75 closure-complete of 827. This is a focused compiler
experiment, not a new scheduler batch or timing study. [Cohort](cohort.csv).
Raw: `results/proto-sched-composed-word-arithmetic-20261016-01/`.

| cputime_adjust form | JIT instructions | Bytes | Spill slots | Stack accesses |
|---|---:|---:|---:|---:|
| RT original, old divider loop |177|614|7|14|
| Composed arithmetic |362|1167|9|20|
| Composed + early MOV32 |354|1130|10|23|
| Unchanged allocated restart |362|1167|9|20|
| Composed + late MOV32 |358|1143|9|20|

The composition applies the already tested narrow normalization and four
shared scalar decisions before inlining two-digit division, recognizes one
complete high/low product, then reuses two adjacent correction products.
It preserves the old bounded divider on inputs outside the nonfaulting fast
domain. The larger static body avoids 64 rounds on that domain. The original
machine cycle has 28 instructions; the composed retained fallback has 27.
For returning two-word-divide paths excluding that cycle, conservative machine
CFG bounds are 166–270 instructions, early selection 159–263, late selection
163–266. These ignore scalar correlations, exclude native callee bodies and
are neither sampled execution counts nor timings. [Paths](paths.csv).

Early selection finds six projections: twelve shifts disappear, six MOV32s
appear, five other arithmetic/copy instructions disappear and three stack
accesses appear. Net −8 instructions conceals the larger frame. The new late
pass finds four adjacent pairs: eight shifts become four MOV32s; every other
machine opcode count stays equal. Its final JIT changes only those shift/move
categories, preserving nine slots and all 20 stack accesses. No extra virtual
registers enter allocation. [Origins](origins.csv), [machine effects](machine-effects.csv).

The control `vruntime_eligible` has no division/product/reuse match. Early
selection yields 176 instructions/656 B/one slot; later selection yields
185/686 B/two slots, from 189/707 B/two. Thus postponing all such selections
would lose an observed allocation improvement. These results establish no
universal placement or faster per-call form.

Normal emission equals the unchanged pre-allocation restart in both roots.
Restarting after allocation instead permutes nine cputime and four arithmetic
spill offsets; the vruntime bytes stay exact. Complete BPF comparison accepts
only an aligned, bijective eight-byte frame-offset permutation, with all
other instruction bytes equal. A separately loaded unchanged allocated
scheduler control has identical counts and supplies the paired late baseline.
No byte-identical restart claim is made for cputime. Source IR printouts also
reorder predecessor comments; the retained diff changes no instructions or
metadata. [Round trips](roundtrip.csv). Source loads/stores/volatile operations,
atomics/inline assembly/native calls and loop counts remain unchanged. The
source cputime lock/unlock calls, checked accesses and failures all stay. Their
native bodies retain conditional lock slowpath/preemption calls, shared with
the native version; their recursive execution is not priced here.

Eight real KVM guests complete: three source-code dump/control guests, one
native arithmetic guest, three compiled arithmetic guests and one switch.
Ten native-context source loads plus four switch copies admit, two functions
each. The three scalar programs retain nonzero BTF and match every full
quotient/remainder field of 65,536 separate native DIV records each: 9,908
zero-high, 4,942 small-divisor and 50,686 normalized cases, all 32 shifts.
Three invalid fixture inputs preserve their guarded rejection/output policy.
This validates the composed scalar divider, not full Linux scheduler state or
the combined product/divider as one observed Linux call. Earlier product
proof/tests are inputs to this experiment, not new comparisons here.

Nine legal machine controls pass: two physical-register positives, wrong
shift counts, signed right shift, intervening read/write and disabled ISA
controls. An initial malformed positive had mismatched tied registers and
correctly failed LLVM machine parsing before the pass. Initial setup also
looked for RT's retired raw manifest; it was replaced by retained manifests
and prepared units. These are setup/test failures, not verifier refusals.
All diagnostics remain raw. No source branch, budget or safety check changes.

All matching native bodies/callees and 18 direct incoming edges from 12 full
callers are retained instruction by instruction. Caller bytes stay equal.
Both later-selected objects publish/update/restore together under BusyBox
CPU-hotplug/RR work, one journal, zero errors and six actual matching entry
readbacks. Each native entry still takes one extra binding JMP, with no new
per-call counter, lookup or lock. This subset adds no member or source-hit
coverage to RT's reported 139. Synchronized publication does not prove whole-
call quiescence or safe physical retirement of suspended frames.

No product/kernel/JIT change occurred. The borrowed image's historical 2048
subprogram cap remains, upstream parent 256; these are diagnostic loads,
not upstream-cap replay. The few-nanosecond target remains unestablished.
[Exact U/V/P/RT shape and remaining work](handoff.md).

[Finished raw output retired after push](cleanup.md); canonical inputs remain,
and PX2 retains zero owned `.build` trees.
