# Analysis and handoff to U, V, P and WK

Raw `results/proto-sched-budget-cold-remainder-20261016-01/` records two
completed KVM guests and two failed candidate transports. `initial/` retains
the first four-form guest and its source/extracts; `kvm/cost/` contains the
final five-form guest. Never pair samples across these guests.

The unchanged image is SHA256
`4523b5a21be188f8e51102bd6ed6881672ccde8c428040a72018b97042efd21a`,
with BTF `30e391a06231dfe5bf6ee46aaaea9f0346027cc45f8e614d5f73120bdc3442bb`.
Retain WK062409Z/compiler `fab7fa73a013e09e6e5a2b7946fb80e998873686`,
LLVM18.1.3/BPFv4, normal checker/JIT and every limit. The retained image has
the approved generic type rules and historical2048-function cap; every
program here contains only two or three functions, below upstream256.
Canonical IR/BTF/images and borrowed build trees are read in place.

## What is measured

A register-only unsigned recurrence updates
`x=(x^(x>>7))*0x9e3779b1+i`, starting at1337. The bound form's input contract
allows0..128. The budget form has no maximum argument contract: a compiler
branch at the actual back edge uses the stock `may_goto` escape and returns
−ETIMEDOUT on failure. Both return complete64-bit results on normal inputs.
This is not a source bound for a scheduler loop or a transformed Linux body.
The old U fixture's16–128-iteration prices use another image; its readings
are not combined with these0/1/2/8/64 cases.

CPU0 is pinned. Both ends of each guest report TSC; BPF statistics are off.
The timed caller makes256 direct worker calls between two ordinary clock
helper calls, with a checksum loop. Its validation call precedes the clock;
result checks follow it. The same caller shape applies to every arm. Three
copies each warm up, then execute63 rotated paired rounds per input. Each
window checks its full64-bit initial result and sum against independent
constants; the C++ controller independently recomputes those constants.
Seventy-five additional calls check complete results. Report p95/p99/max
window averages, not individual-call tail latency. No fentry observer,
activation switch or source native import is inside a normal worker.

The final guest has150 normal and three stress program admissions, three
invalid-bound refusals,4,725 windows and1,209,600 timed calls. Every stress
form actually returns−ETIMEDOUT; no normal call does. Maximum recorded
per-program verification work is2,979 instructions. All seven final log
summaries retain limit1,000,000 without truncation; their maximum1,167 is
only the last program of each object, not the maximum over all loaded
programs. The first guest separately has122 admissions, three refusals,
60 result controls, two budget errors,3,780 windows and967,680 timed calls.
[Loads](loads.csv), [checks](checks.csv), [limits](verifier-limits.csv),
[initial tables](initial-costs.csv).

## Exact compiler shape and generated instructions

The C++ pass peels exactly one source iteration using LLVM's loop utility,
then outlines only the remaining scalar loop using `CodeExtractor`. The
caller handles zero iterations and the peeled one-iteration exit. The
helper receives four arguments: widened next index, current64-bit result,
widened source limit, and an8-byte private output cell in the caller frame.
It starts at the next source iteration; no source operation is repeated.
Normal status0 permits the caller's one output read. A nonzero status
returns−ETIMEDOUT first. This keeps arbitrary source result bits separate
from failure and leaves every reachable path visible to the verifier.

The stock budget remains inside the helper. Its own frame adds16 bytes:
counter65535 and timestamp0. `kernel/kernel/bpf/fixups.c` initializes those
slots once per function entry, even before a zero-iteration source exit.
Ordinary back edges load/test/decrement/store the counter; only reaching
its refresh point calls the ordinary timer routine. The timestamp is first
sampled then, not on each function call. It is a timed budget refreshed
every65535 edges, not a fixed65535-iteration source limit. None of the normal
inputs reaches the refresh; the stress inputs exercise the real timer and
error return. No check, counter, clock rule or budget is weakened.

The bound worker is69 bytes/23 x86 instructions. The budget worker is148/41.
The18 additional static instructions consist of three frame/setup
instructions, seven counter instructions, two rare timer-refresh
instructions, two compiler branch trampolines, one additional loop-control
branch, one shifted-index correction and two error-return instructions.
The zero-iteration path executes setup without a back edge. Both workers
retain ordinary IBT/frame entry and return. [Every BPF instruction](bpf-instructions.csv),
[every JIT instruction](native-instructions.csv),
[all372 instructions in four complete representative caller paths, with origins](instruction-origins.csv).

