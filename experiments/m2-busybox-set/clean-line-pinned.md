# Minimal BusyBox kernel execution set

Trace kernel revision: `08c459978`; image SHA-256: `d8757ca022232c9e5fa2f0525fcf2be35291531dc27bb9d1273d77ba448bb67c`. Clang/LLVM 18.1.3 built the clean archived source from that pinned gitlink; config SHA-256: `b4443ef57542ef491f73e8f4f262887388f24f180977e8b07990074f6fb8c485`. The linked IR has 20,777 defined functions. Real KVM guest: four vCPUs, function tracer enabled after `/init` mounted tracefs, tracing stopped after `busybox sh -c 'echo EBPFOS | cat; cat /hello'` returned. Per-CPU entries: `[16574, 24362, 7396, 57117]`; overruns and dropped events: zero.

**976 distinct ftrace-visible kernel function addresses executed** in 105,449 entries. By exact symbol name against the matching-image vmlinux LTO census: 976 joined, 72 compiled to BPF, 10 accepted by the matching image's stock verifier; 0 unmatched and 0 ambiguous.

The runner selected 977 names: 976 traced names plus the formerly admitted control `task_work_match`, which this trace did not happen to execute. Of those, 73 compiled to BPF and 11 passed the stock verifier. All ten previously admitted controls still passed. `__file_ref_put` is the new admission: its old image failed BTF line validation with `Invalid insn code at line_info`. All 73 emitted objects used LLVM assembly output plus `llvm-mc` ELF emission after direct LLVM object emission failed, and each was submitted to the stock guest loader.

| Subsystem | Executed | Exact join | BPF compiled | Guest verified | Unmatched | Ambiguous |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| boot | 0 | 0 | 0 | 0 | 0 | 0 |
| mm | 198 | 198 | 16 | 0 | 0 | 0 |
| process/exec | 97 | 97 | 5 | 1 | 0 | 0 |
| sched/time | 123 | 123 | 12 | 1 | 0 | 0 |
| irq | 12 | 12 | 0 | 0 | 0 | 0 |
| syscall entry | 1 | 1 | 0 | 0 | 0 | 0 |
| vfs + ramfs/tmpfs | 259 | 259 | 21 | 6 | 0 | 0 |
| tty/serial | 14 | 14 | 0 | 0 | 0 | 0 |
| pipe | 13 | 13 | 0 | 0 | 0 | 0 |
| locking/rcu/workqueue | 47 | 47 | 4 | 0 | 0 | 0 |
| other | 212 | 212 | 14 | 2 | 0 | 0 |
| **Total** | **976** | **976** | **72** | **10** | **0** | **0** |

## First failures among exact-joined executed functions

| Pattern | Functions |
| --- | ---: |
| `unmapped_x86_operation` | 862 |
| `verifier_invalid_access` | 44 |
| `unmapped_inline_asm` | 37 |
| `unresolved_external_btf` | 14 |
| `verifier_pointer_type` | 4 |
| `bpf_call_abi` | 3 |
| `bpf_return_abi` | 2 |

The same-image trace sets differ: 972 names occur in both the prior 1,039-function run and this 976-function run. This table reports this image's executed set; the selected extra control is excluded from its totals. None of the ten BTF line-info stops in the earlier guest logs remain a line-info stop on this image.

Subsystems use DWARF source paths in the traced image. The boot row excludes kernel startup and the initial tracefs mounts, which precede the trace window. The join uses exact symbol names only. The trace and verifier runs use the same image. ftrace omits inline, assembly and uninstrumented functions; the executed count is a lower bound. Arena compat isolation is not verification.

Raw console, per-CPU stats and per-function join: `results/m2-busybox-clean-line-census-20261002/trace`. Compiler and guest logs: `results/m2-busybox-clean-line-census-20261002/census`. The minimal guest lacks `ioperm`; its `/f-exit` command failed after all load cases completed, and QEMU exited 0.
