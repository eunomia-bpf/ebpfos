# Xsave memory effects

These related records were merged on 2026-10-27. Each section retains the original observations, dates, limits and evidence. Rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md). The [lesson index](../../docs/dev/lessons.md) links to individual records; the [merge record](../history/2026-10-27-lessons-by-topic.md) lists the source files.

<a id="xsave-zero-mask-still-needs-header-memory"></a>
<a id="xsave-zero-mask-still-needs-header-memory--a-zero-xsave-mask-still-needs-aligned-header-memory"></a>
# A zero XSAVE mask still needs aligned header memory

An empty requested-state mask does not make a machine instruction effect-free. Removing a save because its successful destination bytes do not change can lose alignment checks, header accesses and faults. The [native XSAVE analysis](../experiments/proto/archive/native-abi/xsave-fault-memory/analysis.md) separates those effects from selected payload writes.

<a id="xsave-zero-mask-still-needs-header-memory--what-happened"></a>
## What happened

On 2026-10-10, GCC 13.3 first failed to build because `vmalloc_to_page` lacked its declaring header; that attempt ran no guest. The repaired probe used QEMU 8.2.2 and native Linux 7.1.8-b809cfaaf37b-dirty #63 in four-vCPU AMD/KVM. Both attempts and their actual commands remain in the [analysis and CSV](../experiments/proto/archive/native-abi/xsave-fault-memory/analysis.md).

The [native XSAVE64 prototype](../experiments/proto/archive/native-abi/xsave-fault-memory/README.md)
ran 640 calls in one four-vCPU KVM guest, including 320 hard timers. Its
README analyzes `results/px3-xsave-fault-memory-20261010-02/`; adjacent
[measurements.csv](../experiments/proto/archive/native-abi/xsave-fault-memory/measurements.csv)
retains the cases, full register results, destination counts and one
clock-watchdog notice. Raw changed-byte maps independently match all counts.

All 32 zero-mask unmapped calls produced page fault vector 14; all 32
zero-mask misaligned calls produced general protection vector 13. The same
mask succeeded without changing bytes in 64 aligned mapped calls, including
buffers with only the legacy area and header mapped. Thus, neither an empty
requested-state mask nor unchanged successful destination bytes permits
removing alignment and fault effects.