The outlined caller is94 bytes/27 instructions; its helper is140/39.
Total234 bytes exceed the148-byte budget worker. The caller has an8-byte
output cell and one direct E8 call, but no budget setup. Neither worker
spills callee-saved registers. The timed diagnostic caller's four saved
registers and checksum loop belong to the common measurement path; no
per-call argument map, lookup, lock or native adapter is introduced.

The initial outlined helper stores its scalar result through the private
output address on **every** remaining iteration. A paired C++ variant
moves that simple, sole output store to the unique normal return after
checking that its value dominates that return. Only successful output is
observable; failure returns before the caller's read. Input scalars remain
in registers. The exact JIT changes the store from offset0x45 inside the
loop to0x7d on normal exit. At64 source iterations this changes63 output
stores to one. Static helper size remains140 bytes/39 instructions, with
identical budget setup and counter work. This prototype covers a private
scalar result, not source stores, shared/volatile/atomic state or escaped
output addresses. [Shape](shape.csv), [code counts](code.csv).

## Results and limits

The final paired budget-minus-bound median ranges across copies are
0..0.3125ns at0 iterations,0.3125..0.625ns at1,1.8359375ns at2,
8.8671875..9.453125ns at8 and32.02734375..47.8515625ns at64.
Peeling/outline minus budget is−0.8984375..−0.3125ns at1 but adds
1.20703125..17.109375ns at64. The first guest has a narrower64-iteration
budget range46.64453125..47.81640625ns; it stays a separate observation.

Moving the output store changes paired medians by−0.5859375..+0.625ns at64,
with signs varying across copies; no consistent speedup. Identical bound
workers have byte-identical JIT bodies and differ by0..7.45703125ns at64
in the final guest. Host scheduling/frequency, placement and temporal effects
are not isolated. Paired medians are not additive; differences between
separately computed medians need not equal the median paired difference.
Keep all negative values and outliers. Peeling also constant-folds the first
recurrence, so its benefit is not an isolated price for two stores.
[Exact costs](costs.csv), [every pair](paired.csv), [all window averages](samples.csv),
[summary/tails](summary.csv).

A host attempt first retained the old helper's loop debug scope and failed
LLVM verification; rebuild actual primitive parameter/return descriptions.
A later candidate accidentally marked the external worker local in BTF.
Its64-iteration timed caller refused at1,000,001 instructions in caller
context. An attempted diagnostic exclusion then stopped at the function-count
assertion on a specialized zero-iteration caller. Neither has valid timing.
Preserving actual global/static linkage repairs both; restore **all** original
callers and check the consumed linkage before ordinary loads. The final
five-form guest admits them all. This is a metadata/verification-context
bug, not a measured complexity cost of moving the store. Failed sources,
logs and objects remain under `attempts/`. [Failures](attempts.csv).

## Handoff

U/V: prefer the existing source-bound proof when available; it avoids repeated
counter work. Peeling a proven finite prefix can isolate budget setup, but
needs legal effect/context boundaries and adds call/result transport. For
an outlined private result, sink output only after proving non-escape and
success-only observation; static code reduction or fewer executed stores
alone does not establish a speedup. Preserve actual callable linkage and
all parameter descriptions through extraction. P: retain the normal timer
implementation; this experiment justifies no checker/JIT change.

WK: the independently retained admission hedge stays286/827 versus150 in the
matched control omitting inserted NULL/backedge passes and prototype bounds
rules (+136 known bodies). Other compiler checks remain in that control.
Both compile778;337 reject,155 are unexamined,49 uncompiled. All827 source
attempts/statuses remain in the [existing census](../archive/typed-memory/sched-memory-use-null-checks/functions.csv).
This step adds no admissions, native scheduler comparison, in-place entry,
BusyBox execution or evidence of source completion after a budget error.
The requested entire-set timing and a complete827-body admission verdict
remain unestablished; pointer origin, lifetime, write authority and callback
typing cannot be supplied by more scalar checks. Nothing enters product code.


After analysis and CSV push `181ad47e5`, the completed raw tree was retired
(1,625 files; 84,336,640 allocated bytes). Source and extracts remain.
[Removed paths and reader checks](retirement.md).
