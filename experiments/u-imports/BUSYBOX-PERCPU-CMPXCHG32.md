# Typed per-CPU 32-bit compare-exchange, 2026-10-03

The machine importer now lowers the exact `cmpxchgl $3, %gs:$2` form with
`{ i8, i32 } (ptr, i32, i32, ptr)` operands. It requires the same aligned,
named per-CPU BTF global, or one field GEP from it, in both memory operands.
It obtains the current-CPU pointer through helper 154 and emits LLVM's
32-bit atomic compare-exchange, returning the success flag and old value in
the x86 form's order. LLVM 18 emits a BPF atomic compare-exchange for this
IR. Pointers loaded from component state remain ineligible. The stock
verifier is unchanged.

The paired complete 1,021-function BusyBox selection uses Clang/LLVM
18.1.3, matching image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
and stock Linux 7.1.8 in real four-vCPU KVM guests. F, P, U, ABI, splitter,
and base machine source snapshots, image, selection, and run options match
the saved control. Only this machine rule was added. The generated form
table changes IDs 692 and 872 from unmapped to `u_percpu_cmpxchg32`. Both
candidate guest batches reached `F_GUEST_END`; QEMU exited 0.

| Same-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Saved control | 130 | 20 |
| Typed per-CPU compare-exchange | 130 | 20 |
| Change | 0 | 0 |

No compiled or admitted row changed. `call_timer_fn` is newly selected by
preflight, but its retained closure still reaches an x86
`incq %gs:(r6 + 0)` form, and LLVM rejects that inline assembly during BPF
emission. The pipe-write slice remains 1/16 compiled and admitted. This
preflight advance is neither a BPF object nor a verifier admission; arena
compat isolation is not verification.

Raw coverage, form table, compiler objects, and guest logs:
`results/u-busybox-cmpxchg32-20261003/full/`; saved control:
`results/u-busybox-write64-20261003/full/`. Disposable assembly and guest
image copies were removed.
