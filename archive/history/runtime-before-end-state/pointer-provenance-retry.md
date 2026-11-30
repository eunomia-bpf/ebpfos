# Typed-entry retry of BusyBox pointer-provenance failures

The latest completed matching-image 993-function control compiles **221 BPF
objects** and admits **63** through the stock verifier. The generic typed
BTF entry retry raises admission to **66 (+3)**; BPF compilation stays
**221 (+0)**. No control admission is lost.

| Arm | BPF compiled / 993 | Stock-verifier admitted / 993 |
| --- | ---: | ---: |
| S pointer-field control | 221 | 63 |
| Control plus typed-entry retry | 221 | 66 |
| Change | 0 | +3 |

The selector `archive/experiments/f-per-function/select-typed-retries.py` reads the
control coverage and selects every emitted object whose first failure is
`verifier_invalid_access` or `verifier_pointer_type`: 52 and 38 functions,
respectively. It writes exact function names for the existing F pass's
`F_DUAL_FUNCTIONS` option. The compiler emits both the synthetic syscall
entry and `fentry/<function>` entry for selected functions; the loader tries
the syscall first and, if rejected, retries with BTF-typed arguments. The
same original Linux body and stock verifier are used. The whole-kernel
driver now preserves the fentry entry through constant-callback
specialization; ten selected functions take that path.

All 90 retries emitted BPF; three passed the typed-entry load:
`can_vma_merge_left`, `can_vma_merge_right` (previously pointer-type
failures), and `is_mergeable_anon_vma` (previously invalid access). Their
control rows failed, so the union is 66 admissions. The other 87 retries
did not gain admission.

Control: `results/s-busybox-pointer-fields-20261003/candidate-shared/coverage.tsv`.
Retry: `results/r-pointer-provenance-20261003/candidate/coverage.tsv`.
The raw retry recipe, selected names, compiler logs, KOperation IDs, and
guest log are under `results/r-pointer-provenance-20261003/`. Both arms use
the same linked Clang/LLVM 18.1.3 IR and Linux 7.1.8 image, SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
The retry guest used real KVM with four CPUs and 3 GiB RAM, recorded 90/90
case ends and `F_GUEST_END`, and QEMU exited 0. As in the control, the guest
exit helper could not use `ioperm`, so the runner's expected debug-exit code
1 was absent after all load cases completed. Results use each case's actual
loader and verifier status. Generated assembly, ELF objects and guest image
were removed after the run to conserve shared disk.

These are standalone verifier-admission probes. They were not attached or
substituted into the BusyBox call path. Arena compat isolation does not
establish verifier acceptance or live execution.
