# Typed MOV source-footprint admission controls

Raw: `results/p-fault-bounds-20261009.tar.gz`. [Key CSV](p-fault-bounds-20261009.tar.gz.001.csv) preserves saved source controls, complete commands/identity/summary, verifier and guest load output, initial failures and prior technical report. This review launched no compiler, verifier or guest.

| Rule | Functions newly admitted | Differential test / saved result |
| --- | --- | --- |
| Exact typed MOV source footprints remain subject to stock readable-memory bounds | No Linux admission delta measured; family controls only | Saved KVM load-only: 1/2/4/8-byte exact sources accepted; undersized sources and null rejected with -EACCES; no execution |

## Current result and open problems

The saved summary and guest load records agree: exact-width controls expose an admitted global function, while the invalid controls do not. The CSV keeps each source width, allocation size, load return, errno and global-function result separately; successful return is not reinterpreted as a failure from a residual errno. These are compiler-generated family controls, not newly admitted Linux functions or a native/eBPF differential. No instruction-family program was executed.

Actual saved identity uses LLVM 18.1.3, kernel `da496fc4b`, `.build/p-fault-load-image`, image `0146fe98459e…` and separately recorded BTF. It explicitly records no whole-image batch and no execution. This image does not replace canonical WK's image or count as a whole-kernel load.

The first code-generation attempt failed because the `license` symbol collided with the section name; that assembler failure precedes the completed load-only controls. The CSV preserves its exact errors and controller argv. The [existing license-symbol lesson](../../lessons/px2-bpf-license-symbol.md) covers that namespace trap; it is not a verifier rejection.

Unknown kernel addresses, actual exception recovery, read-only source behavior and incoming P7 register/context bindings remain open. No probe-read substitution, source-footprint relaxation, fault-recovery success, kernel boot or BusyBox execution follows from the admission controls. The native null-address SMAP failure cited by the prior report remains outside this load-only result.

## Retention

Raw removed after this analysis and its CSV were pushed (commit `4f3e53d6`). Historical raw paths identify the original run. The linked CSV preserves the selected observations and records retirement; no rerun is claimed.
