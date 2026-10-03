# Typed per-CPU byte reads, 2026-10-03

The generic machine importer now recognizes the exact `movb %gs:$1, $0`
inline-assembly form with an `i8 (ptr)` signature and `=q,*m` constraints.
It obtains the native per-CPU object's typed pointer through BPF helper 154
and emits an 8-bit load. The original assembly's side-effect flag controls
whether the IR load is volatile. Other forms remain unmapped.

Both arms used the same 1,021 BusyBox-executed functions from the matching
Clang/LLVM 18.1.3 LTO image (SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`).
F, P, U, arena ABI, form table, and run options were pinned to the same
revision and inputs; only the machine importer and its form-table rule
differed. Each arm completed two real four-vCPU KVM guest batches on the
stock Linux 7.1.8 verifier. All four batches reached `F_GUEST_END` and QEMU
exited with status 0.

| Matching-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Control | 126 | 19 |
| Typed per-CPU byte read | 127 | 20 |
| **Change** | **+1** | **+1** |

`irq_fpu_usable` (IR id 1347) is the only new BPF object and admission.
The control stopped at the x86 preflight; the candidate's loadable object
uses the native `__preempt_count` per-CPU BTF symbol. No previously compiled
or admitted function was lost. Two other failed rows reached different later
checks. In particular, `vma_set_page_prot` still fails on the same verifier
`func_info` layout message despite a classifier label change.

Raw coverage, source snapshots, object, and guest logs:
`results/m2-busybox-percpu-read8-20261003/{control,candidate}/`.
These are synthetic-entry load tests, not live replacement or execution of
the BusyBox call in compiled form. Arena isolation is not verification.
