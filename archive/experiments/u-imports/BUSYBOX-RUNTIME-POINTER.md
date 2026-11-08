# BusyBox runtime pointer import, 2026-10-03

The U machine pass now recognizes x86 `runtime_const_ptr(sym)` loads by their
section and exact operand shape. It binds `sym` as an external `.ksyms` BTF
global and emits a load of the native word instead of the unpatched assembly
placeholder. The kernel's `USER_PTR_MAX` global is exported and initialized
before its runtime immediate is patched. This is a generic symbol rule; it
adds no verifier exception or kernel code. In the matching image, generated
form 289 (`USER_PTR_MAX`) is the sole changed form.

Clang/LLVM 18.1.3 built the pass, and `opt` verification confirmed that the
`vfs_write` source form became an external `USER_PTR_MAX` load. The complete
993-function set used the same image (SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`),
image-derived KOperation IDs, selection, bindings, and pinned non-U passes as
the prior full run. Both real four-vCPU KVM guest batches reached
`F_GUEST_END`.

| Matching-image set | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Prior full run | 161/993 | 61/993 |
| Runtime pointer import | 161/993 | 61/993 |
| Change | **0** | **0** |

Five selected roots moved to a later first blocker in preflight:
`vfs_read`, `vfs_write`, `ksys_read`, `ksys_write`, and
`__x64_sys_getrandom`. `vfs_read` cleared preflight but LLVM 18 failed to
emit an object for indirect `callx` instructions. `vfs_write` then stopped
at `__schedule`'s typed per-CPU access. The pipe-write slice stays 4/16
compiled and 1/16 admitted. No newly affected root reached guest loading,
so the runtime-symbol binding itself has no guest admission claim.

Raw full-set coverage, generated table, compiler logs, and guest logs:
`results/u-busybox-runtime-20261003/full/`; focused `vfs_write` preflight:
`results/u-busybox-runtime-20261003/target/`. Intermediate bitcode, assembly,
and initramfs copies were removed after the run. These are synthetic-entry
loads of standalone components, not live BusyBox call replacement. Arena
compatibility provides isolation, not verifier admission.
