# Fixed storage lost its entry-block placement or occupied too many scratch slots

Fixed-size storage can become a dynamic BPF allocation when a lifter emits it at a conditional callsite or an ABI clone inserts a new entry before it. Repeated fixed temporaries can also overflow the earlier storage pass's frame. Placement, lifetime and safe reuse are compiler obligations distinct from byte size. The dated controls below distinguish these manifestations and their next failures.

## What happened

On 2026-10-05 [a059462d](https://github.com/eunomia-bpf/ebpfos/commit/a059462d) repaired DIV64 remainder storage. The [DIV slot record](../history/toolchain-before-end-state/p-loop-native-entries/DIV-SLOT.md) identifies `cputime_adjust` failing with `unsupported dynamic stack allocation`: MC had already lifted the instruction, but allocated its private remainder slot at the source callsite. Moving each distinct slot to the function entry preserved synchronous write-before-read and source effects. A conditional-call fixture reproduced the old failure; 200,000 defined-domain native comparisons passed. The [full unified comparison](../history/toolchain-before-end-state/p-loop-native-entries/UNIFIED.md) measured 778 to 779 compiled, with this root the only gain. Admission and composed execution stayed unmeasured. Raw: `results/p-div-slot-20261005/`, `results/p-unified-loops-20261005/`.

The distinct 2026-10-10 stack-reuse failure is recorded in [scalar argument packet lifetimes](scalar-argument-packet-lifetimes.md).

The 2026-10-03 [I Steps 3–4](../history/toolchain-before-end-state/orphaned-bindings/i-indirect/STATUS.md) exposed 874 native dispatch branches each allocating a four-byte counter lookup key. The arena pass spilled the large frame before later optimization; `__hrtimer_run_queues` then failed `EBUSY`, processed zero instructions, because the added allocation introduced an exclusive-map conflict. Reusing one key-zero slot per function preserved all target comparisons/calls/counters: helper consumption was synchronous. The same frozen 999-root comparison recovered that admission and retained every control object/admission, finishing 272/96 versus 257/94; no composed gain. Raw: `results/i-indirect-20261003/{step3,step3-isolated-retry,step4}/`. Inference: per-site fixed temporaries remained simultaneously live to an earlier storage pass. Reuse is valid only with the evidenced synchronous consumption; nested or escaping uses need distinct storage/lifetime analysis.

On 2026-10-05, 40e7c774 repaired the defined-call ABI clone by moving only original entry-block static allocations into its new prologue. A same-input ksys_mmap_pgoff control failed dynamic stack allocation; the candidate emitted BPF with no callx, R11 or invalid terminal forms, then failed stock KVM loading on missing __ebpfos_packed_vm_mmap_pgoff BTF. The 100,000-input native differential is a host diagnostic. Together with earlier form repairs, all thirty targeted retries emitted valid forms and none admitted; the selected census stayed 891/221. Raw: results/v-type-lowering-20261004.tar.gz. [Dated V status and ABI evidence](https://github.com/eunomia-bpf/ebpfos/blob/40e7c774/experiments/v-verifier/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/40e7c774).

## Root cause

The [RTC formatting prototype/CSVs](../../experiments/proto/archive/loops/rtc-format-verified-steps/analysis.md)
retains six real 24-byte digit arrays across 26 source-loop cuts. Its `-02/`
observer relocates arrays but handles only loads/stores; the canonical
compiler-inserted zero `memset` remains and becomes stores through scalar
encoded addresses, rejected before named step admission. Each fixed bulk
initialization now stays at its original numeric-entry point, while the
144 private bytes survive digit-loop resumption without being cleared again.
Final `-06/` compares 1,944 separate-native KVM cases and all partial memory
prefixes. This supplies a private-array lifetime diagnostic; live storage
ownership, nesting and scheduling are still open. Raw
`results/proto-rtc-format-20261014-02/` through `-06/` preserves the omitted
initializer and later fixture-range failures separately.

The report attributes the failure to non-entry alloca placement. Inference: successful opcode lifting hid a later backend storage restriction until a conditional source call exercised it.

The report locates the failure at the clone's newly inserted entry. Inference: allocation size was preserved but its compiler placement contract was lost. [Dated V status and ABI evidence](https://github.com/eunomia-bpf/ebpfos/blob/40e7c774/experiments/v-verifier/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/40e7c774).

## Options and trade-offs

An entry-block slot has a static lifetime, with frame pressure that must remain within stock constraints. Distinct slots preserve nested callsites; sharing requires a nonoverlap proof. Moving storage into shared maps or per-CPU memory adds reentrancy, IRQ and ownership obligations and is not a free fix. Inlining can remove some temporaries but increase code/proof work. Static IR placement fits [Design Compilation and P3/P4](../../docs/design.md); no source memory operation or division arithmetic needs changing.

Moving proven original static allocas preserves their source lifetime and costs a small compiler change; it retains normal stock frame limits. Hoisting originally conditional or variable allocations changes storage behavior and is excluded. Shared map scratch adds nesting, IRQ and ownership obligations. Inlining everything can increase frames and proof work. None supplies the missing callee or a performance result; today's compiled-call design still needs faithful ABI storage. [Dated V status and ABI evidence](https://github.com/eunomia-bpf/ebpfos/blob/40e7c774/experiments/v-verifier/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/40e7c774).

## Decision and rule location

The lifter used static entry storage. [Design P4 and AGENTS.md safety invariant](../../AGENTS.md) require faithful lowering and unchanged limits. Division-by-zero and quotient-overflow fault cases were outside this control and remain separate obligations; 200,000 defined-domain inputs do not prove them.

The C++ ABI clone preserves original static entry storage and leaves conditional/dynamic allocation in place. [Design Compilation](../../docs/design.md) and [AGENTS.md Safety invariant](../../AGENTS.md) own faithful lowering and unchanged stock limits. The placement defect was fixed; full source stack/callee admission remains **open**. [Dated V status and ABI evidence](https://github.com/eunomia-bpf/ebpfos/blob/40e7c774/experiments/v-verifier/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/40e7c774).

## Notice it early

Compile conditional and loop callsites, inspect alloca placement after inlining, and measure the resulting frame. Separate an unsupported dynamic allocation from an oversized static frame.

Inspect the first block after ABI cloning and again after inlining. Pair original-entry fixed allocations with conditional and variable-size negative controls, then retain the next real loader/verifier result. [Dated V status and ABI evidence](https://github.com/eunomia-bpf/ebpfos/blob/40e7c774/experiments/v-verifier/STATUS.md), [commit](https://github.com/eunomia-bpf/ebpfos/commit/40e7c774).

## Related lessons

[Assembly stack and vectors](assembly-stack-and-vectors.md), [BPF call ABI](bpf-call-abi.md), [stack diagnostic boundary](px2-stack-diagnostic-boundary.md).

## A resumable prologue displaced a fixed argument array, 2026-10-11

The [real caller/callee cut prototype](../../experiments/proto/archive/native-abi/pgdat-inlined-steps/analysis.md)
reencountered entry placement while cloning saved `pgdat_balanced`. Cutting
only its loops retained the original `[2 x i64]` scalar argument array for
the actual `__zone_watermark_ok` call. The new guard/dispatch became the
entry, while the fixed array was moved into dispatch. LLVM verification
passed, but BPF emission rejected `pgdat_step` with `unsupported dynamic
stack allocation`. Attempt 2 ended on the host; no guest ran.

Moving this originally static entry allocation to the new first entry
repairs emission. Stock KVM then reaches the next real failure: the
caller-only closure rejects at 8,193 jumps after 324,061 processed
instructions. The separate combined control LLVM-inlines the actual callee,
SROA removes the argument array, and cutting all four source backedges
admits at 787/750/798 instructions for one-/four-/sixteen-step groups.
Its measured backend frame remains 16 bytes. All 6,720 native KVM
comparisons match source answers and reads. Raw
`results/proto-pgdat-inlined-steps-20261011/attempt-{2,3}/`, adjacent attempt,
command, state, function and admission CSVs preserve both boundaries.

This is the same placement obligation as an ABI clone's new prologue.
Inspect the first block after adding a resumable entry; LLVM validity and
fixed byte size do not establish backend-static placement. Preserve only
proven original-entry static storage. This control provides no permission
to hoist conditional/dynamic allocations or evidence that a repaired
allocation alone admits the linked closure. No BPF entry executes.

## A cloned caller-local object outlived a step, 2026-10-12

The [caller-local parser prototype](../../experiments/proto/archive/loops/continuation-caller-local-output/analysis.md)
again places a new capture block before fixed original entry allocations.
Attempt 03 rejects them using LLVM's `isStaticAlloca()` classification, even
though their sizes remain four/eight bytes. Checking fixed scalar size and
excluding allocation inside loops permits lifting these specific locals into
the saved record. Their original loads/stores and zero initialization remain;
constant addresses are derived from the current checked record argument.
This prototype does not establish safe hoisting of conditional or dynamic locals.

A new cut after the child returns leaves its parsed value live for the caller's
original load in a later entry. All 250 correct comparisons match separate
native Linux; recreating the local word at that returned phase also admits
but loses 84 nonzero outputs and original loads. All source return values and
reads still match. Records use 128 caller plus 272 child bytes, with zero
source-step stack bytes and unchanged verifier limits. Five compressed raw
attempts and adjacent CSVs separate setup/build failures from the successful
KVM run. Fixed size, entry placement and lifetime across a suspended call
are distinct compiler obligations; this supplies no task-switch or concurrency
proof.

## Two suspended calls shared one local destination, 2026-10-12

The [interleaved parser prototype](../../experiments/proto/archive/loops/continuation-interleaved-local-output/analysis.md)
keeps each source call's scalar locals and loop state in a separate 400-byte
record. All 128 correct call comparisons match separate native Linux. A child
destination fixed to the first caller's local word still admits, but produces
64 wrong outputs under four controlled schedules. Twenty-four failures affect
the first call: its child had already stored the correct value, then the other
child overwrote that word before the first caller's original load. Reversing
which call starts hides those first-call failures.

All 25,000 whole-other-call and address checks pass with the negative control's
exact expected changes. Pointer equality observes 64 wrong destinations, while
only 58 change the stored bytes. Reuse requires nonoverlapping lifetimes, not
merely separate loop PHIs or safe bounds. These are sequential kernel test-run
entries with both records allocated, not SMP, recursion or IRQ-context proof.
First builds and both KVM guests pass; raw and CSVs retain the measured scope.

## Nested locals retain their source width, 2026-10-12

The [nested parser prototype](../../experiments/proto/archive/loops/continuation-nested-local-output/analysis.md)
retains two real 64-bit caller-local outputs in separate saved records, then
executes `kstrtouint`'s original unsigned range check and four-byte output store.
All 88 correct comparisons preserve native source effects. Truncating the
outer local before its source check also admits but changes 34 `-ERANGE`
results into success and writes 34 wrong outputs, despite identical original
64-bit stores, input reads and call arguments. The destination width alone
cannot determine a temporary's live width.

All 6,432 entry checks and 528 completed re-entries pass, with zero unexpected
errors. Actual independently checked record/output bounds are 504/4, 400/8 and
272/8 bytes. Verifier limits remain unchanged. Both first builds and separate
native/BPF KVM guests pass. This extends the same placement/lifetime obligation
to nested source objects and widths; typed input lifetime, recursion and
execution context remain outside the measured scope.

## Mutually exclusive real calls share saved storage, 2026-10-12

The [exclusive child-record prototype](../../experiments/proto/archive/loops/continuation-exclusive-child-record/analysis.md)
uses conservative LLVM reachability before inserting polling loops. Neither
of `kstrtoll`'s two calls can reach the other, so they share one 400-byte inner/
loop record. The caller still retains both source continuations, sign and
range checks. All 248 comparisons match separately executed Linux, including
`LLONG_MIN`; the total record shrinks 936→536 bytes. Both emitted calls remain.

All 10,214 entry checks, including 5,107 full inactive-record checks and
744 completed re-entries, pass with zero errors. Unknown/reachable site pairs
remain separate. The work limit is unchanged; the sixteen-step verifier count
increases 1,011→1,019 despite smaller storage and code. This extends the same
nonoverlapping-lifetime obligation to compiler-private saved child records.
It supplies no permission to share recursive, escaping or concurrent state.
Fresh caller records and full child initialization remain the measured setup.

## Definite assignment across saved calls avoids whole-record clearing, 2026-10-12

The [child-initialization prototype](../../experiments/proto/archive/loops/continuation-child-initialization/analysis.md)
connects pending returns to recorded resume blocks and applies a child's
completion-write summary only on its successful status edge. Byte-level
intersection at branch joins identifies incoming argument/phase fields.
Arguments are supplied by the caller, so only each child's phase needs clearing.
Original radix/local initialization and spill assignments remain.

Clearing falls 84→2 stores per invocation; loaded code loses 138 BPF
instructions and 925 JIT bytes. All 496 comparisons match separately executed
Linux, including 492 calls retaining earlier child fields. All 20,428 entry
checks and 1,488 completed re-entries pass with unchanged verifier limits and
zero errors. The first controller build stops before KVM; the braced retry
passes. This is a fixed private-record analysis with known observer bodies,
not a general alias/escape summary or permission to remove source stores.

## Carried values retain their original scalar widths, 2026-10-12

The [scalar-storage prototype](../../experiments/proto/continuation-scalar-storage/analysis.md)
uses the original carried SSA widths for naturally aligned transport, then
reconstructs the original IR value before source uses. It keeps caller-local
objects, pointer transport and source checks/stores unchanged. Fourteen values
narrow; loop storage falls 272→232 bytes and the full call 536→496.
All 496 comparisons, 20,428 entry checks and 1,488 completed re-entries match
separate native Linux. Code loses 22 BPF instructions/135 JIT bytes and work
falls 819/917→792/890 with unchanged budgets. Only the loop machine body changes.
This is private transport layout, not permission to narrow source temporaries.
The repeated successful guest run adds no corpus coverage; the storage series
ends here in favor of the real nofault-copy compiler barrier.

The [October 14 ACPI name parser/CSVs](../../experiments/proto/archive/loops/acpi-name-length-verified-steps/analysis.md)
repeats the placement trap while repairing its negative control. Adding the
cut form's NULL guard to the uncut fixture displaces its original eight-byte
alloca from the physical entry; LLVM BPF codegen refuses
`unsupported dynamic stack allocation` before KVM in
`results/proto-acpi-name-length-20261014-04/`. Move only that original static
object into the new entry, keeping source lifetime/address effects on their
original path. Final `-05/` reaches the real uncut jump limit and matches432
originals/864 compiled comparisons. Native and admitted step/group executable
sections remain identical to the preceding passing pair; no storage encoding,
source bound or verifier budget is changed.


## A scalar-specialization guard displaced fallback storage,2026-10-18

The [per-process mmap offset trial/CSVs](../../experiments/eval/mmap-offset-specialization/analysis.md) reaches BPF emission before any guest and rejects its proposed __x64_sys_mmap body with unsupported dynamic stack allocation. The existing load-continuation extractor retained the16-byte native scalar-argument packet;prepending the specialization guard then left the fallback copy's fixed alloca in newFuncRoot instead of the first entry. The generic composer now collects only isStaticAlloca allocations while their original block is still the entry,and moves those same allocations before the new guard. Clone/inlining handles its separate hot-copy storage. Conditional,loop and variable allocations are not hoisted;loads,writes,lifetimes,read order and the complete fallback remain.

The actual original still emits;the same proposed source emits after the fix. A new argument/load stack regression fails BPF emission with the old tool,then the11-test suite passes with the new tool,including740 native return/write/source comparisons for the fixed-array cases and82020 earlier native pairs. All initial/final source,IR,tool and emission stderr remain compressed under results/wk-mmap-offset-20261018T015049Z/. Host emission/control success is not a verifier admission or per-process performance result;the experiment reports those separately.
