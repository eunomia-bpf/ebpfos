# Clean-image BusyBox census with current committed passes

The 977-name selection from `round16.md` was compiled again with the same
clean pinned `08c459978` LLVM IR, matching guest image, round-16 KOperation
table, bound imports, KOperation BTF IDs and line normalizer. The F/P/U/arena
passes changed from pinned revision
`d9d9aace1c202d0658e1e014aeefa3e434b937c0` to committed revision
`cd0842b21d1895c0b0003989121d3c0f4bc4b61f`. Clang/LLVM was 18.1.3.

| Measure | Earlier passes | Current passes |
| --- | ---: | ---: |
| Selected names | 977 | 977 |
| BPF objects emitted and guest submitted | 73 | 73 |
| Stock verifier admissions | 11 | 11 |
| Traced names with exact join | 976 | 976 |
| Traced names compiled / admitted | 72 / 10 | 72 / 10 |
| Traced x86 preflight stops | 862 | 862 |

Every selected name had the same BPF codegen, guest-load, verifier,
first-failure and KOperation-class outcome. All 73 objects were submitted to
the stock verifier in a real four-vCPU KVM guest, and its case loop reached
`F_GUEST_END`. This pass-set comparison adds no admission. The unchanged
preflight leaves 115 selected names for the compiler; the largest remaining
first failure is 862 unmapped x86-operation closures.

Raw compiler objects and guest logs:
`results/m2-busybox-current-passes-20261002/`. Earlier same-table run:
`results/m2-busybox-r16-20261002/`. Image, trace window and limitations are
documented in `clean-line-pinned.md`. Verifier admission is not live
component execution; arena compat isolation is not verification.
