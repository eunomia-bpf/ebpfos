# Direct scheduler loop prefix: handoff for U, V, P and RT

A finite direct prefix passes the normal verifier and the tested native
comparisons, but loses to four source steps per helper callback. Keep the
preceding four-step form. Promoting private state reduces its source record
but creates more register spills; smaller state does not guarantee faster code.

Raw evidence: `results/proto-sched-priority-direct-prefix-20261015-01/`.
[Counts](counts.csv), [guests and image identities](guests.csv),
[admissions](admissions.csv), [matching calls](checks.csv).

## Exact compiler shape

The C++ LLVM18 pass in [shape.cpp](shape.cpp) recognizes one helper181 call,
inside `cpupri_find.bounded.group1`. It requires a constant valid count N,
zero flags, unused helper result and callback ordinal, an unshared leaf
callback, and a fresh initialized 72-byte root stack object. Every enclosing
driver must preserve that object's privacy. State uses are fixed-offset,
aligned ordinary loads/stores, null comparisons, debug/lifetime operations
or transport along the examined helper chain. Escapes, other helper users,
volatile/atomic accesses and variable offsets are refused. Subword boolean
updates are preserved. All nine root words must be initialized before the
outer helper. Prototype applicability limits are not source loop bounds.

[State layout](state.csv) records every word and byte offset: phase, result,
CPU-priority address, output-null flag, converted priority, next bucket,
task pointer, output pointer and saved-argument pointer. The original cut is
at the bucket back edge after incrementing the next-bucket word and marking
the phase pending. This is synchronous state within one call.

The new driver copies those words into a private local record, executes up
to P original callback visits in a direct BPF loop, and stops on the first
original nonzero callback return. It copies state back and skips the helper
if complete. Otherwise the original helper resumes with N−P visits and the
saved source bucket/phase. NULL context takes the unchanged N-visit path.
N=8,388,608; P=32/128 leaves 8,388,576/8,388,480 visits. Outer helper counts
remain unchanged. No source work is dropped or replaced by an error return.
Input 7's successful match after 99 buckets exercises real continuation after 32.

`memory` uses P=128 plus ordinary InstCombine, SimplifyCFG, EarlyCSE, GVN and
DSE. `ssa32`/`ssa128` additionally use scalar replacement. Ordinary cleanup
already promotes most state in `memory`; it is not a forced-memory control.
The original root record remains. All source reads, barriers, writes and
checks remain subject to normal optimization and verification. No kernel,
bytecode or verifier rule changes; the 1,000,000 instruction limit is unchanged.

## KVM measurement

Eight guests produce 34 full-object admissions, with no loader/verifier
refusals. All 207,552 timing windows / 2,329,440 timed calls match native
returns and complete object-array bytes. [Host diagnostics](diagnostics.csv)
record two early recognizer refusals, a macro compile error and a missing
quad IR file during inspection; none is a guest execution result. The quad
IR was regenerated from the committed group pass and reproduced its executed
ELF. [Sixteen host controls](controls.csv) pass, including parent-driver
escape and unexamined helper-user refusals added during review.
[Final source replay](replay.csv) reproduces all six transformed executed ELFs.

Separate native/step/four-step/memory/SSA32/SSA128 guests each measure three
copies of `balance_stop`, `sched_get_rd` and `cpupri_find` over 16 inputs:
63 single-call samples and 31 windows of 32 calls per path. Each call gets an
independently initialized native-layout object. Native runs outside timing,
initial bytes are restored, then the timed result and all bytes are compared.
Bindings resolve before TSC reads; no activation lookup, lock or counter runs
inside them. Four vCPUs, 2 GiB, CPU0 affinity, TSC before/after, and disabled BPF
runtime statistics are recorded. Globals/per-CPU data use real Linux storage.
A final guest alternates five compiled forms over three resident copies,
with native control timings. The shared host is not assumed exclusive.

This is the frozen 135-body linked object: historical coverage 100/135, 35
untimed; 99 of 100 remain admitted in WK's completed 183356Z table with 189 own
admissions. [Coverage](coverage.csv). These bodies, not every latest admitted
body, are timed. Native functions/image are unchanged from the preceding
pushed measurement. No real Linux entries are activated. This frozen CPUpri
packet ABI is not the original native ABI; RT owns entry binding and switching.

