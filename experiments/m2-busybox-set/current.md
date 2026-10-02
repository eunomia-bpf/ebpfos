# Current BusyBox execution-set rerun

**1,071 selected; 140 BPF compiled; 23 stock-verifier admissions.** 880 functions have an unmapped x86 form in their same-IR direct-call closure.

Pinned kernel gitlink: `29dd1b55b9299f6f3fe3331f30119dee5fac432f`; compiler-pass revision: `1d64a6a61d20eb43e27a9576856bfbdc47266555`; Clang/LLVM: `Ubuntu clang version 18.1.3 (1ubuntu1)` / `Ubuntu LLVM version 18.1.3`. Guest image SHA-256: `bbd04633a1337d65a6346350678e85c765b6eedbe6146c02bd50a96278403fa3`. 2 real four-vCPU KVM batches completed.
The 1,077 names come from the earlier BusyBox function trace; that trace image differs from this LTO/verifier image. Exact-name joins are comparative. A synthetic-entry verifier pass is load admission, not live execution. Arena compat isolation is not verification.

The generic pass stack uses the exact-image KOperation BTF IDs, typed bound imports, BTF line normalization and defined-function ABI packing. The KOperation table is `4ddb4a93282e3536a6b2e972354a15f41659cf8fc3fcebdec879d2b2d342880e` (SHA-256).

| Subsystem | Joined to current IR | BPF compiled | Guest verified |
| --- | ---: | ---: | ---: |
| irq | 25 | 3 | 1 |
| locking/rcu/workqueue | 59 | 13 | 1 |
| mm | 247 | 34 | 4 |
| other | 137 | 14 | 6 |
| pipe | 16 | 3 | 0 |
| process/exec | 98 | 10 | 2 |
| sched/time | 148 | 28 | 4 |
| syscall entry | 4 | 1 | 0 |
| tty/serial | 33 | 1 | 0 |
| vfs + ramfs/tmpfs | 304 | 33 | 5 |
| **Total** | **1,071** | **140** | **23** |

## First failure

| Pattern | Functions |
| --- | ---: |
| `unmapped_x86_operation` | 880 |
| `verifier_invalid_access` | 72 |
| `unmapped_inline_asm` | 44 |
| `unresolved_external_btf` | 27 |
| `verifier_pointer_type` | 18 |
| `bpf_call_abi` | 3 |
| `builtin_memcpy` | 2 |
| `bpf_return_abi` | 2 |

## Ranked single-form preflight blockers

| Exact form | Sole-form functions | Affected functions | Class |
| --- | ---: | ---: | --- |
| `edb8bea978ca0f27` | 6 | 619 | `memory_barrier:memory_order_proof_needed` |
| `dd32425efa64c76e` | 5 | 504 | `memory_barrier:memory_order_proof_needed` |
| `9f9bd0a58dfa8801` | 3 | 754 | `percpu_access:typed_pointer_proof_needed` |
| `0b58944aae738a32` | 3 | 524 | `outside:other_assembly` |
| `cbddfbf4cf4efedf` | 3 | 489 | `outside:other_assembly` |
| `ab65e2a2cca4bfc0` | 3 | 472 | `outside:other_assembly` |
| `f4a1c5113341e472` | 2 | 610 | `outside:other_assembly` |
| `5a0801b24d1e1688` | 2 | 476 | `percpu_access:typed_pointer_proof_needed` |
| `b9885c848e5e9465` | 2 | 7 | `percpu_access:typed_pointer_proof_needed` |
| `71fcf8f4a4554636` | 1 | 607 | `percpu_access:typed_pointer_proof_needed` |
| `59ccbfe148222993` | 1 | 605 | `outside:other_assembly` |
| `7f73427712313e13` | 1 | 521 | `atomic_or8:descriptor_needed` |

Sole-form counts identify closures whose x86 preflight would clear if that one exact form were mapped; they do not predict verifier admission. Direct calls outside this IR and indirect calls are excluded. The 1,077 names come from the earlier BusyBox function trace; that trace image differs from this LTO/verifier image. Exact-name joins are comparative. A synthetic-entry verifier pass is load admission, not live execution. Arena compat isolation is not verification.

Raw coverage, per-form ranking and guest logs: `results/m2-busybox-cycle-20261002/round-8e9a6f0c`.
