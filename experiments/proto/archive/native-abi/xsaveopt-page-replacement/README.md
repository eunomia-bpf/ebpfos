# XSAVEOPT after page replacement

Question: does replacing the physical page at the last restore's virtual
address make XSAVEOPT refresh overwritten saved-state payload?

Setup: one native GPL module in the existing four-vCPU KVM test kernel.
A CPU-1 task owns the FPU with preemption and interrupts disabled for one
assembly window. It restores a valid standard or compacted image through a
writable vmap address, overwrites four saved YMM0 words in both original and
replacement pages using scalar stores, and keeps that virtual address fixed.
It rewrites the PTE to the original or replacement page, uses MFENCE/INVLPG,
then pairs fresh XSAVE64 with XSAVEOPT64. Optional equal-value YMM0 reloads
provide controls. Page-frame numbers and distinct end-of-page markers check
which page is accessed. Original register state and PTE are restored before C.

Result: 384 pairs / 768 studied saves, zero state, mapping, register, flag or
context failures. All 48 standard-format replacement cases without a vector
reload retain overwritten payload, as do 48 same-page controls. Reloading equal
values refreshes selected words in all 96 standard cases; all 192 compacted
cases refresh them. Both pages' first 832 bytes start equal; the unselected
page remains unchanged. PTEs and markers confirm actual page replacement.

What it teaches: a new physical page at the same virtual address does not
necessarily make XSAVEOPT write current values. Saved-state bytes, the virtual
address and restore/modification history must be considered together. A page
replacement is insufficient justification for treating this operation as a
fresh save. This is one AMD/KVM control; conservative implementations may write
more. No altered image is restored, and no BPF admission or boot result is claimed.

[Analysis](analysis.md), [key CSV](measurements.csv) (391 rows, 535,367 bytes),
and the [existing lesson](../../../../../archive/lessons/xsave-memory-effects.md#xsaveopt-destination-depends-on-restore-history)
retain the result and limitations. Compressed raw remains under
`results/px3-xsaveopt-page-replacement-20261010-01/` (rejected host build) and
`results/px3-xsaveopt-page-replacement-20261010-02/` (real KVM run and audit).
Only the logging PTE cast changed between attempts; no whole-image batch ran.

To reproduce from the repository root with the existing image/build directory:

```sh
python3 experiments/proto/archive/native-abi/xsaveopt-page-replacement/run.py --out results/<new-run>
python3 experiments/proto/archive/native-abi/xsaveopt-page-replacement/analyze.py --out results/<new-run>
```

Guest Linux: `7.1.8-00269-gb809cfaaf37b-dirty #63 SMP PREEMPT_DYNAMIC`;
GCC 13.3.0, GNU ld 2.42, frozen headers `b809cfaaf37b`; QEMU 8.2.2 KVM,
`-cpu host -smp 4 -m 512`, AMD EPYC 7R12. Images are read in place.
