# Matching-image BusyBox non-locking bit flags, 2026-10-03

The exact x86 `btsq` and `btrq` forms that return the old bit through the
carry flag now select the existing generic non-locking 64-bit bit update
lowering. The rule requires the measured assembly text, constraints, and
`i8 (ptr, i64)` signature. The compiler computes the signed word displacement,
performs the volatile word load and store, and returns the old bit. Isolated
`xas_set_mark` and `xas_clear_mark` extractions both lowered with
`P_X86_LOWER changed=1 unmapped=0` and passed LLVM IR verification.

The controlled arms use the same 993 BusyBox-executed functions, Clang/LLVM
18.1.3, linked IR, and image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`.
Only the two form classifications differ. Each arm completed three batches
in a real four-vCPU KVM guest; all six guest logs have `F_GUEST_END`.

| Arm | BPF compiled | Stock verifier admitted | Pipe-write slice compiled/admitted |
| --- | ---: | ---: | ---: |
| Baseline | 245/993 | 61/993 | 4/16, 1/16 |
| Candidate | 245/993 | 61/993 | 4/16, 1/16 |

`get_fs_type` gained a BPF object but failed guest load on unresolved BTF.
`uprobe_munmap` lost its object when LLVM's BPF backend rejected an instruction
in `_raw_read_lock`. Thus the net compiled and admitted changes are both zero.
Raw coverage, compiler errors, and KVM guest logs: baseline
`results/u-busybox-addsign-20261003/candidate-full/`, candidate
`results/u-busybox-bitflag-20261003/candidate-full/`.

These are synthetic-entry admissions, not live component replacement. Arena
compatibility provides isolation, not verifier admission.
