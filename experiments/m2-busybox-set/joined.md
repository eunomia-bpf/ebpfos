# Minimal BusyBox kernel execution set

Trace kernel revision: `72237ebe70b95811fec4451d6a0c3fa141b6841c`; image SHA-256: `6d86cc81be675878e92959cc549b7b0fcf327d1d9d60d9b9cb344dd3cf006461`. Real KVM guest: four vCPUs, function tracer enabled after `/init` mounted tracefs, tracing stopped after `busybox sh -c 'echo EBPFOS | cat; cat /hello'` returned. Per-CPU entries: `[9467, 24736, 30046, 80910]`; overruns and dropped events: zero.

**1,239 distinct ftrace-visible kernel function addresses executed** in 145,159 entries. By exact symbol name against the earlier whole-kernel vmlinux LTO baseline: 1,077 joined, 145 compiled to BPF, 30 accepted by that baseline's stock verifier; 162 unmatched and 0 ambiguous.

| Subsystem | Executed | Exact join | BPF compiled | Baseline verified | Unmatched | Ambiguous |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| boot | 0 | 0 | 0 | 0 | 0 | 0 |
| mm | 299 | 252 | 32 | 4 | 47 | 0 |
| process/exec | 108 | 98 | 11 | 2 | 10 | 0 |
| sched/time | 177 | 148 | 21 | 9 | 29 | 0 |
| irq | 26 | 25 | 3 | 1 | 1 | 0 |
| syscall entry | 4 | 4 | 0 | 0 | 0 | 0 |
| vfs + ramfs/tmpfs | 349 | 305 | 37 | 6 | 44 | 0 |
| tty/serial | 37 | 33 | 4 | 0 | 4 | 0 |
| pipe | 17 | 16 | 3 | 2 | 1 | 0 |
| locking/rcu/workqueue | 70 | 59 | 15 | 1 | 11 | 0 |
| other | 152 | 137 | 19 | 5 | 15 | 0 |
| **Total** | **1,239** | **1,077** | **145** | **30** | **162** | **0** |

## First failures among exact-joined executed functions

| Pattern | Functions |
| --- | ---: |
| `unmapped_x86_operation` | 917 |
| `verifier_invalid_access` | 59 |
| `unresolved_external_btf` | 44 |
| `verifier_unknown_opcode` | 11 |
| `llvm_error` | 6 |
| `bpf_call_abi` | 4 |
| `codegen_failed` | 2 |
| `builtin_memcpy` | 1 |
| `bpf_return_abi` | 1 |
| `verifier_pointer_type` | 1 |
| `backend_select` | 1 |

Subsystems use DWARF source paths in the traced image. The boot row excludes kernel startup and the initial tracefs mounts, which precede the trace window. The join uses exact symbol names only. The trace kernel has a different configuration and revision from the earlier Clang LTO baseline, so these baseline outcomes are comparisons, not verifier results for the traced image. ftrace omits inline, assembly and uninstrumented functions; the executed count is a lower bound. Arena compat isolation is not verification.

Raw console, per-CPU stats and per-function join: `results/m2-busybox-set-20261001`.
