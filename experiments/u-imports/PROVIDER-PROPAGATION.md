# Admitted provider propagation (2026-10-04)

The wide-ABI retry selector previously copied the base coverage unchanged and
skipped a root if its base object had failed code generation. That excluded a
retry that had compiled and passed the stock verifier. It now selects each
matching-image guest-admitted retry before checking whether the chosen object
compiled, and writes the chosen coverage and object binding together.

The previously admitted `filename_create` and `simple_offset_add` bodies were
offered as compiled providers to their four cohort callers. Three callers
compiled; `shmem_symlink` and `filename_symlinkat` passed a focused load in a
real four-vCPU KVM guest. `setup_arg_pages` failed admission and
`load_elf_binary` failed code generation. Propagating the newly admitted
`filename_symlinkat` provider compiled `__x64_sys_symlink`, but its guest load
failed, so its earlier object remains selected.

| Pinned 1,031-function cut, matching-source generated-registration image | Compiled | Stock-verifier admitted | Composed execution |
| --- | ---: | ---: | ---: |
| Earlier provider-selected set | 867 | 173 | Not rerun |
| Selected set after admitted provider propagation | 868 | 175 | Not rerun |

All nine full-set KVM batches exited zero. The two gains were
`shmem_symlink` (previously no BPF object) and `filename_symlinkat`
(previously rejected); all 173 earlier admissions remained admitted. Their
selected units contain 52 and 14 static native-dispatch sites, respectively.
Those are potential call sites, not workload `D_L` or executed native calls.
The latest separate composed route run remains 23 substitutions, 20 exercised
on its own image; this step has **no measured composed-count change**. A
synthetic-entry verifier load is not live component execution, and arena
isolation is not verification.

Raw compiler and guest evidence: `results/u-provider-propagation-20261004/`
(`affected4`, `affected4-guest`, `round2`, `round2-guest`,
`selected-round1`, `selected-round1-guest`). Comparison baseline:
`results/u-abi-fallback-20261004/provider-selected-f696-load/coverage.tsv`.
The four-vCPU guest used the pinned `f696333e3` source/config variant with the
generated 18-entry kfunc set; image SHA-256
`290bfa776d8feb92106ecd7426152d8d6f0d9b8bd373e8afb63cc213b984bab6`.
