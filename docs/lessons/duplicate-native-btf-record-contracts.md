# Matching layouts did not resolve a native BTF argument

The [October 13 scoped readback and CSV](../../experiments/v-verifier/WK-TYPE-READBACK-20261013.md)
find three L1 `vm_area_struct` records with the same name and 192-byte size.
All match the source layout, but their pointer-member type graphs differ.
The container argument rule therefore refuses nominal selection; WK's original
rotate still rejects beyond `rb_node`. Anon/vmap contracts instead stop at
their actual callers. Raw: `results/v-container-boundary-readback-20261013/`.

Inspect every candidate before calling a missing contract a layout mismatch.
Equal layout grants no unique native identity. The kernel's
`btf_get_ptr_to_btf_id()` also requires one CO-RE candidate; no new KVM check
of that hypothetical ambiguous contract was executed. Preserve the refusal
until a source-bound interface establishes the actual type. Existing safety
rules remain in [AGENTS.md](../../AGENTS.md).
