# Typed per-CPU 64-bit store, 2026-10-03

The machine importer now lowers the exact `movq $1, %gs:$0` form with
`void (ptr, i64)` operands. It requires an aligned, named per-CPU BTF global
or one field GEP from that global, obtains its current-CPU pointer through
helper 154, and stores the source value. The side-effecting form produces a
volatile store. Pointers loaded from component state remain ineligible.
The stock verifier is unchanged.

The paired complete 1,021-function BusyBox selection uses Clang/LLVM
18.1.3, matching image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
and stock Linux 7.1.8 in real four-vCPU KVM guests. F, P, U, ABI, splitter,
and base machine source snapshots, image, selection, and run options match
the saved control. Only this machine rule was added. The generated form
table changes IDs 703 and 747 from unmapped to `u_percpu_write64`. Both
candidate guest batches reached `F_GUEST_END`; QEMU exited 0.

| Same-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Saved control | 130 | 20 |
| Typed per-CPU store | 130 | 20 |
| Change | 0 | 0 |

No compiled or admitted row changed. The first preflight reason advanced
for `__common_interrupt`, `__sysvec_apic_timer_interrupt`, and `va_alloc`;
other operations in their closures still stop compilation.
`fpregs_mark_activate` advances within its own body from the per-CPU store
to an unmapped byte atomic. The pipe-write slice remains 1/16 compiled
and admitted. Synthetic-entry admission is not live compiled execution;
arena compat isolation is not verification.

Raw coverage, form table, compiler objects, and guest logs:
`results/u-busybox-write64-20261003/full/`; saved control:
`results/u-busybox-dec32-20261003/full/`. Disposable assembly and guest
image copies were removed.
