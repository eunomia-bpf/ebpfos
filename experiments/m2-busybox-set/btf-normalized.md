# Minimal BusyBox kernel execution set

Trace kernel revision: `860ca4a0b403a18ce27a7244d7084b8bd0f6fff5`; image SHA-256: `59455fe22039bdf30ca3c08a5039526f4e5a9a4ebe3c7d24d7b8015ad45c2ca8`. Real KVM guest: four vCPUs, function tracer enabled after `/init` mounted tracefs, tracing stopped after `busybox sh -c 'echo EBPFOS | cat; cat /hello'` returned. Per-CPU entries: `[8774, 4520, 73168, 25542]`; overruns and dropped events: zero.

**1,038 distinct ftrace-visible kernel function addresses executed** in 112,004 entries. By exact symbol name against the matching-image vmlinux LTO census: 1,038 joined, 76 compiled to BPF, 10 accepted by the matching image's stock verifier; 0 unmatched and 0 ambiguous.

76 BPF objects used LLVM assembly output plus `llvm-mc` ELF emission after direct LLVM object emission failed. Every emitted object was submitted to the stock guest loader.

LLVM 18 emitted 42 redundant BTF line records across 40 objects. The generic
normalizer removed only later records at an already represented instruction;
36 objects had no duplicate. It retained the first source location, all BTF
types and function records, and byte-identical executable sections. The
original 6 admissions remain; 4 more (`sigaction_compat_abi`,
`__x64_sys_rseq`, `arch_cpu_idle_exit`, `inode_just_drop`) now pass. This is
metadata repair, not bytecode rewriting or a verifier change. The optional
IR line-location coalescing diagnostic left 29/30 original line-info cases
blocked; raw diagnostic: `results/m2-btf-trial-20261002/`.

| Subsystem | Executed | Exact join | BPF compiled | Guest verified | Unmatched | Ambiguous |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| boot | 0 | 0 | 0 | 0 | 0 | 0 |
| mm | 212 | 212 | 16 | 0 | 0 | 0 |
| process/exec | 107 | 107 | 6 | 2 | 0 | 0 |
| sched/time | 133 | 133 | 12 | 1 | 0 | 0 |
| irq | 11 | 11 | 0 | 0 | 0 | 0 |
| syscall entry | 1 | 1 | 0 | 0 | 0 | 0 |
| vfs + ramfs/tmpfs | 262 | 262 | 21 | 5 | 0 | 0 |
| tty/serial | 14 | 14 | 0 | 0 | 0 | 0 |
| pipe | 13 | 13 | 0 | 0 | 0 | 0 |
| locking/rcu/workqueue | 63 | 63 | 8 | 0 | 0 | 0 |
| other | 222 | 222 | 13 | 2 | 0 | 0 |
| **Total** | **1,038** | **1,038** | **76** | **10** | **0** | **0** |

## First failures among exact-joined executed functions

| Pattern | Functions |
| --- | ---: |
| `unmapped_x86_operation` | 916 |
| `unmapped_inline_asm` | 40 |
| `verifier_invalid_access` | 38 |
| `unresolved_external_btf` | 15 |
| `verifier_func_info` | 7 |
| `bpf_call_abi` | 3 |
| `bpf_return_abi` | 3 |
| `verifier_line_info` | 3 |
| `verifier_pointer_type` | 2 |
| `verifier_reject` | 1 |

Subsystems use DWARF source paths in the traced image. The boot row excludes kernel startup and the initial tracefs mounts, which precede the trace window. The join uses exact symbol names only. The trace and verifier runs use the same image. ftrace omits inline, assembly and uninstrumented functions; the executed count is a lower bound. Arena compat isolation is not verification.

All 76 load cases reached `F_GUEST_END` on a four-vCPU KVM guest. This minimal
image lacks `ioperm`; the `/f-exit` helper then failed and the guest panicked
after the case loop, so the QEMU process exit code is 0 and the shell runner
returns nonzero. Per-case loader and verifier outcomes above were recorded
before that shutdown failure. Remaining BTF admission failures are 3
line-info offsets beyond the verifier's effective program length and 7
function-info layout mismatches.

Raw console, per-CPU stats and per-function join: `results/m2-busybox-btf-normalized-20261002/trace`. Compiler and guest logs: `results/m2-busybox-btf-normalized-20261002`.
