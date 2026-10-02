# Unsigned wide multiply and shift, 2026-10-02

The generic BPF ABI pass now lowers a direct-only expression of the form
`(zext(a) * zext(b) + zext(c)) >> zext(shift)`, truncated to 64 bits.
It computes the product's low and high words from four 32-bit partial
products, carries the addition into the high word, and selects the correct
result for shifts below 64, from 64 to 127, and above 127. It only matches
zero-extended inputs of at most 64 bits and leaves other 128-bit arithmetic
untouched. LLVM 18's BPF backend cannot emit the original `__multi3` and
`__lshrti3` sequence. The lowered host fixture matched the mathematical
128-bit result for 2,376 boundary cases and 100,000 seeded random cases;
the same lowered fixture emitted a BPF ELF. Raw host result:
`results/m2-busybox-wide-shift-20261002/full/host-arithmetic.txt`.

The complete **1,021-function matching-image** run used Clang/LLVM 18.1.3,
the image SHA-256
`9870e391b582e2a6ba4a70cee0811765c89538a20da444fb248817737dae056d`,
and its stock Linux 7.1.8 verifier in two real four-vCPU KVM batches. Both
guests reached `F_GUEST_END`. Against the prior same-image wide-comparison
round, the machine-import source and generated form table are byte-identical;
F/P/U pass sources are unchanged, and only this ABI lowering differs.

| Same-image set | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Prior wide-comparison run (`results/m3-wide-default-20261002-evidence/`) | 123 | 17 |
| This run (`results/m2-busybox-wide-shift-20261002/full/`) | 123 | 17 |
| **Change** | **0** | **0** |

Five executed roots—`ktime_get_with_offset`, `ktime_get`,
`ktime_get_update_offsets_now`, `atime_needs_update`, and `current_time`—
advance from LLVM's wide-integer codegen failure (previously classified
`bpf_return_abi`) to the next compiler stop. Their timekeeping closure
contains a genuinely indirect BPF `callx`, which LLVM 18 emits in assembly
but `llvm-mc` rejects. No object or verifier admission is gained. One
unchanged rejected object, `copy_from_kernel_nofault_allowed`, has a different
failure label because a kernel console message interrupted libbpf's serial
line; its ELF SHA-256 and failed load outcome are unchanged. There are no
compiled or admitted regressions.

Raw coverage, compiler snapshots, five target logs, objects, and guest logs:
`results/m2-busybox-wide-shift-20261002/full/`. Temporary IR and initramfs
copies were removed to respect shared disk space. These are synthetic-entry
load results, not live execution; arena compat isolation is not verification.
