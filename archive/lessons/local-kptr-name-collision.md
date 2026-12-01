# A private object name matched a module's BTF type

A stock owning-pointer map can resolve its pointee against kernel/module BTF
by name before treating it as a program-allocated object. Reusing a native
observer's type name therefore changes the object contract.

The [object-reference prototype](../../experiments/proto/archive/runtime/entry-object-reference/analysis.md)
used `referenced_state` for both the BPF allocation and the native module
comparison. In `results/proto-entry-object-reference-20261011-05/`, BTF load
returned `-ENOENT`. Stock `btf_parse_kptr` finds the module type and then
requires its registered destruction function; this diagnostic type had none.
Libbpf treated BTF as optional and continued, leaving the slot untyped. The
following acquire failed with `arg#0 is neither owning or non-owning ref`.
That later verifier message did not identify the first missing contract.

Renaming only the native observer's struct made the program object private
again. In run `-06`, BTF loading passed and the stock unreleased-reference
negative rejected for its actual ownership violation. A separate pointer-join
failure remained. Final run `-08` admits both fixed-order fixtures and 128
helpers, with matching separate-native executions. [Counts and attempts](../../experiments/proto/archive/runtime/entry-object-reference/attempts.csv).

Use the BTF type actually selected by the stock loader when interpreting an
owning slot. Giving a private test type a distinct name costs no runtime check
and avoids an unrelated native type contract. This is diagnostic setup, not
a namespace rule for the product's original Linux types, and supplies no
layout-migration proof. Rules remain in [CONTRIBUTING.md](../../CONTRIBUTING.md) and
[Design Verification](../../docs/design.md).
