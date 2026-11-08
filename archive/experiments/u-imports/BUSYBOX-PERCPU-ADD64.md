# Typed per-CPU 64-bit add, 2026-10-03

The machine-import pass now lowers the exact `addq $1, %gs:$0` form when
its read/write operands are the same aligned, named per-CPU global or one
field GEP from that global. It uses `bpf_this_cpu_ptr()` on the BTF ksym
and an atomic 64-bit add with the source delta. Pointers loaded from
component state do not qualify. The form table marks only the matching
signature and constraints; the stock verifier is unchanged.

The complete 1,015-function BusyBox selection uses Clang/LLVM 18.1.3,
matching image SHA-256
`e6e42c44886d3186652bac733e4a9a252453098a0ec135a7ae0cecdc3fb8f98e`,
and the stock Linux 7.1.8 verifier. F, P, bound-import, ABI, and base
machine snapshots and run options match the saved full-barrier control.
The generated form table differs only at IDs 276 and 277. Both candidate
four-vCPU KVM guest batches reached `F_GUEST_END`; QEMU exited 0.

| Same-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Full-barrier control | 132 | 19 |
| Typed per-CPU add | 134 | 19 |
| Change | +2 | 0 |

Only `account_system_time` and `account_process_tick` changed rows. Both
now emit BPF and reach normal verifier analysis, where synthetic null entry
arguments lead to scalar-pointer access failures. No prior object or
admission was lost. The pipe-write slice remains 1/16 compiled and admitted.

Raw coverage, BPF objects, compiler logs, and guest logs:
`results/u-busybox-add64-20261003/full/`; paired control:
`results/p-mb-20261003/candidate/`. Disposable assembly and guest image
copies were removed. Synthetic-entry admission is not live compiled
execution; arena compat isolation is not verification.
