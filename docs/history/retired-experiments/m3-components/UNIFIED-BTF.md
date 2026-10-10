# Unified cohort: BTF wrapper failures (M3, 2026-10-05)

R’s first unified round is still in progress. Its initial build table records
array-member wrappers and typedef-backed callbacks failing at `btf_signature`.
M3 fixes these generic BTF rules in the generator used by that pipeline.

## Measured change

On the full 1,031-function canonical name set, using R’s current image BTF:

| Diagnostic stage | Before | After |
| --- | ---: | ---: |
| BTF signatures resolved | 1012 | 1016 |
| BTF signature failures | 19 | 15 |
| Real entries prepared for the four changed functions | 0 | 4 |
| BPF objects generated for those four | 0 | 1 |
| Unified end-to-end running | unmeasured | unmeasured |

The four changed functions were selected automatically by the before/after
signature join and ran R’s exact `prepare()` and `finish()` stages, using
its split units, configured plugins, BTF image and native symbol map. This
is a host diagnostic; no synthetic entry was built and no KVM admission or
execution is claimed. The current shared pipeline was still being edited
during this diagnostic; the raw input record identifies the observed version.

| Function | Next outcome in R’s real-entry form |
| --- | --- |
| `shmem_get_inode` | `bpf_codegen`: error: kernel-src/fs/libfs.c:2125:25: in function ebpfos_function_entry i32 (ptr): only small returns supported |
| `do_brk_flags` | `bpf_codegen`: LLVM ERROR: Not supported instr: <MCInst 26> |
| `do_splice_direct_actor` | `built`: object generated |
| `splice_direct_to_actor` | `imports`: LLVM ERROR: missing native address for indirect target: btf_id_cmp_func.10395 |

Callback pointers remain opaque `void *`, including prototypes behind
qualifiers and typedefs; no kernel object provenance is manufactured.
A one-element array inside a scalar wrapper is resolved only when the full
wrapper size and offset agree with the scalar register. The real entry still
checks the lowered source prototype. Empty or multi-element arrays, misplaced
members, size mismatches and bare arrays remain rejected. The packed-bitfield
aggregate return and absent BTF symbols remain unresolved.

## Verification and census

`test_btf_wrappers.py`: three tests pass (two fail with the previous generator),
including a Clang-generated x86-64 wrapper prototype and LLVM entry assembly.
Existing `test_entry.py`: 25 tests pass.

The canonical component manifest and all BTF version hashes are unchanged:
1,605 candidates (1,113 single-source; 482 shared/unresolved), 1,001 assigned
ops tables (999 typed), 17,083 cross-component typed imports plus 213 unresolved,
584/1,031 BusyBox functions assigned. Median two members, maximum 769.
Published field ownership: 9,708 rows; 6,444 owner candidates, 2,390 ambiguous
with no selected owner, 874 without observed writers. This remains candidate
evidence, not alias, lifetime or exclusivity proof.

Raw: `results/m3-unified-btf-20261005/` (`before.json`, `after.json`,
`prepared.json`, `codegen.json`, `inputs.json`, test logs, automatic delta scripts).
Next: R includes these four functions in the complete build-once unified
round, checks the objects in their running form and reports the single
four-vCPU composed run. No legacy split-pipeline count is reused here.
Arena compatibility provides isolation, not verification.
