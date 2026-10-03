# BusyBox per-CPU OR32, 2026-10-03

The U machine pass now lowers the exact x86 `orl $1, %gs:$0` form on a named,
four-byte-aligned per-CPU global to a BTF-typed current-CPU pointer and a
32-bit atomic OR. It uses the existing helper 154 and LLVM BPF atomic
instruction; no kernel or verifier change is involved. The same lowering
function still handles the existing per-CPU AND32 form. Unsupported pointer
provenance, alignment, or other assembly shapes remain visible failures.

On the matching Clang/LLVM 18.1.3 IR, `opt -passes=u-machine-imports,verify`
transformed `__wake_up_klogd` from its `%gs` OR to `atomicrmw or` on the
helper's BTF-typed pointer, between the already-lowered preemption disable
and enable. Its full source closure still fails preflight at a downstream
64-bit compare-exchange form, so this is IR lowering evidence, not a guest
admission of that closure.

The complete 993-function run used the same pinned pass sources and input
bindings as the previous notrace round, matching bzImage SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`,
and image-derived KOperation ID table SHA-256
`97295b1414f08e893136bc1f9651f0151b88cd64978dfb67347335de9b67bd6e`.
Only machine-table forms 865 and 871 changed from unmapped to `u_percpu_or32`.
Both real four-vCPU KVM guest batches reached `F_GUEST_END` with exit code 0.

| Matching-image set | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Prior full run | 160/993 | 60/993 |
| Per-CPU OR32 candidate | 160/993 | 60/993 |
| Change | **0** | **0** |

The compiled and admitted root sets are identical. For 50 selected roots,
the first preflight blocker moves from `__wake_up_klogd` to `__const_udelay`
(44), `copy_from_kernel_nofault` (4), or `__smp_call_single_queue` (2). None
escapes preflight. The pipe-write slice remains 4/16 compiled and 1/16
admitted. Raw coverage, generated table, plugin build and guest logs are at
`results/u-busybox-percpu-or32-20261003/full/`; focused preflight is at
`results/u-busybox-percpu-or32-20261003/target/`. Intermediate bitcode,
assembly, and guest initramfs copies were deleted. Synthetic-entry load
admission is not live BusyBox replacement; arena compatibility provides
isolation, not verification.
