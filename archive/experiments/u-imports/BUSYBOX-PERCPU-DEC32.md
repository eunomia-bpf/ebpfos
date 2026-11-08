# Typed per-CPU 32-bit decrement, 2026-10-03

The machine importer now lowers the exact `decl %gs:$0` form with
`void (ptr, ptr)` operands. It requires the same aligned, named per-CPU BTF
global in both operands, obtains its current-CPU pointer through helper 154,
and emits an atomic 32-bit subtract of one. The existing 64-bit increment
and decrement share the width-aware implementation. Pointers loaded from
component state remain ineligible. The stock verifier is unchanged.

The paired complete 1,021-function BusyBox selection uses Clang/LLVM
18.1.3, matching image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
and stock Linux 7.1.8 in real four-vCPU KVM guests. F, P, U, ABI and splitter
source snapshots, image, selection, and run options match the prior complete
run. The generated form table changes only IDs 280 and 858, both from
unmapped to `u_percpu_dec32`. Both candidate guest batches reached
`F_GUEST_END`; QEMU exited 0.

| Same-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Saved control | 130 | 20 |
| Typed per-CPU decrement | 130 | 20 |
| Change | 0 | 0 |

No compiled or admitted row changed. The first preflight blocker advanced
for 17 selected roots. For `anon_pipe_write` in the pipe-write slice, it
moved from `schedule`'s per-CPU decrement to x86 register operations in
`__mutex_unlock_slowpath`. The slice remains 1/16 compiled and admitted;
this is a preflight advance, not a compiled or execution gain. Synthetic
entry admissions are not live compiled execution; arena compat isolation
is not verification.

Raw coverage, form table, compiler objects and guest logs:
`results/u-busybox-dec32-20261003/full/`; saved control:
`results/u-busybox-add32-20261003/full/`. Disposable assembly and guest
image copies were removed.
