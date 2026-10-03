# Preemption thunk lowering, 2026-10-03

The machine importer already replaces the exact x86 per-CPU preemption
enable sequence with the native `bpf_preempt_enable()` kfunc. The kernel
kfunc calls `preempt_enable()`, which performs the required scheduling.
The pass now also removes the matching `rsp` register read, `call
preempt_schedule_thunk`, and `rsp` register write in that sequence. It
checks the branch, exact asm constraints, register metadata, and uses
before removal. Unmatched register operations remain for the compiler
to reject. No verifier rule or limit changed.

The paired complete 1,021-function BusyBox selection uses Clang/LLVM
18.1.3, matching image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
and stock Linux 7.1.8 in real four-vCPU KVM guests. F, P, U, ABI, splitter,
and base machine source snapshots, image, selection, and run options match
the saved control. The generated form table changes only IDs 303, 304,
and 691 for the contextual stack-register/thunk sequence. Both candidate
guest batches reached `F_GUEST_END`; QEMU exited 0.

| Same-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Saved control | 130 | 20 |
| Preemption thunk lowering | 147 | 21 |
| Change | +17 | +1 |

All 17 changed rows newly emit BPF; no prior compiled object or admission
was lost. `get_pid_task` is the new stock-verifier admission. Its raw guest
case reports `PROGRAM f_probe_entry PASS`, `LOAD_RESULT 0`, and exit 0.
The other 16 objects fail later load or verifier checks, including synthetic
null entry pointers. The pipe-write slice rises from 1/16 to **3/16 BPF
compiled** through `_raw_spin_trylock` and `_raw_spin_unlock`; it remains
**1/16 admitted**. These are standalone synthetic-entry loads, not live
compiled execution of the BusyBox path. Arena compat isolation is not
verification.

Raw coverage, compiler objects, form table, and guest logs:
`results/u-busybox-preempt-thunk-20261003/final/`; saved control:
`results/u-busybox-cmpxchg32-20261003/full/`. Disposable assembly and
guest image copies were removed.
