# Per-CPU compare-exchange64 lowering, 2026-10-03

The machine importer now lowers the exact x86 64-bit per-CPU `cmpxchgq`
form, when its target is a named per-CPU BTF symbol or an aligned field of
one, to `bpf_this_cpu_ptr` plus LLVM atomic compare-exchange. The existing
preemption-enable lowering also handles the paired `rsp` read/thunk/write
when multiple thunk results meet in one PHI. The native
`bpf_preempt_enable()` kfunc performs the required scheduling. No verifier
rule, limit, or bytecode was changed to bypass a rejection.

The complete 1,021-function matching-image run used Clang/LLVM 18.1.3 and
stock Linux 7.1.8 in two real four-vCPU KVM guests. Image SHA-256:
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`.
Both guests reached `F_GUEST_END` and QEMU exited 0. Inputs, selection
method, and compiler source snapshots match the saved control except for
the machine importer changes. The BTF line normalizer was copied from the
same repository revision for this run because a concurrent edit to the
shared script interrupted an earlier attempt.

| Same-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Saved control | 147 | 21 |
| Compare-exchange64 lowering | 148 | 21 |
| Change | +1 | 0 |

Only `try_release_thread_stack_to_cache` changes status. It emits BPF but
the guest verifier rejects `atomic64_cmpxchg`: the typed
`bpf_this_cpu_ptr` result is `rdonly_mem(sz=16)`, so it cannot be written.
No earlier compiled object or admission was lost. The pipe-write slice
remains 3/16 compiled and 1/16 admitted. These are standalone
synthetic-entry loads, not composed BusyBox-path execution. Arena compat
isolation is not verification.

Raw coverage, form table, BPF objects, and guest logs:
`results/u-busybox-cmpxchg64-20261003/final/`; saved control:
`results/u-busybox-hweight64-20261003/full/`.
