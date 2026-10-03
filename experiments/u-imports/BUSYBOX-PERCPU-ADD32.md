# Typed per-CPU 32-bit add, 2026-10-03

The machine importer now lowers the exact `addl $1, %gs:$0` form with
`void (ptr, i32, ptr)` operands and matching read/write pointer. It requires
an aligned, named per-CPU BTF global or one field GEP from that global,
calls `bpf_this_cpu_ptr()`, and emits an atomic 32-bit add of the source
delta. A pointer loaded from component state remains ineligible. The same
atomic lowering also accepts the side-effecting 64-bit add form; the atomic
operation retains the write. No verifier rule or limit changed.

The complete 1,021-function BusyBox selection uses Clang/LLVM 18.1.3,
matching image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
and stock Linux 7.1.8 in real four-vCPU KVM guests. The saved control and
candidate use identical F, P, U, ABI and splitter source snapshots, image,
selection, and run options. Their generated form tables differ only at form
709, from unmapped to `u_percpu_add32`. Both candidate guest batches reached
`F_GUEST_END`; QEMU exited 0.

| Same-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Saved control | 129 | 20 |
| Typed per-CPU add32 | 130 | 20 |
| Change | +1 | 0 |

Only `irq_enter_rcu` changes status. Its `__preempt_count` add becomes an
atomic add through the typed helper, and the BPF object compiles. libbpf
then stops before verifier analysis because the extracted object retains an
`init_stack` external with no guest BTF symbol. This is a loader failure,
not a verifier rejection or an admission. The pipe-write slice remains 1/16
compiled and admitted; there is no composed compiled execution. Arena
compat isolation is not verification.

Raw compiler objects, coverage, and KVM logs:
`results/u-busybox-add32-20261003/full/`. Saved same-image control:
`results/m2-busybox-percpu-volatile64-20261003/combined/`. Disposable
assembly and guest image copies were removed.
