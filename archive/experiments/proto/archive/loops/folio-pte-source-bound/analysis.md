# Folio PTE extent and verification work, 2026-10-12

Raw: `results/proto-folio-pte-source-bound-20261012-01/`, `-02/` and `-03/`.
This answers the question listed by the perf-group successor prototype.
The [core inventory](../../../../../../experiments/proto/archive/loops/core-verifier-loop-cuts/wk-core-failures.csv) retains
a historical 8,193-jump stop with this body not checked. That historical
classification is not promoted to an own-body verdict. This prototype's
direct controls below are separate measurements. Full-run WK results with
the declared native imports remain pending at selection.

Linux first limits the requested count to pages remaining in the folio.
It then reads consecutive PTEs, comparing each expected next PFN and retained
flags. Writable, accessed, dirty and soft-dirty bits are ignored. A mismatch
returns the completed count. PROT_NONE encodes inverted PFNs, so advancing
its next expected entry subtracts 4,096 rather than adding it. All those source
instructions remain in the compiled forms. The native original keeps the
four-argument physical signature `(folio, ptep, pte_bits, u32 max_nr)`.

The source contract requires a caller count inside one VMA and one PTE page;
`folio_referenced_one` computes it using `pmd_addr_end` and page-size division.
The bound-only diagnostic adds `min(max_nr, 512 - pte_index)` at argument
capture, using the configured 4,096-byte page and eight-byte entry. It is
redundant for the tested valid requests. No actual caller is rewritten here,
and the complete memory/producer contract is not recovered. Invalid extents
are not tested or assigned new Linux behavior. The bound alone still leaves
the PTE bits, folio order and reads unrestricted during verification.

After repairing the observer, the unrestricted control reaches 8,193 jumps
at 245,658 processed instructions, 8,795 states. The page-bound control
reaches 1,000,001 instructions, 31,193 states. Their 64-MiB level-two logs
each retain exactly 67,108,863 bytes and return ENOSPC. The third guest loads
the identical objects on the same image using level four and a one-MiB buffer.
Complete compact logs confirm E2BIG with the same work/state counts and
unchanged limits. Neither negative form executes. CSV mode 512 denotes the
page-bound control, not 512 calls per entry.

The existing generic cut is unchanged. One source backedge becomes a pending
return and resume at the source header. The record has 26 cells/208 bytes,
including 20 conservative spills. Primitive and group admit independently
at 369/21 and 424/28 processed instructions/states. Loaded programs have
235/298 BPF slots and 1,230/1,515 JIT bytes. The group makes up to sixteen
ordinary calls and stops on completion. No source scan cap is introduced.

The 5,616 native requests use private large folios of orders 1, 4, 9 and 12;
first/middle/last folio offsets; PTE indexes 0, 1, 255 and 511; and valid
caller maxima through the remaining table extent. PFNs are ordinary or near
the configured 40-bit limit. Present, ignored-bit-rich and PROT_NONE forms
each have 1,872 requests. Per form, 792 caller counts are clipped by the folio
end, 1,368 scans complete their extent, 504 stop at a mismatch, and 576 use
the full remaining page extent. The independent model compares decoded PFNs
and retained flags rather than copying the source pointer-walk algorithm.

All 11,232 executed compiled comparisons match the separate native original
and observation clone: 273,096 identical reads, counts through 512, unchanged
inputs and zero errors. Native traces read `vmemmap_base`, folio flags/order,
then precisely the expected PTE prefix: successful entries plus one mismatch
read when present, with no read past the effective extent. One-step execution
has 117,432 pending returns, at most 510 per request; grouping reduces that to
6,552, at most 31. Every pending prefix matches and preserves the result
sentinel. Completed and invalid-state controls pass; call totals include them.

Private storage is page aligned. Its folio has the selected 256-byte layout,
with 64-byte page descriptors and order in the second descriptor. The private
`vmemmap_base` makes the actual source's folio-to-PFN arithmetic describe those
objects; it is not the running kernel's live memmap. Fixture padding preserves
page geometry and does not change the record's encoding. Source READ_ONCE
loads remain ordered nofault observations. Its volatile local scratch store
is retained in private diagnostic storage; lifetime intrinsics are removed
as allocation hints. Address normalization affects logs only.

Attempt one passes native but all three attempted BPF loads stop before loop
checking: ptrtoint on the global's map address still presents a verifier
pointer to a scalar observer argument. The corrected adapter loads the actual
scalar first and logs its value. The second run passes both executable forms;
the third repairs only negative diagnostic visibility, without recompiling
or executing those source objects. Actual failures and sources remain compressed.

LLVM 18.1.3/BPF v3 and the existing dirty Linux #63 image are identified in
the README and guest records. Each guest has four vCPUs and 1 GiB RAM.
Canonical inputs are read in place. Finite private fixtures establish no
general equivalence, typed live memory, page-table locking, real caller bound
recovery or compiled runtime re-entry. No product change, native registration,
KOperation, whole-image batch, runtime timing or isolated WK gain.
