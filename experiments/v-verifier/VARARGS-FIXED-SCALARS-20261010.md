# Variadic fixed scalar arguments

| Rule | Functions newly admitted | Differential test |
|---|---|---|
| With four fixed memory pointers, append fixed integer arguments to the existing variadic frame; retain its native 24-byte prefix, source GP offsets, pointer registers and call-local lifetime. | WK admission pending. Scoped checks restore compilation of `chr_dev_init`, `unix98_pty_init` and `vcs_init`, the three losses in WK `110731`. They previously compiled but had unresolved dependencies before verification. `device_create` still fails at `device_create_groups_vargs`; no Linux admission claimed. | 4,096 separate native/eBPF KVM pairs, zero differences across six words, 4,096 distinct results. Two scalar exports independently verify; 289 instructions processed. Eight host width profiles match in 2,136 pairs; existing pointer-result controls match in 1,032 pairs. |

[CSV](VARARGS-FIXED-SCALARS-20261010.csv). Raw
`results/v-varargs-fixed-20261010/`, compressed as
`results/v-varargs-fixed-20261010.tar.gz`. `scoped-summary.json`,
`scoped-commands.json` and four pairs of extracted Linux units cover only
touched functions. WK's saved compile errors and completed `073245` rows
remain the whole-image evidence. No separate full run or Linux load loop.

`generic/` executes compiler-owned input setup and the unchanged control
through its exports; native canonical Linux and test-run Linux 7.1.8 #108
boot separately. LLVM 18.1.3/BPF v3; stock verifier rules and limits unchanged.
Physical parameter metadata and the existing linking marker retain scalar
positions, widths and extensions. A separate-unit width mismatch rejects.
The first host import lacked source debug types and rejects
(`host-untyped-import-attempt/`); the corrected typed import passes
(`host-fixed/`). The generic before arm emits after an existing address-read
rule reduces pointer pressure; its zero codegen status is retained.
Final source rebuild outputs are byte-identical to the tested generic and
four Linux lowering outputs (`final-lowering-comparison.json`).
Pointer-provenance work remains held; per-CPU is untouched.
