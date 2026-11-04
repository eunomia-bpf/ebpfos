# Allocation-order and migration loops admit as compiled steps

Cutting both actual loop backedges in the saved `__zone_watermark_ok` body
admits independently verified compiled steps under stock limits. Native
execution of the saved and transformed LLVM bodies agrees across 45,864
comparisons, including exact read traces, while a record-pointer spill
exposes a separate admission trap. This follows the [core block-cut control](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/README.md)
and [caller-order control](../../native-abi/zone-order-call-boundary/README.md); it measures
actual resumable compiler output rather than another caller-range premise.

## Input, transformation and guests

Raw: `results/proto-zone-compiled-steps-20261011/`. The selected lowered IR
comes from retained
`results/proto-core-verifier-loop-cuts-20261010/__zone_watermark_ok-original-ir.gz`,
a command header followed by that prototype's LLVM output. It originated
from its saved `181917Z` compiler. The runner assembles this small module
with LLVM 18.1.3 and reuses the frozen driver at
`results/proto-bitmap-word-loop-20261011/driver.gz` for load fixtures. Both
inputs are captured compressed in each attempt. This is a historical
selected function, not a fresh WK cache row or a compile from the current
shared tree. Its original reads and three real read helpers remain.

[shape.cpp](shape.cpp) builds a fresh capture block for four register
arguments plus the original two-cell scalar tail. It clones the original
i1-returning body into a u64-status function, spills cross-block values and
PHIs, then repeats spill selection for new PHI loads. It redirects the two
backedges to status-0 pending returns and resumes at their original headers.
Original exits write the Boolean answer and completed phase; status 1 means
completed, 2 invalid phase or NULL record. Phase 0 captures arguments once,
1 resumes the outer allocation-order loop, 2 the inner migration-type loop,
and 3 is sticky completion. Four/sixteen-step groups use ordinary direct
calls and stop when a call completes. Source loops, comparisons, original
volatile read widths and all original iterations are retained. Nothing
changes verifier semantics or budgets; no arbitrary source attempt cap or
caller order bound is introduced.

The corrected record is 34 u64 cells/272 bytes: six input cells, phase,
answer and 26 conservative spills. [arguments.csv](arguments.csv) describes
the fixed cells, [state.csv](state.csv) records both compiler layouts.
The unoptimized spills include duplicate captured values and addresses;
272 bytes is measured generated transport, not a minimum. The argument-cell
address is derived from the current record after the NULL check on every
entry. Kernel zone/list addresses retain full-width source values; they
are not newly granted pointer capabilities.

[guests.csv](guests.csv) cites all five real `-enable-kvm` serial streams:
two native guests, one original-load guest, and two step-load guests, each
four CPUs/4 GiB with canonical Linux 7.1.8 #10 SMP PREEMPT read in place.
Clang/LLVM is 18.1.3; BPF code generation is v3; QEMU is 8.2.2. The libbpf C
API loader, BTF reader, transport, tool binaries, source freezes, compiler
commands, emitted objects/IR and own-work archives remain compressed in raw.

## Stock limits and the pointer-reload failure

[admission.csv](admission.csv) cites seven loads:

| Variant | Loaded slots | Processed instructions | Total/peak states | Result |
|---|---:|---:|---:|---|
| Original | 178 | 323,447 | 3,854/3,854 | 8,193 jumps too complex |
| First step | 266 | 141 | 9/9 | scalar dereference |
| First four-step group | 281 | 156 | 11/11 | scalar dereference |
| First sixteen-step group | 329 | 204 | 17/17 | scalar dereference |
| Corrected step | 259 | 342 | 18/18 | admitted |
| Corrected four-step group | 274 | 357 | 20/20 | admitted |
| Corrected sixteen-step group | 322 | 405 | 26/26 | admitted |

The original stops at the jump-sequence limit before the logged 1,000,000
processed-instruction limit. The earlier source/caller audit explained the
signed induction index originating in an unconstrained unsigned order;
a caller's Linux-sized range did not constrain the independently verified
global. These cuts avoid that proof burden by preserving the work in
acyclic calls, without selecting a new source range.

The first spill pass stored `record + 32`, the original scalar-tail address,
in a u64 record field. Stock diagnostics show the stored register as
`mem(sz=280,imm=32)`, its reload as `scalar()`, and the following direct
argument load failing `R1 invalid mem access 'scalar'`. Native output still
matched, so native equivalence alone did not predict admission. The corrected
C++ transform retains this known constant record-relative GEP outside scalar
spill selection and moves it after the NULL guard, where it dominates all
phase entries. It names the current record, whereas kernel addresses must
remain source captures. It removes one spill and seven loaded instruction
slots in each step object. This repairs an address derived from an already
checked argument; it performs no cast granting authority to a stored word.

The original uses stock log level 4 with a 64 KiB buffer to retain compact
terminal statistics without serializing its enormous instruction trace.
Step controls use stock level 2/256 MiB diagnostic storage for named checks.
Only diagnostics differ. [named-checks.csv](named-checks.csv) retains
independent safety successes for corrected `zone_step`, three read helpers,
and each group. The loader counts 5/6/6 BTF globals including the entry;
named independent successes are 4/5/5. A successful rc 0 with errno 22 is
stale errno, not a rejection. [btf.csv](btf.csv) and
[diagnostics.csv](diagnostics.csv) retain prototypes/linkage and argument
messages. [unchanged-original.csv](unchanged-original.csv) confirms the
original object is byte-identical in both attempts; it is loaded only once.

