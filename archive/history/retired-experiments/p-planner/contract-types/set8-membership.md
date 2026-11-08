# Static kfunc-set evidence in the component contract (2026-10-02)

The planner now annotates native `handle_call` imports with
`type_evidence.static_vmlinux_set8`. It compares each provider's BTF FUNC ID
against resolved set8 entries in the same `vmlinux`, recording an explicit
status and any containing set names. All seven distinct providers are absent
from all 27 static set8 symbols, yielding
`absent_from_vmlinux_set8` on all 28 local-plus-combined import occurrences.
The control `bpf_arena_alloc_pages` is present in `arena_kfuncs` in this
image, as documented in `import-callable/same-image-set8.md`.

The four-target rerun screened 337 candidates. Its cut, coverage, and BTF
tables are byte-identical to the previous run. Removing the new field and
updated validation description makes the generated `contract.yaml`
structurally identical to the previous contract. The committed contract is
`archive/experiments/p-planner/contract.yaml`; raw output is under
`results/p-set8-contract-20261002/`.

This is static built-in membership evidence, not live callable admission.
It does not account for later module registration, validate call arguments,
or establish ownership and lifetime. No guest was booted for this rerun.
