# Minimal BusyBox kernel execution set

Trace kernel revision: `f1b88ef8f`; image SHA-256: `3e12ce2d205fc500c6360dfd82a7d289556c158e06f80088d08684784457d1ad`. Real KVM guest: four vCPUs, function tracer enabled after `/init` mounted tracefs, tracing stopped after `busybox sh -c 'echo EBPFOS | cat; cat /hello'` returned. Per-CPU entries: `[16807, 16832, 72120, 5339]`; overruns and dropped events: zero.

**1,039 distinct ftrace-visible kernel function addresses executed** in 111,098 entries. By exact symbol name against the matching-image vmlinux LTO census: 1,039 joined, 76 compiled to BPF, 10 accepted by the matching image's stock verifier; 0 unmatched and 0 ambiguous.

76 BPF objects used LLVM assembly output plus `llvm-mc` ELF emission after direct LLVM object emission failed. Every emitted object was submitted to the stock guest loader.

The source was archived from the committed kernel gitlink `f1b88ef8f`; the
configuration SHA-256 is
`b4443ef57542ef491f73e8f4f262887388f24f180977e8b07990074f6fb8c485`.
The linked optimized IR SHA-256 is
`74a704fd4ed5aff22708530e65bbe6e22827e31f72e770342cac6cef17ecd59e`.
Compiler: Ubuntu Clang/LLVM 18.1.3. The trace, compiler and loader guest all
used the image hash above; each of the 76 load cases completed in a real
four-vCPU KVM boot. KOperation BTF IDs came from this same image.

| Subsystem | Executed | Exact join | BPF compiled | Guest verified | Unmatched | Ambiguous |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| boot | 0 | 0 | 0 | 0 | 0 | 0 |
| mm | 211 | 211 | 16 | 0 | 0 | 0 |
| process/exec | 107 | 107 | 6 | 2 | 0 | 0 |
| sched/time | 130 | 130 | 12 | 1 | 0 | 0 |
| irq | 11 | 11 | 0 | 0 | 0 | 0 |
| syscall entry | 1 | 1 | 0 | 0 | 0 | 0 |
| vfs + ramfs/tmpfs | 262 | 262 | 21 | 5 | 0 | 0 |
| tty/serial | 14 | 14 | 0 | 0 | 0 | 0 |
| pipe | 13 | 13 | 0 | 0 | 0 | 0 |
| locking/rcu/workqueue | 62 | 62 | 8 | 0 | 0 | 0 |
| other | 228 | 228 | 13 | 2 | 0 | 0 |
| **Total** | **1,039** | **1,039** | **76** | **10** | **0** | **0** |

## First failures among exact-joined executed functions

| Pattern | Functions |
| --- | ---: |
| `unmapped_x86_operation` | 918 |
| `unmapped_inline_asm` | 39 |
| `verifier_invalid_access` | 39 |
| `unresolved_external_btf` | 15 |
| `verifier_reject` | 6 |
| `verifier_line_info` | 4 |
| `bpf_call_abi` | 3 |
| `bpf_return_abi` | 3 |
| `verifier_pointer_type` | 2 |

The earlier matching-image run had 1,038 traced functions, 76 BPF objects
and 6 admissions. The BTF line-record normalization raised admissions to 10;
this clean pinned rerun retains those same ten functions. The trace set now
has one additional distinct function. The L1 proof-image fix clears all seven
previous function-info layout stops, exposing later verifier failures; it
adds no admission in this set. Four line-info failures remain.

Subsystems use DWARF source paths in the traced image. The boot row excludes kernel startup and the initial tracefs mounts, which precede the trace window. The join uses exact symbol names only. The trace and verifier runs use the same image. ftrace omits inline, assembly and uninstrumented functions; the executed count is a lower bound. Arena compat isolation is not verification.

The minimal guest lacks `ioperm`, so `/f-exit` failed after `F_GUEST_END` and
QEMU exited 0. All per-case loader outcomes above preceded that shutdown
failure. Raw console, per-CPU stats and per-function join:
`results/m2-busybox-clean-census-20261002/trace`. Build inputs, compiler
objects and guest logs: `results/m2-busybox-clean-census-20261002/`.
