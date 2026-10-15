# Finite direct loop prefix: result for U, V, P and RT

The finite direct prefix passes the normal verifier and the tested native
comparisons, but loses to the preceding four-step callback form. Retain that
form for this scheduler loop. This is a compiler experiment, with zero new
real entries activated; RT owns the live linked-object switch.

Raw evidence is `results/proto-sched-priority-direct-prefix-20261015-01/`.
The eight KVM guests,34 successful full-object admissions and all207,552 timing
windows /2,329,440 timed calls are extracted in [counts](counts.csv),
[admissions](admissions.csv), [checks](checks.csv) and [guests](guests.csv).
There are no guest loader or verifier refusals. Two early host builds refused
the recognizer's initially over-restrictive eight-byte state-access premise;
subword private accesses were then supported. A host control build initially
failed because an included prototype overwrote the renamed `main` macro;
push/pop now preserves it. [Fourteen host controls](controls.csv) pass after
that repair. [Final source replay](replay.csv) reproduces all six executed
transformed ELF objects byte for byte. These host checks are compiler diagnostics, not KVM evidence.

## Exact compiler shape

[shape.cpp](shape.cpp) recognizes the leaf helper181 call in
`cpupri_find.bounded.group1`. It requires zero flags, unused helper return and
callback index, one callback user, no nested helper in that leaf, and an exact
fresh72-byte root stack object reached unchanged through the group2 driver.
Every eight-byte root word must be initialized before the outer helper. State
uses must be fixed-offset aligned ordinary loads/stores, null comparisons,
debug/lifetime operations or the existing helper's context transport. Escape,
volatile/atomic accesses, shared storage and variable offsets are refused.
Subword boolean updates are preserved. The256-byte state and128-visit prefix
bounds restrict prototype applicability; they do not cap source work.

The transformation copies the nine saved words into a private local record,
executes up to P original callback visits in a direct BPF loop, and exits at
the first original nonzero callback return. It then copies the updated words
back. On completion it skips the helper. Otherwise the old helper resumes
with N-P visits; the source bucket/phase remains in the saved state. A NULL
context takes the unchanged N-visit path. N=8,388,608, P=32 or128, so the
remaining count is8,388,576 or8,388,480. Outer helper counts remain unchanged.
No work is discarded, no exhausted prefix returns an error, and no new Linux
source bound is asserted. The prefix ordinal is separate from the original
bucket index. Input7 has a late successful match after99 bucket visits, so the
32-visit form exercises continuation and its output write.

`memory` uses P128 with ordinary InstCombine, SimplifyCFG, EarlyCSE, GVN and
DSE. `ssa32`/`ssa128` additionally use scalar replacement of the private local
record. Ordinary cleanup already promotes most state in `memory`; it is not
a forced-memory control. The root72-byte record remains in every form. Source
read helpers, barriers, native calls, source results and output writes remain.
No bytecode rewriting or verifier change is involved. Typed Linux globals
and per-CPU data still resolve to real kernel storage, not private maps.

## Measurement and result

The frozen derived image and layouts are recovered from the preceding pushed
prototype. Native Linux functions execute unchanged and separately from the
compiled timing guests. The source is the same135-body object, not a claim
that all of WK's newer189 admitted bodies were timed. Historical coverage is
100/135;35 remain untimed, and99 of100 remain admitted in the frozen WK
20261015T183356Z table. [Coverage](coverage.csv). No coverage grows here.

Each separate guest measures three copies of `balance_stop`, `sched_get_rd`
and `cpupri_find`,16 inputs,63 single-call samples and31 windows of32 calls.
Each call uses an independently initialized native-layout object. The native
oracle runs outside timing, the initial bytes are restored, then every return
and complete object-array byte is compared. Bindings are resolved before the
TSC window, with no activation lock, atomic counter or lookup inside it.
Four vCPUs,2GiB, CPU0 affinity, TSC before/after and disabled BPF runtime
statistics are recorded. Other lanes share the host, so absolute differences
are supported by a final alternating-form guest with native control timings
and three resident copies, not by an assumption of exclusive host use.

Separate100-bucket medians in ns/call: native132.82, previous step938.77,
four-step715.95, memory850.33, SSA32 893.46, SSA128 825.33.
[Comparisons](comparison.csv). Tails and controls are in [latency](latency.csv).
In the paired guest, the same100-bucket input costs716.27 ns for four-step,
820.33 memory,950.96 SSA32 and796.89 SSA128. Same-trial differences give
four-step savings108.75/235.32/81.88 ns respectively; all three copies lose
with each new prefix (SSA128 loses71.25–110.31 ns). At99 buckets the SSA128
loss is80.94 ns. At9 buckets it loses9.06 ns; even empty scans lose2.19 ns.
[Paired summary](paired-summary.csv), [copy differences](paired-differences.csv).
Incremental memory/SSA128 differences are retained separately in
[memory/SSA128](memory-ssa128-differences.csv), not conflated with removing all
saved-state traffic.

The real-entry load context uses P's normal controlled image identified in
[guests](guests.csv),841 real writer rows and152 linked functions. Processed
instructions are19,586 four-step,597,360 memory,121,411 SSA32 and433,167 SSA128,
all under the unchanged1,000,000 limit. Whole-object JIT bytes are23,824,
23,539,23,619 and23,622. Smaller code/state does not imply faster execution or
an easier proof. The measurement entry uses its established argument packet;
this result does not make `cpupri_find` eligible for a real native entry.

## Compiler decision and remaining attribution

Across the retained scheduler cohort, loop proof state/callback work remains
the largest demonstrated cost; previous four-step grouping saved about260 ns
on long scans. Native calls and source operations establish the remaining
baseline; fixed call binding itself was already measured within a few ns of
a direct call in the earlier binding prototypes. Smaller leaves, checked
readers and spills have smaller measured wins in the preceding cost studies.
This experiment tests a second candidate removal: direct prefix execution
with private state promotion. Its end-to-end cost regresses. Do not infer a
spill or check saving from IR alone, nor assign each nanosecond additively:
final register allocation, branches and instruction scheduling interact.
A final machine-code comparison is still needed to separate those causes.
U/V should retain the positive four-step composition and reject this prefix
as a default. P should note the much larger proof work. RT can use the
already-admitted grouped object; this prototype adds no activation or
quiescence mechanism and makes no whole-set retirement claim.

## Raw-output retirement

After this measurement was pushed, older own raw outputs were deleted under
the disk-emergency instruction. [Removal record](cleanup.md), [paths and
pushed evidence](retirement.csv). The current run remains for active code
inspection; predecessor recovery archives have been removed.
