# Retained global symbol provenance

Question: can a source-retaining address relocation recover its nominal object
view when the matching native allocation becomes available, without changing
execution or granting new pointer/store authority?

The existing global binder skipped all `.ksyms` declarations, including its own
const-void fallback. That fallback already retains the original source DI in
`ebpfos.source.global.debug`. The binder now retries that exact fallback form
against the real native image. The existing persistent VAR/DATASEC, allocation,
physical-layout, source-layout, qualifier and variable-contract checks still
apply. Missing proof retains the fallback. Authored and already typed externs
remain unchanged. No instruction, kernel verifier rule or typed-store check
changes. Loaded pointer values retain the kernel's existing untrusted/nullable
semantics.

## Setup and result

Both arms use the fixed passing Native49/AOT51 kernel, native object and source
IR from the parent experiments. The only A/B change is the retained-global
binder repair. Repackage the same 44 prepared roots with the frozen census tool,
run v6 BPF codegen, then use shared AOT pool preparation and the original-verdict
exporter for four real KVM load batches (32 and 12 roots per arm). Compile with
two workers; guests use 2048 MiB. Paths and selection are in `config.json`;
per-root errors and instruction locations are in `results.csv`. Raw load logs
are under `results/vpointer-2026-11-02/globals-{prefix32,choice12}-{before,after}`.

| First rejection | Before | After |
| --- | ---: | ---: |
| pointer_provenance | 35 | 31 |
| field_authority | 4 | 4 |
| memory_write_authority | 2 | 2 |
| native_call_contract | 1 | 2 |
| memory_bounds | 0 | 2 |
| no_diagnostic | 2 | 3 |
| verified | 0 | 0 |
| trusted | 44 | 44 |

Four roots leave pointer_provenance:

- `__alloc_disk_node`: scalar load -> missing complete memory contract for
  `__kmalloc_cache_node_noprof` (VERIFY's successor class).
- `intel_pmu_has_pebs_counter_group`: scalar load -> access beyond `struct pmu`
  at offset 1152, size 8.
- `evtsel_ext_is_visible`: scalar load -> access beyond `struct kobject` at
  offset 120, size 8.
- `umask2_show`: scalar load -> verified load returns `-91` (`EPROTOTYPE`),
  without a terminating verifier diagnostic. Its log reports 46 processed
  instructions; this is not counted as verification success.

`pirq_get_dev_info` remains pointer_provenance, but advances from a scalar
load to an `untrusted_ptr_or_null_` dereference. All 44 executable sections are
byte-identical between arms. No root moves to native.

## Focused validation and limits

The before plugin fails the new retained-source positive control (no typed
binding). The repaired plugin passes all nine cases in
`test_native_symbol_relocations.py`, extending the existing case with positive
rebind, missing-source, wrong-width, pointer/scalar mismatch, variable-contract,
body-equivalence, codegen and idempotence controls. Logs are retained in the raw
experiment directory. The four KVM batches completed with the classifications
above.

This is a selected 44-root replay, not a replay of all 3,471 original class
members and not a new NUMS result. Seven roots had already reached other classes
under current rules before this repair; the two prior EPROTOTYPE roots are also
included unchanged. The measured class reduction is four on this replay, with
zero newly verified functions. Next work is the two memory-bounds successors
and remaining scalar/nullable pointer causes; native_call_contract remains
owned by VERIFY.
