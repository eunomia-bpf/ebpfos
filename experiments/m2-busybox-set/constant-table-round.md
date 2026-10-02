# Private constant tables in BPF instructions, 2026-10-02

The generic ABI pass now replaces indexed loads from small, immutable,
private integer arrays with scalar comparisons and selects. It requires an
unchanging source initializer, a direct two-index array GEP, a plain load,
and at most 32 elements. Mutable or externally visible globals retain their
normal lowering. Valid indices return the same constants; the original C
load is undefined outside the array bounds.

The complete **1,021-function matching-image** run used Clang/LLVM 18.1.3,
image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
and the stock Linux 7.1.8 verifier. Both candidate guest batches were real
four-vCPU KVM runs, reached `F_GUEST_END`, and exited QEMU with status 0.
The F, P, U, machine, and form-table snapshots and run options match the
prior control; the candidate adds this generic ABI pass before codegen.

| Matching-image arm | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Prior compiler-barrier run | 125 | 18 |
| Private constant tables | 125 | 19 |
| **Change** | **0** | **+1** |

`__accumulate_pelt_segments` is the only changed row. Its 32-element
`runnable_avg_yN_inv` table is a source-defined constant. The control ELF
has two `.rel.text` references to that table; libbpf skips creating its
`.rodata` map and the verifier rejects the poisoned references. The
candidate ELF has no table reference in `.rel.text` and passes the stock
verifier. No previously compiled or admitted function regressed.

Raw coverage, source snapshots, object, and guest logs:
`results/m2-busybox-const-tables-20261002/full/`. Paired control:
`results/m2-busybox-compiler-barrier-20261002/full/`. Disposable split IR,
most per-unit logs, and guest initramfs copies were removed. Synthetic-entry
load admission is not live execution; arena compat isolation is not
verification.
