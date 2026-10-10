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

Static helpers retain their caller-context ABI, and declarations and native
compilation retain their attributes. This rule supplies no index restriction,
memory contract or verifier change; unrelated signed-offset failures remain
open. WK measures image admission; the [type table](../../experiments/v-verifier/WHOLE-IMAGE.md)
records the focused compiler and separate KVM differential evidence.
