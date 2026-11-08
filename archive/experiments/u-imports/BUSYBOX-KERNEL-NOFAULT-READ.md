# BusyBox kernel nofault reads, 2026-10-03

The U machine pass now lowers the four exact x86 exception-table reads in
`copy_from_kernel_nofault` (8, 16, 32, and 64 bits) to the stock
`bpf_probe_read_kernel` helper. It keeps the original success and fault
successors of each `callbr`, uses the helper error to choose the fault edge,
and provides a zero-initialized stack value for the read result. Other
assembly shapes remain visible failures. No kernel or verifier change was
made.

The matching Clang/LLVM 18.1.3 IR pass built and passed `opt` verification;
all four source `callbr` reads became helper calls and conditional branches.
The selected `copy_from_kernel_nofault` root compiled and passed the stock
verifier in a focused real four-vCPU KVM guest. The complete set uses the same
image SHA-256
`1ace4c65b32ad5b0f781524ec9af8dea70dc4d1945145c9669e1d0a3b28b172e`,
image-derived KOperation BTF IDs (table SHA-256
`97295b1414f08e893136bc1f9651f0151b88cd64978dfb67347335de9b67bd6e`),
selected names, bindings, and pinned non-U passes as the previous OR32 run.
Only machine-table forms 771, 887, 889, and 890 changed. Both full-run KVM
batches reached `F_GUEST_END` with exit code 0.

| Matching-image set | BPF compiled | Stock-verifier admitted |
| --- | ---: | ---: |
| Prior full run | 160/993 | 60/993 |
| Kernel nofault read | 161/993 | 61/993 |
| Change | **+1** | **+1** |

`copy_from_kernel_nofault` is the sole new compiled and admitted root; no
previous pass was lost. Five selected roots clear preflight. `prepend_name`
and `prepend` next fail at builtin memcpy; `d_path` and `prepend_path` next
fail at other inline assembly. The pipe-write slice remains 4/16 compiled
and 1/16 admitted. Raw coverage, generated table, compiler logs, and full
guest logs: `results/u-busybox-nofault-20261003/full/`; focused guest:
`results/u-busybox-nofault-20261003/target/`. Intermediate bitcode, assembly,
and guest initramfs copies were deleted after verification.

These are synthetic-entry load admissions, not live replacement of BusyBox
calls. Arena compatibility provides isolation, not verifier admission.
