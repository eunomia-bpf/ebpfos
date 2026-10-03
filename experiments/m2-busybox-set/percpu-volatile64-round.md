# Volatile per-CPU 64-bit reads, 2026-10-03

The machine importer now accepts the exact `movq %gs:$1, $0` form with an
`i64 (ptr)` signature and `=r,*m` constraints whether or not LLVM marks the
inline assembly as having side effects. It still requires a native per-CPU
global, obtains its typed pointer through BPF helper 154, and emits a
volatile load for the side-effecting form. Other forms remain unmapped.

The paired **1,021-function matching-image** run used Clang/LLVM 18.1.3,
image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
and the stock Linux 7.1.8 verifier. Both arms pinned pass revision
`8fd9c95a` and the same F/P/U/arena
passes, form table, image, and run options; only this machine-import rule
changed. Each arm finished two real four-vCPU KVM guest batches. All four
batches reached `F_GUEST_END`, and QEMU exited with status 0.

| Matching-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Control | 127 | 20 |
| Volatile 64-bit per-CPU read | 129 | 20 |
| **Change** | **+2** | **0** |

`account_system_time` and `account_process_tick` are the two new BPF
objects. Both reach the verifier and fail when the synthetic entry passes a
null `task_struct *`: the retained logs show `R7=0` immediately before the
`p->flags` load. No previously compiled or admitted function was lost. Two
other nonadmitted rows changed their later failure labels.

Raw coverage, source snapshots, objects, and guest logs:
`results/m2-busybox-percpu-volatile64-20261003/{control,candidate}/`.
Synthetic-entry load results are not live BusyBox execution. Arena compat
isolation is not verification.
