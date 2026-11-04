# Scalar entry extension

Native `signext` and `zeroext` parameter attributes promise high bits supplied
by the caller. Stock independent BTF-global verification starts with arbitrary
scalar register bits; a narrow integer prototype does not supply that promise.

After optimization and argument packing, `finalizeSubprograms` removes these
attributes from BPF-global definitions with integer formals narrower than 64
bits. LLVM then emits the source-width mask or sign extension where needed.
Formal widths, source debug types, instructions in the LLVM body and caller
extensions are retained. Source-valid calls still pass exactly the same low
bits; normalization preserves their values. Other register bits cannot become
pointer or write authority.

A narrow argument used both in an unsigned constant comparison and as a
zero-extended address index can otherwise be masked into two different BPF
registers. The check then bounds only one copy. `scalar_index_arguments.h`
selects the existing caller-owned scalar buffer for these 8-, 16- and 32-bit
arguments. The callee loads the field directly at its source width, once;
the source comparison and index use that same value. Callers still initialize
the complete word, and big-endian loads select its low bytes. Preparation
retains the slot choice on declarations and calls through extraction. Logical
source prototypes remain intact; the physical argument-buffer ABI changes.
The slot annotation supplies no bound, pointer provenance or write authority.

Static helpers retain their caller-context ABI. Unbound declarations and
native compilation retain their attributes. At a compiled-unit join, an import
of an actual BPF-global definition, including a checked Fast-to-C export import,
may drop a narrow input extension promise
that the provider no longer requires. Complete source types, physical widths,
calling convention, packet ABI, results and all other register contracts still
match. The definition gains no extension assumption; actual calls retain their
attributes and operands. Native kfunc imports and reverse/opposite promises
remain strict. This supplies no index restriction, memory contract or verifier
change; unrelated signed-offset failures remain open. WK measures image admission; the [type table](../../../experiments/v-verifier/WHOLE-IMAGE.md)
records the focused compiler and separate KVM differential evidence.

[The byte-index regression result](../../../experiments/v-verifier/SCALAR-REGRESSION-20261010.md)
records independent admission of `inat_get_avx_attribute`, separate native/eBPF
KVM comparison, and the pending WK measurement.
