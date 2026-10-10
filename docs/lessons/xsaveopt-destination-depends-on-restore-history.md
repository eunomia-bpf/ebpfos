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
