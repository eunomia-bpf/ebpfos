# XSAVEOPT memory effects depended on restore history

Current register values and a save mask did not determine all XSAVEOPT writes.
Reusing the address of the last restore let the processor omit active vector
state that it considered unchanged. Preserving the saved memory image is part
of using that optimization correctly.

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

## Root cause

Intel specifies conditional modified-state reuse involving the last restore's
address and execution state, with conservative tracking permitted. MXCSR is
saved independently of those omissions. The measured equal-value reload
shows that value equality alone did not recover the previous reuse behavior.
[Intel SDM volume 1, §§13.6 and 13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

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

The earlier [XSAVEC initialization lesson](xsavec-save-does-not-initialize-whole-image.md)
concerns absent state. This finding concerns active state, hidden restore
history and preserved destination contents. Native task-side FPU ownership
was used; there is no interrupt-side ownership, BPF admission, fault-atomicity
or boot claim. Timing covers the entire paired window, including setup and
snapshot copy. Architecture and safety rules remain in [design.md](../design.md)
and [AGENTS.md](../../AGENTS.md).


## Independent data review

The [native save-history control](../history/data/px3-xsaveopt-save-history-20261010-01.md) preserves fully mapped AMD/KVM observations and named measurements. After a valid state image is saved and restored, the probe overwrites selected vector payload words in memory without changing the live registers. An optimized save back to that image can leave those memory overwrites intact, although the selected registers still hold their original patterns. Rewriting the same live register value after restore makes the measured optimized save update the selected payload; changing the register value also updates it. Saving to a separate filler-filled image retains a distinct destination/history case.

An optimized save is not an unconditional serialization of the selected current registers into arbitrary destination contents. Preserve source restore/save history and actual destination bytes; neither a selected mask nor present-state bits establish that every selected payload was refreshed. This observation concerns the recorded CPU and controlled task-side sequence, not universal tracking behavior across implementations. Changed-byte maps also cannot distinguish a write reproducing an existing byte from no write.

The worker owns the FPU, masks interrupts during its assembly window and restores known-valid original state before ordinary C. Tampered diagnostic payloads are never restored. The control has no fault injection, arbitrary concurrent mutation, interrupt-side ownership, compiler lowering or stock admission result. Whole-window timing includes preparation and both saves/restoration and gives no isolated opcode price. [Compacted initial-state omission](xsavec-save-does-not-initialize-whole-image.md) is a separate source of unwritten payload; [XSAVE header memory](xsave-zero-mask-still-needs-header-memory.md) separately preserves alignment and faults.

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
fit [design P1/P4](../design.md#required-properties); a completed lowered rule
still needs its verifier and context obligations.
[History and format controls](../../experiments/proto/archive/native-abi/xsaveopt-restore-format/analysis.md).

## Decision and rule location

Preserve the source save/restore operation and its memory history; record this
as a compiler/OS obligation, with no product rewrite or extra gate. Instruction
fidelity lives in [design Compilation/KOperations](../design.md#architecture),
and native-evidence scope in [AGENTS.md](../../AGENTS.md). The format follow-up
extends this same problem: equal measured YMM0/MXCSR did not determine payload
updates, and XSAVEOPT did not replace XCOMP_BV. The one-extended-component
layout does not establish conversion of arbitrary compacted images.
[Follow-up analysis](../../experiments/proto/archive/native-abi/xsaveopt-restore-format/analysis.md).

## Notice it early

Compare a fresh destination, intact reuse, overwritten saved slots and equal
versus changed register reloads after both standard and compacted restores.
Observe current registers, before/after bytes and XSTATE_BV/XCOMP_BV separately;
unchanged intact bytes alone cannot distinguish a repeated store from omission.
Restore only known-valid originals before returning to C. These discriminating
controls and the corrected audit-key failure are retained in the
[initial analysis](../../experiments/proto/archive/performance/xsaveopt-save-history/analysis.md)
and [format follow-up](../../experiments/proto/archive/native-abi/xsaveopt-restore-format/analysis.md).

## Related lessons

[Compacted save initialization](xsavec-save-does-not-initialize-whole-image.md),
[zero-mask header memory](xsave-zero-mask-still-needs-header-memory.md),
[XRSTOR mapping extent](xrstor-absent-state-does-not-shorten-mapped-footprint.md).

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
