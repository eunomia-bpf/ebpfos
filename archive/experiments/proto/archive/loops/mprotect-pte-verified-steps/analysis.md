# Protection-batch scan steps, 2026-10-13

Raw: `results/proto-mprotect-pte-verified-steps-20261013-01/` and `-02/`.
[Measurements](measurements.csv), [selection](priority.csv),
[comparisons](cases.csv) and [policy examples](policy-examples.csv) extract
the completed separate native/JIT KVM pair and one negative load-only guest.
The README records the actual image/compiler and the exact transformation.

The BusyBox trace has 56 direct events. WK's retained row is compiled and
unadmitted; its jump-limit stop leaves the named body unchecked and blocks
six recorded paths. Those are different observations. Existing READMEs
contained no measurement of this dynamic-policy wrapper. This prototype
tests its comparison flags and early exits rather than repeats the earlier
fixed-policy folio scan or attempts another page-bound refinement.

The initial uncut load returns ENOSPC after its 64-MiB verbose log saturates.
The unchanged object on the same image, logged with compact statistics,
returns E2BIG: 8,193 jumps, 351,946 processed instructions, 9,609 states and
1,999 peak states. Both attempts report the same work/state counts. The
retry executes no source entry. Future negative loads use compact logging;
the original saturated result and compiled controller remain compressed.

One/sixteen-step forms admit at 454/517 processed instructions under the
unchanged million-instruction limit, with complete independent step/group
checks. The generic cut saves 25 conservative cross-block values in the
existing 248-byte record; it does not change their encoding.

All 5,372 compiled completions match original native results and ordered
accesses across 2,686 input requests. A separate PFN/permission/dirty-state
model checks the original and the observed native clone. The extractor
checks every native trace: NULL/small folios access zero/one source word;
large folios retain the four prefix reads and advance subsequent PTE reads
by eight bytes. Its source-visit counts independently reproduce every
pending-return count. All 51,002 pending prefixes preserve source read order
and the answer sentinel; complete and invalid re-entry preserve full records.
All 118,930 compiled reads and source-array bytes match; errors are zero.

Fifty input families change batching count when dirty/write policies change.
Logical dirty equality after write protection differs from retaining the raw
hardware/saved bit pair when write permission is respected. Flags, expected
PTE, current pointer and folio-clipped end must survive the backedge together.
The source local volatile scratch store remains in private checked storage.

No installed page table changes. Private nofault reads and the synthetic
page-array-base relation establish only this fixture's memory contract.
Live typed folios/PTEs, locking, concurrent producer states, memory ordering
and compiled same-context re-entry remain open. No kernel/verifier change,
new KOperation, native registration, product edit or whole-image batch occurs.
