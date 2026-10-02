# Native BPF compiler barrier, 2026-10-02

The form table now leaves the exact empty, side-effecting inline asm with a
`memory` clobber in LLVM IR. LLVM 18 retains the ordering constraint and
emits no BPF instruction for it. The source barrier has no runtime effect,
so this form needs no KOperation payload/call pair. Other barrier and `pause`
forms keep their existing lowerings.

The complete **1,021-function matching-image** comparison used Clang/LLVM
18.1.3, image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
and the stock Linux 7.1.8 verifier in two real four-vCPU KVM guest batches
per arm. The saved F, P, U, machine, and ABI source snapshots and run options
match between arms; one generated form-table row changes from
`kop_compiler_barrier` to `bpf_compiler_barrier`. Both candidate guest logs
reach `F_GUEST_END` with QEMU exit 0.

| Matching-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Prior typed-decrement run | 125 | 17 |
| Native compiler barrier | 125 | 18 |
| **Change** | **0** | **+1** |

`__file_ref_put` is the new admission: its previous function-info BTF layout
failure clears. Five other executed functions advance from function or line
metadata errors to later verifier checks but still fail. No emitted object or
admission is lost. The generic barrier rule changes compile-time ordering
representation, not verifier behavior or source control flow.

Raw coverage, source snapshots, BPF objects, and guest logs:
`results/m2-busybox-compiler-barrier-20261002/full/`. The paired control is
`results/m2-busybox-percpu-dec-20261002/full/`. Disposable split IR, most
per-unit logs, and guest initramfs copies were removed. Synthetic-entry load
admission is not live execution; arena compat isolation is not verification.
