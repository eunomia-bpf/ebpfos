# BusyBox executed-function compiler rerun

Same saved LTO IR and guest image as the global baseline. Compiler-pass revision: `47d1c8f538f53633e61b5cbce1408cf0f54532ba`; Clang/LLVM: `Ubuntu clang version 18.1.3 (1ubuntu1)` / `Ubuntu LLVM version 18.1.3`. Generated KOperation table SHA-256: `74de340115ad4f7a1d184ae6b41c5665fc0241080033b20f818752e712e099b4`. Image SHA-256: `e2e3e839340ab81d99363dce756c4a55709a1aa9b74a94d8cdd96a71d2a59599`. **2 real four-vCPU KVM guest batches** completed.

| Subsystem | Exact joins | Baseline BPF | Rerun BPF | Baseline verified | Rerun verified |
| --- | ---: | ---: | ---: | ---: | ---: |
| boot | 0 | 0 | 0 | 0 | 0 |
| mm | 252 | 32 | 25 | 4 | 4 |
| process/exec | 98 | 11 | 9 | 2 | 2 |
| sched/time | 148 | 21 | 20 | 9 | 9 |
| irq | 25 | 3 | 3 | 1 | 1 |
| syscall entry | 4 | 0 | 0 | 0 | 0 |
| vfs + ramfs/tmpfs | 305 | 37 | 27 | 6 | 6 |
| tty/serial | 33 | 4 | 4 | 0 | 0 |
| pipe | 16 | 3 | 3 | 2 | 2 |
| locking/rcu/workqueue | 59 | 15 | 10 | 1 | 1 |
| other | 137 | 19 | 10 | 5 | 4 |
| **Total** | **1,077** | **145** | **111** | **30** | **29** |

## Rerun first failures

| Pattern | Functions |
| --- | ---: |
| `unmapped_x86_operation` | 924 |
| `verifier_invalid_access` | 58 |
| `unmapped_inline_asm` | 34 |
| `unresolved_external_btf` | 16 |
| `verifier_unknown_opcode` | 7 |
| `bpf_call_abi` | 4 |
| `backend_select` | 2 |
| `builtin_memcpy` | 1 |
| `bpf_return_abi` | 1 |
| `verifier_pointer_type` | 1 |

New verifier passes: 0; lost verifier passes: 1.

Lost passes: `inc_rlimit_ucounts` (`unmapped_inline_asm`).

The rerun uses the stricter descriptor-backed KOperation table and newer committed F/P/U/arena passes, so it is a pipeline comparison, not a single-change attribution. Synthetic entry verifier admission does not show the traced function executing as a live component. The traced BusyBox kernel has another configuration and revision; exact-name joins are comparative. Arena compat isolation is not verification.

Raw selected rows, compiler logs and guest logs: `results/m2-busybox-current-20261001`.
