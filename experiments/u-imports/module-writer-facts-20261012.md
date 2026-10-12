# Module assembly and pointer writer facts — 2026-10-12

The C++ field analysis now treats nonempty module assembly as an unresolved
writer. It previously visited assembly calls inside functions but omitted
assembly attached to the LLVM module. Such assembly can define a callable
writer without an LLVM store or destination operand. The repair prevents
an incomplete writer list from producing a non-null candidate. It changes
no effective read fact, field authority, source instruction or verifier
limit. Annotations: **0 added / 1 total**. [Extracted data](module-writer-facts-20261012.csv).

The counterexample has one ordinary writer storing a non-null source
argument and a module-assembly function storing NULL to the same field.
The old analysis reports one known write, zero unknown writers and a
non-null candidate. The corrected analysis records one unresolved writer
and removes that candidate. Both versions keep the effective field
nullable; this was a compiler accounting error, not an observed unsafe
verifier admission. Empty module assembly leaves the clean control intact.
Opaque assembly supplies no exact destination or stored-value proof, so
its unresolved effects conservatively affect every candidate.

The same x86 source runs on separate native Linux in real four-CPU KVM.
All **1,024** calls first install a valid pointer, then clear it through
the assembly-only writer; the neighboring field and target remain intact.
This is native evidence of the omitted write. The assembly function has
not been compiled or executed as eBPF.

All **22** pointer-fact controls and **nine** bounded-writer compatibility
controls pass. Inputs remain unchanged and repeated output is deterministic.
Paired analysis of the existing ring, nofault-copy and SRCU source products
retains identical scalar, loading, site, pointer and nullability tables.
Those original functions were not loaded again in this step: their existing
nullable CPU/destination and unsized-argument barriers remain open.

The representative compatibility differential compiles the same bounded
pointer-slot C source for eBPF and native Linux, run in separate KVM guests.
All **2,048/2,048** records match the selected NULL write, the unselected
slot, two neighboring markers and five unchanged input words. Stored
address representations are never dereferenced. The eBPF object is identical
to the preceding bounded-writer control and admits at **29** processed
instructions; all five analysis tables match before and after this repair.
This checks unchanged compiled behavior, not translation of module assembly.

LLVM 18.1.3; frozen preceding U compiler headers plus this field-analysis
change; unchanged fixture-free L1 `35c68d729ed4`, image `1d1d9af62b94`,
matching BTF `ed0d10932447`; separate canonical native image `b068d04e3e74`.
Full identities are in the CSV. Published IR, BTF and images stay in place.
No whole-image batch or kernel change was made. **Zero original admission
gains** are claimed; WK's containing measurement is pending. The latest
available WK board still reports the zone CPU binding stop and the ring's
unchecked nullable arithmetic, with no new U admission losses.

Raw `results/u-module-writer-facts-20261012/` retains compressed build and
control logs, all three KVM outputs and `source-and-products.tar.gz` with
the frozen analysis source, selected inputs, tables, executables and recipes.
The expected old-analysis assertion failure is retained. An initial CSV
extraction used a tab delimiter for a comma-separated control table; it was
corrected before publishing this extract, with that failure recorded.
