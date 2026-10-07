# Checked entry-root diagnostic

`run-kvm.sh UNIT_BC FUNCTION ARG_INDEX ROOT_BYTES IMAGE PASS_DIR TABLE PAIRS RESULT`
compares the synthetic null-pointer entry with the same unchanged source
closure called through P's checked array-map root. `PASS_DIR` contains the
matching-image `f.so`, `p.so`, `u.so`, `abi.so`, and `arena.ll` compiler
artifacts. The result directory keeps hashes, compiler output, both BPF ELFs,
and the four-vCPU KVM guest log. The runner requires a scalar invalid-access
rejection for the control and stock-verifier admission for the root variant.
`ARG_INDEX=first-output` selects the first null pointer argument whose
source uses are only fixed-offset stores within `ROOT_BYTES`; it skips
functions needing an input, nested pointer, or passed-on pointer.
Set `ENTRY_ROOT_KOP_IDS` to the matching-image two-column KOperation BTF ID
table when a closure contains KOperations.

`ROOT_BYTES` is the actual storage extent being tested. The map value is
diagnostic compat state: it supplies bounded memory, but it does not establish
native Linux object identity, aliasing, lifetime, synchronization, or state
equivalence. Arena compat safety is isolation, not verification. Admission of
the diagnostic object is not execution or takeover of the source function.
