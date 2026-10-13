# Physical-range list lookup

Completed WK `084455Z` places canonical `acpi_map_vaddr_lookup` on 838
BusyBox paths with a loop-bound failure. The exact ranking and cause are in
[priority.csv](priority.csv). Existing READMEs already cover STATUS's leading
BusyBox loop blockers and the previous next-layer functions.

`results/proto-acpi-name-length-20261013-preflight/` retains source-only
inspection of the first candidate, `acpi_ns_get_internal_name_length`. Its
stack-address local has the same already measured limitation as
`acpi_ps_get_arg`; no compiler/guest attempt repeats it. The next selection's
single recursive extraction is under
`results/proto-acpi-map-20261013-preflight/`. Neither source preflight supplies
an admission or execution result; [selection.csv](selection.csv) records both.

`results/proto-acpi-map-20261013-02/` contains frozen sources, derived
IR/objects, verifier logs and separate native/compiled four-vCPU KVM output.
The uncut body rejects at instruction 43, 67 processed. The unchanged one-edge
cut admits at 285 processed instructions; sixteen ordinary calls admit at 354.
Both retain the 1,000,000-instruction limit and a 160-byte saved record.

All 468 original calls agree with a fixture model. All 936 compiled/native
comparisons preserve exact result pointers, input bytes and 51,596 reads,
zero errors. Native link reads count 9,373 taken edges, exactly the single-step
pending count; sixteen calls reduce external pending returns to 461. Read
prefixes are compared on every re-entry, including volatile flags. This checks
that resumption uses the next link already loaded before suspension. The
[README](README.md) states the precise edge, cached request end and all saved
cells; [saved-values.csv](saved-values.csv) records actual LLVM definitions.

`results/proto-acpi-map-20261013-01/` retains the initial matching run.
Review finds that 117 UINT_MAX fixtures violate the source's retained
`zext nneg i32` assumption. Their 234 compiled comparisons remain diagnostic
only. The final run changes only that fixture value to INT_MAX and rebuilds
both guests. [initial-native.csv](initial-native.csv) marks the original input
domain; [code-comparison.csv](code-comparison.csv) confirms unchanged executable
and relocation sections for native and all three BPF source objects. Matching
out-of-domain observations cannot establish source equivalence. The final
936 comparisons all satisfy the retained size fact; no instruction flag is
removed and no result depends on broadening the source domain.

The fixtures include 36 high physical addresses and INT_MAX/zero sizes.
Unsigned range-end wrap, first-match selection and virtual displacement stay
as in the source. Those inputs test IR behavior, not physical I/O accesses.
The source mutex/RCU lifetime contract, live typed objects and compiled re-entry
remain open; private read adapters do not establish them. This is no WK
admission gain, native registration, product edit or new KOperation.

The existing diagnostic kernel is Linux `7.1.8-00269-gb809cfaaf37b-dirty` #63,
GCC 13.3.0/binutils 2.42, image SHA256
`af0d0727a7a349ad748a572d518170f3f7cd8d576e17fcf53aabe1145a167e39`,
LLVM 18.1.3/BPF v3. Its context differs from WK's L1 image. Actual guest logs
contain no BUG, WARNING, Oops or kernel panic. Raw remains compressed and
untracked; small results are committed next to this analysis.