The [Intel XSAVE reference](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-2c-manual.pdf#page=612)
describes reading and updating XSTATE_BV, independently of state-component
selection. That selection intersects EDX:EAX with XCR0. Adding bit 63 to
mask 7 produced the same measured destination changes and status as 7 here; this is different from
[XSETBV's invalid-mask faults](xsetbv-masks-have-dependencies-and-read-write-asymmetry.md).
Upper RAX/RDX halves likewise did not change any paired result.

All 384 faulting attempts retained the observed mapped bytes, including 64
with mapped legacy/header state but unmapped AVX state. This finite result
establishes no general atomicity or rollback contract; neither the source
operation nor its Linux recovery should be replaced by a guessed transactional
save. Existing `EX_TYPE_FAULT` recovery changed RAX to the vector while
preserving RDX/RSI and flags in these controls.

The task owned the FPU scope, and the interrupt was a controlled read-only
sampler over it. `irq_fpu_usable()` was false throughout; this setup supplies
no generic interrupt-side ownership permission. All known XMM0 words and
control/context snapshots survived; other FPU contents were not measured.
The A5-filled diagnostic images were never restored. Preserve instruction
memory effects and the source FPU protocol under [design.md](../../docs/design.md).
No compiler pass, verifier rule, BPF admission or boot handoff was tested.

<a id="xsave-zero-mask-still-needs-header-memory--root-cause"></a>
## Root cause

The mistaken abstraction equates no selected payload with no memory or exception effect. The [zero-mask controls](../experiments/proto/archive/native-abi/xsave-fault-memory/analysis.md) show unchanged bytes on success alongside faults for unmapped or misaligned destinations. Faulting canary preservation remains a bounded observation, not an all-or-nothing save contract.

<a id="xsave-zero-mask-still-needs-header-memory--options-and-trade-offs"></a>
## Options and trade-offs

Dropping zero-mask operations is cheap but loses measured Linux machine effects. Replacing faults with success or assuming all faults roll back would invent behavior. Preserving the actual instruction, header/alignment inputs, recovery outputs and FPU ownership fits [Design P2/P4](../../docs/design.md#required-properties), with machine-lifting and negative-control effort. A native helper would depart from the compiled architecture. No stock admission, JIT cost or whole-kernel performance follows from this native fixture, whose windows include snapshots and clocks.

<a id="xsave-zero-mask-still-needs-header-memory--decision-and-rule-location"></a>
## Decision and rule location

No lowering was introduced. [Design Architecture](../../docs/design.md#architecture) owns instruction fidelity; the [producer](../experiments/proto/archive/native-abi/xsave-fault-memory/analysis.md) retains the controlled timer's limited FPU scope rather than defining a generic interrupt API.

<a id="xsave-zero-mask-still-needs-header-memory--notice-it-early"></a>
## Notice it early

Test zero masks with mapped, misaligned and unmapped headers, compare full destination canaries, and retain exception registers separately from write counts. A saved image must satisfy restore obligations before it is ever used for XRSTOR. The [647-row CSV](../experiments/proto/archive/native-abi/xsave-fault-memory/measurements.csv) also retains the initial host failure.

<a id="xsave-zero-mask-still-needs-header-memory--related-lessons"></a>
## Related lessons

[Restore header and MXCSR](xrstor-selection-keeps-header-and-mxcsr-obligations.md), [restore mapping](xrstor-absent-state-does-not-shorten-mapped-footprint.md), [direct page-lookup header](vmalloc-page-lookup-needs-mm-header.md), [machine effects](machine-flags-and-atomicity.md).


<a id="xsavec-save-does-not-initialize-whole-image"></a>
<a id="xsavec-save-does-not-initialize-whole-image--a-successful-xsavec-did-not-initialize-its-whole-save-image"></a>
# A successful XSAVEC did not initialize its whole save image

A save mask describes requested processor state. It does not establish that
all bytes of a destination are initialized, even after a successful full-mask
save. Payload belonging to initial state can retain previous memory contents.

<a id="xsavec-save-does-not-initialize-whole-image--what-happened"></a>
## What happened

On 2026-10-10 [b280f816](https://github.com/eunomia-bpf/ebpfos/commit/b280f816e58eb95aa6249a16b70888da6ad52a68)
published the control below. GCC first rejected adjacent cleanup statements
under `-Werror=misleading-indentation`; no guest ran for that attempt. Splitting
those statements allowed the measured run. Both attempts remain in the
[analysis and 327-row CSV](../../experiments/proto/archive/native-abi/xsavec-initial-bytes/analysis.md);
the fix supplies no new instruction semantics.

The [native control](../../experiments/proto/archive/native-abi/xsavec-initial-bytes/README.md)
paired 320 XSAVE64/XSAVEC64 operations in one four-vCPU AMD/KVM guest. Its
[analysis and adjacent CSV](../../experiments/proto/archive/native-abi/xsavec-initial-bytes/analysis.md)
cite `results/px3-xsavec-initial-bytes-20261010-01/` (rejected host build) and
`results/px3-xsavec-initial-bytes-20261010-02/` (real guest). Four prepared states,
five masks, two buffer fillers and eight trials produced 640 successful
studied saves, with zero state/register/flag/context check failures.

All 80 initial-state compacted saves changed only the first 16 header bytes,
including all 16 full-mask saves. Their legacy/AVX payload retained the filler.
Across all states, 160 compacted saves changed only those header bytes. All
144 selected-but-initial AVX saves retained its 256 payload bytes. Changing
only MXCSR forced SSE present and saved its zero vector payload in 48
SSE-selected cases. AVX-only compacted saves retained destination MXCSR while
standard saves stored it. Both opcodes left all 48 reserved header bytes
untouched in every save. Diagnostic canary images were never restored; valid
original FPU state was restored inside assembly before ordinary C resumed.

<a id="xsavec-save-does-not-initialize-whole-image--root-cause"></a>
## Root cause

Intel documents XSAVEC's initial-state optimization, replacement of the two
header words, nondefault-MXCSR SSE exception and different MXCSR selection.
Initial-state tracking can differ by implementation, so this guest's absent
bits are an observation rather than a universal CPU prediction.
[Intel SDM volume 1, §13.10](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

<a id="xsavec-save-does-not-initialize-whole-image--options-and-trade-offs"></a>
## Options and trade-offs

The compiler must preserve the distinction between an image's state meaning
and the initialization of memory bytes. Treating a successful save as writing
all allocated bytes would give later ordinary reads or publication an
incorrect initialization argument. Zeroing selected absent payload would also
change the instruction's measured memory effects; this prototype added no
such rewrite or product rule. Two fillers expose retained bytes, while
changed-byte counts cannot reveal writes that reproduce the filler. Reserved
header preparation remains a separate obligation for valid restore inputs.

The experiment used fully mapped, aligned task-side buffers with native FPU
ownership. It did not test faults, interrupt-side ownership, larger layouts,
stock BPF admission or bootstrap. The 360 ns median was for the entire paired
setup/save/restore window, not an isolated opcode cost. The earlier
[XSAVE header-memory lesson](xsave-memory-effects.md#xsave-zero-mask-still-needs-header-memory)
concerns alignment and faults; [XRSTOR header selection](xrstor-selection-keeps-header-and-mxcsr-obligations.md)
concerns restore semantics. This finding concerns destination initialization.
Architecture and safety rules remain in [design.md](../../docs/design.md) and
[CONTRIBUTING.md](../../CONTRIBUTING.md).

Treating the instruction as complete destination initialization is simple but
contradicts the observed retained payload and reserved bytes. Preserving the
opcode, header interpretation and conditional payload effects fits Linux's
memory behavior and [design P1/P4](../../docs/design.md#required-properties), with more
compiler effect-model effort. Initializing memory as a separate source operation
can create a valid restore input where the source requires it; inserting that
operation as a replacement for XSAVEC would add observable stores. The control
adopts neither rewrite, and establishes no stock verifier contract for the FPU
operation. Its full-window timing cannot price either design option.
[Measured setup, bytes and limits](../../experiments/proto/archive/native-abi/xsavec-initial-bytes/analysis.md).

<a id="xsavec-save-does-not-initialize-whole-image--decision-and-rule-location"></a>
## Decision and rule location

The native control records conditional memory effects, without adding a product
rule. [Design Compilation and KOperations](../../docs/design.md#architecture) owns
instruction fidelity; [CONTRIBUTING.md](../../CONTRIBUTING.md) owns execution-evidence scope.
An eventual lowering must preserve which bytes the source initializes before
ordinary reads or publication; successful saving alone supplies no such fact.
This requirement follows the retained-byte observations above, rather than a
completed verifier implementation.

<a id="xsavec-save-does-not-initialize-whole-image--notice-it-early"></a>
## Notice it early

Use two destination fillers, initial and noninitial states, MXCSR-only changes,
selected/unselected components and reserved-header checks. Keep valid restore
images separate from diagnostic canaries; compare the before/after bytes and
the header's state meaning separately. Changed bytes cannot expose stores that
reproduce the filler. These controls appear in the
[executed probe and independent audit](../../experiments/proto/archive/native-abi/xsavec-initial-bytes/analysis.md);
faulting mappings and other layouts need their own evidence.

<a id="xsavec-save-does-not-initialize-whole-image--related-lessons"></a>
## Related lessons

[Zero-mask header memory](xsave-memory-effects.md#xsave-zero-mask-still-needs-header-memory),
[XRSTOR selection](xrstor-selection-keeps-header-and-mxcsr-obligations.md),
[restore-dependent optimized saves](xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history).


<a id="xsaveopt-destination-depends-on-restore-history"></a>
<a id="xsaveopt-destination-depends-on-restore-history--xsaveopt-memory-effects-depended-on-restore-history"></a>
# XSAVEOPT memory effects depended on restore history

Current register values and a save mask did not determine all XSAVEOPT writes.
Reusing the address of the last restore let the processor omit active vector
state that it considered unchanged. Preserving the saved memory image is part
of using that optimization correctly.

<a id="xsaveopt-destination-depends-on-restore-history--what-happened"></a>
## What happened

On 2026-10-10 [a1a761a5](https://github.com/eunomia-bpf/ebpfos/commit/a1a761a57dbfe47fefdd605fb3583d9681b5c7b2)
published the save-history control; [0067eaff](https://github.com/eunomia-bpf/ebpfos/commit/0067eaffaafa43a597b3d3f995ed781e582e55c6)
published the format follow-up retained below. Both use native Linux #63,
GCC 13.3/GNU ld 2.42 and QEMU 8.2.2 KVM on AMD EPYC 7R12, task-side owned FPU,
XCR0=7 and an 832-byte enabled span. Their separate analyses/CSVs retain the
actual images, contexts and attempts; this lesson introduces no new execution.

The [native prototype](../../experiments/proto/archive/performance/xsaveopt-save-history/README.md)
ran 288 XSAVE64/XSAVEOPT64 pairs in one four-vCPU AMD/KVM guest: six histories,
three masks, two fillers and eight trials. Its [analysis and adjacent CSV](../../experiments/proto/archive/performance/xsaveopt-save-history/analysis.md)
cite `results/px3-xsaveopt-save-history-20261010-01/`. All 576 studied saves
completed; state/register/flag/context checks had zero failures. The CSV/raw
retain a post-probe watchdog notice and a corrected audit summary-key error.

In 48 active-state cases, scalar stores overwrote saved XMM0/YMM0 slots after
restoring from that same image. XSAVEOPT retained every overwritten slot and
left the complete before image unchanged, while XSTATE_BV still marked SSE
and AVX present. Physical YMM0 remained the known nonzero value. Reloading
that same value made XSAVEOPT write the selected slots in all 48 controls;
reloading a different value also wrote them in 48. All 48 saves to a separate
fresh destination stored selected current words. An additional 48
initial-state controls kept overwritten payload with absent-state headers.
The altered diagnostic images were never restored again; original FPU state
was restored inside assembly before ordinary C resumed.

<a id="xsaveopt-destination-depends-on-restore-history--root-cause"></a>
## Root cause

Intel specifies conditional modified-state reuse involving the last restore's
address and execution state, with conservative tracking permitted. MXCSR is
saved independently of those omissions. The measured equal-value reload
shows that value equality alone did not recover the previous reuse behavior.
[Intel SDM volume 1, §§13.6 and 13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

<a id="xsaveopt-destination-depends-on-restore-history--options-and-trade-offs"></a>
## Options and trade-offs

For compiler and OS work, an optimized save's memory effect includes the
restore history and the continued integrity of its image. Treating it as a
fresh serialization of register values after modifying that image would
misdescribe the observed bytes. Conversely, blindly replacing it with a full
save would change its memory effects. No replacement or new product check
was added by this control. The result is a bounded observation on one guest;
other processors may choose to save unchanged components anyway. Observed
zero changed bytes cannot by themselves prove that every physical write was
omitted; the altered-slot control exposes the meaningful difference.

The earlier [XSAVEC initialization lesson](xsave-memory-effects.md#xsavec-save-does-not-initialize-whole-image)
concerns absent state. This finding concerns active state, hidden restore
history and preserved destination contents. Native task-side FPU ownership
was used; there is no interrupt-side ownership, BPF admission, fault-atomicity
or boot claim. Timing covers the entire paired window, including setup and
snapshot copy. Architecture and safety rules remain in [design.md](../../docs/design.md)
and [CONTRIBUTING.md](../../CONTRIBUTING.md).


<a id="xsaveopt-destination-depends-on-restore-history--independent-data-review"></a>
## Independent data review

The [native save-history control](../history/data/px3-xsaveopt-save-history-20261010-01.md) preserves fully mapped AMD/KVM observations and named measurements. After a valid state image is saved and restored, the probe overwrites selected vector payload words in memory without changing the live registers. An optimized save back to that image can leave those memory overwrites intact, although the selected registers still hold their original patterns. Rewriting the same live register value after restore makes the measured optimized save update the selected payload; changing the register value also updates it. Saving to a separate filler-filled image retains a distinct destination/history case.

An optimized save is not an unconditional serialization of the selected current registers into arbitrary destination contents. Preserve source restore/save history and actual destination bytes; neither a selected mask nor present-state bits establish that every selected payload was refreshed. This observation concerns the recorded CPU and controlled task-side sequence, not universal tracking behavior across implementations. Changed-byte maps also cannot distinguish a write reproducing an existing byte from no write.

The worker owns the FPU, masks interrupts during its assembly window and restores known-valid original state before ordinary C. Tampered diagnostic payloads are never restored. The control has no fault injection, arbitrary concurrent mutation, interrupt-side ownership, compiler lowering or stock admission result. Whole-window timing includes preparation and both saves/restoration and gives no isolated opcode price. [Compacted initial-state omission](xsave-memory-effects.md#xsavec-save-does-not-initialize-whole-image) is a separate source of unwritten payload; [XSAVE header memory](xsave-memory-effects.md#xsave-zero-mask-still-needs-header-memory) separately preserves alignment and faults.

<a id="xsaveopt-destination-depends-on-restore-history--compacted-restore-follow-up"></a>
## Compacted-restore follow-up

The [restore-format control](../../experiments/proto/archive/native-abi/xsaveopt-restore-format/README.md)
and its [analysis/CSV](../../experiments/proto/archive/native-abi/xsaveopt-restore-format/analysis.md)
cite `results/px3-xsaveopt-restore-format-20261010-01/`: one four-vCPU AMD/KVM
guest, 288 pairs / 576 studied saves, zero state/register/flag/context failures.
All 144 matched format pairs had equal measured pre-save YMM0/MXCSR.

After overwriting saved vector slots without writing registers, all 48
standard-restore cases kept the filler, while all 48 compacted-restore cases
wrote selected current values. Reloading equal YMM0 values wrote selected
slots in all 96 controls across both formats. All 96 intact cases had no byte
changes; those alone cannot establish omitted writes. Original state was
restored inside assembly before C, and altered images were never restored.
The seed-save opcode and unused initial x87 bytes differ by format; this is a
measured comparison with equal YMM0/MXCSR, not byte-identical seeds or a capture
of every physical register.

XSAVEOPT retained XCOMP_BV in every case, including bit63|7 in all 144
compacted-seed cases. Intel's modified-state reuse requires the last restore's
format field to be zero, while XSAVEOPT leaves XCOMP_BV untouched. A pointer
and equal register values therefore do not describe the complete save effect;
the last restore's format matters as well as its address. This guest enables
only AVX beyond the legacy state, whose compacted/standard offsets coincide,
so the control does not demonstrate a conversion for larger layouts.
[Intel SDM volume 1, §§13.8.3–13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

CSV/raw retain a watchdog notice during the probe and the complete timing
range: 540/560/20,130 ns minimum/median/maximum. The outlier passed state/context
checks; no cause or watchdog attribution is established. Timing includes the
paired setup, 4 KiB before copy, saves and restoration. No isolated opcode
price, interrupt-side ownership, fault atomicity, stock admission or boot
claim follows. This extends the same restore-history problem; no product rule
or separate duplicate lesson was added.

Keeping the original optimized save preserves source history and conditional
stores but requires the OS to preserve its reused image and the compiler to
model the restore dependency. Substituting ordinary XSAVE can refresh more
payload, while changing memory effects and potentially cost; the paired windows
do not isolate that cost. Zeroing the reused image before saving would destroy
the very preserved payload this optimization relies on. A fresh destination is
a useful measured control, with allocation/storage effort, rather than evidence
that changing a Linux save's destination is semantics-preserving. Stock BPF
admission of any such FPU operation remains untested. Exact instruction effects
fit [design P1/P4](../../docs/design.md#required-properties); a completed lowered rule
still needs its verifier and context obligations.
[History and format controls](../../experiments/proto/archive/native-abi/xsaveopt-restore-format/analysis.md).

<a id="xsaveopt-destination-depends-on-restore-history--decision-and-rule-location"></a>
## Decision and rule location

Preserve the source save/restore operation and its memory history; record this
as a compiler/OS obligation, with no product rewrite or extra gate. Instruction
fidelity lives in [design Compilation/KOperations](../../docs/design.md#architecture),
and native-evidence scope in [CONTRIBUTING.md](../../CONTRIBUTING.md). The format follow-up
extends this same problem: equal measured YMM0/MXCSR did not determine payload
updates, and XSAVEOPT did not replace XCOMP_BV. The one-extended-component
layout does not establish conversion of arbitrary compacted images.
[Follow-up analysis](../../experiments/proto/archive/native-abi/xsaveopt-restore-format/analysis.md).

<a id="xsaveopt-destination-depends-on-restore-history--notice-it-early"></a>
## Notice it early

Compare a fresh destination, intact reuse, overwritten saved slots and equal
versus changed register reloads after both standard and compacted restores.
Observe current registers, before/after bytes and XSTATE_BV/XCOMP_BV separately;
unchanged intact bytes alone cannot distinguish a repeated store from omission.
Restore only known-valid originals before returning to C. These discriminating
controls and the corrected audit-key failure are retained in the
[initial analysis](../../experiments/proto/archive/performance/xsaveopt-save-history/analysis.md)
and [format follow-up](../../experiments/proto/archive/native-abi/xsaveopt-restore-format/analysis.md).

<a id="xsaveopt-destination-depends-on-restore-history--related-lessons"></a>
## Related lessons

[Compacted save initialization](xsave-memory-effects.md#xsavec-save-does-not-initialize-whole-image),
[zero-mask header memory](xsave-memory-effects.md#xsave-zero-mask-still-needs-header-memory),
[XRSTOR mapping extent](xrstor-absent-state-does-not-shorten-mapped-footprint.md).

<a id="xsaveopt-destination-depends-on-restore-history--header-edits-after-restore"></a>
## Header edits after restore

The [saved-header control](../../experiments/proto/archive/native-abi/xsaveopt-header-edits/README.md)
and its [analysis](../../experiments/proto/archive/native-abi/xsaveopt-header-edits/analysis.md) /
[CSV](../../experiments/proto/archive/native-abi/xsaveopt-header-edits/measurements.csv)
cite `results/px3-xsaveopt-header-edits-20261010-01/`: one four-vCPU AMD/KVM
guest, 288 pairs / 576 studied saves, zero state/register/flag/context failures.
Every case records the valid seed header before overwriting saved vector
slots and editing memory metadata. No vector write or restore follows those
edits before the studied saves; altered images are never restored again.

Setting XCOMP_BV to bit63|7 after standard restore did not prevent payload
omission in any of 48 cases. Clearing it after compacted restore did not
prevent selected payload updates in 48 cases. Clearing XSTATE_BV after
standard restore made XSAVEOPT set selected presence bits again in all 48
cases while leaving overwritten payload untouched: only header byte 512
changed. After compacted restore, the same presence-bit edit updated both
that header byte and selected payload in 48 cases. All 192 matched
control/edit pairs had equal measured YMM0/MXCSR and recorded seed headers.

The current memory header therefore cannot substitute for the processor's
recorded restore history. Present-state bits can be updated without a fresh
serialization of register values. Intel specifies separate restore-history
tracking, selected presence-bit updates and preservation of XCOMP_BV, matching
this control's observed distinction. This remains one restore-history problem,
not a new product rule or separate duplicate lesson.
[Intel SDM volume 1, §§13.8.3–13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

No warning, watchdog or failed attempt was observed. The paired window's
540/560/3,140 ns minimum/median/maximum includes edits, baseline copy, both
saves and restoration; no cause is established for its maximum. As before,
only AVX extends legacy state, with coincident standard/compacted offsets.
No larger-layout conversion, altered-image restore, interrupt-side ownership,
fault-atomicity, stock admission or boot result is claimed.

<a id="xsaveopt-destination-depends-on-restore-history--partial-mask-restore-follow-up"></a>
## Partial-mask restore follow-up

The [partial-restore prototype](../../experiments/proto/archive/native-abi/xsaveopt-partial-restore/README.md),
[analysis](../../experiments/proto/archive/native-abi/xsaveopt-partial-restore/analysis.md) and
[CSV](../../experiments/proto/archive/native-abi/xsaveopt-partial-restore/measurements.csv) cite
`results/px3-xsaveopt-partial-restore-20261010-01/`: one AMD/KVM guest, 480
native task pairs / 960 studied saves, zero state/register/flag/context failures.
Standard/compacted seeds are restored with masks 0/2/4/6/7 before saved vector
words are overwritten; physical YMM0/MXCSR remain equal across matched modes.
Altered images are never restored, and valid originals are restored before C.

After standard restore, all 192 selected vector-component instances selected
by restore retain overwritten words; all 128 excluded by restore refresh
current values. A zero-mask restore refreshes selected payload in all 48
standard pairs. SSE-only/AVX-only restore yields 32 full-save images with one
current component and one filler component, both marked present. All 320
selected component instances after compacted restore refresh payload across
240 pairs. These are measured image differences, not failed original-state
checks or guarantees that other processors omit the same writes.

Intel specifies modified tracking for unselected restore components and permits
unmodified tracking for selected ones. This extends the same history problem:
a last-restore event cannot be treated as marking all components unchanged;
its mask matters along with format/address. Preserve source masks and memory
history rather than replacing that dependency with equal register values.
[Intel SDM volume 1, §§13.8.3–13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

No warning, watchdog or failed attempt was observed. The paired-window
500/530/1,590 ns minimum/median/maximum includes setup, copying, saves and
restoration; no cause is established for the maximum. Only AVX extends legacy
state, with coincident format offsets. No larger-layout conversion, altered-
image restore, isolated opcode price, interrupt-side ownership, admission or
boot result was established. This is an existing lesson extension, with no
product rule or duplicate file.

<a id="xsaveopt-destination-depends-on-restore-history--identical-copies-at-different-addresses"></a>
## Identical copies at different addresses

The [address-copy control](../../experiments/proto/archive/native-abi/xsaveopt-address-copies/README.md),
[analysis](../../experiments/proto/archive/native-abi/xsaveopt-address-copies/analysis.md) and
[CSV](../../experiments/proto/archive/native-abi/xsaveopt-address-copies/measurements.csv) cite
`results/px3-xsaveopt-address-copies-20261010-01/`: one AMD/KVM guest, 384
native task pairs / 768 studied saves, zero state/register/flag/context failures.
Each case copies a valid seed into a second independent page, restores either
copy, overwrites both sets of vector words, then confirms all 4 KiB match.
No overwritten image is restored; valid originals are restored before C.

All 96 standard-history same-address cases retain overwritten payload, while
all 96 different-address cases refresh selected words, in both A→B and B→A
directions. All 192 compacted-history cases refresh selected words. The 192
matched destination-switch pairs retain equal measured YMM0/MXCSR, seed
headers and reconstructed 832-byte before images; only the 96 standard pairs
change their observed save effects when the destination changes.

The address dependency therefore survives exact image-byte equality. Intel
includes the linear address in recorded restore history and requires it to
match for XSAVEOPT modified-state reuse. A compiler cannot replace that
history with equal current register values or equal destination contents;
changing a source save's destination needs its own semantic justification.
This is the same restore-history problem, with no new product rule.
[Intel SDM volume 1, §§13.8.3–13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

Raw/CSV retain one pre-probe clock watchdog notice and whole-window
1,090/1,120/23,260 ns minimum/median/maximum. Checks pass for the maximum;
its cause and any watchdog connection remain unestablished. Timing includes
copying/comparison and restoration, not an isolated opcode cost. Independent
pages do not test virtual aliases. Only AVX extends legacy state; no larger
layout, altered-image restore, fault atomicity, interrupt-side ownership,
stock admission or boot result was established.

<a id="xsaveopt-destination-depends-on-restore-history--two-virtual-mappings-of-one-physical-page"></a>
## Two virtual mappings of one physical page

The [virtual-alias control](../../experiments/proto/archive/native-abi/xsaveopt-virtual-aliases/README.md),
[analysis](../../experiments/proto/archive/native-abi/xsaveopt-virtual-aliases/analysis.md) and
[CSV](../../experiments/proto/archive/native-abi/xsaveopt-virtual-aliases/measurements.csv) cite
`results/px3-xsaveopt-virtual-aliases-20261010-01/`: one AMD/KVM guest, 384
native task pairs / 768 studied saves, zero state/register/flag/context failures.
The direct and writable vmap addresses resolve to the same page frame, 8936.
All 4 KiB compare equal through both mappings before and after every pair.
Valid originals are restored before C; overwritten images are never restored.

All 96 standard same-address cases retain overwritten payload; all 96 saves
through the other address refresh selected words, in both directions. All
192 compacted-history cases refresh selected words. The 192 matched address-
switch pairs retain equal measured YMM0/MXCSR, seed headers and reconstructed
832-byte before images. Only the 96 standard pairs change observed writes
when the virtual address changes despite unchanged physical-page identity.

Intel records the linear address, rather than physical-page identity, as a
condition for modified-state reuse. Alias equality cannot replace the source
address in this machine operation. Preserve that address dependency with the
source masks and restore history; this extends the same problem rather than
adding a product rule or duplicate lesson.
[Intel SDM volume 1, §§13.8.3–13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

Raw/CSV retain one pre-probe clock watchdog notice and paired-window
1,050/1,100/1,900 ns minimum/median/maximum. Checks pass for the maximum;
its cause and any watchdog connection remain unestablished. The before
comparison/copy and restoration are timed; the after comparison is not.
No isolated alias cost, remapping, larger layout, altered-image restore,
fault atomicity, interrupt-side ownership, stock admission or boot result
was established. Conservative tracking may save unchanged state elsewhere.

<a id="xsaveopt-destination-depends-on-restore-history--replacement-page-at-a-fixed-virtual-address"></a>
## Replacement page at a fixed virtual address

The [page-replacement control](../../experiments/proto/archive/native-abi/xsaveopt-page-replacement/README.md),
[analysis](../../experiments/proto/archive/native-abi/xsaveopt-page-replacement/analysis.md) and
[CSV](../../experiments/proto/archive/native-abi/xsaveopt-page-replacement/measurements.csv) cite
`results/px3-xsaveopt-page-replacement-20261010-01/` (rejected host logging
format, corrected by a PTE cast) and `results/px3-xsaveopt-page-replacement-20261010-02/`
(one AMD/KVM guest, 384 native task pairs / 768 studied saves, zero checks).
Five independent pages and a writable vmap address let restore and optimized
save use the same virtual address while the physical frame changes. PTE
writes, MFENCE/INVLPG and distinct end-of-page markers establish selection
of frame 8895 or 8892. Original PTE/register state are restored before C;
no overwritten saved image is restored.

All 48 standard-format replacement cases without a vector reload retain
four scalar-overwritten payload words, as do 48 same-page controls. Equal-value
reloads refresh selected words in all 96 standard cases; all 192 compacted
cases refresh them. Headers retain XSTATE_BV=6 and original XCOMP_BV. All
192 matched reload/no-reload pairs have equal measured YMM0/MXCSR and
832-byte before images. The unselected physical page's first 832 bytes remain
unchanged; PTE and marker checks pass in every case.

A new physical page at the recorded virtual address is insufficient to force
fresh optimized-save payload here. The earlier alias control changed virtual
address with the physical page fixed; this one changes the page with the
virtual address fixed. Preserve source save/restore history and its memory
effects when representing this machine operation. Intel's recorded linear
address and format conditions allow reuse; conservative tracking may write
more on other implementations. This extends the same lesson.
[Intel SDM volume 1, §§13.8.3–13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

Successful run: no guest warning/watchdog; whole-window 890/930/2,290 ns
minimum/median/maximum, not an isolated remap/opcode cost. Initial failed
build remains raw and in CSV. Private local PTE replacement does not establish
remote shootdown, context-switch behavior, altered-image restore, fault
atomicity, larger layouts, interrupt-side ownership, stock admission or boot.


<!-- End of merged records. -->