[functions.csv](functions.csv) gives static costs. Original root: 156 slots,
24 stack bytes. Corrected step: 229 slots, zero stack bytes, 40 memory-load
and 43 memory-store sites. Group callers: 15/63 slots, zero stack bytes.
Three real read helpers each have two slots. These are emitted code/stack
measurements, not executed spill counts or runtime cycles.

## Native execution and captured inputs

[native.cpp](native.cpp) runs native machine code built from the original
and transformed LLVM in userspace inside KVM. The four source parameters
and scalar-tail values are identical on entry. Private byte objects use the
emitted layouts in [layout.csv](layout.csv): zone 1,216 bytes, free area 72,
list head 16; zone highatomic/reserve/free-area offsets 48/56/192 and
free-area counter offset 64. Heads are self-linked or linked to an allocated
private dummy node; addresses remain live throughout each comparison.

[patterns.csv](patterns.csv) gives fourteen shapes: zero counters, nonzero
counters with empty scanned lists, or a nonempty list of migration type 0–3
at order 1, 5 or 10. Nonzero counters with empty heads are deliberate
fall-through diagnostics; their allocator-wide consistency is not proved.
Orders are 0–11 and 31; class indices 0–2; flags are
0/8/16/32/48/512/568. [watermark-inputs.csv](watermark-inputs.csv) records four
mark/free-page pairs including negative/zero free pages. Orders above 31
and invalid class indices are not executed; source shifts/addressing outside
that tested domain are not made valid by this prototype. Fourteen shapes ×
thirteen orders × three classes × seven flags × four pairs × three group
sizes gives 45,864 final comparisons.

All answers agree with the saved source and a separate C++ predicate using
page accounting, reserve adjustments and the designated free-list position.
Every read agrees in address, returned value and width. Native-only hooks
observe each real read; native purity/capture attributes are removed because
those hooks log addresses and can modify argument cells. BPF has no hooks.
The original and step run separately on the same fixture allocation; no real
zone or allocator is modified. This is a saved-body comparison, not a call
into the live allocator or an invariant proof for Linux zones.

[matrix.csv](matrix.csv) retains complete per-pattern/order/group counts,
84 comparisons per row across classes, flags and watermark pairs.
[samples-1.csv](samples-1.csv), [samples-4.csv](samples-4.csv) and
[samples-16.csv](samples-16.csv) retain 364 representative cases each: class
0, flags 0/568, and the above-watermark pair. Every failed case would also
be retained there; none occurred. Complete case tables remain compressed in
raw. The adjacent extracts together are below 1 MB.
[summary.csv](summary.csv) cites both native runs and records zero answer,
trace, completion, phase, NULL, canary and relocation errors. The corrected
record resumes from a different allocation after every one of 52,787 pending
returns, with its old allocation cleared. Groups 1/4/16 produce
42,305/9,321/1,161 pending returns, with maximum calls 30/8/2; outer/inner
counts sum to each total. Each group column observes 84,305 source reads.
The two attempts' entire case tables and mutation outputs match. The original
read count reaches 51 in the longest tested case. Completed and invalid
phase calls perform no further source reads or writes; NULL records return
status 2 without a read.

[mutations.csv](mutations.csv), raw `attempt-2/native/mutations.csv.gz`, adds
three controls that change all six input cells after the first pending group.
The old fixture has a suitable order-10 list; the new cells name another
empty zone and change order, mark, class, flags and free pages. The saved
source receives the same cell write before the corresponding next read,
after 4/8/24 source reads; its registers and initial tail loads already
captured the originals. Source and correct steps return true with identical
traces, while fresh phase-0 restart returns false in all three. Both fixtures
remain live. This establishes tested argument capture, not arbitrary live
zone mutation, source writer synchronization or kernel-context transport.

## Attempts and remaining scope

[attempts.csv](attempts.csv) cites `attempt-1/` (native success, original
jump-sequence failure, three pointer-reload failures), `attempt-2/` (unchanged
native answers and three corrected admissions), and a host extraction typo.
The reporting field `stage` initially collided with the loader's `stage`;
using `variant` repairs the report. Its initial script/log are retained at
`extract-initial.py.gz` and `extract-initial.log.gz`; no guest result changes.
All raw outputs remain compressed after publication; scratch is retired
only after analysis and CSVs are committed and pushed.

No BPF entry executes, timing is measured, whole-image batch runs, verifier
changes, product edits or WK admission gains are claimed. Source/kernel
pointer authority, lifetime, locking, allocator consistency and legal
same-CPU/IRQ/RCU re-entry remain separate obligations. The saved read-helper
ABI admits untrusted-address direct reads; it is not evidence that the
record implements the approved typed-store model. The compiler lesson is
scoped: backedge cuts remove this function's jump-sequence rejection, but
transport must retain both source-time captures and bounds of addresses
within its own current record.
