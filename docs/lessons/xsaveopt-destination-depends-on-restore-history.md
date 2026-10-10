# XSAVEOPT memory effects depended on restore history

Current register values and a save mask did not determine all XSAVEOPT writes.
Reusing the address of the last restore let the processor omit active vector
state that it considered unchanged. Preserving the saved memory image is part
of using that optimization correctly.

The [native prototype](../../experiments/proto/xsaveopt-save-history/README.md)
ran 288 XSAVE64/XSAVEOPT64 pairs in one four-vCPU AMD/KVM guest: six histories,
three masks, two fillers and eight trials. Its [analysis and adjacent CSV](../../experiments/proto/xsaveopt-save-history/analysis.md)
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

Intel specifies conditional modified-state reuse involving the last restore's
address and execution state, with conservative tracking permitted. MXCSR is
saved independently of those omissions. The measured equal-value reload
shows that value equality alone did not recover the previous reuse behavior.
[Intel SDM volume 1, §§13.6 and 13.9](https://www.intel.com/content/dam/www/public/us/en/documents/manuals/64-ia-32-architectures-software-developer-vol-1-manual.pdf)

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

The [restore-format control](../../experiments/proto/xsaveopt-restore-format/README.md)
and its [analysis/CSV](../../experiments/proto/xsaveopt-restore-format/analysis.md)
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