## Cost result

For 100 buckets, separate-guest median ns/call:

| native | step | four-step | memory128 | SSA32 | SSA128 |
|---:|---:|---:|---:|---:|---:|
|132.82|938.77|715.95|850.33|893.46|825.33|

[Native comparisons](comparison.csv), [all per-input tails](latency.csv).
The paired guest costs 716.27 ns four-step, 820.33 memory, 950.96 SSA32 and 796.89
SSA128. Same-trial four-step savings are 108.75/235.32/81.88 ns respectively;
every copy loses with every new prefix. SSA128 loses 71.25–110.31 ns across
copies at 100 buckets,80.94 ns median at 99 buckets,9.06 ns at 9, and 2.19 ns for
an empty scan. [Paired results](paired-summary.csv), [copies](paired-differences.csv).
SSA128 still beats the one-step form by about 147 ns; it loses to the best
previous form. SSA32 resumes one-step callbacks after 32 visits, whereas
SSA128 finishes the tested 100 visits directly.

In the real-entry load context, all forms have 841 writer rows and 152 linked
functions. Normal verifier work is 19,586 four-step,597,360 memory, 121,411
SSA32 and 433,167 SSA128. Whole-object JIT sizes are 23,824/23,539/23,619/23,622
bytes. The direct prefix makes the proof much more expensive without winning.

## Attribution and compiler decision

[Frames](frames.csv), [executed JIT](code.csv), [IR](ir.csv):

| group1 form | local object | spills | BPF frame | JIT bytes | static frame operands |
|---|---:|---:|---:|---:|---:|
|four-step|0 B|0 /0 B|0 B|164|6|
|memory128|72 B|8 /60 B|136 B|1,085|44|
|SSA32|1 B|9 /68 B|80 B|1,172|46|
|SSA128|1 B|9 /68 B|80 B|1,175|46|

The root 72-byte record and fallback callback's 8-byte spill remain. Scalar
replacement shrinks the temporary to one boolean byte but increases spills:
loop state and counter stay live across checked-reader calls. Static frame
operands include address calculations; they are not executed spill counts.
The four-step callback has 14 protected-read guard sites across four visits
versus five for one original visit/prefix body. Composition combines some
checks as well as amortizing callback entry. Its 12 static calls correspond
to three per cloned visit, not three executed calls on every source path.
Neither spill count nor static guard count supplies an additive timing model.
Memory-minus-SSA128 is 25.94 ns at 100 buckets, but one copy loses 1.56 ns;
state promotion alone has no consistent win. [Differences](memory-ssa128-differences.csv).
All 135 source-root BPF bodies remain equal after resolving function addresses;
changes are confined to outlined helpers/counts. [Root comparison](source-roots.csv).

[Contributor ranking](contributors.csv) and [root census](contributor-census.csv)
cover 135 originals/100 historically timed bodies, ordered by largest observed
fixture excess, without BusyBox weights. Loop state/check work ranks first;
[four-step grouping](../sched-priority-callback-groups/README.md) saved about 260 ns
on long scans. Repeated argument reads/code generation rank second;
[known argument-word reader inlining](../sched-cpu-query-cost/README.md) saved
1.6–2.8 ns. Root spill reassociation saved 0.6–1.9 ns in
[vruntime_eligible](../sched-eligibility-body-cost/README.md). Source-native lock
calls cost about 9 ns in both forms in the completion study. Root-only counts
miss CPUpri's outlined loop/spills; 35 untimed bodies prevent a set-wide total.

For U/V: retain short-circuit four-step composition and its original allowance.
Judge state promotion after register allocation; reduce proven-invariant
reader/check work and shorten live ranges across calls while preserving typed
pointers. For P: do not adopt this costly proof shape as a default. For RT:
use the positive grouped form and real storage/authority path. This prototype
adds no activation/quiescence mechanism or live-entry count.

[Raw-output deletion record](cleanup.md), [removed paths](retirement.csv).
The current run and predecessor recovery archives were deleted after their
analyses/CSVs were pushed and inspection finished. Fresh replay requires
regeneration. In ir.csv, helper_count=0 means absent/nonconstant, not a
zero-visit allowance; the dynamic remaining counts are specified above.
